# Independent review: V1 pc-5tj.5 fixtures — commit f4467d2 + additive 316d006 (bead pc-0io)

Reviewer: verifier-2 (independent). Request: review verifier-1 fixture commit f4467d2 in work-verifier-1 (base 6d82a09), path fixtures/verifier-1/, plus additive commit 316d006 reloc evidence (objects unchanged claim).

## Reproduction (isolated /tmp/opencode/vf-review, read-only on work-verifier-1)
Toolchain matches README environment evidence: Ubuntu clang 18.1.3 (1ubuntu1), `clang -target arm64-apple-ios17.0 --print-target-triple` -> arm64-apple-ios17.0 accepted; llvm-objdump-18 LLVM 18.1.3.
- Rebuilt all six objects with documented commands `clang -target arm64-apple-ios17.0 -O{0,1} -c src/<name>.c` -> sha256 of every rebuilt obj/*.o equals the SHA256SUMS manifest entry exactly (arith_chain_O0 4346ac7f..., O1 7dc75fce..., internal_calls_O0 1577caea..., O1 803ca417..., stack_frame_O0 275d3cce..., O1 d469a845...). Fixtures compile reproducibly.
- `llvm-objdump-18 -d` re-run -> all six dis/*.txt byte-IDENTICAL to committed evidence.
- `llvm-objdump-18 -r` re-run -> all six reloc/*.txt byte-IDENTICAL (additive commit 316d006 verified).
- `sha256sum -c SHA256SUMS` -> all 16 entries OK in work-verifier-1 @ 316d006.
- git diff f4467d2..316d006 adds only fixtures/verifier-1/reloc/* (6 files, 121 insertions); obj/ untouched -> "objects unchanged (same SHA256SUMS entries for obj/)" confirmed; obj manifest entries equal rebuild digests.
- All six objects parse via runtime.macho_records.extract(bytes) OK; _entry symbol present in every object (arith 7 syms, internal_calls 10, stack_frame 8) -> README entry-symbol claim holds.

## Coverage claims vs recorded disassembly (no fabricated outputs found)
- arith_chain_O0: add/sub register 32/64 (0b/8b/eb add w8.., add x8.., subs x..), immediate (add x8,x8,#0x3e8; subs w8,w8,#0x3), shifted-register lsl #2/#3/#4 (0b090908/6b090d08/0b091108), asr #1 (13017d08), flags subs variants, sub/add sp frame adjust (d10043ff/910043ff) all present. `subs w8, w8, #0x1, lsl #12 ; =0x1000` at 0x158 is the shifted-immediate SUB-family form README calls "#0x1 lsl #12 shifted-immediate SUB" (mnemonic subs = SUB flags-setting; wording only).
- stack_frame_O0/O1: stp/ldp x29,x30 [sp,#imm] pairs, add x29,sp,#imm frames, sub/add sp reservations, -O0 spill slots str/ldr [sp,#imm], stur/ldur [x29,#imm], -O1 register-offset str w11,[x10,x9,lsl #2] (b829794b) present. Stack-protector external symbols exactly as disclosed: adrp/ldr ___stack_chk_guard with ARM64_RELOC_GOT_LOAD_PAGE21/PAGEOFF12 and ARM64_RELOC_BRANCH26 ___stack_chk_fail in reloc/stack_frame_{O0,O1}.txt; README marks them outside object-internal relocation scope - honest, compiler-generated.
- internal_calls_O0: self-recursive bl 0xbc <_fact> at 0xf8 (97fffff1 negative offset) confirmed; -O0 bl/ret round-trips present. internal_calls_O1: tail-call `b` forms (b 0x24/b 0x34/b 0x60 with BRANCH26 relocs), callee-saved writeback push/pop stp x20,x19 [sp,#-0x20]! / ldp x20,x19 [sp],#0x20 and stp/ldp x22,x21 [sp,#-0x30]! pairs present. All 11 BRANCH26 reloc offsets in reloc/internal_calls_O1.txt map one-to-one onto bl/b sites in dis/internal_calls_O1.txt with VALUES _helper_add/_helper_double/_fact/_tail_helper exactly as README claims.
- README "-O1 folds chains; -O0 retains full chains" consistent with recorded files (reproduced byte-identical, whatever the compiler emitted is recorded).

## Flags (non-blocking, documentation wording only; evidence files themselves genuine and reproducible)
1. README stack_frame bullet: "frame push/pop stp/ldp x29,x30 with pre/post writeback pairs" - recorded stack_frame_{O0,O1}.txt contain ONLY non-writeback stp/ldp x29,x30 [sp,#imm]; writeback push/pop pairs exist solely as callee-saved x20,x19/x22,x21 in internal_calls_O1 (correctly attributed there). Wording overclaim in README coverage note; disassembly evidence not fabricated.
2. SHA256SUMS manifest (16 entries) does not cover reloc/* files added by 316d006; obj/ entry stability verified instead via git diff + rebuild digests. Recommend adding reloc digests to the manifest.
3. README build section documents only `llvm-objdump -d`; reloc regeneration command `llvm-objdump -r` appears only in commit 316d006 message/coverage notes. Minor.

## Consistency spot-check of verifier-1 verification reports (not re-executed end-to-end here)
fixtures/verifier-1/verify_e2_15715af.txt matches my independent E2 review (pc-tfa): 29 tests OK, full suite 151 OK, diff 472 insertions / 2 files, pre-existing module-run import quirk at base - numbers identical to my own reproduction. No contradictions found.

## Verdict
ACCEPT fixtures f4467d2 + additive 316d006: compile reproducibly to exact committed SHAs, disassembly and relocation evidence regenerate byte-identically from committed src with the documented toolchain, coverage claims match recorded encodings (flags above are wording/manifest gaps, no hardcoded or fabricated outputs found, external stack-protector symbols honestly disclosed and correctly scoped out of object-internal relocation work).
