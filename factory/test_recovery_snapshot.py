import tempfile,unittest,subprocess
from pathlib import Path
from recovery_snapshot import snapshot
class RecoveryTest(unittest.TestCase):
    def test_tracked_untracked_and_secret(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d)/"work-engineer-1";w.mkdir()
            def git(*a): subprocess.run(["git","-C",str(w),*a],check=True,capture_output=True)
            git("init");git("config","user.name","Test");git("config","user.email","test@example.com")
            (w/"runtime").mkdir();p=w/"runtime/a.py";p.write_text("x=1\n")
            git("add",".");git("commit","-m","base")
            p.write_text("x=42\n");(w/"runtime/b.py").write_text("y=19\n")
            (w/"runtime/c.py").write_text("key='sk-or-v1-SECRET'\n")
            out=Path(d)/"out";snapshot(w,out)
            patch=(out/"work-engineer-1.patch").read_text()
            self.assertIn("+x=42",patch);self.assertIn("+y=19",patch);self.assertNotIn("SECRET",patch)
            git("reset","--hard","HEAD");(w/"runtime/b.py").unlink()
            git("apply",str(out/"work-engineer-1.patch"))
            self.assertEqual(p.read_text(),"x=42\n")
