import hashlib
import json
from pathlib import Path
import sys
from select_checkpoint import select

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def binding(root):
    checkpoint=select(root/"checkpoints")
    report=root/"coordinator-reconciliation.json"
    ack=root/"reconciliation-ack.json"
    data=json.loads(report.read_text())
    if str(data["run_id"]) != str(json.loads(ack.read_text())["run_id"]):
        raise ValueError("Acknowledgement mismatch")
    return {"checkpoint":checkpoint.name,"manifest":digest(checkpoint/"SHA256SUMS"),"report":digest(report),"ack":digest(ack)}

def main(root, seal=False):
    marker=root/"reconciliation-release.json"
    current=binding(root)
    if seal:
        marker.write_text(json.dumps(current,sort_keys=True)+"\n")
    elif json.loads(marker.read_text()) != current:
        raise ValueError("Release evidence does not match selected checkpoint")

if __name__=="__main__":
    main(Path(sys.argv[1]),len(sys.argv)==3 and sys.argv[2]=="seal")
