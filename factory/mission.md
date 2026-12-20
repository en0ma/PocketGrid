# Next swarm mission: executable mobile runtime foundations

Use ROADMAP.md, research/peach/captures and conformance/reference/captures as evidence. The factory is a means, not the product. Deliver independent implementations and tests, not planning documents alone.

## Parallel deliverables
- Research 1: inventory observed WASM imports by host service, with capture paths and uncertainty. Produce a machine-readable ABI inventory for PG-04.
- Research 2: inventory public Apple APIs needed by the owned UIKit fixture; identify missing behavioral probes and implement small Swift probes for PG-02/03.
- Engineer 1: PG-04 bounded guest memory and typed host-call registry, with deterministic failure tests.
- Engineer 2: PG-06 parse owned ARM64 Mach-O object headers, sections, symbols and BR26 relocation records. Reject malformed offsets. Use synthetic and compiler-generated fixtures where available.
- Engineer 3: PG-09 implement a small Foundation behavior supported by the published native capture; compare exact observations.
- Engineer 4: PG-10/11 extend scene geometry into a retained scene with deterministic ordering and hit testing, preserving existing native comparisons.
- Verifiers: independently inspect candidate commits, run existing and new tests, add adversarial cases, and record exact commit, commands, results and unresolved limitations in beads and committed review records.
- Infrastructure: support missing build tools and native probe requests only; ensure checkpoints retain committed deliverables.

## Acceptance
Coordinator creates scoped native beads with dependencies and acceptance criteria. Reviewers must fetch or access candidate commits from shared Git worktrees and test those exact revisions. Do not close work merely because code was generated. Do not claim Mach-O execution from parsing. Do not modify expected native observations to fit implementations. Commit useful partial work before drain. Record blocked tasks and next actions. No unauthorized binaries, secrets or proprietary source.

The session is successful only if at least one product candidate has independently reproducible passing evidence. A successful workflow or high task count is not sufficient.
