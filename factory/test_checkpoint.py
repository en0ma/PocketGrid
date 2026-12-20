import tempfile, unittest
from pathlib import Path
from checkpoint import save, load
class CheckpointTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"state.json"
            tasks = [{"id":"H01","status":"pending"}]
            save(p,tasks)
            self.assertEqual(load(p),tasks)
    def test_reject_extra_fields(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                save(Path(d)/"state.json",[{"id":"H01","secret":"example"}])
if __name__ == "__main__":
    unittest.main()
