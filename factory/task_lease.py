"""Cooperative leases, not authentication or an OS security boundary."""
import fcntl
import json
import os
import re
from pathlib import Path
from task_candidate import TASK

OWNER = re.compile(r"(?:coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)")

def change(city, task, owner, *, release=False):
    if not TASK.fullmatch(task) or not OWNER.fullmatch(owner):
        raise ValueError("invalid lease identity")
    city = Path(city).resolve()
    fd = os.open(city / ".task-leases.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = city / "task-leases.json"
        if path.is_symlink():
            raise ValueError("unsafe lease registry")
        leases = json.loads(path.read_text()) if path.exists() else {}
        current = leases.get(task)
        if current is not None and current != owner:
            raise ValueError("task already leased to " + current)
        if release:
            if current != owner:
                raise ValueError("cannot release unowned task")
            del leases[task]
        else:
            leases[task] = owner
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w",dir=city,delete=False) as out:
            json.dump(leases,out,sort_keys=True)
            tmp=Path(out.name)
        tmp.replace(path)

if __name__ == "__main__":
    import sys
    city,task,owner,*flags=sys.argv[1:]
    if flags not in ([],["--release"]):
        raise ValueError("invalid operation")
    change(city,task,owner,release=bool(flags))
