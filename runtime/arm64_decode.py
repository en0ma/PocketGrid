"""Small, fail-closed A64 decoder for the initial object execution fixture."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Instruction:
    op: str
    rd: int = 0
    width: int = 0
    immediate: int = 0
    rn: int = 0
    rm: int = 0
    operand: str = ""
    shift: int = 0
    shift_kind: int = 0

def decode(word):
    if type(word) is not int or not 0 <= word < 2**32:
        raise ValueError("expected unsigned instruction word")
    if word & 0x7f800000 == 0x52800000:
        width = 64 if word >> 31 else 32
        shift = ((word >> 21) & 3) * 16
        if shift >= width:
            raise ValueError("reserved MOVZ encoding")
        return Instruction("movz", word & 31, width, ((word >> 5) & 0xffff) << shift)
    if word & 0x7c000000 == 0x14000000:
        imm = word & 0x3ffffff
        if imm & 0x2000000:
            imm -= 1 << 26
        return Instruction("bl" if word >> 31 else "b", immediate=imm * 4)
    if word == 0xd65f03c0:
        return Instruction("ret")
    width = 64 if word >> 31 else 32
    rd, rn, rm = word & 31, (word >> 5) & 31, (word >> 16) & 31
    if word & 0x3f800000 == 0x11000000:
        return Instruction("sub" if word & (1 << 30) else "add", rd, width,
                           ((word >> 10) & 4095) << (12 if word & (1 << 22) else 0),
                           rn=rn, operand="immediate")
    if word & 0x3f200000 == 0x0b000000:
        kind, shift = (word >> 22) & 3, (word >> 10) & 63
        if kind == 3 or shift >= width:
            raise ValueError("reserved arithmetic shift")
        return Instruction("sub" if word & (1 << 30) else "add", rd, width,
                           rn=rn, rm=rm, operand="register", shift=shift, shift_kind=kind)
    if word & 0x1f200000 == 0x0a000000:
        opc, kind, shift = (word >> 29) & 3, (word >> 22) & 3, (word >> 10) & 63
        if opc == 3 or shift >= width:
            raise ValueError("unsupported logical encoding")
        return Instruction(("and", "orr", "eor")[opc], rd, width,
                           rn=rn, rm=rm, operand="register", shift=shift, shift_kind=kind)
    if word & 0x3f800000 == 0x39000000:
        size = 1 << (word >> 30)
        return Instruction("ldr" if word & (1 << 22) else "str", rd, size * 8,
                           ((word >> 10) & 4095) * size, rn=rn)
    raise ValueError("unsupported instruction")
