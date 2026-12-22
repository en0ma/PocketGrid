"""Internal guest call/return and object-internal relocation helpers.

Helper contract
---------------
Internal call/return helpers manage guest-to-guest branch-link and return
within one object text section:

- LinkSave keeps a bounded host-side save area for guest link register
  (x30) values around internal branch-links.  save() fails closed on
  overflow past the configured depth, restore() fails closed on underflow.
- StepBudget bounds instruction stepping; take() fails closed with
  "step budget exhausted" once the budget is spent.
- check_internal_target(target, section) resolves an internal branch target
  to a section offset, failing closed with ValueError when the target lies
  outside the text region or is not instruction aligned.
- bl_target(word, pc, section) decodes an unconditional branch-link (BL)
  immediate to a validated internal target; BLR and other encodings raise
  ValueError (unsupported) instead of guessing.

Relocation helpers resolve object-internal relocation records into
executable branch targets.  A record is object-internal when its target
lives inside the object: symbol-relative (r_extern set, symbol defined in
this object) or section-relative (r_extern clear, symbol is a 1-based
section ordinal).

Supported relocation kinds (Apple mach-o/reloc.h ARM64_RELOC_*):
- ARM64_RELOC_BRANCH26 (kind 2): pc-relative branch-link/branch to a
  symbol-relative or section-relative target, width 4 bytes (r_length 2).

Every other kind, width or pcrel combination raises ValueError
fail-closed, as do missing symbols, missing sections, malformed record
fields and unreachable targets (branch26_field).  Undefined external
symbols (for example host-call entry points) are not object-internal and
raise ValueError as missing symbols; host boundaries stay with the
execution engine.
"""
from runtime.arm64_decode import decode
from runtime.macho_records import Relocation

LINK_REGISTER = 30
LINK_SAVE_DEFAULT_DEPTH = 64
STEP_BUDGET_DEFAULT = 64
STEP_BUDGET_MAX = 10000
ARM64_RELOC_BRANCH26 = 2
SUPPORTED_RELOCATION_KINDS = (ARM64_RELOC_BRANCH26,)
BRANCH26_WIDTH = 4


def _mask64(value):
    return value & ((1 << 64) - 1)


def _check_int(value, message):
    if type(value) is not int or isinstance(value, bool):
        raise ValueError(message)
    return value


class LinkSave:
    """Bounded save area for guest link register values around branch-links."""

    def __init__(self, depth=LINK_SAVE_DEFAULT_DEPTH):
        _check_int(depth, "invalid link save depth")
        if not 1 <= depth <= 1024:
            raise ValueError("invalid link save depth")
        self._depth = depth
        self._stack = []

    @property
    def depth(self):
        return self._depth

    def save(self, value):
        _check_int(value, "invalid link register value")
        if not 0 <= value < (1 << 64):
            raise ValueError("invalid link register value")
        if len(self._stack) >= self._depth:
            raise ValueError("link save overflow")
        self._stack.append(value)

    def restore(self):
        if not self._stack:
            raise ValueError("link save underflow")
        return self._stack.pop()

    def __len__(self):
        return len(self._stack)


class StepBudget:
    """Bounded step counter; take() fails closed when the budget is spent."""

    def __init__(self, limit=STEP_BUDGET_DEFAULT):
        _check_int(limit, "invalid step budget")
        if not 1 <= limit <= STEP_BUDGET_MAX:
            raise ValueError("invalid step budget")
        self.remaining = limit

    def take(self):
        if self.remaining <= 0:
            raise ValueError("step budget exhausted")
        self.remaining -= 1

    def __repr__(self):
        return "StepBudget(remaining=%d)" % self.remaining


def check_internal_target(target, section):
    """Validate an internal branch target inside one text section.

    Returns the instruction offset relative to section.address.  Raises
    ValueError fail-closed when the target is outside the text region or
    not instruction aligned.
    """
    _check_int(target, "invalid branch target")
    data = section.data
    start = _check_int(section.address, "invalid section address")
    end = start + len(data)
    if target < start or target >= end:
        raise ValueError("branch target outside text region")
    offset = target - start
    if offset % 4 or offset + 4 > len(data):
        raise ValueError("unaligned branch target")
    return offset


def return_address(pc):
    """Return address left by a branch-link executed at guest pc."""
    _check_int(pc, "invalid program counter")
    if not 0 <= pc < (1 << 64):
        raise ValueError("invalid program counter")
    return _mask64(pc + 4)


def bl_target(word, pc, section):
    """Decode BL immediate at guest pc to a validated internal target."""
    _check_int(word, "invalid instruction word")
    if not 0 <= word < (1 << 32):
        raise ValueError("invalid instruction word")
    _check_int(pc, "invalid program counter")
    if not 0 <= pc < (1 << 64):
        raise ValueError("invalid program counter")
    if word & 0xfc000000 != 0x94000000:
        raise ValueError("unsupported branch-link encoding")
    imm = word & 0x3ffffff
    if imm & 0x2000000:
        imm -= 1 << 26
    target = _mask64(pc + imm * 4)
    check_internal_target(target, section)
    return target


def _check_registers(registers):
    """Fail closed before touching guest registers shorter than the link register."""
    try:
        length = len(registers)
    except TypeError:
        raise ValueError("invalid registers")
    if length < LINK_REGISTER + 1:
        raise ValueError("registers too short")
    return registers


def save_link(link_save, registers):
    """Save the guest link register around an internal branch-link."""
    _check_registers(registers)
    link_save.save(_check_int(registers[LINK_REGISTER], "invalid link register"))


def restore_link(link_save, registers):
    """Restore the saved guest link register after an internal return."""
    _check_registers(registers)
    registers[LINK_REGISTER] = link_save.restore()


def branch_link(registers, return_at):
    """Set the guest link register to the branch-link return address."""
    _check_int(return_at, "invalid return address")
    if not 0 <= return_at < (1 << 64):
        raise ValueError("invalid return address")
    registers[LINK_REGISTER] = _mask64(return_at)


def branch26_field(target, site):
    """Encode a pc-relative BRANCH26 immediate reaching target from site.

    Raises ValueError fail-closed when the displacement is unaligned or
    outside the signed 26-bit instruction field.
    """
    _check_int(target, "invalid branch target")
    _check_int(site, "invalid relocation site")
    delta = target - site
    if delta % 4:
        raise ValueError("unaligned branch displacement")
    field = delta // 4
    if not -(1 << 25) <= field < (1 << 25):
        raise ValueError("branch target out of range")
    return field


def _record_fields(reloc):
    offset = _check_int(reloc.offset, "invalid relocation offset")
    symbol = _check_int(reloc.symbol, "invalid relocation symbol")
    width = _check_int(reloc.width, "invalid relocation width")
    kind = _check_int(reloc.kind, "invalid relocation kind")
    pcrel = reloc.pcrel
    external = reloc.external
    if type(pcrel) is not bool or type(external) is not bool:
        raise ValueError("invalid relocation flags")
    return offset, symbol, width, kind, pcrel, external


def resolve_relocation(reloc, section, sections, symbols, addend=0):
    """Resolve one object-internal relocation record to an executable branch target.

    symbol-relative records use the referenced symbol's value; section-relative
    records use the referenced section's address; addend is added to the base.
    Raises ValueError fail-closed on unsupported kinds, widths, pcrel
    combinations, malformed records, missing symbols or missing sections.
    """
    offset, symbol_index, width, kind, pcrel, external = _record_fields(reloc)
    _check_int(addend, "invalid relocation addend")
    if kind not in SUPPORTED_RELOCATION_KINDS:
        raise ValueError("unsupported relocation kind %d" % kind)
    if kind == ARM64_RELOC_BRANCH26:
        if width != BRANCH26_WIDTH:
            raise ValueError("unsupported relocation width %d" % width)
        if not pcrel:
            raise ValueError("unsupported non-pc-relative branch relocation")
    if offset % 4:
        raise ValueError("unaligned relocation site")
    if offset < 0 or offset + BRANCH26_WIDTH > len(section.data):
        raise ValueError("relocation site outside section data")
    site = _check_int(section.address, "invalid section address") + offset
    if external:
        if not 0 <= symbol_index < len(symbols):
            raise ValueError("missing relocation symbol")
        symbol = symbols[symbol_index]
        defined_section = _check_int(symbol.section, "invalid symbol section")
        if not 1 <= defined_section <= len(sections):
            raise ValueError("missing relocation symbol")
        base = _check_int(symbol.value, "invalid symbol value")
    else:
        if not 1 <= symbol_index <= len(sections):
            raise ValueError("missing relocation section")
        base = _check_int(sections[symbol_index - 1].address, "invalid section address")
    target = _mask64(base + addend)
    check_internal_target(target, section)
    branch26_field(target, site)
    return target


def resolve_section_relocations(section, sections, symbols, addend=0):
    """Resolve every object-internal relocation of one section.

    Returns {relocation offset: executable branch target}.  Any record
    that cannot be resolved object-internally raises ValueError fail-closed.
    """
    resolved = {}
    for reloc in section.relocations:
        if reloc.offset in resolved:
            raise ValueError("duplicate relocation site")
        resolved[reloc.offset] = resolve_relocation(reloc, section, sections, symbols, addend)
    return resolved
