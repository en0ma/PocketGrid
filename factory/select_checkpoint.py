"""Select newest complete, checksum-verified checkpoint; reject unsafe paths."""
import hashlib,re,sys
from pathlib import Path

def select(root):
    for d in sorted(Path(root).iterdir(),reverse=True):
        if not d.is_dir() or d.is_symlink() or d.name.startswith("."): continue
        try:
            entries={}
            for line in (d/"SHA256SUMS").read_text().splitlines():
                digest,name=line.split("  ",1)
                p=Path(name)
                if p.is_absolute() or ".." in p.parts or not re.fullmatch("[0-9a-f]{64}",digest): raise ValueError()
                f=d/p
                if any(x.is_symlink() for x in [f,*f.parents] if x!=d.parent) or not f.is_file(): raise ValueError()
                if hashlib.sha256(f.read_bytes()).hexdigest()!=digest: raise ValueError()
                if p.as_posix() in entries: raise ValueError("duplicate manifest entry")
                entries[p.as_posix()]=digest
            if not {"base","beads.jsonl"} <= entries.keys(): continue
            roles=["coordinator","research-1","research-2","engineer-1","engineer-2","engineer-3","engineer-4","verifier-1","verifier-2","infrastructure"]
            if not all(role+".head" in entries for role in roles): continue
            if any(p.is_symlink() for p in d.rglob("*")): continue
            if set(entries)!={p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file() and p.name!="SHA256SUMS"}: continue
            return d
        except (OSError,ValueError): continue
    raise ValueError("No complete verified checkpoint")

if __name__=="__main__":
    print(select(sys.argv[1]))
