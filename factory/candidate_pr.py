"""Trusted publisher only: no merge or review authority."""
import os
import re
import subprocess
import json
import sys

def publish(branch, head, repo, run, call):
    if not re.fullmatch(r"[0-9]+", run) or not re.fullmatch(r"[0-9a-f]{40}", head):
        raise ValueError("invalid candidate identity")
    if not re.fullmatch(r"agent/" + run + r"/(?:coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)(?:-candidate-" + head + r")?", branch):
        raise ValueError("invalid candidate branch")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("invalid repository")
    owner = repo.split("/")[0]
    endpoint = "repos/" + repo + "/pulls"
    existing = json.loads(call(["api", "--method", "GET", endpoint, "-f", "state=open", "-f", "base=main", "-f", "head=" + owner + ":" + branch]))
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
    print(publish(sys.argv[1], sys.argv[2], os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"],
                  lambda args: subprocess.check_output(["gh", *args], text=True)))

if __name__ == "__main__":
    main()
