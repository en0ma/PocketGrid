# Compiler-generated multi-function Mach-O fixture inventory (research-2, bead pc-ocf.2)

Owned fixture inventory for the **PG-06b compiler-backed ARM64 function execution swarm**
(epic bead `pc-ocf`): an owned, compiler-generated, multi-function ARM64 Mach-O object
(`MH_OBJECT`) and the exact relocations and instructions it requires. No runtime source
changes: `runtime/` is used strictly read-only through the committed probes below.
Owned files live under `research/multi-function/` only, as required by the bead scope.
The acceptance e2e fixture itself belongs to engineer-4 (bead `pc-ocf.6`,
`fixtures/multi-function/` + factory e2e test) and is **not** duplicated here; this
directory hands over the recorded compiler command, object hash and expected result.

Evidence rules applied (research/README.md): every item carries a source URL and access
date; observed items name the owned-fixture probe, its command and its recorded output;
vendor-reported items name the public document; inferred items say what was inferred from
which observed/vendor facts; anything not established is labeled **unverified** and, where
a native measurement would settle it, a requested native probe is named with its expected
measurement (not its expected answer).

Labels: `observed` (owned-fixture probe output recorded here), `vendor-reported` (public
Arm / LLVM / clang document), `inferred` (combination), `unverified`.

## Canonical fixture provenance (handoff to engineer-4)

| item | value |
| --- | --- |
| source | `fixtures/multi.c` (sha256 `fabbb294fd01618375ad67b63ff70df0597212c67173b982d6c974589efa3a6e`) |
| exact compiler command | `clang -target arm64-apple-ios17.0 -O1 -c multi.c -o multi.o` |
| target architecture | `arm64-apple-ios17.0` (Mach-O cputype `ARM64` 0x0100000C, cpusubtype ALL, LC_BUILD_VERSION platform ios minos 17.0) |
| object | `fixtures/multi.o`, 608 bytes, **sha256 `95c10153b671ce195a0ac15c844a497603fba1bf290dd11c0dd0d7337adca61e`** |
| source semantics | `helper(a) = a + 7`; `entry(a) = helper(a) * 2 = (a + 7) * 2` |
| entry symbol | `_entry`, n_type `0x0f` (N_EXT\|N_SECT), section 1 (`__TEXT.__text`), value `0x8` |
| **expected guest result** | start registers zero, `entry=b"_entry"`: **14** in `x0` at RET of `_entry` (entry(0) = (0+7)*2). Preloading `x0=19` at entry start gives **52** (entry(19) = (19+7)*2 = 52); helper alone with `x0=19` returns **26**. Formula: `x0_out = (x0_in + 7) * 2`. |
| clang | Ubuntu clang version 18.1.3 (1ubuntu1), target `x86_64-pc-linux-gnu` host, cross-compile only |

The `__attribute__((noinline))` on `helper` exists because at `-O1` clang otherwise inlines
`helper` into `entry` and the object contains **no** internal call: `observed` (epic probe
source one-liner below, recompiled here, sha256 `91b65c37...`, `recorded/runtime_reject.txt`
fails at `lsl` before any pair/addressing form). With `noinline` the object keeps a genuine
`bl _helper` and the swarm's minimum feature set (STP/LDP register-pair, pre-/post-indexed
stack addressing, x30 link-register semantics). `-O2` and `-Os` produce byte-identical
objects (`observed`, same sha256 `95c10153...`).

## Files

| path | content |
| --- | --- |
| `fixtures/multi.c` | owned source (canonical) |
| `fixtures/multi.o` | canonical compiled object copy (sha256 above) |
| `probes/build_fixtures.sh` | reproduces the canonical object with the exact recorded command |
| `probes/dump_multi.py` | read-only dump of header/load commands/sections/relocations/symbols/text words via `runtime/macho_records.py`, `runtime/arm64_decode.py`, `runtime/macho_object.py` exactly as committed; ARM64 relocation kind names from the public LLVM `MachO.h` enum |
| `recorded/` | recorded probe outputs and `digests.txt` sha256 of every output and fixture |

## Environment (all probes)

- host: Linux runner x86_64 (no Apple SDK, no macOS, no iOS device)
- clang: Ubuntu clang version 18.1.3 (1ubuntu1); linker `/usr/lib/llvm-18/bin/ld64.lld` (LLVM 18) used read-only for the BR26 application observation
- python 3.12.3; gc CLI 1.5.3
- compile target everywhere: `arm64-apple-ios17.0`
- probe commit for fixtures/probes: see CITATIONS.md handoff block

## Probe commands (reproducible)

```bash
bash research/multi-function/probes/build_fixtures.sh; echo exit=$?   # -> recorded/build.txt
python3 research/multi-function/probes/dump_multi.py research/multi-function/fixtures/multi.o   # -> recorded/multi.o.txt
/usr/lib/llvm-18/bin/llvm-objdump --macho --disassemble --reloc research/multi-function/fixtures/multi.o   # -> recorded/disasm.txt
/usr/lib/llvm-18/bin/llvm-objdump --macho --private-headers research/multi-function/fixtures/multi.o   # -> recorded/headers.txt
/usr/lib/llvm-18/bin/llvm-nm research/multi-function/fixtures/multi.o   # -> recorded/disasm.txt (tail)
# BR26 application observed through the vendor linker (recorded/linked_bl.txt):
#   cp fixtures/multi.c /tmp/opencode/r2-multi/ ; cd /tmp/opencode/r2-multi
#   clang -target arm64-apple-ios17.0 -O1 -c multi.c -o multi_link.o
#   /usr/lib/llvm-18/bin/ld64.lld -arch arm64 -platform_version ios 17.0 0 -e _entry -o linked multi_link.o
#   /usr/lib/llvm-18/bin/llvm-objdump --macho --disassemble linked
# current committed runtime rejections, read-only (recorded/runtime_reject.txt);
# the capture block itself is reproduced verbatim inside that file:
python3 - <<'PY'
import sys, os
sys.path.insert(0, os.path.abspath('.'))
from runtime.object_execution import execute_object
for path in ("research/multi-function/fixtures/multi.o",
             "/tmp/opencode/r2-multi/multi_O0.o",
             "/tmp/opencode/r2-multi/epic_O1.o"):
    try:
        print(path, "-> returned", execute_object(open(path, "rb").read()))
    except Exception as e:
        print(path, "->", type(e).__name__, e)
PY
```

`recorded/runtime_reject.txt` is the verbatim capture of the same labeled loop over three
objects (canonical, `-O0` variant, epic-probe inlined `-O1` object; the two
`/tmp/opencode/r2-multi` variants are rebuilt by the commands in the variant table).

Raw result digests: `recorded/digests.txt` (sha256 of every recorded output and fixture).

## Required relocations (canonical object)

`observed` from `recorded/multi.o.txt` / `recorded/disasm.txt`; kind names
`vendor-reported` LLVM MachO.h `ARM64_RELOC_*`.

| section | r_offset (section-relative) | symbol | pcrel | width | external | kind | meaning |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `__TEXT.__text` | 16 (`bl` at text+0x10) | index 3 `_helper` | yes | 4 | yes | 2 `ARM64_RELOC_BRANCH26` | "A B/BL instruction with 26-bit displacement" (vendor-reported) |
| `__LD.__compact_unwind` | 0 | index 1 (non-external `r_symbolnum=1`, section ordinal 1 `__TEXT.__text`) | no | 8 | no | 0 `ARM64_RELOC_UNSIGNED` | unwind pointer to function start |
| `__LD.__compact_unwind` | 32 | index 1 (same) | no | 8 | no | 0 `ARM64_RELOC_UNSIGNED` | unwind pointer |

Required handling, `observed` + `inferred`:

- **BR26 at `bl`**: the object word is `0x94000000` (imm26 = 0) and the relocation must
  patch it. Linker observation (`observed`, `recorded/linked_bl.txt`): linked image places
  `__text` at `0x100004000`, `bl` guest address `0x100004010`, `_helper` guest address
  `0x100004000`; linker word `0x97fffffc` bytes `fc ff ff 97`; `imm26 = (target - insn) / 4`
  sign-extended 26 bits = -4 here, i.e. `insn_addr + imm26*4 == target`. For the object
  (section address 0): insn guest address `0 + 16 = 16`, target `_helper` guest address
  `section.__text.address + _helper.value = 0`, required imm26 = -4 → same word `0x97fffffc`
  (`inferred` from the linker observation; the object itself keeps imm26 = 0 with the reloc).
- **non-external UNSIGNED compact-unwind relocs** reference section ordinal 1 with
  `r_symbolnum` semantics `vendor-reported` (MachO.h: r_symbolnum when r_extern is 0 is a
  section index or `R_ABS = 0`); the bounded runtime only gates `__text` relocations today
  (`observed` code read-only; `recorded/runtime_reject.txt` shows the `__text` BR26 gate
  firing first), so these must at least validate bounds (`runtime/macho_records.extract`
  already bounds-checks every relocation record, `observed`).

## Required instructions (canonical object, `__TEXT.__text`, 32 bytes)

`observed` from `recorded/disasm.txt`; A64 semantics `vendor-reported` Arm DDI 0487 page
paths (fetch denied from this environment, see CITATIONS.md).

| text offset | word (LE bytes) | mnemonic (llvm-objdump) | function | requirement for bounded execution |
| --- | --- | --- | --- | --- |
| 0x00 | `00 1c 00 91` | `add x0, x0, #0x7` | `_helper` | ADD immediate (12-bit, no shift) |
| 0x04 | `c0 03 5f d6` | `ret` | `_helper` | RET validates/uses absolute guest x30 = BL return address `0x14` |
| 0x08 | `fd 7b bf a9` | `stp x29, x30, [sp, #-0x10]!` | `_entry` prologue | STP register-pair **pre-indexed** stack store |
| 0x0c | `fd 03 00 91` | `mov x29, sp` | `_entry` | ADD immediate encoding (`add x29, sp, #0`) |
| 0x10 | `00 00 00 94` | `bl _helper` | `_entry` call | BL + BR26 relocation (above); **BL saves absolute guest return address `0x14` into x30** (open finding, epic `pc-ocf`) |
| 0x14 | `00 f8 7f d3` | `lsl x0, x0, #1` | `_entry` | LSL immediate |
| 0x18 | `fd 7b c1 a8` | `ldp x29, x30, [sp], #0x10` | `_entry` epilogue | LDP register-pair **post-indexed** stack load (restores saved x29/x30 before final RET) |
| 0x1c | `c0 03 5f d6` | `ret` | `_entry` | RET uses restored x30 (entry's caller return address) |

x30 facts on this fixture (`observed` layout + `vendor-reported` BL/RET semantics,
outermost-RET treatment `unverified` pending the engine candidate):

- `bl` at guest `0x10` must save absolute guest return address `0x14` into x30; `_helper`'s
  RET at `0x04` must validate/use that absolute address to continue at `0x14` (mission
  finding: "BL saves an absolute guest return address and RET validates/uses that absolute
  address").
- `_entry` prologue `stp x29, x30, [sp, #-0x10]!` saves the **incoming** x29/x30 (caller's
  frame/return address) before `bl` overwrites x30; epilogue `ldp x29, x30, [sp], #0x10`
  restores them before `_entry`'s final RET.
- Laboratory start with zero registers: incoming x30 of `_entry` is 0, so the restored x30 at
  the final RET is 0 — how the bounded engine treats the outermost RET (guest result return
  vs fail-closed validation of absolute address 0 outside text) is **unverified**; the
  expected guest result above assumes the outermost RET returns `x0` as the guest result.
- `_helper` is a leaf: it never touches x30 except RET.

## Symbols and load commands (canonical object)

`observed` `recorded/multi.o.txt`, `recorded/headers.txt`; nlist masks `vendor-reported`
LLVM MachO.h (`N_TYPE = 0x0e`, `N_EXT = 0x01`, `N_SECT = 0x0e`).

- mach header: `MH_MAGIC_64` 0xfeedfacf, cputype ARM64 0x0100000c, cpusubtype ALL 0,
  filetype `MH_OBJECT` 1, ncmds 4, sizeofcmds 360, flags 0x2000
  (`MH_SUBSECTIONS_VIA_SYMBOLS`).
- load commands: `LC_SEGMENT_64` (segname empty, vmaddr 0, vmsize 96, nsects 2),
  `LC_BUILD_VERSION` (platform ios 2, minos 17.0, ntools 0), `LC_SYMTAB` (symoff 512,
  nsyms 4, stroff 576, strsize 32), `LC_DYSYMTAB` (ilocalsym 0 nlocalsym 2 iextdefsym 2
  nextdefsym 2 iundefsym 4 nundefsym 0).
- sections: `__TEXT.__text` addr 0x0 size 0x20 offset 392 align 4 reloff 488 nreloc 1
  S_REGULAR PURE_INSTRUCTIONS\|SOME_INSTRUCTIONS; `__LD.__compact_unwind` addr 0x20 size 0x40
  offset 424 align 8 reloff 496 nreloc 2 S_REGULAR DEBUG.
- symbols: `ltmp0` kind 0x0e section 1 value 0x0; `ltmp1` kind 0x0e section 2 value 0x20;
  `_entry` kind 0x0f section 1 value 0x8; `_helper` kind 0x0f section 1 value 0x0.
  `runtime.macho_object.parse_object` accepts the image (`observed`, dump probe prints the
  header); entry matching `kind & 0x0e == 0x0e` selects `_entry`/`_helper` both — the
  engine must disambiguate by name `_entry` (`observed` current engine code read-only).

## Observed variants (not the acceptance fixture)

| variant | command | sha256 | note (`observed`) |
| --- | --- | --- | --- |
| `-O0` | `clang -target arm64-apple-ios17.0 -O0 -c multi.c -o multi_O0.o` | `27946fab0d48866bdd526da4efd62fa7b6c992cc62b900c6426e2c76b405c361` | BL BR26 to `_helper` present, but stack pair is plain-offset `stp x29,x30,[sp,#0x10]` / `ldp ... [sp,#0x10]` with separate `sub/add sp` — no pre-/post-indexed pair forms |
| `-O2`, `-Os` | `clang -target arm64-apple-ios17.0 -O2 -c multi.c -o multi_O2.o` (same for `-Os`) | `95c10153...` byte-identical to canonical `-O1` | canonical-equivalent |
| epic probe source one-liner `long helper(long a){return a+7;} long entry(long a){long r=helper(a); return r*2;}` at `-O1` | `clang -target arm64-apple-ios17.0 -O1 -c epic_probe.c -o epic_O1.o` | `91b65c374b489c8a827f6e094dc91e8e9292088f845576dbb568290adfe320c3` | clang inlines `helper` into `entry`; no internal call, no pair forms; current runtime fails at decode `lsl x8, x0, #1` `__text+0x8` (coordinator bead `pc-ocf` epic baseline) before any pair/addressing form |

`recorded/runtime_reject.txt` captures the current committed runtime rejecting all three
(read-only probes): canonical and `-O0` at the `__text` BR26 relocation gate
(`ValueError unapproved host symbol`, symbol `_helper` is not `_host_add`), epic inlined
object at decode (`ValueError unsupported instruction`).
