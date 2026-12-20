"""Detect lack of observable activity without treating open-list shrinkage as completion."""
def stalled(rows,window=15):
    if len(rows)<window+1: return False
    recent=rows[-window-1:]
    if any("key_usage" not in r or "beads" not in r for r in recent): return False
    first=recent[0]
    return all(r["key_usage"].get("usage")==first["key_usage"].get("usage") and r["beads"]==first["beads"] for r in recent) and "usage" in first["key_usage"]

def recent_acp_activity(directory, seconds=900, now=None):
    import json,time
    from datetime import datetime
    from pathlib import Path
    cutoff=(time.time() if now is None else now)-seconds
    for path in Path(directory).glob("*.jsonl"):
        try:
            with path.open() as stream:
                for line in stream:
                    try:
                        row=json.loads(line)
                        if row.get("direction")=="from_agent" and row.get("update") in ("tool_call","tool_call_update","agent_message_chunk") and datetime.fromisoformat(row["time"]).timestamp()>=cutoff:
                            return True
                    except (ValueError,KeyError,TypeError): continue
        except OSError: continue
    return False

if __name__=="__main__":
    import json,sys
    from pathlib import Path
    p=Path(sys.argv[1])
    sys.exit(0 if p.exists() and stalled([json.loads(x) for x in p.read_text().splitlines()]) and not recent_acp_activity(p.parent / "acp") else 1)
