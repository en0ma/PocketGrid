import unittest
from runtime.guest_memory import GuestMemory
from runtime.arm64_memory import (
    load_u8, load_u16, load_u32, load_u64,
    store_u8, store_u16, store_u32, store_u64,
    load, store,
    stack_push, stack_pop,
)

BASE, SIZE = 8, 32


def region(size=64, base=BASE, span=SIZE):
    return GuestMemory(size), base, span


class LoadStoreWidthTests(unittest.TestCase):
    def test_byte_roundtrip(self):
        mem, base, size = region()
        store_u8(mem, base, size, base + 3, 0xA5)
        self.assertEqual(load_u8(mem, base, size, base + 3), 0xA5)
        self.assertEqual(mem.read(base + 3, 1), b"\xa5")
        self.assertEqual(load_u8(mem, base, size, base + SIZE - 1), 0)

    def test_halfword_roundtrip(self):
        mem, base, size = region()
        store_u16(mem, base, size, base + 2, 0x1234)
        self.assertEqual(load_u16(mem, base, size, base + 2), 0x1234)
        self.assertEqual(mem.read(base + 2, 2), bytes.fromhex("3412"))
        self.assertEqual(load_u16(mem, base, size, base + SIZE - 2), 0)

    def test_word_roundtrip(self):
        mem, base, size = region()
        store_u32(mem, base, size, base + 4, 0xDEADBEEF)
        self.assertEqual(load_u32(mem, base, size, base + 4), 0xDEADBEEF)
        self.assertEqual(mem.read(base + 4, 4), bytes.fromhex("efbeadde"))
        self.assertEqual(load_u32(mem, base, size, base + SIZE - 4), 0)

    def test_doubleword_roundtrip(self):
        mem, base, size = region()
        store_u64(mem, base, size, base + 8, 0x0102030405060708)
        self.assertEqual(load_u64(mem, base, size, base + 8), 0x0102030405060708)
        self.assertEqual(mem.read(base + 8, 8), bytes.fromhex("0807060504030201"))
        self.assertEqual(load_u64(mem, base, size, base + SIZE - 8), 0)

    def test_little_endian_byte_order(self):
        mem, base, size = region()
        store_u64(mem, base, size, base, 0x8877665544332211)
        self.assertEqual(mem.read(base, 8), bytes.fromhex("1122334455667788"))
        self.assertEqual(load_u32(mem, base, size, base), 0x44332211)
        self.assertEqual(load_u16(mem, base, size, base), 0x2211)
        self.assertEqual(load_u8(mem, base, size, base), 0x11)
        self.assertEqual(load_u8(mem, base, size, base + 7), 0x88)

    def test_generic_load_store_widths(self):
        mem, base, size = region()
        for width, value in ((1, 0xAB), (2, 0xABCD), (4, 0xABCDEF01), (8, 0x0123456789ABCDEF)):
            store(mem, base, size, base, value, width)
            self.assertEqual(load(mem, base, size, base, width), value)
        self.assertEqual(load(mem, base, size, base, 8), 0x0123456789ABCDEF)

    def test_width_limits(self):
        mem, base, size = region()
        store_u8(mem, base, size, base, 255)
        self.assertEqual(load_u8(mem, base, size, base), 255)
        store_u16(mem, base, size, base, 65535)
        self.assertEqual(load_u16(mem, base, size, base), 65535)
        store_u32(mem, base, size, base, 2 ** 32 - 1)
        self.assertEqual(load_u32(mem, base, size, base), 2 ** 32 - 1)
        store_u64(mem, base, size, base, 2 ** 64 - 1)
        self.assertEqual(load_u64(mem, base, size, base), 2 ** 64 - 1)


class AlignmentTests(unittest.TestCase):
    def test_aligned_accesses_accepted(self):
        mem, base, size = region()
        store_u16(mem, base, size, base + 2, 1)
        store_u32(mem, base, size, base + 4, 1)
        store_u64(mem, base, size, base + 8, 1)
        self.assertEqual(load_u16(mem, base, size, base + 2), 1)
        self.assertEqual(load_u32(mem, base, size, base + 4), 1)
        self.assertEqual(load_u64(mem, base, size, base + 8), 1)

    def test_unaligned_load_store_rejected(self):
        mem, base, size = region()
        for load_fn, addr in ((load_u16, base + 1), (load_u32, base + 2), (load_u64, base + 4)):
            with self.assertRaises(ValueError):
                load_fn(mem, base, size, addr)
        for store_fn, addr in ((store_u16, base + 1), (store_u32, base + 2), (store_u64, base + 4)):
            with self.assertRaises(ValueError):
                store_fn(mem, base, size, addr, 0)
        with self.assertRaises(ValueError):
            load(mem, base, size, base + 1, 2)
        with self.assertRaises(ValueError):
            store(mem, base, size, base + 1, 0, 2)
        with self.assertRaises(ValueError):
            load(mem, base, size, base + 2, 4)
        with self.assertRaises(ValueError):
            store(mem, base, size, base + 2, 0, 4)
        with self.assertRaises(ValueError):
            load(mem, base, size, base + 4, 8)
        with self.assertRaises(ValueError):
            store(mem, base, size, base + 4, 0, 8)

    def test_unaligned_byte_never_rejected(self):
        mem, base, size = region()
        store_u8(mem, base, size, base + 1, 7)
        self.assertEqual(load_u8(mem, base, size, base + 1), 7)

    def test_unaligned_rejection_leaves_memory_unchanged(self):
        mem, base, size = region()
        mem.write(base, b"\x00" * SIZE)
        snapshot = mem.read(base, SIZE)
        with self.assertRaises(ValueError):
            store_u64(mem, base, size, base + 4, 0x1234567890ABCDEF)
        self.assertEqual(mem.read(base, SIZE), snapshot)


class BoundsTests(unittest.TestCase):
    def test_in_bounds_boundaries(self):
        mem, base, size = region()
        store_u8(mem, base, size, base + SIZE - 1, 1)
        store_u16(mem, base, size, base + SIZE - 2, 1)
        store_u32(mem, base, size, base + SIZE - 4, 1)
        store_u64(mem, base, size, base + SIZE - 8, 1)
        self.assertEqual(load_u64(mem, base, size, base + SIZE - 8), 1)

    def test_out_of_bounds_rejected(self):
        mem, base, size = region()
        cases = [base - 1, base + SIZE, 2 ** 64]
        for addr in cases:
            for load_fn in (load_u8, load_u16, load_u32, load_u64):
                with self.assertRaises(ValueError):
                    load_fn(mem, base, size, addr)
            for store_fn in (store_u8, store_u16, store_u32, store_u64):
                with self.assertRaises(ValueError):
                    store_fn(mem, base, size, addr, 0)
        for width in (1, 2, 4, 8):
            with self.assertRaises(ValueError):
                load(mem, base, size, base + SIZE, width)
            with self.assertRaises(ValueError):
                store(mem, base, size, base + SIZE, 0, width)

    def test_outside_region_but_inside_mem_rejected(self):
        mem = GuestMemory(64)
        with self.assertRaises(ValueError):
            load_u32(mem, 16, 16, 8)
        with self.assertRaises(ValueError):
            store_u32(mem, 16, 16, 8, 0)
        self.assertEqual(load_u32(mem, 16, 16, 16), 0)

    def test_below_region_rejected(self):
        mem, base, size = region()
        with self.assertRaises(ValueError):
            load_u8(mem, base, size, base - 1)
        with self.assertRaises(ValueError):
            store_u8(mem, base, size, base - 1, 0)

    def test_invalid_region_bounds(self):
        mem = GuestMemory(64)
        for bad_base, bad_size in ((-1, 8), (8, -1), (True, 8), (8, True)):
            with self.assertRaises(ValueError):
                load_u8(mem, bad_base, bad_size, 8)
            with self.assertRaises(ValueError):
                stack_push(mem, bad_base, bad_size, 16, 0, 4)


class ValueRangeTests(unittest.TestCase):
    def test_store_value_range_rejected(self):
        mem, base, size = region()
        for store_fn, limit in ((store_u8, 256), (store_u16, 65536), (store_u32, 2 ** 32), (store_u64, 2 ** 64)):
            with self.assertRaises(ValueError):
                store_fn(mem, base, size, base, -1)
            with self.assertRaises(ValueError):
                store_fn(mem, base, size, base, limit)
            with self.assertRaises(ValueError):
                store_fn(mem, base, size, base, True)
            with self.assertRaises(ValueError):
                store_fn(mem, base, size, base, 1.5)
        with self.assertRaises(ValueError):
            store(mem, base, size, base, -1, 4)

    def test_rejected_store_keeps_prior_value(self):
        mem, base, size = region()
        store_u32(mem, base, size, base, 0xCAFEBABE)
        with self.assertRaises(ValueError):
            store_u32(mem, base, size, base, 2 ** 32)
        self.assertEqual(load_u32(mem, base, size, base), 0xCAFEBABE)


class MalformedWidthTests(unittest.TestCase):
    def test_load_store_malformed_width(self):
        mem, base, size = region()
        for width in (0, 3, 16, True, None, 1.5, -4):
            with self.assertRaises(ValueError):
                load(mem, base, size, base, width)
            with self.assertRaises(ValueError):
                store(mem, base, size, base, 0, width)

    def test_stack_malformed_width(self):
        mem, base, size = region()
        for width in (1, 2, 16, True, None, 1.5, -4):
            with self.assertRaises(ValueError):
                stack_push(mem, base, size, base + SIZE, 0, width)
            with self.assertRaises(ValueError):
                stack_pop(mem, base, size, base + SIZE, width)
        self.assertEqual(mem.read(base, SIZE), bytes(SIZE))


class StackTests(unittest.TestCase):
    def test_push_word_roundtrip(self):
        mem, base, size = region()
        sp = base + SIZE
        new_sp = stack_push(mem, base, size, sp, 0x12345678, 4)
        self.assertEqual(new_sp, sp - 4)
        self.assertEqual(mem.read(new_sp, 4), bytes.fromhex("78563412"))
        value, sp2 = stack_pop(mem, base, size, new_sp, 4)
        self.assertEqual(value, 0x12345678)
        self.assertEqual(sp2, sp)

    def test_push_doubleword_roundtrip(self):
        mem, base, size = region()
        sp = base + SIZE
        new_sp = stack_push(mem, base, size, sp, 0x0123456789ABCDEF, 8)
        self.assertEqual(new_sp, sp - 8)
        self.assertEqual(mem.read(new_sp, 8), bytes.fromhex("efcdab8967452301"))
        value, sp2 = stack_pop(mem, base, size, new_sp, 8)
        self.assertEqual(value, 0x0123456789ABCDEF)
        self.assertEqual(sp2, sp)

    def test_stack_lifo_doubleword_then_word(self):
        mem, base, size = region()
        sp = base + SIZE
        sp = stack_push(mem, base, size, sp, 0x2222222222222222, 8)
        sp = stack_push(mem, base, size, sp, 0x11111111, 4)
        value, sp = stack_pop(mem, base, size, sp, 4)
        self.assertEqual(value, 0x11111111)
        value, sp = stack_pop(mem, base, size, sp, 8)
        self.assertEqual(value, 0x2222222222222222)
        self.assertEqual(sp, base + SIZE)

    def test_stack_alignment_rejected(self):
        mem, base, size = region()
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, base + 10, 0, 4)
        with self.assertRaises(ValueError):
            stack_pop(mem, base, size, base + 2, 8)
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, base + 10, 0, 8)

    def test_stack_bounds_rejected(self):
        mem, base, size = region()
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, base, 0, 4)
        with self.assertRaises(ValueError):
            stack_pop(mem, base, size, base + SIZE, 4)
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, base + SIZE + 4, 0, 4)
        with self.assertRaises(ValueError):
            stack_pop(mem, base, size, base + SIZE, 8)

    def test_stack_rejected_leaves_memory_unchanged(self):
        mem, base, size = region()
        sp = base + SIZE
        snapshot = mem.read(base, SIZE)
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, sp + 1, 0x12345678, 4)
        with self.assertRaises(ValueError):
            stack_pop(mem, base, size, sp, 16)
        self.assertEqual(mem.read(base, SIZE), snapshot)

    def test_stack_value_range(self):
        mem, base, size = region()
        sp = base + SIZE
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, sp, 2 ** 32, 4)
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, sp, -1, 8)
        with self.assertRaises(ValueError):
            stack_push(mem, base, size, sp, True, 4)
        self.assertEqual(mem.read(base, SIZE), bytes(SIZE))

    def test_stack_pointer_non_integer(self):
        mem, base, size = region()
        for bad_sp in (True, None, 1.5, "16"):
            with self.assertRaises(ValueError):
                stack_push(mem, base, size, bad_sp, 0, 4)
            with self.assertRaises(ValueError):
                stack_pop(mem, base, size, bad_sp, 4)

    def test_stack_region_isolation(self):
        a = GuestMemory(64)
        b = GuestMemory(64)
        stack_push(a, BASE, SIZE, BASE + SIZE, 0xABCD1234, 4)
        self.assertEqual(b.read(BASE, SIZE), bytes(SIZE))
        value, _ = stack_pop(a, BASE, SIZE, BASE + SIZE - 4, 4)
        self.assertEqual(value, 0xABCD1234)
