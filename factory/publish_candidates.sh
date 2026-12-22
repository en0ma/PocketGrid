#!/usr/bin/env bash
set -euo pipefail
city="$1"
root="$2"
[[ "${GITHUB_RUN_ID:-}" =~ ^[0-9]+$ ]]
: "${SWARM_PUBLISH_TOKEN:?}"
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=http.https://github.com/.extraheader
export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$SWARM_PUBLISH_TOKEN" | base64 -w0)"
export GH_TOKEN="$SWARM_PUBLISH_TOKEN"
unset SWARM_PUBLISH_TOKEN
export CANDIDATE_PR_EVIDENCE="$city/candidate-prs.jsonl"
base="$(git -C "$root" rev-parse HEAD)"
failed=0
ledger="$(mktemp)"
trap 'rm -f "$ledger"' EXIT
(cd "$city" && bd export --output "$ledger") || exit 1
for work in "$city"/work-* "$city"/tasks/pc-*; do
  test -d "$work" || continue
  owned=""
  if [[ "$work" == "$city"/tasks/* ]]; then
    owned="${work##*/}"
    [[ "$owned" =~ ^pc-[a-z0-9]+(\.[0-9]+)*$ ]] || exit 1
    role="coordinator"
  else
    role="${work##*/work-}"
    [[ "$role" =~ ^(coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)$ ]] || continue
  fi
  test ! -L "$work"
  head="$(git -C "$work" rev-parse HEAD)"
  [[ "$head" != "$base" ]] || continue
  if ! git -C "$work" merge-base "$base" "$head" >/dev/null; then
    echo "Candidate ancestry rejected: $role"; failed=1; continue
  fi
  if test -n "$(git -C "$work" log --format= --name-only "$base..$head" -- .github/workflows)"; then
    echo "Workflow changes require separate review: $role"; failed=1; continue
  fi
  if ! git -C "$work" log --format= --patch "$base..$head" | PYTHONPATH="$root/factory" python3 -c 'import sys; from recovery_snapshot import SECRET; sys.exit(bool(SECRET.search(sys.stdin.buffer.read())))'; then
    echo "Candidate scan rejected: $role"; failed=1; continue
  fi
  ref="refs/heads/agent/$GITHUB_RUN_ID/$role"
  task="$(python3 "$root/factory/task_candidate.py" "$work" "$base" "$head" "$ledger")" || task=""
  if [[ -n "$owned" && "$owned" != "$task" ]]; then
    echo "Task attribution mismatch: $owned"; failed=1; continue
  fi
  if test -n "$task"; then
    ref="refs/heads/agent/tasks/$task"
  fi
  # Reuse only an immediate predecessor's open PR and fast-forwardable ref.
  if [[ -z "$task" && "${RESUME_RUN_ID:-}" =~ ^[0-9]+$ ]]; then
    prior="agent/$RESUME_RUN_ID/$role"
    if git -C "$work" fetch origin "refs/heads/$prior" >/dev/null 2>&1 &&
       git -C "$work" merge-base --is-ancestor FETCH_HEAD "$head" &&
       python3 "$root/factory/candidate_pr.py" --exists "$prior" "$head"; then
      ref="refs/heads/$prior"
    fi
  fi
  if git -C "$work" merge-base --is-ancestor "$head" "$base"; then
    continue
  fi
  if ! git -C "$work" push origin "$head:$ref"; then
    # Never force-update an existing candidate. Preserve the exact divergent SHA separately.
    if test -n "$owned"; then
      echo "Task branch diverged: $owned; checkpoint retained"; failed=1; continue
    fi
    fallback="refs/heads/agent/$GITHUB_RUN_ID/$role-candidate-$head"
    git -C "$work" push origin "$head:$fallback" || { echo "Candidate push failed: $role"; failed=1; continue; }
    echo "Candidate preserved on alternate ref: $fallback"
    ref="$fallback"
  fi
  if ! python3 "$root/factory/candidate_pr.py" "${ref#refs/heads/}" "$head"; then
    echo "Candidate PR publication failed: $role (branch preserved)"
    failed=1
  fi
done
exit "$failed"
