"""Conservative recovery decisions from sanitized ACP events."""
import json
import re
import sys
from pathlib import Path

TRANSIENT = {"rate_limit", "timeout", "provider"}
FATAL = {"authentication", "budget"}
ROLE = re.compile(r"work-(coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)-[0-9]+\.jsonl")

def decide(directory, state):
    events = []
    for path in sorted(Path(directory).glob("*.jsonl")):
        match = ROLE.fullmatch(path.name)
        if not match:
            continue
        rows = path.read_text().splitlines()
        offset = state["offsets"].get(path.name, 0)
        for line in rows[offset:]:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("direction") == "from_agent" and "error_category" in row:
                events.append((match[1], row["error_category"]))
        state["offsets"][path.name] = len(rows)
    if any(category in FATAL for _, category in events):
        state["stop_reason"] = "permanent_error"
        state["affected_roles"] = sorted({role for role, category in events if category in FATAL})
        return "stop", []
    roles = sorted({role for role, category in events if category in TRANSIENT})
    if not roles:
        return "continue", []
    if state["restarts"] >= 3 or any(state["attempts"].get(role, 0) >= 2 for role in roles):
        state["stop_reason"] = "retry_exhausted"
        state["affected_roles"] = roles
        return "stop", []
    state["restarts"] += 1
    for role in roles:
        state["attempts"][role] = state["attempts"].get(role, 0) + 1
    return "restart", roles

def main():
    directory, filename = map(Path, sys.argv[1:])
    state = json.loads(filename.read_text()) if filename.exists() else {"offsets": {}, "attempts": {}, "restarts": 0}
    action, roles = decide(directory, state)
    tmp = filename.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    tmp.replace(filename)
    print(json.dumps({"action": action, "roles": roles, "reason": state.get("stop_reason") if action == "stop" else None, "affected_roles": state.get("affected_roles", []) if action == "stop" else []}))

if __name__ == "__main__":
    main()
