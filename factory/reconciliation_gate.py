"""Coordinator-only recovery gate. Completion is evidence, not worker authorization."""
import json
from pathlib import Path
import subprocess
import sys

ROLES = {"coordinator","research-1","research-2","engineer-1","engineer-2","engineer-3","engineer-4","verifier-1","verifier-2","infrastructure"}

def active(city):
    raw = subprocess.check_output(["bd","list","--status","in_progress","--json"],cwd=city,timeout=20)
    return {x["id"]: x.get("assignee") for x in json.loads(raw)}

def prepare(city, evidence, run):
    before = active(city)
    (evidence/"reconciliation-before.json").write_text(json.dumps(before,sort_keys=True))
    target = city/"reconciliation-complete.json"
    if target.exists():
        raise ValueError("Unexpected existing completion marker")
    (evidence/"reconciliation-instructions.txt").write_text(
         "COORDINATOR ONLY. Workers are not registered. Do not sling workers or implement product code. "
        "Immediately write a JSON acknowledgement to "+str(city/"reconciliation-ack.json")+" with run_id="+run+". "
        "This startup objective overrides historical product assignments. "
        "Reconcile all historical open and in-progress tasks with current main, preserved worktrees, "
        "published candidates and recovery instructions. Retain valid assignments, close only proven "
        "completed work, and identify missing work without duplicating tasks. "
        "Write a JSON object atomically to "+str(target)+" with run_id="+run+
        ", decisions mapping every initially in-progress bead ID to a nonempty evidence-based explanation, "
        "and active_assignments mapping every currently in-progress bead ID to its assignee. "
        "Include a nonempty summary of open-task reconciliation. Do not start workers. "
        "A human will review the checkpoint before a separate approved resume.\n")

def verify(city, evidence, run):
    before=json.loads((evidence/"reconciliation-before.json").read_text())
    marker=city/"reconciliation-complete.json"
    if marker.is_symlink() or not marker.is_file():
        raise ValueError("Missing completion marker")
    data=json.loads(marker.read_text())
    if str(data.get("run_id")) != run:
        raise ValueError("Wrong recovery run")
    decisions=data.get("decisions")
    if not isinstance(decisions,dict) or not set(before)<=set(decisions) or not all(isinstance(v,str) and v.strip() for v in decisions.values()):
        raise ValueError("Incomplete reconciliation decisions")
    if not isinstance(data.get("summary"),str) or not data["summary"].strip():
        raise ValueError("Missing reconciliation summary")
    now=active(city)
    if data.get("active_assignments") != now or any(v not in ROLES for v in now.values()):
        raise ValueError("Live assignments differ from reconciliation")
    (evidence/"coordinator-reconciliation.json").write_text(json.dumps(data,indent=2)+"\n")

if __name__=="__main__":
    action,city,evidence,run=sys.argv[1:]
    {"prepare":prepare,"verify":verify}[action](Path(city),Path(evidence),run)
