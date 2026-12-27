"""Production bridge for the quarantined 50874214787 checkpoint.

The offline review publishes a request, never an approval. Only a repository
owner's main-branch workflow dispatch with the exact request digest may prepare
a derived checkpoint. No agents or model APIs are invoked here.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from deterministic_reconciliation import SOURCE, CHECKPOINT
from deterministic_release_preflight import FILES, by_id, read_rows, require, sha, seal, validate
from select_checkpoint import select
from validate_gascity_isolation import ROLES, discover

SOURCE_MANIFEST = "c50a7ed9a14c409bfdd2643685821eb374783be4f0e764f64880a2edb0e39fa9"
SOURCE_LEDGER = "3909475fa67d03a6e3f5d0155f9f917f918cb862087216512e28cda29f1009e5"
PROPOSED_LEDGER = "e5d95f54c03a4acd89adf70ed922fbeeb6a8181dd81b1752b9c2953db876fd0a"
MISSING = {
    "227683f4713ed549e08987ceec0f48e759b932f1": "Original unavailable; retain existing E2 and reconstructed replacement pending independent exact-SHA review.",
    "51ef514947351c1502443e4211e7338a00652640": "Original unavailable; retain surviving R2 inventory, avoid duplicate research, review unknown delta separately.",
}
DISPOSITIONS = {
    "quarantine_operational_record": "Keep blocked and unassigned; preserve dependencies and archived original evidence.",
    "reopen_stale_claim": "Reopen stale ownership; retain scope, assignee, dependencies and surviving candidate evidence; no automatic acceptance.",
    "preserve_open": "Keep open with original dependencies; require normal native acceptance.",
    "preserve_candidate_pending_review": "Keep candidate and task open; require exact-SHA independent review.",
}
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"))+"\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def switch(value):
    return value == "true"


def pinned_checkpoint(source):
    cp = select(source/"checkpoints")
    require(cp.name == CHECKPOINT and sha(cp/"SHA256SUMS") == SOURCE_MANIFEST
            and sha(cp/"beads.jsonl") == SOURCE_LEDGER, "Unrecognized historical checkpoint")
    return cp


def approval_request(review, source, owner, run_id, attempt):
    require(str(run_id).isdigit() and str(attempt).isdigit(), "Invalid review run identity")
    cp = pinned_checkpoint(source)
    report = json.loads((review/"review.json").read_text())
    require(report["source_run"] == SOURCE and report["records"] == 1352 and
            report["proposed_ledger_sha256"] == PROPOSED_LEDGER and
            sha(review/"proposed-beads.jsonl") == PROPOSED_LEDGER, "Unexpected review ledger")
    main = (review/"integration-main.txt").read_text().strip()
    revision = (review/"integration-revision.txt").read_text().strip()
    require(SHA.fullmatch(main) and SHA.fullmatch(revision), "Invalid reviewed revisions")
    require(set(report["missing_commits"]) == set(MISSING), "Unexpected missing objects")
    decisions = {d["id"]: DISPOSITIONS[d["action"]] for d in report["decisions"]}
    require(len(decisions) == 37 and len(report["decisions"]) == 37, "Unexpected decision count")
    payload = {
        "reviewer": owner, "review_run_id": str(run_id), "review_run_attempt": str(attempt),
        "rationale": "Resume the existing native mission; preserve all 1352 records (15 open, 22 quarantined), dependencies and evidence; no automatic task closure or recovered-object claim.",
        "decisions": decisions, "missing_commits": MISSING,
        "binding": {"source_run": SOURCE, "checkpoint": CHECKPOINT,
                    "manifest": sha(cp/"SHA256SUMS"), "main": main, "revision": revision,
                    "files": {name: sha(review/name) for name in FILES}},
    }
    # The request only describes the approval that an authenticated owner
    # could provide. It is not an approval or a release marker.
    return {"schema": "pocketgrid-recovery-request-v1", "request": payload,
            "approval_sha256": digest(canonical({**payload, "approved": True}))}


def stage(review, source, owner, run_id, attempt):
    request = approval_request(review, source, owner, run_id, attempt)
    cp = pinned_checkpoint(source)
    target = review/"release-source"/"checkpoints"/CHECKPOINT
    shutil.copytree(cp, target)
    pinned_checkpoint(review/"release-source")
    (review/"approval-request.json").write_bytes(canonical(request))
    return request


def trusted_review(run_id, request, repo, current, tree, api, ancestor):
    require(str(run_id).isdigit() and SHA.fullmatch(current) and SHA.fullmatch(tree), "Invalid launch revision")
    run = api("actions/runs/"+str(run_id))
    workflow = api("actions/workflows/deterministic-recovery.yml")
    require(run.get("id") == int(run_id) and run.get("workflow_id") == workflow.get("id") and
            run.get("status") == "completed" and run.get("conclusion") == "success" and
            run.get("repository", {}).get("full_name") == repo and
            run.get("head_repository", {}).get("full_name") == repo and
            run.get("event") in ("pull_request", "workflow_dispatch") and
            (run.get("event") != "workflow_dispatch" or run.get("head_branch") == "main"),
            "Untrusted recovery review workflow")
    head = run.get("head_sha", "")
    require(SHA.fullmatch(head) and ancestor(head), "Review head not integrated into current main")
    payload = request["request"]
    require(payload["review_run_id"] == str(run_id) and
            payload["review_run_attempt"] == str(run.get("run_attempt")), "Review attempt mismatch")
    revision = payload["binding"]["revision"]
    main = payload["binding"]["main"]
    require(SHA.fullmatch(main) and SHA.fullmatch(revision) and ancestor(main), "Reviewed main is not an ancestor or invalid revision")
    commit = api("git/commits/"+revision)
    require(commit.get("sha") == revision and commit.get("tree", {}).get("sha") == tree and
            (revision == head or head in [p.get("sha") for p in commit.get("parents", [])]),
            "Reviewed tree differs from current main")
    artifacts = api("actions/runs/"+str(run_id)+"/artifacts?per_page=100")["artifacts"]
    matches = [a for a in artifacts if a.get("name") == "deterministic-recovery-review" and not a.get("expired")]
    require(len(matches) == 1, "Missing or ambiguous recovery review artifact")
    return run


def authorize(review, owner, actor, triggering_actor, ref, run_id, approval, repo, current, tree, api, ancestor):
    require(owner and owner == repo.split("/")[0] == actor == triggering_actor and
            ref == "refs/heads/main", "Only the repository owner may authorize a main-branch release")
    require(DIGEST.fullmatch(approval or ""), "Explicit approval digest required")
    source = review/"release-source"
    request = json.loads((review/"approval-request.json").read_text())
    run = trusted_review(run_id, request, repo, current, tree, api, ancestor)
    expected = approval_request(review, source, owner, run_id, run["run_attempt"])
    require(request == expected and approval == expected["approval_sha256"], "Approval digest or review evidence mismatch")
    return source, expected


def manifest(cp):
    return "".join(sha(p)+"  "+p.relative_to(cp).as_posix()+"\n"
                   for p in sorted(cp.rglob("*")) if p.is_file() and p != cp/"SHA256SUMS").encode()


def derive(source, review, destination, approval, current, tree, run_id):
    cp = pinned_checkpoint(source)
    target = destination/"checkpoints"/CHECKPOINT
    require(not destination.exists(), "Release destination already exists")
    shutil.copytree(cp, target)
    (target/"beads.jsonl").write_bytes((review/"proposed-beads.jsonl").read_bytes())
    (target/"SHA256SUMS").write_bytes(manifest(target))
    require(select(destination/"checkpoints") == target, "Derived checkpoint failed checksum validation")
    info = {"schema": "pocketgrid-production-release-v1", "source_run": SOURCE,
            "review_run_id": str(run_id), "approval_sha256": approval, "current_main": current,
            "tree": tree, "source_manifest": SOURCE_MANIFEST, "derived_manifest": sha(target/"SHA256SUMS"),
            "ledger": sha(target/"beads.jsonl"), "checkpoint": CHECKPOINT}
    (destination/"deterministic-release.json").write_bytes(canonical(info))
    return info


def verify_derived(source, review, destination, approval, current, tree, run_id):
    cp = pinned_checkpoint(source)
    target = select(destination/"checkpoints")
    require(target.name == CHECKPOINT, "Wrong derived checkpoint")
    original = {p.relative_to(cp).as_posix():sha(p) for p in cp.rglob("*") if p.is_file()}
    derived = {p.relative_to(target).as_posix():sha(p) for p in target.rglob("*") if p.is_file()}
    require(original.keys() == derived.keys() and all(original[k] == derived[k] for k in original
            if k not in ("beads.jsonl", "SHA256SUMS")), "Derived checkpoint altered preserved work")
    require(derived["beads.jsonl"] == sha(review/"proposed-beads.jsonl") == PROPOSED_LEDGER,
            "Derived ledger mismatch")
    expected = {"schema": "pocketgrid-production-release-v1", "source_run": SOURCE,
                "review_run_id": str(run_id), "approval_sha256": approval, "current_main": current,
                "tree": tree, "source_manifest": SOURCE_MANIFEST, "derived_manifest": derived["SHA256SUMS"],
                "ledger": PROPOSED_LEDGER, "checkpoint": CHECKPOINT}
    require(json.loads((destination/"deterministic-release.json").read_text()) == expected, "Production release binding mismatch")
    return expected


def release(mode, review, destination, owner, actor, triggering_actor, ref, run_id, approval, repo, current, tree, api, ancestor):
    source, request = authorize(review, owner, actor, triggering_actor, ref, run_id, approval, repo, current, tree, api, ancestor)
    payload = request["request"]
    main, revision = payload["binding"]["main"], payload["binding"]["revision"]
    if mode == "prepare":
        # Exclusive creation and no trust in an artifact-provided approval.
        with (review/"human-approval.json").open("xb") as f:
            f.write(canonical({**payload, "approved": True}))
        seal(review, source, approval, main, revision)
        derive(source, review, destination, approval, current, tree, run_id)
    else:
        require(json.loads((review/"offline-review-seal.json").read_text()) ==
                validate(review, source, approval, main, revision), "Offline review seal mismatch")
    return verify_derived(source, review, destination, approval, current, tree, run_id)


def verify_native(ledger, exported, ready):
    expected = by_id(read_rows(ledger))
    actual = by_id(read_rows(exported))
    require(expected.keys() <= actual.keys(), "Native import lost recovered ledger rows")
    for key, row in expected.items():
        for field in ("status", "assignee", "dependencies", "metadata"):
            require(row.get(field) == actual[key].get(field), "Native import changed "+key+"/"+field)
    quarantine = {k for k, r in expected.items() if r["status"] == "blocked"}
    ready_rows = json.loads(ready.read_text())
    require(isinstance(ready_rows, list) and not quarantine.intersection(r["id"] for r in ready_rows),
            "Blocked recovery tasks leaked into native ready")


def main():
    mode = sys.argv[1]
    if mode == "stage":
        print(stage(Path(sys.argv[2]), Path(sys.argv[3]), os.environ["GITHUB_REPOSITORY_OWNER"],
                    os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"])["approval_sha256"])
        return
    if mode == "native":
        verify_native(*map(Path, sys.argv[2:]))
        print("Actual native import and blocked-task ready isolation verified")
        return
    if mode == "routing":
        city, review = map(Path, sys.argv[2:])
        expected = json.loads((review/"gascity-routing.json").read_text())["actual"]
        env = {k: v for k, v in os.environ.items() if not k.startswith(("OPENROUTER_", "OPENCODE_"))}
        actual = {role: discover(city, role, env) for role in ROLES}
        require(all(set(actual[r]) == set(expected[r]) for r in ROLES), "Actual recovered native routing differs from review")
        print(json.dumps(actual, sort_keys=True))
        return
    require(mode in ("prepare", "verify"), "Unknown release command")
    require(os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and
            switch(os.environ.get("RELEASE_RECONCILED")) and switch(os.environ.get("SWARM_APPROVED")) and
            os.environ.get("RESUME_RUN_ID") == SOURCE, "Explicit deterministic release inputs required")
    repo = os.environ["GITHUB_REPOSITORY"]
    root = Path(os.environ["GITHUB_WORKSPACE"])
    current = os.environ["GITHUB_SHA"]
    tree = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD^{tree}"], text=True).strip()
    require(subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() == current,
            "Trusted checkout does not match workflow SHA")
    def api(path):
        return json.loads(subprocess.check_output(["gh", "api", "repos/"+repo+"/"+path], text=True, timeout=45))
    def ancestor(commit):
        return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, current]).returncode == 0
    result = release(mode, Path(sys.argv[2]), Path(sys.argv[3]), os.environ["GITHUB_REPOSITORY_OWNER"],
                     os.environ["GITHUB_ACTOR"], os.environ["GITHUB_TRIGGERING_ACTOR"], os.environ["GITHUB_REF"],
                     os.environ["DETERMINISTIC_REVIEW_RUN_ID"], os.environ["DETERMINISTIC_APPROVAL_SHA256"],
                     repo, current, tree, api, ancestor)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
