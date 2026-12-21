import unittest
from runtime.arm64_decode import decode, Instruction

class DecodeTests(unittest.TestCase):
    def test_fixture(self):
        self.assertEqual(decode(0x52800260), Instruction("movz",0,32,19))
        self.assertEqual(decode(0x528002e1), Instruction("movz",1,32,23))
        self.assertEqual(decode(0x14000000), Instruction("b"))
    def test_branch_sign(self):
        self.assertEqual(decode(0x17ffffff).immediate,-4)
        self.assertEqual(decode(0x16000000).immediate,-(1<<27))
        self.assertEqual(decode(0x15ffffff).immediate,(1<<27)-4)
    def test_shift(self):
        self.assertEqual(decode(0xd2e0003f),Instruction("movz",31,64,1<<48))
        self.assertEqual(decode(0x52a00020).immediate,1<<16)
    def test_reject(self):
        for word in (True,-1,2**32,0,0x94000000,0x52c00000):
            with self.assertRaises(ValueError):
                decode(word)

# Regression encodings below are compiler-generated: fixtures/engineer-1/src/arith_logic.c
# compiled with `clang -target arm64-apple-ios17.0 -O1 -c` (Ubuntu clang 18.1.3) and
# disassembled with llvm-objdump-18; raw output fixtures/engineer-1/dis/arith_logic_O1.txt.
# Labels name the emitting function and offset in that file; expected fields follow the
# disassembly operands (immediate already scaled per the published decoder interface).

ARITH_REGS = [
    (0x0b000020, "add_reg_w+0", Instruction("add", rd=0, width=32, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
    (0x8b000020, "add_reg_x+0", Instruction("add", rd=0, width=64, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
    (0x4b090100, "sub_reg_w+0x10", Instruction("sub", rd=0, width=32, immediate=0, rn=8, rm=9, shift=0, shift_amount=0)),
    (0xcb090100, "sub_reg_x+0x10", Instruction("sub", rd=0, width=64, immediate=0, rn=8, rm=9, shift=0, shift_amount=0)),
]
ARITH_IMM = [
    (0x11001c08, "add_imm_w+0", Instruction("add", rd=8, width=32, immediate=7, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x91401408, "add_imm_x+0", Instruction("add", rd=8, width=64, immediate=20480, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x11401408, "add_imm_w_shift+0", Instruction("add", rd=8, width=32, immediate=20480, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x51001c08, "sub_imm_w+0", Instruction("sub", rd=8, width=32, immediate=7, rn=0, rm=0, shift=0, shift_amount=0)),
    (0xd1240008, "sub_imm_x+0", Instruction("sub", rd=8, width=64, immediate=2304, rn=0, rm=0, shift=0, shift_amount=0)),
    (0xd1401409, "sub_imm_x_shift+4", Instruction("sub", rd=9, width=64, immediate=20480, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x51402409, "sub_imm_w_shift+4", Instruction("sub", rd=9, width=32, immediate=36864, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x91000908, "stack_adjust+0x10", Instruction("add", rd=8, width=64, immediate=2, rn=8, rm=0, shift=0, shift_amount=0)),
    (0xd10043ff, "stack_adjust+0", Instruction("sub", rd=31, width=64, immediate=16, rn=31, rm=0, shift=0, shift_amount=0)),
    (0x910043ff, "stack_adjust+0x24", Instruction("add", rd=31, width=64, immediate=16, rn=31, rm=0, shift=0, shift_amount=0)),
]
ARITH_SHIFTED = [
    (0x0b090d00, "add_lsl_w+0xc", Instruction("add", rd=0, width=32, immediate=0, rn=8, rm=9, shift=0, shift_amount=3)),
    (0x8b091500, "add_lsl_x+0x10", Instruction("add", rd=0, width=64, immediate=0, rn=8, rm=9, shift=0, shift_amount=5)),
    (0x0b490900, "add_lsr_w+0x10", Instruction("add", rd=0, width=32, immediate=0, rn=8, rm=9, shift=1, shift_amount=2)),
    (0x8b491100, "add_lsr_x+0x10", Instruction("add", rd=0, width=64, immediate=0, rn=8, rm=9, shift=1, shift_amount=4)),
    (0x0b890900, "add_asr_w+0x10", Instruction("add", rd=0, width=32, immediate=0, rn=8, rm=9, shift=2, shift_amount=2)),
    (0x8b891900, "add_asr_x+0x10", Instruction("add", rd=0, width=64, immediate=0, rn=8, rm=9, shift=2, shift_amount=6)),
    (0x4b090500, "sub_lsl_w+0x10", Instruction("sub", rd=0, width=32, immediate=0, rn=8, rm=9, shift=0, shift_amount=1)),
    (0xcb490d00, "sub_lsr_x+0x10", Instruction("sub", rd=0, width=64, immediate=0, rn=8, rm=9, shift=1, shift_amount=3)),
    (0x4b890900, "sub_asr_w+0x10", Instruction("sub", rd=0, width=32, immediate=0, rn=8, rm=9, shift=2, shift_amount=2)),
    (0xcb890d00, "sub_asr_x+0x10", Instruction("sub", rd=0, width=64, immediate=0, rn=8, rm=9, shift=2, shift_amount=3)),
    (0x4b490900, "sub_lsr_w+0x10", Instruction("sub", rd=0, width=32, immediate=0, rn=8, rm=9, shift=1, shift_amount=2)),
]
LOGIC_REGS = [
    (0x0a000020, "and_reg_w+0", Instruction("and", rd=0, width=32, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
    (0x8a000020, "and_reg_x+0", Instruction("and", rd=0, width=64, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
    (0x2a000020, "orr_reg_w+0", Instruction("orr", rd=0, width=32, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
    (0xaa000020, "orr_reg_x+0", Instruction("orr", rd=0, width=64, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
    (0x4a000020, "eor_reg_w+0", Instruction("eor", rd=0, width=32, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
    (0xca000020, "eor_reg_x+0", Instruction("eor", rd=0, width=64, immediate=0, rn=1, rm=0, shift=0, shift_amount=0)),
]
LOGIC_IMM = [
    (0x121c1c08, "and_imm_w+0", Instruction("and", rd=8, width=32, immediate=4080, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x92787c08, "and_imm_x+0", Instruction("and", rd=8, width=64, immediate=1099511627520, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x32001c08, "orr_imm_w+0", Instruction("orr", rd=8, width=32, immediate=255, rn=0, rm=0, shift=0, shift_amount=0)),
    (0xb2403c08, "orr_imm_x+0", Instruction("orr", rd=8, width=64, immediate=65535, rn=0, rm=0, shift=0, shift_amount=0)),
    (0x52181c09, "eor_imm_w+4", Instruction("eor", rd=9, width=32, immediate=65280, rn=0, rm=0, shift=0, shift_amount=0)),
    (0xd2410009, "eor_imm_x+4", Instruction("eor", rd=9, width=64, immediate=9223372036854775808, rn=0, rm=0, shift=0, shift_amount=0)),
]
LOGIC_SHIFTED = [
    (0x0a090d00, "and_lsl_w+0x10", Instruction("and", rd=0, width=32, immediate=0, rn=8, rm=9, shift=0, shift_amount=3)),
    (0x8a090900, "and_lsl_x+0x10", Instruction("and", rd=0, width=64, immediate=0, rn=8, rm=9, shift=0, shift_amount=2)),
    (0x2a490900, "orr_lsr_w+0x10", Instruction("orr", rd=0, width=32, immediate=0, rn=8, rm=9, shift=1, shift_amount=2)),
    (0xaa490900, "orr_lsr_x+0x10", Instruction("orr", rd=0, width=64, immediate=0, rn=8, rm=9, shift=1, shift_amount=2)),
    (0x2a890900, "orr_asr_w+0x10", Instruction("orr", rd=0, width=32, immediate=0, rn=8, rm=9, shift=2, shift_amount=2)),
    (0xaa890900, "orr_asr_x+0", Instruction("orr", rd=0, width=64, immediate=0, rn=8, rm=9, shift=2, shift_amount=2)),
    (0x4a890500, "eor_asr_w+0x10", Instruction("eor", rd=0, width=32, immediate=0, rn=8, rm=9, shift=2, shift_amount=1)),
    (0xca890900, "eor_asr_x+0x10", Instruction("eor", rd=0, width=64, immediate=0, rn=8, rm=9, shift=2, shift_amount=2)),
    (0x4a490900, "eor_lsr_w+0x10", Instruction("eor", rd=0, width=32, immediate=0, rn=8, rm=9, shift=1, shift_amount=2)),
    (0xca490d00, "eor_lsr_x+0x10", Instruction("eor", rd=0, width=64, immediate=0, rn=8, rm=9, shift=1, shift_amount=3)),
    (0x4ac97d00, "eor_ror_w+0x10", Instruction("eor", rd=0, width=32, immediate=0, rn=8, rm=9, shift=3, shift_amount=31)),
    (0xcac9fd00, "eor_ror_x+0x10", Instruction("eor", rd=0, width=64, immediate=0, rn=8, rm=9, shift=3, shift_amount=63)),
    (0x0a890900, "and_asr_w+0x10", Instruction("and", rd=0, width=32, immediate=0, rn=8, rm=9, shift=2, shift_amount=2)),
    (0x8a890900, "and_asr_x+0x10", Instruction("and", rd=0, width=64, immediate=0, rn=8, rm=9, shift=2, shift_amount=2)),
    (0x0a490900, "and_lsr_w+0x10", Instruction("and", rd=0, width=32, immediate=0, rn=8, rm=9, shift=1, shift_amount=2)),
    (0x8a490d00, "and_lsr_x+0x10", Instruction("and", rd=0, width=64, immediate=0, rn=8, rm=9, shift=1, shift_amount=3)),
    (0x0ac97d00, "and_ror_w+0x10", Instruction("and", rd=0, width=32, immediate=0, rn=8, rm=9, shift=3, shift_amount=31)),
]

class ArithmeticDecodeTests(unittest.TestCase):
    def test_register_forms(self):
        for word, label, expected in ARITH_REGS:
            self.assertEqual(decode(word), expected, label)
    def test_immediate_forms(self):
        for word, label, expected in ARITH_IMM:
            self.assertEqual(decode(word), expected, label)
    def test_shifted_forms(self):
        for word, label, expected in ARITH_SHIFTED:
            self.assertEqual(decode(word), expected, label)
    def test_widths_from_sf(self):
        self.assertEqual(decode(0x0b000020).width, 32)
        self.assertEqual(decode(0x8b000020).width, 64)
        self.assertEqual(decode(0x0a000020).width, 32)
        self.assertEqual(decode(0x8a000020).width, 64)

class LogicalDecodeTests(unittest.TestCase):
    def test_register_forms(self):
        for word, label, expected in LOGIC_REGS:
            self.assertEqual(decode(word), expected, label)
    def test_immediate_forms(self):
        for word, label, expected in LOGIC_IMM:
            self.assertEqual(decode(word), expected, label)
    def test_shifted_forms(self):
        for word, label, expected in LOGIC_SHIFTED:
            self.assertEqual(decode(word), expected, label)
    def test_ror_allocated_for_logical(self):
        self.assertEqual(decode(0x4ac97d00).shift, 3)
        self.assertEqual(decode(0xcac9fd00).shift_amount, 63)

class BitmaskImmediateTests(unittest.TestCase):
    def test_expanded_masks(self):
        cases = [
            (0x121c1c08, 0xff0),
            (0x92787c08, 0xffffffff00),
            (0x32001c08, 0xff),
            (0xb2403c08, 0xffff),
            (0x52181c09, 0xff00),
            (0xd2410009, 1 << 63),
            (0x92401c20, 0xff),
            (0x92787c20, 0xffffffff00),
            (0xb2410020, 1 << 63),
            (0x12010020, 1 << 31),
        ]
        for word, mask in cases:
            self.assertEqual(decode(word).immediate, mask, hex(word))
    def test_register31_verbatim(self):
        self.assertEqual(decode(0xd10043ff).rd, 31)
        self.assertEqual(decode(0xd10043ff).rn, 31)
        self.assertEqual(decode(0x910043ff).rd, 31)

class RejectDecodeTests(unittest.TestCase):
    def test_flag_forms_from_compiler_output(self):
        for word in (0x7200011f, 0xf240011f, 0x7200001f, 0xf240001f):
            with self.assertRaises(ValueError):
                decode(word)
    def test_flag_families_unsupported(self):
        for word in (0x2b000020, 0x6b000020, 0x31000000, 0x71000000,
                     0x6b01001f, 0x3101901f, 0x72000000, 0x7a000000):
            with self.assertRaises(ValueError):
                decode(word)
    def test_reserved_shift_register_ror(self):
        for word in (0x0bc00020, 0x4bc00020):
            with self.assertRaises(ValueError):
                decode(word)
    def test_reserved_shift_amount_wform(self):
        for word in (0x0b008020, 0x0a008020, 0x0ac08020):
            with self.assertRaises(ValueError):
                decode(word)
    def test_reserved_add_sub_immediate_shift(self):
        for word in (0x11800000, 0x11c00000, 0x51800000):
            with self.assertRaises(ValueError):
                decode(word)
    def test_reserved_logical_immediate(self):
        for word in (0x12400000, 0x1200fc00, 0x12007c00, 0x1200f800, 0x92000000):
            with self.assertRaises(ValueError):
                decode(word)
    def test_inverted_and_extended_unsupported(self):
        for word in (0x0a200000, 0x2a200000, 0x4a200000, 0x6a200000,
                     0x0b200000, 0x4b200000):
            with self.assertRaises(ValueError):
                decode(word)
    def test_out_of_scope_opcodes_unsupported(self):
        for word in (0x12800000, 0x92800000, 0x72800000, 0x10000000,
                     0x90000000, 0xd4000001):
            with self.assertRaises(ValueError):
                decode(word)
