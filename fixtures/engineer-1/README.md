# Engineer-1 compiler-generated decode fixtures

Owned fixtures for E1 A64 decoder arithmetic/logical decode (bead pc-5tj.2).
Compiler-generated ARM64 object exercising ADD/SUB and AND/ORR/EOR register,
immediate (incl. lsl #12) and shifted-register forms in W (32-bit) and X
(64-bit) widths, plus stack SP immediate adjust (register 31 verbatim).

## Build (reproduce)

    clang -target arm64-apple-ios17.0 -O1 -c src/arith_logic.c -o obj/arith_logic_O1.o

Environment evidence: Ubuntu clang version 18.1.3 (1ubuntu1), target
arm64-apple-ios17.0 accepted. Object is Mach-O 64-bit arm64. Disassembly
recorded with llvm-objdump-18 (LLVM 18.1.3):

    llvm-objdump-18 -d obj/arith_logic_O1.o > dis/arith_logic_O1.txt

Every arithmetic/logical encoding recorded in factory/test_arm64_decode.py is
taken from dis/arith_logic_O1.txt (function + offset labels in test comments);
expected fields follow the disassembly operands with immediate already scaled
per the published decoder interface (bead pc-5tj.2 note "DECODER INTERFACE v1").
Compiler-emitted flag aliases (tst) are recorded as reject regression words:
flag forms are unsupported in this decoder version per the interface contract.
