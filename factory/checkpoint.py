"""Validated task-state manifest; not a Gas City database backup."""
import json, os, pathlib, re, tempfile

ALLOWED = {"id", "status", "commit", "branch"}
STATUSES = {"pending","active","review","verified","blocked"}
def validate(tasks):
    if not isinstance(tasks,list) or len(tasks)>10000:
        raise ValueError("invalid task list")
    seen=set()
    for task in tasks:
        if not isinstance(task,dict) or set(task)-ALLOWED:
            raise ValueError("unexpected checkpoint fields")
        key=task.get("id")
        if not isinstance(key,str) or not re.fullmatch(r"[A-Z][A-Z0-9]{0,15}(?:-[A-Z0-9]{1,16}){0,3}",key) or key in seen:
            raise ValueError("invalid or duplicate task identifier")
        seen.add(key)
        if not isinstance(task.get("status"),str) or task["status"] not in STATUSES:
            raise ValueError("invalid status")
        if ("commit" in task)!=("branch" in task):
            raise ValueError("branch and commit must be paired")
        if "commit" in task:
            if not isinstance(task["commit"],str) or not re.fullmatch(r"[0-9a-f]{40}",task["commit"]) or task["branch"]!="agent/"+key:
                raise ValueError("invalid branch or commit")
    return tasks

def save(path,tasks):
    validate(tasks)
    path=pathlib.Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,delete=False) as f:
            temporary=f.name
            json.dump({"schema_version":1,"tasks":tasks},f,sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary,path)
        fd=os.open(path.parent,os.O_RDONLY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)

def load(path):
    path=pathlib.Path(path)
    if path.stat().st_size>4_000_000:
        raise ValueError("checkpoint too large")
    data=json.loads(path.read_text())
    if not isinstance(data,dict) or set(data)!={"schema_version","tasks"} or type(data["schema_version"]) is not int or data["schema_version"]!=1:
        raise ValueError("unsupported schema")
    return validate(data["tasks"])
