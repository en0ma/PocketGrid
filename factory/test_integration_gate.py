import unittest
from integration_gate import accepted
class IntegrationGateTests(unittest.TestCase):
    def test_exact_evidence(self):
        c={"head":"a"*40,"role":"engineer-1","task":"pc-abc"}
        r={"head":c["head"],"role":"verifier-1","task":c["task"],"verdict":"accept"}
        ci={"head":c["head"],"status":"completed","conclusion":"success"}
        self.assertTrue(accepted(c,r,ci))
        for delta in ({"head":"b"*40},{"role":"engineer-1"},{"task":"pc-other"},{"verdict":"reject"}):
            self.assertFalse(accepted(c,{**r,**delta},ci))
        self.assertFalse(accepted(c,r,{**ci,"head":"b"*40}))
        self.assertFalse(accepted(c,r,{**ci,"conclusion":"failure"}))
