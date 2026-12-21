#!/usr/bin/env bash
set -euo pipefail
root="$GITHUB_WORKSPACE"
city="$RUNNER_TEMP/pocketgrid-pilot"
evidence="$RUNNER_TEMP/swarm-evidence"
mkdir -p "$evidence"
export PILOT_EVIDENCE="$evidence"
export GC_BEADS=bd
python3 - <<'PY'
import json, os, urllib.request
from decimal import Decimal
req=urllib.request.Request("https://openrouter.ai/api/v1/key",headers={"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]})
with urllib.request.urlopen(req,timeout=30) as r: remaining=json.load(r)["data"]["limit_remaining"]
assert remaining is not None and Decimal(0)<Decimal(str(remaining))<=Decimal(5), "Dedicated bounded key required"
PY
model="$(PYTHONPATH="$root/factory" python3 - <<'PY'
import json,urllib.request
from model_router import choose_curated
with urllib.request.urlopen("https://openrouter.ai/api/v1/models",timeout=30) as r: catalog=json.load(r)["data"]
print(choose_curated([m for m in catalog if not m["id"].endswith(":free")],0.05)[0])
PY
)"
printf '%s\n' "$model" > "$evidence/model.txt"
export OPENCODE_CONFIG_CONTENT="$(python3 - "$model" <<'PY'
import json,sys
print(json.dumps({"model":"openrouter/"+sys.argv[1],"permission":{"*":"allow"},"share":"disabled"}))
PY
)"
cat > "$RUNNER_TEMP/pilot.toml" <<'TOML'
[workspace]
provider = "opencode"
max_active_sessions = 2
[beads]
provider = "bd"
[session]
provider = "acp"
[providers.opencode]
base = "builtin:opencode"
TOML
dolt config --global --add user.name 'PocketGrid CI'
dolt config --global --add user.email '41898282+github-actions[bot]@users.noreply.github.com'
gc init "$city" --file "$RUNNER_TEMP/pilot.toml" --no-start
cd "$city"
mkdir -p agents/engineer
git -C "$root" worktree add --detach "$city/work-engineer" HEAD
cat > agents/engineer/agent.toml <<'TOML'
scope = "city"
provider = "opencode"
work_dir = "work-engineer"
min_active_sessions = 0
max_active_sessions = 1
TOML
capture() {
  timeout 15 gc status > "$evidence/status.txt" 2>&1 || true
  timeout 15 gc beads list --format=json | python3 "$root/factory/bead_diagnostics.py" > "$evidence/beads-summary.json" || true
  git -C "$city/work-engineer" status --short > "$evidence/worktree-status.txt" || true
  python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
}
trap 'capture; timeout 30 gc stop || true' EXIT
gc start
printf '%s\n' 'Implement bounded little-endian u16 access in runtime/guest_memory.py' 'Claim your native task using gc hook --claim --json. Add load_u16/store_u16 and focused tests in factory/test_guest_memory.py. Preserve existing behavior. Run tests, commit locally, close your bead only after success. No other changes, no push.' | gc sling engineer --stdin | tee "$evidence/sling.txt"
base="$(git -C "$root" rev-parse HEAD)"
candidate=""
bead="$(sed -nE 's/.*Slung ([a-zA-Z0-9-]+) → engineer.*/\1/p' "$evidence/sling.txt" | tail -1)"
test -n "$bead"
closed=false
for i in $(seq 1 60); do
  candidate="$(git -C work-engineer rev-parse HEAD)"
  if test "$candidate" != "$base"; then
    if bd show "$bead" --json | jq -e 'if type=="array" then .[0] else . end | .status=="closed"' >/dev/null; then
      closed=true
      break
    fi
  fi
  if (( i % 6 == 0 )); then capture; cat "$evidence/status.txt"; fi
  sleep 10
done
capture
gc stop
trap - EXIT
candidate="$(git -C work-engineer rev-parse HEAD)"
if test "$candidate" != "$base"; then
  git -C work-engineer format-patch --stdout "$base..$candidate" > "$evidence/unaccepted-candidate.patch"
fi
test "$candidate" != "$base"
test "$closed" = true
git -C work-engineer diff --name-only "$base" "$candidate" > "$evidence/changed.txt"
python3 - "$evidence/changed.txt" <<'PY'
import sys
from pathlib import Path
assert set(Path(sys.argv[1]).read_text().splitlines())=={"runtime/guest_memory.py","factory/test_guest_memory.py"}
PY
git -C "$root" worktree add --detach "$RUNNER_TEMP/pilot-review" "$candidate"
(cd "$RUNNER_TEMP/pilot-review" && python3 -m unittest discover -s factory -p 'test_*.py') 2>&1 | tee "$evidence/review.txt"
(cd "$RUNNER_TEMP/pilot-review" && python3 - <<'PY'
from runtime.guest_memory import GuestMemory
m=GuestMemory(8)
m.store_u16(1,0x1234)
assert m.read(1,2)==bytes.fromhex("3412")
assert m.load_u16(1)==0x1234
PY
)
git -C work-engineer format-patch --stdout "$base..$candidate" > "$evidence/candidate.patch"
printf '%s\n' "$candidate" > "$evidence/candidate.txt"
