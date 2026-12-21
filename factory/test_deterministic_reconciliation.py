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

    def test_quarantine_preserves_dependency(self):
        rows=[{"id":"pc-39u","issue_type":"convoy","status":"open","assignee":"coordinator","metadata":{"gc.session_id":"old","gc.routed_to":"coordinator"}},{"id":"product","status":"open","dependencies":[{"depends_on_id":"pc-39u","type":"blocks"}]}]
        out,decisions=reconcile(rows)
        self.assertEqual(out[0]["status"],"blocked")
        self.assertNotIn("assignee",out[0])
        self.assertNotIn("metadata",out[0])
        self.assertEqual(out[1],rows[1])
        self.assertEqual(decisions[0]["original_status"],"open")
        self.assertEqual(rows[0]["status"],"open")
    def test_open_stale_claim(self):
        out,_=reconcile([{"id":"x","status":"open","metadata":{"gc.session_id":"old"}}])
        self.assertNotIn("metadata",out[0])

    def test_release_rejects_unresolved_review(self):
        import tempfile,json
        from pathlib import Path
        from deterministic_release_preflight import validate
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"review.json").write_text(json.dumps({"release_ready":False,"blockers":["missing evidence"]}))
            with self.assertRaisesRegex(ValueError,"Unresolved recovery blockers"):
                validate(root)
