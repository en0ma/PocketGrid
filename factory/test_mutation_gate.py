"""Offline mutation smoke: prove a behavioral assertion rejects wrong code."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class MutationGateTests(unittest.TestCase):
    def test_coordinate_conversion_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            probe = root / "verify.py"
            probe.write_text("from candidate import convert\nassert convert(3,4,10,20)==(13,24)\n")
            candidate = root / "candidate.py"
            candidate.write_text("def convert(x,y,dx,dy): return x+dx,y+dy\n")
            env = {"PATH": __import__("os").environ.get("PATH",""), "PYTHONDONTWRITEBYTECODE":"1"}
            def verify():
                return subprocess.run([sys.executable,"-B",str(probe)],cwd=root,env=env,capture_output=True,text=True,timeout=10)
            self.assertEqual(verify().returncode,0)
            candidate.write_text("def convert(x,y,dx,dy): return x-dx,y-dy\n")
            result = verify()
            self.assertNotEqual(result.returncode,0)
            self.assertIn("AssertionError",result.stderr)
