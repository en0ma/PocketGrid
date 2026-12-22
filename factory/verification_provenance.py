"""Fail-closed evidence checks. Callers must retrieve metadata from GitHub directly."""
import re

def verified(run, jobs, evidence, task, head, trusted_workflow_sha, workflow_id):
    if not re.fullmatch(r"[0-9a-f]{40}", head):
        return False
    if not re.fullmatch(r"pc-[a-z0-9]+(?:\.[0-9]+)*", task):
        return False
    return (
        run.get("workflow_id") == workflow_id
        and run.get("event") == "workflow_dispatch"
        and run.get("head_branch") == "main"
        and run.get("head_sha") == trusted_workflow_sha
        and run.get("status") == "completed"
        and run.get("conclusion") == "success"
        and evidence == {
            "head": head, "task": task,
            "run_id": str(run.get("id")),
            "run_attempt": str(run.get("run_attempt")),
            "workflow_sha": trusted_workflow_sha,
            "verdict": "tests_passed",
        }
        and all(any(j.get("name") == name and j.get("conclusion") == "success"
                    and j.get("run_id") == run.get("id")
                    and j.get("run_attempt") == run.get("run_attempt")
                    for j in jobs) for name in ("verify", "attest"))
    )

def approved(reviews, head, trusted_reviewers, author):
    """Human fallback only; never equate automated tests with semantic approval."""
    latest = {}
    for review in sorted(reviews, key=lambda r: r.get("id", 0)):
        user = review.get("user", {}).get("login")
        if user in trusted_reviewers and user != author and review.get("state") in (
            "APPROVED", "CHANGES_REQUESTED", "DISMISSED"
        ):
            latest[user] = review
    return bool(latest) and not any(r["state"] == "CHANGES_REQUESTED" for r in latest.values()) and any(
        r["state"] == "APPROVED" and r.get("commit_id") == head for r in latest.values()
    )
