"""Scan candidate history without placing matching bytes in logs or on disk."""
import re
import subprocess
import sys

from recovery_snapshot import SECRET

SHA = re.compile(r"[0-9a-f]{40}")
ROLE = re.compile(r"(?:coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure|task-pc-[a-z0-9]+(?:\.[0-9]+)*)")


def scan_candidate(repo, base, head, role):
    if not SHA.fullmatch(base) or not SHA.fullmatch(head) or not ROLE.fullmatch(role):
        raise ValueError("invalid candidate scan identity")
    history = subprocess.check_output(
        ["git", "-C", str(repo), "log", "--no-color", "--format=%B", "--patch",
         "-m", "--no-ext-diff", "--no-textconv", base + ".." + head],
        timeout=120, stderr=subprocess.DEVNULL)
    if SECRET.search(history):
        raise ValueError("Potential credential in candidate: " + role + " at " + head +
                         "; content withheld; last verified checkpoint retained")


if __name__ == "__main__":
    try:
        scan_candidate(*sys.argv[1:])
    except (ValueError, subprocess.SubprocessError) as exc:
        # CalledProcessError can contain arbitrary command information. Do not print it.
        sys.exit(str(exc) if isinstance(exc, ValueError) else "Candidate history scan failed")
