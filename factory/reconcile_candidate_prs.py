"""Read-only reconciliation. Never closes beads or grants acceptance."""
import json
import re
import sys
import os
import subprocess
from pathlib import Path

def reconcile(rows, repo, call):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("invalid repository")
    latest = {}
    for row in rows:
        branch = row["branch"]
        if not re.fullmatch(r"agent/(?:tasks/pc-[a-z0-9]+(?:\.[0-9]+)*|[0-9]+/(?:coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)(?:-candidate-[0-9a-f]{40})?)", branch):
            raise ValueError("invalid branch")
        if not re.fullmatch(r"[0-9a-f]{40}", row["head"]):
            raise ValueError("invalid head")
        latest[branch] = row
    result = []
    for branch, row in sorted(latest.items()):
        prefix = "https://github.com/" + repo + "/pull/"
        url = row["pr"]
        if not url.startswith(prefix) or not re.fullmatch(r"[0-9]+", url[len(prefix):]):
            raise ValueError("invalid PR URL")
        pr = call("repos/" + repo + "/pulls/" + url[len(prefix):], {})
        if pr["head"]["ref"] != branch or pr["base"]["ref"] != "main" or pr["head"]["repo"]["full_name"] != repo:
            raise ValueError("PR identity mismatch")
        sha = pr["head"]["sha"]
        runs = call("repos/" + repo + "/actions/workflows/verification.yml/runs", {"head_sha":sha})
        exact = [r for r in runs["workflow_runs"] if r["head_sha"] == sha]
        result.append({"branch":branch,"pr":url,"checkpoint_head":row["head"],"live_head":sha,
                       "head_changed":sha != row["head"],"state":pr["state"],"merged":pr["merged"],
                       "draft":pr["draft"],"ci_runs":[{"id":r["id"],"status":r["status"],"conclusion":r["conclusion"]} for r in exact],
                       "independent_acceptance":"not established by reconciliation"})
    return result

if __name__ == "__main__":
    source, dest = map(Path, sys.argv[1:])
    def call(endpoint, fields):
        args = ["gh","api","--method","GET",endpoint]
        for k,v in fields.items():
            args += ["-f",k+"="+v]
        return json.loads(subprocess.check_output(args,text=True))
    rows = [json.loads(line) for line in source.read_text().splitlines() if line.strip()]
    report = reconcile(rows,os.environ["GITHUB_REPOSITORY"],call)
    dest.write_text(json.dumps(report,indent=2)+"\n")
