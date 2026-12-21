# Product swarm mission: expand verified ARM64 execution

Baseline: compiled-guest run 50741225107 returned 42. This is MH_OBJECT execution, not IPA compatibility. Inspect current main and CI before starting.

Coordinator: create native beads, assign nonoverlapping file ownership and dependencies. Prefer independently reviewable commits. No infrastructure work unless blocking product delivery.

Research-1: document public A64 arithmetic, logical, stack and call encodings with compiler-generated examples and citations.
Research-2: inventory Objective-C ABI and Mach-O executable loading requirements from public sources and owned fixtures.
Engineer-1: extend decoder in runtime/arm64_decode.py and its tests with arithmetic and logical operations. Publish interface early.
Engineer-2: implement stack and bounded load/store helpers in runtime/arm64_memory.py and dedicated tests. No edits to decoder or execution engine.
Engineer-3: implement internal call/return and relocation helpers in runtime/arm64_calls.py and dedicated tests. No edits to decoder or execution engine.
Engineer-4: implement a Foundation behavior against published native captures, in separately owned files.
Verifier-1: create compiler-generated arithmetic, stack and internal-call fixtures; independently verify exact candidate SHAs.
Verifier-2: review malformed inputs, run full regressions, and integrate accepted helpers into execution engine only after dependencies pass.
Infrastructure: preserve candidate commits and beads, monitor session health and budget, assist blocked builds only.

Use native Gas City task assignment and Beads dependencies. Commit useful partial work before drain. Record exact SHAs, test commands and results. Never weaken tests or modify native expected observations to fit code. No secrets or unauthorized binaries. No direct agent push to main. Maximum ten agents, 120 minutes, $5 dedicated key cap, ten-minute checkpoints, manual continuation. Acceptance requires at least one independently verified product candidate; report partial success per candidate rather than discarding all work if one agent fails.
