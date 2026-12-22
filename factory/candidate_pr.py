"""Trusted publisher only: no merge or review authority."""
import os
import re
import subprocess
import json
import sys
from task_candidate import TASK

def publish(branch, head, repo, run, call, *, exists_only=False):
    if not re.fullmatch(r"[0-9]+", run) or not re.fullmatch(r"[0-9a-f]{40}", head):
        raise ValueError("invalid candidate identity")
    task_branch = branch.startswith("agent/tasks/") and TASK.fullmatch(branch.removeprefix("agent/tasks/"))
    if not task_branch and not re.fullmatch(r"agent/" + run + r"/(?:coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)(?:-candidate-" + head + r")?", branch):
        raise ValueError("invalid candidate branch")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("invalid repository")
    owner = repo.split("/")[0]
    endpoint = "repos/" + repo + "/pulls"
    existing = json.loads(call(["api", "--method", "GET", endpoint, "-f", "state=open", "-f", "base=main", "-f", "head=" + owner + ":" + branch]))
    if exists_only:
        return bool(existing)
    if existing:
        return existing[0]["html_url"]
    body = ("Automated candidate; independent verification and CI required before merge.\n\n"
            "Published SHA: " + head + "\n"
            "Swarm evidence: https://github.com/" + repo + "/actions/runs/" + run + "\n"
            "Subsequent pushes may change the head; verify the current exact SHA.\n"
            "No automatic merge or approval.")
    result = json.loads(call(["api", "--method", "POST", endpoint, "-f", "title=Swarm candidate: " + branch,
                              "-f", "head=" + branch, "-f", "base=main", "-F", "draft=true", "-f", "body=" + body]))
    return result["html_url"]

def main():
    exists = len(sys.argv) == 4 and sys.argv[1] == "--exists"
    branch, head = sys.argv[2:] if exists else sys.argv[1:]
    run = os.environ["GITHUB_RUN_ID"]
    prior = os.environ.get("RESUME_RUN_ID", "")
    branch_run = branch.split("/")[1]
    if branch_run not in (run, prior, "tasks"):
        raise ValueError("candidate outside current or predecessor run")
    call = lambda args: subprocess.check_output(["gh", *args], text=True)
    repo = os.environ["GITHUB_REPOSITORY"]
    result = publish(branch, head, repo, run if branch_run == "tasks" else branch_run, call, exists_only=exists)
    if exists:
        sys.exit(0 if result else 1)
    print(result)
    evidence = os.environ.get("CANDIDATE_PR_EVIDENCE")
    if evidence:
        with open(evidence, "a", encoding="utf-8") as stream:
            stream.write(json.dumps({"branch": branch, "head": head, "pr": result, "run": run}, sort_keys=True) + "\n")
    if branch_run == "tasks":
        marker = {"branch": branch, "head": head, "verification_dispatched": True}
        dispatch_log = evidence + ".dispatch" if evidence else None
        if dispatch_log and os.path.exists(dispatch_log):
            with open(dispatch_log, encoding="utf-8") as stream:
                if any(json.loads(line) == marker for line in stream if line.strip()):
                    return
        # Execute the trusted main workflow, never a candidate-controlled workflow.
        call(["api", "--method", "POST", "repos/" + repo + "/actions/workflows/isolated-verifier.yml/dispatches",
              "-f", "ref=main", "-f", "inputs[candidate_sha]=" + head,
              "-f", "inputs[task]=" + branch.removeprefix("agent/tasks/")])
        if dispatch_log:
            with open(dispatch_log, "a", encoding="utf-8") as stream:
                stream.write(json.dumps(marker, sort_keys=True) + "\n")
        return
    # Explicit dispatch is supported even when token-created PR events do not trigger CI.
    endpoint = "repos/" + repo + "/actions/workflows/verification.yml/runs"
    runs = json.loads(call(["api", "--method", "GET", endpoint, "-f", "head_sha=" + head, "-f", "event=workflow_dispatch"]))
    if not runs.get("workflow_runs"):
        call(["api", "--method", "POST", "repos/" + repo + "/actions/workflows/verification.yml/dispatches", "-f", "ref=" + branch])

if __name__ == "__main__":
    main()
