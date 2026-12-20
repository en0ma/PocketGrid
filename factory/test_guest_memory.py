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
