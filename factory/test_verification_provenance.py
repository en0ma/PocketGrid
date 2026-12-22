import unittest
from verification_provenance import verified, approved

class ProvenanceTests(unittest.TestCase):
    def test_exact_run(self):
        h="a"*40
        w="b"*40
        run=dict(id=42,run_attempt=1,workflow_id=7,event="workflow_dispatch",head_branch="main",head_sha=w,status="completed",conclusion="success")
        jobs=[dict(name=n,conclusion="success",run_id=42,run_attempt=1) for n in ("verify","attest")]
        evidence=dict(head=h,task="pc-abc",run_id="42",run_attempt="1",workflow_sha=w,verdict="tests_passed")
        self.assertTrue(verified(run,jobs,evidence,"pc-abc",h,w,7))
        self.assertFalse(verified(run,jobs,evidence,"pc-abc","c"*40,w,7))
        self.assertFalse(verified(dict(run,head_branch="agent/tasks/pc-abc"),jobs,evidence,"pc-abc",h,w,7))
        self.assertFalse(verified(run,jobs[:1],evidence,"pc-abc",h,w,7))
        self.assertFalse(verified(dict(run,run_attempt=2),jobs,evidence,"pc-abc",h,w,7))
    def test_review(self):
        h="a"*40
        r=dict(id=1,user=dict(login="reviewer"),state="APPROVED",commit_id=h)
        self.assertTrue(approved([r],h,{"reviewer"},"author"))
        self.assertFalse(approved([r],h,{"reviewer"},"reviewer"))
        self.assertFalse(approved([r],"b"*40,{"reviewer"},"author"))
        self.assertFalse(approved([r,dict(r,id=2,state="DISMISSED")],h,{"reviewer"},"author"))
