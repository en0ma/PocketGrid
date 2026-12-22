"""Offline checkpoint-bound review seal; not a worker-release credential.

The trusted approval digest must be supplied independently by a human operator.
CI never creates approval or a seal. Existing production release protocol is
unchanged; this seal is evidence for a later, separately authorized release.
"""
import hashlib
import json
from pathlib import Path
import sys
from deterministic_reconciliation import CHECKPOINT, SOURCE, reconcile
from select_checkpoint import select
from validate_gascity_isolation import ROLES

FILES = ("review.json", "proposed-beads.jsonl", "operational-quarantine.jsonl",
         "native-roundtrip.jsonl", "native-ready.json", "native-result.txt",
         "restore-result.txt", "candidate-lineage.txt", "integration-main.txt",
         "integration-revision.txt", "combined-integration.txt",
         "integration-result.txt", "gascity-routing.json")
CANDIDATES = ("444c59522d2788f3cacd0ffac1b44e4382941674",
              "d69b9c69842c45275e9f51e403a465414053e88c",
              "45535d8f17ff578bf0ac1e33ae4eb4a6be25abff",
              "91ee25566594341f3fba8d3f0690717007c05e12")

def sha(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing or unsafe evidence: {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

def by_id(rows):
    result = {r["id"]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate ledger IDs")
    return result

def require(condition, message):
    if not condition:
        raise ValueError(message)

def validate(root, source=None, approval_digest=None, main=None, revision=None):
    report = json.loads((root / "review.json").read_text())
    if not all((source, approval_digest, main, revision)):
        raise ValueError("Unresolved recovery blockers: explicit checkpoint, trusted approval and revisions required")
    checkpoint = select(source / "checkpoints")
    require(checkpoint.name == CHECKPOINT == report["checkpoint"] and report["source_run"] == SOURCE,
            "Wrong source checkpoint")
    manifest = sha(checkpoint / "SHA256SUMS")
    require(manifest == report["source_manifest_sha256"] and
            sha(checkpoint / "beads.jsonl") == report["source_ledger_sha256"], "Source digest mismatch")
    files = {name: sha(root / name) for name in FILES}
    require(files["proposed-beads.jsonl"] == report["proposed_ledger_sha256"], "Proposed ledger changed")
    original = read_rows(checkpoint / "beads.jsonl")
    planned, decisions = reconcile(original)
    proposed = read_rows(root / "proposed-beads.jsonl")
    require(planned == proposed and decisions == report["decisions"] and len(original) == report["records"],
            "Plan or decision ledger changed")
    q = {d["id"] for d in decisions if d["action"] == "quarantine_operational_record"}
    require(read_rows(root / "operational-quarantine.jsonl") == [r for r in original if r["id"] in q],
            "Quarantine evidence mismatch")
    a, b = by_id(proposed), by_id(read_rows(root / "native-roundtrip.jsonl"))
    require(a.keys() == b.keys(), "Native ledger IDs changed")
    for k in a:
        for field in ("status", "assignee", "dependencies", "metadata"):
            require(a[k].get(field) == b[k].get(field), f"Native roundtrip mismatch: {k}/{field}")
    require(not q.intersection(r["id"] for r in json.loads((root / "native-ready.json").read_text())),
            "Quarantine leaked into native ready")
    routing = json.loads((root / "gascity-routing.json").read_text())
    require(routing["mode"] == "read-only-hook-no-start" and "1.5.3" in routing["version"] and
            set(routing["roles"]) == set(ROLES) and set(routing["quarantine"]) == q,
            "Routing evidence mismatch")
    for key in ("controls", "actual", "observed"):
        require(set(routing[key]) == set(ROLES), "Missing routing role")
    controls = routing["controls"]
    require(len(set(controls.values())) == len(ROLES), "Duplicate routing controls")
    for role in ROLES:
        actual, observed = routing["actual"][role], routing["observed"][role]
        require(isinstance(actual, list) and isinstance(observed, list) and
                not q.intersection(actual + observed) and controls[role] in observed and
                not (set(controls.values()) - {controls[role]}).intersection(observed),
                "Routing isolation failed")
    require((root / "integration-main.txt").read_text().strip() == main and
            (root / "integration-revision.txt").read_text().strip() == revision, "Integration revision mismatch")
    require((root / "integration-result.txt").read_text().strip() == "combined main-compatible candidate tests passed",
            "Combined tests not passed")
    require({line.split()[0] for line in (root / "candidate-lineage.txt").read_text().replace("\\n", "\n").splitlines()} == set(CANDIDATES),
            "Historical candidate/review evidence missing")
    approval_path = root / "human-approval.json"
    require(sha(approval_path) == approval_digest, "Untrusted approval digest")
    approval = json.loads(approval_path.read_text())
    binding = {"source_run": SOURCE, "checkpoint": CHECKPOINT, "manifest": manifest,
               "main": main, "revision": revision, "files": files}
    require(approval.get("binding") == binding and approval.get("approved") is True,
            "Approval is not bound to this evidence")
    require(approval.get("reviewer", "").strip() and approval.get("rationale", "").strip(),
            "Missing human review identity or rationale")
    dispositions = approval.get("decisions", {})
    require(set(dispositions) == {d["id"] for d in decisions} and
            all(isinstance(v, str) and v.strip() for v in dispositions.values()),
            "Unresolved task decisions")
    missing = approval.get("missing_commits", {})
    require(set(missing) == set(report["missing_commits"]) and
            all(isinstance(v, str) and v.strip() for v in missing.values()), "Missing commits require explicit disposition")
    return {"schema": "pocketgrid-offline-review-v1", "binding": binding, "approval_sha256": approval_digest}

def seal(root, source, approval_digest, main, revision):
    result = validate(root, source, approval_digest, main, revision)
    # Exclusive creation: never overwrite any existing seal.
    with (root / "offline-review-seal.json").open("x") as f:
        json.dump(result, f, sort_keys=True)
        f.write("\n")
    return result

if __name__ == "__main__":
    if len(sys.argv) != 7 or sys.argv[1] not in ("seal", "verify"):
        raise SystemExit("usage: deterministic_release_preflight.py seal|verify REVIEW SOURCE APPROVAL_SHA MAIN_SHA TESTED_SHA")
    mode, root, source, approval, main, revision = sys.argv[1:]
    root, source = Path(root), Path(source)
    if mode == "seal":
        seal(root, source, approval, main, revision)
    else:
        require(json.loads((root / "offline-review-seal.json").read_text()) ==
                validate(root, source, approval, main, revision), "Seal mismatch")
