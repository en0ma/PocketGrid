import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from checkpoint import save, load

class RecoveryTests(unittest.TestCase):
    def test_fresh_process(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            tasks = [{"id":"H03","status":"active","branch":"agent/H03","commit":"a"*40}]
            save(path,tasks)
            code = "import json,sys; from checkpoint import load; print(json.dumps(load(sys.argv[1])))"
            result = subprocess.check_output([sys.executable,"-c",code,str(path)],cwd=Path(__file__).resolve().parent,text=True)
            self.assertIn("H03",result)
            self.assertIn("a"*40,result)

    def test_corrupt_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_text('{"schema_version":999}')
            with self.assertRaises(ValueError):
                load(path)
