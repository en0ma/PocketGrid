"""Local Git transport simulation of a durable agent branch checkpoint."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

class WorktreeRecoveryTests(unittest.TestCase):
    def test_branch_checkpoint_and_fresh_clone(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            env={"PATH":os.environ["PATH"],"HOME":directory,"GIT_CONFIG_NOSYSTEM":"1",
                 "GIT_AUTHOR_NAME":"Fixture","GIT_AUTHOR_EMAIL":"fixture@example.invalid",
                 "GIT_COMMITTER_NAME":"Fixture","GIT_COMMITTER_EMAIL":"fixture@example.invalid"}
            def git(cwd,*args):
                return subprocess.check_output(["git",*args],cwd=cwd,env=env,stderr=subprocess.STDOUT,text=True,timeout=15).strip()
            remote=root/"remote.git"
            git(root,"init","--bare","--initial-branch=main",str(remote))
            source=root/"source"
            git(root,"clone",str(remote),str(source))
            (source/"README").write_text("base")
            git(source,"add","README")
            git(source,"commit","-m","base")
            git(source,"push","origin","main")
            worker=root/"worker"
            git(source,"worktree","add","-b","agent/H03",str(worker))
            (worker/"candidate.py").write_text("def answer(): return 42\n")
            git(worker,"add","candidate.py")
            git(worker,"commit","-m","checkpoint")
            expected=git(worker,"rev-parse","HEAD")
            git(worker,"push","origin","agent/H03")
            git(source,"worktree","remove",str(worker))
            import shutil
            shutil.rmtree(source)
            restored=root/"restored"
            git(root,"clone","--branch","agent/H03",str(remote),str(restored))
            self.assertEqual(git(restored,"rev-parse","HEAD"),expected)
            self.assertEqual((restored/"candidate.py").read_text(),"def answer(): return 42\n")
            self.assertNotEqual(git(restored,"rev-parse","origin/main"),expected)
