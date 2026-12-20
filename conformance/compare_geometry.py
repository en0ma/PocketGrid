import json
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from geometry import Affine,View

def predictions():
    root=View((200,200),(400,400))
    parent=View((120,130),(200,200),parent=root)
    child=View((35,45),(50,60),parent=parent)
    p=(3,4)
    result={"nested_to_root":child.convert(p,root)}
    result["nested_roundtrip"]=root.convert(result["nested_to_root"],child)
    parent.origin=(7,9)
    result["bounds_offset"]=child.convert(p,root)
    parent.origin=(0,0)
    child.transform=Affine(a=2,d=3)
    result["scaled"]=child.convert(p,parent)
    child.transform=Affine(a=0,b=1,c=-1,d=0)
    result["rotated"]=child.convert(p,parent)
    child.transform=Affine()
    sibling=View((105,115),(50,50),parent=parent)
    result["sibling"]=child.convert(p,sibling)
    return result

def compare(rows):
    expected=predictions()
    if len(rows)!=len(expected) or {r["case"] for r in rows}!=set(expected):
        raise AssertionError("reference coverage mismatch")
    for row in rows:
        actual=expected[row["case"]]
        for a,b in zip(actual,(row["x"],row["y"])):
            if not math.isclose(a,b,rel_tol=0,abs_tol=1e-6):
                raise AssertionError(f'{row["case"]}: {actual} != native {row}')
    return len(rows)

if __name__=="__main__":
    print("Geometry matches:",compare(json.loads(Path(sys.argv[1]).read_text())))
