"""Bounded laboratory execution of a MOVZ / external tail-branch object."""
from runtime.macho_records import extract
from runtime.arm64_decode import decode
from runtime.guest_memory import GuestMemory
from runtime.arm64_memory import load, store, load_pair, store_pair
from runtime.arm64_calls import resolve_relocation, check_internal_target, return_address, branch_link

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
        if (type(r.offset) is not int or r.offset < 0 or r.offset + 4 > len(section.data)
                or r.offset % 4 or r.offset in relocations
                or not r.pcrel or r.width != 4 or r.kind != 2):
            raise ValueError("unsupported relocation")
        if r.external and not 0 <= r.symbol < len(symbols):
            raise ValueError("missing relocation symbol")
        symbol = symbols[r.symbol] if r.external else None
        if symbol is not None and symbol.section == 0:
            if symbol.name != b"_host_add" or symbol.kind != 1:
                raise ValueError("unapproved host symbol")
            relocations[r.offset] = None
        else:
            if symbol is not None and (symbol.kind & 0x0e != 0x0e or not 1 <= symbol.section <= len(sections) or sections[symbol.section-1] is not section):
                raise ValueError("unsupported internal symbol")
            if not r.external and r.symbol != sections.index(section)+1:
                raise ValueError("unsupported internal section")
            relocations[r.offset] = resolve_relocation(r, section, sections, symbols) - section.address
    registers = [0] * 31
    sentinel = (1 << 64) - 1
    registers[30] = sentinel
    stack_size = 65536
    memory = GuestMemory(stack_size)
    sp = stack_size
    matches = [s for s in symbols if s.name == entry and s.kind & 0x0e == 0x0e]
    if len(matches) != 1 or not 1 <= matches[0].section <= len(sections) or sections[matches[0].section-1] is not section:
        raise ValueError("missing or invalid entry symbol")
    pc = matches[0].value - section.address
    for _ in range(max_steps):
        if pc < 0 or pc % 4 or pc+4 > len(section.data):
            raise ValueError("instruction fetch outside text")
        ins = decode(int.from_bytes(section.data[pc:pc+4],"little"))
        if pc in relocations:
            if ins.op not in ("b", "bl") or ins.immediate != 0:
                raise ValueError("unsupported relocated instruction")
            target = relocations[pc]
            if target is None:
                if ins.op != "b" or registers[30] != sentinel:
                    raise ValueError("unsupported host call")
                return (registers[0]+registers[1]) & ((1<<64)-1)
            if ins.op == "bl":
                branch_link(registers, return_address(section.address + pc))
            pc = target
            continue
        if ins.op == "movz":
            if ins.rd != 31:
                registers[ins.rd] = ins.immediate
            pc += 4
        elif ins.op in ("add", "sub", "and", "orr", "eor"):
            sp_form = ins.operand == "immediate"
            mask = (1 << ins.width) - 1
            a = ((sp if sp_form else 0) if ins.rn == 31 else registers[ins.rn]) & mask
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
            elif sp_form:
                if result > stack_size or result % 16:
                    raise ValueError("invalid stack pointer")
                sp = result
            pc += 4
        elif ins.op == "lsl":
            if ins.rd != 31:
                registers[ins.rd] = ((0 if ins.rn == 31 else registers[ins.rn]) << ins.immediate) & ((1 << ins.width)-1)
            pc += 4
        elif ins.op in ("ldr", "str", "ldp", "stp"):
            base = sp if ins.rn == 31 else registers[ins.rn]
            target = base + ins.immediate
            address = base if ins.mode == "post" else target
            writeback = ins.mode != "offset"
            if writeback and (not 0 <= target < 1 << 64 or
                              (ins.rn == 31 and (target > stack_size or target % 16))):
                raise ValueError("invalid writeback")
            width = ins.width // 8
            mask = (1 << ins.width)-1
            def reg(index):
                return (0 if index == 31 else registers[index]) & mask
            if ins.op == "ldp":
                first, second = load_pair(memory, 0, stack_size, address, width)
                if ins.rd != 31:
                    registers[ins.rd] = first
                if ins.rt2 != 31:
                    registers[ins.rt2] = second
            elif ins.op == "stp":
                store_pair(memory, 0, stack_size, address, reg(ins.rd), reg(ins.rt2), width)
            elif ins.op == "ldr":
                value = load(memory, 0, stack_size, address, width)
                if ins.rd != 31:
                    registers[ins.rd] = value
            else:
                store(memory, 0, stack_size, address, reg(ins.rd), width)
            if writeback:
                if ins.rn == 31:
                    sp = target
                else:
                    registers[ins.rn] = target
            pc += 4
        elif ins.op == "ret":
            if registers[30] == sentinel:
                return registers[0]
            pc = check_internal_target(registers[30], section)
        elif ins.op in ("b", "bl"):
            target = check_internal_target(section.address + pc + ins.immediate, section)
            if ins.op == "bl":
                branch_link(registers, return_address(section.address + pc))
            pc = target
    raise ValueError("instruction budget exhausted")
