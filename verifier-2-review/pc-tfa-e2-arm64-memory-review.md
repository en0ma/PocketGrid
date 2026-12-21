# Independent review: E2 pc-5tj.3 candidate — stack and bounded load/store helpers (bead pc-tfa)

Reviewer: verifier-2 (independent; engineer-2 does not claim verification of own implementation).
Candidate commit: 15715af7a351215c73b93314bb961e0ec1102af8 in worktree work-engineer-2, parent base 6d82a09.
Reviewed files (exactly two added, nothing modified): runtime/arm64_memory.py (new, owned), factory/test_arm64_memory.py (new, owned).
Scope check: `git diff --name-status 6d82a09 15715af` -> A runtime/arm64_memory.py, A factory/test_arm64_memory.py only. No edits to runtime/arm64_decode.py, runtime/object_execution.py, runtime/arm64_calls.py or other roles' files. Working tree clean at commit (untracked .opencode/, work-engineer-2/ are harness session dirs present in every worktree).

## Acceptance evidence (commands run in work-engineer-2 @ 15715af)

1. `python3 -m unittest factory.test_arm64_memory -v` -> Ran 29 tests ... OK (classes: LoadStoreWidthTests, AlignmentTests, BoundsTests, ValueRangeTests, MalformedWidthTests, StackTests; covers push/pop, widths, aligned/unaligned, in/out-of-bounds, rejections).
2. Decoder + engine tests unmodified and green: `PYTHONPATH=factory python3 -m unittest factory.test_arm64_decode factory.test_object_execution` -> Ran 8 tests ... OK. NOTE (pre-existing, reproduced at base 6d82a09 in work-verifier-2): the literal module-run form `python3 -m unittest factory.test_object_execution` fails with ModuleNotFoundError: No module named 'test_macho_records' at BASELINE too (test_object_execution.py line 3 flat import; factory dir not on sys.path in module form). Discover form and PYTHONPATH form are the green equivalents; not candidate-caused.
3. Full suite: `python3 -m unittest discover -s factory -p 'test_*.py'` -> Ran 151 tests ... OK in candidate worktree; baseline reproduced before change in work-verifier-2 @ 6d82a09 -> Ran 122 tests ... OK. 151 = 122 baseline + 29 new; baseline test files byte-identical (diff empty for factory/test_arm64_decode.py, factory/test_object_execution.py, factory/test_guest_memory.py, runtime/arm64_decode.py, runtime/object_execution.py between base and candidate).
4. Module docstring documents contract: names/signatures/failure modes (fail-closed ValueError list, validation-before-write, LE unsigned guests, stack A64 pre/post-index semantics). Signatures match tests and docstring.

## Independent malformed-input battery (verifier-2 owned probe, /tmp/opencode/probe_arm64_memory.py, run against candidate @ 15715af)

Result: ALL PROBES PASS. Battery covered, all expecting ValueError fail-closed or boundary accept:
- non-integer addresses (float/str/None/bool/list/tuple/dict/int-subclass) for load_u8..u64, load, store_u8..u64, store -> ValueError before touching memory;
- invalid region bounds (negative/float/None/str/bool) -> ValueError on load/store/stack helpers;
- malformed widths {0,3,5,16,-4,2**64,bool,None,float,str,list} for load/store and stack widths {1,2,16,0,bool,None,float,str} -> ValueError; malformed stack width raises ValueError BEFORE any check of sp even for bogus sp ("bogus-sp") as contract requires;
- bad sp (float/str/None/bool/list/2**64) -> ValueError;
- out-of-range values per width limit (negative, limit, limit+1, 2**64, bool, None, float, str, list) -> ValueError for store_u*/store/stack_push w4/w8; boundary limit-1 accepted;
- boundary accepts: last-byte/halfword/word/doubleword addresses in region, max values;
- rejected writes leave guest memory unchanged (unaligned store_u64, OOB store_u32, below-region store_u8, value 300, bool value, push beyond region, push value 2**32) -> snapshot equal;
- loads never mutate memory.
Contract details verified by direct read: push stores LE at sp-width returning sp-width; pop loads at sp returning (value, sp+width); effective stack address width-aligned and region-checked; byte width never unaligned-rejected; validation precedes any write in every helper.

## Mutation sensitivity (tests not vacuous) — copies in /tmp/opencode/mutcheck, candidate tests re-run
- alignment check disabled -> FAILED (failures=3)
- bounds check disabled -> FAILED (failures=4)
- value-range check disabled -> FAILED (errors=3)
Tests catch each mutation; expectations hand-checked (LE byte order roundtrips bytes.fromhex values verified by hand for u64 0x0102030405060708 -> 0807060504030201 etc.).

## Out-of-contract note (reported, not blocking)
Contract preconditions region inside mem. Probed region larger than mem (GuestMemory(16), region [0,64)): accesses landing beyond mem still fail closed with ValueError raised by GuestMemory.read/write bounds; accesses landing inside mem succeed per precondition. Helpers cannot see mem capacity (only read/write); documented precondition holds in-contract. int-subclass addresses/values/widths are rejected (strict `type() is not int`) — fail-closed, stricter than plain ints; acceptable, no in-tree caller passes int subclasses today.

## Verdict
ACCEPT. Candidate 15715af7a351215c73b93314bb961e0ec1102af8 satisfies pc-5tj.3 acceptance: dedicated tests green covering required cases, decoder/engine tests green unmodified, full suite 151 OK over baseline 122 reproduced, scope confined to owned files, contract documented, fail-closed behavior confirmed by independent battery and mutation checks. No hardcoded/fabricated outputs found (helpers generic; test expectations hand-verified little-endian).
