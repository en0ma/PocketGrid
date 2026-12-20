#!/usr/bin/env bash
# Publish committed agent work and native task state; never stage arbitrary files.
set -euo pipefail
city="$1"
root="$2"
[[ "${GITHUB_RUN_ID:-}" =~ ^[0-9]+$ ]]
if [[ "${POCKETGRID_LOCAL_TEST:-}" != 1 ]]; then
: "${SWARM_PUBLISH_TOKEN:?}"
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=http.https://github.com/.extraheader
export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$SWARM_PUBLISH_TOKEN" | base64 -w0)"
unset SWARM_PUBLISH_TOKEN
fi
for work in "$city"/work-*; do
  test -d "$work" || continue
  role="${work##*/work-}"
  [[ "$role" =~ ^(coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)$ ]] || continue
  git -C "$work" push origin "HEAD:refs/heads/agent/${GITHUB_RUN_ID}/$role"
done
db="$city/.gc/beads.json"
test -f "$db"
state="$(mktemp -d)"
trap 'rm -rf "$state"' EXIT
git -C "$root" fetch origin refs/heads/factory/state
git clone --quiet --no-checkout --shared "$root" "$state"
git -C "$state" checkout --quiet --detach "$(git -C "$root" rev-parse FETCH_HEAD)"
mkdir -p "$state/runs/$GITHUB_RUN_ID"
python3 - "$db" "$state/runs/$GITHUB_RUN_ID/beads.json" <<'PY'
import json,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
json.loads(raw)
Path(sys.argv[2]).write_bytes(raw)
PY
git -C "$state" add "runs/$GITHUB_RUN_ID/beads.json"
git -C "$state" -c user.name=PocketGrid -c user.email=pocketgrid@users.noreply.github.com commit -m "Checkpoint swarm $GITHUB_RUN_ID" || git -C "$state" diff --cached --quiet
git -C "$state" push "$(git -C "$root" remote get-url origin)" HEAD:refs/heads/factory/state
