"""Bounded laboratory execution of ARM64 Mach-O objects (V2 integration).

Executes the accepted helper set end-to-end: arithmetic/logical decode
(runtime.arm64_decode), bounded memory access (runtime.arm64_memory),
internal calls and relocations (runtime.arm64_calls), while keeping the
baseline MOVZ / external tail-branch host-call behavior green.
"""
from runtime.macho_records import extract
from runtime.arm64_decode import decode
from runtime.guest_memory import GuestMemory
from runtime.arm64_memory import load_u64, store_u64
from runtime.arm64_calls import (
    LinkSave, bl_target, return_address, save_link, restore_link, branch_link,
    resolve_relocation, check_internal_target,
)

MEM_SIZE = 1 << 20


def _u32(value):
    return value & 0xffffffff


def _shifted(value, st, amount, width):
    mask = (1 << width) - 1
    v = value & mask
    if st == 0:
        return (v << amount) & ((1 << 64) - 1)
    if st == 1:
        return v >> amount
    if st == 2:
        sign = (v >> (width - 1)) & 1
        if sign:
            return ((v >> amount) | (((1 << amount) - 1) << (width - amount))) & ((1 << 64) - 1)
        return v >> amount
    raise ValueError("unsupported shift type")


def _write_reg(registers, rd, width, value):
    if rd == 31:
        return
    if width == 32:
        registers[rd] = _u32(value)
    else:
        registers[rd] = value & ((1 << 64) - 1)


def _read_reg(registers, rn, width):
    if rn == 31:
        raise ValueError("unsupported stack pointer operand")
    value = registers[rn]
    if width == 32:
        return _u32(value)
    return value & ((1 << 64) - 1)


def _host_boundary_relocations(section, symbols):
    relocations = {}
    for r in section.relocations:
        if (not r.external) or (0 <= r.symbol < len(symbols) and symbols[r.symbol].section != 0):
            continue  # object-internal record (symbol-relative or section-relative)
        if (r.offset % 4 or r.offset in relocations or not r.external
                or not r.pcrel or r.width != 4 or r.kind != 2):
            raise ValueError("unsupported relocation")
        symbol = symbols[r.symbol]
        if symbol.name != b"_host_add" or symbol.kind != 1 or symbol.section != 0:
            raise ValueError("unapproved host symbol")
        relocations[r.offset] = symbol.name
    return relocations


def _object_internal_relocations(section, sections, symbols):
    internal = []
    for r in section.relocations:
        if r.external:
            if not 0 <= r.symbol < len(symbols):
                raise ValueError("missing relocation symbol")
            defined = symbols[r.symbol].section
            if defined == 0:
                continue  # host boundary, handled by _host_boundary_relocations
        if type(r.offset) is not int or isinstance(r.offset, bool) or r.offset < 0 or r.offset + 4 > len(section.data):
            raise ValueError("relocation site outside text")
        if r.offset in [x.offset for x in internal]:
            raise ValueError("duplicate relocation site")
        internal.append(r)
    resolved = {}
    for r in internal:
        resolved[r.offset] = resolve_relocation(r, section, sections, symbols)
    return resolved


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
    host_relocations = _host_boundary_relocations(section, symbols)
    internal_relocations = _object_internal_relocations(section, sections, symbols)
    registers = [0] * 31
    matches = [s for s in symbols if s.name == entry and s.kind & 0x0e == 0x0e]
    if len(matches) != 1 or not 1 <= matches[0].section <= len(sections) or sections[matches[0].section-1] is not section:
        raise ValueError("missing or invalid entry symbol")
    pc = matches[0].value - section.address
    link_save = LinkSave()
    mem = GuestMemory(MEM_SIZE)
    abs_pc = lambda: section.address + pc
    for _ in range(max_steps):
        if pc < 0 or pc % 4 or pc + 4 > len(section.data):
            raise ValueError("instruction fetch outside text")
        word = int.from_bytes(section.data[pc:pc+4], "little")
        if pc in internal_relocations:
            target = internal_relocations[pc]
            if word & 0xfc000000 == 0x94000000:
                return_at = return_address(abs_pc())
                branch_link(registers, return_at)
                save_link(link_save, registers)
                pc = target - section.address
                continue
            ins = decode(word)
            if ins.op != "b":
                raise ValueError("unsupported relocated instruction")
            pc = target - section.address
            continue
        if pc in host_relocations:
            ins = decode(word)
            if ins.op != "b" or ins.immediate != 0:
                raise ValueError("unsupported relocated instruction")
            return (registers[0]+registers[1]) & ((1<<64)-1)
        if word & 0xfc000000 == 0x94000000:
            target = bl_target(word, abs_pc(), section)
            return_at = return_address(abs_pc())
            branch_link(registers, return_at)
            save_link(link_save, registers)
            pc = target - section.address
            continue
        if word & 0xffc00000 == 0xf9400000:
            rt = word & 31
            rn = (word >> 5) & 31
            if rn == 31 or rt == 31:
                raise ValueError("unsupported stack pointer operand")
            imm = ((word >> 10) & 0xfff) * 8
            addr = registers[rn] + imm
            registers[rt] = load_u64(mem, 0, MEM_SIZE, addr)
            pc += 4
            continue
        if word & 0xffc00000 == 0xf9000000:
            rt = word & 31
            rn = (word >> 5) & 31
            if rn == 31 or rt == 31:
                raise ValueError("unsupported stack pointer operand")
            imm = ((word >> 10) & 0xfff) * 8
            addr = registers[rn] + imm
            store_u64(mem, 0, MEM_SIZE, addr, registers[rt])
            pc += 4
            continue
        ins = decode(word)
        if ins.op == "movz":
            if ins.rd != 31:
                registers[ins.rd] = ins.immediate
            pc += 4
        elif ins.op == "ret":
            if len(link_save):
                restore_link(link_save, registers)
                target = registers[30]
                offset = check_internal_target(target, section)
                pc = offset
                continue
            return registers[0]
        elif ins.op == "b":
            pc += ins.immediate
        elif ins.op in ("add", "sub", "and", "orr", "eor"):
            rd, width, rn = ins.rd, ins.width, ins.rn
            a = _read_reg(registers, rn, width)
            if ins.op in ("add", "sub"):
                if ins.rm or ins.shift:
                    b = _shifted(_read_reg(registers, ins.rm, width), ins.shift, ins.shift_amount, width)
                else:
                    b = ins.immediate
                value = a + b if ins.op == "add" else a - b
            else:
                if ins.rm or ins.shift:
                    b = _shifted(_read_reg(registers, ins.rm, width), ins.shift, ins.shift_amount, width)
                else:
                    b = ins.immediate
                if ins.op == "and":
                    value = a & b
                elif ins.op == "orr":
                    value = a | b
                else:
                    value = a ^ b
            if width == 32:
                value = _u32(value)
            else:
                value = value & ((1 << 64) - 1)
            _write_reg(registers, rd, width, value)
            pc += 4
        else:
            raise ValueError("unsupported instruction")
    raise ValueError("instruction budget exhausted")
