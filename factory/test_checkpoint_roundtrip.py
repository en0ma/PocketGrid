"""Exercise production checkpoint scripts against an offline bare remote."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

FACTORY = Path(__file__).resolve().parent

class CheckpointRoundtrip(unittest.TestCase):
    def test_publish_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            env = dict(PATH=os.environ["PATH"], HOME=tmp, GIT_CONFIG_NOSYSTEM="1",
                       GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                       GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid",
                       GITHUB_RUN_ID="42", POCKETGRID_LOCAL_TEST="1")
            def run(*args, cwd=base):
                return subprocess.check_output(args, cwd=cwd, env=env,
                                               stderr=subprocess.STDOUT, text=True, timeout=30).strip()
            remote = base / "remote.git"
            root = base / "root"
            city = base / "city"
            run("git", "init", "--bare", "--initial-branch=main", str(remote))
            run("git", "clone", str(remote), str(root))
            run("git", "commit", "--allow-empty", "-m", "base", cwd=root)
            run("git", "push", "origin", "HEAD:main", "HEAD:factory/state", cwd=root)
            (city / ".gc").mkdir(parents=True)
            worker = city / "work-engineer-1"
            run("git", "worktree", "add", "--detach", str(worker), cwd=root)
            (worker / "candidate.py").write_text("answer = 42\n")
            run("git", "add", "candidate.py", cwd=worker)
            run("git", "commit", "-m", "candidate", cwd=worker)
            expected = run("git", "rev-parse", "HEAD", cwd=worker)
            payload = '{"tasks":[{"id":"fixture","status":"open"}]}'
            (city / ".gc/beads.json").write_text(payload)
            run("bash", str(FACTORY / "publish_checkpoint.sh"), str(city), str(root))
            fresh = base / "fresh"
            run("git", "clone", str(remote), str(fresh))
            restored = base / "restored"
            (restored / ".gc").mkdir(parents=True)
            run("bash", str(FACTORY / "restore_checkpoint.sh"), str(fresh), str(restored), "42")
            self.assertEqual((restored / ".gc/beads.json").read_text(), payload)
            run("git", "fetch", "origin", "refs/heads/agent/42/engineer-1", cwd=fresh)
            self.assertEqual(run("git", "rev-parse", "FETCH_HEAD", cwd=fresh), expected)
            self.assertEqual(run("git", "show", "FETCH_HEAD:candidate.py", cwd=fresh), "answer = 42")
