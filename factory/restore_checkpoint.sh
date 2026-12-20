#!/usr/bin/env bash
set -euo pipefail
root="$1"
city="$2"
run="$3"
[[ "$run" =~ ^[0-9]+$ ]]
git -C "$root" fetch origin refs/heads/factory/state
if [[ "${GC_BEADS:-file}" == bd ]]; then
  snapshot="$(mktemp)"
  trap 'rm -f "$snapshot"' EXIT
  git -C "$root" show "FETCH_HEAD:runs/$run/beads.jsonl" > "$snapshot"
  (cd "$city" && bd import --input "$snapshot")
  exit 0
fi
git -C "$root" show "FETCH_HEAD:runs/$run/beads.json" > "$city/.gc/beads.restore.json"
python3 -m json.tool "$city/.gc/beads.restore.json" >/dev/null
mv "$city/.gc/beads.restore.json" "$city/.gc/beads.json"
