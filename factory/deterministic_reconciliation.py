"""Offline, conservative recovery plan for run 50874214787. Never starts agents."""
import copy
import hashlib
import json
import sys
from pathlib import Path
from select_checkpoint import select

SOURCE="50874214787"
CHECKPOINT="20261221T190816-36755"
CLAIMS={"gc.claimed_at","gc.session_id","gc.session_name"}
LEASES={"lease_expires_at","heartbeat_at","started_at"}
# Exact candidate/review references are leads, not automatic acceptance.
EVIDENCE={
 "pc-5tj.1": ["0db7d3727d8d548c8396dec6420519031415b745"],
 "pc-5tj.2": ["3be99dd6b3735ca72ea721f81a792343542fb252"],
 "pc-5tj.3": ["15715af7a351215c73b93314bb961e0ec1102af8","91ee25566594341f3fba8d3f0690717007c05e12"],
 "pc-5tj.4": ["444c59522d2788f3cacd0ffac1b44e4382941674","45535d8f17ff578bf0ac1e33ae4eb4a6be25abff"],
 "pc-5tj.5": ["a51ea2dbf0c1d0ef06470668ba4bf2d273f66212"],
 "pc-5tj.6": ["d69b9c69842c45275e9f51e403a465414053e88c","91ee25566594341f3fba8d3f0690717007c05e12"],
 "pc-730.1": ["ff23cece81ffbb5cdf1014ccc421032c657e9a0b"],
 "pc-j37": ["301f1525547aed6729b42cb45cf40a5f5abbaeee"],
}
def digest(data):
    return hashlib.sha256(data).hexdigest()

def reconcile(rows):
    ids=[r["id"] for r in rows]
    if len(ids)!=len(set(ids)):
        raise ValueError("Duplicate issue IDs")
    out=copy.deepcopy(rows)
    decisions=[]
    operational_ids={"pc-9sk","pc-39u","pc-mof","pc-sj7","pc-3f4","pc-b8r","pc-umj","pc-710","pc-3zg","pc-77r","pc-40y","pc-ibz","pc-98n","pc-orc"}
    for row in out:
        if row.get("status") not in ("open","in_progress"):
            continue
        meta=row.get("metadata") or {}
        if not isinstance(meta,dict):
            raise ValueError("Invalid metadata")
        if row.get("issue_type") in {"session","convoy","message"} or row["id"] in operational_ids:
            row["status"]="blocked"
            row.pop("assignee",None)
            meta.pop("gc.routed_to",None)
            for key in LEASES:
                row.pop(key,None)
            for key in CLAIMS:
                meta.pop(key,None)
            if meta:
                row["metadata"]=meta
            else:
                row.pop("metadata",None)
            # Preserve dependency semantics: do not close a historical prerequisite.
            # Quarantine is an explicit review disposition, not a native routing guarantee.
            decisions.append({"id":row["id"],"action":"quarantine_operational_record","review_required":True,"original_status":next(r["status"] for r in rows if r["id"]==row["id"])})
            continue
        if row.get("status")=="in_progress" or any(key in meta for key in CLAIMS):
            row["status"]="open"
            for key in LEASES:
                row.pop(key,None)
            for key in CLAIMS:
                meta.pop(key,None)
            if meta:
                row["metadata"]=meta
            else:
                row.pop("metadata",None)
            decisions.append({"id":row["id"],"action":"reopen_stale_claim","assignee":row.get("assignee"),"evidence":EVIDENCE.get(row["id"],[]),"review_required":True})
        elif row["id"] in EVIDENCE:
            decisions.append({"id":row["id"],"action":"preserve_candidate_pending_review","evidence":EVIDENCE[row["id"]],"review_required":True})
        else:
            decisions.append({"id":row["id"],"action":"preserve_open","review_required":True})
    assert all(r.get("status")=="blocked" and not r.get("assignee") for r in out if r["id"] in {d["id"] for d in decisions if d["action"]=="quarantine_operational_record"})
    assert [r["id"] for r in out]==ids
    assert [r.get("dependencies") for r in out]==[r.get("dependencies") for r in rows]
    return out,decisions

def main(root,dest):
    checkpoint=select(root/"checkpoints")
    if checkpoint.name!=CHECKPOINT:
        raise ValueError("Unexpected source checkpoint")
    raw=(checkpoint/"beads.jsonl").read_bytes()
    rows=[json.loads(line) for line in raw.splitlines()]
    if len(rows)!=1352:
        raise ValueError("Unexpected ledger size")
    out,decisions=reconcile(rows)
    dest.mkdir(parents=True,exist_ok=False)
    payload="".join(json.dumps(r,sort_keys=True)+"\n" for r in out).encode()
    (dest/"proposed-beads.jsonl").write_bytes(payload)
    report={"source_run":SOURCE,"checkpoint":CHECKPOINT,"source_manifest_sha256":digest((checkpoint/"SHA256SUMS").read_bytes()),"source_ledger_sha256":digest(raw),"proposed_ledger_sha256":digest(payload),"records":len(rows),"decisions":decisions,"missing_commits":["227683f4713ed549e08987ceec0f48e759b932f1","51ef514947351c1502443e4211e7338a00652640"],"release_ready":False,"blockers":["Human review of open tasks and operational records","Exact candidate and independent review verification against current main","Native Beads import and fresh clone restoration test"]}
    quarantine_ids={d["id"] for d in decisions if d["action"]=="quarantine_operational_record"}
    (dest/"operational-quarantine.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows if r["id"] in quarantine_ids))
    (dest/"review.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
