"""Read-only swarm telemetry; never publish raw task text or credentials."""
import datetime,json,os,re,subprocess,sys,urllib.request
from pathlib import Path

ROLES={"coordinator","research-1","research-2","engineer-1","engineer-2","engineer-3","engineer-4","verifier-1","verifier-2","infrastructure"}
STATUSES={"open","in_progress","blocked","closed","ready","deferred","pending","review","done"}
def summarize(payload):
    rows=payload if isinstance(payload,list) else payload.get("beads",payload.get("issues")) if isinstance(payload,dict) else None
    if not isinstance(rows,list): raise ValueError("unrecognized bead list schema")
    counts={}
    owners={}
    for row in rows:
        if not isinstance(row,dict): continue
        status=row.get("status")
        status=status if isinstance(status,str) and status in STATUSES else "other"
        counts[status]=counts.get(status,0)+1
        owner=row.get("assignee")
        if isinstance(owner,str) and owner in ROLES:
            bucket=owners.setdefault(owner,{})
            bucket[status]=bucket.get(status,0)+1
    return {"total":len(rows),"statuses":counts,"assigned_by_role":owners}

def snapshot():
    result={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        proc=subprocess.run(["gc","beads","list","--format=json"],capture_output=True,text=True,timeout=15,check=True)
        result["beads"]=summarize(json.loads(proc.stdout))
        result["beads_scope"]="default native list; not a completion ledger"
    except (OSError,ValueError,subprocess.SubprocessError):
        result["beads_error"]="native list unavailable or schema unrecognized"
    try:
        req=urllib.request.Request("https://openrouter.ai/api/v1/key",headers={"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]})
        with urllib.request.urlopen(req,timeout=15) as r: data=json.load(r)["data"]
        result["key_usage"]={k:data[k] for k in ("usage","limit","limit_remaining") if isinstance(data.get(k),(int,float)) and not isinstance(data[k],bool)}
    except Exception:
        result["key_usage_error"]="usage endpoint unavailable"
    return result

def main():
    directory=Path(sys.argv[1])
    directory.mkdir(parents=True,exist_ok=True)
    result=snapshot()
    line=json.dumps(result,allow_nan=False)
    with (directory/"timeline.jsonl").open("a") as f: f.write(line+"\n")
    tmp=directory/"progress.tmp"
    tmp.write_text(line+"\n")
    tmp.replace(directory/"progress.json")
    print(line,flush=True)
    # GitHub's native job summary provides a readable dashboard without hosting.
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        beads=result.get("beads",{})
        usage=result.get("key_usage",{})
        rows=["## PocketGrid swarm — latest snapshot","",f"UTC: {result['timestamp']}","","| Metric | Value |","|---|---|",f"| Total beads | {beads.get('total','Unavailable')} |"]
        for status,count in sorted(beads.get("statuses",{}).items()):
            rows.append(f"| {status} | {count} |")
        for key in ("usage","limit","limit_remaining"):
            rows.append(f"| OpenRouter key {key} | {usage.get(key,'Unavailable')} |")
        rows.extend(["","### Task ownership","","| Agent | Status counts |","|---|---|"])
        for role,counts in sorted(beads.get("assigned_by_role",{}).items()):
            rows.append(f"| {role} | "+", ".join(f"{k}: {v}" for k,v in sorted(counts.items()))+" |")
        for key in ("beads_error","key_usage_error"):
            if key in result: rows.append("\n"+result[key])
        Path(summary).write_text("\n".join(rows)+"\n")

if __name__=="__main__": main()
