#!/usr/bin/env python3
"""Read-only owned-fixture probe: dump sections, relocations, symbols, text words.

Uses existing runtime/macho_records.py, runtime/arm64_decode.py and
runtime/macho_object.py exactly as committed; no runtime source is modified.
Relocation kind names follow the public LLVM MachO.h ARM64_RELOC_* enum
(cited in ../CITATIONS.md). Usage:
    python3 research/multi-function/probes/dump_multi.py FILE.o
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from runtime.macho_records import extract
from runtime.arm64_decode import decode
from runtime.macho_object import parse_object

KIND_NAMES = {0: "ARM64_RELOC_UNSIGNED", 1: "ARM64_RELOC_SUBTRACTOR",
              2: "ARM64_RELOC_BRANCH26", 3: "ARM64_RELOC_PAGE21",
              4: "ARM64_RELOC_PAGEOFF12", 5: "ARM64_RELOC_GOT_LOAD_PAGE21",
              6: "ARM64_RELOC_GOT_LOAD_PAGEOFF12", 7: "ARM64_RELOC_POINTER_TO_GOT",
              8: "ARM64_RELOC_TLVP_LOAD_PAGE21", 9: "ARM64_RELOC_TLVP_LOAD_PAGEOFF12",
              10: "ARM64_RELOC_ADDEND", 11: "ARM64_RELOC_AUTHENTICATED_POINTER"}


def main(path):
    data = open(path, "rb").read()
    obj = parse_object(data)
    print("file: %s" % path)
    print("bytes: %d" % len(data))
    print("magic=0x%08x cputype=0x%x cpusubtype=0x%x filetype=%d ncmds=%d sizeofcmds=%d flags=0x%x" % (
        obj.magic, obj.cputype, obj.cpusubtype, obj.filetype, obj.ncmds, obj.sizeofcmds, obj.flags))
    for c in obj.commands:
        extra = ""
        if c.fields:
            extra = " fields=" + ",".join("%s=%s" % kv for kv in sorted(c.fields.items()))
        print("cmd %s cmdsize=%d%s" % (c.name, c.cmdsize, extra))
    sections, symbols = extract(data)
    for s in sections:
        print("section seg=%s name=%s addr=0x%x size=%d relocs=%d" % (
            s.segment.decode("ascii", "replace"), s.name.decode("ascii", "replace"),
            s.address, len(s.data), len(s.relocations)))
        for r in s.relocations:
            target = ""
            if r.external and r.symbol < len(symbols):
                target = symbols[r.symbol].name.decode("ascii", "replace")
            print("  reloc offset=%d symbol=%d(%s) pcrel=%s width=%d external=%s kind=%d(%s)" % (
                r.offset, r.symbol, target, r.pcrel, r.width, r.external, r.kind,
                KIND_NAMES.get(r.kind, "?")))
        if s.name == b"__text" and s.segment == b"__TEXT":
            words = [int.from_bytes(s.data[i:i + 4], "little") for i in range(0, len(s.data), 4)]
            for i, w in enumerate(words):
                try:
                    ins = decode(w)
                    detail = "op=%s rd=%d width=%d imm=%d" % (ins.op, ins.rd, ins.width, ins.immediate)
                except ValueError as exc:
                    detail = "unsupported(%s)" % exc
                print("  word off=%d 0x%08x %s" % (i * 4, w, detail))
            print("  text %s" % s.data.hex())
    print("symbols: %d" % len(symbols))
    for sy in symbols:
        print("sym name=%s kind=0x%x section=%d value=0x%x" % (
            sy.name.decode("ascii", "replace"), sy.kind, sy.section, sy.value))


if __name__ == "__main__":
    main(sys.argv[1])
