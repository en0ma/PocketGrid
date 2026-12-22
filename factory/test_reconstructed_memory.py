import unittest
from runtime import arm64_memory as m

class Memory:
    def __init__(self):
        self.data = bytearray(256)
        self.writes = 0
    def read(self, address, length):
        return bytes(self.data[address:address+length])
    def write(self, address, data):
        self.writes += 1
        self.data[address:address+len(data)] = data

class ReconstructedMemoryTests(unittest.TestCase):
    def test_pairs(self):
        for w in (4,8):
            mem = Memory()
            m.store_pair(mem,32,128,32,0x11223344,0x55667788,w)
            self.assertEqual(m.load_pair(mem,32,128,32,w),(0x11223344,0x55667788))
            self.assertEqual(mem.read(32,2*w),bytes.fromhex("44332211")+bytes(w-4)+bytes.fromhex("88776655")+bytes(w-4))
            self.assertEqual(mem.writes,1)
    def test_rejection_atomic(self):
        for w in (4,8):
            for addr,a,b in [(32,-1,1),(32,1,1<<(8*w)),(32+w,1,2),(160-w,1,2),(160,1,2),(True,1,2)]:
                mem=Memory()
                with self.subTest(w=w,addr=addr,a=a,b=b):
                    with self.assertRaises(ValueError):
                        m.store_pair(mem,32,128,addr,a,b,w)
                    self.assertEqual(mem.writes,0)
                    self.assertEqual(mem.data,bytearray(256))
    def test_indexed_scalar(self):
        for w in (4,8):
            mem=Memory()
            self.assertEqual(m.stack_push_pre(mem,32,128,64,42,w,-w),64-w)
            self.assertEqual(m.stack_pop_post(mem,32,128,64-w,w,w),(42,64))
            self.assertEqual(m.stack_push_post(mem,32,128,64,17,w,128),192)
            self.assertEqual(m.stack_pop_pre(mem,32,128,72,w,-8),(17,64))
            self.assertEqual(m.stack_pop_post(mem,32,128,64,w,128),(17,192))
    def test_indexed_pair(self):
        for w in (4,8):
            mem=Memory()
            self.assertEqual(m.store_pair_pre(mem,32,128,64,1,2,w,-2*w),64-2*w)
            self.assertEqual(m.load_pair_post(mem,32,128,64-2*w,w,2*w),((1,2),64))
            self.assertEqual(m.store_pair_post(mem,32,128,64,3,4,w,128),192)
            self.assertEqual(m.load_pair_pre(mem,32,128,32,w,32),((3,4),64))
    def test_malformed(self):
        mem=Memory()
        for width,sp,offset in [(3,None,None),(4,True,0),(8,64,False),(8,64,1.0)]:
            with self.assertRaises(ValueError):
                m.stack_push_post(mem,32,128,sp,1,width,offset)
        self.assertEqual(mem.writes,0)
    def test_exact_fit_and_straddle(self):
        mem=Memory()
        for w in (4,8):
            m.store_pair(mem,32,128,160-2*w,1,2,w)
            self.assertEqual(m.load_pair(mem,32,128,160-2*w,w),(1,2))
            with self.assertRaises(ValueError):
                m.load_pair(mem,32,128,160-w,w)
