"""Read-only acceptance check; no merge or approval authority."""
import json
import re
import subprocess
import tempfile
from pathlib import Path
from verification_provenance import verified, approved

def check(repo, number, run_id, trusted_sha, reviewers, *, expected_head=None, expected_task=None, allow_merged=False):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("invalid repository")
    if not str(number).isdigit() or not str(run_id).isdigit():
        raise ValueError("invalid identifiers")
    if not re.fullmatch(r"[0-9a-f]{40}", trusted_sha):
        raise ValueError("invalid trusted workflow SHA")
    def api(path):
        return json.loads(subprocess.check_output(["gh","api", "repos/"+repo+"/"+path],text=True))
    pr=api("pulls/"+str(number))
    branch=pr["head"]["ref"]
    if (pr["state"]!="open" and not (allow_merged and pr.get("merged") is True)) or pr["base"]["ref"]!="main" or pr["head"]["repo"]["full_name"]!=repo or not branch.startswith("agent/tasks/"):
        return False
    head=pr["head"]["sha"]
    task=branch.removeprefix("agent/tasks/")
    if expected_head is not None and head != expected_head:
        return False
    if expected_task is not None and task != expected_task:
        return False
    workflow=api("actions/workflows/isolated-verifier.yml")
    run=api("actions/runs/"+str(run_id))
    jobs=api("actions/runs/"+str(run_id)+"/attempts/"+str(run["run_attempt"])+"/jobs?per_page=100")["jobs"]
    artifacts=api("actions/runs/"+str(run_id)+"/artifacts?per_page=100")["artifacts"]
    matches=[a for a in artifacts if a["name"]=="isolated-verification" and not a["expired"]]
    if len(matches)!=1:
        return False
    # Read only the expected small JSON member; never extract arbitrary paths.
    import io, zipfile
    raw=subprocess.check_output(["gh","api","repos/"+repo+"/actions/artifacts/"+str(matches[0]["id"])+"/zip"])
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if z.namelist()!=["verification.json"] or z.getinfo("verification.json").file_size>16384:
            return False
        evidence=json.loads(z.read("verification.json"))
    if not verified(run,jobs,evidence,task,head,trusted_sha,workflow["id"]):
        return False
    reviews=json.loads(subprocess.check_output(["gh","api","--paginate","--slurp","repos/"+repo+"/pulls/"+str(number)+"/reviews?per_page=100"],text=True))
    if not approved([r for page in reviews for r in page],head,reviewers,pr["user"]["login"]):
        return False
    current=api("pulls/"+str(number))
    return (current["state"]=="open" or (allow_merged and current.get("merged") is True)) and current["head"]["sha"]==head

if __name__=="__main__":
    import sys
    repo,number,run_id,trusted_sha,*reviewers=sys.argv[1:]
    sys.exit(0 if check(repo,number,run_id,trusted_sha,set(reviewers)) else 1)
