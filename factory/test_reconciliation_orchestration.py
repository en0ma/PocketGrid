import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import shutil

SCRIPT=Path(__file__).resolve().with_name("reconciliation_loop.sh")

@unittest.skipUnless(shutil.which("jq") and shutil.which("timeout"),"requires jq and timeout")
class ReconciliationOrchestrationTests(unittest.TestCase):
    def scenario(self,retry=False,ack=True,checkpoint_failure=False):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            city=p/"city"; evidence=p/"evidence"; prior=p/"resume-evidence"; bin=p/"bin"
            for d in (city,evidence,prior,bin,city/"agents/coordinator",p/"factory"):
                d.mkdir(parents=True,exist_ok=True)
            (city/"agents/coordinator/prompt.template.md").write_text("reconcile")
            if retry:
                (prior/"reconciliation-delivery.json").write_text("{}")
                (prior/"reconciliation-task-id").write_text("pc-existing")
            def stub(name,body):
                f=bin/name
                f.write_text("#!/bin/bash\nset -eu\n"+body+"\n")
                f.chmod(0o755)
            stub("bd",'echo "bd $1" >> "$TRACE"; echo \'{"id":"pc-new"}\'')
            stub("gc",'echo "gc $1" >> "$TRACE"; if test "$ACK" = yes; then echo \'{"run_id":"123"}\' > "$CITY/reconciliation-ack.json"; fi; echo "{}"')
            stub("curl",'echo unexpected-curl >> "$TRACE"; exit 1')
            stub("sleep",'if test "$ACK" = no; then exit 42; fi')
            stub("python3",'echo "python $(basename "$1")" >> "$TRACE"; test "$(basename "$1")" != reconciliation_gate.py || test -f "$CITY/reconciliation-ack.json"')
            (p/"factory/artifact_checkpoint.sh").write_text('echo checkpoint >> "$TRACE"\ntouch "$CITY/reconciliation-complete.json"\nif test "$FAIL_CHECKPOINT" = yes; then exit 1; fi\n')
            if not ack:
                (city/"reconciliation-complete.json").touch()
            env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],RUNNER_TEMP=tmp,TRACE=str(p/"trace"),CITY=str(city),ACK="yes" if ack else "no",FAIL_CHECKPOINT="yes" if checkpoint_failure else "no")
            result=subprocess.run(["bash",str(SCRIPT),tmp,str(city),str(evidence),"123",""],env=env,capture_output=True,text=True,timeout=15)
            trace=(p/"trace").read_text()
            return result,trace
    def test_fresh_delivery_and_checkpoint(self):
        r,t=self.scenario()
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(t.count("bd create"),1)
        self.assertEqual(t.count("gc sling"),1)
        self.assertIn("checkpoint",t)
        self.assertIn("python swarm_observe.py",t)
    def test_retry_reuses_task(self):
        r,t=self.scenario(retry=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("bd show",t)
        self.assertNotIn("bd create",t)
        self.assertEqual(t.count("gc sling"),1)
        self.assertNotIn("unexpected-curl",t)
    def test_completion_cannot_bypass_ack(self):
        r,t=self.scenario(ack=False)
        self.assertNotEqual(r.returncode,0)
        self.assertNotIn("python reconciliation_gate.py",t)
    def test_checkpoint_failure_is_reported(self):
        r,t=self.scenario(checkpoint_failure=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("Periodic reconciliation checkpoint failed",r.stdout)
