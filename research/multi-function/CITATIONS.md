# Citation list (handoff for pc-ocf.2)

All URLs accessed **2026-12-21**. Labels: vendor-reported public doc/open source.

## Arm A64 instruction semantics (vendor-reported)

| # | source | URL | note |
| --- | --- | --- | --- |
| A1 | Arm Architecture Reference Manual A-profile (DDI 0487) landing | https://developer.arm.com/documentation/ddi0487/latest | fetch denied from this environment (HTTP 403 Akamai CDN, curl browser UA; OpenCode webfetch returned empty body) — page titles unverified per page, mirroring research-1 `research/a64/citations/arm-cdn-denial.txt` |
| A2 | Arm Base Instructions BL | https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/BL | vendor-reported page path; fetch denied as A1 |
| A3 | Arm Base Instructions RET | https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/RET | vendor-reported page path; fetch denied as A1 |
| A4 | Arm Base Instructions STP | https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/STP | vendor-reported page path; fetch denied as A1 |
| A5 | Arm Base Instructions LDP | https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/LDP | vendor-reported page path; fetch denied as A1 |
| A6 | Arm Base Instructions LSL (immediate) | https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/LSL--immediate- | vendor-reported page path; fetch denied as A1 |
| A7 | Arm Base Instructions ADD (immediate) | https://developer.arm.com/documentation/ddi0602/latest/Base-Instructions/ADD--immediate- | vendor-reported page path; fetch denied as A1 |
| A8 | Arm Procedure Call Standard AArch64 (AAPCS64) release 2026Q3 | https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst | issue date 3 November 2026; integer args x0.. vendor-reported |

## LLVM / clang public

| # | source | URL | note |
| --- | --- | --- | --- |
| L1 | LLVM MachO.h | https://github.com/llvm/llvm-project/blob/main/llvm/include/llvm/BinaryFormat/MachO.h | accessed 2026-12-21; ARM64_RELOC_* enum (`ARM64_RELOC_BRANCH26 = 2` "A B/BL instruction with 26-bit displacement"), nlist masks N_TYPE 0x0e / N_EXT 0x01 / N_SECT 0x0e, R_ABS, section flags, relocation_info r_extern semantics |
| L2 | LLVM MachO.def | https://github.com/llvm/llvm-project/blob/main/llvm/include/llvm/BinaryFormat/MachO.def | accessed 2026-12-21; load command names LC_SEGMENT_64 0x19, LC_SYMTAB 0x2, LC_BUILD_VERSION 0x32, LC_DYSYMTAB 0xb |
| L3 | Clang Attributes Reference, noinline | https://clang.llvm.org/docs/AttributeReference.html#noinline | accessed 2026-12-21; the fixture's `__attribute__((noinline))` is the documented public attribute used only to keep the internal call at -O1 |
| L4 | Clang command line / cross-compilation target | https://clang.llvm.org/docs/CrossCompilation.html | accessed 2026-12-21 via toolchain use; `-target arm64-apple-ios17.0` triple form vendor-reported |

## Apple public (vendor-reported supplements)

| # | source | URL | accessed |
| --- | --- | --- | --- |
| O1 | Writing ARM64 code for Apple platforms | https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms | 2026-12-21; x29 frame record / link register conventions vendor-reported |

## Owned fixtures and probes (observed evidence)

Probe commit `ff559be23e75f202a70e682ae14f358a9e11c5f4` (fixtures, probes, recorded outputs); document commit
`4dd8f23` (this inventory) in worktree `/home/runner/work/_temp/pocketgrid-city/work-research-2`.
Compiler: Ubuntu clang 18.1.3, target `arm64-apple-ios17.0`; host Linux x86_64, no Apple
SDK/device. Linker observation `/usr/lib/llvm-18/bin/ld64.lld` read-only.
Raw outputs `research/multi-function/recorded/` with sha256 in `recorded/digests.txt`;
canonical object sha256 `95c10153b671ce195a0ac15c844a497603fba1bf290dd11c0dd0d7337adca61e`.
Handoff to engineer-4 bead `pc-ocf.6`: exact compiler command
`clang -target arm64-apple-ios17.0 -O1 -c multi.c -o multi.o`, target `arm64-apple-ios17.0`,
object sha256 above, expected guest result 14 (zero-register start, `entry=b"_entry"`;
preloaded x0=19 gives 52).
