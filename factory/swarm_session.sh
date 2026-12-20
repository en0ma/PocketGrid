#!/usr/bin/env bash
set -euo pipefail
: "${OPENROUTER_API_KEY:?missing OpenRouter key}"
root="$GITHUB_WORKSPACE"
city="$RUNNER_TEMP/pocketgrid-city"
evidence="$RUNNER_TEMP/swarm-evidence"
mkdir -p "$evidence"
export GC_BEADS=file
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
from model_router import choose
with urllib.request.urlopen("https://openrouter.ai/api/v1/models",timeout=30) as r: catalog=json.load(r)["data"]
eligible=[]
for m in catalog:
    try:
        if not m["id"].endswith(":free") and all(Decimal(m["pricing"][k])>0 for k in ("prompt","completion")): eligible.append(m)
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
max="$(jq -er '.max_agents | select(. >= 1 and . <= 10)' "$root/factory/config.json")"
cat > "$RUNNER_TEMP/pocketgrid.toml" <<TOML
[workspace]
provider = "pocketgrid-opencode"
max_active_sessions = $max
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
roles=(coordinator research-1 research-2 engineer-1 engineer-2 engineer-3 engineer-4 verifier-1 verifier-2 infrastructure)
for role in "${roles[@]:0:max}"; do
  mkdir -p "agents/$role"
  git -C "$root" worktree add --detach "$city/work-$role" HEAD
  cat > "agents/$role/agent.toml" <<TOML
scope = "city"
provider = "pocketgrid-opencode"
work_dir = "work-$role"
min_active_sessions = 1
max_active_sessions = 1
TOML
done
trap 'gc stop >/dev/null 2>&1 || true' EXIT
gc start
sleep 20
gc status
submit() {
  local role="$1" message="$2"
  jq -nc --arg message "$message" '{message:$message}' | curl --fail --silent --show-error --max-time 60 -X POST -H 'X-GC-Request: pocketgrid-swarm' -H 'Content-Type: application/json' -d @- "http://127.0.0.1:8372/v0/city/pocketgrid-city/session/$role/submit" >/dev/null
}
for role in "${roles[@]:0:max}"; do
  submit "$role" "You are PocketGrid swarm role $role. Read AGENTS.md, ROADMAP.md and factory/backlog.json. Inspect the current implementation and use normal OpenCode tools. For this initial coordinated session, produce a role-specific engineering assessment and one actionable task proposal in SWARM_REPORT.md. Coordinate through Gas City Beads where supported; inspect gc help before using commands. Do not change existing tests, workflows, credentials or remote refs. Do not publish. Finish by writing SWARM_DONE in your own workspace." &
done
wait
# Observe completion and checkpoint counts without publishing raw agent output.
for i in $(seq 1 10); do
  sleep 600
  count=0
  for role in "${roles[@]:0:max}"; do
    if test -f "$city/work-$role/SWARM_DONE"; then count=$((count+1)); fi
  done
  jq -nc --argjson completed "$count" --argjson total "$max" --argjson interval "$i" '{completed:$completed,total:$total,interval:$interval}' > "$evidence/progress.json"
  if test "$count" -eq "$max"; then break; fi
done
gc stop
trap - EXIT
unset OPENROUTER_API_KEY OPENCODE_CONFIG_CONTENT
test "$count" -eq "$max"
