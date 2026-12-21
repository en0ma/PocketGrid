import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from foundation import count_graphemes,utf8_count,utf16_count,swift_equal,ns_equal

# Cases mirror conformance/apple/FoundationProbe.swift exactly (run 50641221348).
STRINGS=["abc","\u00e9","e\u0301","\U0001F600","\U0001F468\u200d\U0001F469\u200d\U0001F467\u200d\U0001F466"]

def predictions():
    rows=[]
    for index,value in enumerate(STRINGS):
        rows.append({"case":"string_%d"%index,"utf16":utf16_count(value),
                     "graphemes":count_graphemes(value),"utf8":utf8_count(value)})
    a="\u00e9"
    b="e\u0301"
    rows.append({"case":"canonical_equality","swift":swift_equal(a,b),"ns":ns_equal(a,b)})
    return rows

def _exact(a,b):
    if isinstance(a,bool) or isinstance(b,bool):
        return isinstance(a,bool) and isinstance(b,bool) and a==b
    if isinstance(a,int) or isinstance(b,int):
        return type(a) is int and type(b) is int and a==b
    return a==b

def compare(rows):
    expected=predictions()
    if len(rows)!=len(expected) or {r["case"] for r in rows}!={r["case"] for r in expected}:
        raise AssertionError("reference coverage mismatch")
    mismatches=[]
    for row in rows:
        exp=next(r for r in expected if r["case"]==row["case"])
        if set(row.keys())!=set(exp.keys()):
            raise AssertionError(f"field coverage mismatch for {row['case']}: {sorted(row)} vs {sorted(exp)}")
        for k,v in exp.items():
            if k=="case": continue
            if k not in row or not _exact(v,row[k]):
                mismatches.append((row["case"],k,v,row.get(k)))
    if mismatches:
        raise AssertionError(f"runtime/native mismatches: {mismatches}")
    return len(rows)

if __name__=="__main__":
    print("Foundation matches:",compare(json.loads(Path(sys.argv[1]).read_text())))