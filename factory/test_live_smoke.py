import unittest
from live_smoke import verify

class LiveSmokeTests(unittest.TestCase):
    def test_correct(self):
        self.assertEqual(verify("def clamp(value, lower, upper):\n return min(max(value, lower), upper)"),1386)
    def test_wrong(self):
        with self.assertRaises(ValueError):
            verify("def clamp(value, lower, upper):\n return value")
    def test_import(self):
        with self.assertRaises(ValueError):
            verify("import os\ndef clamp(value, lower, upper):\n return value")
    def test_recursion(self):
        with self.assertRaises(ValueError):
            verify("def clamp(value, lower, upper):\n return clamp(value, lower, upper)")
    def test_decorator(self):
        with self.assertRaises(ValueError):
            verify("@min\ndef clamp(value, lower, upper):\n return value")
