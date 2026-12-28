#!/usr/bin/env bash
set -euo pipefail
# The historical run can only enter via a checkpoint-bound offline release.
deterministic=false
latest_resume=false
if test "${RESUME_RUN_ID:-}" = 52139325383; then latest_resume=true; fi
if test "${RESUME_RUN_ID:-}" = 50874214787; then
  python3 "$GITHUB_WORKSPACE/factory/production_recovery.py" verify "$RUNNER_TEMP/deterministic-review" "$RUNNER_TEMP/resume-evidence"
  deterministic=true
elif test -n "${DETERMINISTIC_REVIEW_RUN_ID:-}${DETERMINISTIC_APPROVAL_SHA256:-}"; then
  echo "Deterministic release inputs require the quarantined source run" >&2
  exit 1
fi
: "${OPENROUTER_API_KEY:?missing OpenRouter key}"
root="$GITHUB_WORKSPACE"
city="$RUNNER_TEMP/pocketgrid-city"
evidence="$RUNNER_TEMP/swarm-evidence"
mkdir -p "$evidence"
export GC_BEADS=bd
# Fail closed unless the dedicated key has a bounded remaining allowance.
python3 - <<'PY'
import json,os,urllib.request
from decimal import Decimal
req=urllib.request.Request("https://openrouter.ai/api/v1/key",headers={"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]})
with urllib.request.urlopen(req,timeout=30) as r: data=json.load(r)["data"]
remaining=data.get("limit_remaining")
limit=data.get("limit")
if limit is None or remaining is None or not Decimal(0)<Decimal(str(remaining))<=Decimal(str(limit))<=Decimal(50):
    raise SystemExit("Dedicated key must have a positive remaining allowance of at most $50")
PY
model="$(PYTHONPATH="$root/factory" python3 - <<'PY'
import json,urllib.request
from decimal import Decimal
from model_router import choose_curated
with urllib.request.urlopen("https://openrouter.ai/api/v1/models",timeout=30) as r: catalog=json.load(r)["data"]
eligible=[]
for m in catalog:
    try:
        if not m["id"].endswith(":free") and all(Decimal(m["pricing"][k])>0 for k in ("prompt","completion")): eligible.append(m)
    except (KeyError,TypeError,ArithmeticError): pass
print(choose_curated(eligible,0.05)[0])
PY
)"
printf '%s
' "$model" > "$evidence/model.txt"
export OPENCODE_CONFIG_CONTENT="$(python3 - "$model" <<'PY'
import json,sys
print(json.dumps({"model":"openrouter/"+sys.argv[1],"permission":{"*":"allow"},"share":"disabled"}))
PY
)"
max="$(jq -er '.max_agents | select(. >= 1 and . <= 10)' "$root/factory/config.json")"
gate=false
if test "${RESUME_RUN_ID:-}" = 50867841821 || test -f "$RUNNER_TEMP/resume-evidence/reconciliation.json"; then
  gate=true
  test -s "$RUNNER_TEMP/resume-evidence/reconciliation.json"
  test "$max" = 10
fi
if test "${RELEASE_RECONCILED:-false}" = true && ! $deterministic; then
  $gate || { echo "Release requires a reconciliation artifact"; exit 1; }
  python3 "$root/factory/reconciliation_release.py" "$RUNNER_TEMP/resume-evidence"
  gate=false
fi
initial_max="$max"
if $gate; then initial_max=1; fi
cat > "$RUNNER_TEMP/pocketgrid.toml" <<TOML
[workspace]
provider = "pocketgrid-opencode"
max_active_sessions = $initial_max
[beads]
provider = "bd"
[session]
provider = "acp"
[providers.pocketgrid-opencode]
base = "builtin:opencode"
TOML
git config --global user.name "PocketGrid Agent"
git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
dolt config --global --add user.name 'PocketGrid CI'
dolt config --global --add user.email '41898282+github-actions[bot]@users.noreply.github.com'
gc init "$city" --file "$RUNNER_TEMP/pocketgrid.toml" --no-start
cd "$city"
mkdir -p formulas
cp "$root/factory/gascity/formulas/pg-implement.toml" "$root/factory/gascity/formulas/pg-scoped-work.toml" formulas/
gc formula show pg-scoped-work > "$evidence/native-scoped-work.txt"
gc formula show pg-implement --var feature="startup compilation check" > "$evidence/native-formula.txt"
if test -n "${RESUME_RUN_ID:-}"; then
  checkpoint="$(python3 "$root/factory/select_checkpoint.py" "$RUNNER_TEMP/resume-evidence/checkpoints")"
  if $latest_resume; then
    # Exact interrupted run only. Preserve raw evidence and derive a separate
    # checkpoint; no provider can start until native roundtrip/routing passes.
    ! $gate || { echo "Unexpected reconciliation gate for latest resume" >&2; exit 1; }
    test "$max" = 10
    python3 "$root/factory/latest_resume.py" prepare "$checkpoint" "$evidence/latest-resume"
    checkpoint="$evidence/latest-resume/checkpoint"
  fi
  base="$(cat "$checkpoint/base")"
  git -C "$root" cat-file -e "$base^{commit}"
  # Validate native scoped-task closures against live GitHub evidence before
  # importing the ledger or allowing any agent to claim downstream work.
  python3 "$root/factory/native_acceptance_guard.py" "$checkpoint"
  if $deterministic || $latest_resume; then
    # Match the native offline review's provider store configuration.
    test "$max" = 10
    bd metrics off
    bd config set types.custom "agent,role,rig,convoy,slot,queue,event,message,molecule,gate,merge-request,session"
  fi
  if $latest_resume; then
    bd config set types.custom "$(python3 "$root/factory/latest_resume.py" types)"
  fi
  bd import --input "$checkpoint/beads.jsonl"
  if $deterministic; then
    bd export --output "$evidence/production-native-roundtrip.jsonl"
    bd ready --json --limit 0 > "$evidence/production-native-ready.json"
    python3 "$root/factory/production_recovery.py" native "$checkpoint/beads.jsonl" "$evidence/production-native-roundtrip.jsonl" "$evidence/production-native-ready.json"
    cp "$RUNNER_TEMP/resume-evidence/deterministic-release.json" "$evidence/deterministic-release.json"
  fi
  if test -f "$checkpoint/candidate-prs.jsonl.dispatch"; then
    cp "$checkpoint/candidate-prs.jsonl.dispatch" "$city/candidate-prs.jsonl.dispatch"
  fi
  if test -f "$checkpoint/candidate-prs.jsonl"; then
    cp "$checkpoint/candidate-prs.jsonl" "$city/candidate-prs.jsonl"
  fi
fi
roles=(coordinator research-1 research-2 engineer-1 engineer-2 engineer-3 engineer-4 verifier-1 verifier-2 infrastructure)
for role in "${roles[@]:0:max}"; do
  agent_dir="agents/$role"
  if $gate && test "$role" != coordinator; then agent_dir="$RUNNER_TEMP/held-agents/$role"; fi
  mkdir -p "$agent_dir"
  if test -n "${RESUME_RUN_ID:-}"; then
    head="$(cat "$checkpoint/$role.head")"
    if test -f "$checkpoint/$role.bundle"; then
      git -C "$root" bundle verify "$checkpoint/$role.bundle"
      git -C "$root" fetch "$checkpoint/$role.bundle" HEAD
    fi
    git -C "$root" worktree add --detach "$city/work-$role" "$head"
    if test -s "$checkpoint/recovery/work-$role.patch"; then
      test "$(cat "$checkpoint/recovery/work-$role.base")" = "$head"
      git -C "$city/work-$role" apply --check "$checkpoint/recovery/work-$role.patch"
      git -C "$city/work-$role" apply "$checkpoint/recovery/work-$role.patch"
    fi
  else
    git -C "$root" worktree add --detach "$city/work-$role" HEAD
  fi
  cp "$root/factory/gascity/worker-prompt.md" "$agent_dir/prompt.template.md"
  if test "$role" = coordinator; then cp "$root/factory/gascity/coordinator-prompt.md" "$agent_dir/prompt.template.md"; fi
  minimum=0
  if test "$role" = coordinator; then minimum=1; fi
  cat > "$agent_dir/agent.toml" <<TOML
scope = "city"
provider = "pocketgrid-opencode"
work_dir = "work-$role"
min_active_sessions = $minimum
max_active_sessions = 1
TOML
done
# Restore task-owned worktrees before any agent starts.
if test -n "${RESUME_RUN_ID:-}"; then
  for record in "$checkpoint"/task-pc-*.head; do
    test -f "$record" || continue
    task="${record##*/task-}"
    task="${task%.head}"
    [[ "$task" =~ ^pc-[a-z0-9]+(\.[0-9]+)*$ ]] || exit 1
    head="$(cat "$record")"
    bundle="$checkpoint/task-$task.bundle"
    if test -f "$bundle"; then
      git -C "$root" bundle verify "$bundle"
      git -C "$root" fetch "$bundle" HEAD
    fi
    work="$(python3 "$root/factory/task_worktree.py" "$root" "$city" "$task" "$head")"
    test "$(git -C "$work" rev-parse HEAD)" = "$head"
    if test -s "$checkpoint/recovery/$task.patch"; then
      test "$(cat "$checkpoint/recovery/$task.base")" = "$head"
      git -C "$work" apply --check "$checkpoint/recovery/$task.patch"
      git -C "$work" apply "$checkpoint/recovery/$task.patch"
    fi
  done
fi
# Native work discovery and routing, not direct session prompts.
shutdown() {
  trap - EXIT INT TERM
  timeout 30 gc stop >/dev/null 2>&1 || true
  python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
  if test -d "$city"; then
    timeout 60 bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence" || echo "Shutdown checkpoint failed"
  fi
}
trap shutdown EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# Do not intentionally pass the publishing token to Gas City agents.
test -z "${SWARM_PUBLISH_TOKEN:-}" || { echo "Publishing credential in agent job" >&2; exit 1; }
export POCKETGRID_ROOT="$root" POCKETGRID_CITY="$city"
export POCKETGRID_SESSION_BASE="${base:-$(git -C "$root" rev-parse HEAD)}"
unset SWARM_PUBLISH_TOKEN
if test -f "$city/candidate-prs.jsonl"; then
  python3 "$root/factory/reconcile_candidate_prs.py" "$city/candidate-prs.jsonl" "$evidence/pr-reconciliation.json"
  cp "$evidence/pr-reconciliation.json" "$city/pr-reconciliation.json"
fi
if $gate; then
  # Workers are not registered during reconciliation, including native scheduling.
  test "$(find agents -name agent.toml | wc -l)" -eq 1
  test -f agents/coordinator/agent.toml
  python3 "$root/factory/reconciliation_gate.py" prepare "$city" "$evidence" "$RESUME_RUN_ID"
  { cat "$evidence/reconciliation-instructions.txt"; cat "$root/factory/recovery-run-50804973666.md"; cat "$RUNNER_TEMP/resume-evidence/reconciliation.json"; cat "$root/factory/mission.md"; } > agents/coordinator/prompt.template.md
  cp "$RUNNER_TEMP/resume-evidence/reconciliation.json" "$evidence/reconciliation.json"
fi
if $deterministic; then
  # Discover actual restored native assignments without starting providers.
  python3 "$root/factory/production_recovery.py" routing "$city" "$RUNNER_TEMP/deterministic-review"
fi
if $latest_resume; then
  python3 "$root/factory/latest_resume.py" native "$city" "$checkpoint" "$evidence/latest-resume"
fi
gc start
gc status
gc sling --help
gc beads --help
gc hook --help
# Coordinator exclusively owns product task creation and delegation.
if test -z "${RESUME_RUN_ID:-}"; then
 { printf "%s
" "Execute PocketGrid product mission"; cat "$root/factory/gascity/coordinator-prompt.md"; printf "
"; cat "$root/factory/mission.md"; } | gc sling coordinator --stdin
else
  if $gate; then
    bash "$root/factory/reconciliation_loop.sh" "$root" "$city" "$evidence" "$RESUME_RUN_ID"
    gc stop
    python3 "$root/factory/reconciliation_gate.py" verify "$city" "$evidence" "$RESUME_RUN_ID"
    bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence"
    python3 "$root/factory/reconciliation_release.py" "$evidence" seal
    trap - EXIT
    echo "Reconciliation complete; workers remain held pending review."
    exit 0
  else
    # Native supervisor discovers previously routed assignments; no synthetic resume bead.
    timeout 20 gc hook coordinator --json > "$evidence/resume-coordinator-hook.json" || true
  # Restored native assignments are discovered by the supervisor and hooks.
  bd list --status in_progress --json > "$evidence/resume-assignments.json"

  fi
fi
# Collect native state immediately and every minute; preserve a timeline.
deadline=$((SECONDS + 6000))
next_checkpoint=$((SECONDS + 120))
worktree_heads() {
  local work head
  for work in "$city"/work-* "$city"/tasks/pc-*; do
    test -d "$work" || continue
    test ! -L "$work" || return 1
    head="$(git -C "$work" rev-parse HEAD)" || return 1
    printf '%s %s\n' "${work##*/}" "$head"
  done
}
last_heads="$(worktree_heads)"
bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence"
while (( SECONDS < deadline )); do
  python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
  python3 "$root/factory/agent_progress.py" "$city" "$evidence" || echo "Agent progress collection failed"
  python3 "$root/factory/swarm_observe.py" "$evidence" || echo "Telemetry collection failed; swarm continues"
  heads="$(worktree_heads)"
  if (( SECONDS >= next_checkpoint )) || { test -n "$last_heads" && test "$heads" != "$last_heads"; }; then
    if bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence"; then
      latest="$(python3 "$root/factory/select_checkpoint.py" "$evidence/checkpoints")"
      if ! python3 "$root/factory/native_acceptance_guard.py" "$latest"; then
        echo "Native acceptance guard rejected a closed task; draining for human review"
        break
      fi
    else
      echo "Checkpoint failed; draining rather than running without recovery"
      break
    fi
    next_checkpoint=$((SECONDS + 120))
  fi
  last_heads="$heads"
  # Conservative bounded recovery: preserve worktrees and native Beads assignments.
  mkdir -p "$evidence/acp"
  decision="$(python3 "$root/factory/recovery_policy.py" "$evidence/acp" "$evidence/recovery-policy.json")"
  action="$(jq -er .action <<< "$decision")"
  if test "$action" = stop; then
    echo "Recovery stopped: $decision"
    printf '%s
' "$decision" > "$evidence/recovery-escalation.json"
    # Persist a native coordinator task without requesting further inference.
    timeout 20 bd create "Review halted swarm recovery" --assignee coordinator --description "$decision" --json > "$evidence/recovery-escalation-bead.json" || echo "Escalation bead creation failed; artifact retained"
    break
  elif test "$action" = restart; then
    echo "Transient provider failure: draining for native continuation rather than restarting the city"
    printf '%s\n' "$decision" > "$evidence/recovery-escalation.json"
    break
  fi
  timeout 15 gc status > "$evidence/live-status.txt" 2>&1 || true
  if python3 "$root/factory/swarm_stall.py" "$evidence/timeline.jsonl"; then
    echo "No observed task or inference activity for 15 intervals; draining"
    break
  fi
  sleep 60
done
# Capture native diagnostics before stopping the supervisor.
mkdir -p "$evidence/native"
timeout 15 gc status > "$evidence/native/status.txt" 2>&1 || true
timeout 15 gc session --help > "$evidence/native/session-help.txt" 2>&1 || true
timeout 15 gc beads list --format=json | python3 "$root/factory/bead_diagnostics.py" > "$evidence/native/beads-summary.json" || true
gc stop
python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
checkpoint_status=0
bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence" || checkpoint_status=$?
trap - EXIT
unset OPENROUTER_API_KEY OPENCODE_CONFIG_CONTENT
exit "$checkpoint_status"
