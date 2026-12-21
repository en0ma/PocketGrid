#!/usr/bin/env bash
# INF checkpoint collector: per-role worktree HEAD SHAs + beads/session/status snapshots.
set -u
CITY=/home/runner/work/_temp/pocketgrid-city
OUT="$CITY/work-infrastructure/infra/checkpoints"
LABEL="${1:-manual}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="$OUT/${TS}-${LABEL}.json"
TMPD="$(mktemp -d)"
trap 'rm -rf "$TMPD"' EXIT

roles="coordinator engineer-1 engineer-2 engineer-3 engineer-4 research-1 research-2 verifier-1 verifier-2 infrastructure"

python3 - "$CITY" "$TMPD" "$TS" "$LABEL" "$FILE" $roles <<'PYEOF'
import json, subprocess, sys, os
city, tmpd, ts, label, outfile = sys.argv[1:6]
roles = sys.argv[6:]

def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
    except Exception as e:
        return f"__error__ {e}"

wt = {}
for r in roles:
    d = os.path.join(city, "work-" + r)
    head = run(["git", "-C", d, "rev-parse", "HEAD"]).strip()
    branch = run(["git", "-C", d, "symbolic-ref", "--short", "HEAD"]).strip() or "detached"
    subj = run(["git", "-C", d, "log", "-1", "--format=%s"]).strip()
    st = run(["git", "-C", d, "status", "--porcelain"])
    dirty = [l for l in st.splitlines()
             if l.strip() and not (l[3:].startswith(".opencode/") or l[3:].startswith("work-"))]
    wt[r] = {"head": head, "branch": branch, "subject": subj, "dirty_entries": dirty[:20]}

def loadjson(raw, default):
    try:
        return json.loads(raw)
    except Exception:
        return default

GCBIN = os.environ.get("GC_BIN", "/home/runner/work/_temp/gc-bin/gc")
beads_raw = run([GCBIN, "beads", "list", "--format=json", "--all"])
sess_raw = run([GCBIN, "session", "list", "--json", "--state", "all"])
status_raw = run([GCBIN, "status"])
costs_raw = ""
usage = os.path.join(city, ".gc", "usage.jsonl")
if os.path.exists(usage):
    costs_raw = open(usage).read()

doc = {
    "captured_at": ts,
    "label": label,
    "worktrees": wt,
    "beads": loadjson(beads_raw, {"__error": beads_raw[:200]}),
    "sessions": loadjson(sess_raw, {"__error": sess_raw[:200]}),
    "status_text": status_raw,
    "costs_usage_jsonl": costs_raw,
}
with open(outfile, "w") as f:
    json.dump(doc, f, indent=1, sort_keys=False)
print(outfile)
PYEOF
