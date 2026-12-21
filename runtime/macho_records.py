"""Read file-backed sections, nlist64 symbols and ordinary relocation records."""
import struct
from dataclasses import dataclass
from runtime.macho_object import parse_object, LC_SEGMENT_64, LC_SYMTAB

@dataclass(frozen=True)
class Relocation:
    offset: int
    symbol: int
    pcrel: bool
    width: int
    external: bool
    kind: int

@dataclass(frozen=True)
class Section:
    name: bytes
    segment: bytes
    address: int
    data: bytes
    relocations: tuple

@dataclass(frozen=True)
class Symbol:
    name: bytes
    kind: int
    section: int
    value: int

def extract(data):
    data = bytes(data)
    obj = parse_object(data)
    end = 32 + obj.sizeofcmds
    def span(offset, length):
        if offset < end or offset > len(data) or length > len(data)-offset:
            raise ValueError("invalid file range")
        return data[offset:offset+length]
    sections, symbols = [], []
    tables = [c for c in obj.commands if c.cmd == LC_SYMTAB]
    if len(tables) > 1:
        raise ValueError("duplicate symbol table")
    if tables:
        f = tables[0].fields
        strings = span(f["stroff"], f["strsize"])
        for index, kind, section, desc, value in struct.iter_unpack("<IBBHQ", span(f["symoff"],16*f["nsyms"])):
            stop = strings.find(b"\0", index)
            if stop < 0:
                raise ValueError("invalid symbol name")
            symbols.append(Symbol(strings[index:stop],kind,section,value))
    for c in obj.commands:
        if c.cmd != LC_SEGMENT_64:
            continue
        for i in range(c.fields["nsects"]):
            name,seg,addr,size,off,align,rel,nrel,flags,_,_,_ = struct.unpack_from("<16s16sQQIIIIIIII",c.data,72+80*i)
            if flags & 255 in (1,12,18):
                raise ValueError("zero-fill sections not supported")
            body = span(off,size) if size else b""
            relocations = []
            for offset, info in struct.iter_unpack("<iI",span(rel,8*nrel) if nrel else b""):
                width = 1 << ((info >> 25)&3)
                symbol = info & 0xffffff
                external = bool(info & (1<<27))
                if offset < 0 or offset+width > size or (external and symbol >= len(symbols)):
                    raise ValueError("invalid relocation")
                relocations.append(Relocation(offset,symbol,bool(info&(1<<24)),width,external,info>>28))
            sections.append(Section(name.rstrip(b"\0"),seg.rstrip(b"\0"),addr,body,tuple(relocations)))
    return tuple(sections),tuple(symbols)
