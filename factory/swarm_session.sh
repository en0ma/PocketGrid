#!/usr/bin/env bash
set -euo pipefail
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
if remaining is None or not Decimal(0)<Decimal(str(remaining))<=Decimal(5):
    raise SystemExit("Dedicated key must have a positive remaining allowance of at most $5")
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
printf '%s\n' "$model" > "$evidence/model.txt"
export OPENCODE_CONFIG_CONTENT="$(python3 - "$model" <<'PY'
import json,sys
print(json.dumps({"model":"openrouter/"+sys.argv[1],"permission":{"*":"allow"},"share":"disabled"}))
PY
)"
max="$(jq -er '.max_agents | select(. >= 1 and . <= 10)' "$root/factory/config.json")"
cat > "$RUNNER_TEMP/pocketgrid.toml" <<TOML
[workspace]
provider = "pocketgrid-opencode"
max_active_sessions = $max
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
if test -n "${RESUME_RUN_ID:-}"; then
  bash "$root/factory/restore_checkpoint.sh" "$root" "$city" "$RESUME_RUN_ID"
fi
roles=(coordinator research-1 research-2 engineer-1 engineer-2 engineer-3 engineer-4 verifier-1 verifier-2 infrastructure)
for role in "${roles[@]:0:max}"; do
  mkdir -p "agents/$role"
  if test -n "${RESUME_RUN_ID:-}"; then
    if git -C "$root" fetch origin "refs/heads/agent/$RESUME_RUN_ID/$role"; then
      git -C "$root" worktree add --detach "$city/work-$role" FETCH_HEAD
    else
      echo "Missing candidate branch for $role; refusing unsafe resume" >&2
      exit 1
    fi
  else
    git -C "$root" worktree add --detach "$city/work-$role" HEAD
  fi
  cp "$root/factory/gascity/worker-prompt.md" "agents/$role/prompt.template.md"
  if test "$role" = coordinator; then cp "$root/factory/gascity/coordinator-prompt.md" "agents/$role/prompt.template.md"; fi
  minimum=0
  if test "$role" = coordinator; then minimum=1; fi
  cat > "agents/$role/agent.toml" <<TOML
scope = "city"
provider = "pocketgrid-opencode"
work_dir = "work-$role"
min_active_sessions = $minimum
max_active_sessions = 1
TOML
done
# Native work discovery and routing, not direct session prompts.
shutdown() {
  trap - EXIT INT TERM
  timeout 30 gc stop >/dev/null 2>&1 || true
  python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
  if test -n "${publish_token:-}"; then
    SWARM_PUBLISH_TOKEN="$publish_token" timeout 60 bash "$root/factory/publish_checkpoint.sh" "$city" "$root" || echo "Shutdown checkpoint failed"
  fi
}
trap shutdown EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# Do not intentionally pass the publishing token to Gas City agents.
publish_token="${SWARM_PUBLISH_TOKEN:-}"
unset SWARM_PUBLISH_TOKEN
gc start
gc status
gc sling --help
gc beads --help
gc hook --help
# Seed independent ready product work; coordinator owns subsequent delegation.
if test -z "${RESUME_RUN_ID:-}"; then
 for role in "${roles[@]:0:max}"; do
   case "$role" in coordinator|verifier-2|infrastructure) continue ;; esac
   task="$(grep -i "^$role:" "$root/factory/mission.md")"
   { printf "%s\n" "Initial product task: $role"; printf "%s\n" "$task"; printf "%s\n" "Claim native work, commit scoped source/tests, record exact SHA and test evidence. Do not modify workflows. Read factory/mission.md for constraints."; } | gc sling "$role" --stdin
 done
 { printf "%s\n" "Execute PocketGrid product mission; initial independent tasks already seeded. Inspect existing beads before delegating; do not duplicate them."; cat "$root/factory/gascity/coordinator-prompt.md"; printf "\n"; cat "$root/factory/mission.md"; } | gc sling coordinator --stdin
else
  # Restore is not delivery: wake the coordinator with the existing mission.
  # A native sling provides a durable wake-up task without replacing product assignments.
  printf '%s\n' "Resume checkpoint $RESUME_RUN_ID. Inspect existing Beads assignments and preserved worktrees. Resume unfinished product tasks, do not duplicate them. Verify worker delivery and independently review candidates." | gc sling coordinator --stdin
  # Existing assigned workers may already have sessions; explicitly request continuation.
  bd list --status in_progress --json > "$evidence/resume-assignments.json"
  while read -r role; do
    case "$role" in research-[12]|engineer-[1-4]|verifier-[12]|infrastructure) ;; *) continue ;; esac
    accepted=false
    for attempt in 1 2 3; do
      if curl --fail-with-body --silent --show-error --max-time 15 -X POST \
        -H 'X-GC-Request: pocketgrid-resume' -H 'Content-Type: application/json' \
        -d '{"message":"Resume your existing assigned product task using gc hook --claim --json. Inspect the preserved worktree, implement and test. Do not duplicate the assignment."}' \
        "http://127.0.0.1:8372/v0/city/pocketgrid-city/session/$role/submit" > "$evidence/resume-$role.json"; then
        accepted=true
        break
      fi
      sleep 5
    done
    echo "Resume delivery $role accepted=$accepted"
  done < <(jq -r '[.[] | .assignee // empty] | unique[]' "$evidence/resume-assignments.json")
fi
# Collect native state immediately and every minute; preserve a timeline.
deadline=$((SECONDS + 6000))
next_checkpoint=$((SECONDS + 600))
last_heads=""
while (( SECONDS < deadline )); do
  python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
  python3 "$root/factory/agent_progress.py" "$city" "$evidence" || echo "Agent progress collection failed"
  python3 "$root/factory/swarm_observe.py" "$evidence" || echo "Telemetry collection failed; swarm continues"
  if test -n "$publish_token" && test -f "$evidence/progress.json"; then
    SWARM_PUBLISH_TOKEN="$publish_token" python3 "$root/factory/publish_telemetry.py" "$evidence/progress.json" || echo "Live publication failed"
  fi
  heads="$(for role in "${roles[@]:0:max}"; do git -C "$city/work-$role" rev-parse HEAD; done)"
  if (( SECONDS >= next_checkpoint )) || { test -n "$last_heads" && test "$heads" != "$last_heads"; }; then
    SWARM_PUBLISH_TOKEN="$publish_token" bash "$root/factory/publish_checkpoint.sh" "$city" "$root" || echo "Checkpoint publication failed"
    next_checkpoint=$((SECONDS + 600))
  fi
  last_heads="$heads"
  # Conservative bounded recovery: preserve worktrees and native Beads assignments.
  mkdir -p "$evidence/acp"
  decision="$(python3 "$root/factory/recovery_policy.py" "$evidence/acp" "$evidence/recovery-policy.json")"
  action="$(jq -er .action <<< "$decision")"
  if test "$action" = stop; then
    echo "Recovery stopped: $decision"
    printf '%s\n' "$decision" > "$evidence/recovery-escalation.json"
    # Persist a native coordinator task without requesting further inference.
    timeout 20 bd create "Review halted swarm recovery" --assignee coordinator --description "$decision" --json > "$evidence/recovery-escalation-bead.json" || echo "Escalation bead creation failed; artifact retained"
    break
  elif test "$action" = restart; then
    echo "Bounded controller recovery: $decision"
    timeout 30 gc stop
    python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery"
    SWARM_PUBLISH_TOKEN="$publish_token" bash "$root/factory/publish_checkpoint.sh" "$city" "$root"
    sleep 30
    timeout 90 gc start
    while read -r role; do
      curl --fail-with-body --silent --show-error --max-time 15 -X POST \
        -H 'X-GC-Request: pocketgrid-recovery' -H 'Content-Type: application/json' \
        -d '{"message":"Resume existing assigned work using gc hook --claim --json. Inspect preserved worktree and test before committing. Do not create a replacement task."}' \
        "http://127.0.0.1:8372/v0/city/pocketgrid-city/session/$role/submit" || echo "Recovery prompt not accepted; native assignment retained"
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
SWARM_PUBLISH_TOKEN="$publish_token" bash "$root/factory/publish_checkpoint.sh" "$city" "$root"
trap - EXIT
unset OPENROUTER_API_KEY OPENCODE_CONFIG_CONTENT
