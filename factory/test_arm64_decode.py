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
        for word in (True,-1,2**32,0,0x52c00000):
            with self.assertRaises(ValueError):
                decode(word)

    def test_bl(self):
        self.assertEqual(decode(0x97ffffff), Instruction("bl", immediate=-4))
