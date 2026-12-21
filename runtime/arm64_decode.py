"""Small, fail-closed A64 decoder for the initial object execution fixture."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Instruction:
    op: str
    rd: int = 0
    width: int = 0
    immediate: int = 0

def decode(word):
    if type(word) is not int or not 0 <= word < 2**32:
        raise ValueError("expected unsigned instruction word")
    if word & 0x7f800000 == 0x52800000:
        width = 64 if word >> 31 else 32
        shift = ((word >> 21) & 3) * 16
        if shift >= width:
            raise ValueError("reserved MOVZ encoding")
        return Instruction("movz", word & 31, width, ((word >> 5) & 0xffff) << shift)
    if word & 0xfc000000 == 0x14000000:
        imm = word & 0x3ffffff
        if imm & 0x2000000:
            imm -= 1 << 26
        return Instruction("b", immediate=imm * 4)
    if word == 0xd65f03c0:
        return Instruction("ret")
    raise ValueError("unsupported instruction")
