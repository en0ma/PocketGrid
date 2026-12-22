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
    rt2: int = 0
    mode: str = "offset"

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
    if word & 0x3e000000 == 0x28000000:
        opc, mode = (word >> 30) & 3, (word >> 23) & 3
        if opc not in (0, 2) or mode == 0:
            raise ValueError("unsupported pair encoding")
        width = 64 if opc == 2 else 32
        imm = (word >> 15) & 127
        if imm & 64:
            imm -= 128
        rt2 = (word >> 10) & 31
        load_pair = bool(word & (1 << 22))
        if (load_pair and rd == rt2) or (mode != 2 and rn != 31 and rn in (rd, rt2)):
            raise ValueError("overlapping pair registers")
        return Instruction("ldp" if load_pair else "stp", rd, width,
                           imm * (width // 8), rn=rn, rt2=rt2,
                           mode={1:"post",2:"offset",3:"pre"}[mode])
    if word & 0x3f800000 == 0x38000000:
        mode = (word >> 10) & 3
        if word & (1 << 21) or mode not in (1, 3):
            raise ValueError("unsupported indexed encoding")
        size = 1 << (word >> 30)
        imm = (word >> 12) & 511
        if imm & 256:
            imm -= 512
        if rn != 31 and rn == rd:
            raise ValueError("overlapping writeback registers")
        return Instruction("ldr" if word & (1 << 22) else "str", rd, size*8,
                           imm, rn=rn, mode="pre" if mode == 3 else "post")
    if word & 0x7f800000 == 0x53000000:
        immr, imms = (word >> 16) & 63, (word >> 10) & 63
        if ((word >> 22) & 1) != (width == 64) or not 0 < immr < width or imms != immr-1:
            raise ValueError("unsupported bitfield encoding")
        return Instruction("lsl", rd, width, width-immr, rn=rn)
    raise ValueError("unsupported instruction")
