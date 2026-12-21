#!/usr/bin/env bash
set -euo pipefail
root="$1"; city="$2"; evidence="$3"; run="$4"; publish_token="$5"
cd "$city"
prior="$RUNNER_TEMP/resume-evidence"
# A retry must reuse the original task; never silently create a replacement.
if test -f "$prior/reconciliation-delivery.json"; then
  cp "$prior/reconciliation-delivery.json" "$evidence/reconciliation-delivery.json"
  task="$(cat "$prior/reconciliation-task-id")"
  [[ "$task" =~ ^[a-zA-Z0-9_-]+$ ]]
  timeout 15 bd show "$task" --json > "$evidence/reconciliation-task.json"
else
  # Explicitly refuse an incomplete retry with missing delivery evidence.
  test ! -f "$prior/reconciliation-before.json"
  title="Reconcile recovered ledger $run"
  timeout 20 bd create "$title" --assignee coordinator --description "$(cat agents/coordinator/prompt.template.md)" --json > "$evidence/reconciliation-task.json"
  task="$(jq -er 'if type=="array" then .[0].id else .id end' "$evidence/reconciliation-task.json")"
  [[ "$task" =~ ^[a-zA-Z0-9_-]+$ ]]
  printf '%s\n' "$task" > "$evidence/reconciliation-task-id"
  timeout 20 gc sling coordinator "$task" --json > "$evidence/reconciliation-delivery.json"
fi
printf '%s\n' "$task" > "$evidence/reconciliation-task-id"
jq -n --arg message "Reconcile using existing bead $task and startup prompt. Write acknowledgement and completion marker. Do not delegate." '{message:$message}' > "$RUNNER_TEMP/reconciliation-nudge.json"
ack() {
  test -f "$city/reconciliation-ack.json" &&
    jq -e --arg run "$run" '(.run_id|tostring) == $run' "$city/reconciliation-ack.json" >/dev/null 2>&1
}
# No potentially long telemetry or checkpoint commands during acknowledgement.
ack_deadline=$((SECONDS + 120))
next_nudge=0
while ! ack; do
  if (( SECONDS >= ack_deadline )); then
    echo "Coordinator acknowledgement timed out; workers remain held"
    exit 1
  fi
  if (( SECONDS >= next_nudge )); then
    remaining=$((ack_deadline - SECONDS))
    (( remaining > 0 )) || exit 1
    timeout "$remaining" curl --fail-with-body --silent --show-error --max-time 10 -X POST -H 'X-GC-Request: pocketgrid-reconciliation' -H 'Content-Type: application/json' --data-binary @"$RUNNER_TEMP/reconciliation-nudge.json" http://127.0.0.1:8372/v0/city/pocketgrid-city/session/coordinator/submit > "$evidence/reconciliation-nudge.json" || true
    next_nudge=$((SECONDS + 30))
  fi
  sleep 2
done
cp "$city/reconciliation-ack.json" "$evidence/reconciliation-ack.json"
deadline=$((SECONDS + 780))
next_observe=0
next_checkpoint=0
while (( SECONDS < deadline )); do
  if test -f "$city/reconciliation-complete.json" && python3 "$root/factory/reconciliation_gate.py" verify "$city" "$evidence" "$run"; then
    exit 0
  fi
  echo "Waiting for valid coordinator completion"
  if (( SECONDS >= next_observe )); then
    timeout 15 gc status > "$evidence/live-status.txt" 2>&1 || true
    timeout 20 python3 "$root/factory/agent_progress.py" "$city" "$evidence" || true
    timeout 20 python3 "$root/factory/swarm_observe.py" "$evidence" || true
    if test -n "$publish_token" && test -f "$evidence/progress.json"; then
      SWARM_PUBLISH_TOKEN="$publish_token" timeout 20 python3 "$root/factory/publish_telemetry.py" "$evidence/progress.json" || true
    fi
    next_observe=$((SECONDS + 60))
  fi
  if (( SECONDS >= next_checkpoint )); then
    timeout 60 bash "$root/factory/artifact_checkpoint.sh" "$city" "$root" "$evidence" || echo "Periodic reconciliation checkpoint failed"
    next_checkpoint=$((SECONDS + 120))
  fi
  sleep 2
done
echo "Reconciliation timed out; workers remain held"
exit 1
