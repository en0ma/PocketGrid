"""Sanitized task-state manifest; not a Gas City database backup."""
import json, os, pathlib, tempfile
ALLOWED = {"id", "status", "commit", "branch"}
def save(path, tasks):
    for task in tasks:
        if set(task) - ALLOWED or not isinstance(task.get("id"), str):
            raise ValueError("unexpected checkpoint fields")
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump({"schema_version": 1, "tasks": tasks}, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)
def load(path):
    data = json.loads(pathlib.Path(path).read_text())
    if data["schema_version"] != 1:
        raise ValueError("unsupported schema")
    return data["tasks"]
