import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from geometry import Affine,View
from hit_testing import HitView
from layout import Rect,flexible_size

class RuntimeTests(unittest.TestCase):
    def test_inverse_roundtrip(self):
        for t in (Affine(2,1,3,4,5,6),Affine(0,1,-1,0,20,30)):
            p=t.inverse().apply(t.apply((3,4)))
            self.assertAlmostEqual(p[0],3)
            self.assertAlmostEqual(p[1],4)
    def test_singular(self):
        with self.assertRaises(ValueError): Affine(a=0,d=0).inverse()
    def test_cycle(self):
        v=View((0,0),(10,10))
        v.parent=v
        with self.assertRaises(ValueError): v.world()
    def test_native_alpha_boundary(self):
        # Observed in native CI run 50606428232.
        v=HitView("root",View((50,50),(100,100)))
        for alpha,accepted in ((0.009,False),(0.01,False),(0.011,True)):
            v.alpha=alpha
            self.assertEqual(v.hit((20,20)) is v,accepted)
    def test_native_bounds_edge(self):
        v=HitView("root",View((50,50),(100,100)))
        self.assertIsNone(v.hit((100,20)))
        self.assertIs(v.hit((0,0)),v)
    def test_native_shrink(self):
        self.assertEqual(flexible_size(Rect(10,20,200,100),(300,250),(150,120)),Rect(10,20,50,0))
