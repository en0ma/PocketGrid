"""Zero-inference fixture exercising the trusted checkpoint publisher."""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from publish_checkpoint import configure_git_auth, git, preflight, publication_token, publish_candidates, validate
from select_checkpoint import select

ROLES = "coordinator research-1 research-2 engineer-1 engineer-2 engineer-3 engineer-4 verifier-1 verifier-2 infrastructure".split()


def fixture(root, work, base, role, path, content):
    root.mkdir()
    git(work, "checkout", "--detach", base)
    target = work / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    git(work, "add", path)
    git(work, "-c", "user.name=PocketGrid CI", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit", "-m", "Offline publication fixture")
    head = git(work, "rev-parse", "HEAD", text=True).strip()
    (root / "base").write_text(base+"\n")
    (root / "beads.jsonl").write_text('{"id":"pc-fixture"}\n')
    for entry in ROLES:
        (root / (entry+".head")).write_text((head if entry == role else base)+"\n")
    git(work, "bundle", "create", str(root / (role+".bundle")), base+"..HEAD")
    (root / "SHA256SUMS").write_text("".join(
        hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.name+"\n"
        for f in sorted(root.iterdir())))
    return head


def smoke(trusted, base, *, live=False, repo=None, run=None, call=None):
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        work, bare = temp/"work", temp/"bare.git"
        subprocess.check_call(["git", "-c", "gc.auto=0", "-c", "maintenance.auto=false", "clone", "--no-local", str(trusted), str(work)])
        subprocess.check_call(["git", "-c", "gc.auto=0", "-c", "maintenance.auto=false", "clone", "--bare", "--no-local", str(trusted), str(bare)])
        # Do not let a detached background maintenance process write into a
        # temporary pack directory while TemporaryDirectory is removing it.
        for repository in (work, bare):
            git(repository, "config", "gc.auto", "0")
            git(repository, "config", "maintenance.auto", "false")
        safe = temp/"safe"
        safe.mkdir()
        head = fixture(safe/"checkpoint", work, base, "engineer-1",
                       "publication-test-fixture.txt", "offline test; never merge\n")
        candidates = validate(bare, select(safe), base)
        assert candidates == {"engineer-1":head}, "wrong safe candidate"
        bad = temp/"bad"
        bad.mkdir()
        fixture(bad/"checkpoint", work, base, "engineer-2",
                ".github/workflows/offline-publication-fixture.yml", "# restricted fixture\n")
        try:
            validate(bare, select(bad), base)
        except ValueError as exc:
            if "modifies workflows" not in str(exc):
                raise
        else:
            raise AssertionError("restricted candidate accepted")
        print("PASS: checksum-verified safe candidate; workflow modification rejected")
        if not live:
            return
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo or "") or not (run or "").isdigit():
            raise ValueError("invalid live fixture identity")
        git(bare, "remote", "set-url", "origin", "https://github.com/"+repo+".git")
        branch = "agent/"+run+"/engineer-1"
        ref = "refs/heads/"+branch
        endpoint = "repos/"+repo+"/pulls"
        if git(bare, "ls-remote", "origin", ref).strip():
            raise ValueError("fixture branch already exists; refusing to modify it")
        report = io.StringIO()
        try:
            publish_candidates(bare, candidates, repo, run, call, report)
            result = json.loads(report.getvalue())
            actual = git(bare, "ls-remote", "origin", ref, text=True).split()
            if not result["pushed"] or not result["pr"] or not actual or actual[0] != head:
                raise ValueError("fixture publication not confirmed")
            print("PASS: built-in token published exact candidate and draft PR")
        finally:
            # Close only this run's fixture PR at the exact fixture SHA, then remove
            # the branch under an explicit lease. A failed cleanup fails the test.
            try:
                prs = json.loads(call(["api", "--method", "GET", endpoint, "-f", "state=open",
                                     "-f", "head="+repo.split("/")[0]+":"+branch, "-f", "base=main"]))
                for pr in prs:
                    if (pr["head"]["ref"] != branch or pr["head"]["sha"] != head or
                            pr["head"]["repo"]["full_name"].lower() != repo.lower() or not pr["draft"]):
                        raise ValueError("unexpected fixture PR; refusing cleanup")
                    call(["api", "--method", "PATCH", endpoint+"/"+str(pr["number"]), "-f", "state=closed"])
            finally:
                actual = git(bare, "ls-remote", "origin", ref, text=True).split()
                if actual:
                    if actual[0] != head:
                        raise ValueError("fixture branch changed; refusing cleanup")
                    git(bare, "push", "--force-with-lease="+ref+":"+head, "origin", ":"+ref)
            print("PASS: fixture cleanup complete")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    trusted = Path(os.environ.get("GITHUB_WORKSPACE", ".")).resolve()
    base = git(trusted, "rev-parse", "HEAD", text=True).strip()
    if not args.live:
        smoke(trusted, base)
        return
    if os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise ValueError("live publication smoke is restricted to main")
    if os.environ.get("OPENROUTER_API_KEY"):
        raise ValueError("inference credential forbidden")
    repo, run = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"]
    configure_git_auth(publication_token())
    call = lambda argv: subprocess.check_output(["gh", *argv], text=True, timeout=45, stderr=subprocess.DEVNULL)
    preflight(repo, call, trusted, base, run)
    smoke(trusted, base, live=True, repo=repo, run=run, call=call)


if __name__ == "__main__":
    main()
