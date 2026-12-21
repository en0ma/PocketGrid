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
