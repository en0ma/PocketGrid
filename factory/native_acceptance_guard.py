"""Read-only external guard for closed native scoped task beads.

No local marker or agent review establishes acceptance. The guard never mutates
dependencies; an invalid closed task requires human reconciliation.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from check_candidate_acceptance import check
from task_candidate import TASK


def closed_tasks(checkpoint):
    rows = {}
    for line in (checkpoint/"beads.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["id"] in rows:
            raise ValueError("duplicate bead")
        rows[row["id"]] = row
    tasks = {}
    for path in checkpoint.glob("task-*.head"):
        task = path.stem.removeprefix("task-")
        if not TASK.fullmatch(task) or task not in rows:
            raise ValueError("checkpoint task has no native ledger identity")
        head = path.read_text().strip()
        if not re.fullmatch(r"[0-9a-f]{40}", head):
            raise ValueError("invalid candidate head")
        if rows[task].get("status") == "closed":
            tasks[task] = head
    return tasks


def accepted(repo, task, head, reviewer, call, trusted_ancestor, verify=check):
    owner = repo.split("/")[0]
    prs = call("pulls?state=closed&base=main&head="+owner+":agent/tasks/"+task+"&per_page=100")
    matches = [p for p in prs if p["head"]["sha"]==head and p.get("merged_at")
               and p["head"]["ref"]=="agent/tasks/"+task and p["head"]["repo"]["full_name"]==repo]
    if len(matches)!=1:
        return False
    # Main workflow proof is checked against the exact verifier run, not a
    # mutable local claim. Only main ancestors of this trusted checkout count.
    runs=call("actions/workflows/isolated-verifier.yml/runs?event=workflow_dispatch&branch=main&per_page=100")["workflow_runs"]
    for run in runs:
        if run.get("display_title") != "Verify "+task+" "+head or run.get("conclusion")!="success":
            continue
        sha=run.get("head_sha","")
        if not re.fullmatch(r"[0-9a-f]{40}",sha) or not trusted_ancestor(sha):
            continue
        if verify(repo,str(matches[0]["number"]),str(run["id"]),sha,{reviewer},
                  expected_head=head,expected_task=task,allow_merged=True):
            return True
    return False


def guard(checkpoint, repo, reviewer, call, ancestor, verify=check):
    failures = [task for task,head in closed_tasks(checkpoint).items()
                if not accepted(repo,task,head,reviewer,call,ancestor,verify)]
    if failures:
        raise ValueError("Closed native tasks lack exact verified human merge: "+", ".join(failures))


if __name__=="__main__":
    root=Path(os.environ["GITHUB_WORKSPACE"])
    repo=os.environ["GITHUB_REPOSITORY"]
    reviewer=repo.split("/")[0]
    def call(path):
        return json.loads(subprocess.check_output(["gh","api","repos/"+repo+"/"+path],text=True,timeout=30))
    def ancestor(sha):
        return subprocess.run(["git","-C",str(root),"merge-base","--is-ancestor",sha,os.environ["GITHUB_SHA"]]).returncode==0
    guard(Path(sys.argv[1]),repo,reviewer,call,ancestor)
