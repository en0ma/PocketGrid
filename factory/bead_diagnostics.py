"""Persist task identifiers and lifecycle metadata, not task descriptions."""
import json
import re
import sys

def summarize(raw):
    rows = raw if isinstance(raw, list) else raw.get("beads", raw.get("issues", []))
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        item = {}
        for key in ("id", "status", "assignee", "issue_type"):
            value = row.get(key)
            if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:/-]{1,100}", value):
                item[key] = value
        if "id" in item:
            out.append(item)
    return out

if __name__ == "__main__":
    print(json.dumps(summarize(json.load(sys.stdin)), indent=2))
