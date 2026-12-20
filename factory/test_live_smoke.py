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

    def test_catalog_invalid_price(self):
        from live_smoke import eligible_models
        valid={"pricing":{"prompt":"0.00001","completion":"0.00002","request":"0e-8"}}
        invalid={"pricing":{"request":"unknown"}}
        self.assertEqual(eligible_models([invalid,valid]),[valid])

    def test_fenced_candidate(self):
        self.assertEqual(verify("```python\ndef clamp(value, lower, upper):\n return min(max(value, lower), upper)\n```"),1386)
    def test_invalid_syntax(self):
        with self.assertRaises(ValueError):
            verify("not valid Python!")

    def test_typed_documented_candidate(self):
        self.assertEqual(verify('def clamp(value: int, lower: int, upper: int) -> int:\n "Bound a value."\n return min(max(value, lower), upper)'),1386)
