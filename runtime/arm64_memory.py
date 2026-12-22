"""ARM64 guest memory helpers: bounded load/store and stack push/pop.

Contract
--------
Every helper operates on a bounded guest memory region of a memory object
``mem`` that exposes ``read(address, length) -> bytes`` and
``write(address, data)`` (``runtime.guest_memory.GuestMemory`` satisfies
this).  The region is the half-open interval ``[base, base + size)`` inside
``mem`` and is passed explicitly to every helper; an access whose window lies
outside the region is rejected even when it would still fit inside ``mem``.

Guest integers are unsigned and little-endian.  Access widths are byte (1),
halfword (2), word (4) and doubleword (8).  An access of width ``w`` must
start at an address divisible by ``w`` (byte accesses are always aligned);
stack accesses follow the same rule for their effective address.

Failure modes: every helper fails closed and raises ``ValueError`` before
touching guest memory for malformed width, unaligned access, out-of-bounds
access, non-integer address or width, negative bounds, or a stored value
outside the unsigned range of its width.  A rejected helper leaves guest
memory unchanged (validation precedes any write).  Byte-width helpers never
raise the unaligned failure because every byte address is aligned.

Signatures
----------
load_u8(mem, base, size, address) -> int
load_u16(mem, base, size, address) -> int          halfword
load_u32(mem, base, size, address) -> int          word
load_u64(mem, base, size, address) -> int          doubleword
store_u8(mem, base, size, address, value)
store_u16(mem, base, size, address, value)         halfword
store_u32(mem, base, size, address, value)         word
store_u64(mem, base, size, address, value)         doubleword
load(mem, base, size, address, width) -> int       width in {1, 2, 4, 8}
store(mem, base, size, address, value, width)     width in {1, 2, 4, 8}
stack_push(mem, base, size, sp, value, width) -> int   new sp; width in {4, 8}
stack_pop(mem, base, size, sp, width) -> (value, new sp); width in {4, 8}

Stack semantics follow A64 pre-/post-indexed accesses on a downward-growing
stack.  ``stack_push`` stores ``value`` little-endian at ``sp - width`` and
returns ``sp - width``; ``stack_pop`` loads the word/doubleword at ``sp`` and
returns the value with the new sp ``sp + width``.  The effective access
address must be width-aligned and inside the region, and ``sp`` itself must
be an integer; a malformed stack width (not 4 or 8) is rejected before any
check of ``sp``.
"""

WIDTH_BYTE = 1
WIDTH_HALFWORD = 2
WIDTH_WORD = 4
WIDTH_DOUBLEWORD = 8

_WIDTHS = (WIDTH_BYTE, WIDTH_HALFWORD, WIDTH_WORD, WIDTH_DOUBLEWORD)
_STACK_WIDTHS = (WIDTH_WORD, WIDTH_DOUBLEWORD)
_LIMITS = {WIDTH_BYTE: 2 ** 8, WIDTH_HALFWORD: 2 ** 16,
           WIDTH_WORD: 2 ** 32, WIDTH_DOUBLEWORD: 2 ** 64}


def _check_width(width, allowed):
    if type(width) is not int or width not in allowed:
        raise ValueError("malformed width")
    return width


def _check_region(base, size):
    if type(base) is not int or type(size) is not int:
        raise ValueError("integer region bounds required")
    if base < 0 or size < 0:
        raise ValueError("invalid region bounds")
    return base, size


def _check_window(base, size, address, width):
    if type(address) is not int:
        raise ValueError("integer address required")
    if address < base or address + width > base + size:
        raise ValueError("guest memory bounds")


def _check_aligned(address, width):
    if address % width:
        raise ValueError("unaligned guest access")


def _check_value(value, width):
    if type(value) is not int or not 0 <= value < _LIMITS[width]:
        raise ValueError("value outside unsigned width range")


def _access(mem, base, size, address, width, write=False, value=None):
    width = _check_width(width, _WIDTHS)
    _check_region(base, size)
    _check_window(base, size, address, width)
    _check_aligned(address, width)
    if write:
        _check_value(value, width)
        mem.write(address, value.to_bytes(width, "little"))
        return None
    return int.from_bytes(mem.read(address, width), "little")


def load_u8(mem, base, size, address):
    """Load one byte little-endian from the region."""
    return _access(mem, base, size, address, WIDTH_BYTE)


def load_u16(mem, base, size, address):
    """Load one halfword little-endian from the region."""
    return _access(mem, base, size, address, WIDTH_HALFWORD)


def load_u32(mem, base, size, address):
    """Load one word little-endian from the region."""
    return _access(mem, base, size, address, WIDTH_WORD)


def load_u64(mem, base, size, address):
    """Load one doubleword little-endian from the region."""
    return _access(mem, base, size, address, WIDTH_DOUBLEWORD)


def store_u8(mem, base, size, address, value):
    """Store one byte little-endian into the region."""
    return _access(mem, base, size, address, WIDTH_BYTE, write=True, value=value)


def store_u16(mem, base, size, address, value):
    """Store one halfword little-endian into the region."""
    return _access(mem, base, size, address, WIDTH_HALFWORD, write=True, value=value)


def store_u32(mem, base, size, address, value):
    """Store one word little-endian into the region."""
    return _access(mem, base, size, address, WIDTH_WORD, write=True, value=value)


def store_u64(mem, base, size, address, value):
    """Store one doubleword little-endian into the region."""
    return _access(mem, base, size, address, WIDTH_DOUBLEWORD, write=True, value=value)


def load(mem, base, size, address, width):
    """Load ``width`` bytes little-endian from the region; width in {1,2,4,8}."""
    return _access(mem, base, size, address, width)


def store(mem, base, size, address, value, width):
    """Store ``value`` as ``width`` bytes little-endian; width in {1,2,4,8}."""
    return _access(mem, base, size, address, width, write=True, value=value)


def stack_push(mem, base, size, sp, value, width):
    """Push one word (4) or doubleword (8) below ``sp``; return the new sp."""
    width = _check_width(width, _STACK_WIDTHS)
    _check_region(base, size)
    if type(sp) is not int:
        raise ValueError("integer stack pointer required")
    address = sp - width
    _check_window(base, size, address, width)
    _check_aligned(address, width)
    _check_value(value, width)
    mem.write(address, value.to_bytes(width, "little"))
    return address


def stack_pop(mem, base, size, sp, width):
    """Pop one word (4) or doubleword (8) at ``sp``; return (value, new sp)."""
    width = _check_width(width, _STACK_WIDTHS)
    _check_region(base, size)
    if type(sp) is not int:
        raise ValueError("integer stack pointer required")
    _check_window(base, size, sp, width)
    _check_aligned(sp, width)
    value = int.from_bytes(mem.read(sp, width), "little")
    return value, sp + width


# Reconstructed from the surviving independent review, not the lost commit.
def load_pair(mem, base, size, address, width):
    width = _check_width(width, _STACK_WIDTHS)
    _check_region(base, size)
    _check_window(base, size, address, 2 * width)
    _check_aligned(address, 2 * width)
    data = mem.read(address, 2 * width)
    return (int.from_bytes(data[:width], "little"),
            int.from_bytes(data[width:], "little"))


def store_pair(mem, base, size, address, first, second, width):
    width = _check_width(width, _STACK_WIDTHS)
    _check_region(base, size)
    _check_window(base, size, address, 2 * width)
    _check_aligned(address, 2 * width)
    _check_value(first, width)
    _check_value(second, width)
    mem.write(address, first.to_bytes(width, "little") +
              second.to_bytes(width, "little"))


def _indexed(sp, offset, width, pre):
    _check_width(width, _STACK_WIDTHS)
    if type(sp) is not int or type(offset) is not int:
        raise ValueError("integer stack pointer and offset required")
    target = sp + offset
    return (target if pre else sp), target


def stack_push_pre(mem, base, size, sp, value, width, offset):
    address, target = _indexed(sp, offset, width, True)
    store(mem, base, size, address, value, width)
    return target


def stack_push_post(mem, base, size, sp, value, width, offset):
    address, target = _indexed(sp, offset, width, False)
    store(mem, base, size, address, value, width)
    return target


def stack_pop_pre(mem, base, size, sp, width, offset):
    address, target = _indexed(sp, offset, width, True)
    return load(mem, base, size, address, width), target


def stack_pop_post(mem, base, size, sp, width, offset):
    address, target = _indexed(sp, offset, width, False)
    return load(mem, base, size, address, width), target


def store_pair_pre(mem, base, size, sp, first, second, width, offset):
    address, target = _indexed(sp, offset, width, True)
    store_pair(mem, base, size, address, first, second, width)
    return target


def store_pair_post(mem, base, size, sp, first, second, width, offset):
    address, target = _indexed(sp, offset, width, False)
    store_pair(mem, base, size, address, first, second, width)
    return target


def load_pair_pre(mem, base, size, sp, width, offset):
    address, target = _indexed(sp, offset, width, True)
    return load_pair(mem, base, size, address, width), target


def load_pair_post(mem, base, size, sp, width, offset):
    address, target = _indexed(sp, offset, width, False)
    return load_pair(mem, base, size, address, width), target
