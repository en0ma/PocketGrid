# V2 malformed-input review: accepted runtime helpers and decoder (bead pc-5tj.6 scope 1)

Reviewer: verifier-2. Candidates brought into work-verifier-2 by cherry-pick, content verified
byte-identical to accepted commits (git diff vs 3be99dd/15715af/e8da1bb empty for touched paths):
E1 decoder 25efdb9, E2 memory 34b7364, E3 calls 5c1c27d. Battery: verifier-2-review/v2-malformed-input/probe_v2_malformed.py
(361 checks; run `python3 verifier-2-review/v2-malformed-input/probe_v2_malformed.py` from work-verifier-2).

## arm64_memory (E2) — PASS
All reject-case batteries fail-closed ValueError before touching guest memory: non-integer
addresses (float/str/None/bool/list/tuple/dict) for load_u8..u64/load/store_u8..u64/store;
malformed widths {0,3,5,16,-4,2**64,bool,None,float,str,list,tuple,dict}; stack widths
{0,1,2,16,-4,2**64,bool,None,float,str,list} rejected BEFORE any sp check even for bogus sp;
invalid region bounds (negative/float/None/str/bool/list/2**64); OOB windows high/low/straddle;
unaligned halfword/word/doubleword (byte always aligned accepted); values outside unsigned
width range per width (negative/limit/limit+1/2**64/bool/None/float/str/list); malformed sp
(float/str/None/bool/list/tuple/dict/negative/2**64) with valid width; push/pop below-region and
straddling windows. Boundary accepts green: last byte/halfword/word/doubleword in region, max
values per width, aligned stack push at region end, pop last word. Rejected writes leave guest
memory unchanged (snapshot equal before/after rejected store_u64 straddle and rejected negative
value); loads never mutate memory (snapshot equal). 0 failures.

## arm64_calls (E3) — findings recorded below
LinkSave depth bounds {0,-1,1025,"4",4.0,True,None,[2]} ValueError; overflow fail-closed with
len unchanged; LIFO round trip; underflow fail-closed; save value range {negative,>=2^64,float,
str,None,bool,list} ValueError. StepBudget limit bounds ValueError; take() decrements; exhausted
raises "step budget exhausted" repeatedly fail-closed. check_internal_target rejects
{negative, past-end, unaligned, float, str, None, bool, list, 2**64} and non-int/negative section
address; first/last insn offsets accepted. return_address rejects malformed pc, pc+4 masked wrap
at 2^64-4 -> 3 correct. bl_target rejects non-int/out-of-range word, non-BL encodings (b, BLR),
out-of-region target, malformed pc; valid BL +8 -> 0x1008 correct. branch26_field rejects
malformed ints, unaligned delta, out-of-range positive/negative; valid delta 8 -> field 2.
resolve_relocation rejects unsupported kinds {-1,0,1,3,9,2**32, non-int}, widths {1,2,8,0,-4,
non-int}, non-pcrel branch, unaligned site, missing symbol index, external undefined section=0,
symbol section out of range, symbol.value non-int, section-relative index 0/missing section,
addend non-int, pcrel/external non-bool ints; valid symbol-relative BRANCH26 -> 0x1008 correct.
resolve_section_relocations propagates unsupported kind; cross-section __data target outside text
raises fail-closed; section-relative __text self -> {0: 0x1000} correct.

FINDING F1 (not fail-closed): resolve_relocation accepts an aligned NEGATIVE relocation offset:
Relocation(offset=-4,...) on __text@0x1000 returns target 0x1008 silently (site 0xffc below the
section). _record_fields type-checks offset only; `offset % 4` passes -4. Reproduce:
python3 - <<'PY' (offset=-4 case) — see probe output lines "off -4 -> target 0x1008 site 0xffc".
FINDING F2 (not fail-closed): resolve_relocation accepts relocation offset at/past section end
when aligned: offset=64 on a 64-byte __text returns target 0x1008 silently (site 0x1040 outside
text; offset 62/63/65 unaligned raise, 65 also past-end but caught by alignment first). The site
window (offset+4 <= len(section.data)) is never validated; docstring promises ValueError fail-closed
on malformed records.
FINDING F3 (silent wrap, no range check): branch_link(registers, return_at) accepts return_at=-1
(wraps to 2**64-1), -5 (reg30=2**64-5), 2**64 (wraps 0) silently instead of ValueError; only the
type is checked (_check_int). return_address does range-check; branch_link does not.
FINDING F4 (exception type): save_link/restore_link with a registers sequence shorter than
LINK_REGISTER+1 raise IndexError (fail-closed exception, not ValueError) after consuming/without
saving; observed, recorded, not silent corruption.

Engine integration must therefore validate relocation sites itself before resolving (F1/F2) and
range-check branch-link return addresses (F3) so the accepted helpers' gaps cannot reach guest
state; accepted helper files are NOT modified by verifier-2 (scope: integration into
runtime/object_execution.py only).

## arm64_decode (E1) — PASS
decode rejects malformed words {-1, 2**32, 2**32+1, float, str, None, bool, list, tuple} ValueError;
reserved encodings fail-closed: MOVZ shift>=width w32 (0x52800000|(3<<21)) "reserved MOVZ encoding"
while sf=1 shift3 w64 decodes; logical sf0 n1 reserved; imms=63 n1 reserved; add/sub immediate
bit23 sh reserved; shifted st=3 reserved; sf0 shift amount>=32 "reserved shift amount" (direct
0x0b000000|(32<<10)); unsupported op 0x93400000 ValueError. movz/ret/b imm*4/add shifted reg
decode correctly. 0 failures.

## Summary
361-check battery: arm64_memory 0 failures, arm64_decode 0 failures, arm64_calls findings F1-F4
recorded above (reproducible commands in probe output). Full suite at this milestone: 209 OK
(python3 -m unittest discover -s factory -p 'test_*.py'); focused 95 OK
(PYTHONPATH=factory python3 -m unittest factory.test_arm64_decode factory.test_arm64_memory
factory.test_arm64_calls factory.test_object_execution). Baseline compiled-guest behaviors still
to be kept green post-integration (host_add(19,23)->42 reproduced at baseline, direct 73 reproduced).
