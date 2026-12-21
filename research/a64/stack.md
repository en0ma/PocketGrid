# A64 stack encodings — SP adjust and push/pop pairing (research-1, bead pc-5tj.1 R1)

Scope: public A64 stack encodings **stack-pointer adjust (ADD/SUB immediate with Rn/Rd = SP)
and push/pop pairing (STP/LDP register pairs with SP base and writeback)**, with
compiler-generated examples from `clang -target arm64-apple-ios17.0 -O0` and `-O1` on owned
C fixtures, disassembled with `llvm-objdump-18`. Owned files: `research/a64/` (research-1
only). No runtime source changes.

Evidence classes: **observed** (local tool output; probe commits
`e4fe51fe21b3b08fd95c5663e998c80cfa5782dd` and
`734123ee45d94afabd9d56a7fcdceefd38a3011d` (wsp round-trip words); capture digests in section headers),
**vendor-reported** (Arm pages / DDI 0487; per-page fetch denied by Arm CDN —
`citations/arm-cdn-denial.txt`, digest
`68a4f069f19accc1c33643563e683b4f68414f1f73c11e9818585ce09577210b`), **inferred** (marked).
Apple ABI facts vendor-reported from `citations/apple-writing-arm64.json` (digest
`28ce5b25cfcceb6a793fdbb83d602240f270a8da0050b370a811b5ff884d6e81`: x18 reserved, x29 frame
record must address a valid frame record, SP 16-byte alignment, 128-byte red zone).

---

## 1. Stack-pointer adjust: ADD/SUB immediate with Rn=Rd=31 (class `10001`)

Bit layout (same family as arithmetic.md section 3; SP encoded as register number 31 in
64-bit forms):

```
31 30 29 28..24 23 22 21..10 9..5 4..0
sf op  S  10001  0   sh imm12  Rn   Rd
```

Masks: sf=1 (64-bit X) in every compiler-generated SP adjust (sf=0 W-form wsp forms probed
separately, section 1 note 1); op bit30 SUB=1; S bit29 = 0 in compiler
SP adjusts (flag-free); class bits 28..24 = `10001`; bit23=0; `sh = bit22` (0 imm12<<0,
1 imm12<<12); `imm12 = bits 21..10` unsigned 0-4095; `Rn = bits 9..5` = 31 = SP;
`Rd = bits 4..0` = 31 = SP for adjust (Rd=29 frame pointer observed: `add x29, sp, #16`).
Immediate value = imm12 << (12*sh).

Observed encodings (llvm-mc probe, `probe/encodings.txt` digest
`c9104e3f52e60e833a3e8b98d4556155fc4fa1ddca68db4143b89f73f18c5aa9`):

```
sub sp, sp, #16        -> 0xd10043ff   (sf1 op1 S0 imm12=16 Rn31 Rd31)
add sp, sp, #16        -> 0x910043ff
sub sp, sp, #1, lsl #12 -> 0xd14007ff   (sh1 imm12=1 -> 4096)
add x29, sp, #16       -> 0x910043fd   (Rd=29)
```

Compiler-generated examples (fixture `fixtures/stack.c`; exact disassembly lines from
`captures/stack-O0.txt` digest `e7d8090155f6c565632e5096f157bfdf095e816b2a32cf944af1ffdc47227fea`;
`captures/stack-O1.txt` digest `5a5bbbc29b713f2547f21d758bbd76a904081e07b649f463142a1e6b1d83a0c5`):

`frame_off` prologue -O0: `       0: d10083ff     	sub	sp, sp, #0x20` (imm12=32);
epilogue `      24: 910083ff     	add	sp, sp, #0x20`.
`leaf_local(void)` -O0: `      2c: d10103ff     	sub	sp, sp, #0x40` (imm12=64);
`heavy` -O0: `      88: d100c3ff     	sub	sp, sp, #0x30` (imm12=48), epilogue
`     110: 9100c3ff     	add	sp, sp, #0x30`.
`sp_imm_big` (>4 KiB frame) splits the adjust (observed compiler idiom, -O0 lines):
`     124: d14007ff     	sub	sp, sp, #0x1, lsl #12   ; =0x1000` then
`     128: d10043ff     	sub	sp, sp, #0x10`; restore `     180: 914007ff     	add	sp, sp, #0x1, lsl #12   ; =0x1000`
then `     184: 910043ff     	add	sp, sp, #0x10`. Same split at -O1
(`      84: d14007ff     	sub	sp, sp, #0x1, lsl #12   ; =0x1000` /
`      88: d10043ff     	sub	sp, sp, #0x10` / `      c8: 914007ff     	add	sp, sp, #0x1, lsl #12   ; =0x1000` /
`      cc: 910043ff     	add	sp, sp, #0x10`, captures/stack-O1.txt lines 46-47/63-64).

Reproduce:

```
clang -target arm64-apple-ios17.0 -O0 -c research/a64/fixtures/stack.c -o /tmp/s.o
llvm-objdump-18 -d /tmp/s.o        # lines above in captures/stack-O0.txt
```

(`bash research/a64/probe/reproduce.sh` regenerates every capture byte-identically.)

SP alignment ABI (vendor-reported, Apple page above): SP stays 16-byte aligned at
call boundaries; Apple red zone 128 bytes below SP. Observed compiler adjusts are multiples
of 16 in these fixtures (`#0x20/#0x30/#0x40/#0x10`); `#0x8`-granular frames not observed here.

Fail-closed notes (SP adjust):
- sf=0 (W-form) Rn=31 SP-adjust forms exist and assemble via the `wsp` alias (observed
  round-trip probe/wsp-roundtrip.txt digest `5d5dfd27eeddee602213684cd12045580c16b6217b32d52152fe1b9125e51cc4`;
  words in probe/encodings.txt digest `c9104e3f52e60e833a3e8b98d4556155fc4fa1ddca68db4143b89f73f18c5aa9`):
  `add w0, wsp, #16 -> 0x110043e0` ([0xe0,0x43,0x00,0x11]), `add wsp, wsp, #16 -> 0x110043ff`,
  `sub w0, wsp, #16 -> 0x510043e0`; llvm-objdump-18 disassembles 0x110043e0 back to
  `add w0, wsp, #0x10` (round-trip file). The WZR mnemonic is rejected in the SP-typed operand
  position: `add w0, wzr, #16` -> `error: invalid operand for instruction` (probe/rejections.txt
  digest `2687bb9b00d5bf89503873e44b4954fdaa53c32064f17d21d552589e8e162e82`). Rn=31 sf=0
  decodes WSP per observed round-trip, not WZR; decoder must not mis-reject sf=0 Rn=31 forms.
  Architectural WZR/WSP decode distinction unverified per-page (no native probe); compiler SP
  adjusts observed sf=1 only.
- imm12=0 with sh=1 is LSL#12 of zero — value 0, not an error, but decode must keep sh
  semantics (same note as arithmetic.md section 6 item 4).
- imm12 bounds 0-4095 unsigned; assembler canonicalizes `add sp, sp, #4096` to `#1, lsl #12`
  (observed llvm-mc canonicalization, raw `; =4096` word in probe/encodings.txt; family note
  arithmetic.md section 6 item 6).

---

## 2. Push/pop pairing: STP/LDP integer pairs (class bits 29..27 = `101`, V=0)

Bit layout (vendor-reported STP/LDP pages; cross-checked observed words below):

```
31..30 29..27 26 25 24..23 22 21..15 14..10 9..5 4..0
opc    101    V  0  mode  L  imm7   Rt2    Rn   Rt
```

Masks: `opc = bits 31..30` (00 = 32-bit W pair, 10 = 64-bit X pair; observed integer pairs
only these two); bits 29..27 = `101` fixed; `V = bit26` = 0 integer (1 = SIMD/FP, out of
scope); bit25 = 0 fixed observed; `mode = bits 24..23` (10 offset, 11 pre-index writeback
`!`, 01 post-index writeback); `L = bit22` (0 STP, 1 LDP); `imm7 = bits 21..15` signed
7-bit, scaled: ×8 bytes for opc=10 X pairs, ×4 for opc=00 W pairs (observed); `Rt2 = bits
14..10` second register operand; `Rn = bits 9..5` base (31 = SP observed everywhere);
`Rt = bits 4..0` first register operand.

Operand order observed: `stp x29, x30` -> Rt=29 (x29), Rt2=30 (x30); store order
Rt@base, Rt2@base+8 ascending little-endian (vendor-reported; frame record x29 low / x30
high observed in epilogues pairing `stp x29,x30,[sp,#k]` with `ldp x29,x30,[sp,#k]`).

Observed encodings (probe table digest above; words little-endian):

```
stp x0, x1, [sp]        -> 0xa90007e0  opc10 L0 mode10 imm7=0   Rt0  Rt2=1  Rn31
stp x0, x1, [sp, #8]    -> 0xa90087e0  imm7=1  (+8)
stp x0, x1, [sp, #-8]!  -> 0xa9bf87e0  mode11 pre imm7=127(-1 -> -8)
stp x29, x30, [sp, #16] -> 0xa9017bfd  imm7=2 (+16) Rt29 Rt2=30
ldp x0, x1, [sp]        -> 0xa94007e0  L1
ldp x0, x1, [sp], #8    -> 0xa8c087e0  mode01 post imm7=1
ldp x0, x1, [sp, #8]!   -> 0xa9c087e0  mode11 pre L1
stp w0, w1, [sp]        -> 0x290007e0  opc00 (W, scale 4)
ldp w0, w1, [sp], #4    -> 0x28c087e0  opc00 post imm7=1 (4 bytes)
```

Compiler-generated examples (pairing):

Frame-record push/pop `stp x29, x30, [sp, #0x10]` / `ldp x29, x30, [sp, #0x10]`
(`frame_off` -O0 lines `       4: a9017bfd     	stp	x29, x30, [sp, #0x10]` /
`      20: a9417bfd     	ldp	x29, x30, [sp, #0x10]`); `leaf_local` -O0
`      30: a9037bfd     	stp	x29, x30, [sp, #0x30]` / `      7c: a9437bfd     	ldp	x29, x30, [sp, #0x30]`;
`heavy` -O0 `      8c: a9027bfd     	stp	x29, x30, [sp, #0x20]` /
`     10c: a9427bfd     	ldp	x29, x30, [sp, #0x20]`; -O1 `heavy`
`      14: a9027bfd     	stp	x29, x30, [sp, #0x20]` / `      68: a9427bfd     	ldp	x29, x30, [sp, #0x20]`.

Callee-saved pair push with pre-index writeback and pop with post-index (observed pairing
idiom, `sp_imm_big` -O0 lines `     118: a9be6ffc     	stp	x28, x27, [sp, #-0x20]!` /
`     18c: a8c26ffc     	ldp	x28, x27, [sp], #0x20`; same pair at -O1 lines
`      78: a9be6ffc     	stp	x28, x27, [sp, #-0x20]!` / `      d4: a8c26ffc     	ldp	x28, x27, [sp], #0x20`).
Multi-pair `heavy` -O1 push `       c: a9bd57f6     	stp	x22, x21, [sp, #-0x30]!`,
`      10: a9014ff4     	stp	x20, x19, [sp, #0x10]`, pop `      6c: a9414ff4     	ldp	x20, x19, [sp, #0x10]`,
`      70: a8c357f6     	ldp	x22, x21, [sp], #0x30`.
Stack-check guard push also pairs: `sp_imm_big` -O0 `     11c: a9017bfd     	stp	x29, x30, [sp, #0x10]`.

All lines above verbatim in captures/stack-{O0,O1}.txt (digests in section 1); reproduce
command family same as section 1 with -O0/-O1.

---

## 3. Fail-closed notes (reserved / unallocated)

Decoder must raise (fail closed) on:
1. Pair class bits 29..27 != `101`, or V=1 integer-path misuse (V=1 is SIMD/FP pair —
   out of scope here; integer decoder must not accept V=1 as integer pair without
   capability reporting).
2. opc outside {00, 10} for integer pairs: opc=01 (and opc=11) not observed for integer
   pairs — unverified whether unallocated or SIMD; fail closed pending native probe.
3. bit25 != 0 observed constant 0; nonzero suspect (fixed-field layout vendor-reported,
   per-page unverified).
4. mode bits 24..23 = `00` unobserved — offset/pre/post only {10,11,01} observed; `00`
   unallocated suspect (fail closed, unverified per-page).
5. imm7 out of range or misaligned: assembler rejections observed — X pairs
   `error: index must be a multiple of 8 in range [-512, 504].` (`stp x0,x1,[sp,#512]`,
   `[sp,#505]`, `[sp,#-513]`, `[sp,#3]`, `ldp x0,x1,[sp,#-9]!` all rejected); W pairs
   `error: index must be a multiple of 4 in range [-256, 252].` (`stp w0,w1,[sp,#256]`,
   `[sp,#254]` rejected; `#252`, `#-256` accepted). Boundary words observed accepted:
   `stp x0,x1,[sp,#504] -> 0xa91f87e0`, `[sp,#-512] -> 0xa92007e0`,
   `stp w0,w1,[sp,#252] -> 0x291f87e0`, `ldp w0,w1,[sp,#-4]! -> 0x29ff87e0`
   (llvm-mc runs 2026-12-21; raw errors and accepted words in probe/rejections.txt and
   probe/encodings.txt).
6. Rn=31 SP required for the observed push/pop idiom; Rn != 31 pairs exist (vendor) but
   were not probed here — not claimed.
7. SP adjust: sf=0 Rn=31 WSP forms exist (section 1 note 1 observed round-trip; do not mis-reject);
   compiler SP adjusts observed sf=1 flag-free only; S bit29=1 flag-setting SP adjust
   (`subs sp, sp, #16`) not observed from compiler — unverified; do not assume.

Unverified/absent: ARM ARM DDI 0487 exact RESERVED wording per field not re-fetched per bit
(CDN denial); bounds observed via assembler rejections plus vendor page layouts (cited).

## 4. Citations (per family)

- Arm Architecture Reference Manual for A-profile architecture (DDI 0487),
  https://developer.arm.com/documentation/ddi0487/latest — fetched 2026-12-21; title
  observed "Arm Architecture Reference Manual for A-profile architecture"
  (`citations/ddi0487-latest.txt`, digest
  `d427d9f6a8e6660d8c4ddfd6e51203bf596cea7f5814af8e4b207f4d29198021`).
- Arm A64 ISA pages (vendor-reported): STP (store pair) / LDP (load pair)
  https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/STP--store-pair-of-registers-
  https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/LDP--load-pair-of-registers-
  fetch denied by CDN from this environment (citations/arm-cdn-denial.txt); layouts
  transcribed vendor-reported, cross-checked against observed words.
- Apple: Writing ARM64 code for Apple platforms
  https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms
  (fetched 2026-12-21; raw JSON digest above; red zone 128 bytes, SP 16-byte alignment,
  x29 frame record rules quoted from the page text).

Every compiler example above: observed; reproduce command = clang/llvm-objdump with fixture
`fixtures/stack.c` at stated -O level; raw output captures/stack-{O0,O1}.txt with digests in
section 1; byte-exact regeneration via `bash research/a64/probe/reproduce.sh`.
