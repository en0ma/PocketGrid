import unittest
from deterministic_reconciliation import reconcile

class RecoveryTests(unittest.TestCase):
    def test_stale_claim(self):
        rows=[{"id":"pc-5tj.3","status":"in_progress","assignee":"engineer-2","lease_expires_at":"old","metadata":{"gc.session_id":"old","gc.routed_to":"engineer-2","custom":1},"dependencies":[{"depends_on_id":"parent"}]}]
        out,decisions=reconcile(rows)
        self.assertEqual(out[0]["status"],"open")
        self.assertEqual(out[0]["metadata"],{"gc.routed_to":"engineer-2","custom":1})
        self.assertNotIn("lease_expires_at",out[0])
        self.assertEqual(out[0]["dependencies"],rows[0]["dependencies"])
        self.assertEqual(rows[0]["status"],"in_progress")
        self.assertTrue(decisions[0]["review_required"])
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            reconcile([{"id":"x"},{"id":"x"}])
    def test_closed_unchanged(self):
        rows=[{"id":"x","status":"closed","metadata":{"gc.session_id":"historical"}}]
        self.assertEqual(reconcile(rows),(rows,[]))
    def test_no_auto_accept(self):
        out,decisions=reconcile([{"id":"pc-5tj.4","status":"open"}])
        self.assertEqual(out[0]["status"],"open")
        self.assertTrue(decisions[0]["review_required"])
