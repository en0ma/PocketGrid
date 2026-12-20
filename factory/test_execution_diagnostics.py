import json,tempfile,unittest
from pathlib import Path
from acp_trace import metadata
from swarm_stall import recent_acp_activity

class ExecutionDiagnostics(unittest.TestCase):
    def test_error_classification_without_raw_data(self):
        row=metadata(json.dumps({"error":{"code":-32603,"message":"rate limit 429 SECRET"}}).encode(),"from_agent")
        self.assertEqual(row["error_category"],"rate_limit")
        self.assertNotIn("SECRET",json.dumps(row))
    def test_activity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"worker.jsonl"
            p.write_text(json.dumps({"direction":"from_agent","update":"tool_call","time":"1970-01-01T00:16:40+00:00"})+"\n")
            self.assertTrue(recent_acp_activity(d,now=1100))
            self.assertFalse(recent_acp_activity(d,now=2000))
