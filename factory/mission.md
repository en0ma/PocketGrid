# Product swarm mission: compiler-backed ARM64 function execution

Baseline: main executes a bounded subset of owned ARM64 MH_OBJECT fixtures: MOVZ, arithmetic/logical operations, unsigned-offset LDR/STR, a bounded synthetic stack, direct branches, and internal BL/RET. This is experimental object execution, not IPA or general ABI compatibility.

Goal: execute an owned compiler-generated, multi-function ARM64 object through the bounded runtime. The minimum feature set is STP/LDP register-pair instructions, pre-/post-indexed stack addressing, and correct guest x30 link-register semantics. The open x30 finding must be fixed: BL saves an absolute guest return address and RET validates/uses that absolute address.

Coordinator: create native beads with explicit file ownership, dependencies, acceptance criteria, and independent verification. Prefer small, reviewable candidate commits. No infrastructure work unless it blocks the product goal.

Research-1: document public A64 encodings and semantics for STP/LDP plus pre-/post-indexed addressing; include compiler-generated examples and public citations.
Research-2: build an owned compiler-generated multi-function Mach-O object fixture and inventory its required relocations/instructions. Record exact compiler command, architecture, object hash, and expected result.
Engineer-1: extend runtime/arm64_decode.py and its dedicated tests for the required pair and addressing forms. Fail closed for unsupported/reserved encodings. Do not modify the execution engine.
Engineer-2: extend bounded stack/memory helpers and their dedicated tests for pair-access validation and pre-/post-index stack semantics. Preserve alignment, bounds, and no-write-on-rejection guarantees. Do not modify the decoder or execution engine.
Engineer-3: integrate accepted decoder and memory interfaces in runtime/object_execution.py. Implement STP/LDP and pre-/post-index execution only after validation, and fix x30 to hold absolute guest addresses across BL/RET. Add execution regressions, including nonzero __text addresses. Do not modify decoder or memory-helper source.
Engineer-4: add the owned compiler-generated fixture and reproducible end-to-end acceptance test. Keep fixture provenance and expected output explicit.
Verifier-1: independently inspect exact candidate SHAs, run unit and end-to-end tests, and add malformed-encoding, out-of-bounds, alignment, and x30-observability cases.
Verifier-2: review relocations, branch targets, instruction-budget behavior, and test isolation; integrate only verified candidates.
Infrastructure: preserve beads, candidate commits, diagnostics, and ten-minute checkpoints; monitor the session and budget.

Use native Gas City task assignment and Beads dependencies. No direct agent push to main. Maximum ten agents, 120 minutes, $50 dedicated-key cap, and manual continuation only. Never weaken tests or alter expected native observations to fit an implementation. Acceptance requires an independently verified compiler-generated multi-function object execution, with partial results reported separately.