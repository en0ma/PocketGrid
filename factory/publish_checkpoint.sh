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

state="$(mktemp -d)"
trap 'rm -rf "$state"' EXIT
git clone --quiet --single-branch --branch factory/state "$(git -C "$root" remote get-url origin)" "$state"
mkdir -p "$state/runs/$GITHUB_RUN_ID"
if [[ "${GC_BEADS:-file}" == bd ]]; then
  (cd "$city" && bd export --output "$state/runs/$GITHUB_RUN_ID/beads.jsonl")
  python3 - "$state/runs/$GITHUB_RUN_ID/beads.jsonl" <<'PY'
import json,sys
from pathlib import Path
rows=[json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()]
assert rows and all(isinstance(r,dict) and r.get("id") for r in rows)
PY
  git -C "$state" add "runs/$GITHUB_RUN_ID/beads.jsonl"
else
db="$city/.gc/beads.json"
python3 - "$db" "$state/runs/$GITHUB_RUN_ID/beads.json" <<'PY'
import json,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
json.loads(raw)
Path(sys.argv[2]).write_bytes(raw)
PY
git -C "$state" add "runs/$GITHUB_RUN_ID/beads.json"
fi
git -C "$state" -c user.name=PocketGrid -c user.email=pocketgrid@users.noreply.github.com commit -m "Checkpoint swarm $GITHUB_RUN_ID" || git -C "$state" diff --cached --quiet
git -C "$state" push "$(git -C "$root" remote get-url origin)" HEAD:refs/heads/factory/state

failed=0
for work in "$city"/work-*; do
  test -d "$work" || continue
  role="${work##*/work-}"
  [[ "$role" =~ ^(coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)$ ]] || continue
  if [[ "$(git -C "$work" rev-parse HEAD)" == "$(git -C "$root" rev-parse HEAD)" ]]; then continue; fi
  git -C "$work" push origin "HEAD:refs/heads/agent/${GITHUB_RUN_ID}/$role" || { echo "Candidate push failed: $role"; failed=1; }
done

exit "$failed"
