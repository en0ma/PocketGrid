import copy
import unittest
from latest_resume import reconcile, REOPEN, STALE_OPEN, QUARANTINE, CUSTOM_TYPES

def fixture():
    rows=[]
    for key in sorted(REOPEN):
        rows.append({"id":key,"status":"in_progress","issue_type":"task","assignee":"coordinator",
                     "metadata":{"gc.session_id":"old","gc.routed_to":"coordinator"},
                     "dependencies":[{"depends_on_id":"pc-blocker","type":"blocks"}]})
    for key in sorted(STALE_OPEN):
        rows.append({"id":key,"status":"open","issue_type":"task",
                     "metadata":{"gc.session_id":"old","gc.routed_to":"coordinator"}})
    for key in sorted(QUARANTINE):
        rows.append({"id":key,"status":"open","issue_type":"session","metadata":{"session_name":"old"},
                     "labels":["gc:session","agent:engineer-1"]})
    rows.extend([{"id":"pc-blocker","status":"open","issue_type":"task",
                  "metadata":{"gc.session_affinity":"require"}},
                 {"id":"pc-closed","status":"closed","issue_type":"task","metadata":{"gc.session_id":"old"}}])
    return rows

class RecoveryTests(unittest.TestCase):
    def test_native_custom_types(self):
        self.assertTrue({"spec", "spike", "session", "convoy"} <= set(CUSTOM_TYPES.split(",")))

    def test_preserves_ids_dependencies_and_closed_work(self):
        original=fixture()
        snapshot=copy.deepcopy(original)
        result,audit=reconcile(original)
        self.assertEqual(original,snapshot)
        self.assertEqual([x["id"] for x in original],[x["id"] for x in result])
        self.assertEqual([x.get("dependencies") for x in original],[x.get("dependencies") for x in result])
        self.assertEqual(len(audit),18)
        for row in result:
            if row["id"] in QUARANTINE:
                self.assertEqual(row["status"],"blocked")
                self.assertEqual(row["issue_type"],"task")
                self.assertNotIn("labels",row)
                self.assertNotIn("session_name",row["metadata"])
            elif row["id"] in REOPEN|STALE_OPEN:
                self.assertEqual(row["status"],"open")
                self.assertNotIn("gc.session_id",row["metadata"])
                self.assertEqual(row["metadata"]["gc.routed_to"],"coordinator")
        self.assertEqual(result[-2:],original[-2:])

    def test_rejects_new_claim_or_dependency_to_operational(self):
        original=fixture()
        unknown={"id":"pc-unknown","status":"in_progress","issue_type":"task"}
        with self.assertRaisesRegex(ValueError,"active task set"):
            reconcile(original+[unknown])
        original[-1]["dependencies"]=[{"depends_on_id":next(iter(QUARANTINE)),"type":"blocks"}]
        with self.assertRaisesRegex(ValueError,"dependency"):
            reconcile(original)

    def test_rejects_conflicting_native_route(self):
        original=fixture()
        original[0]["metadata"]["gc.routed_to"]="research-1"
        with self.assertRaisesRegex(ValueError,"Ambiguous task routing"):
            reconcile(original)
