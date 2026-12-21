# Objective-C ABI and Mach-O executable loading inventory (research-2 spike pc-3tk.1)

Forward inventory for **PG-08** (Objective-C runtime and Swift ABI) and **PG-07**
(dynamic linker and lazy loading) per ROADMAP.md dependencies. No runtime source
changes: `runtime/` is used strictly read-only through the committed probes below.
Owned files live under `research/objc-macho/` as required by the bead scope.

Evidence rules applied (research/README.md): every inventory item carries a source
URL and access date; observed items name the owned-fixture probe, its command and
its recorded output; vendor-reported items name the public document; inferred items
say what was inferred from which observed/vendor facts; anything not established is
labeled **unverified** and, where a native measurement would settle it, a requested
native probe is named with its expected measurement (not its expected answer).

Labels used: `observed` (owned-fixture probe output recorded here), `vendor-reported`
(public Apple / clang / LLVM / Arm document or public open-source header), `inferred`
(combination of the two), `unverified`.

## Files

| path | content |
| --- | --- |
| `objc-abi.md` | Objective-C ABI inventory: message-send conventions, isa/metaclass basics, method list encoding |
| `macho-loading.md` | Mach-O executable loading requirements inventory: load commands, segment mapping, LC_MAIN, dyld chained fixups |
| `fixtures/` | owned sources (`answer.c`, `entry.c`, `greeter.m`) and compiled fixtures (`.o`, `bin/ans_ns`, `bin/ans_fc`) |
| `probes/build_fixtures.sh` | reproduces every fixture with the exact recorded commands |
| `probes/dump_records.py` | read-only dump of sections/relocations/symbols/text words via `runtime/macho_records.py` + `runtime/arm64_decode.py` |
| `probes/dump_exec_commands.py` | read-only dump of `mach_header_64` + load commands of linked executables (independent of `runtime/`, which accepts MH_OBJECT only) |
| `recorded/` | recorded probe outputs (`*.o.txt`, `ans_ns.txt`, `ans_fc.txt`, `build.txt`, `link_failures.txt`) and `digests.txt` sha256 of fixtures and outputs |

## Environment (all probes)

- host: Linux runnervmdxvd2 7.0.0-1020-azure #21~24.04.2 x86_64 (no Apple SDK, no macOS, no iOS device)
- clang: Ubuntu clang version 18.1.3 (1ubuntu1), target `x86_64-pc-linux-gnu`
- linker: `/usr/lib/llvm-18/bin/ld64.lld` via `clang -fuse-ld=lld` (LLVM 18); default `/usr/bin/ld` GNU ld
- python 3.12.3; gc CLI 1.5.3
- compile target everywhere: `arm64-apple-ios17.0`
- probe commit for fixtures/probes: `99af29e`; document commit `d91da25` (this directory's
  inventory files); cited per file

Re-verification (2026-12-21 re-dispatch): every probe above re-run on Linux
`ip-10-0-132-235 7.0.0-1018-aws #19~24.04.1 x86_64` with byte-exact match against
`recorded/` (`sha256sum -c` re-checked OK on fixtures and outputs; only clang's random
temp-object hash in `link_failures.txt` line 13 differs per run, noted above).

Raw result digests: `recorded/digests.txt` (sha256 of every recorded output and every fixture).

## Probe commands (reproducible)

```bash
bash research/objc-macho/probes/build_fixtures.sh; echo exit=$?   # -> recorded/build.txt byte-exact
python3 research/objc-macho/probes/dump_records.py research/objc-macho/fixtures/answer.o
python3 research/objc-macho/probes/dump_records.py research/objc-macho/fixtures/entry.o
python3 research/objc-macho/probes/dump_records.py research/objc-macho/fixtures/greeter.o
python3 research/objc-macho/probes/dump_exec_commands.py research/objc-macho/fixtures/bin/ans_ns
python3 research/objc-macho/probes/dump_exec_commands.py research/objc-macho/fixtures/bin/ans_fc
# failed default/iOS-SDK linking; recorded/link_failures.txt is the byte-exact
# capture of this block (run inside research/objc-macho/fixtures); clang names
# its temporary object with a random suffix, so the
# `>>> referenced by /tmp/entry-<random>.o:` line's hash differs per run; all
# other lines reproduce byte-exact (re-verified 2026-12-21 re-dispatch):
{
  echo '$ clang -target arm64-apple-ios17.0 entry.c -o /tmp/link_default'
  clang -target arm64-apple-ios17.0 entry.c -o /tmp/link_default 2>&1
  echo "exit=$?"
  echo
  echo '$ clang -target arm64-apple-ios17.0 -fuse-ld=lld entry.c -o /tmp/link_lld'
  clang -target arm64-apple-ios17.0 -fuse-ld=lld entry.c -o /tmp/link_lld 2>&1
  echo "exit=$?"
}

# read-only runtime validations on owned objects (recorded/object_execution_*.txt,
# recorded/runtime_reject_exec.txt):
python3 - <<'PY'
import sys, os
sys.path.insert(0, os.path.abspath('.'))
from runtime.object_execution import execute_object
print("returned", execute_object(open('research/objc-macho/fixtures/answer.o','rb').read(), entry=b"_answer"))
PY
python3 - <<'PY'
import sys, os
sys.path.insert(0, os.path.abspath('.'))
from runtime.object_execution import execute_object
try:
    execute_object(open('research/objc-macho/fixtures/entry.o','rb').read())
except Exception as e:
    print(type(e).__name__, e)
PY
python3 - <<'PY'
import sys, os
sys.path.insert(0, os.path.abspath('.'))
from runtime.macho_object import parse_object
try:
    parse_object(open('research/objc-macho/fixtures/bin/ans_ns','rb').read())
except Exception as e:
    print(type(e).__name__, e)
PY
```

`dump_records.py` imports `runtime.macho_records.extract` and `runtime.arm64_decode.decode`
exactly as committed; it never writes `runtime/`. `dump_exec_commands.py` parses
`MH_EXECUTE` images with its own bounded struct reads because `runtime/macho_object.parse_object`
rejects filetype != MH_OBJECT (observed: `unsupported: filetype is not MH_OBJECT`); that
rejection is itself recorded behavior of the existing runtime, not a change.
