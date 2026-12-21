#!/usr/bin/env python3
"""Read-only owned-fixture probe: dump mach_header_64 and load command names/fields.

Independent of runtime/ (which only accepts MH_OBJECT). Command names follow the
public LLVM MachO.def numbering (see research/objc-macho/macho-loading.md).
Usage: python3 research/objc-macho/probes/dump_exec_commands.py FILE
"""
import struct
import sys

LC_NAMES = {
    0x1: "LC_SEGMENT", 0x2: "LC_SYMTAB", 0xb: "LC_DYSYMTAB", 0xc: "LC_LOAD_DYLIB",
    0xe: "LC_LOAD_DYLINKER", 0x19: "LC_SEGMENT_64", 0x1b: "LC_UUID",
    0x1c: "LC_RPATH", 0x1d: "LC_CODE_SIGNATURE", 0x22: "LC_DYLD_INFO",
    0x80000022: "LC_DYLD_INFO_ONLY", 0x26: "LC_FUNCTION_STARTS",
    0x29: "LC_DATA_IN_CODE", 0x2a: "LC_SOURCE_VERSION", 0x2c: "LC_ENCRYPTION_INFO_64",
    0x32: "LC_BUILD_VERSION", 0x80000028: "LC_MAIN", 0x80000033: "LC_DYLD_EXPORTS_TRIE",
    0x80000034: "LC_DYLD_CHAINED_FIXUPS",
}


def main(path):
    data = open(path, "rb").read()
    magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, reserved = struct.unpack_from("<8I", data, 0)
    print("file: %s bytes=%d magic=0x%08x cputype=0x%x cpusubtype=0x%x filetype=%d ncmds=%d sizeofcmds=%d flags=0x%x" % (
        path, len(data), magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags))
    off = 32
    for i in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        name = LC_NAMES.get(cmd, "unknown(0x%x)" % cmd)
        extra = ""
        if cmd == 0x80000028:  # LC_MAIN entry_point_command
            entryoff, stacksize = struct.unpack_from("<QQ", data, off + 8)
            extra = " entryoff=0x%x stacksize=0x%x" % (entryoff, stacksize)
        if cmd == 0x19:  # LC_SEGMENT_64
            segname = data[off + 8:off + 24].rstrip(b"\x00").decode("ascii", "replace")
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from("<QQQQ", data, off + 24)
            nsects = struct.unpack_from("<I", data, off + 64)[0]
            extra = " segname=%s vmaddr=0x%x vmsize=0x%x fileoff=0x%x filesize=0x%x nsects=%d" % (
                segname, vmaddr, vmsize, fileoff, filesize, nsects)
        if cmd in (0x1d, 0x1e, 0x22, 0x80000022, 0x26, 0x29, 0x2b, 0x2e, 0x80000033, 0x80000034):
            dataoff, datalen = struct.unpack_from("<II", data, off + 8)
            extra = " dataoff=0x%x datalen=0x%x" % (dataoff, datalen)
        if cmd == 0x2c:
            cryptoff, cryptsize, cryptid = struct.unpack_from("<III", data, off + 8)
            extra = " cryptoff=0x%x cryptsize=0x%x cryptid=%d" % (cryptoff, cryptsize, cryptid)
        if cmd == 0x32:
            platform, minos, sdk, ntools = struct.unpack_from("<IIII", data, off + 8)
            extra = " platform=%d minos=0x%x sdk=0x%x ntools=%d" % (platform, minos, sdk, ntools)
        if cmd == 0xe:
            offstr = data[off + 16:off + cmdsize].split(b"\x00")[0]
            extra = " path=%s" % offstr.decode("ascii", "replace")
        print("  [%d] cmd=%s(0x%x) cmdsize=%d%s" % (i, name, cmd, cmdsize, extra))
        off += cmdsize


if __name__ == "__main__":
    main(sys.argv[1])
