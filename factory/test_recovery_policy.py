import json
import tempfile
import unittest
from pathlib import Path
from recovery_policy import decide

class RecoveryPolicyTest(unittest.TestCase):
    def test_bounded_and_no_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"work-engineer-1-123.jsonl"
            state={"offsets":{},"attempts":{},"restarts":0}
            for i in range(3):
                with p.open("a") as f:
                    f.write(json.dumps({"direction":"from_agent","error_category":"provider"})+"\n")
                self.assertEqual(decide(d,state)[0], "restart" if i<2 else "stop")
                self.assertEqual(decide(d,state)[0], "continue")
            self.assertEqual(state["stop_reason"], "retry_exhausted")
            self.assertEqual(state["affected_roles"], ["engineer-1"])
    def test_fatal_precedence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"work-engineer-1-123.jsonl"
            p.write_text('\n'.join(json.dumps({"direction":"from_agent","error_category":c}) for c in ("provider","budget"))+"\n")
            state={"offsets":{},"attempts":{},"restarts":0}
            self.assertEqual(decide(d,state),("stop",[]))
            self.assertEqual(state["restarts"],0)
            self.assertEqual(state["stop_reason"],"permanent_error")
            self.assertEqual(state["affected_roles"],["engineer-1"])
