import json,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from scroll import ScrollView

def compare(rows):
    s=ScrollView((200,300),(500,800))
    expected={}
    def record(name):
        expected[name]=(*s.offset,*s.bounds_origin)
    record("initial")
    s.set_offset(50,120)
    record("normal")
    s.set_offset(-30,-40)
    record("negative_programmatic")
    s.set_offset(900,1000)
    record("beyond_content")
    s.set_insets(20,10,30,40)
    record("inset_change")
    s.reveal(400,700,30,30)
    record("reveal_rect")
    if len(rows)!=len(expected) or {r["case"] for r in rows}!=set(expected):
        raise AssertionError("reference coverage mismatch")
    for r in rows:
        if not all(math.isclose(a,r[k],abs_tol=1e-6,rel_tol=0) for a,k in zip(expected[r["case"]],("x","y","boundsX","boundsY"))):
            raise AssertionError(f"scroll mismatch: {r}")
    return len(rows)

if __name__=="__main__":
    print("Scroll matches:",compare(json.loads(Path(sys.argv[1]).read_text())))
