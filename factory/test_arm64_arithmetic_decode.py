import unittest
from runtime.arm64_decode import decode

class ArithmeticDecodeTests(unittest.TestCase):
    def test_immediate_zero(self):
        i = decode(0x91000020)
        self.assertEqual((i.op,i.rd,i.rn,i.immediate,i.operand),("add",0,1,0,"immediate"))
    def test_register_zero(self):
        i = decode(0x8b000020)
        self.assertEqual((i.op,i.rd,i.rn,i.rm,i.operand),("add",0,1,0,"register"))
    def test_sub_shifted_immediate(self):
        i = decode(0xd1400420)
        self.assertEqual((i.op,i.immediate,i.width),("sub",4096,64))
    def test_logic(self):
        for word, op in [(0x8a020020,"and"),(0xaa020020,"orr"),(0xca020020,"eor")]:
            i = decode(word)
            self.assertEqual((i.op,i.rn,i.rm,i.width),(op,1,2,64))
    def test_reserved(self):
        for word in (0x0bc00020,0x0b008020,0xea020020,0x8a220020):
            with self.assertRaises(ValueError):
                decode(word)
