"""Allocate persistent task worktrees without resetting existing work."""
import re
import subprocess
from pathlib import Path
from task_candidate import TASK

def allocate(root, city, task, base):
    if not TASK.fullmatch(task) or not re.fullmatch(r"[0-9a-f]{40}",base):
        raise ValueError("invalid task or base")
    root, city = Path(root).resolve(), Path(city).resolve()
    parent = city / "tasks"
    if parent.is_symlink():
        raise ValueError("unsafe task directory")
    parent.mkdir(exist_ok=True)
    target = parent / task
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
    if target.is_symlink():
        raise ValueError("unsafe worktree")
    if target.exists():
        registered = git("worktree","list","--porcelain").splitlines()
        if "worktree "+str(target) not in registered:
            raise ValueError("unregistered task directory")
        return target
    git("worktree","add","--detach",str(target),base)
    return target

if __name__ == "__main__":
    import sys
    print(allocate(*sys.argv[1:]))
