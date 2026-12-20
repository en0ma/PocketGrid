import tempfile
import subprocess
import unittest
from pathlib import Path
from agent_progress import collect

class AgentProgressTests(unittest.TestCase):
    def test_tracks_commit_and_dirty_without_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            city = Path(tmp)
            work = city / "work-engineer-1"
            work.mkdir()
            def git(*args):
                return subprocess.check_output(["git", "-C", str(work), *args], text=True).strip()
            git("init")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "--allow-empty", "-m", "base")
            (city / "work-unknown").mkdir()
            before = collect(city)["agents"]
            self.assertEqual(before, {"engineer-1": {"head": git("rev-parse", "HEAD"), "dirty": False}})
            (work / "private.txt").write_text("synthetic secret marker")
            after = collect(city)["agents"]
            self.assertTrue(after["engineer-1"]["dirty"])
            self.assertNotIn("private.txt", str(after))
            self.assertNotIn("synthetic secret marker", str(after))
