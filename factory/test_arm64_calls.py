import struct
import unittest
from runtime.arm64_calls import (
    ARM64_RELOC_BRANCH26,
    SUPPORTED_RELOCATION_KINDS,
    LinkSave,
    StepBudget,
    bl_target,
    branch26_field,
    branch_link,
    check_internal_target,
    resolve_relocation,
    resolve_section_relocations,
    restore_link,
    return_address,
    save_link,
)
from runtime.arm64_decode import decode
from runtime.macho_records import Relocation, Section, Symbol, extract


def text_section(data, address=0x1000, relocations=()):
    return Section(b"__text", b"__TEXT", address, data, tuple(relocations))


class LinkSaveTests(unittest.TestCase):
    def test_save_restore_round_trip(self):
        save = LinkSave(4)
        save.save(11)
        save.save(22)
        self.assertEqual(save.restore(), 22)
        self.assertEqual(save.restore(), 11)

    def test_depth_is_bounded_and_fail_closed(self):
        save = LinkSave(2)
        save.save(1)
        save.save(2)
        with self.assertRaises(ValueError):
            save.save(3)
        self.assertEqual(len(save), 2)

    def test_underflow_fail_closed(self):
        save = LinkSave(1)
        with self.assertRaises(ValueError):
            save.restore()

    def test_invalid_depth_rejected(self):
        for bad in (0, -1, 1025, "4", 4.0, True):
            with self.assertRaises(ValueError):
                LinkSave(bad)

    def test_invalid_value_rejected(self):
        save = LinkSave(1)
        for bad in (-1, 1 << 64, "7", None):
            with self.assertRaises(ValueError):
                save.save(bad)


class StepBudgetTests(unittest.TestCase):
    def test_bounded_steps_fail_closed(self):
        budget = StepBudget(3)
        for _ in range(3):
            budget.take()
        with self.assertRaisesRegex(ValueError, "budget"):
            budget.take()

    def test_invalid_limit_rejected(self):
        for bad in (0, -5, 10001, 10000.0, None):
            with self.assertRaises(ValueError):
                StepBudget(bad)


class TargetGuardTests(unittest.TestCase):
    def setUp(self):
        self.section = text_section(b"\x00" * 16, address=0x1000)

    def test_valid_target_offsets(self):
        self.assertEqual(check_internal_target(0x1000, self.section), 0)
        self.assertEqual(check_internal_target(0x100c, self.section), 12)

    def test_outside_text_region_fail_closed(self):
        for target in (0xFFF, 0x1010, 0x2000, -4):
            with self.assertRaises(ValueError):
                check_internal_target(target, self.section)

    def test_unaligned_target_fail_closed(self):
        for target in (0x1002, 0x1006, 0x100F):
            with self.assertRaises(ValueError):
                check_internal_target(target, self.section)

    def test_non_integer_target_rejected(self):
        with self.assertRaises(ValueError):
            check_internal_target("0x1000", self.section)


class BranchLinkTests(unittest.TestCase):
    def setUp(self):
        self.section = text_section(b"\x00" * 32, address=0x1000)

    def test_bl_immediate_target_within_region(self):
        word = 0x94000000 | ((8 // 4) & 0x3FFFFFF)
        self.assertEqual(bl_target(word, 0x1000, self.section), 0x1008)

    def test_bl_backward_target(self):
        word = 0x94000000 | (((-8 // 4) & 0x3FFFFFF))
        self.assertEqual(bl_target(word, 0x1010, self.section), 0x1008)

    def test_bl_outside_text_fail_closed(self):
        word = 0x94000000 | ((4096 // 4) & 0x3FFFFFF)
        with self.assertRaises(ValueError):
            bl_target(word, 0x1000, self.section)

    def test_bl_unaligned_target_fail_closed(self):
        with self.assertRaises(ValueError):
            bl_target(0x94000000, 0x1002, self.section)
        with self.assertRaises(ValueError):
            bl_target(0x94000000, -4, self.section)

    def test_non_bl_encodings_rejected(self):
        for word in (0xD63F0000, 0xD65F03C0, 0x14000000, -1, 1 << 32, None):
            with self.assertRaises(ValueError):
                bl_target(word, 0x1000, self.section)

    def test_return_address(self):
        self.assertEqual(return_address(0x1000), 0x1004)
        with self.assertRaises(ValueError):
            return_address(-1)


class LinkRegisterTests(unittest.TestCase):
    def test_save_branch_restore_round_trip(self):
        registers = [0] * 31
        registers[30] = 0x900
        save = LinkSave(4)
        save_link(save, registers)
        branch_link(registers, return_address(0x1000))
        self.assertEqual(registers[30], 0x1004)
        restore_link(save, registers)
        self.assertEqual(registers[30], 0x900)
        with self.assertRaises(ValueError):
            restore_link(save, registers)


class InternalCallRoundTripTests(unittest.TestCase):
    """Guest-to-guest branch-link and return round-trip inside one object."""

    def build_object(self):
        caller = struct.pack("<3I", 0x528000E0, 0x94000002, 0xD65F03C0)
        callee = struct.pack("<2I", 0x528000A0, 0xD65F03C0)
        data = caller + callee
        section = text_section(data, address=0x1000)
        symbols = (
            Symbol(b"_entry", 15, 1, 0x1000),
            Symbol(b"_callee", 15, 1, 0x100C),
        )
        return section, symbols

    def test_round_trip_within_bounded_region_and_steps(self):
        section, symbols = self.build_object()
        registers = [0] * 31
        registers[30] = 0x777
        link_save = LinkSave(8)
        budget = StepBudget(40)
        pc = 0x1000
        steps = 0
        reached_callee = False
        while True:
            budget.take()
            steps += 1
            offset = check_internal_target(pc, section)
            word = struct.unpack_from("<I", section.data, offset)[0]
            if word & 0xFC000000 == 0x94000000:
                save_link(link_save, registers)
                target = bl_target(word, pc, section)
                branch_link(registers, return_address(pc))
                pc = target
                reached_callee = True
                continue
            ins = decode(word)
            if ins.op == "movz":
                if ins.rd != 31:
                    registers[ins.rd] = ins.immediate
                pc += 4
            elif ins.op == "b":
                pc += ins.immediate
            elif ins.op == "ret":
                break
            else:
                raise AssertionError("unexpected instruction")
        self.assertTrue(reached_callee)
        self.assertEqual(registers[0], 5)
        self.assertLessEqual(steps, 40)
        restore_link(link_save, registers)
        self.assertEqual(registers[30], 0x777)
        with self.assertRaises(ValueError):
            restore_link(link_save, registers)

    def test_budget_exhaustion_fail_closed(self):
        budget = StepBudget(1)
        budget.take()
        with self.assertRaisesRegex(ValueError, "budget"):
            budget.take()

    def test_branch_outside_region_fail_closed(self):
        section = text_section(b"\x00" * 8, address=0x1000)
        word = 0x94000000 | ((0x800 // 4) & 0x3FFFFFF)
        with self.assertRaises(ValueError):
            bl_target(word, 0x1000, section)


class RelocationResolutionTests(unittest.TestCase):
    def setUp(self):
        self.sections = (
            text_section(b"\x00" * 32, address=0x1000),
            Section(b"__data", b"__DATA", 0x2000, b"\x00" * 8, ()),
        )
        self.symbols = (
            Symbol(b"_callee", 15, 1, 0x100C),
            Symbol(b"_host", 1, 0, 0),
        )

    def reloc(self, offset=8, symbol=0, pcrel=True, width=4, external=True, kind=2):
        return Relocation(offset, symbol, pcrel, width, external, kind)

    def test_symbol_relative_branch26_target(self):
        reloc = self.reloc(offset=8, symbol=0)
        target = resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)
        self.assertEqual(target, 0x100C)
        self.assertEqual(branch26_field(target, 0x1008), 1)

    def test_section_relative_branch26_target(self):
        reloc = self.reloc(offset=8, symbol=1, external=False)
        target = resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)
        self.assertEqual(target, 0x1000)

    def test_addend_applied(self):
        reloc = self.reloc(offset=8, symbol=0)
        target = resolve_relocation(reloc, self.sections[0], self.sections, self.symbols, addend=4)
        self.assertEqual(target, 0x1010)

    def test_section_relative_other_section_target_fail_closed(self):
        reloc = self.reloc(offset=8, symbol=2, external=False)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_unsupported_kind_fail_closed(self):
        for kind in (0, 1, 3, 4, 10, -1):
            reloc = self.reloc(kind=kind)
            with self.assertRaises(ValueError):
                resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_unsupported_width_fail_closed(self):
        for width in (1, 2, 8):
            reloc = self.reloc(width=width)
            with self.assertRaises(ValueError):
                resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_non_pcrel_branch_fail_closed(self):
        reloc = self.reloc(pcrel=False)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_missing_symbol_index_fail_closed(self):
        reloc = self.reloc(symbol=5)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_undefined_external_symbol_fail_closed(self):
        reloc = self.reloc(symbol=1)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_missing_section_ordinal_fail_closed(self):
        reloc = self.reloc(symbol=9, external=False)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_unaligned_site_fail_closed(self):
        reloc = self.reloc(offset=2)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, self.sections[0], self.sections, self.symbols)

    def test_target_outside_text_fail_closed(self):
        symbols = (Symbol(b"_far", 15, 1, 0x9000),)
        reloc = self.reloc(symbol=0)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, self.sections[0], self.sections, symbols)

    def test_unreachable_branch_fail_closed(self):
        symbols = (Symbol(b"_far", 15, 1, 0x1000 + (1 << 28)),)
        section = text_section(b"\x00" * (1 << 20), address=0x1000)
        reloc = self.reloc(offset=8, symbol=0)
        with self.assertRaises(ValueError):
            resolve_relocation(reloc, section, (section,), symbols)

    def test_malformed_record_fields_fail_closed(self):
        for bad in (
            Relocation("8", 0, True, 4, True, 2),
            Relocation(8, None, True, 4, True, 2),
            Relocation(8, 0, True, "4", True, 2),
            Relocation(8, 0, True, 4, True, "2"),
            Relocation(8, 0, 1, 4, True, 2),
            Relocation(8, 0, True, 4, 1, 2),
        ):
            with self.assertRaises(ValueError):
                resolve_relocation(bad, self.sections[0], self.sections, self.symbols)

    def test_branch26_field_range(self):
        self.assertEqual(branch26_field(0x1008, 0x1000), 2)
        self.assertEqual(branch26_field(0x1000, 0x1008), -2)
        far = 0x1000 + (1 << 27)
        with self.assertRaises(ValueError):
            branch26_field(far, 0x1000)
        with self.assertRaises(ValueError):
            branch26_field(0x1001, 0x1000)


class SectionRelocationsTests(unittest.TestCase):
    def test_resolve_all_records(self):
        section = text_section(b"\x00" * 16, address=0x1000, relocations=(
            Relocation(8, 0, True, 4, True, 2),
            Relocation(12, 1, True, 4, False, 2),
        ))
        symbols = (Symbol(b"_callee", 15, 1, 0x100C),)
        resolved = resolve_section_relocations(section, (section,), symbols)
        self.assertEqual(resolved, {8: 0x100C, 12: 0x1000})

    def test_any_unsupported_record_fail_closed(self):
        section = text_section(b"\x00" * 16, address=0x1000, relocations=(
            Relocation(8, 0, True, 4, True, 2),
            Relocation(12, 0, True, 4, True, 3),
        ))
        symbols = (Symbol(b"_callee", 15, 1, 0x100C),)
        with self.assertRaises(ValueError):
            resolve_section_relocations(section, (section,), symbols)


class SupportedKindsContractTests(unittest.TestCase):
    def test_supported_kinds_documented(self):
        self.assertIn(ARM64_RELOC_BRANCH26, SUPPORTED_RELOCATION_KINDS)

    def test_extracted_object_records_resolve(self):
        data = build_internal_call_object()
        sections, symbols = extract(data)
        text = [s for s in sections if s.name == b"__text"][0]
        resolved = resolve_section_relocations(text, sections, symbols)
        self.assertEqual(resolved, {4: 12})


class SiteWindowFailClosedTests(unittest.TestCase):
    """E5 F1/F2: relocation site window validated fail-closed before resolving."""

    def setUp(self):
        self.text = text_section(b"\x00" * 64, address=0x1000)
        self.sections = (self.text, Section(b"__data", b"__DATA", 0x2000, b"\x00" * 8, ()))
        self.symbols = (Symbol(b"_callee", 15, 1, 0x1008),)

    def reloc(self, offset, symbol=0, external=True):
        return Relocation(offset, symbol, True, 4, external, 2)

    def test_negative_aligned_offset_rejected(self):
        for off in (-4, -8, -4096):
            with self.assertRaises(ValueError):
                resolve_relocation(self.reloc(off), self.text, self.sections, self.symbols)

    def test_negative_offset_section_relative_rejected(self):
        with self.assertRaises(ValueError):
            resolve_relocation(self.reloc(-4, symbol=1, external=False), self.text, self.sections, self.symbols)

    def test_offset_at_section_end_rejected(self):
        with self.assertRaises(ValueError):
            resolve_relocation(self.reloc(64), self.text, self.sections, self.symbols)

    def test_offset_past_section_end_rejected(self):
        for off in (68, 4096, 1 << 20):
            with self.assertRaises(ValueError):
                resolve_relocation(self.reloc(off), self.text, self.sections, self.symbols)

    def test_last_instruction_site_still_accepted(self):
        target = resolve_relocation(self.reloc(60), self.text, self.sections, self.symbols)
        self.assertEqual(target, 0x1008)


class BranchLinkRangeFailClosedTests(unittest.TestCase):
    """E5 F3: branch_link range-checks the return address like return_address."""

    def test_out_of_range_return_address_rejected(self):
        regs = [0] * 32
        for bad in (-1, -5, -(1 << 63), 1 << 64, (1 << 64) + 7, 1 << 70):
            with self.assertRaises(ValueError):
                branch_link(regs, bad)
        self.assertEqual(regs[30], 0)

    def test_boundary_values_accepted(self):
        regs = [0] * 32
        branch_link(regs, 0)
        self.assertEqual(regs[30], 0)
        branch_link(regs, (1 << 64) - 1)
        self.assertEqual(regs[30], (1 << 64) - 1)
        branch_link(regs, 0x1004)
        self.assertEqual(regs[30], 0x1004)


class RegisterGuardFailClosedTests(unittest.TestCase):
    """E5 F4: short registers raise ValueError before consuming or saving."""

    def test_save_link_short_registers_fail_closed_without_saving(self):
        save = LinkSave(4)
        save.save(5)
        for short in ([0] * 30, [], (0,) * 30, [0] * 3):
            with self.assertRaises(ValueError):
                save_link(save, short)
        self.assertEqual(len(save), 1)

    def test_restore_link_short_registers_fail_closed_before_consuming(self):
        save = LinkSave(4)
        save.save(99)
        for short in ([0] * 30, [], (0,) * 30):
            with self.assertRaises(ValueError):
                restore_link(save, short)
        regs = [0] * 31
        restore_link(save, regs)
        self.assertEqual(regs[30], 99)
        self.assertEqual(len(save), 0)

    def test_full_register_sequences_still_round_trip(self):
        save = LinkSave(4)
        regs = [0] * 31
        regs[30] = 0x900
        save_link(save, regs)
        branch_link(regs, return_address(0x1000))
        self.assertEqual(regs[30], 0x1004)
        restore_link(save, regs)
        self.assertEqual(regs[30], 0x900)


def build_internal_call_object():
    header = struct.pack("<8I", 0xFEEDFACF, 0x100000C, 0, 1, 2, 176, 0, 0)
    segment = struct.pack("<II16sQQQQiiII", 25, 152, b"", 0, 20, 208, 20, 7, 7, 1, 0)
    section = struct.pack(
        "<16s16sQQIIIIIIII",
        b"__text", b"__TEXT", 0, 20, 208, 2, 228, 1, 0x80000400, 0, 0, 0,
    )
    strings = b"\0_callee\0_entry\0"
    symtab = struct.pack("<6I", 2, 24, 236, 2, 268, len(strings))
    text = struct.pack("<3I", 0x52800260, 0x94000002, 0xD65F03C0) + struct.pack(
        "<2I", 0x528000A0, 0xD65F03C0
    )
    reloc = struct.pack("<II", 4, 0x2D000000)
    symbols = struct.pack("<IBBHQ", 1, 15, 1, 0, 12) + struct.pack("<IBBHQ", 9, 15, 1, 0, 0)
    return header + segment + section + symtab + text + reloc + symbols + strings

class DuplicateSiteTests(unittest.TestCase):
    def test_duplicate_site(self):
        r = Relocation(0, 1, True, 4, False, 2)
        section = text_section(b"\x00" * 8, relocations=(r, r))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            resolve_section_relocations(section, (section,), ())
