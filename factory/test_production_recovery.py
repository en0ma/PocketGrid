import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from production_recovery import authorize, trusted_review, verify_native

class ProductionRecoveryTests(unittest.TestCase):
    def test_requires_owner_and_main_before_any_api(self):
        for actor, trigger, ref, approval in [
            ("foreign", "owner", "refs/heads/main", "a"*64),
            ("owner", "foreign", "refs/heads/main", "a"*64),
            ("owner", "owner", "refs/heads/branch", "a"*64),
            ("owner", "owner", "refs/heads/main", ""),
        ]:
            call=Mock()
            with self.assertRaises(ValueError):
                authorize(Path("/unused"),"owner",actor,trigger,ref,"123",approval,
                          "owner/repo","a"*40,"b"*40,call,Mock())
            call.assert_not_called()

    def test_provenance_checks_exact_tree_and_attempt(self):
        repo="owner/repo"; current="a"*40; head="b"*40; rev="c"*40; tree="d"*40
        request={"request":{"review_run_id":"123","review_run_attempt":"1",
                             "binding":{"main":current,"revision":rev}}}
        run={"id":123,"workflow_id":42,"status":"completed","conclusion":"success",
             "repository":{"full_name":repo},"head_repository":{"full_name":repo},
             "event":"pull_request","head_branch":"fix/recovery","head_sha":head,"run_attempt":1}
        def call(path):
            if path=="actions/runs/123": return run
            if path=="actions/workflows/deterministic-recovery.yml": return {"id":42}
            if path=="git/commits/"+rev: return {"sha":rev,"tree":{"sha":tree},"parents":[{"sha":head}]}
            if path.startswith("actions/runs/123/artifacts"): return {"artifacts":[{"name":"deterministic-recovery-review","expired":False}]}
            raise AssertionError(path)
        self.assertEqual(trusted_review("123",request,repo,current,tree,call,lambda _:True),run)
        with self.assertRaises(ValueError):
            trusted_review("123",request,repo,current,"e"*40,call,lambda _:True)
        with self.assertRaises(ValueError):
            trusted_review("123",request,repo,current,tree,call,lambda _:False)
        run["run_attempt"]=2
        with self.assertRaises(ValueError):
            trusted_review("123",request,repo,current,tree,call,lambda _:True)
        run["run_attempt"]=1
        run["head_repository"]["full_name"]="fork/repo"
        with self.assertRaises(ValueError):
            trusted_review("123",request,repo,current,tree,call,lambda _:True)

    def test_actual_native_import_requires_same_ledger_and_no_quarantine_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); expected=root/"ledger"; actual=root/"roundtrip"; ready=root/"ready"
            rows=[{"id":"pc-1","status":"blocked","dependencies":[{"depends_on_id":"pc-2"}]},
                  {"id":"pc-2","status":"open","assignee":"engineer-1"}]
            def write(path,records): path.write_text("".join(json.dumps(x)+"\n" for x in records))
            write(expected,rows)
            write(actual,rows+[{"id":"native-record","status":"open"}])
            ready.write_text('[{"id":"pc-2"}]')
            verify_native(expected,actual,ready)
            ready.write_text('[{"id":"pc-1"}]')
            with self.assertRaisesRegex(ValueError,"Blocked"):
                verify_native(expected,actual,ready)
            ready.write_text("[]")
            rows[0]["dependencies"]=[]
            write(actual,rows)
            with self.assertRaisesRegex(ValueError,"dependencies"):
                verify_native(expected,actual,ready)
