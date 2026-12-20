import unittest
from swarm_stall import stalled
class StallTests(unittest.TestCase):
    def test_idle(self):
        row={"key_usage":{"usage":1},"beads":{"total":4}}
        self.assertTrue(stalled([row]*16))
        self.assertFalse(stalled([row]*15))
    def test_activity(self):
        row={"key_usage":{"usage":1},"beads":{"total":4}}
        self.assertFalse(stalled([row]*15+[{"key_usage":{"usage":2},"beads":{"total":4}}]))
        self.assertFalse(stalled([row]*15+[{}]))
