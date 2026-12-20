import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from scroll import ScrollView

class ScrollProperties(unittest.TestCase):
    def test_programmatic_offset_is_preserved(self):
        s=ScrollView((200,300),(500,800))
        for x,y in [(-100,-200),(1000,2000),(0,0),(1.5,2.25)]:
            s.set_offset(x,y)
            self.assertEqual(s.bounds_origin,(x,y))
    def test_clamp_idempotence(self):
        rng=random.Random(42)
        for _ in range(200):
            s=ScrollView((200,300),(rng.randrange(1,1000),rng.randrange(1,1000)))
            s.set_insets(20,10,30,40)
            p=s.clamp(rng.randrange(-1000,2000),rng.randrange(-1000,2000))
            self.assertEqual(s.clamp(*p),p)
    def test_reveal_already_visible(self):
        s=ScrollView((200,300),(500,800),(100,200))
        s.reveal(120,230,20,30)
        self.assertEqual(s.offset,(100,200))
    def test_reveal_small_rectangle(self):
        s=ScrollView((200,300),(500,800))
        s.reveal(400,700,30,30)
        x,y=s.offset
        self.assertLessEqual(x,400)
        self.assertLessEqual(y,700)
        self.assertGreaterEqual(x+200,430)
        self.assertGreaterEqual(y+300,730)
