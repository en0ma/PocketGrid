"""Bounded little-endian ARM64 Mach-O 64-bit MH_OBJECT header parsing laboratory."""
from dataclasses import dataclass, field

MH_MAGIC_64 = 0xFEEDFACF
MH_CIGAM_64 = 0xCFFAEDFE
MH_MAGIC = 0xFEEDFACE
MH_CIGAM = 0xCEFAEDFE
CPU_TYPE_ARM64 = 0x0100000C
CPU_SUBTYPE_ARM64_ALL = 0
CPU_SUBTYPE_ARM64_V8 = 1
CPU_SUBTYPE_ARM64E = 2
MH_OBJECT = 1
MH_EXECUTE = 2
MH_DYLIB = 6
MH_BUNDLE = 8
MH_DYLINKER = 7
MH_DSYM = 10
HEADER_SIZE = 32
LOAD_COMMAND_SIZE = 8
LC_REQ_DYLD = 0x80000000

LC_SEGMENT = 0x1
LC_SYMTAB = 0x2
LC_SYMSEG = 0x3
LC_THREAD = 0x4
LC_UNIXTHREAD = 0x5
LC_LOADFVMLIB = 0x6
LC_IDFVMLIB = 0x7
LC_IDENT = 0x8
LC_FVMFILE = 0x9
LC_PREPAGE = 0xA
LC_DYSYMTAB = 0xB
LC_LOAD_DYLIB = 0xC
LC_ID_DYLIB = 0xD
LC_LOAD_DYLINKER = 0xE
LC_ID_DYLINKER = 0xF
LC_PREBOUND_DYLIB = 0x10
LC_ROUTINES = 0x11
LC_SUB_FRAMEWORK = 0x12
LC_SUB_UMBRELLA = 0x13
LC_SUB_CLIENT = 0x14
LC_SUB_LIBRARY = 0x15
LC_TWOLEVEL_HINTS = 0x16
LC_PREBIND_CKSUM = 0x17
LC_LOAD_WEAK_DYLIB = 0x18 | LC_REQ_DYLD
LC_SEGMENT_64 = 0x19
LC_ROUTINES_64 = 0x1A
LC_UUID = 0x1B
LC_RPATH = 0x1C | LC_REQ_DYLD
LC_CODE_SIGNATURE = 0x1D
LC_SEGMENT_SPLIT_INFO = 0x1E
LC_REEXPORT_DYLIB = 0x1F | LC_REQ_DYLD
LC_LAZY_LOAD_DYLIB = 0x20 | LC_REQ_DYLD
LC_ENCRYPTION_INFO = 0x21
LC_DYLD_INFO = 0x22
LC_DYLD_INFO_ONLY = 0x22 | LC_REQ_DYLD
LC_LOAD_UPWARD_DYLIB = 0x23 | LC_REQ_DYLD
LC_VERSION_MIN_MACOSX = 0x24
LC_VERSION_MIN_IPHONEOS = 0x25
LC_FUNCTION_STARTS = 0x26
LC_DYLD_ENVIRONMENT = 0x27
LC_MAIN = 0x28 | LC_REQ_DYLD
LC_DATA_IN_CODE = 0x29
LC_SOURCE_VERSION = 0x2A
LC_DYLIB_CODE_SIGN_DRS = 0x2B
LC_ENCRYPTION_INFO_64 = 0x2C
LC_LINKER_OPTION = 0x2D
LC_LINKER_OPTIMIZATION_HINT = 0x2E
LC_VERSION_MIN_TVOS = 0x2F
LC_VERSION_MIN_WATCHOS = 0x30
LC_NOTE = 0x31
LC_BUILD_VERSION = 0x32
LC_DYLD_EXPORTS_TRIE = 0x33 | LC_REQ_DYLD
LC_DYLD_CHAINED_FIXUPS = 0x34 | LC_REQ_DYLD
LC_FILESET_ENTRY = 0x35 | LC_REQ_DYLD

COMMAND_NAMES = {
    LC_SEGMENT: "LC_SEGMENT",
    LC_SYMTAB: "LC_SYMTAB",
    LC_SYMSEG: "LC_SYMSEG",
    LC_THREAD: "LC_THREAD",
    LC_UNIXTHREAD: "LC_UNIXTHREAD",
    LC_LOADFVMLIB: "LC_LOADFVMLIB",
    LC_IDFVMLIB: "LC_IDFVMLIB",
    LC_IDENT: "LC_IDENT",
    LC_FVMFILE: "LC_FVMFILE",
    LC_PREPAGE: "LC_PREPAGE",
    LC_DYSYMTAB: "LC_DYSYMTAB",
    LC_LOAD_DYLIB: "LC_LOAD_DYLIB",
    LC_ID_DYLIB: "LC_ID_DYLIB",
    LC_LOAD_DYLINKER: "LC_LOAD_DYLINKER",
    LC_ID_DYLINKER: "LC_ID_DYLINKER",
    LC_PREBOUND_DYLIB: "LC_PREBOUND_DYLIB",
    LC_ROUTINES: "LC_ROUTINES",
    LC_SUB_FRAMEWORK: "LC_SUB_FRAMEWORK",
    LC_SUB_UMBRELLA: "LC_SUB_UMBRELLA",
    LC_SUB_CLIENT: "LC_SUB_CLIENT",
    LC_SUB_LIBRARY: "LC_SUB_LIBRARY",
    LC_TWOLEVEL_HINTS: "LC_TWOLEVEL_HINTS",
    LC_PREBIND_CKSUM: "LC_PREBIND_CKSUM",
    LC_LOAD_WEAK_DYLIB: "LC_LOAD_WEAK_DYLIB",
    LC_SEGMENT_64: "LC_SEGMENT_64",
    LC_ROUTINES_64: "LC_ROUTINES_64",
    LC_UUID: "LC_UUID",
    LC_RPATH: "LC_RPATH",
    LC_CODE_SIGNATURE: "LC_CODE_SIGNATURE",
    LC_SEGMENT_SPLIT_INFO: "LC_SEGMENT_SPLIT_INFO",
    LC_REEXPORT_DYLIB: "LC_REEXPORT_DYLIB",
    LC_LAZY_LOAD_DYLIB: "LC_LAZY_LOAD_DYLIB",
    LC_ENCRYPTION_INFO: "LC_ENCRYPTION_INFO",
    LC_DYLD_INFO: "LC_DYLD_INFO",
    LC_DYLD_INFO_ONLY: "LC_DYLD_INFO_ONLY",
    LC_LOAD_UPWARD_DYLIB: "LC_LOAD_UPWARD_DYLIB",
    LC_VERSION_MIN_MACOSX: "LC_VERSION_MIN_MACOSX",
    LC_VERSION_MIN_IPHONEOS: "LC_VERSION_MIN_IPHONEOS",
    LC_FUNCTION_STARTS: "LC_FUNCTION_STARTS",
    LC_DYLD_ENVIRONMENT: "LC_DYLD_ENVIRONMENT",
    LC_MAIN: "LC_MAIN",
    LC_DATA_IN_CODE: "LC_DATA_IN_CODE",
    LC_SOURCE_VERSION: "LC_SOURCE_VERSION",
    LC_DYLIB_CODE_SIGN_DRS: "LC_DYLIB_CODE_SIGN_DRS",
    LC_ENCRYPTION_INFO_64: "LC_ENCRYPTION_INFO_64",
    LC_LINKER_OPTION: "LC_LINKER_OPTION",
    LC_LINKER_OPTIMIZATION_HINT: "LC_LINKER_OPTIMIZATION_HINT",
    LC_VERSION_MIN_TVOS: "LC_VERSION_MIN_TVOS",
    LC_VERSION_MIN_WATCHOS: "LC_VERSION_MIN_WATCHOS",
    LC_NOTE: "LC_NOTE",
    LC_BUILD_VERSION: "LC_BUILD_VERSION",
    LC_DYLD_EXPORTS_TRIE: "LC_DYLD_EXPORTS_TRIE",
    LC_DYLD_CHAINED_FIXUPS: "LC_DYLD_CHAINED_FIXUPS",
    LC_FILESET_ENTRY: "LC_FILESET_ENTRY",
}


class MachOHeaderError(ValueError):
    """Raised when an object cannot be parsed; kind is truncated, malformed or unsupported."""

    def __init__(self, kind, message):
        super().__init__(kind + ": " + message)
        self.kind = kind


def _fail(kind, message):
    raise MachOHeaderError(kind, message)


def _u32(data, offset):
    return int.from_bytes(data[offset:offset + 4], "little")


def _i32(data, offset):
    value = int.from_bytes(data[offset:offset + 4], "little")
    return value - (1 << 32) if value >= (1 << 31) else value


@dataclass(frozen=True)
class LoadCommand:
    cmd: int
    cmdsize: int
    name: str
    data: bytes
    fields: dict = field(default_factory=dict)


@dataclass(frozen=True)
class MachObject:
    magic: int
    cputype: int
    cpusubtype: int
    filetype: int
    ncmds: int
    sizeofcmds: int
    flags: int
    reserved: int
    size: int
    commands: tuple


def _check_command_body(command, minimum, exact):
    cmdsize = command.cmdsize
    if cmdsize < minimum:
        _fail("malformed", command.name + " command smaller than its structure")
    if exact and cmdsize != minimum:
        _fail("malformed", command.name + " command size does not match its structure")
    return cmdsize


def _parse_uuid(command, filesize):
    _check_command_body(command, 24, True)
    command.fields["uuid"] = bytes(command.data[8:24])


def _parse_symtab(command, filesize):
    _check_command_body(command, 24, True)
    symoff = _u32(command.data, 8)
    stroff = _u32(command.data, 16)
    strsize = _u32(command.data, 20)
    if symoff > filesize or 16 * _u32(command.data, 12) > filesize - symoff:
        _fail("malformed", "LC_SYMTAB symbol table outside file")
    if stroff > filesize or strsize > filesize - stroff:
        _fail("malformed", "LC_SYMTAB string table outside file")
    command.fields.update(symoff=symoff, nsyms=_u32(command.data, 12), stroff=stroff, strsize=strsize)


def _parse_segment_64(command, filesize):
    if command.cmdsize < 72:
        _fail("malformed", "LC_SEGMENT_64 command smaller than its structure")
    nsects = _u32(command.data, 64)
    needed = 72 + 80 * nsects
    if command.cmdsize != needed:
        _fail("malformed", "LC_SEGMENT_64 command size does not cover its sections")
    fileoff = int.from_bytes(command.data[40:48], "little")
    length = int.from_bytes(command.data[48:56], "little")
    if fileoff > filesize or length > filesize - fileoff:
        _fail("malformed", "LC_SEGMENT_64 file range outside file")
    command.fields.update(
        segname=bytes(command.data[8:24]).rstrip(b"\x00").decode("ascii", "replace"),
        vmaddr=_u32(command.data, 24) | (_u32(command.data, 28) << 32),
        vmsize=_u32(command.data, 32) | (_u32(command.data, 36) << 32),
        fileoff=_u32(command.data, 40) | (_u32(command.data, 44) << 32),
        filesize=_u32(command.data, 48) | (_u32(command.data, 52) << 32),
        nsects=nsects,
    )


def _parse_build_version(command, filesize):
    if command.cmdsize < 24:
        _fail("malformed", "LC_BUILD_VERSION command smaller than its structure")
    ntools = _u32(command.data, 20)
    if command.cmdsize != 24 + 8 * ntools:
        _fail("malformed", "LC_BUILD_VERSION command size does not cover its tools")
    command.fields.update(platform=_u32(command.data, 8), ntools=ntools)


def _parse_source_version(command, filesize):
    _check_command_body(command, 16, True)
    command.fields["version"] = command.data[8:16]


def _parse_version_min(command, filesize):
    _check_command_body(command, 16, True)
    command.fields.update(version=_u32(command.data, 8), sdk=_u32(command.data, 12))


def _parse_main(command, filesize):
    _check_command_body(command, 24, True)
    command.fields.update(
        entryoff=_u32(command.data, 8) | (_u32(command.data, 12) << 32),
        stacksize=_u32(command.data, 16) | (_u32(command.data, 20) << 32),
    )


DEEP_PARSERS = {
    LC_UUID: _parse_uuid,
    LC_SYMTAB: _parse_symtab,
    LC_SEGMENT_64: _parse_segment_64,
    LC_BUILD_VERSION: _parse_build_version,
    LC_SOURCE_VERSION: _parse_source_version,
    LC_VERSION_MIN_MACOSX: _parse_version_min,
    LC_VERSION_MIN_IPHONEOS: _parse_version_min,
    LC_VERSION_MIN_TVOS: _parse_version_min,
    LC_VERSION_MIN_WATCHOS: _parse_version_min,
    LC_MAIN: _parse_main,
}


def parse_object(data):
    """Parse a little-endian ARM64 Mach-O 64-bit MH_OBJECT file image.

    Only header and load command structure is validated; executable loading is
    out of scope. Raises MachOHeaderError (a ValueError) with kind truncated,
    malformed or unsupported.
    """
    if isinstance(data, bytearray):
        data = bytes(data)
    if not isinstance(data, bytes):
        raise TypeError("object image bytes required")
    filesize = len(data)
    if filesize < HEADER_SIZE:
        _fail("truncated", "header shorter than mach_header_64")
    magic = _u32(data, 0)
    if magic != MH_MAGIC_64:
        _fail("unsupported", "magic is not little-endian 64-bit Mach-O")
    cputype = _i32(data, 4)
    if cputype != CPU_TYPE_ARM64:
        _fail("unsupported", "cputype is not ARM64")
    cpusubtype = _i32(data, 8)
    filetype = _u32(data, 12)
    if filetype != MH_OBJECT:
        _fail("unsupported", "filetype is not MH_OBJECT")
    ncmds = _u32(data, 16)
    sizeofcmds = _u32(data, 20)
    flags = _u32(data, 24)
    reserved = _u32(data, 28)
    commands_end = HEADER_SIZE + sizeofcmds
    if commands_end > filesize:
        _fail("truncated", "load commands extend past end of file")
    commands = []
    offset = HEADER_SIZE
    for index in range(ncmds):
        remaining = commands_end - offset
        if remaining < LOAD_COMMAND_SIZE:
            _fail("malformed", "load command header truncated inside command region")
        cmd = _u32(data, offset)
        cmdsize = _u32(data, offset + 4)
        if cmdsize < LOAD_COMMAND_SIZE:
            _fail("malformed", "load command smaller than load_command")
        if cmdsize % 8 != 0:
            _fail("malformed", "load command size not a multiple of 8")
        if cmdsize > remaining:
            _fail("malformed", "load command extends past command region")
        name = COMMAND_NAMES.get(cmd)
        if name is None:
            _fail("unsupported", "unknown load command 0x%x" % cmd)
        command = LoadCommand(cmd=cmd, cmdsize=cmdsize, name=name, data=bytes(data[offset:offset + cmdsize]))
        parser = DEEP_PARSERS.get(cmd)
        if parser is not None:
            parser(command, filesize)
        commands.append(command)
        offset += cmdsize
    if offset != commands_end:
        _fail("malformed", "load commands do not fill sizeofcmds exactly")
    return MachObject(
        magic=magic,
        cputype=cputype,
        cpusubtype=cpusubtype,
        filetype=filetype,
        ncmds=ncmds,
        sizeofcmds=sizeofcmds,
        flags=flags,
        reserved=reserved,
        size=filesize,
        commands=tuple(commands),
    )
