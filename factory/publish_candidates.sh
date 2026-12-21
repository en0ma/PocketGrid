#!/usr/bin/env bash
set -euo pipefail
city="$1"
root="$2"
[[ "${GITHUB_RUN_ID:-}" =~ ^[0-9]+$ ]]
: "${SWARM_PUBLISH_TOKEN:?}"
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=http.https://github.com/.extraheader
export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$SWARM_PUBLISH_TOKEN" | base64 -w0)"
unset SWARM_PUBLISH_TOKEN
base="${POCKETGRID_SESSION_BASE:-$(git -C "$root" rev-parse HEAD)}"
failed=0
for work in "$city"/work-*; do
  test -d "$work" || continue
  role="${work##*/work-}"
  [[ "$role" =~ ^(coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)$ ]] || continue
  head="$(git -C "$work" rev-parse HEAD)"
  [[ "$head" != "$base" ]] || continue
  if ! git -C "$work" merge-base --is-ancestor "$base" "$head"; then
    echo "Candidate ancestry rejected: $role"; failed=1; continue
  fi
  if test -n "$(git -C "$work" log --format= --name-only "$base..$head" -- .github/workflows)"; then
    echo "Workflow changes require separate review: $role"; failed=1; continue
  fi
  if ! git -C "$work" log --format= --patch "$base..$head" | PYTHONPATH="$root/factory" python3 -c 'import sys; from recovery_snapshot import SECRET; sys.exit(bool(SECRET.search(sys.stdin.buffer.read())))'; then
    echo "Candidate scan rejected: $role"; failed=1; continue
  fi
  git -C "$work" push origin "$head:refs/heads/agent/$GITHUB_RUN_ID/$role" || { echo "Candidate push failed: $role"; failed=1; }
done
exit "$failed"
