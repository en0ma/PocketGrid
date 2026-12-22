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

    def test_checkpoint_bound_seal_and_tamper(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from deterministic_reconciliation import CHECKPOINT, SOURCE
        from deterministic_release_preflight import FILES, CANDIDATES, ROLES, sha, seal, validate
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source"
            checkpoint = source / "checkpoints" / CHECKPOINT
            checkpoint.mkdir(parents=True)
            review = root / "review"
            review.mkdir()
            original = [{"id": "pc-39u", "status": "open", "issue_type": "convoy"},
                        {"id": "work", "status": "in_progress", "assignee": "engineer-1"}]
            planned, decisions = reconcile(original)
            def put(path, obj):
                path.write_text(json.dumps(obj))
            def ledger(path, objects):
                path.write_text("".join(json.dumps(r) + "\n" for r in objects))
            ledger(checkpoint / "beads.jsonl", original)
            (checkpoint / "SHA256SUMS").write_text("test manifest")
            ledger(review / "proposed-beads.jsonl", planned)
            ledger(review / "native-roundtrip.jsonl", planned)
            ledger(review / "operational-quarantine.jsonl", original[:1])
            put(review / "native-ready.json", [])
            put(review / "review.json", {"source_run": SOURCE, "checkpoint": CHECKPOINT,
                "source_manifest_sha256": sha(checkpoint / "SHA256SUMS"),
                "source_ledger_sha256": sha(checkpoint / "beads.jsonl"),
                "proposed_ledger_sha256": sha(review / "proposed-beads.jsonl"),
                "records": len(original), "decisions": decisions, "missing_commits": ["missing"],
                "release_ready": False})
            main, revision = "a"*40, "b"*40
            (review / "integration-main.txt").write_text(main)
            (review / "integration-revision.txt").write_text(revision)
            (review / "integration-result.txt").write_text("combined main-compatible candidate tests passed")
            (review / "candidate-lineage.txt").write_text("\n".join(x+" not-ancestor-of-main" for x in CANDIDATES))
            controls = {role: "control-" + role for role in ROLES}
            put(review / "gascity-routing.json", {"version": "1.5.3", "mode": "read-only-hook-no-start",
                "roles": list(ROLES), "quarantine": ["pc-39u"], "controls": controls,
                "actual": {role: [] for role in ROLES},
                "observed": {role: [controls[role]] for role in ROLES}})
            for filename in FILES:
                if not (review / filename).exists():
                    (review / filename).write_text("synthetic successful test evidence")
            approval = {"approved": True, "reviewer": "test only", "rationale": "synthetic",
                        "decisions": {d["id"]: "reviewed" for d in decisions},
                        "missing_commits": {"missing": "explicitly reviewed"},
                        "binding": {"source_run": SOURCE, "checkpoint": CHECKPOINT,
                            "manifest": sha(checkpoint / "SHA256SUMS"), "main": main,
                            "revision": revision, "files": {n: sha(review / n) for n in FILES}}}
            put(review / "human-approval.json", approval)
            digest = sha(review / "human-approval.json")
            with patch("deterministic_release_preflight.select", return_value=checkpoint):
                with self.assertRaises(ValueError):
                    validate(review, source, "0"*64, main, revision)
                seal(review, source, digest, main, revision)
                self.assertTrue((review / "offline-review-seal.json").is_file())
                self.assertFalse((review / "reconciliation-release.json").exists())
                with self.assertRaises(FileExistsError):
                    seal(review, source, digest, main, revision)
                (review / "combined-integration.txt").write_text("tampered")
                with self.assertRaisesRegex(ValueError, "not bound"):
                    validate(review, source, digest, main, revision)
