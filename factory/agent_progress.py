"""Record per-role Git activity without exporting prompts, credentials or file contents."""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROLE = re.compile(r"coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure")

def collect(city):
    result = {}
    for work in sorted(Path(city).glob("work-*")):
        role = work.name[5:]
        if not ROLE.fullmatch(role) or not work.is_dir():
            continue
        def git(*args):
            return subprocess.check_output(["git", "-C", str(work), *args],
                                           timeout=10, text=True, stderr=subprocess.DEVNULL)
        head = git("rev-parse", "HEAD").strip()
        if not re.fullmatch(r"[0-9a-f]{40,64}", head):
            raise ValueError("invalid commit")
        status = git("status", "--porcelain=v1", "-z")
        result[role] = {"head": head, "dirty": bool(status)}
    return {"timestamp": datetime.now(timezone.utc).isoformat(), "agents": result}

if __name__ == "__main__":
    row = collect(sys.argv[1])
    with (Path(sys.argv[2]) / "agent-progress.jsonl").open("a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(row, sort_keys=True), flush=True)
