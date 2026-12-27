# Resume the quarantined PocketGrid mission

The old run `50874214787` cannot be resumed from its raw artifact, even with the legacy coordinator release flag. The production launcher requires a reviewed, checkpoint-bound deterministic release.

1. First run **Deterministic recovery review** against the revision intended for main. It must succeed, including actual native Beads import, routing isolation and the production bridge smoke test. The review archives the digest-pinned source checkpoint for 90 days, so a subsequent review can use that archive after the original run expires.
2. After merge, use a review whose tested Git tree exactly matches main. Download its `deterministic-recovery-review` artifact and inspect `approval-request.json`. Approve the explicit 37 dispositions (15 open, 22 quarantined) and the two unrecovered-object dispositions. Do not treat the request as approval.
3. The repository owner can dispatch **PocketGrid swarm** on main with:
   - `resume_run_id=50874214787`
   - `release_reconciled=true`
   - `deterministic_review_run_id=<successful review run ID>`
   - `deterministic_approval_sha256=<exact approval_sha256 in approval-request.json>`
   - `native_pilot=false`
   - `approved=true`
4. The trusted no-inference preparation step checks owner identity, GitHub workflow provenance, review attempt, exact tested tree, source manifest, proposal, dependencies and approval digest. It derives a new checkpoint replacing only the ledger and its manifest. The agent launcher verifies it again, imports through native Beads, checks the actual native roundtrip and all ten routing queries, then starts Gas City. The $50 dedicated key limit is separately enforced. No replacement coordinator task is created.
5. Future resumes use the newest completed swarm checkpoint. Never send an older source checkpoint over later work. Missing historical SHAs remain missing; no automatic product task closures are authorized.

The review artifact is not a worker-release credential. The owner dispatch and exact digest are required; a PR or CI run never authorizes paid inference. Re-run the offline review for changed main trees. If the original source artifact expired, the offline workflow can find a previous successful review containing the immutable source, or accept an explicit `archived_review_run_id`. The source checksum is pinned regardless of the archive that supplied it.
