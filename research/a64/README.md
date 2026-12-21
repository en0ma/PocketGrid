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

3. llvm-mc encoding table:

   ```
   llvm-mc-18 -triple arm64-apple-ios17.0 -show-encoding research/a64/probe/encodings.s
   ```

   output `probe/encodings.txt` (digest
   `06f3beba41d3579e4040607a33323e72e4c9dd187fc94a919ec58370e50fde07`); byte words
   little-endian.

4. Assembler rejection probes (fail-closed notes): assemble the offending line with
   `llvm-mc-18 -triple arm64-apple-ios17.0` and record the error verbatim; observed
   rejections quoted per doc section (bounds, unencodable immediates, SP mnemonics).

## Evidence rules

Follow research/README.md: record source URL, date, probe commit, environment and raw result
digest; distinguish observed / vendor-reported / inferred / unverified; never invent
evidence. Probe commit: `128331a6877c03a7126e4ea4553a16c815560440` (R1). Citations raw
evidence in `citations/` with digests in doc sections 7 / 4 / 6 respectively.

## Files

- `arithmetic.md` ADD/SUB family (register/immediate/shifted, flag variants, CMP/CMN aliases)
- `logical.md` AND/ORR/EOR/ANDS (register/shifted/immediate, TST alias)
- `stack.md` SP adjust ADD/SUB immediate SP forms; STP/LDP push/pop pairing
- `call.md` BL/BLR/RET (+ observed BR/B tail companions)
- `fixtures/*.c` owned C fixtures (compiler examples)
- `probe/` owned llvm-mc probe (encodings.s -> encodings.txt) and reproduce.sh
- `captures/` raw tool output per fixture per -O level (digests in doc headers)
- `citations/` raw fetch evidence with digests
