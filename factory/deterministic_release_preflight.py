"""Fail-closed release preflight. Never manufactures approval or a release seal."""
import hashlib
import json
from pathlib import Path
import sys

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(root):
    report=json.loads((root/"review.json").read_text())
    if report.get("release_ready") is not True or report.get("blockers"):
        raise ValueError("Unresolved recovery blockers")
    if any(d.get("review_required") is not False for d in report["decisions"]):
        raise ValueError("Unresolved task decisions")
    if report.get("missing_commits"):
        raise ValueError("Missing commits require explicit recovery disposition")
    if sha(root/"proposed-beads.jsonl")!=report["proposed_ledger_sha256"]:
        raise ValueError("Proposed ledger changed")
    # This preflight intentionally cannot authorize production release.
    raise ValueError("Production release requires validated Gas City routing, current-main integration and checkpoint-bound approval")

if __name__=="__main__":
    validate(Path(sys.argv[1]))
