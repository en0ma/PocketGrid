"""CI exercise of the real recovery evidence. All simulated approval stays in tmp."""
from pathlib import Path
import json
import os
import shutil
import sys
import tempfile

from production_recovery import canonical, release, verify_derived, manifest, verify_native


def rejects(fn, label):
    try:
        fn()
    except (ValueError, OSError):
        return
    raise AssertionError(label+" unexpectedly accepted")


def smoke(review, native=False):
    original_request = json.loads((review/"approval-request.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        fixture = root/"review"
        shutil.copytree(review, fixture)
        dest = root/"resume"
        request = original_request["request"]
        owner = request["reviewer"]
        repo = owner+"/PocketGrid"
        run_id = request["review_run_id"]
        current = request["binding"]["revision"]
        tree = "a"*40
        run = {"id":int(run_id),"workflow_id":42,"status":"completed","conclusion":"success",
               "repository":{"full_name":repo},"head_repository":{"full_name":repo},
               "event":"workflow_dispatch","head_branch":"main","head_sha":current,
               "run_attempt":int(request["review_run_attempt"])}
        def api(path):
            if path == "actions/runs/"+run_id: return run
            if path == "actions/workflows/deterministic-recovery.yml": return {"id":42}
            if path == "git/commits/"+current: return {"sha":current,"tree":{"sha":tree}}
            if path.startswith("actions/runs/"+run_id+"/artifacts?"): return {"artifacts":[{"name":"deterministic-recovery-review","expired":False}]}
            raise AssertionError(path)
        def ancestor(sha):
            return sha in {current, request["binding"]["main"]}
        args = dict(review=fixture,destination=dest,owner=owner,actor=owner,triggering_actor=owner,
                    ref="refs/heads/main",run_id=run_id,approval=original_request["approval_sha256"],
                    repo=repo,current=current,tree=tree,api=api,ancestor=ancestor)
        rejects(lambda: release("prepare",**{**args,"actor":"someone-else"}),"foreign actor")
        rejects(lambda: release("prepare",**{**args,"approval":"0"*64}),"wrong digest")
        rejects(lambda: release("prepare",**{**args,"tree":"b"*40}),"wrong Git tree")
        run["conclusion"]="failure"
        rejects(lambda: release("prepare",**args),"failed CI")
        run["conclusion"]="success"
        assert not dest.exists() and not (fixture/"human-approval.json").exists()
        result = release("prepare",**args)
        assert release("verify",**args) == result
        cp=dest/"checkpoints"/result["checkpoint"]
        verify_native(cp/"beads.jsonl",fixture/"native-roundtrip.jsonl",fixture/"native-ready.json")
        if native:
            from validate_gascity_isolation import ROLES, setup, run as native_run, discover
            city=root/"city"
            config=root/"city.toml"
            config.write_text("""[workspace]
provider = "pocketgrid-opencode"
max_active_sessions = 10
[beads]
provider = "bd"
[session]
provider = "acp"
[providers.pocketgrid-opencode]
base = "builtin:opencode"
""")
            env={k:v for k,v in os.environ.items() if not k.startswith(("GC_","OPENROUTER_","OPENCODE_","BEADS_","DOLT_"))}
            env["GC_BEADS"]="bd"
            setup(city,root,config,env)
            coordinator=city/"agents/coordinator/agent.toml"
            coordinator.write_text(coordinator.read_text().replace("min_active_sessions = 0","min_active_sessions = 1"))
            native_run(["bd","import","--input",str(cp/"beads.jsonl")],city,env)
            dump=root/"actual-native.jsonl"; ready=root/"actual-ready.json"
            native_run(["bd","export","--output",str(dump)],city,env)
            ready.write_text(native_run(["bd","ready","--json","--limit","0"],city,env))
            verify_native(cp/"beads.jsonl",dump,ready)
            expected=json.loads((fixture/"gascity-routing.json").read_text())["actual"]
            for role in ROLES:
                assert set(discover(city,role,env))==set(expected[role]), role
            print("Derived checkpoint imported by pinned native Beads; all 10 actual routing queries match.")
        # Attacker recomputes a consistent manifest after altering a preserved head.
        head=cp/"engineer-2.head"
        head.write_text("f"*40+"\n")
        (cp/"SHA256SUMS").write_bytes(manifest(cp))
        rejects(lambda: release("verify",**args),"altered worktree")
        # No simulated authorization or seal is copied back into the CI artifact.
    assert not (review/"human-approval.json").exists()
    assert not (review/"offline-review-seal.json").exists()
    print("Real 1352-row evidence passed production release, native roundtrip, and rejection tests; no release authorized.")


if __name__ == "__main__":
    smoke(Path(sys.argv[1]), "--native" in sys.argv[2:])
