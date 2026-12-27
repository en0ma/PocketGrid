"""Restore immutable periodic artifacts if the final aggregate was unavailable."""
import re
import shutil
import sys
from pathlib import Path
from select_checkpoint import select

def collect(source, dest):
    dest.mkdir(parents=True,exist_ok=True)
    for artifact in sorted(source.glob("swarm-checkpoint-*")):
        match = re.fullmatch(r"swarm-checkpoint-\d+-(\d{8}T\d{6}-\d+)",artifact.name)
        if not match or artifact.is_symlink() or not artifact.is_dir():
            raise ValueError("invalid periodic artifact")
        target=dest/match[1]
        if target.exists():
            if (target/"SHA256SUMS").read_bytes() != (artifact/"SHA256SUMS").read_bytes():
                raise ValueError("conflicting checkpoint artifact")
            continue
        if any(p.is_symlink() for p in artifact.rglob("*")):
            raise ValueError("unsafe checkpoint artifact")
        shutil.copytree(artifact,target)
    return select(dest)

if __name__=="__main__":
    print(collect(Path(sys.argv[1]),Path(sys.argv[2])))
