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
# Check exact historical candidates against the checked-out main lineage.
main="$(git rev-parse origin/main)"
for sha in 444c59522d2788f3cacd0ffac1b44e4382941674 d69b9c69842c45275e9f51e403a465414053e88c 45535d8f17ff578bf0ac1e33ae4eb4a6be25abff 91ee25566594341f3fba8d3f0690717007c05e12; do
  git -C "$scratch/clone" cat-file -e "$sha^{commit}"
  if git -C "$scratch/clone" merge-base --is-ancestor "$sha" "$main"; then
    printf '%s integrated\\n' "$sha"
  else
    printf '%s not-ancestor-of-main\\n' "$sha"
  fi
done > "$review/candidate-lineage.txt"
printf '%s\n' "$main" > "$review/integration-main.txt"
# Test accepted candidates on isolated current-main trees; never publish them.
for sha in d69b9c69842c45275e9f51e403a465414053e88c 444c59522d2788f3cacd0ffac1b44e4382941674; do
  git -C "$scratch/clone" worktree add --detach "$scratch/integration-$sha" "$main"
  if git -C "$scratch/integration-$sha" cherry-pick --no-commit "$sha" > "$review/integration-$sha.txt" 2>&1; then
    (cd "$scratch/integration-$sha" && python3 -m unittest discover -s factory -p 'test_*.py') >> "$review/integration-$sha.txt" 2>&1 || echo "TEST FAILED" >> "$review/integration-$sha.txt"
  else
    git -C "$scratch/integration-$sha" diff --cc >> "$review/integration-$sha.txt"
    echo "INTEGRATION CONFLICT" >> "$review/integration-$sha.txt"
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
bd ready --json --limit 0 > "$review/native-ready.json"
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
quarantine={json.loads(x)["id"] for x in (p/"operational-quarantine.jsonl").read_text().splitlines()}
ready=json.loads((p/"native-ready.json").read_text())
assert isinstance(ready,list), "Unexpected native ready output"
assert not quarantine.intersection(r["id"] for r in ready), "Quarantine leaked into ready queue"
for k in quarantine:
    assert b[k]["status"]=="blocked" and not b[k].get("assignee"), k
    assert not (b[k].get("metadata") or {}).get("gc.routed_to"), k
(p/"native-result.txt").write_text("Native roundtrip preserved IDs, status, assignees, dependencies and metadata\n")
PY
