import unittest
from swarm_observe import summarize

class ObserveTests(unittest.TestCase):
    def test_counts_and_redaction(self):
        result=summarize([{"status":"open","assignee":"engineer-1","title":"private text"},{"status":"closed","assignee":"unknown"},{"status":"secret"}])
        self.assertEqual(result["total"],3)
        self.assertEqual(result["statuses"],{"open":1,"closed":1,"other":1})
        self.assertEqual(result["assigned_by_role"],{"engineer-1":{"open":1}})
        self.assertNotIn("private text",str(result))
    def test_unknown_schema(self):
        with self.assertRaises(ValueError): summarize({"unexpected":[]})
    def test_wrapped(self):
        self.assertEqual(summarize({"beads":[]})["total"],0)
