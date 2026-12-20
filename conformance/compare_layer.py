import json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from geometry import Affine
from layer import Layer

def compare(rows):
    root=Layer((200,200),(400,400))
    layer=Layer((100,120),(80,60),parent=root)
    p=(10,15)
    expected={}
    def record(name): expected[name]=layer.convert(p,root)
    record("default_anchor")
    layer.anchor=(0,0)
    record("zero_anchor")
    layer.anchor=(1,1)
    record("far_anchor")
    layer.origin=(5,7)
    record("bounds_origin")
    layer.transform=Affine(a=2,d=3)
    record("scale")
    layer.transform=Affine(a=0,b=1,c=-1,d=0)
    record("rotation")
    if len(rows)!=len(expected) or {r["case"] for r in rows}!=set(expected):
        raise AssertionError("reference coverage mismatch")
    for r in rows:
        if not all(math.isclose(a,r[k],abs_tol=1e-6,rel_tol=0) for a,k in zip(expected[r["case"]],("x","y"))):
            raise AssertionError(f"layer mismatch: {r}")
    return len(rows)
if __name__=="__main__":
    print("Layer matches:",compare(json.loads(Path(sys.argv[1]).read_text())))
