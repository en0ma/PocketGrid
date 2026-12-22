import tempfile
import unittest
from task_lease import change

class LeaseTests(unittest.TestCase):
    def test_handoff(self):
        with tempfile.TemporaryDirectory() as city:
            change(city,"pc-abc","engineer-1")
            change(city,"pc-abc","engineer-1")
            with self.assertRaises(ValueError):
                change(city,"pc-abc","engineer-2")
            with self.assertRaises(ValueError):
                change(city,"pc-abc","engineer-2",release=True)
            change(city,"pc-abc","engineer-1",release=True)
            change(city,"pc-abc","engineer-2")
