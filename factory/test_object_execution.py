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
        struct.pack_into("<I",data,208,0x910043ff)
        with self.assertRaisesRegex(ValueError,"stack pointer"):
            execute_object(data)

    def test_stack_load_store(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        words = [0xd10043ff, 0x52800540, 0xf90003e0, 0x52800000,
                 0xf94003e0, 0x910043ff, 0xd65f03c0]
        section = SimpleNamespace(name=b"__text", segment=b"__TEXT", address=0,
            data=struct.pack("<"+"I"*len(words), *words), relocations=[])
        symbol = SimpleNamespace(name=b"_entry", kind=15, section=1, value=0)
        with patch("runtime.object_execution.extract", return_value=([section],[symbol])):
            self.assertEqual(execute_object(b""),42)
    def test_stack_out_of_bounds(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        section = SimpleNamespace(name=b"__text", segment=b"__TEXT", address=0,
            data=struct.pack("<II",0xf94003e0,0xd65f03c0), relocations=[])
        symbol = SimpleNamespace(name=b"_entry", kind=15, section=1, value=0)
        with patch("runtime.object_execution.extract", return_value=([section],[symbol])):
            with self.assertRaises(ValueError):
                execute_object(b"")

    def test_nested_call_guest_saved_link(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        words = [0xd10043ff,0xf90003fe,0x94000004,0xf94003fe,0x910043ff,0xd65f03c0,0x52800540,0xd65f03c0]
        section = SimpleNamespace(name=b"__text",segment=b"__TEXT",address=0,data=struct.pack("<"+"I"*len(words),*words),relocations=[])
        symbol = SimpleNamespace(name=b"_entry",kind=15,section=1,value=0)
        with patch("runtime.object_execution.extract",return_value=([section],[symbol])):
            self.assertEqual(execute_object(b""),42)

    def test_absolute_guest_link_register(self):
        from unittest.mock import patch
        from runtime.macho_records import Section, Symbol, Relocation
        # Save caller LR on the guest stack, BL, read LR in callee, restore.
        for relocated in (False, True):
            words = [0xd10043ff, 0xf90003fe, 0x94000000 if relocated else 0x94000004,
                     0xf94003fe, 0x910043ff, 0xd65f03c0, 0x910003c0, 0xd65f03c0]
            relocs = (Relocation(8, 1, True, 4, True, 2),) if relocated else ()
            section = Section(b"__text", b"__TEXT", 0x1000, struct.pack("<8I", *words), relocs)
            symbols = (Symbol(b"_entry", 15, 1, 0x1000), Symbol(b"_callee", 15, 1, 0x1018))
            with self.subTest(relocated=relocated), patch("runtime.object_execution.extract", return_value=((section,), symbols)):
                self.assertEqual(execute_object(b""), 0x100c)

    def test_duplicate_and_outside_relocation_rejected(self):
        from unittest.mock import patch
        from runtime.macho_records import Section, Symbol, Relocation
        for offsets in ((-4,), (8,), (0, 0)):
            section = Section(b"__text", b"__TEXT", 0x1000, struct.pack("<2I", 0x14000000, 0xd65f03c0),
                              tuple(Relocation(o, 0, True, 4, True, 2) for o in offsets))
            with self.subTest(offsets=offsets), patch("runtime.object_execution.extract",
                 return_value=((section,), (Symbol(b"_entry", 15, 1, 0x1000),))):
                with self.assertRaises(ValueError):
                    execute_object(b"")
