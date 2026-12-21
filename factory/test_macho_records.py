import struct
import unittest
from runtime.macho_records import extract

def fixture():
    header = struct.pack("<8I",0xfeedfacf,0x100000c,0,1,2,176,0,0)
    segment = struct.pack("<II16sQQQQiiII",25,152,b"",0,12,208,12,7,7,1,0)
    section = struct.pack("<16s16sQQIIIIIIII",b"__text",b"__TEXT",0,12,208,2,220,1,0x80000400,0,0,0)
    strings = b"\0_host_add\0_entry\0"
    symtab = struct.pack("<6I",2,24,228,2,260,len(strings))
    return header+segment+section+symtab+struct.pack("<3I",0x52800260,0x528002e1,0x14000000)+struct.pack("<II",8,0x2d000000)+struct.pack("<IBBHQ",1,1,0,0,0)+struct.pack("<IBBHQ",11,15,1,0,0)+strings

class RecordsTests(unittest.TestCase):
    def test_extract(self):
        sections,symbols = extract(fixture())
        self.assertEqual(sections[0].name,b"__text")
        self.assertEqual(symbols[0].name,b"_host_add")
        r=sections[0].relocations[0]
        self.assertEqual((r.offset,r.symbol,r.width,r.kind,r.external,r.pcrel),(8,0,4,2,True,True))
    def test_bad_relocation(self):
        data=bytearray(fixture())
        struct.pack_into("<I",data,220,12)
        with self.assertRaises(ValueError):
            extract(data)
    def test_bad_symbol(self):
        data=bytearray(fixture())
        struct.pack_into("<I",data,228,999)
        with self.assertRaises(ValueError):
            extract(data)
