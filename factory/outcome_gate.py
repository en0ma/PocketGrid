"""Fail-closed acceptance boundary for native Gas City control beads."""
import json
import sys

def accepted(bead, expected_root, expected_ref):
    if not isinstance(bead, dict) or not expected_root or not expected_ref:
        return False
    meta = bead.get("metadata")
    return (isinstance(meta, dict)
            and bead.get("status") == "closed"
            and meta.get("gc.root_bead_id") == expected_root
            and meta.get("gc.step_ref") == expected_ref
            and meta.get("gc.outcome") == "pass")

def main():
    if len(sys.argv) != 4:
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            bead = json.load(f)
        return 0 if accepted(bead, sys.argv[2], sys.argv[3]) else 1
    except (OSError, ValueError):
        return 1

if __name__ == "__main__":
    sys.exit(main())
