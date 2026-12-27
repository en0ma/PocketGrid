#!/usr/bin/env bash
# Local checkpoint only; trusted workflow uploads evidence as an artifact.
set -euo pipefail
city="$1"
root="$2"
evidence="$3"
mkdir -p "$evidence/checkpoints"
stage="$(mktemp -d "$evidence/checkpoints/.partial.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
base="$(git -C "$root" rev-parse HEAD)"
printf '%s\n' "$base" > "$stage/base"
(cd "$city" && bd export --output "$stage/beads.jsonl")
PYTHONPATH="$root/factory" python3 - "$stage/beads.jsonl" <<'PY'
import json,sys
from pathlib import Path
from recovery_snapshot import SECRET
raw=Path(sys.argv[1]).read_bytes()
assert not SECRET.search(raw), "Potential credential in task state"
assert all(json.loads(x).get("id") for x in raw.splitlines() if x.strip())
PY
for work in "$city"/work-* "$city"/tasks/pc-*; do
  test -d "$work" || continue
  if [[ "$work" == "$city"/tasks/* ]]; then
    [[ "${work##*/}" =~ ^pc-[a-z0-9]+(\.[0-9]+)*$ ]] || exit 1
    role="task-${work##*/}"
  else
    role="${work##*/work-}"
    [[ "$role" =~ ^(coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)$ ]] || continue
  fi
  test ! -L "$work"
  head="$(git -C "$work" rev-parse HEAD)"
  printf '%s\n' "$head" > "$stage/$role.head"
  if [[ "$head" != "$base" ]]; then
    common="$(git -C "$work" merge-base "$base" "$head")" || { echo "Checkpoint unrelated history: $role" >&2; exit 1; }
    if git -C "$work" merge-base --is-ancestor "$head" "$base"; then continue; fi
    git -C "$work" log --format= --patch --no-ext-diff "$common..$head" > "$stage/$role.scan"
    PYTHONPATH="$root/factory" python3 - "$stage/$role.scan" <<'PY'
import sys
from pathlib import Path
from recovery_snapshot import SECRET
assert not SECRET.search(Path(sys.argv[1]).read_bytes()), "Potential credential in candidate"
PY
    rm "$stage/$role.scan"
    git -C "$work" bundle create "$stage/$role.bundle" "$common..HEAD"
    echo "Checkpoint bundle: $role $head (base $common)"
    git -C "$work" bundle verify "$stage/$role.bundle"
  fi
done
if test -f "$city/pr-reconciliation.json"; then
  cp "$city/pr-reconciliation.json" "$stage/pr-reconciliation.json"
fi
if test -f "$city/candidate-prs.jsonl"; then
  cp "$city/candidate-prs.jsonl" "$stage/candidate-prs.jsonl"
fi
if test -f "$city/candidate-prs.jsonl.dispatch"; then
  cp "$city/candidate-prs.jsonl.dispatch" "$stage/candidate-prs.jsonl.dispatch"
fi
python3 "$root/factory/recovery_snapshot.py" "$city" "$stage/recovery"
if test -f "$evidence/agent-progress.jsonl"; then
  tail -n 1 "$evidence/agent-progress.jsonl" > "$stage/agent-progress.json"
fi
if test -f "$evidence/progress.json"; then
  PYTHONPATH="$root/factory" python3 - "$evidence/progress.json" "$stage/progress.json" <<'PY2'
import sys
from pathlib import Path
from recovery_snapshot import SECRET
raw=Path(sys.argv[1]).read_bytes()
if not SECRET.search(raw):
    Path(sys.argv[2]).write_bytes(raw)
PY2
fi
(cd "$stage" && find . -type f -print0 | sort -z | xargs -0 sha256sum > "$stage/../.manifest-$$")
mv "$stage/../.manifest-$$" "$stage/SHA256SUMS"
dest="$evidence/checkpoints/$(date -u +%Y%m%dT%H%M%S)-$$"
mv "$stage" "$dest"
echo "Local artifact checkpoint complete: $dest"
