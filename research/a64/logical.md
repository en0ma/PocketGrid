# A64 logical encodings — AND/ORR/EOR/ANDS family (research-1, bead pc-5tj.1 R1)

Scope: public A64 logical encodings **AND / ORR / EOR / ANDS immediate, register and shifted
register forms** (plus the observed `TST` alias), with compiler-generated examples from
`clang -target arm64-apple-ios17.0 -O0` and `-O1` on owned C fixtures, disassembled with
`llvm-objdump-18`. Owned files: `research/a64/` (research-1 only). No runtime source changes.

Evidence classes used below: **observed** (local tool output; probe commit
`128331a6877c03a7126e4ea4553a16c815560440`; capture digests in section headers),
**vendor-reported** (Arm instruction pages / DDI 0487, cited per section; per-page fetch
denied by the Arm CDN from this environment — denial evidence `citations/arm-cdn-denial.txt`,
digest `68a4f069f19accc1c33643563e683b4f68414f1f73c11e9818585ce09577210b`), **inferred**
(marked). Nothing here is copied from proprietary implementations.

Register names: Wn/Xn general-purpose registers 0-30, WZR/XZR = 31, SP = 31 in stack-pointer
context (Apple platforms: x18 reserved, x29 frame pointer — vendor-reported, Apple citation
`citations/apple-writing-arm64.json`, digest
`28ce5b25cfcceb6a793fdbb83d602240f270a8da0050b370a811b5ff884d6e81`).

---

## 1. Encoding families covered

| Form | Instructions | Section |
|---|---|---|
| Logical register | `AND`, `ORR`, `EOR`, `ANDS` (opc 00/01/10/11) sf=0 W, sf=1 X | 2 |
| Logical shifted register | shifted Rm LSL/LSR/ASR/**ROR** imm6 | 3 |
| Logical immediate | imm encoded N:immr:imms | 4 |
| Flag alias | `TST` = ANDS with Rd=31 | 5 |

---

## 2. Logical register (Data-processing, class `01010`)

Bit layout (vendor-reported Arm A64 ISA pages "AND (shifted register)" family; cross-checked
observed in `probe/encodings.txt`):

```
31 30..29 28..24 23..22 21 20..16 15..10 9..5 4..0
sf opc   01010  shift  0  Rm     imm6   Rn   Rd
```

Bit masks: `sf = bit31` (0=32-bit W, 1=64-bit X); `opc = bits 30..29` (00 AND, 01 ORR,
10 EOR, 11 ANDS); class bits 28..24 = `01010`; `shift = bits 23..22` (00 LSL, 01 LSR,
10 ASR, **11 ROR — valid here, unlike ADD/SUB**); bit21 = 0 fixed (observed 0 in every probe
word); `Rm = bits 20..16`; `imm6 = bits 15..10` shift amount (0 = no shift, LSL #0);
`Rn = bits 9..5`; `Rd = bits 4..0`. WZR/XZR=31 legal as Rm/Rn/Rd (observed `eor w0, w1, wzr`
assembles, word raw in probe/encodings.txt).

Assembler syntax: `and w0, w1, w2` / `and x0, x1, x2` / `orr` / `eor` / `ands w0, w1, w2`.

Observed encodings (llvm-mc `-show-encoding`, probe commit above; full table
`probe/encodings.txt`, digest `2c183f8d24bbfc90bcd1b1892138b79048181cb5972f5cfdd5796188195826f0`;
byte words little-endian):

```
and w0, w1, w2  -> 0x0a020020    and x0, x1, x2 -> 0x8a020020
orr w0, w1, w2  -> 0x2a020020    eor w0, w1, w2 -> 0x4a020020
ands w0, w1, w2 -> 0x6a020020    tst w0, w1     -> 0x6a01001f
```

### Compiler-generated examples (register form)

Fixture `fixtures/logic.c`; `and_reg(int a, int b) { return a & b; }` etc.

-O0, exact disassembly lines from `captures/logic-O0.txt` (digest
`1a8bf63fef37940ef8b2f302b1be2ca71b86620d3ed37fbd79ca99102702a161`):

```
      14: 0a090100     	and	w0, w8, w9          (_and_reg)
      34: 8a090100     	and	x0, x8, x9          (_and_reg64)
      54: 2a090100     	orr	w0, w8, w9          (_orr_reg)
      74: aa090100     	orr	x0, x8, x9          (_orr_reg64)
      94: 4a090100     	eor	w0, w8, w9          (_eor_reg)
      b4: ca090100     	eor	x0, x8, x9          (_eor_reg64)
```

-O1, from `captures/logic-O1.txt` (digest
`b3ed5bd045fc8937b442a31b846c0c57a400257c4b38abaa0e4da8e7137d0aab`):

```
       0: 0a000020     	and	w0, w1, w0          (_and_reg)
       8: 8a000020     	and	x0, x1, x0          (_and_reg64)
      10: 2a000020     	orr	w0, w1, w0          (_orr_reg)
      18: aa000020     	orr	x0, x1, x0          (_orr_reg64)
      20: 4a000020     	eor	w0, w1, w0          (_eor_reg)
      28: ca000020     	eor	x0, x1, x0          (_eor_reg64)
```

Reproduce (register form):

```
clang -target arm64-apple-ios17.0 -O0 -c research/a64/fixtures/logic.c -o /tmp/a.o
llvm-objdump-18 -d /tmp/a.o        # lines above, offsets as recorded in captures/logic-O0.txt
```

(`bash research/a64/probe/reproduce.sh` regenerates every capture file byte-identically;
digests above.)

---

## 3. Logical shifted register (shift != 00, ROR included)

Layout as section 2 with `shift` field 01 LSR / 10 ASR / 11 ROR; imm6 amount, ROR rotates
Rm right (vendor-reported; observed words below). Shift type **11 = ROR is allocated for
logical register forms** — decoder must NOT reject it here (contrast ADD/SUB where 11 is
reserved).

Observed encodings (probe table, digest above; every word raw in probe/encodings.txt):
`and w0,w1,w2,lsl #3 -> 0x0a020c20`;
`orr w0,w1,w2,ror #2 -> 0x2ac20820`; `ands w0,w1,w2,asr #1 -> 0x6a820420`;
`and w0,w1,w2,lsr #2 -> 0x0a420820`;
`and w0,w1,w2,ror #31 -> 0x0ac27c20`; `and x0,x1,x2,ror #63 -> 0x8ac2fc20`;
`ands x0,x1,x2,lsr #63 -> 0xea42fc20` (llvm-mc runs 2026-12-21).

Amount bounds (observed assembler rejections, fail-closed; raw errors verbatim in
probe/rejections.txt):
- sf=0 (W): imm6 must be < 32 — `orr w0, w1, w2, ror #32` rejected
  (`error: expected 'lsl', 'lsr' or 'asr' with optional integer in range [0, 31]`);
  `and w0, w1, w2, ror #63` W likewise rejected.
- sf=1 (X): imm6 < 64 — `and x0, x1, x2, lsl #64` rejected (`error: expected 'lsl', 'lsr'
  or 'asr' with optional integer in range [0, 63]`).

### Compiler examples (shifted)

`and_shifted(int a, int b) { return a & (b << 3); }` -O0 line
`     14c: 0a090d00     	and	w0, w8, w9, lsl #3`; -O1 line
`      58: 0a010c00     	and	w0, w0, w1, lsl #3`.
`orr_shifted` (`b >> 2`, signed) -O0 `     16c: 2a890900     	orr	w0, w8, w9, asr #2`;
-O1 `      60: 2a810800     	orr	w0, w0, w1, asr #2`.
`eor_shifted` (`b >> 1`) -O0 `     18c: 4a890500     	eor	w0, w8, w9, asr #1`;
-O1 `      68: 4a810400     	eor	w0, w0, w1, asr #1`.
(all in captures/logic-{O0,O1}.txt, digests above; same reproduce command family.)

---

## 4. Logical immediate (class `10010`)

Bit layout (vendor-reported; observed):

```
31 30..29 28..24 23 22 21..16 15..10 9..5 4..0
sf opc   10010  0  N  immr    imms   Rn   Rd
```

Masks: `sf = bit31`; `opc = bits 30..29` as section 2; class bits 28..24 = `10010`;
bit23 = 0 fixed (observed 0 in every probe word); `N = bit22`; `immr = bits 21..16` (6-bit);
`imms = bits 15..10` (6-bit); `Rn = bits 9..5`; `Rd = bits 4..0`. The immediate mask is
reconstructed from N:immr:imms per DDI 0487 LogicalImmediate (vendor-reported algorithm;
per-page fetch denied, unverified per-page — field values below are observed).

Observed encodings (probe table):

```
and w0, w1, #0xff0                 -> 0x121c1c20  (N0 immr28 imms07)
orr w0, w1, #0xff                  -> 0x32001c20  (N0 immr00 imms07)
eor w0, w1, #0xff00                -> 0x52181c20  (N0 immr24 imms07)
and x0, x1, #0xffffffff00000000    -> 0x92607c20  (N1 immr32 imms31)
ands w0, w1, #0x4                  -> 0x721e0020  (N0 immr30 imms00)
tst w0, #0x4                       -> 0x721e001f  (Rd=31)
ands w0, w1, #0x55555555           -> 0x7200f020  (N0 immr00 imms60)
ands x0, x1, #0xffffffff           -> 0xf2407c20  (N1 immr00 imms31)
and x0, x1, #0xff                  -> 0x92401c20  (N1 immr00 imms07)
and x0, x1, #0xffffffff00          -> 0x92787c20  (N1 immr56 imms31)
orr x0, x1, #0x8000000000000000    -> 0xb2410020  (N1 immr01 imms00)
and w0, w1, #0x80000000            -> 0x12010020  (N0 immr01 imms00)
```

Observed: every sf=1 immediate probe word carries N=1; W-forms N=0. N=0 with sf=1 was not
producible through the assembler — **unverified whether unallocated**; decoder should treat
it as suspect (fail-closed) pending a native probe.

### Compiler examples (immediate)

`and_imm(int a) { return a & 0xff0; }` -O0: `      cc: 121c1d00     	and	w0, w8, #0xff0`;
-O1: `      30: 121c1c00     	and	w0, w0, #0xff0`.
`and_imm64` -O0: `      e4: 92607d00     	and	x0, x8, #0xffffffff00000000`;
-O1: `      38: 92607c00     	and	x0, x0, #0xffffffff00000000`.
`orr_imm` -O0: `      fc: 32001d00     	orr	w0, w8, #0xff`; -O1: `      40: 32001c00     	orr	w0, w0, #0xff`.
`orr_imm64` -O0: `     114: b2403d00     	orr	x0, x8, #0xffff`; -O1: `      48: b2403c00     	orr	x0, x0, #0xffff`.
`eor_imm` -O0: `     12c: 52181d00     	eor	w0, w8, #0xff00`; -O1: `      50: 52181c00     	eor	w0, w0, #0xff00`.
`ands_flags(int a) { return (a & 4) ? 1 : 2; }` -O0: `     1a8: 721e0129     	ands	w9, w9, #0x4`;
-O1 compiles to the alias `      70: 721e001f     	tst	w0, #0x4`.
(captures/logic-{O0,O1}.txt, digests above; reproduce command family same as section 2.)

Unencodable immediates are rejected by the assembler (observed fail-closed; raw errors
verbatim in probe/rejections.txt):
`and w0, w1, #0x1ff1ff` → `error: expected compatible register or logical immediate`;
`and x0, x1, #0xffffffffffffffff` (all ones) rejected; `eor w0, w1, #0` rejected;
`and w0, w1, #0xffffffff` (W all ones) rejected. `ands x0, x1, #0xffffffff` assembles
(word 0xf2407c20, probe/encodings.txt; N1 immr00 imms31) — all-ones is encodable only
through the 64-bit N=1 pattern observed.

---

## 5. TST alias (ANDS with Rd=31)

`TST Wn|Xn, Rm|imm` = ANDS with Rd=WZR/XZR (bits 4..0 = 11111); flags set, destination
discarded. Observed: `tst w0, w1 -> 0x6a01001f`; `tst w0, #0x4 -> 0x721e001f`;
compiler -O1 lines `      80: 6a00003f     	tst	w1, w0` (_ands_reg_flags),
`      90: 6a08001f     	tst	w0, w8` (_tst_imm, after `mov w8, #0xf0f0`),
`      70: 721e001f     	tst	w0, #0x4` (_ands_flags) in captures/logic-O1.txt.
At -O0 the same sources emit explicit `ands` with real destinations plus `cset`/`csinc`
(addresses 0x1cc/0x1d0, 0x1ec/0x1f0 in captures/logic-O0.txt) — alias only when Rd=31,
observed compiler choice at -O1.

---

## 6. Fail-closed notes (reserved / unallocated)

Decoder must raise (fail closed) on:
1. Logical register class != `01010` bits 28..24, or immediate class != `10010`.
2. Shift amount imm6 >= datasize (>=32 when sf=0, >=64 when sf=1) — assembler rejects
   (observed errors quoted section 3); unallocated encodings.
3. bit21 != 0 in register forms — observed constant 0 across all probe words; nonzero
   treated as suspect (fixed-field layout vendor-reported, per-page unverified).
4. bit23 != 0 in immediate forms — observed constant 0; same treatment.
5. opc bits 30..29 outside {00,01,10,11} do not exist in these classes (all four allocated:
   AND/ORR/EOR/ANDS) — no reserved opc combos observed; field fully allocated.
6. N=0 with sf=1 immediate: not producible via assembler, unverified — fail closed pending
   native probe (do not silently accept).
7. Logical immediate patterns the assembler rejects (unencodable masks, all-ones W,
   zero) must not decode to a mask by guessing; observed rejection list section 4.
8. shift=11 ROR is ALLOCATED for logical register forms (observed) — do not reject; but ROR
   amount bounds still apply (note 2).

Unverified/absent: ARM ARM DDI 0487 exact "RESERVED" wording per field not re-fetched per
bit (CDN denial, citations/arm-cdn-denial.txt); field bounds observed via assembler
rejections plus vendor page layouts (cited).

## 7. Citations (per family)

- Arm Architecture Reference Manual for A-profile architecture (DDI 0487),
  https://developer.arm.com/documentation/ddi0487/latest — fetched 2026-12-21; page title
  observed: "Arm Architecture Reference Manual for A-profile architecture"
  (raw `citations/ddi0487-latest.txt`, digest
  `d427d9f6a8e6660d8c4ddfd6e51203bf596cea7f5814af8e4b207f4d29198021`).
- Arm A64 ISA instruction pages (supplementary, public, vendor-reported): AND (shifted
  register) https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/AND--shifted-register- ;
  ORR / EOR / ANDS same path pattern `ORR--logical-or-`, `EOR--exclusive-or-`,
  `ANDS--bitwise-and-flags-`; AND (immediate) `AND--immediate-`. Per-page fetch denied by
  CDN from this environment (citations/arm-cdn-denial.txt); encoding tables above transcribed
  from these pages (vendor-reported, unverified per-page) and cross-checked against observed
  llvm-mc words.
- Apple: Writing ARM64 code for Apple platforms,
  https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms
  (fetched 2026-12-21, raw JSON `citations/apple-writing-arm64.json`, digest
  `28ce5b25cfcceb6a793fdbb83d602240f270a8da0050b370a811b5ff884d6e81`: x18 reserved, x29 frame
  record, 16-byte SP alignment, 128-byte red zone).

Every compiler example above: observed; reproduce command = clang/llvm-objdump invocation
with fixture `fixtures/logic.c` at the stated -O level; raw output in
`captures/logic-{O0,O1}.txt` with digests recorded in section headers; byte-exact
regeneration via `bash research/a64/probe/reproduce.sh`.
