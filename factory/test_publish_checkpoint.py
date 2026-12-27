import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from publish_checkpoint import validate, ROLE, preflight, publication_token
from candidate_security import scan_candidate
from candidate_pr import dispatch_verification
from record_candidate_acceptance import record

class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.work = self.root/"work"
        self.work.mkdir()
        self.git("init","-q")
        self.git("config","user.name","Fixture")
        self.git("config","user.email","fixture@example.invalid")
        self.git("commit","--allow-empty","-qm","base")
        self.base = self.git("rev-parse","HEAD").strip()
        self.cp = self.root/"checkpoint"
        self.cp.mkdir()
        (self.cp/"base").write_text(self.base+"\n")
        (self.cp/"beads.jsonl").write_text('{"id":"pc-abc"}\n')

    def git(self,*args):
        return subprocess.check_output(["git","-C",str(self.work),*args],text=True,stderr=subprocess.STDOUT)

    def commit(self,name="runtime/answer.py",message="candidate\n\nPocketGrid-Bead: pc-abc",contents="answer = 42\n"):
        dest=self.work/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(contents)
        self.git("add",name)
        self.git("commit","-qm",message)
        head=self.git("rev-parse","HEAD").strip()
        (self.cp/"task-pc-abc.head").write_text(head+"\n")
        self.git("bundle","create",str(self.cp/"task-pc-abc.bundle"),self.base+"..HEAD")
        return head

    def test_import_into_fresh_bare_repo(self):
        bare=self.root/"bare.git"
        subprocess.check_call(["git","clone","--bare",str(self.work),str(bare)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        head=self.commit()
        self.assertEqual(validate(bare,self.cp,self.base),{"tasks/pc-abc":head})

    def test_reject_wrong_base(self):
        with self.assertRaises(ValueError): validate(self.work,self.cp,"a"*40)
    def test_reject_workflow_changes(self):
        self.commit(".github/workflows/evil.yml")
        with self.assertRaisesRegex(ValueError,"workflows"): validate(self.work,self.cp,self.base)
    def test_reject_wrong_task(self):
        self.commit(message="candidate")
        with self.assertRaisesRegex(ValueError,"attribution"): validate(self.work,self.cp,self.base)
    def test_reject_wrong_head(self):
        self.commit()
        (self.cp/"task-pc-abc.head").write_text("b"*40)
        with self.assertRaisesRegex(ValueError,"HEAD mismatch"): validate(self.work,self.cp,self.base)
    def test_missing_publication_token_fails_before_network(self):
        with patch.dict("os.environ", {"SWARM_PUBLISH_TOKEN": ""}):
            with self.assertRaisesRegex(ValueError, "missing or invalid"):
                publication_token()

    def test_preflight_requires_push_permission(self):
        call = Mock(return_value=json.dumps({"full_name":"owner/repo","permissions":{"push":False}}))
        with self.assertRaisesRegex(ValueError, "push authorization"):
            preflight("owner/repo", call)
        call.return_value = json.dumps({"full_name":"owner/repo","permissions":{"push":True}})
        preflight("owner/repo", call)
        call.return_value = json.dumps({"full_name":"owner/other","permissions":{"push":True}})
        with self.assertRaises(ValueError):
            preflight("owner/repo", call)

    def test_preflight_authentication_failure_sanitized(self):
        call = Mock(side_effect=subprocess.CalledProcessError(1, ["gh"], output="private response"))
        with self.assertRaises(ValueError) as caught:
            preflight("owner/repo", call)
        self.assertNotIn("private response", str(caught.exception))

    def test_scanner_reports_identity_without_candidate_contents(self):
        marker = "sk-or-" + "v1-SYNTHETIC-CREDENTIAL-FIXTURE"
        head = self.commit(contents="value = "+repr(marker))
        with self.assertRaises(ValueError) as caught:
            scan_candidate(self.work, self.base, head, "task-pc-abc")
        self.assertIn("task-pc-abc at "+head, str(caught.exception))
        self.assertNotIn(marker, str(caught.exception))
        with self.assertRaisesRegex(ValueError, "Potential credential"):
            validate(self.work, self.cp, self.base)

    def test_scanner_checks_commit_message(self):
        marker = "sk-or-" + "v1-SYNTHETIC-CREDENTIAL-FIXTURE"
        head = self.commit(message=marker+"\n\nPocketGrid-Bead: pc-abc")
        with self.assertRaisesRegex(ValueError, "Potential credential"):
            scan_candidate(self.work, self.base, head, "task-pc-abc")

    def test_dedup_uses_remote_run(self):
        sha="a"*40
        call=Mock(return_value=json.dumps([{"workflow_runs":[{"display_title":"Verify pc-abc "+sha,"head_branch":"main"}]}]))
        self.assertFalse(dispatch_verification("owner/repo","pc-abc",sha,call))
        self.assertEqual(call.call_count,1)
    def test_dispatch_missing(self):
        call=Mock(side_effect=['[{"workflow_runs":[]}]',""])
        self.assertTrue(dispatch_verification("owner/repo","pc-abc","a"*40,call))
        self.assertIn("ref=main",call.call_args.args[0])
    @patch.dict("os.environ",{"GITHUB_RUN_ID":"123"})
    def test_acceptance_status_exact_sha_and_fail_closed(self):
        head="a"*40
        call=Mock(return_value=json.dumps({"head":{"sha":head,"ref":"agent/tasks/pc-abc"}}))
        verify=Mock(return_value=False)
        with self.assertRaises(ValueError):
            record("owner/repo","1","2","b"*40,"owner",call,verify)
        self.assertEqual(call.call_count,1)
        verify.return_value=True
        self.assertEqual(record("owner/repo","1","2","b"*40,"owner",call,verify),head)
        self.assertIn("repos/owner/repo/statuses/"+head,call.call_args.args[0])
        self.assertEqual(verify.call_args.kwargs,{"expected_head":head,"expected_task":"pc-abc"})
