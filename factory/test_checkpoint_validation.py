import json
import tempfile
import unittest
from pathlib import Path
from checkpoint import save,load

class CheckpointValidationTests(unittest.TestCase):
    def test_reject_invalid_values_on_save_and_restore(self):
        cases=[
            [{"id":"secret arbitrary text","status":"pending"}],
            [{"id":"H01","status":"arbitrary text"}],
            [{"id":"H01","status":"active","branch":"main","commit":"a"*40}],
            [{"id":"H01","status":"active","branch":"agent/H01","commit":"not-a-hash"}],
            [{"id":"H01","status":"active","branch":"agent/H01"}],
            [{"id":"H01","status":"pending"}]*2,
        ]
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"state.json"
            for tasks in cases:
                with self.subTest(tasks=tasks):
                    with self.assertRaises(ValueError): save(path,tasks)
                    path.write_text(json.dumps({"schema_version":1,"tasks":tasks}))
                    with self.assertRaises(ValueError): load(path)
    def test_invalid_write_preserves_previous_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"state.json"
            valid=[{"id":"H01","status":"pending"}]
            save(path,valid)
            with self.assertRaises(ValueError): save(path,[{"id":"H01","status":"invalid"}])
            self.assertEqual(load(path),valid)
