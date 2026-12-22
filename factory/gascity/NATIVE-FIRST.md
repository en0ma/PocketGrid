# Native-first migration

Pinned upstream: Gas City v1.5.3.

- Native claims, routing and handoff: gc hook, gc sling, Beads. No secondary lease registry.
- Native scoped work: internal/bootstrap/packs/core/formulas/mol-scoped-work.toml. It uses a single-member convoy, work_dir metadata on the work bead, worktrees/<bead>, continuation affinity, retry and cleanup. Do not activate unchanged: cleanup uses forced removal, so publication and checkpoint durability must precede cleanup.
- Native review: internal/bootstrap/packs/core/formulas/mol-review-quorum.toml. Two configured lanes, structured gc.output_json, retries and synthesis. The synthesis is agent-executed, not the Go finalizer. Read-only checks are observational, not a security sandbox.
- Native formula checks and GitHub gates should own workflow progression. Keep human merge authority.
- Preserve existing runner artifact recovery until native cross-run persistence is demonstrated. No new duplicate task state.
- PR pipeline pack is a candidate for evaluation, not an approved dependency; pin and test compatibility first.

Acceptance: compile and materialize native formulas with pinned binaries; demonstrate native claims, scoped worktree lifecycle, review routing and interruption/recovery without paid inference where possible. Never force-remove unpublished work. Do not claim cryptographic reviewer identity from bead metadata. Keep live swarm disabled until reviewed.

## Observed attachment limitation

CI run 51023093563 compiled pg-scoped-work and created 29 records, but a second cook --attach against source nc-t7k created a different root (nc-txn then nc-u7b), each with 29 records. Do not automatically recook on resume. Recover the existing native workflow identity and stop on ambiguity. The repeat-attachment regression remains a failing acceptance check until a supported native invocation or configuration is demonstrated.
