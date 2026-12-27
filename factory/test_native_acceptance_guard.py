import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from native_acceptance_guard import guard

class NativeAcceptanceGuardTests(unittest.TestCase):
    def test_closed_gate_requires_live_exact_merged_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp=Path(tmp)
            task="pc-abc"
            head="a"*40
            sha="b"*40
            (cp/"task-pc-abc.head").write_text(head)
            ledger=cp/"beads.jsonl"
            ledger.write_text(json.dumps({"id":task,"status":"open"})+"\n")
            call=Mock()
            guard(cp,"owner/repo","owner",call,Mock())
            call.assert_not_called()
            ledger.write_text(json.dumps({"id":task,"status":"closed"})+"\n")
            call.return_value=[]
            with self.assertRaisesRegex(ValueError,"lack exact"):
                guard(cp,"owner/repo","owner",call,Mock())
            pr={"number":1,"merged_at":"today","head":{"sha":head,"ref":"agent/tasks/"+task,"repo":{"full_name":"owner/repo"}}}
            run={"display_title":"Verify "+task+" "+head,"conclusion":"success","head_sha":sha,"id":2}
            call.side_effect=[[pr],{"workflow_runs":[run]}]
            verify=Mock(return_value=True)
            guard(cp,"owner/repo","owner",call,lambda s:s==sha,verify)
            self.assertEqual(verify.call_args.kwargs,{"expected_head":head,"expected_task":task,"allow_merged":True})
            call.side_effect=[[pr],{"workflow_runs":[run]}]
            with self.assertRaises(ValueError):
                guard(cp,"owner/repo","owner",call,lambda s:False,verify)
