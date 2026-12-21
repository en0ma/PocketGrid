import unittest
from runtime.guest_memory import GuestMemory

class GuestMemoryTests(unittest.TestCase):
    def test_little_endian_unaligned(self):
        m = GuestMemory(16)
        m.store_u64(1, 0x0102030405060708)
        self.assertEqual(m.read(1, 8), bytes.fromhex("0807060504030201"))
        self.assertEqual(m.load_u64(1), 0x0102030405060708)

    def test_bounds_and_atomic_failure(self):
        m = GuestMemory(8)
        for address, length in [(-1, 1), (0, -1), (8, 1), (2**64, 1), (1, 8), (True, 1)]:
            with self.assertRaises(ValueError):
                m.read(address, length)
        with self.assertRaises(ValueError):
            m.write(7, b"ab")
        self.assertEqual(m.read(0, 8), bytes(8))
        self.assertEqual(m.read(8, 0), b"")

    def test_isolation_and_integer_limits(self):
        a, b = GuestMemory(8), GuestMemory(8)
        a.store_u64(0, 2**64-1)
        self.assertEqual(b.load_u64(0), 0)
        for value in [-1, 2**64, True]:
            with self.assertRaises(ValueError):
                a.store_u64(0, value)
        self.assertEqual(a.load_u64(0), 2**64-1)

    def test_u32_little_endian_unaligned(self):
        m = GuestMemory(16)
        m.store_u32(1, 0x11223344)
        self.assertEqual(m.read(1, 4), bytes.fromhex("44332211"))
        self.assertEqual(m.load_u32(1), 0x11223344)
        m.store_u32(5, 0)
        self.assertEqual(m.load_u32(5), 0)
        self.assertEqual(m.load_u32(1), 0x11223344)

    def test_u32_bounds(self):
        m = GuestMemory(8)
        for address in [-1, 8, 5, 2**64, True]:
            with self.assertRaises(ValueError):
                m.load_u32(address)
            with self.assertRaises(ValueError):
                m.store_u32(address, 0)
        m.store_u32(4, 0xAABBCCDD)
        self.assertEqual(m.load_u32(4), 0xAABBCCDD)
        self.assertEqual(m.read(4, 4), bytes.fromhex("ddccbbaa"))

    def test_u32_exact_fit_and_limits(self):
        m = GuestMemory(4)
        m.store_u32(0, 0xCAFEBABE)
        self.assertEqual(m.load_u32(0), 0xCAFEBABE)
        self.assertEqual(m.read(0, 4), bytes.fromhex("bebafeca"))
        for address in [-1, 1, 4, 2**64]:
            with self.assertRaises(ValueError):
                m.load_u32(address)
        m.store_u32(0, 2**32 - 1)
        self.assertEqual(m.load_u32(0), 2**32 - 1)
        for value in [-1, 2**32, 2**64, True, 1.5]:
            with self.assertRaises(ValueError):
                m.store_u32(0, value)
        self.assertEqual(m.load_u32(0), 2**32 - 1)

    def test_u32_atomic_failure_and_isolation(self):
        a, b = GuestMemory(8), GuestMemory(8)
        a.store_u32(0, 0xDEADBEEF)
        self.assertEqual(b.load_u32(0), 0)
        snapshot = a.read(0, 8)
        for address in [-1, 8, 5, 2**64]:
            with self.assertRaises(ValueError):
                a.store_u32(address, 0x11223344)
        for value in [-1, 2**32, True]:
            with self.assertRaises(ValueError):
                a.store_u32(0, value)
        self.assertEqual(a.read(0, 8), snapshot)
        self.assertEqual(a.load_u32(0), 0xDEADBEEF)
        self.assertEqual(a.read(4, 4), bytes(4))

    def test_u16_little_endian_unaligned(self):
        m = GuestMemory(16)
        m.store_u16(1, 0x1234)
        self.assertEqual(m.read(1, 2), bytes.fromhex("3412"))
        self.assertEqual(m.load_u16(1), 0x1234)
        m.store_u16(5, 0)
        self.assertEqual(m.load_u16(5), 0)
        self.assertEqual(m.load_u16(1), 0x1234)

    def test_u16_bounds(self):
        m = GuestMemory(8)
        for address in [-1, 8, 7, 2**64, True]:
            with self.assertRaises(ValueError):
                m.load_u16(address)
            with self.assertRaises(ValueError):
                m.store_u16(address, 0)
        m.store_u16(6, 0xBEEF)
        self.assertEqual(m.load_u16(6), 0xBEEF)
        self.assertEqual(m.read(6, 2), bytes.fromhex("efbe"))

    def test_u16_exact_fit_and_limits(self):
        m = GuestMemory(2)
        m.store_u16(0, 0xBEEF)
        self.assertEqual(m.load_u16(0), 0xBEEF)
        self.assertEqual(m.read(0, 2), bytes.fromhex("efbe"))
        for address in [-1, 1, 2, 2**64]:
            with self.assertRaises(ValueError):
                m.load_u16(address)
            with self.assertRaises(ValueError):
                m.store_u16(address, 0)
        m.store_u16(0, 2**16 - 1)
        self.assertEqual(m.load_u16(0), 2**16 - 1)
        for value in [-1, 2**16, 2**32, 2**64, True, 1.5]:
            with self.assertRaises(ValueError):
                m.store_u16(0, value)
        self.assertEqual(m.load_u16(0), 2**16 - 1)

    def test_u16_atomic_failure_and_isolation(self):
        a, b = GuestMemory(8), GuestMemory(8)
        a.store_u16(0, 0xBEEF)
        self.assertEqual(b.load_u16(0), 0)
        snapshot = a.read(0, 8)
        for address in [-1, 8, 7, 2**64]:
            with self.assertRaises(ValueError):
                a.store_u16(address, 0x1234)
        for value in [-1, 2**16, True]:
            with self.assertRaises(ValueError):
                a.store_u16(0, value)
        self.assertEqual(a.read(0, 8), snapshot)
        self.assertEqual(a.load_u16(0), 0xBEEF)
        self.assertEqual(a.read(2, 6), bytes(6))
