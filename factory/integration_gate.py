"""Evidence predicate; caller must authenticate reviewer identity independently."""
import re

def accepted(candidate, review, ci):
    sha = candidate.get("head")
    author = candidate.get("role")
    task = candidate.get("task")
    if not isinstance(sha,str) or not re.fullmatch(r"[0-9a-f]{40}",sha):
        return False
    if author not in {"engineer-1","engineer-2","engineer-3","engineer-4"} or not task:
        return False
    if review.get("role") not in {"verifier-1","verifier-2"}:
        return False
    return (review.get("task")==task and review.get("head")==sha
            and review.get("verdict")=="accept"
            and ci.get("head")==sha and ci.get("conclusion")=="success"
            and ci.get("status")=="completed")
