#!/usr/bin/env bash
set -euo pipefail
: "${OPENROUTER_API_KEY:?missing OpenRouter key}"
export GC_BEADS=file
root="$GITHUB_WORKSPACE"
city="$RUNNER_TEMP/pocketgrid-city"
evidence="$RUNNER_TEMP/pilot-evidence"
mkdir -p "$evidence"
# Select a priced tool-capable model using the existing router.
model="$(PYTHONPATH="$root/factory" python3 - <<'PY'
import json,urllib.request
from decimal import Decimal
from model_router import choose
with urllib.request.urlopen("https://openrouter.ai/api/v1/models",timeout=30) as r:
    catalog=json.load(r)["data"]
eligible=[]
for m in catalog:
    try:
        if not m["id"].endswith(":free") and all(Decimal(m["pricing"][k])>0 for k in ("prompt","completion")):
            eligible.append(m)
    except (KeyError,TypeError,ArithmeticError): pass
print(choose(eligible,{},0.05)[0])
PY
)"
printf '%s\n' "$model" > "$evidence/model.txt"
export OPENCODE_CONFIG_CONTENT="$(python3 - "$model" <<'PY'
import json,sys
print(json.dumps({"model":"openrouter/"+sys.argv[1],"permission":{"*":"allow"},"share":"disabled"}))
PY
)"
cat > "$RUNNER_TEMP/pocketgrid.toml" <<'TOML'
[workspace]
provider = "pocketgrid-opencode"
max_active_sessions = 1
[beads]
provider = "file"
[session]
provider = "acp"
[providers.pocketgrid-opencode]
base = ""
command = "opencode"
args = ["acp"]
prompt_mode = "none"
supports_acp = true
TOML
gc init "$city" --file "$RUNNER_TEMP/pocketgrid.toml" --no-start
cd "$city"
mkdir -p agents/engineer work
git -C "$root" archive HEAD | tar -x -C work
cat > agents/engineer/agent.toml <<'TOML'
scope = "city"
provider = "pocketgrid-opencode"
work_dir = "work"
min_active_sessions = 1
max_active_sessions = 1
TOML
# Trusted oracle outside the agent's working directory.
cat > "$RUNNER_TEMP/pilot_oracle.py" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/"runtime"))
from clamp import clamp
for lo in range(-5,6):
    for hi in range(lo,6):
        for x in range(-10,11):
            assert clamp(x,lo,hi)==min(max(x,lo),hi)
print("1386 oracle cases passed")
PY
trap 'gc stop >/dev/null 2>&1 || true' EXIT
gc start
for i in $(seq 1 45); do
  if curl -fsS http://127.0.0.1:8372/health >/dev/null; then break; fi
  sleep 2
done
sleep 10
gc status
curl --fail --silent --show-error --max-time 60 -X POST \
  -H 'X-GC-Request: pocketgrid-pilot' -H 'Content-Type: application/json' \
  -d '{"message":"Implement runtime/clamp.py with clamp(value, lower, upper), inclusive bounds for ordered numeric limits. Add unit tests in factory/test_clamp.py. Use your normal coding tools, run tests, diagnose and repair failures. Do not modify existing tests or workflows. Do not access credentials. Finish by writing PILOT_DONE containing done in the workspace root."}' \
  http://127.0.0.1:8372/v0/city/pocketgrid-city/session/engineer/submit >/dev/null
for i in $(seq 1 90); do
  if test -f work/PILOT_DONE; then break; fi
  sleep 5
done
test -f work/PILOT_DONE
gc stop
trap - EXIT
# Remove credentials before running candidate code.
unset OPENROUTER_API_KEY OPENCODE_CONFIG_CONTENT
python3 "$RUNNER_TEMP/pilot_oracle.py" "$city/work" | tee "$evidence/oracle.txt"
cd "$city/work"
python3 -m unittest discover -s factory -p 'test_*.py' > "$evidence/tests.txt" 2>&1
# Do not publish arbitrary agent files or logs from a credential-bearing run.
echo "Native Gas City agent completed pilot and passed tests" >> "$GITHUB_STEP_SUMMARY"
