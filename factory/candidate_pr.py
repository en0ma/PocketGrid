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

def dispatch_verification(repo, task, head, call):
    """Deduplicate against trusted GitHub run records, not agent-authored logs."""
    if not TASK.fullmatch(task) or not re.fullmatch(r"[0-9a-f]{40}", head):
        raise ValueError("invalid verification identity")
    title = "Verify "+task+" "+head
    endpoint = "repos/"+repo+"/actions/workflows/isolated-verifier.yml/runs"
    pages = json.loads(call(["api", "--paginate", "--slurp", endpoint+"?event=workflow_dispatch&branch=main&per_page=100"]))
    if any(r.get("display_title")==title and r.get("head_branch")=="main"
           for page in pages for r in page["workflow_runs"]):
        return False
    call(["api", "--method", "POST", "repos/"+repo+"/actions/workflows/isolated-verifier.yml/dispatches",
          "-f", "ref=main", "-f", "inputs[candidate_sha]="+head, "-f", "inputs[task]="+task])
    return True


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
        dispatch_verification(repo, branch.removeprefix("agent/tasks/"), head, call)
    # Role candidates are drafts for manual separation; never dispatch candidate workflows.

if __name__ == "__main__":
    main()
