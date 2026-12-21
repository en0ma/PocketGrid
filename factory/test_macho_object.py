import unittest
from runtime.macho_object import (
    MachOHeaderError,
    parse_object,
    LC_UUID,
    LC_SYMTAB,
    LC_SEGMENT_64,
    LC_BUILD_VERSION,
    LC_SOURCE_VERSION,
    LC_VERSION_MIN_MACOSX,
    LC_MAIN,
    MH_MAGIC_64,
    CPU_TYPE_ARM64,
)


def u32(value):
    return value.to_bytes(4, "little")


def u64(value):
    return value.to_bytes(8, "little")


def header(ncmds, sizeofcmds, filetype=1, cputype=CPU_TYPE_ARM64, magic=MH_MAGIC_64,
           subtype=0, flags=0, reserved=0):
    return (u32(magic) + u32(cputype) + u32(subtype) + u32(filetype) +
            u32(ncmds) + u32(sizeofcmds) + u32(flags) + u32(reserved))


def command(cmd, cmdsize, body=b""):
    return u32(cmd) + u32(cmdsize) + body


def uuid_command(uuid_bytes):
    return command(LC_UUID, 24, uuid_bytes)


def symtab_command(symoff=0, nsyms=0, stroff=0, strsize=0):
    return command(LC_SYMTAB, 24, u32(symoff) + u32(nsyms) + u32(stroff) + u32(strsize))


def segment_command(segname=b"__TEXT\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00", nsects=0):
    fixed = (segname + u64(0x1000) + u64(0x10) + u64(32) + u64(16) +
             u32(5) + u32(5) + u32(nsects) + u32(0))
    sections = b"\x00" * (80 * nsects)
    return command(LC_SEGMENT_64, 72 + 80 * nsects, fixed + sections)


def build_version_command(platform=1, ntools=0):
    fixed = u32(platform) + u32(0x000A0000) + u32(0x000A0000) + u32(ntools)
    tools = b"\x00" * (8 * ntools)
    return command(LC_BUILD_VERSION, 24 + 8 * ntools, fixed + tools)


def source_version_command(version=1):
    return command(LC_SOURCE_VERSION, 16, u64(version))


def version_min_command(cmd=LC_VERSION_MIN_MACOSX):
    return command(cmd, 16, u32(0x000A0000) + u32(0x000A0000))


def main_command():
    return command(LC_MAIN, 24, u64(0x1000) + u64(0))


def reject(image, kind):
    try:
        parse_object(image)
    except MachOHeaderError as error:
        if kind is not None:
            assert error.kind == kind, "expected kind %s got %s: %s" % (kind, error.kind, error)
        return error
    raise AssertionError("expected MachOHeaderError")


class ValidObjectParsingTests(unittest.TestCase):
    def test_header_fields_and_command_order(self):
        image = (header(4, 24 + 24 + 32 + 152) +
                 uuid_command(bytes(range(16))) +
                 symtab_command(symoff=32 + 232, nsyms=1, stroff=200, strsize=16) +
                 build_version_command(platform=1, ntools=1) +
                 segment_command(nsects=1))
        image += b"SYMTABDATA" * 20
        obj = parse_object(image)
        self.assertEqual(obj.magic, MH_MAGIC_64)
        self.assertEqual(obj.cputype, CPU_TYPE_ARM64)
        self.assertEqual(obj.cpusubtype, 0)
        self.assertEqual(obj.filetype, 1)
        self.assertEqual(obj.ncmds, 4)
        self.assertEqual(obj.size, len(image))
        self.assertEqual([c.name for c in obj.commands],
                         ["LC_UUID", "LC_SYMTAB", "LC_BUILD_VERSION", "LC_SEGMENT_64"])
        self.assertEqual(obj.commands[0].cmd, LC_UUID)
        self.assertEqual(obj.commands[0].cmdsize, 24)
        self.assertEqual(obj.commands[0].fields["uuid"], bytes(range(16)))
        self.assertEqual(obj.commands[1].fields["symoff"], 32 + 232)
        self.assertEqual(obj.commands[1].fields["nsyms"], 1)
        self.assertEqual(obj.commands[1].fields["stroff"], 200)
        self.assertEqual(obj.commands[1].fields["strsize"], 16)
        self.assertEqual(obj.commands[2].fields["ntools"], 1)
        self.assertEqual(obj.commands[2].fields["platform"], 1)
        segment = obj.commands[3]
        self.assertEqual(segment.fields["segname"], "__TEXT")
        self.assertEqual(segment.fields["nsects"], 1)
        self.assertEqual(segment.fields["vmaddr"], 0x1000)
        self.assertEqual(segment.fields["filesize"], 16)

    def test_trailing_payload_after_commands_is_bounded_away(self):
        image = header(1, 24) + uuid_command(bytes(range(16))) + b"\xef\xbe" * 64
        obj = parse_object(image)
        self.assertEqual(len(obj.commands), 1)
        self.assertEqual(obj.size, len(image))

    def test_version_min_and_source_version_and_main(self):
        image = (header(3, 16 + 16 + 24) +
                 version_min_command() +
                 source_version_command(0x0102030405060708) +
                 main_command())
        obj = parse_object(image)
        self.assertEqual(obj.commands[0].fields["version"], 0x000A0000)
        self.assertEqual(obj.commands[1].fields["version"], bytes.fromhex("0807060504030201"))
        self.assertEqual(obj.commands[2].fields["entryoff"], 0x1000)

    def test_zero_sized_command_region_object(self):
        image = header(0, 0)
        obj = parse_object(image)
        self.assertEqual(obj.commands, ())
        self.assertEqual(obj.ncmds, 0)


class TruncatedImageTests(unittest.TestCase):
    def test_header_shorter_than_mach_header_64(self):
        reject(header(0, 0)[:16], "truncated")
        reject(b"", "truncated")
        reject(header(0, 0)[:31], "truncated")

    def test_commands_extend_past_end_of_file(self):
        image = header(1, 64) + uuid_command(bytes(range(16)))
        reject(image[:32 + 40], "truncated")
        reject(header(1, 2**31) + uuid_command(bytes(range(16))), "truncated")


class MalformedImageTests(unittest.TestCase):
    def test_command_smaller_than_load_command(self):
        image = header(1, 8) + u32(LC_UUID) + u32(4)
        reject(image, "malformed")

    def test_command_size_not_multiple_of_8(self):
        image = header(1, 20) + command(LC_UUID, 20, bytes(range(12)))
        reject(image, "malformed")

    def test_command_past_command_region(self):
        image = header(1, 24) + command(LC_UUID, 48, bytes(range(40))) + b"\x00" * 24
        reject(image, "malformed")

    def test_commands_do_not_fill_sizeofcmds(self):
        image = header(1, 48) + uuid_command(bytes(range(16))) + b"\x00" * 24
        reject(image, "malformed")

    def test_more_commands_than_region_holds(self):
        image = header(2, 24) + uuid_command(bytes(range(16)))
        reject(image, "malformed")

    def test_uuid_command_wrong_size(self):
        reject(header(1, 16) + command(LC_UUID, 16, bytes(range(8))), "malformed")

    def test_symtab_string_table_outside_file(self):
        image = header(1, 24) + symtab_command(stroff=1000, strsize=16)
        reject(image, "malformed")

    def test_symtab_symbol_table_outside_file(self):
        image = header(1, 24) + symtab_command(symoff=10**6)
        reject(image, "malformed")

    def test_segment_sections_do_not_fit_command(self):
        image = header(1, 72) + segment_command(nsects=1)[:72]
        reject(image, "malformed")
        fixed = (b"__TEXT\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00" + u64(0) * 4 +
                 u32(5) * 2 + u32(1) + u32(0))
        image = header(1, 232) + command(LC_SEGMENT_64, 232, fixed + b"\x00" * 160)
        reject(image, "malformed")

    def test_build_version_tools_do_not_fit_command(self):
        fixed = u32(1) + u32(0x000A0000) + u32(0x000A0000) + u32(1)
        image = header(1, 24) + command(LC_BUILD_VERSION, 24, fixed)
        reject(image, "malformed")

    def test_version_min_command_too_small(self):
        reject(header(1, 8) + command(LC_VERSION_MIN_MACOSX, 8), "malformed")

    def test_main_command_too_small(self):
        reject(header(1, 16) + command(LC_MAIN, 16, u64(0)), "malformed")

    def test_source_version_command_too_small(self):
        reject(header(1, 8) + command(LC_SOURCE_VERSION, 8), "malformed")


class UnsupportedHeaderTests(unittest.TestCase):
    def test_thirty_two_bit_magic(self):
        reject(header(0, 0, magic=0xFEEDFACE), "unsupported")

    def test_swapped_magic(self):
        reject(header(0, 0, magic=0xCFFAEDFE), "unsupported")

    def test_non_arm64_cputype(self):
        reject(header(0, 0, cputype=0x01000007), "unsupported")
        reject(header(0, 0, cputype=12), "unsupported")

    def test_non_object_filetype(self):
        for filetype in (2, 6, 7, 8, 10):
            reject(header(0, 0, filetype=filetype), "unsupported")

    def test_unknown_load_command(self):
        image = header(1, 8) + command(0x9999, 8)
        reject(image, "unsupported")

    def test_required_command_bit_alone_is_not_unknown(self):
        image = header(1, 24) + command(LC_MAIN, 24, u64(0x1000) + u64(0))
        parse_object(image)


class ErrorContractTests(unittest.TestCase):
    def test_error_is_value_error_with_kind(self):
        with self.assertRaises(ValueError) as caught:
            parse_object(b"\x00" * 8)
        self.assertIsInstance(caught.exception, MachOHeaderError)
        self.assertEqual(caught.exception.kind, "truncated")

    def test_non_bytes_rejected(self):
        with self.assertRaises(TypeError):
            parse_object("not bytes")
        with self.assertRaises(TypeError):
            parse_object(None)


class RangeTests(unittest.TestCase):
    def test_symbol_entries_overrun(self):
        reject(header(1, 24) + symtab_command(symoff=56, nsyms=1), "malformed")

    def test_segment_overrun(self):
        cmd = bytearray(segment_command())
        cmd[40:48] = u64(104)
        reject(header(1, 72) + cmd, "malformed")
