"""Detect lack of observable activity without treating open-list shrinkage as completion."""
def stalled(rows,window=15):
    if len(rows)<window+1: return False
    recent=rows[-window-1:]
    if any("key_usage" not in r or "beads" not in r for r in recent): return False
    first=recent[0]
    return all(r["key_usage"].get("usage")==first["key_usage"].get("usage") and r["beads"]==first["beads"] for r in recent) and "usage" in first["key_usage"]

if __name__=="__main__":
    import json,sys
    from pathlib import Path
    p=Path(sys.argv[1])
    sys.exit(0 if p.exists() and stalled([json.loads(x) for x in p.read_text().splitlines()]) else 1)
