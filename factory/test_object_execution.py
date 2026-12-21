import struct
import unittest
from test_macho_records import fixture
from runtime.object_execution import execute_object

class ObjectExecutionTests(unittest.TestCase):
    def test_fixture(self):
        self.assertEqual(execute_object(fixture()),42)
    def test_unapproved_symbol(self):
        with self.assertRaises(ValueError):
            execute_object(fixture().replace(b"_host_add",b"_host_bad"))
    def test_budget(self):
        data=bytearray(fixture())
        struct.pack_into("<I",data,208,0x14000000)
        with self.assertRaisesRegex(ValueError,"budget"):
            execute_object(data,max_steps=3)
    def test_invalid_relocated_instruction(self):
        data=bytearray(fixture())
        struct.pack_into("<I",data,216,0x52800260)
        with self.assertRaises(ValueError):
            execute_object(data)

    def test_arithmetic_before_host_tail(self):
        for word, expected in [(0x91001400,5),(0xd1001400, (1<<64)-5),
                               (0x8b010020,46),(0xca010020,0),
                               (0xaa010020,23),(0x8a010020,23),
                               (0x51000400, (1<<32)-1)]:
            with self.subTest(word=hex(word)):
                data=bytearray(fixture())
                # x1=23, then operate on initially zero x0 or x1.
                struct.pack_into("<II",data,208,0x528002e1,word)
                self.assertEqual(execute_object(data), (expected+23)&((1<<64)-1))
    def test_stack_arithmetic_rejected(self):
        data=bytearray(fixture())
        struct.pack_into("<I",data,208,0xd10043ff)
        with self.assertRaisesRegex(ValueError,"stack pointer"):
            execute_object(data)
