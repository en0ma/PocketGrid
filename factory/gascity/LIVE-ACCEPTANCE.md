# Live acceptance protocol

Do not automatically merge or mark PRs ready based on agent-authored evidence.
The integration predicate is not an authentication boundary. Shared runner
identity means agent role claims are advisory until independently authenticated.

## Operator acceptance
1. Require green CI on the infrastructure PR before merge.
2. Start a fresh approved swarm on main; do not use the historical rejected
   recovery run. Select one bounded product task for the first acceptance sample.
3. Observe a focused commit with a PocketGrid-Bead trailer, a stable task branch,
   a draft PR, and a Factory verification run on its exact head.
4. Obtain independent verifier evidence for that SHA. Operator checks it.
5. Stop only after a complete uploaded checkpoint is available. A cancellation
   may not upload an artifact; do not assume it is a safe checkpoint.
6. Resume from the verified artifact run ID with explicit approval, subject to
   existing reconciliation restrictions. Verify the same bead and PR identity,
   no duplicate task, and preserved candidate SHA or fast-forward successor.
7. Verify a new head invalidates earlier review and CI evidence. Human merges
   only after inspecting current evidence.

## Limitations
Role worktrees remain fixed. Mixed histories are preserved as role candidates,
not silently assigned to task PRs. Automatic per-task worktree rotation and
authenticated independent acceptance are not implemented. Native formula
materialization is tested; full live role routing is not yet proven.
No automatic merge or approval is authorized by this protocol.
