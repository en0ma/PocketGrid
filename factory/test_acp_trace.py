import json
import unittest
from acp_trace import metadata

class ACPTraceTests(unittest.TestCase):
    def test_tool_update_excludes_payload(self):
        row = metadata(json.dumps({"method":"session/update","params":{"update":{"sessionUpdate":"tool_call","status":"failed","title":"SECRET","rawInput":{"token":"SECRET"}}}}).encode(),"from_agent")
        self.assertEqual(row["update"],"tool_call")
        self.assertEqual(row["status"],"failed")
        self.assertNotIn("SECRET",str(row))
    def test_error_and_stop(self):
        self.assertEqual(metadata(b'{"id":1,"error":{"code":-32603,"message":"private"}}',"from_agent")["error_code"],-32603)
        self.assertEqual(metadata(b'{"result":{"stopReason":"end_turn"}}',"from_agent")["stop_reason"],"end_turn")
