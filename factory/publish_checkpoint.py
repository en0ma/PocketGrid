"""Publish committed checkpoint objects without checking out or executing agent code."""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from candidate_pr import publish, dispatch_verification
from candidate_security import scan_candidate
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
        scan_candidate(repo, base, head, role)
        task = candidate(str(repo), base, head, ids)
        if owned and owned != task:
            raise ValueError("task attribution mismatch")
        key = "tasks/"+task if task else role
        previous = results.get(key)
        if previous and previous != head:
            raise ValueError("conflicting checkpoint candidates for "+key)
        results[key] = head
    return results


def publication_token():
    token = os.environ.get("GH_TOKEN", "")
    if not token or token != token.strip():
        raise ValueError("Built-in GitHub workflow token missing or invalid; publication disabled")
    return token


def configure_git_auth(token):
    os.environ.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_COUNT="1",
                      GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                      GIT_CONFIG_VALUE_0="AUTHORIZATION: basic "+base64.b64encode(("x-access-token:"+token).encode()).decode())


def preflight(repo, call, work, sha, run):
    # Installation tokens need not expose a user's permissions block in repository metadata.
    # Exercise the authenticated Git receive-pack endpoint without creating any ref.
    if not SHA.fullmatch(sha) or not run.isdigit():
        raise ValueError("invalid preflight identity")
    try:
        data = json.loads(call(["api", "repos/" + repo]))
    except (subprocess.SubprocessError, ValueError):
        raise ValueError("Publication credential could not authenticate to repository") from None
    if data.get("full_name", "").lower() != repo.lower():
        raise ValueError("Publication credential repository mismatch")
    if data.get("permissions", {}).get("push") is False:
        raise ValueError("Publication credential lacks repository push authorization")
    try:
        git(work, "push", "--dry-run", "https://github.com/"+repo+".git",
            sha+":refs/heads/agent/preflight/"+run, stderr=subprocess.DEVNULL)
    except subprocess.SubprocessError:
        raise ValueError("Built-in token could not authenticate Git push dry-run") from None


def publish_candidates(bare, candidates, repo, run, call, report):
    """Preserve all validated candidates even if a PR or verification dispatch fails."""
    failed = False
    for key, head in sorted(candidates.items()):
        branch = "agent/"+(key if key.startswith("tasks/") else run+"/"+key)
        result = {"branch":branch, "head":head, "run":run, "pushed":False,
                  "pr":None, "verification":None, "errors":[]}
        try:
            # Never force push, check out or execute candidate-controlled scripts.
            git(bare, "push", "origin", head+":refs/heads/"+branch)
            result["pushed"] = True
        except subprocess.SubprocessError:
            result["errors"].append("git_push_failed")
        if result["pushed"]:
            # Dispatch explicitly from trusted main: built-in token pushes do not trigger CI.
            if key.startswith("tasks/"):
                try:
                    dispatched = dispatch_verification(repo, key.removeprefix("tasks/"), head, call)
                    result["verification"] = "dispatched" if dispatched else "existing"
                except (subprocess.SubprocessError, ValueError, KeyError):
                    result["errors"].append("verification_dispatch_failed")
            try:
                result["pr"] = publish(branch, head, repo, run, call)
            except (subprocess.SubprocessError, ValueError, KeyError):
                result["errors"].append("pull_request_publication_failed")
        report.write(json.dumps(result)+"\n")
        report.flush()
        if result["errors"]:
            failed = True
            print("Publication incomplete for "+branch+": "+", ".join(result["errors"]), file=sys.stderr)
    if failed:
        raise ValueError("Candidate publication incomplete; see per-candidate report. Branches and checkpoints retained.")


def main():
    token = publication_token()
    repo = os.environ["GITHUB_REPOSITORY"]
    run = os.environ["GITHUB_RUN_ID"]
    sha = os.environ["GITHUB_SHA"]
    trusted = Path(os.environ["GITHUB_WORKSPACE"])
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not run.isdigit() or not SHA.fullmatch(sha):
        raise ValueError("invalid workflow identity")
    configure_git_auth(token)
    call = lambda args: subprocess.check_output(["gh", *args], text=True, timeout=90, stderr=subprocess.DEVNULL)
    preflight(repo, call, trusted, sha, run)
    if sys.argv[1:] == ["--preflight"]:
        print("Built-in token authenticated; Git push dry-run passed. PR creation and dispatch policies are checked on use.")
        return
    checkpoint = select(Path(sys.argv[1]))
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / "objects.git"
        subprocess.check_call(["git", "clone", "--bare", "--no-local", str(trusted), str(bare)])
        git(bare, "remote", "set-url", "origin", "https://github.com/"+repo+".git")
        candidates = validate(bare, checkpoint.resolve(), sha)
        with Path(sys.argv[2]).open("w") as report:
            publish_candidates(bare, candidates, repo, run, call, report)


if __name__ == "__main__":
    main()
