import json,os,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parent
PROBES={"Geometry":("geometry",6),"ViewBehavior":("view-behavior",12),"Layout":("layout",5),"Scroll":("scroll",6),"Layer":("layer",6),"Control":("control",6),"FoundationProbe":("foundation",6)}
def run():
    temp=Path(os.environ["RUNNER_TEMP"])
    out=temp/"reference"
    out.mkdir(exist_ok=True)
    requested=os.environ.get("PROBES","all")
    names=list(PROBES) if requested=="all" else requested.split()
    if not names or len(set(names))!=len(names) or not set(names)<=PROBES.keys():
        raise ValueError("invalid probe selection")
    sdk=subprocess.check_output(["xcrun","--sdk","iphonesimulator","--show-sdk-path"],text=True).strip()
    arch=subprocess.check_output(["uname","-m"],text=True).strip()
    (out/"xcode.txt").write_bytes(subprocess.check_output(["xcodebuild","-version"]))
    (out/"device.json").write_bytes(subprocess.check_output(["xcrun","simctl","list","devices","booted","-j"]))
    def compile_one(name):
        start=time.monotonic()
        binary=temp/("probe-"+name)
        subprocess.run(["xcrun","--sdk","iphonesimulator","swiftc","-sdk",sdk,"-target",arch+"-apple-ios17.0-simulator",str(ROOT/(name+".swift")),"-o",str(binary)],check=True,timeout=180)
        return binary,time.monotonic()-start
    results=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs={name:pool.submit(compile_one,name) for name in names}
        for name in names:
            record={"probe":name}
            try:
                binary,record["compile_seconds"]=jobs[name].result()
                start=time.monotonic()
                raw=subprocess.check_output(["xcrun","simctl","spawn",os.environ["UDID"],str(binary)],timeout=90)
                record["execute_seconds"]=time.monotonic()-start
                filename,count=PROBES[name]
                rows=json.loads(raw)
                if not isinstance(rows,list) or len(rows)!=count or len({r["case"] for r in rows})!=count:
                    raise ValueError("unexpected observation coverage")
                (out/(filename+".json")).write_bytes(raw)
                print(name,rows,flush=True)
                record["status"]="success"
            except Exception as exc:
                record.update(status="failure",error=str(exc))
            results.append(record)
            (out/"timings.json").write_text(json.dumps(results,indent=2))
    if any(r["status"]!="success" for r in results):
        raise SystemExit(1)
if __name__=="__main__":
    run()
