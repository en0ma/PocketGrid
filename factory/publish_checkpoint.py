"""Publish committed checkpoint objects without checking out or executing agent code."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from candidate_pr import publish, dispatch_verification
from recovery_snapshot import SECRET
from select_checkpoint import select
from task_candidate import TASK, candidate

SHA = re.compile(r"[0-9a-f]{40}")
ROLE = re.compile(r"coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure")


def git(repo, *args, **kwargs):
    return subprocess.check_output(["git", "-C", str(repo), *args], timeout=120, **kwargs)


def validate(repo, checkpoint, expected_base):
    base = (checkpoint / "base").read_text().strip()
    if not SHA.fullmatch(base) or base != expected_base:
        raise ValueError("checkpoint base does not match trusted workflow")
    ledger = (checkpoint / "beads.jsonl").read_bytes()
    if SECRET.search(ledger):
        raise ValueError("credential in ledger")
    ids = {json.loads(line)["id"] for line in ledger.splitlines() if line.strip()}
    results = {}
    for record in sorted(checkpoint.glob("*.head")):
        role = record.stem
        owned = role.removeprefix("task-") if role.startswith("task-") else None
        if not (TASK.fullmatch(owned) if owned else ROLE.fullmatch(role)):
            raise ValueError("invalid checkpoint role")
        head = record.read_text().strip()
        if not SHA.fullmatch(head):
            raise ValueError("invalid head")
        bundle = checkpoint / (role + ".bundle")
        if bundle.exists():
            git(repo, "bundle", "verify", str(bundle))
            git(repo, "-c", "protocol.file.allow=always", "fetch", "--no-tags", str(bundle), "HEAD")
            if git(repo, "rev-parse", "FETCH_HEAD", text=True).strip() != head:
                raise ValueError("bundle HEAD mismatch")
        git(repo, "cat-file", "-e", head + "^{commit}")
        if subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", head, base]).returncode == 0:
            continue
        git(repo, "merge-base", base, head)
        if git(repo, "log", "--format=", "--name-only", "-m", base+".."+head, "--", ".github/workflows"):
            raise ValueError("candidate modifies workflows")
        if SECRET.search(git(repo, "log", "--format=%B", "--patch", "-m", "--no-ext-diff", "--no-textconv", base+".."+head)):
            raise ValueError("credential in candidate")
        task = candidate(str(repo), base, head, ids)
        if owned and owned != task:
            raise ValueError("task attribution mismatch")
        key = "tasks/"+task if task else role
        previous = results.get(key)
        if previous and previous != head:
            raise ValueError("conflicting checkpoint candidates for "+key)
        results[key] = head
    return results


def main():
    checkpoint = select(Path(sys.argv[1]))
    trusted = Path(os.environ["GITHUB_WORKSPACE"])
    run, repo = os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_REPOSITORY"]
    if not run.isdigit() or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("invalid workflow identity")
    token = os.environ.pop("SWARM_PUBLISH_TOKEN")
    os.environ["GH_TOKEN"] = token
    import base64
    os.environ.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                      GIT_CONFIG_VALUE_0="AUTHORIZATION: basic "+base64.b64encode(("x-access-token:"+token).encode()).decode())
    call = lambda args: subprocess.check_output(["gh", *args], text=True, timeout=90)
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / "objects.git"
        subprocess.check_call(["git", "clone", "--bare", "--no-local", str(trusted), str(bare)])
        git(bare, "remote", "set-url", "origin", "https://github.com/"+repo+".git")
        candidates = validate(bare, checkpoint.resolve(), os.environ["GITHUB_SHA"])
        dest = Path(sys.argv[2])
        with dest.open("w") as report:
            for key, head in sorted(candidates.items()):
                branch = "agent/"+(key if key.startswith("tasks/") else run+"/"+key)
                # No force push, no checkout, no candidate-controlled scripts.
                git(bare, "push", "origin", head+":refs/heads/"+branch)
                url = publish(branch, head, repo, run, call)
                report.write(json.dumps({"branch":branch,"head":head,"pr":url,"run":run})+"\n")
                report.flush()
                if key.startswith("tasks/"):
                    dispatch_verification(repo, key.removeprefix("tasks/"), head, call)


if __name__ == "__main__":
    main()
