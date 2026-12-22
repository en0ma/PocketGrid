"""Preserve allowlisted unfinished source as local recovery patches, never as accepted commits."""
import re,subprocess,sys
from pathlib import Path

ROLE=re.compile(r"work-(coordinator|research-[12]|engineer(?:-[1-4])?|verifier-[12]|infrastructure)")
ROOTS={"runtime","sdk","engine","conformance","research","backends","platform","agents","streaming"}
SUFFIXES={".py",".swift",".c",".h",".cpp",".hpp",".m",".mm",".rs",".ts",".js",".md",".json",".toml"}
SECRET=re.compile(rb"(?i)(sk-or-v1-|gh[pousr]_[a-z0-9]+|github_pat_|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:api[_-]?key|password|secret|token)\s*[:=]\s*[\"'][^\"'\s]{8,})")
def git(work,*args):
    return subprocess.check_output(["git","-C",str(work),*args],timeout=15)
def allowed(name):
    p=Path(name)
    return len(p.parts)>1 and (p.parts[0] in ROOTS or (len(p.parts)==2 and p.parts[0]=="factory" and p.name.startswith("test_") and p.suffix==".py")) and p.suffix in SUFFIXES and all(not x.startswith(".") for x in p.parts) and not any(x in name.lower() for x in ("credential","secret","password","token","private_key"))
def snapshot(work,dest):
    names=set(git(work,"diff","--name-only","-z","HEAD").decode().split("\0"))
    names.update(git(work,"ls-files","--others","--exclude-standard","-z").decode().split("\0"))
    patches=[]
    for name in sorted(names):
        if not allowed(name): continue
        path=work/name
        if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_size>262144)): continue
        if git(work,"ls-files","--",name):
            patch=git(work,"diff","--no-ext-diff","--no-renames","HEAD","--",name)
        else:
            result=subprocess.run(["git","-C",str(work),"diff","--no-index","--","/dev/null",name],capture_output=True,timeout=15)
            if result.returncode!=1: continue
            patch=result.stdout
        if len(patch)<=524288 and b"Binary files" not in patch and not SECRET.search(patch): patches.append(patch)
    dest.mkdir(parents=True,exist_ok=True)
    out=dest/(work.name+".patch")
    tmp=out.with_suffix(".tmp")
    tmp.write_bytes(b"".join(patches))
    tmp.replace(out)
    (dest/(work.name+".base")).write_bytes(git(work,"rev-parse","HEAD"))
if __name__=="__main__":
    for work in [*Path(sys.argv[1]).glob("work-*"), *Path(sys.argv[1]).glob("tasks/pc-*")]:
        if not work.is_symlink() and (ROLE.fullmatch(work.name) or re.fullmatch(r"pc-[a-z0-9]+(?:\.[0-9]+)*",work.name)):
            try: snapshot(work,Path(sys.argv[2]))
            except (OSError,subprocess.SubprocessError,UnicodeError): print("Recovery snapshot failed:",work.name)
