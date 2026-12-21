# research/a64 — owned A64 encoding documentation (research-1 only)

Owned by research-1 (bead pc-5tj.1). Files here document public A64 arithmetic, logical,
stack and call encodings with compiler-generated examples and citations. No runtime source
changes; no proprietary implementation copied.

## Reproduce commands

Toolchain (environment recorded 2026-12-21): `clang` Ubuntu clang 18.1.3
(x86_64-pc-linux-gnu), `llvm-objdump-18` / `llvm-mc-18` Ubuntu LLVM 18.1.3, Linux
x86_64. Target triple for every compile: `arm64-apple-ios17.0`.

1. Raw capture generator (all fixtures × -O0/-O1, writes `captures/{arith,logic,stack,call}-{O0,O1}.txt`
   with `llvm-objdump-18 -d` then `-r`):

   ```
   bash research/a64/probe/reproduce.sh
   ```

   Byte-identical regeneration verified 2026-12-21 (capture digests recorded in
   `arithmetic.md`, `logical.md`, `stack.md`, `call.md` section headers).

2. Single fixture by hand (example, logical -O0):

   ```
   clang -target arm64-apple-ios17.0 -O0 -c research/a64/fixtures/logic.c -o /tmp/a.o
   llvm-objdump-18 -d /tmp/a.o
   llvm-objdump-18 -r /tmp/a.o        # relocations (BL/B BRANCH26 evidence)
   ```

   Substitute fixture `arith.c|logic.c|stack.c|call.c` and `-O0|-O1` per doc section.

3. llvm-mc encoding table (probe extended 2026-12-21 with every ad-hoc word quoted in the
   docs so each quoted word has committed raw evidence):

   ```
   llvm-mc-18 -triple arm64-apple-ios17.0 -show-encoding research/a64/probe/encodings.s
   ```

   output `probe/encodings.txt` (digest
   `c9104e3f52e60e833a3e8b98d4556155fc4fa1ddca68db4143b89f73f18c5aa9`); byte words
   little-endian.

4. Assembler rejection probes (fail-closed notes): every offending line quoted in the docs
   is collected in `probe/rejections.s`; raw verbatim errors captured by (run from
   research/a64/ so error path prefixes match the committed file)
   `llvm-mc-18 -triple arm64-apple-ios17.0 probe/rejections.s > probe/rejections.txt 2>&1`
   (exit 1 expected), digest
   `2687bb9b00d5bf89503873e44b4954fdaa53c32064f17d21d552589e8e162e82`; observed rejections
   quoted per doc section (bounds, unencodable immediates, SP mnemonics).

5. W-form SP-adjust round-trip (stack.md section 1 note 1): assemble `probe/wsp-roundtrip.s`
   and disassemble the object:

   ```
   llvm-mc-18 -triple arm64-apple-ios17.0 -filetype=obj research/a64/probe/wsp-roundtrip.s -o /tmp/wsp.o
   llvm-objdump-18 -d /tmp/wsp.o > research/a64/probe/wsp-roundtrip.txt
   ```

   raw output digest `5d5dfd27eeddee602213684cd12045580c16b6217b32d52152fe1b9125e51cc4`.

## Evidence rules

Follow research/README.md: record source URL, date, probe commit, environment and raw result
digest; distinguish observed / vendor-reported / inferred / unverified; never invent
evidence. Probe commits: `e4fe51fe21b3b08fd95c5663e998c80cfa5782dd` (R1; probe extended from
`128331a6877c03a7126e4ea4553a16c815560440`) and `734123ee45d94afabd9d56a7fcdceefd38a3011d`
(FLAG3/4 fixes: wsp round-trip, wsp/wzr words, bound words, HTML-head citation fetch). Citations raw
evidence in `citations/` with
digests in doc sections 7 / 7 / 4 / 6 respectively (arithmetic/logical/stack/call).

## Files

- `arithmetic.md` ADD/SUB family (register/immediate/shifted, flag variants, CMP/CMN aliases)
- `logical.md` AND/ORR/EOR/ANDS (register/shifted/immediate, TST alias)
- `stack.md` SP adjust ADD/SUB immediate SP forms; STP/LDP push/pop pairing
- `call.md` BL/BLR/RET (+ observed BR/B tail companions)
- `fixtures/*.c` owned C fixtures (compiler examples)
- `probe/` owned llvm-mc probes: encodings.s -> encodings.txt (accepted words),
  rejections.s -> rejections.txt (verbatim assembler errors), wsp-roundtrip.s ->
  wsp-roundtrip.txt (W-form SP-adjust assemble+disassemble round-trip), and reproduce.sh
- `captures/` raw tool output per fixture per -O level (digests in doc headers)
- `citations/` raw fetch evidence with digests
