"""A task branch must contain only commits explicitly attributed to one bead."""
import re
import subprocess

TASK = re.compile(r"pc-[a-z0-9]+(?:\.[0-9]+)*")
def identify(messages, known_ids):
    ids = set()
    if not messages:
        return None
    for message in messages:
        trailers = re.findall(r"(?m)^PocketGrid-Bead: ([^\s]+)$", message)
        if len(trailers) != 1 or not TASK.fullmatch(trailers[0]) or trailers[0] not in known_ids:
            return None
        ids.add(trailers[0])
    return next(iter(ids)) if len(ids) == 1 else None

def candidate(work, base, head, known_ids):
    def git(*args):
        return subprocess.check_output(["git","-C",work,*args],text=True)
    commits = git("rev-list",base+".."+head).splitlines()
    return identify([git("show","-s","--format=%B",sha) for sha in commits],known_ids)

if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    work, base, head, ledger = sys.argv[1:]
    ids = {json.loads(line)["id"] for line in Path(ledger).read_text().splitlines() if line.strip()}
    task = candidate(work, base, head, ids)
    if task is None:
        sys.exit(1)
    print(task)
