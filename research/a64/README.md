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
   `2c183f8d24bbfc90bcd1b1892138b79048181cb5972f5cfdd5796188195826f0`); byte words
   little-endian.

4. Assembler rejection probes (fail-closed notes): every offending line quoted in the docs
   is collected in `probe/rejections.s`; raw verbatim errors captured by
   `llvm-mc-18 -triple arm64-apple-ios17.0 probe/rejections.s > probe/rejections.txt 2>&1`
   (exit 1 expected), digest
   `5d9873a7cda1b4510aa0cae792299f055c2c872a35cbb9e1a39e77b9dad4d314`; observed rejections
   quoted per doc section (bounds, unencodable immediates, SP mnemonics).

## Evidence rules

Follow research/README.md: record source URL, date, probe commit, environment and raw result
digest; distinguish observed / vendor-reported / inferred / unverified; never invent
evidence. Probe commit: `e4fe51fe21b3b08fd95c5663e998c80cfa5782dd` (R1; probe extended from
`128331a6877c03a7126e4ea4553a16c815560440`). Citations raw evidence in `citations/` with
digests in doc sections 7 / 7 / 4 / 6 respectively (arithmetic/logical/stack/call).

## Files

- `arithmetic.md` ADD/SUB family (register/immediate/shifted, flag variants, CMP/CMN aliases)
- `logical.md` AND/ORR/EOR/ANDS (register/shifted/immediate, TST alias)
- `stack.md` SP adjust ADD/SUB immediate SP forms; STP/LDP push/pop pairing
- `call.md` BL/BLR/RET (+ observed BR/B tail companions)
- `fixtures/*.c` owned C fixtures (compiler examples)
- `probe/` owned llvm-mc probes: encodings.s -> encodings.txt (accepted words),
  rejections.s -> rejections.txt (verbatim assembler errors), and reproduce.sh
- `captures/` raw tool output per fixture per -O level (digests in doc headers)
- `citations/` raw fetch evidence with digests
