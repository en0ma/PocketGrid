"""Find the pinned historical checkpoint without needing the expiring old artifact."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil
from production_recovery import pinned_checkpoint, CHECKPOINT


def recover(destination, requested, repo):
    try:
        pinned_checkpoint(destination)
        return
    except (OSError, ValueError):
        pass
    if requested:
        if not requested.isdigit():
            raise ValueError("invalid archived review run")
        candidates = [requested]
    else:
        runs = json.loads(subprocess.check_output(
            ["gh", "api", "repos/"+repo+"/actions/workflows/deterministic-recovery.yml/runs?status=success&per_page=20"],
            text=True, timeout=60))
        candidates = [str(r["id"]) for r in runs["workflow_runs"]]
    for run in candidates:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            try:
                subprocess.check_call(["gh", "run", "download", run, "--repo", repo, "--name",
                                       "deterministic-recovery-review", "--dir", tmp], timeout=90)
                cp = pinned_checkpoint(path/"release-source")
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
            destination.mkdir(parents=True, exist_ok=True)
            target = destination/"checkpoints"/CHECKPOINT
            if target.exists():
                raise ValueError("Partial historical source exists; refusing overwrite")
            target.parent.mkdir(exist_ok=True)
            shutil.copytree(cp, target)
            pinned_checkpoint(destination)
            print("Recovered immutable historical checkpoint from review", run)
            return
    raise ValueError("No digest-pinned historical source available")


if __name__ == "__main__":
    recover(Path(sys.argv[1]), os.environ.get("ARCHIVED_REVIEW_RUN_ID",""), os.environ["GITHUB_REPOSITORY"])
