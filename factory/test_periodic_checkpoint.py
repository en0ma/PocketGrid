import hashlib
import tempfile
import unittest
from pathlib import Path
from collect_periodic_checkpoints import collect

class PeriodicCheckpointTests(unittest.TestCase):
    def test_restore_and_reject_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            name="20260101T000000-1"
            source=root/"download"/("swarm-checkpoint-1-"+name)
            source.mkdir(parents=True)
            values={"base":"a"*40,"beads.jsonl":'{"id":"pc-abc"}\n'}
            for role in "coordinator research-1 research-2 engineer-1 engineer-2 engineer-3 engineer-4 verifier-1 verifier-2 infrastructure".split():
                values[role+".head"]="a"*40
            for path,value in values.items():
                (source/path).write_text(value)
            (source/"SHA256SUMS").write_text("".join(hashlib.sha256(value.encode()).hexdigest()+"  "+path+"\n" for path,value in values.items()))
            dest=root/"restored"
            self.assertEqual(collect(source.parent,dest),dest/name)
            self.assertEqual(collect(source.parent,dest),dest/name)
            (source/"SHA256SUMS").write_text("bad")
            with self.assertRaisesRegex(ValueError,"conflicting"):
                collect(source.parent,dest)
