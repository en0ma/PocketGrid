import unittest
from outcome_gate import accepted

class OutcomeGateTests(unittest.TestCase):
    def test_only_matching_success(self):
        for status in ("open", "closed", "in_progress"):
            for outcome in ("pass", "fail", None):
                for root in ("root", "other"):
                    for ref in ("step", "other"):
                        bead = {"status": status, "metadata": {
                            "gc.outcome": outcome, "gc.root_bead_id": root,
                            "gc.step_ref": ref}}
                        self.assertEqual(accepted(bead, "root", "step"),
                            (status, outcome, root, ref) == ("closed", "pass", "root", "step"))

    def test_malformed(self):
        for bead in (None, [], {}, {"metadata": []}, {"status": "closed"}):
            self.assertFalse(accepted(bead, "root", "step"))
