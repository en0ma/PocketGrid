"""Checkpoint-bound, no-inference preparation for the interrupted 52139325383 run."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from candidate_security import scan_candidate
from select_checkpoint import select
from production_recovery import manifest, verify_native
from validate_gascity_isolation import ROLES, discover, setup, run

SOURCE = "52139325383"
SOURCE_MANIFEST = "e842e5bb3296a1475a79dfd010459d324b6f6eb806f6023ac88a91cd91b5d288"
SOURCE_LEDGER = "0b43ed141588f242ffffc5a48d1addb5285a3e2b1a8b8410b1567930328ba1e1"
REOPEN = {"pc-5tj.3", "pc-5tj.2", "pc-5tj.1", "pc-g3u", "pc-j37", "pc-6m7"}
STALE_OPEN = {"pc-5tj.5", "pc-730.1", "pc-5tj.4"}
QUARANTINE = {"pc-wisp-80h", "pc-wisp-aqg", "pc-wisp-8b7", "pc-wisp-dkn",
              "pc-wisp-040", "pc-wisp-jfwnv", "pc-wisp-krior", "pc-3mr", "pc-wisp-3z3"}
CLAIMS = {"gc.claimed_at", "gc.session_id", "gc.session_name"}
LEASES = {"lease_expires_at", "heartbeat_at", "started_at"}
CUSTOM_TYPES = "agent,role,rig,convoy,slot,queue,event,message,molecule,gate,merge-request,session,spec,spike"
CONFIG = """[workspace]
provider = "pocketgrid-opencode"
max_active_sessions = 10
[beads]
provider = "bd"
[session]
provider = "acp"
[providers.pocketgrid-opencode]
base = "builtin:opencode"
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    values = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    require(len({r["id"] for r in values}) == len(values), "duplicate recovery ID")
    return values


def reconcile(original):
    byid = {r["id"]:r for r in original}
    require(len(byid) == len(original), "duplicate recovery ID")
    require({r["id"] for r in original if r["status"] == "in_progress"} == REOPEN,
            "Unexpected active task set")
    active_ops = {r["id"] for r in original if r["status"] != "closed"
                  and r["issue_type"] in ("session", "startup-health-episode")}
    require(active_ops == QUARANTINE, "Unexpected operational record set")
    claims = {r["id"] for r in original if r["status"] != "closed"
              and CLAIMS.intersection((r.get("metadata") or {}).keys())}
    require(claims == REOPEN | STALE_OPEN, "Unexpected stale claim set")
    for row in original:
        require(not any(d.get("depends_on_id") in QUARANTINE for d in row.get("dependencies", [])),
                "Operational record is a dependency; human review required")
        if row["id"] in QUARANTINE:
            require(not row.get("dependencies") and not row.get("assignee"),
                    "Operational record has dependencies or owner")
    proposed = copy.deepcopy(original)
    audit = []
    for row in proposed:
        key = row["id"]
        if key in QUARANTINE:
            # Keep the exact ID as a blocked historical record, but remove live
            # session identity: never let the new runner adopt an old ACP session.
            row["status"] = "blocked"
            row["issue_type"] = "task"
            row.pop("assignee", None)
            row.pop("labels", None)
            row["metadata"] = {"pocketgrid.recovery.original_type": byid[key]["issue_type"],
                               "pocketgrid.recovery.source_run": SOURCE,
                               "pocketgrid.recovery.quarantined": True}
            audit.append({"id": key, "action": "quarantine_inactive_runtime_record",
                          "original": byid[key]})
        elif key in REOPEN | STALE_OPEN:
            if key in REOPEN:
                require(row.get("assignee") in ROLES, "Unknown task assignee")
                require((row.get("metadata") or {}).get("gc.routed_to") == row["assignee"],
                        "Ambiguous task routing")
                row["status"] = "open"
            else:
                require(row["status"] == "open" and not row.get("assignee") and
                        (row.get("metadata") or {}).get("gc.routed_to") == "coordinator",
                        "Ambiguous prior open claim")
            meta = row.get("metadata") or {}
            for claim in CLAIMS:
                meta.pop(claim, None)
            for lease in LEASES:
                row.pop(lease, None)
            row["metadata"] = meta
            audit.append({"id": key, "action": "release_stale_claim",
                          "original": byid[key]})
    require([r["id"] for r in proposed] == [r["id"] for r in original], "ID set changed")
    require([r.get("dependencies") for r in proposed] == [r.get("dependencies") for r in original],
            "Dependencies changed")
    return proposed, audit


def prepare(source, dest):
    source, dest = source.resolve(), dest.resolve()
    require(select(source.parent) == source, "Source checkpoint is not latest complete checkpoint")
    require(sha(source/"SHA256SUMS") == SOURCE_MANIFEST and
            sha(source/"beads.jsonl") == SOURCE_LEDGER, "Wrong source checkpoint digest")
    original = rows(source/"beads.jsonl")
    require(len(original) == 1456, "Wrong source ledger length")
    proposed, audit = reconcile(original)
    require(not dest.exists(), "Recovery destination already exists")
    target = dest/"checkpoint"
    shutil.copytree(source, target)
    (target/"beads.jsonl").write_text("".join(json.dumps(r, sort_keys=True)+"\n" for r in proposed))
    (target/"SHA256SUMS").write_bytes(manifest(target))
    require(select(dest) == target, "Derived checkpoint manifest failed")
    (dest/"reconciliation-audit.json").write_text(json.dumps({
        "source_run": SOURCE, "source_manifest": SOURCE_MANIFEST, "source_ledger": SOURCE_LEDGER,
        "derived_manifest": sha(target/"SHA256SUMS"), "derived_ledger": sha(target/"beads.jsonl"),
        "decisions": audit, "product_closed_changed": False, "records": len(proposed)
    }, indent=2)+"\n")
    return target


def validate_city(city, target, report):
    city, target, report = city.resolve(), target.resolve(), report.resolve()
    env = {k:v for k,v in os.environ.items() if not k.startswith(("OPENROUTER_", "OPENCODE_", "GH_TOKEN"))}
    env["GC_BEADS"] = "bd"
    exported, ready = report/"native-roundtrip.jsonl", report/"native-ready.json"
    run(["bd", "export", "--output", str(exported)], city, env)
    ready.write_text(run(["bd", "ready", "--json", "--limit", "0"], city, env))
    verify_native(target/"beads.jsonl", exported, ready)
    expected = {r["id"]:r for r in rows(target/"beads.jsonl")}
    actual = {r["id"]:r for r in rows(exported)}
    for key in expected:
        require(expected[key]["issue_type"] == actual[key]["issue_type"], "Native issue type changed: "+key)
    routing = {role: discover(city, role, env) for role in ROLES}
    for role, ids in routing.items():
        require(not QUARANTINE.intersection(ids), "Quarantined runtime record routed")
        for key in REOPEN.intersection(ids):
            require(expected[key]["assignee"] == role, "Recovered task routed to incorrect role")
    require("pc-6m7" in routing["coordinator"], "Existing coordinator mission not discoverable")
    (report/"routing.json").write_text(json.dumps(routing, indent=2)+"\n")


def offline(source, report, root):
    report = report.resolve()
    target = prepare(source, report)
    env = {k:v for k,v in os.environ.items() if not k.startswith(("GC_", "OPENROUTER_", "OPENCODE_", "BEADS_", "DOLT_", "GH_TOKEN"))}
    env["GC_BEADS"] = "bd"
    with tempfile.TemporaryDirectory() as tmp:
        scratch=Path(tmp)
        clone=scratch/"clone"
        run(["git","clone","--no-local","--no-hardlinks",str(root),str(clone)], scratch, env)
        run(["git","config","gc.auto","0"],clone,env)
        run(["git","config","maintenance.auto","false"],clone,env)
        base=(target/"base").read_text().strip()
        run(["git","merge-base","--is-ancestor",base,"HEAD"],clone,env)
        current=run(["git","rev-parse","HEAD"],clone,env).strip()
        heads={}
        for role in ROLES:
            head=(target/(role+".head")).read_text().strip()
            bundle=target/(role+".bundle")
            if bundle.exists():
                run(["git","bundle","verify",str(bundle)],clone,env)
                run(["git","fetch",str(bundle),"HEAD"],clone,env)
            work=scratch/role
            run(["git","worktree","add","--detach",str(work),head],clone,env)
            require(run(["git","rev-parse","HEAD"],work,env).strip()==head, "wrong restored role head")
            patch=target/"recovery"/("work-"+role+".patch")
            if patch.stat().st_size:
                require((target/"recovery"/("work-"+role+".base")).read_text().strip()==head, "patch base mismatch")
                run(["git","apply","--check",str(patch)],work,env)
                run(["git","apply",str(patch)],work,env)
            ancestor=subprocess.run(["git","merge-base","--is-ancestor",head,current],
                                    cwd=clone,env=env).returncode
            require(ancestor in (0,1), "Cannot establish restored head ancestry")
            if ancestor:
                scan_candidate(clone,current,head,role)
            heads[role]=head
        (report/"restored-heads.json").write_text(json.dumps(heads,indent=2)+"\n")
        config=scratch/"city.toml"
        config.write_text(CONFIG)
        city=scratch/"city"
        setup(city,scratch,config,env)
        run(["bd","config","set","types.custom",CUSTOM_TYPES],city,env)
        run(["bd","import","--input",str(target/"beads.jsonl")],city,env)
        validate_city(city,target,report)
    (report/"offline-success.txt").write_text("Exact source, all worktrees, native import and routing verified, no providers started.\n")


if __name__ == "__main__":
    mode=sys.argv[1]
    if mode=="types":
        print(CUSTOM_TYPES)
    elif mode=="prepare":
        prepare(Path(sys.argv[2]),Path(sys.argv[3]))
    elif mode=="native":
        validate_city(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]))
    elif mode=="offline":
        offline(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]).resolve())
    else:
        raise ValueError("unknown recovery mode")
