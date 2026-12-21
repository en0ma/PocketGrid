# Mach-O executable loading requirements inventory (forward inventory for PG-07/PG-06; no implementation)

Scope from bead pc-3tk.1: LC_ load commands needed to load an executable (segment
mapping, entry point LC_MAIN, dyld chained fixups public overview) from public
sources, validated against owned fixtures compiled with
`clang -target arm64-apple-ios17.0` and parsed read-only with
`runtime/macho_records.py` / `runtime/arm64_decode.py` / `runtime/object_execution.py`.
Access date for all URLs: **2026-12-21**. Raw outputs: `recorded/*.txt`, digests
`recorded/digests.txt`; fixture/probe commit `99af29e`.

## D. File structure and loading process

**D1. Regions.** "A Mach-O file has the following regions of data: Header: Specifies
the target architecture... Load commands: Specify the logical structure of the file
and the layout of the file in virtual memory. Raw segment data: Contains raw data for
the segments defined in the load commands." `vendor-reported` — Apple, *Mach-O
Programming Topics, Introduction*,
https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/MachOTopics/0-Introduction/introduction.html
(Updated: 2009-02-04).

**D2. mach_header_64.** Fields magic cputype cpusubtype filetype ncmds sizeofcmds
flags reserved; magic 0xfeedfacf little-endian 64-bit (MH_MAGIC_64), cputype ARM64
0x0100000C. `vendor-reported` — LLVM public header
https://github.com/llvm/llvm-project/blob/main/llvm/include/llvm/BinaryFormat/MachO.h
(struct mach_header_64 lines ~582-591; accessed 2026-12-21, Apache-2.0 WITH LLVM-exceptions).
`observed` in owned linked fixture `bin/ans_ns` (recorded `recorded/ans_ns.txt`):
magic=0xfeedfacf cputype=0x100000c cpusubtype=0 filetype=2 (MH_EXECUTE) ncmds=13
sizeofcmds=696 flags=0x200085.

**D3. Header flags observed.** flags 0x200085 decomposes with public constants
MH_NOUNDEFS=0x1 MH_DYLDLINK=0x4 MH_TWOLEVEL=0x80 MH_PIE=0x200000 (LLVM MachO.h) into
NOUNDEFS|DYLDLINK|TWOLEVEL|PIE, matching `file(1)`: "Mach-O 64-bit arm64 executable,
flags:<NOUNDEFS|DYLDLINK|TWOLEVEL|PIE>". `observed` + `vendor-reported` constants.

**D4. Load command numbering.** Full LC_* list with values and struct types in LLVM
public MachO.def,
https://github.com/llvm/llvm-project/blob/main/llvm/include/llvm/BinaryFormat/MachO.def
(accessed 2026-12-21): LC_SEGMENT_64=0x19 segment_command_64; LC_UUID=0x1b uuid_command;
LC_LOAD_DYLINKER=0xe dylinker_command; LC_SYMTAB=0x2 symtab_command; LC_DYSYMTAB=0xb
dysymtab_command; LC_MAIN=0x80000028 entry_point_command; LC_BUILD_VERSION=0x32
build_version_command; LC_DYLD_INFO_ONLY=0x80000022 dyld_info_command;
LC_DYLD_CHAINED_FIXUPS=0x80000034 linkedit_data_command; LC_DYLD_EXPORTS_TRIE=0x80000033
linkedit_data_command; LC_ENCRYPTION_INFO_64=0x2c encryption_info_command_64;
LC_FUNCTION_STARTS=0x26 linkedit_data_command; LC_DATA_IN_CODE=0x29 linkedit_data_command;
LC_CODE_SIGNATURE=0x1d linkedit_data_command; LC_VERSION_MIN_IPHONEOS=0x25
version_min_command; LC_REQ_DYLD=0x80000000 is the required-by-dyld bit on the cmd field
("Flags for the cmd field", LLVM MachO.h line ~93). These values match the constants
already committed in `runtime/macho_object.py` (commit 583bbc6) — `observed` equivalence,
no runtime change made.

**D5. Loading process (kernel + dyld).** "The process of loading and linking a
program in OS X mainly involves two entities: the OS X kernel and the dynamic linker.
When you execute a program, the kernel creates a process for the program, and loads
the program and the dynamic linker shared library, usually /usr/lib/dyld, in the
program's address space. The kernel then executes code in the dynamic linker that
loads the libraries the program references." Launch goes through fork/execve.
`vendor-reported` — Apple, *Mach-O Programming Topics, Executing Mach-O Files*,
https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/MachOTopics/1-Articles/executing_files.html
(Updated: 2009-02-04). Two-level namespace: static linker records library+symbol for
imports; flat vs two-level search consequences described in same chapter.
`observed` note: our iOS-target nostdlib link records LC_LOAD_DYLINKER path `/lib/dyld`
(recorded `recorded/ans_ns.txt`), not `/usr/lib/dyld`; the macOS doc path is
`vendor-reported`, the iOS path difference is `observed` in this lld output and its
runtime meaning **unverified** without an Apple device.

**D6. Segment mapping.** segment_command_64 fields cmd cmdsize segname[16] vmaddr vmsize
fileoff filesize maxprot initprot nsects flags (LLVM MachO.h lines 612-624); sections
follow at 80 bytes each after the 72-byte command. `vendor-reported` struct.
`observed` `bin/ans_ns` (recorded `recorded/ans_ns.txt`): LC_SEGMENT_64 __PAGEZERO
vmaddr=0x0 vmsize=0x100000000 fileoff=0 filesize=0 nsects=0; __TEXT vmaddr=0x100000000
vmsize=0x8000 fileoff=0 filesize=0x8000 nsects=2; __LINKEDIT vmaddr=0x100008000
vmsize=0x78 fileoff=0x8000 filesize=0x78 nsects=0. `bin/ans_fc` same segments with
__LINKEDIT vmsize=0xa8 filesize=0xa8 (recorded `recorded/ans_fc.txt`). Segment-to-file
mapping (fileoff/filesize vs vmaddr/vmsize) is the mechanism D1 names; exact required
segment set for launch **unverified** without Apple runtime.

**D7. Entry point LC_MAIN.** entry_point_command {uint32 cmd; uint32 cmdsize; uint64
entryoff; uint64 stacksize;} (LLVM MachO.h lines 1014-1019). `observed` `bin/ans_ns`
and `bin/ans_fc`: LC_MAIN cmdsize=24 entryoff=0x4000 stacksize=0x0 (recorded both).
entryoff is a file offset of the entry point per the struct's use in lld output;
semantics `vendor-reported` struct only — the dyld contract for entryoff (file offset
into __TEXT) is **unverified** here. Requested native probe: launch an owned
`-nostdlib`-style executable on Apple iOS and record the register/PC state at the
entry point named by LC_MAIN (expected measurement: file-offset-to-vmaddr resolution,
not the register values).

**D8. Fixups observed: two schemes.** `bin/ans_ns` (default lld) carries
LC_DYLD_INFO_ONLY cmdsize=48 and no chained-fixups command; `bin/ans_fc` linked with
`-Wl,-fixup_chains` carries LC_DYLD_CHAINED_FIXUPS cmdsize=16 dataoff=0x8000
datasize=0x30 plus LC_DYLD_EXPORTS_TRIE cmdsize=16 dataoff=0x8030 datasize=0x30, and
no LC_DYLD_INFO_ONLY (recorded `recorded/ans_ns.txt`, `recorded/ans_fc.txt`;
build command in `probes/build_fixtures.sh`, output `recorded/build.txt`).
`observed`. Which scheme a real iOS 17 executable uses is **unverified** locally;
requested native probe: record LC_DYLD_INFO_ONLY vs LC_DYLD_CHAINED_FIXUPS presence
in an owned iOS 17 executable built by Xcode (expected measurement: command presence
and payload offsets, not fixup values).

**D9. Dyld chained fixups public overview.** Apple public open source header
`include/mach-o/fixup-chains.h` (APSL 2.0),
https://github.com/apple-oss-distributions/dyld/blob/main/include/mach-o/fixup-chains.h
(accessed 2026-12-21): `dyld_chained_fixups_header {fixups_version; starts_offset;
imports_offset; symbols_offset; imports_count; imports_format; symbols_format}` is
"the data pointed to by LC_DYLD_CHAINED_FIXUPS"; `dyld_chained_starts_in_image
{seg_count; seg_info_offset[]}` embedded in payload; `dyld_chained_starts_in_segment
{size; page_size (0x1000 or 0x4000); pointer_format DYLD_CHAINED_PTR_*; segment_offset;
max_valid_pointer; page_count; page_start[]}` "passed down to the kernel for page-in
linking"; pointer formats DYLD_CHAINED_PTR_ARM64E=1 stride8 unauth target vmaddr,
DYLD_CHAINED_PTR_64=2 target vmaddr, DYLD_CHAINED_PTR_64_OFFSET=6 target vm offset,
DYLD_CHAINED_PTR_ARM64E_USERLAND=9 "stride 8, unauth target is vm offset",
DYLD_CHAINED_PTR_ARM64E_USERLAND24=12 "stride 8, unauth target is vm offset, 24-bit
bind"; encoded pointer bitfields `dyld_chained_ptr_arm64e_rebase/bind/auth_*`,
`dyld_chained_ptr_64_rebase {target:36 high8:8 reserved:7 next:12 bind:1}` with "The
`bind` field (most significant bit) of the encoded fixup determines whether it is
dyld_chained_ptr_64_bind or dyld_chained_ptr_64_rebase"; imports
`dyld_chained_import {lib_ordinal:8 weak_import:1 name_offset:23}` etc. Same structs
mirrored in LLVM MachO.h ("Structs for dyld chained fixups. dyld_chained_fixups_header
is the data pointed to by LC_DYLD_CHAINED_FIXUPS load command", lines ~1128+).
`vendor-reported` (public open source + LLVM). Our fixtures only carry the load
command envelope (D8); payload parsing **unverified** locally. Requested native probe:
walk the chained-fixups payload of an owned iOS executable and record page_start /
pointer_format values (expected measurement: format id per segment, not fixup targets).

**D10. LC_BUILD_VERSION observed.** build_version_command {cmd cmdsize platform
minos sdk ntools} with "X.Y.Z is encoded in nibbles xxxx.yy.zz" (LLVM MachO.h lines
918-926); PLATFORM_IOS=2 (MachO.def PLATFORM(IOS, 2, ...) line 129).
`observed` `bin/ans_fc`: LC_BUILD_VERSION cmdsize=32 platform=2 minos=0x110000
sdk=0x110000 ntools=1 (recorded `recorded/ans_fc.txt`), consistent with
`-target arm64-apple-ios17.0`; nibble decoding of 0x110000 left raw here
(**unverified** interpretation).

**D11. Full command inventory of the owned nostdlib executable** (`recorded/ans_ns.txt`,
13 commands in order): LC_SEGMENT_64 x3 (__PAGEZERO, __TEXT nsects=2, __LINKEDIT),
LC_DYLD_INFO_ONLY, LC_SYMTAB, LC_DYSYMTAB, LC_ENCRYPTION_INFO_64 (cryptoff=0x4000
cryptsize=0x4000 cryptid=0 in ans_fc; `recorded/ans_fc.txt`), LC_LOAD_DYLINKER
(/lib/dyld), LC_UUID, LC_BUILD_VERSION, LC_MAIN entryoff=0x4000 stacksize=0,
LC_FUNCTION_STARTS dataoff=0x8030 datasize=0x8, LC_DATA_IN_CODE dataoff=0x8038
datasize=0x0; LC_ENCRYPTION_INFO_64 cryptoff=0x4000 cryptsize=0x4000 cryptid=0;
LC_DYLD_INFO_ONLY dataoff=0 datasize=0 (dyld_info payload fields not printed by the
probe). ans_fc equivalents: LC_FUNCTION_STARTS dataoff=0x8060 datasize=0x8,
LC_DATA_IN_CODE dataoff=0x8068 datasize=0x0 (`recorded/ans_fc.txt`).
Absent in both: LC_CODE_SIGNATURE, LC_VERSION_MIN_IPHONEOS, LC_RPATH,
LC_LOAD_DYLIB. `observed` for this linker configuration only; which commands the
kernel/dyld **require** to launch is **unverified** without Apple runtime — requested
native probe: record load-command rejection by launching owned executables with
individual commands removed on Apple iOS (expected measurement: which removals fail
to launch, per command).

**D12. Code signature.** LC_CODE_SIGNATURE=0x1d linkedit_data_command (MachO.def);
Apple *Code Signing Guide* Introduction describes signing benefits for macOS
(https://developer.apple.com/library/archive/documentation/Security/Conceptual/CodeSigningGuide/Introduction/Introduction.html,
Updated: 2016-09-13 per page meta; accessed 2026-12-21) but an iOS executable signing
requirement was not established from public docs fetched here — **unverified**;
requested native probe: codesign(1) an owned iOS executable and record LC_CODE_SIGNATURE
payload (expected measurement: command presence after signing, not signature values).

## E. Read-only validation of owned compiled objects against existing runtime

**E1.** `fixtures/answer.o` (`int answer(void){return 42;}`) parsed read-only:
`recorded/answer.o.txt` — __TEXT __text 8 bytes words `52800540 movz w0 #42` (rd=0
width=32 imm=42) and `d65f03c0 ret`; symbols `_answer` kind=15 section=1 value=0.
`runtime/object_execution.execute_object(..., entry=b"_answer")` returns **42**
read-only (`recorded/object_execution_answer.txt`): owned compiled ARM64 object
executes through the existing runtime milestone shape (movz/ret, host-call-free).
`observed`.

**E2.** `fixtures/entry.c` (`entry` tail-calls undefined `host_add(40,2)`):
`recorded/entry.o.txt` — __text reloc offset=16 external pcrel width=4 kind=2 symbol
`_host_add` undefined external kind=1 section=0; bl word `0x94000000` at offset 16
**unsupported** by the fail-closed `runtime/arm64_decode.decode`; prologue words
`a9bf7bfd`/`910003fd` also unsupported. `runtime/object_execution.execute_object`
on entry.o raises `ValueError: unsupported instruction` read-only
(`recorded/object_execution_entry.txt`). `observed` — reproduces the prior note's
"external BR26 relocation observed" (research/peach/observations.md) with recorded
command+output, and shows the existing decoder's coverage boundary fail-closed.

**E3.** `fixtures/greeter.m` ObjC object: see objc-abi.md A6/B5/C3; parse read-only
via `runtime/macho_records.extract` (`recorded/greeter.o.txt`), including
`__objc_selrefs`, `__objc_classlist`, `__objc_imageinfo` sections and the
`_objc_msgSend` external BR26 relocation. `observed`.

**E4.** `runtime/macho_object.parse_object` on MH_EXECUTE fixture rejects read-only:
`MachOHeaderError unsupported: filetype is not MH_OBJECT`
(`recorded/runtime_reject_exec.txt`) — existing runtime behavior recorded, unchanged.

**E5. Linking failures recorded** (`recorded/link_failures.txt`): default
`/usr/bin/ld` cannot link the iOS target ("unrecognised emulation mode: llvm");
`ld64.lld` without `-nostdlib` fails `library not found for -lSystem` plus undefined
main/host_add (no iOS SDK locally). With `-nostdlib -e _answer` linking succeeds
(D6-D11). `observed` — reproducible; full iOS linking needs an Apple SDK, which is
**unavailable** in this environment (not a credentials matter; SDK not present).
