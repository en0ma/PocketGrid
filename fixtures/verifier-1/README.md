# Verifier-1 compiler-generated fixtures

Owned fixtures for PG-06 ARM64 execution verification (bead pc-5tj.5).
Compiler-generated ARM64 object files exercising arithmetic (add/sub chains),
stack frames/push/pop/spills, and guest-to-guest internal calls.

## Build (reproduce)

    clang -target arm64-apple-ios17.0 -O0 -c src/<name>.c -o obj/<name>_O0.o
    clang -target arm64-apple-ios17.0 -O1 -c src/<name>.c -o obj/<name>_O1.o

Environment evidence: Ubuntu clang version 18.1.3 (1ubuntu1), target
arm64-apple-ios17.0 accepted (clang --print-target-triple). Objects are
Mach-O 64-bit arm64. Disassembly recorded with llvm-objdump (LLVM 18):

    llvm-objdump -d obj/<name>_<OPT>.o > dis/<name>_<OPT>.txt

Relocation records recorded with llvm-objdump -r (LLVM 18; Ubuntu binary
llvm-objdump-18, LLVM 18.1.3):

    llvm-objdump -r obj/<name>_<OPT>.o > reloc/<name>_<OPT>.txt

## Coverage notes (from dis/<name>_<OPT>.txt)

- arith_chain: ADD/SUB register (32/64-bit), immediate forms incl.
  #0x1 lsl #12 shifted-immediate SUB, shifted-register forms
  (lsl #2/#3/#4, asr #1), flags-setting subs variants, add/sub sp frame
  adjust. -O1 folds chains; -O0 retains full chains.
- stack_frame: frame push/pop stp/ldp x29,x30 [sp,#imm] base-offset pairs
  (non-writeback in this fixture; writeback push/pop pairs appear only as
  callee-saved registers in internal_calls -O1), sub/add sp reservations,
  -O0 spill slots str/ldr [sp,#imm], stur/ldur [x29,#imm], register-offset
  str [x10,x9,lsl #2] at -O1.
  NOTE: iOS target defaults -fstack-protector-strong for array locals;
  stack_local_array loads ___stack_chk_guard via adrp/ldr (undefined
  external symbols) with ARM64_RELOC_GOT_LOAD_PAGE21/PAGEOFF12 relocations
  and a ___stack_chk_fail ARM64_RELOC_BRANCH26 (llvm-objdump -r evidence).
  Recorded as compiler-generated evidence; external page relocations are
  outside the object-internal relocation scope.
- internal_calls: guest-to-guest bl/ret round-trips (-O0 recursion bl
  self-negative offset), tail-call `b` branches at -O1, callee-saved
  writeback push/pop stp/ldp x20,x19 [sp,#-0x20]!/[sp],#0x20 and
  stp/ldp x22,x21 [sp,#-0x30]!/[sp],#0x30, ARM64_RELOC_BRANCH26
  relocations to internal symbols _helper_add/_helper_double/_fact/
  _tail_helper.

Entry symbol `_entry` in each object (global function) for lab execution.
