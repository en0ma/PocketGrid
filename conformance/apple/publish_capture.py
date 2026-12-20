"""Publish native observations separately from approved expected fixtures."""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ALLOWED = {"geometry.json", "view-behavior.json", "layout.json", "scroll.json",
           "layer.json", "control.json", "foundation.json", "timings.json",
           "device.json", "xcode.txt"}

def publish(source, destination):
    source, destination = Path(source), Path(destination)
    files = sorted(p for p in source.iterdir() if p.name in ALLOWED)
    if not {"timings.json", "device.json", "xcode.txt"} <= {p.name for p in files}:
        raise ValueError("missing provenance")
    timings = json.loads((source / "timings.json").read_text())
    if not timings or any(r["status"] != "success" for r in timings):
        raise ValueError("incomplete native experiment")
    destination.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for p in files:
        if p.is_symlink() or not p.is_file() or p.stat().st_size > 4_000_000:
            raise ValueError("invalid capture file")
        if p.suffix == ".json":
            json.loads(p.read_text())
        shutil.copyfile(p, destination / p.name)
        hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (destination / "manifest.json").write_text(json.dumps({
        "source_commit": os.environ["GITHUB_SHA"],
        "run_id": os.environ["GITHUB_RUN_ID"],
        "sha256": hashes,
        "status": "captured-not-promoted"
    }, indent=2) + "\n")

if __name__ == "__main__":
    publish(*sys.argv[1:])
