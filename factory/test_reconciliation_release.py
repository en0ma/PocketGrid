import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().with_name("reconciliation_release.py")
ROLES="coordinator research-1 research-2 engineer-1 engineer-2 engineer-3 engineer-4 verifier-1 verifier-2 infrastructure".split()

class ReleaseTests(unittest.TestCase):
    def test_release_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            checkpoint=root/"checkpoints"/"001"
            checkpoint.mkdir(parents=True)
            for name in ["base","beads.jsonl"]+[r+".head" for r in ROLES]:
                (checkpoint/name).write_text("test")
            def manifest():
                (checkpoint/"SHA256SUMS").write_text("".join(hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.name+"\n" for f in sorted(checkpoint.iterdir()) if f.name!="SHA256SUMS"))
            manifest()
            report=root/"coordinator-reconciliation.json"
            ack=root/"reconciliation-ack.json"
            report.write_text(json.dumps({"run_id":"123","summary":"reviewed"}))
            ack.write_text(json.dumps({"run_id":"123"}))
            def invoke(*args):
                return subprocess.run([sys.executable,str(SCRIPT),tmp,*args],capture_output=True).returncode
            self.assertNotEqual(invoke(),0)
            self.assertEqual(invoke("seal"),0)
            self.assertEqual(invoke(),0)
            report.write_text(json.dumps({"run_id":"123","summary":"changed"}))
            self.assertNotEqual(invoke(),0)
            report.write_text(json.dumps({"run_id":"123","summary":"reviewed"}))
            ack.write_text(json.dumps({"run_id":"456"}))
            self.assertNotEqual(invoke(),0)
            ack.write_text(json.dumps({"run_id":"123"}))
            (checkpoint/"base").write_text("changed")
            manifest()
            self.assertNotEqual(invoke(),0)
