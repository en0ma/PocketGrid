#!/usr/bin/env bash
set -euo pipefail
# This source run has unresolved deterministic recovery decisions. The
# legacy coordinator marker cannot authorize its release or a paid resume.
if test "${RESUME_RUN_ID:-}" = 50874214787; then
  echo "Run 50874214787 is quarantined pending deterministic recovery review" >&2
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
if remaining is None or not Decimal(0)<Decimal(str(remaining))<=Decimal(50):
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
if test "${RELEASE_RECONCILED:-false}" = true; then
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
  base="$(cat "$checkpoint/base")"
  git -C "$root" cat-file -e "$base^{commit}"
  bd import --input "$checkpoint/beads.jsonl"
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
publish_token="${SWARM_PUBLISH_TOKEN:-}"
export POCKETGRID_ROOT="$root" POCKETGRID_CITY="$city"
export POCKETGRID_SESSION_BASE="${base:-$(git -C "$root" rev-parse HEAD)}"
unset SWARM_PUBLISH_TOKEN
if test -f "$city/candidate-prs.jsonl"; then
  GH_TOKEN="$publish_token" python3 "$root/factory/reconcile_candidate_prs.py" "$city/candidate-prs.jsonl" "$evidence/pr-reconciliation.json"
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
    bash "$root/factory/reconciliation_loop.sh" "$root" "$city" "$evidence" "$RESUME_RUN_ID" "$publish_token"
    gc stop
    python3 "$root/factory/reconciliation_gate.py" verify "$city" "$evidence" "$RESUME_RUN_ID"
    bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence"
    python3 "$root/factory/reconciliation_release.py" "$evidence" seal
    trap - EXIT
    echo "Reconciliation complete; workers remain held pending review."
    exit 0
  else
    { printf '%s\n' "Resume checkpoint $RESUME_RUN_ID. Inspect existing Beads assignments and preserved worktrees. Reconcile unfinished tasks with current main and the current mission below; do not duplicate them."; cat "$root/factory/mission.md"; } | gc sling coordinator --stdin
  # Existing assigned workers may already have sessions; explicitly request continuation.
  bd list --status in_progress --json > "$evidence/resume-assignments.json"
  while read -r role; do
    case "$role" in research-[12]|engineer-[1-4]|verifier-[12]|infrastructure) ;; *) continue ;; esac
    accepted=false
    for attempt in 1 2 3; do
      if curl --fail-with-body --silent --show-error --max-time 15 -X POST         -H 'X-GC-Request: pocketgrid-resume' -H 'Content-Type: application/json'         -d '{"message":"Resume your existing assigned product task using gc hook --claim --json. Inspect the preserved worktree, implement and test. Do not duplicate the assignment."}'         "http://127.0.0.1:8372/v0/city/pocketgrid-city/session/$role/submit" > "$evidence/resume-$role.json"; then
        accepted=true
        break
      fi
      sleep 5
    done
    echo "Resume delivery $role accepted=$accepted"
  done < <(jq -r '[.[] | .assignee // empty] | unique[]' "$evidence/resume-assignments.json")
  fi
fi
# Collect native state immediately and every minute; preserve a timeline.
deadline=$((SECONDS + 6000))
next_checkpoint=$((SECONDS + 600))
last_heads="$(for work in "$city"/work-* "$city"/tasks/pc-*; do test -d "$work" || continue; printf '%s %s\n' "${work##*/}" "$(git -C "$work" rev-parse HEAD)"; done)"
while (( SECONDS < deadline )); do
  python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
  python3 "$root/factory/agent_progress.py" "$city" "$evidence" || echo "Agent progress collection failed"
  python3 "$root/factory/swarm_observe.py" "$evidence" || echo "Telemetry collection failed; swarm continues"
  if test -n "$publish_token" && test -f "$evidence/progress.json"; then
    SWARM_PUBLISH_TOKEN="$publish_token" python3 "$root/factory/publish_telemetry.py" "$evidence/progress.json" || echo "Live publication failed"
  fi
  heads="$(for work in "$city"/work-* "$city"/tasks/pc-*; do test -d "$work" || continue; test ! -L "$work" || exit 1; printf '%s %s\n' "${work##*/}" "$(git -C "$work" rev-parse HEAD)"; done)"
  if (( SECONDS >= next_checkpoint )) || { test -n "$last_heads" && test "$heads" != "$last_heads"; }; then
    bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence" || echo "Checkpoint publication failed"
    if test -n "$publish_token"; then
      SWARM_PUBLISH_TOKEN="$publish_token" timeout 90 bash "$root/factory/publish_candidates.sh" "$city" "$root" || echo "Candidate publication incomplete; local checkpoint retained"
    fi
    next_checkpoint=$((SECONDS + 600))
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
    echo "Bounded controller recovery: $decision"
    timeout 30 gc stop
    python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery"
    SWARM_PUBLISH_TOKEN="$publish_token" bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence"
    sleep 30
    timeout 90 gc start
    while read -r role; do
      curl --fail-with-body --silent --show-error --max-time 15 -X POST         -H 'X-GC-Request: pocketgrid-recovery' -H 'Content-Type: application/json'         -d '{"message":"Resume existing assigned work using gc hook --claim --json. Inspect preserved worktree and test before committing. Do not create a replacement task."}'         "http://127.0.0.1:8372/v0/city/pocketgrid-city/session/$role/submit" || echo "Recovery prompt not accepted; native assignment retained"
    done < <(jq -r '.roles[]' <<< "$decision")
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
SWARM_PUBLISH_TOKEN="$publish_token" bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence" || checkpoint_status=$?
if test -n "$publish_token"; then
  SWARM_PUBLISH_TOKEN="$publish_token" timeout 90 bash "$root/factory/publish_candidates.sh" "$city" "$root" || echo "Final candidate publication incomplete"
fi
trap - EXIT
unset OPENROUTER_API_KEY OPENCODE_CONFIG_CONTENT
exit "$checkpoint_status"
