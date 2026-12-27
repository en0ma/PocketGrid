#!/usr/bin/env bash
# CI only: produce a complete checkpoint without starting Gas City or inference.
set -euo pipefail
test "${POCKETGRID_OFFLINE_CHECKPOINT_TEST:-}" = true
test -z "${OPENROUTER_API_KEY:-}${SWARM_PUBLISH_TOKEN:-}"
checkpoint="$RUNNER_TEMP/swarm-evidence/checkpoints/20260101T000000-1"
mkdir -p "$checkpoint"
git rev-parse HEAD > "$checkpoint/base"
printf '%s\n' '{"id":"pc-fixture"}' > "$checkpoint/beads.jsonl"
for role in coordinator research-1 research-2 engineer-1 engineer-2 engineer-3 engineer-4 verifier-1 verifier-2 infrastructure; do
  cp "$checkpoint/base" "$checkpoint/$role.head"
done
(cd "$checkpoint" && sha256sum base beads.jsonl *.head > SHA256SUMS)
