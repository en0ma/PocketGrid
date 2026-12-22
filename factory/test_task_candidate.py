import unittest
from task_candidate import identify
class TaskCandidateTests(unittest.TestCase):
    def test_single_task(self):
        self.assertEqual(identify(["work\n\nPocketGrid-Bead: pc-abc.2"]*2,{"pc-abc.2"}),"pc-abc.2")
    def test_reject(self):
        for messages in ([],["no trailer"],["PocketGrid-Bead: pc-other"],["PocketGrid-Bead: pc-abc\nPocketGrid-Bead: pc-abc"],["PocketGrid-Bead: pc-abc","PocketGrid-Bead: pc-def"]):
            self.assertIsNone(identify(messages,{"pc-abc","pc-def"}))
