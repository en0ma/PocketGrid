"""Bounded laboratory execution of a MOVZ / external tail-branch object."""
from runtime.macho_records import extract
from runtime.arm64_decode import decode

def execute_object(image, *, max_steps=64, entry=b"_entry"):
    if type(max_steps) is not int or not 1 <= max_steps <= 10000:
        raise ValueError("invalid step budget")
    sections, symbols = extract(image)
    text = [s for s in sections if s.name == b"__text" and s.segment == b"__TEXT"]
    if len(text) != 1:
        raise ValueError("expected one text section")
    section = text[0]
    if not section.data or len(section.data) % 4:
        raise ValueError("invalid text size")
    relocations = {}
    for r in section.relocations:
        if (r.offset % 4 or r.offset in relocations or not r.external
                or not r.pcrel or r.width != 4 or r.kind != 2):
            raise ValueError("unsupported relocation")
        symbol = symbols[r.symbol]
        if symbol.name != b"_host_add" or symbol.kind != 1 or symbol.section != 0:
            raise ValueError("unapproved host symbol")
        relocations[r.offset] = symbol.name
    registers = [0] * 31
    matches = [s for s in symbols if s.name == entry and s.kind & 0x0e == 0x0e]
    if len(matches) != 1 or not 1 <= matches[0].section <= len(sections) or sections[matches[0].section-1] is not section:
        raise ValueError("missing or invalid entry symbol")
    pc = matches[0].value - section.address
    for _ in range(max_steps):
        if pc < 0 or pc % 4 or pc+4 > len(section.data):
            raise ValueError("instruction fetch outside text")
        ins = decode(int.from_bytes(section.data[pc:pc+4],"little"))
        if pc in relocations:
            if ins.op != "b" or ins.immediate != 0:
                raise ValueError("unsupported relocated instruction")
            return (registers[0]+registers[1]) & ((1<<64)-1)
        if ins.op == "movz":
            if ins.rd != 31:
                registers[ins.rd] = ins.immediate
            pc += 4
        elif ins.op in ("add", "sub", "and", "orr", "eor"):
            if ins.operand == "immediate" and (ins.rn == 31 or ins.rd == 31):
                raise ValueError("stack pointer arithmetic not yet supported")
            mask = (1 << ins.width) - 1
            a = (0 if ins.rn == 31 else registers[ins.rn]) & mask
            if ins.operand == "immediate":
                b = ins.immediate
            elif ins.operand == "register":
                b = (0 if ins.rm == 31 else registers[ins.rm]) & mask
                n = ins.shift
                if ins.shift_kind == 0:
                    b = (b << n) & mask
                elif ins.shift_kind == 1:
                    b >>= n
                elif ins.shift_kind == 2:
                    b = ((b - (1 << ins.width) if b >> (ins.width - 1) else b) >> n) & mask
                else:
                    b = ((b >> n) | (b << (ins.width - n))) & mask
            else:
                raise ValueError("unsupported operand")
            result = {"add": lambda: a+b, "sub": lambda: a-b,
                      "and": lambda: a&b, "orr": lambda: a|b,
                      "eor": lambda: a^b}[ins.op]() & mask
            if ins.rd != 31:
                registers[ins.rd] = result
            pc += 4
        elif ins.op == "ret":
            return registers[0]
        elif ins.op == "b":
            pc += ins.immediate
    raise ValueError("instruction budget exhausted")
