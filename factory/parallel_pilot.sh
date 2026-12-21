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
max_active_sessions = 4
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
base="$(git -C "$root" rev-parse HEAD)"
declare -A beads heads
for role in engineer-1 engineer-2; do
  mkdir -p "agents/$role"
  git -C "$root" worktree add --detach "$city/work-$role" "$base"
  cat > "agents/$role/agent.toml" <<TOML
scope = "city"
provider = "opencode"
work_dir = "work-$role"
min_active_sessions = 0
max_active_sessions = 1
TOML
done
capture() {
  python3 "$root/factory/recovery_snapshot.py" "$city" "$evidence/recovery" || true
  for role in engineer-1 engineer-2; do
    git -C "work-$role" format-patch --stdout "$base..HEAD" > "$evidence/$role.patch" || true
  done
}
trap 'timeout 30 gc stop || true; capture' EXIT
gc start
for role in engineer-1 engineer-2; do
  if [[ "$role" == engineer-1 ]]; then
    mission="Implement runtime/arm64_decode.py and factory/test_arm64_decode.py: decode MOVZ W/X and unconditional B immediate with signed PC-relative offset, reject unsupported words and invalid integers. Include known encodings 0x52800260 (movz w0,19), 0x528002e1 (movz w1,23), 0x14000000 (b self)."
  else
    mission="Implement runtime/macho_object.py and factory/test_macho_object.py: parse little-endian ARM64 Mach-O 64-bit MH_OBJECT header and bounded load commands, reject truncated, malformed and unsupported headers. Include synthetic valid and malformed fixtures. Do not implement executable loading yet."
  fi
  printf '%s\n' "$mission" 'Claim via gc hook --claim --json. Change only the two named files. Run focused tests, commit locally, then close the assigned bead with bd close. No push.' | gc sling "$role" --stdin | tee "$evidence/$role-sling.txt"
  beads[$role]="$(sed -nE 's/.*Slung ([a-zA-Z0-9-]+) → .*/\1/p' "$evidence/$role-sling.txt" | tail -1)"
  test -n "${beads[$role]}"
done
complete=false
for i in $(seq 1 100); do
  complete=true
  for role in engineer-1 engineer-2; do
    heads[$role]="$(git -C "work-$role" rev-parse HEAD)"
    if [[ "${heads[$role]}" == "$base" ]] || ! timeout 15 bd show "${beads[$role]}" --json | jq -e 'if type=="array" then .[0] else . end | .status=="closed"' >/dev/null; then complete=false; fi
  done
  if $complete; then break; fi
  if (( i % 6 == 0 )); then capture; fi
  sleep 10
done
gc stop
capture
trap - EXIT
$complete
git -C "$root" worktree add --detach "$RUNNER_TEMP/parallel-review" "$base"
for role in engineer-1 engineer-2; do
  if [[ "$role" == engineer-1 ]]; then module=arm64_decode; else module=macho_object; fi
  git -C "work-$role" diff --name-only "$base" "${heads[$role]}" | sort > "$evidence/$role-changed.txt"
  printf '%s\n' "factory/test_$module.py" "runtime/$module.py" | diff - "$evidence/$role-changed.txt"
  git -C "$RUNNER_TEMP/parallel-review" cherry-pick "${heads[$role]}"
done
(cd "$RUNNER_TEMP/parallel-review" && python3 -m unittest discover -s factory -p 'test_*.py') 2>&1 | tee "$evidence/review.txt"
