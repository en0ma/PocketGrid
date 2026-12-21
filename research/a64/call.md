# A64 call encodings — BL/BLR/RET unconditional branch-link (research-1, bead pc-5tj.1 R1)

Scope: public A64 call encodings **BL (branch-link, pc-relative), BLR (branch-link
register), RET (return)** — the unconditional branch-link family — with compiler-generated
examples from `clang -target arm64-apple-ios17.0 -O0` and `-O1` on owned C fixtures,
disassembled with `llvm-objdump-18`. Companion observed tail forms `BR` and `B` are
documented as observed siblings (scope instructions BL/BLR/RET; BR/B appear in compiler
output and are recorded, not invented). Owned files: `research/a64/` (research-1 only).
No runtime source changes.

Evidence classes: **observed** (local tool output; probe commit
`e4fe51fe21b3b08fd95c5663e998c80cfa5782dd`; capture digests in section headers),
**vendor-reported** (Arm pages / DDI 0487; per-page fetch denied by Arm CDN —
`citations/arm-cdn-denial.txt`, digest
`68a4f069f19accc1c33643563e683b4f68414f1f73c11e9818585ce09577210b`), **inferred** (marked).
Apple ABI facts vendor-reported from `citations/apple-writing-arm64.json` (digest
`28ce5b25cfcceb6a793fdbb83d602240f270a8da0050b370a811b5ff884d6e81`: x29 frame record must
address a valid frame record; leaf functions / tail calls may opt out — observed tail calls
below skip the frame record).

---

## 1. BL — branch with link, pc-relative (op `100101`)

Bit layout (vendor-reported BL page; observed fixup kind in probe table):

```
31..26 25..0
100101 imm26
```

Masks: op bits 31..26 = `100101`; `imm26 = bits 25..0` signed PC-relative offset in
instructions (×4 bytes), sign-extended; LR (x30) = return address (link) — vendor-reported;
branch range ±128 MiB vendor-reported, **unverified numerically here** (assembler requires
labels; relocation observed instead).

Assembler: `bl direct` (label or encodable integer pc offset; `bl #-1` rejected observed:
`error: expected label or encodable integer pc offset`, raw in probe/rejections.txt).

Observed: llvm-mc probe `bl label ; encoding: [A,A,A,0b100101AA]` with
`fixup A - offset: 0, value: label, kind: fixup_aarch64_pcrel_call26`
(`probe/encodings.txt`, digest
`c9104e3f52e60e833a3e8b98d4556155fc4fa1ddca68db4143b89f73f18c5aa9`) — op bits
`100101` literal observed in the encoding placeholder.

Compiler-generated examples (fixture `fixtures/call.c`; exact lines from
`captures/call-O0.txt` digest `e94ea92f890194130499859b43108647512a861556d55575d75e312adf01522d`;
`captures/call-O1.txt` digest `daa986ff52a9035f5b1a6b47a9f2b529e8e4d6308a9ae45ff3ad7f87bb85208e`):

`call_direct(int a) { return direct(a); }` -O0: `      14: 94000000     	bl	0x14 <ltmp0+0x14>`
with relocation `0000000000000014 ARM64_RELOC_BRANCH26     _direct` (captures/call-O0.txt
RELOCATION RECORDS FOR [__text]).
`call_tail` -O0 (not a tail call at -O0): `      70: 94000000     	bl	0x70 <_call_tail+0x18>`
relocation `0000000000000070 ARM64_RELOC_BRANCH26     _direct` (captures/call-O0.txt
RELOCATION RECORDS).
`call_two` -O0: `      b4: 94000000     	bl	0xb4 <_call_two+0x2c>` relocation
`00000000000000b4 ARM64_RELOC_BRANCH26     _direct`.
-O1 `call_two`: `      48: 94000000     	bl	0x48 <_call_two+0x24>` relocation
`0000000000000048 ARM64_RELOC_BRANCH26     _direct` (captures/call-O1.txt).

Reproduce:

```
clang -target arm64-apple-ios17.0 -O0 -c research/a64/fixtures/call.c -o /tmp/c.o
llvm-objdump-18 -d /tmp/c.o        # lines above; -r shows ARM64_RELOC_BRANCH26 _direct
```

(`bash research/a64/probe/reproduce.sh` regenerates every capture byte-identically.)

---

## 2. BLR — branch-link register (opc `0001`)

Bit layout (vendor-reported BLR page; observed words):

```
31..25 24..21 20..16 15..10 9..5 4..0
1101011 opc=0001 11111 000000 Rn  00000
```

Masks: bits 31..25 = `1101011` fixed; `opc = bits 24..21` (BR=0000, BLR=0001, RET=0010);
bits 20..16 = `11111` fixed; bits 15..10 = `000000` fixed; `Rn = bits 9..5` target register;
bits 4..0 = `00000` fixed. LR=x30 linked (vendor-reported).

Assembler: `blr x8` ; `blr xzr` assembles (observed `[0xe0,0x03,0x3f,0xd6]` word 0xd63f03e0,
probe/encodings.txt) but `blr sp` rejected (`error: invalid operand for instruction`, raw in
probe/rejections.txt, llvm-mc run 2026-12-21).

Observed encodings: `blr x8 -> 0xd63f0100` (probe table; Rn=8 bits 9..5 = 8).

Compiler-generated examples:

`call_indirect(fp f, int a, int b) { return f(a, b); }` -O0 loads the function pointer
into x8 then `      48: d63f0100     	blr	x8` (captures/call-O0.txt);
`call_two` -O0 `      a8: d63f0100     	blr	x8`; -O1 `call_two`
`      3c: d63f0100     	blr	x8` (captures/call-O1.txt); -O1 `call_indirect` tail-calls
through the register instead (section 4 companion `br x3`).

---

## 3. RET — return (opc `0010`, Rn = return address register)

Bit layout (vendor-reported RET page; observed):

```
31..25 24..21 20..16 15..10 9..5 4..0
1101011 opc=0010 11111 000000 Rn  00000
```

Masks as section 2 with opc=0010; `Rn = bits 9..5` = x30 LR by default; `ret` and
`ret x30` assemble to the identical word `0xd65f03c0` (observed probe table lines for both
mnemonics, bytes `[0xc0,0x03,0x5f,0xd6]`) — default register is LR, encoding field Rn=30.
`ret x0` assembles (observed `[0x00,0x00,0x5f,0xd6]` word 0xd65f0000, Rn=0,
probe/encodings.txt) — non-LR return assembles but violates the ABI frame-record convention
(vendor-reported Apple page: frame record rules); decoder must not assume Rn=30 only.
`ret xzr` assembles observed (`[0xe0,0x03,0x5f,0xd6]` word 0xd65f03e0, Rn=31,
probe/encodings.txt).

Compiler-generated examples: every non-tail function epilogue ends `ret`:
`ret_void(void) { return 73; }` -O0 `      84: d65f03c0     	ret` (captures/call-O0.txt
line 46; mov w0, #0x49 at 0x80); -O1 `      20: d65f03c0     	ret` (captures/call-O1.txt
line 21); `call_two` -O1 epilogue `      58: d65f03c0     	ret` (line 37). Tail-called
functions (section 4) end in `b`/`br` instead — no `ret` emitted (observed).

---

## 4. Observed companions: BR (opc 0000) and B (op `000101`) tail calls

Not in scope mnemonics but observed in compiler output; recorded not invented.

`call_indirect` -O1 tail-calls: `      10: d61f0060     	br	x3` (Rn=3, word 0xd61f0060,
captures/call-O1.txt line 13) — BR same layout as section 2 with opc=0000.
`call_tail(int a) { return direct(a + 1); }` -O1 tail-calls: `      18: 14000000     	b	0x18 <_call_tail+0x4>`
reloc `0000000000000018 ARM64_RELOC_BRANCH26     _direct` (captures/call-O1.txt line 17 + relocations);
`call_direct` -O1 likewise `       0: 14000000     	b	0x0 <ltmp0>` relocation
`0000000000000000 ARM64_RELOC_BRANCH26     _direct` (captures/call-O1.txt).
B layout: op bits 31..26 = `000101`, imm26 bits 25..0 (probe `b label ; encoding:
[A,A,A,0b000101AA] fixup ... fixup_aarch64_pcrel_branch26`); no link, LR untouched
(vendor-reported). At -O0 the same sources emit BL instead of B (observed, section 1) —
compiler optimization choice, both encodings documented.

---

## 5. Fail-closed notes (reserved / unallocated)

Decoder must raise (fail closed) on:
1. Branch register bits 31..25 != `1101011`, opc bits 24..21 outside {0000 BR, 0001 BLR,
   0010 RET} (other opc values unobserved — unallocated suspect, unverified per-page).
2. bits 20..16 != `11111` or bits 15..10 != `000000` or bits 4..0 != `00000` in
   branch-register forms — observed constant fields; nonzero suspect (fixed-field layout
   vendor-reported, per-page unverified).
3. BL op bits 31..26 != `100101`; B != `000101` — other op values in the unconditional
   branch class unobserved here.
4. imm26 field is 26-bit signed; overflow/truncation not locally testable (relocations
   observed instead) — range ±128 MiB vendor-reported unverified; do not assume bounds
   without native probe.
5. `blr sp` rejected by assembler (observed `error: invalid operand for instruction`,
   probe/rejections.txt); `blr xzr` word `0xd63f03e0`, `br xzr` word `0xd61f03e0`,
   `ret xzr` word `0xd65f03e0` all assemble (observed words, probe/encodings.txt) — Rn=31
   encodes WZR for register branches; the SP-mnemonic rejection is assembler-level. Whether
   Rn=31 BLR/BR/RET are architecturally unallocated is unverified (no native probe) — decoder
   may fail closed pending native measurement rather than assume.
6. RET with Rn != 30 assembles (observed x0/xzr) — ABI-invalid but encodable; decoder must
   decode, capability/ABI reporting separate (Apple frame-record rules vendor-reported).
7. Tail-call B after `add` (call_tail -O1) keeps LR of caller — link omitted; decoder must
   not synthesize a link for B (vendor-reported no-link).

Unverified/absent: ARM ARM DDI 0487 exact RESERVED wording per field not re-fetched per bit
(CDN denial); BL/BLR/RET page contents fetch-denied, layouts vendor-reported cross-checked
against observed words and probe fixup kinds.

## 6. Citations (per family)

- Arm Architecture Reference Manual for A-profile architecture (DDI 0487),
  https://developer.arm.com/documentation/ddi0487/latest — fetched 2026-12-21; title
  observed "Arm Architecture Reference Manual for A-profile architecture"
  (`citations/ddi0487-latest.txt`, digest
  `d427d9f6a8e6660d8c4ddfd6e51203bf596cea7f5814af8e4b207f4d29198021`).
- Arm A64 ISA pages (vendor-reported): BL https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/BL--branch-with-link- ;
  BLR .../BLR--branch-with-link-register- ; RET .../RET--return-from-subroutine- ;
  BR .../BR--branch-to-register- ; B .../B--branch- . Per-page fetch denied by CDN
  (citations/arm-cdn-denial.txt); layouts transcribed vendor-reported, cross-checked against
  observed words, probe fixup kinds and capture relocations.
- Apple: Writing ARM64 code for Apple platforms
  https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms
  (fetched 2026-12-21; raw JSON digest above; frame record x29/x30 pairing and leaf/tail
  opt-out quoted from page text).

Every compiler example above: observed; reproduce command = clang/llvm-objdump with fixture
`fixtures/call.c` at stated -O level (plus `-r` for relocations); raw output
captures/call-{O0,O1}.txt with digests in section 1; byte-exact regeneration via
`bash research/a64/probe/reproduce.sh`.
