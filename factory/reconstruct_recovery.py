"""Offline recovery of the two pinned PocketGrid runs; no agent execution."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from select_checkpoint import select
from recovery_snapshot import SECRET, snapshot

ROLES = {
    "coordinator": None,
    "research-1": "0db7d3727d8d548c8396dec6420519031415b745",
    "research-2": "a9d638e6e7cf4d06b2704494958f77d6f9e990d5",
    "engineer-1": "cc76eb0c235b15b882f3b24480e1a9bf17dfa50e",
    "engineer-2": "15715af7a351215c73b93314bb961e0ec1102af8",
    "engineer-3": "444c59522d2788f3cacd0ffac1b44e4382941674",
    "engineer-4": "ff23cece81ffbb5cdf1014ccc421032c657e9a0b",
    "verifier-1": "a51ea2dbf0c1d0ef06470668ba4bf2d273f66212",
    "verifier-2": "abbd6e9ead2a7371f79b910270d0e1536ceb13b1",
    "infrastructure": "301f1525547aed6729b42cb45cf40a5f5abbaeee",
}
PATCH_ROLES = {"research-1", "engineer-1"}

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *map(str,args)], stderr=None).decode().strip()

def run(root, old, recent, output, workdir):
    checkpoint = select(old / "checkpoints")
    base = git(root, "rev-parse", "HEAD")
    git(root, "cat-file", "-e", (checkpoint / "base").read_text().strip()+"^{commit}")
    stage = output / "checkpoints" / ".partial-reconstruction"
    stage.mkdir(parents=True)
    workdir.mkdir(parents=True)
    ledger = (checkpoint / "beads.jsonl").read_bytes()
    if SECRET.search(ledger):
        raise ValueError("Potential credential in ledger")
    for line in ledger.splitlines():
        if line.strip() and not json.loads(line).get("id"):
            raise ValueError("Invalid ledger record")
    (stage / "beads.jsonl").write_bytes(ledger)
    (stage / "base").write_text(base+"\n")
    report = {}
    for role, preferred in ROLES.items():
        old_head = (checkpoint / (role+".head")).read_text().strip()
        bundle = checkpoint / (role+".bundle")
        if bundle.is_file():
            git(root, "bundle", "verify", bundle)
            git(root, "fetch", bundle, "HEAD")
        git(root, "cat-file", "-e", old_head+"^{commit}")
        head = preferred or old_head
        git(root, "cat-file", "-e", head+"^{commit}")
        common = git(root, "merge-base", base, head)
        work = workdir / ("work-"+role)
        git(root, "worktree", "add", "--detach", work, head)
        (stage / (role+".head")).write_text(head+"\n")
        if common != head:
            scan = subprocess.check_output(["git","-C",str(work),"log","--format=","--patch","--no-ext-diff",base+".."+head])
            if SECRET.search(scan):
                raise ValueError("Potential credential in candidate "+role)
            dest = stage / (role+".bundle")
            git(work, "bundle", "create", dest, common+"..HEAD")
            git(root, "bundle", "verify", dest)
        source = recent / "recovery" if role in PATCH_ROLES else checkpoint / "recovery"
        patch = source / ("work-"+role+".patch")
        restored = False
        if patch.is_file() and patch.stat().st_size:
            patch_base = (source / ("work-"+role+".base")).read_text().strip()
            if patch_base == head:
                if SECRET.search(patch.read_bytes()):
                    raise ValueError("Potential credential in patch "+role)
                git(work, "apply", "--check", patch)
                git(work, "apply", patch)
                dest = stage / "recovery"
                dest.mkdir(exist_ok=True)
                shutil.copyfile(patch, dest / patch.name)
                (dest / ("work-"+role+".base")).write_text(head+"\n")
                restored = True
            elif role in PATCH_ROLES:
                raise ValueError("Latest patch base mismatch "+role)
        if role in PATCH_ROLES and not restored:
            raise ValueError("Missing required latest patch "+role)
        report[role] = {"old_head":old_head,"selected_head":head,"patch_restored":restored}
    (stage / "SHA256SUMS").write_text("".join(
        hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(stage).as_posix()+"\n"
        for p in sorted(stage.rglob("*")) if p.is_file()))
    final = stage.with_name("20261221T190900-reconstructed")
    stage.rename(final)
    if select(final.parent) != final:
        raise ValueError("Reconstructed checkpoint validation failed")
    (output / "reconciliation.json").write_text(json.dumps({
        "roles":report,"ledger":"historical; coordinator reconciliation required",
        "missing":["227683f4713ed549e08987ceec0f48e759b932f1","51ef514947351c1502443e4211e7338a00652640"]
    },indent=2)+"\n")

if __name__ == "__main__":
    run(*map(lambda p: Path(p).resolve(),sys.argv[1:]))
