import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from geometry import View
from hit_testing import HitView

def predictions():
    root=HitView("root",View((100,100),(200,200)))
    back=HitView("back",View((60,60),(100,100),parent=root.geometry))
    front=HitView("front",View((70,70),(100,100),parent=root.geometry))
    root.add(back)
    root.add(front)
    result={}
    def record(name,point=(30,30)):
        hit=root.hit(point)
        result[name]=hit.name if hit else "none"
    record("overlap")
    front.hidden=True
    record("hidden")
    front.hidden=False
    front.interactive=False
    record("interaction_disabled")
    front.interactive=True
    for alpha in (0.0,0.009,0.01,0.011,0.02,1.0):
        front.alpha=alpha
        record(f"alpha_{alpha}")
    root.children.reverse()
    record("reordered")
    record("outside",(201,30))
    record("root_edge",(200,30))
    return result

def compare(rows):
    expected=predictions()
    actual={r["case"]:r["result"] for r in rows}
    if len(rows)!=len(expected) or actual.keys()!=expected.keys():
        raise AssertionError("reference coverage mismatch")
    mismatches={k:(expected[k],actual[k]) for k in expected if expected[k]!=actual[k]}
    if mismatches:
        raise AssertionError(f"runtime/native mismatches: {mismatches}")
    return len(rows)

if __name__=="__main__":
    print("Hit testing matches:",compare(json.loads(Path(sys.argv[1]).read_text())))
