"""Claim native work and return its persistent checkout; no shell evaluation."""
import json
import os
import subprocess
from pathlib import Path
from task_worktree import allocate

def claim(root, city, base):
    raw = subprocess.check_output(["gc","hook","--claim","--json"],text=True)
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("unexpected native hook response")
    if result.get("action") != "work":
        return result
    task = result["bead_id"]
    result["worktree"] = str(allocate(root,city,task,base))
    return result

if __name__ == "__main__":
    print(json.dumps(claim(os.environ["POCKETGRID_ROOT"],os.environ["POCKETGRID_CITY"],os.environ["POCKETGRID_SESSION_BASE"])))
