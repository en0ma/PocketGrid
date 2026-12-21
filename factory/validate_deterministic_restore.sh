#!/usr/bin/env bash
set -euo pipefail
source_dir="$(realpath "$1")"
review="$(realpath "$2")"
checkpoint="$(python3 factory/select_checkpoint.py "$source_dir/checkpoints")"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
git clone --no-local --no-hardlinks . "$scratch/clone"
for file in "$checkpoint"/*.head; do
  role="$(basename "$file" .head)"
  head="$(cat "$file")"
  if test -f "$checkpoint/$role.bundle"; then
    git -C "$scratch/clone" bundle verify "$checkpoint/$role.bundle"
    git -C "$scratch/clone" fetch "$checkpoint/$role.bundle" HEAD
  fi
  git -C "$scratch/clone" worktree add --detach "$scratch/$role" "$head"
  test "$(git -C "$scratch/$role" rev-parse HEAD)" = "$head"
  patch="$checkpoint/recovery/work-$role.patch"
  if test -s "$patch"; then
    test "$(cat "$checkpoint/recovery/work-$role.base")" = "$head"
    git -C "$scratch/$role" apply --check "$patch"
    git -C "$scratch/$role" apply "$patch"
  fi
done
printf 'fresh clone and all worktrees restored\n' > "$review/restore-result.txt"
git config --global user.name 'PocketGrid offline CI'
git config --global user.email '41898282+github-actions[bot]@users.noreply.github.com'
dolt config --global --add user.name 'PocketGrid offline CI'
dolt config --global --add user.email '41898282+github-actions[bot]@users.noreply.github.com'
mkdir "$scratch/ledger"
cd "$scratch/ledger"
git init
bd init --prefix pc --quiet
bd metrics off
bd config set types.custom "agent,role,rig,convoy,slot,queue,event,message,molecule,gate,merge-request,session"
bd import --input "$review/proposed-beads.jsonl"
bd export --output "$review/native-roundtrip.jsonl"
python3 - "$review" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(name):
    rows=[json.loads(x) for x in (p/name).read_text().splitlines()]
    result={r["id"]:r for r in rows}
    assert len(rows)==len(result)
    return result
a=read("proposed-beads.jsonl")
b=read("native-roundtrip.jsonl")
assert a.keys()==b.keys(), "Native import changed issue IDs"
for k in a:
    for field in ("status","assignee","dependencies","metadata"):
        assert a[k].get(field)==b[k].get(field), (k,field)
(p/"native-result.txt").write_text("Native roundtrip preserved IDs, status, assignees, dependencies and metadata\n")
PY
