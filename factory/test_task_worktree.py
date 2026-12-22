import subprocess
import tempfile
import unittest
from pathlib import Path
from task_worktree import allocate

class TaskWorktreeTests(unittest.TestCase):
    def test_isolation_and_reassignment(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo"
            city=Path(d)/"city"
            root.mkdir()
            city.mkdir()
            def git(*args):
                return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
            git("init","-b","main")
            git("-c","user.name=CI","-c","user.email=ci@example.invalid","commit","--allow-empty","-m","base")
            base=git("rev-parse","HEAD")
            a=allocate(root,city,"pc-abc",base)
            b=allocate(root,city,"pc-def",base)
            (a/"partial.txt").write_text("unfinished")
            self.assertFalse((b/"partial.txt").exists())
            self.assertEqual(allocate(root,city,"pc-abc",base),a)
            self.assertEqual((a/"partial.txt").read_text(),"unfinished")
            with self.assertRaises(ValueError):
                allocate(root,city,"../escape",base)
            (city/"tasks"/"pc-bad").mkdir()
            with self.assertRaises(ValueError):
                allocate(root,city,"pc-bad",base)
