#!/usr/bin/env python3
"""Read-only owned-fixture probe: dump sections, relocations, symbols and text words.

Uses existing runtime/macho_records.py and runtime/arm64_decode.py exactly as
committed; no runtime source is modified. Usage:
    python3 research/objc-macho/probes/dump_records.py FILE.o
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from runtime.macho_records import extract
from runtime.arm64_decode import decode


def main(path):
    data = open(path, "rb").read()
    sections, symbols = extract(data)
    print("file: %s" % path)
    print("bytes: %d" % len(data))
    for s in sections:
        print("section seg=%s name=%s addr=0x%x size=%d relocs=%d" % (
            s.segment.decode("ascii", "replace"), s.name.decode("ascii", "replace"),
            s.address, len(s.data), len(s.relocations)))
        for r in s.relocations:
            target = ""
            if r.external:
                target = symbols[r.symbol].name.decode("ascii", "replace")
            print("  reloc offset=%d symbol=%d(%s) pcrel=%s width=%d external=%s kind=%d" % (
                r.offset, r.symbol, target, r.pcrel, r.width, r.external, r.kind))
        if s.name == b"__text" and s.segment == b"__TEXT":
            words = [int.from_bytes(s.data[i:i + 4], "little") for i in range(0, len(s.data), 4)]
            for i, w in enumerate(words):
                try:
                    ins = decode(w)
                    detail = "op=%s rd=%d width=%d imm=%d" % (ins.op, ins.rd, ins.width, ins.immediate)
                except ValueError as exc:
                    detail = "unsupported(%s)" % exc
                print("  word off=%d 0x%08x %s" % (i * 4, w, detail))
        if len(s.data) <= 64:
            print("  data %s" % s.data.hex())
    print("symbols: %d" % len(symbols))
    for sy in symbols:
        print("sym name=%s kind=%d section=%d value=0x%x" % (
            sy.name.decode("ascii", "replace"), sy.kind, sy.section, sy.value))


if __name__ == "__main__":
    main(sys.argv[1])
