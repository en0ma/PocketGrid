import json,sys,math
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from layout import Rect,flexible_size,horizontal_insets_center_y

def compare(rows):
    initial=Rect(10,20,100,50)
    grow=flexible_size(initial,(200,200),(300,250))
    shrink=flexible_size(grow,(300,250),(150,120))
    expected={"autoresize_initial":initial,"autoresize_grow":grow,"autoresize_shrink":shrink,
              "constraints_initial":horizontal_insets_center_y((300,200),12,18,40),
              "constraints_resize":horizontal_insets_center_y((400,300),12,18,40)}
    if len(rows)!=len(expected) or {r["case"] for r in rows}!=set(expected):
        raise AssertionError("reference coverage mismatch")
    for row in rows:
        for key,value in asdict(expected[row["case"]]).items():
            if not math.isclose(value,row[key],rel_tol=0,abs_tol=1e-6):
                raise AssertionError(f'{row["case"]}: {key}: {value} != {row[key]}')
    return len(rows)

if __name__=="__main__":
    print("Layout matches:",compare(json.loads(Path(sys.argv[1]).read_text())))
