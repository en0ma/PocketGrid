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
    shift: int = 0
    shift_amount: int = 0


def _ror(value, amount, size):
    amount %= size
    return ((value >> amount) | (value << (size - amount))) & ((1 << size) - 1)


def _bitmask(n, immr, imms, sf):
    """Expand the A64 logical-immediate bitmask encoding (fail-closed)."""
    if sf == 0 and n:
        raise ValueError("reserved logical immediate")
    if sf == 1 and not n:
        raise ValueError("reserved logical immediate")
    lead = 0
    for i in range(5, -1, -1):
        if (imms >> i) & 1:
            lead += 1
        else:
            break
    if n:
        if imms == 0x3f:
            raise ValueError("reserved logical immediate")
        size = 64
    else:
        if lead == 6:
            raise ValueError("reserved logical immediate")
        k = 5 - lead
        if k < 1:
            raise ValueError("reserved logical immediate")
        size = 1 << k
    e = (imms % size) + 1
    if e == size:
        raise ValueError("reserved logical immediate")
    element = _ror((1 << e) - 1, immr, size)
    total = 64 if sf else 32
    value = 0
    for _ in range(total // size):
        value = (value << size) | element
    return value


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
    sf = (word >> 31) & 1
    width = 64 if sf else 32
    op30 = (word >> 30) & 1
    s29 = (word >> 29) & 1
    if not s29 and (word >> 24) & 0x1f == 0b01011 and not (word >> 21) & 1:
        # ADD/SUB shifted register (st=00 sa=0 covers the plain register form).
        st = (word >> 22) & 3
        if st == 3:
            raise ValueError("reserved shifted register shift")
        amount = (word >> 10) & 0x3f
        if not sf and amount >> 5:
            raise ValueError("reserved shift amount")
        name = "add" if not op30 else "sub"
        return Instruction(name, word & 31, width, 0, (word >> 5) & 31,
                           (word >> 16) & 31, st, amount)
    if (word >> 24) & 0x1f == 0b01010 and not (word >> 21) & 1:
        # AND/ORR/EOR shifted register.
        opc = (word >> 29) & 3
        if opc == 3:
            raise ValueError("unsupported instruction")
        st = (word >> 22) & 3
        amount = (word >> 10) & 0x3f
        if not sf and amount >> 5:
            raise ValueError("reserved shift amount")
        name = ("and", "orr", "eor")[opc]
        return Instruction(name, word & 31, width, 0, (word >> 5) & 31,
                           (word >> 16) & 31, st, amount)
    opc = (word >> 29) & 3
    if opc != 3 and (word >> 23) & 0x3f == 0b100100:
        # AND/ORR/EOR immediate (bitmask).
        n = (word >> 22) & 1
        immr = (word >> 16) & 0x3f
        imms = (word >> 10) & 0x3f
        value = _bitmask(n, immr, imms, sf)
        name = ("and", "orr", "eor")[opc]
        return Instruction(name, word & 31, width, value, (word >> 5) & 31)
    if (word >> 24) & 0x1f == 0b10001 and not s29:
        # ADD/SUB immediate family, S=0; bit23=1 is reserved sh=10/11.
        if (word >> 23) & 1:
            raise ValueError("reserved add/sub immediate shift")
        sh = (word >> 22) & 1
        imm12 = (word >> 10) & 0xfff
        name = "add" if not (word >> 30) & 1 else "sub"
        return Instruction(name, word & 31, width, imm12 << (12 if sh else 0),
                           (word >> 5) & 31)
    raise ValueError("unsupported instruction")
