import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from runtime.arm64_decode import decode
from runtime.macho_records import Section, Symbol, Relocation
from runtime.object_execution import execute_object

class CompilerPairExecutionTests(unittest.TestCase):
    def test_recorded_sequence(self):
        words = (0x91001c00,0xd65f03c0,0xa9bf7bfd,0x910003fd,
                 0x94000000,0xd37ff800,0xa8c17bfd,0xd65f03c0)
        for base in (0,0x1000):
            section=Section(b"__text",b"__TEXT",base,struct.pack("<8I",*words),
                            (Relocation(16,1,True,4,True,2),))
            symbols=(Symbol(b"_entry",15,1,base+8),Symbol(b"_helper",15,1,base))
            with patch("runtime.object_execution.extract",return_value=((section,),symbols)):
                self.assertEqual(execute_object(b""),14)

    def test_decoder_rejections(self):
        for word in (0xa80007e0,0x694007e0,0xa94003e0,0xf84003e0):
            with self.subTest(word=hex(word)), self.assertRaises(ValueError):
                decode(word)

    def test_pair_bounds(self):
        section=Section(b"__text",b"__TEXT",0,struct.pack("<2I",0xa90007e0,0xd65f03c0),())
        with patch("runtime.object_execution.extract",return_value=((section,),(Symbol(b"_entry",15,1,0),))):
            with self.assertRaises(ValueError):
                execute_object(b"")

    @unittest.skipUnless(shutil.which("clang"),"clang unavailable")
    def test_owned_compiler_object(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"multi.c"
            obj=Path(d)/"multi.o"
            src.write_text("__attribute__((noinline)) long helper(long a){return a+7;}\nlong entry(long a){return helper(a)*2;}\n")
            subprocess.run(["clang","-target","arm64-apple-ios17.0","-O1","-c",str(src),"-o",str(obj)],check=True,capture_output=True)
            self.assertEqual(execute_object(obj.read_bytes()),14)
