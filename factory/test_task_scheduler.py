import json
import unittest
from pathlib import Path
from task_scheduler import Scheduler

class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.s=Scheduler(json.loads(Path(__file__).with_name("infrastructure-backlog.json").read_text()))
    def test_initial_parallel_tasks(self):
        self.assertEqual(self.s.ready({},10),["H01","H06","H07"])
    def test_review_does_not_unlock_dependency(self):
        self.assertNotIn("H02",self.s.ready({"H01":"review"},10))
        self.assertIn("H02",self.s.ready({"H01":"verified"},10))
    def test_capacity(self):
        self.assertEqual(self.s.ready({},1),["H01"])
        self.assertEqual(self.s.ready({},0),[])
    def test_inconsistent_completion(self):
        with self.assertRaises(ValueError): self.s.ready({"H10":"verified"},10)
    def test_invalid_graphs(self):
        for graph in ([{"id":"a","depends":["a"]}],[{"id":"a","depends":["missing"]}],[{"id":"a","depends":[]},{"id":"a","depends":[]}]):
            with self.assertRaises(ValueError): Scheduler(graph)
