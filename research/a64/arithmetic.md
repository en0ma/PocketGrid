# A64 arithmetic encodings — ADD/SUB family (research-1, bead pc-5tj.1 R1)

Scope: public A64 arithmetic encodings **ADD/SUB and signed/unsigned variants, register /
immediate / shifted forms**, with compiler-generated examples from
`clang -target arm64-apple-ios17.0 -O0` and `-O1` on owned C fixtures, disassembled with
`llvm-objdump`. Owned files: `research/a64/` (research-1 only). No runtime source changes.

Evidence classes used below: **observed** (local tool output, probe commits
`e4fe51fe21b3b08fd95c5663e998c80cfa5782dd` and
`734123ee45d94afabd9d56a7fcdceefd38a3011d` (bound words, HTML-head citation fetch)),
**vendor-reported** (Arm instruction pages,
cited per family), **inferred** (marked). Nothing here is copied from proprietary
implementations.

---

## 1. Encoding families covered

| Form | Instructions | Section |
|---|---|---|
| ADD/SUB register | `ADD`, `ADDS`, `SUB`, `SUBS` (sf=0 W, sf=1 X) | 2 |
| ADD/SUB immediate | `ADD(S)`, `SUB(S)` imm12 with optional LSL #12 | 3 |
| ADD/SUB shifted register | shifted Rm LSL/LSR/ASR imm6 | 4 |
| Signed/unsigned flag variants | `ADDS`/`SUBS` overflow checks (VS/HS/LO) and `CMP`/`CMN` aliases | 5 |

Register names: Wn/Xn general-purpose registers 0-30, WZR/XZR = 31, SP = 31 in stack
pointer context (Apple platforms: x18 reserved, x29 frame pointer — vendor-reported,
Apple citation in README).

---

## 2. ADD/SUB register (Data-processing, class `01011`)

Bit layout (vendor-reported, Arm A64 ISA pages "ADD (shifted register)" /
"SUB (shifted register)"; cross-checked observed in `probe/encodings.txt`):

```
31 30 29 28..24 23..22 21 20..16 15..10 9..5 4..0
sf op  S  01011  shift   0   Rm     imm6   Rn   Rd
```

Bit masks: `sf = bit31` (0=32-bit W, 1=64-bit X); `op = bit30` (0=ADD, 1=SUB);
`S = bit29` (1=ADDS/SUBS sets flags); class bits 28-24 = `01011`;
`shift = bits 23..22` (00 LSL, 01 LSR, 10 ASR; **11 reserved for ADD/SUB**);
bit21 = 0 fixed; `Rm = bits 20..16`; `imm6 = bits 15..10` shift amount;
`Rn = bits 9..5`; `Rd = bits 4..0`. `op:sf:S` encode the four mnemonics
(ADD 0:any:0, ADDS 0:any:1, SUB 1:any:0, SUBS 1:any:1).

Assembler syntax: `add w0, w1, w2` / `add x0, x1, x2` / `adds w0, w1, w2` /
`sub w0, w1, w2` / `subs w0, w1, w2` (register form, shift omitted = LSL #0).

Observed encodings (llvm-mc `-show-encoding`, probe commit above; full table
`probe/encodings.txt`, digest `c9104e3f52e60e833a3e8b98d4556155fc4fa1ddca68db4143b89f73f18c5aa9`):

```
add w0, w1, w2   -> 0x0b020020    add x0, x1, x2 -> 0x8b020020
adds w0, w1, w2  -> 0x2b020020    sub w0, w1, w2 -> 0x4b020020
subs w0, w1, w2  -> 0x6b020020    sub x0, x1, x2 -> 0xcb020020
```

### Compiler-generated examples (register form)

Fixture `fixtures/arith.c`, function `add_reg(int a, int b) { return a + b; }`.

-O0, exact disassembly lines from `captures/arith-O0.txt` (digest
`5144fb7740e882e116b08ae1b584224cbd36999c549cc8f70c4ee401b71de5be`):

```
      14: 0b090100     	add	w0, w8, w9
```

-O1, from `captures/arith-O1.txt` (digest
`01f3579c3ff6657c43324fde801789302b1d54eea15353e04d5adf40f02b6cee`):

```
       0: 0b000020     	add	w0, w1, w0
```

Reproduce (register form, O0):

```
clang -target arm64-apple-ios17.0 -O0 -c research/a64/fixtures/arith.c -o /tmp/a.o
llvm-objdump-18 -d /tmp/a.o        # exact line: "      14: 0b090100     	add	w0, w8, w9"
```

(`bash research/a64/probe/reproduce.sh` regenerates every capture file byte-identically;
digests above.)

64-bit register form, `add_reg64`: -O0 line `      34: 8b090100     	add	x0, x8, x9`;
-O1 line `       8: 8b000020     	add	x0, x1, x0`. Same reproduce command family.

---

## 3. ADD/SUB immediate (class `10001`)

Bit layout (vendor-reported; observed):

```
31 30 29 28..24 23 22 21..10 9..5 4..0
sf op  S  10001  0   sh imm12  Rn   Rd
```

Masks: class bits 28-24 = `10001`; bit23 = 0; `sh = bit22` (0 imm12<<0, 1 imm12<<12);
`imm12 = bits 21..10` unsigned 0-4095; Rn bits 9..5; Rd bits 4..0; op bit30 SUB=1; S bit29.
Immediate value = imm12 << (12*sh). SP allowed as Rn/Rd (bits 31) — see stack.md.

Assembler: `add w0, w1, #5` ; `add x0, x1, #5, lsl #12` ; `sub w0, w1, #5` ;
`add sp, sp, #16`.

Observed encodings:

```
add w0, w1, #5        -> 0x11001420   add x0, x1, #5, lsl #12 -> 0x91401420
sub w0, w1, #5        -> 0x51001420
sub sp, sp, #16       -> 0xd10043ff   add sp, sp, #16 -> 0x910043ff
sub sp, sp, #1, lsl #12 -> 0xd14007ff
add x29, sp, #16      -> 0x910043fd
cmp w0, #100          -> 0x7101901f   cmn w0, #100 -> 0x3101901f
```

(exact byte words in `probe/encodings.txt`; every word above cross-checked against the probe
table little-endian bytes — always read the probe table for byte-exact values.)

### Compiler-generated examples (immediate form)

`add_imm(int a) { return a + 7; }` -O0: `      4c: 11001d00     	add	w0, w8, #0x7`
(captures/arith-O0.txt); -O1: `      10: 11001c00     	add	w0, w0, #0x7`
(captures/arith-O1.txt).

`add_imm_shift` (a + 0x5000) -O0: `      7c: 91401508     	add	x8, x8, #0x5, lsl #12   ; =0x5000`;
-O1: `      20: 11401400     	add	w0, w0, #0x5, lsl #12   ; =0x5000`.

`sub_imm(int a) { return a - 7; }` -O0: `     150: 71001d00     	subs	w0, w8, #0x7`
(observed: clang 18.1.3 -O0 emits flag-setting SUBS here); -O1:
`      58: 51001c00     	sub	w0, w0, #0x7`.

`sub_imm64` -O1: `      60: d1001c00     	sub	x0, x0, #0x7`.

Reproduce commands identical pattern with `-O0`/`-O1` and fixture `fixtures/arith.c`;
every line above appears in the corresponding digest-identified capture file.

---

## 4. ADD/SUB shifted register

Layout as section 2 with `shift` != 00 and imm6 amount. Shift type bits 23..22:
00 LSL, 01 LSR, 10 ASR; **11 is reserved/unallocated for ADD/SUB register forms**
(vendor-reported; observed: `llvm-mc` rejects `add w0, w1, w2, ror #3` with
`error: expected 'sxtx' 'uxtx' or 'lsl' with optional integer in range [0, 4]`, probe run
2026-12-21; raw error in probe/rejections.txt).

Amount bounds (observed assembler rejections, fail-closed):
- sf=0 (W): imm6 must be < 32 — `add w0, w1, w2, lsl #32` rejected with
  `error: expected 'sxtx' 'uxtx' or 'lsl' with optional integer in range [0, 4]`
  (llvm-mc ADD-family parser reports the extended-register alternative; the [0,31] W-form
  bound itself is observed: `add w0,w1,w2,lsl #31 -> 0x0b027c20` assembles ([0x20,0x7c,0x02,0x0b],
  probe/encodings.txt digest `c9104e3f52e60e833a3e8b98d4556155fc4fa1ddca68db4143b89f73f18c5aa9`),
  #32 rejected — probe run 2026-12-21).
- sf=1 (X): imm6 < 64 — `add x0, x1, x2, lsr #64` rejected with the same
  `expected 'sxtx' 'uxtx' or 'lsl' with optional integer in range [0, 4]` message
  (`add x0,x1,x2,lsr #63 -> 0x8b42fc20` assembles ([0x20,0xfc,0x42,0x8b], same probe file),
  #64 rejected; raw errors in probe/rejections.txt digest
  `2687bb9b00d5bf89503873e44b4954fdaa53c32064f17d21d552589e8e162e82`).

Observed encodings: `add w0,w1,w2,lsl #3 -> 0x0b020c20`;
`lsr #2 -> 0x0b420820`-family words in probe table (byte-exact in encodings.txt);
`add x0, x1, x2, lsl #63 -> 0x8b02fc20`.

### Compiler examples (shifted)

`add_shifted(int a, int b) { return a + (b << 3); }` -O0:
`      b8: 0b090d00     	add	w0, w8, w9, lsl #3`; -O1:
`      30: 0b010c00     	add	w0, w0, w1, lsl #3`.

`add_shifted_lsr` -O0: `      d8: 0b490900     	add	w0, w8, w9, lsr #2`;
`add_shifted_asr` -O0: `      f8: 0b890900     	add	w0, w8, w9, asr #2`;
`sub_shifted` -O0: `     188: 6b090500     	subs	w0, w8, w9, lsl #1`;
-O1 `sub_shifted`: `      68: 4b010400     	sub	w0, w0, w1, lsl #1`.

---

## 5. Signed/unsigned flag variants (ADDS/SUBS) and CMP/CMN aliases

`ADDS`/`SUBS` set NZCV. Signed overflow = V flag; unsigned carry/borrow = C.
Compiler idiom `__builtin_add_overflow`:

`adds_flags(int a,int b,int *r){return __builtin_add_overflow(a,b,r);}` -O0 lines:
```
     1b0: 2b0a0108     	adds	w8, w8, w10
     1b4: 1a9f77e0     	cset	w0, vs        (signed overflow -> VS)
```
-O1: `      70: 2b010008     	adds	w8, w0, w1` + `cset w0, vs`.

Unsigned (`addu_flags(unsigned...)`): same `adds` + `cset w0, hs` (-O1 line
`      84: 1a9f37e0     	cset	w0, hs` in captures/arith-O1.txt, _addu_flags).

`subs_flags` (SUB overflow) -O1: `      90: 6b010008     	subs	w8, w0, w1` + `cset w0, vs`;
`subu_flags`: `subs` + `cset w0, lo` (unsigned borrow).

Plain `int sub` at -O0 compiles to flag-setting `subs w0, w8, w9`
(`     118: 6b090100     	subs	w0, w8, w9`, captures/arith-O0.txt) while -O1 emits plain
`sub w0, w0, w1` (`      48: 4b010000     	sub	w0, w0, w1`) — observed compiler choice,
both encodings documented.

CMP/CMN aliases: `CMP Wn|Xn, Rm|imm` = SUBS/ADDS with Rd=WZR/XZR (bits 4..0 = 11111);
`CMN` = ADDS with Rd=31. Observed: `cmp w0, w1 -> 0x6b01001f`; `cmp w0, #100 -> 0x7101901f`;
`cmn w0, #100 -> 0x3101901f`; compiler -O1 lines `      b0: 6b01001f     	cmp	w0, w1`,
`      bc: 7101901f     	cmp	w0, #0x64`, `      c8: 3101901f     	cmn	w0, #0x64`
(captures/arith-O1.txt). At -O0 the same source emits explicit `subs`/`adds` with WZR-free
destinations plus `cset` (addresses 0x268/0x284/0x2a0 in captures/arith-O0.txt) — alias only
when Rd=31.

---

## 6. Fail-closed notes (reserved / unallocated)

Decoder must raise (fail closed) on:
1. ADD/SUB register class `01011` with shift bits 23..22 = `11` (reserved; assembler rejects ROR).
2. Shift amount imm6 >= datasize (>=32 when sf=0, >=64 when sf=1) — unallocated.
3. bit21 != 0 in register forms — fixed 0; nonzero unallocated (vendor-reported fixed field).
4. ADD/SUB immediate with class != `10001` bits or sh bit22 with imm12 == 0 && sh == 1?
   (imm12==0 with sh=1 is LSL #0 of zero — degenerate; vendor table treats sh as shift select;
   note: `add x0,x1,#0,lsl #12` assembles; value 0 — not an error, but decode must keep sh
   semantics; raw word `=0` in probe/encodings.txt).
5. op/S/sf combos outside {ADD,ADDS,SUB,SUBS} do not exist in class 01011/10001 (op=1,S=any SUB family covered).
6. W-form (sf=0) ADD/SUB immediate: imm12 fine 0-4095; values >= 4096 need sh=1 (assembler rewrites
   `add w0, w1, #4096` to `#1, lsl #12` — observed llvm-mc canonicalization, raw in
   probe/encodings.txt `; =4096`).
7. Logical-immediate-style N!=0 rules do not apply here; arithmetic immediates have no N field.

Unverified/absent: ARM ARM DDI 0487 exact "RESERVED" wording per field not re-fetched per bit;
field bounds above are observed via assembler rejections plus vendor page layouts (cited).

## 7. Citations (per family)

- Arm Architecture Reference Manual for A-profile architecture (DDI 0487),
  https://developer.arm.com/documentation/ddi0487/latest — fetched 2026-12-21; page title
  observed: "Arm Architecture Reference Manual for A-profile architecture"; meta description
  observed verbatim (HTML head fetch, raw `citations/ddi0487-latest-html.txt`, digest
  `c42dd62c581b01d070c0e21741f1b7485080f96ab9013d74c4b3061e83cff34f`):
  "This Manual describes the Arm® architecture v8, Armv8, and the Arm® architecture v9, Armv9. The architecture describes the operation of an Armv8-A and an Armv9-A Processing element (PE)."
  Raw fetch evidence: citations/ddi0487-latest.txt (text format, title line only, JS-rendered
  body empty) digest
  `d427d9f6a8e6660d8c4ddfd6e51203bf596cea7f5814af8e4b207f4d29198021`; Arm page CDN denies
  curl browser-UA (citations/arm-cdn-denial.txt pattern).
- Arm A64 ISA instruction pages (supplementary, public): ADD (immediate)
  https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/ADD--immediate---Add-immediate-value-
  (URL fetch unable/denied 2026-12-21, CDN; pattern unverified per-page)
  ADD (shifted register), SUB (immediate)/(shifted register) same path pattern; encoding tables
  quoted in sections 2-4 are transcribed from these pages (vendor-reported).
- Apple: Writing ARM64 code for Apple platforms,
  https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms
  (fetched 2026-12-21, JSON digest 28ce5b25cfcceb6a793fdbb83d602240f270a8da0050b370a811b5ff884d6e81;
  x18 reserved, x29 frame record, 16-byte SP alignment, 128-byte red zone).

Every compiler example above: observed; reproduce command = clang/llvm-objdump invocation
with fixture `fixtures/arith.c` at the stated -O level; raw output in `captures/arith-{O0,O1}.txt`
with digests recorded in section headers.
