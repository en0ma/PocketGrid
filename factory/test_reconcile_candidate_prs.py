import unittest
from unittest.mock import Mock
from reconcile_candidate_prs import reconcile
class PRReconciliationTests(unittest.TestCase):
    def test_changed_head(self):
        row={"branch":"agent/tasks/pc-abc","head":"a"*40,"pr":"https://github.com/o/r/pull/1"}
        pr={"head":{"ref":row["branch"],"sha":"b"*40,"repo":{"full_name":"o/r"}},"base":{"ref":"main"},"state":"open","merged":False,"draft":True}
        call=Mock(side_effect=[pr,{"workflow_runs":[{"id":1,"head_sha":"a"*40,"status":"completed","conclusion":"success"},{"id":2,"head_sha":"b"*40,"status":"in_progress","conclusion":None}]}])
        result=reconcile([row],"o/r",call)[0]
        self.assertTrue(result["head_changed"])
        self.assertEqual([r["id"] for r in result["ci_runs"]],[2])
        self.assertEqual(result["independent_acceptance"],"not established by reconciliation")
    def test_foreign_url(self):
        call=Mock()
        with self.assertRaises(ValueError):
            reconcile([{"branch":"agent/tasks/pc-abc","head":"a"*40,"pr":"https://github.com/x/y/pull/1"}],"o/r",call)
        call.assert_not_called()
