"""Trusted workflow: publish approval status only for the authenticated exact SHA."""
import json
import os
import subprocess
from check_candidate_acceptance import check
from task_candidate import TASK
from publish_checkpoint import SHA

def record(repo, number, run_id, trusted_sha, reviewer, call, verify=check):
    if not number.isdigit() or not run_id.isdigit():
        raise ValueError("invalid PR or verification run ID")
    pr = json.loads(call(["api", "repos/"+repo+"/pulls/"+number]))
    head, branch = pr["head"]["sha"], pr["head"]["ref"]
    task = branch.removeprefix("agent/tasks/")
    if not SHA.fullmatch(head) or not TASK.fullmatch(task) or branch != "agent/tasks/"+task:
        raise ValueError("invalid candidate")
    if not verify(repo, number, run_id, trusted_sha, {reviewer},
                  expected_head=head, expected_task=task):
        raise ValueError("exact-head acceptance not established")
    call(["api","--method","POST","repos/"+repo+"/statuses/"+head,
          "-f","state=success","-f","context=pocketgrid/authenticated-acceptance",
          "-f","description=Exact SHA tests and independent review verified",
          "-f","target_url=https://github.com/"+repo+"/actions/runs/"+os.environ["GITHUB_RUN_ID"]])
    return head

if __name__=="__main__":
    print(record(os.environ["REPO"],os.environ["PR_NUMBER"],os.environ["VERIFY_RUN"],
                 os.environ["TRUSTED_SHA"],os.environ["REVIEWER"],
                 lambda args: subprocess.check_output(["gh",*args],text=True,timeout=90)))
