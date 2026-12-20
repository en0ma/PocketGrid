"""Publish only allowlisted telemetry to the dedicated state branch."""
import base64,json,os,re,sys,urllib.request,urllib.error,math
from pathlib import Path
from swarm_observe import ROLES,STATUSES

def clean(raw):
    out={}
    if isinstance(raw.get("timestamp"),str) and re.fullmatch(r"[0-9T:.+Z-]{10,40}",raw["timestamp"]): out["timestamp"]=raw["timestamp"]
    def counts(v):
        return {k:n for k,n in v.items() if k in STATUSES|{"other"} and type(n) is int and 0<=n<=1000000} if isinstance(v,dict) else {}
    b=raw.get("beads")
    if isinstance(b,dict):
        out["beads"]={"statuses":counts(b.get("statuses")),"assigned_by_role":{k:counts(v) for k,v in b.get("assigned_by_role",{}).items() if k in ROLES}}
        if type(b.get("total")) is int and 0<=b["total"]<=1000000: out["beads"]["total"]=b["total"]
    u=raw.get("key_usage")
    if isinstance(u,dict): out["key_usage"]={k:v for k,v in u.items() if k in {"usage","limit","limit_remaining"} and type(v) in (int,float) and math.isfinite(v)}
    for k in ("beads_error","key_usage_error"):
        if k in raw: out[k]=True
    return out

def main():
    p=Path(sys.argv[1])
    if p.stat().st_size>65536: raise ValueError("snapshot too large")
    data=clean(json.loads(p.read_text()))
    run=os.environ["GITHUB_RUN_ID"]
    attempt=os.environ["GITHUB_RUN_ATTEMPT"]
    if not run.isdecimal() or not attempt.isdecimal(): raise ValueError("invalid run")
    data.update(run_id=run,attempt=attempt)
    url="https://api.github.com/repos/en0ma/PocketGrid/contents/telemetry/"+run+"-"+attempt+".json"
    headers={"Authorization":"Bearer "+os.environ["SWARM_PUBLISH_TOKEN"],"Accept":"application/vnd.github+json","Content-Type":"application/json"}
    body={"branch":"factory/telemetry","message":"Swarm telemetry "+run,"content":base64.b64encode((json.dumps(data,indent=2)+"\n").encode()).decode()}
    try:
        with urllib.request.urlopen(urllib.request.Request(url+"?ref=factory%2Ftelemetry",headers=headers),timeout=15) as r: body["sha"]=json.load(r)["sha"]
    except urllib.error.HTTPError as e:
        if e.code!=404: raise
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers,data=json.dumps(body).encode(),method="PUT"),timeout=15) as r: print("Telemetry published",r.status)
if __name__=="__main__": main()
