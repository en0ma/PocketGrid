import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from factory import reconciliation_gate as gate

class ReconciliationGateTests(unittest.TestCase):
    def test_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            city=Path(tmp)/"city"
            evidence=Path(tmp)/"evidence"
            city.mkdir()
            evidence.mkdir()
            before={"pc-a":"engineer-1"}
            with patch.object(gate,"active",return_value=before):
                gate.prepare(city,evidence,"50867841821")
                with self.assertRaises(ValueError):
                    gate.verify(city,evidence,"50867841821")
                marker=city/"reconciliation-complete.json"
                data={"run_id":"wrong","decisions":{"pc-a":"retained after review"},"summary":"reviewed","active_assignments":before}
                marker.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    gate.verify(city,evidence,"50867841821")
                data["run_id"]="50867841821"
                data["decisions"]={}
                marker.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    gate.verify(city,evidence,"50867841821")
                data["decisions"]={"pc-a":"retained after review"}
                data["active_assignments"]={}
                marker.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    gate.verify(city,evidence,"50867841821")
                data["active_assignments"]=before
                marker.write_text(json.dumps(data))
                gate.verify(city,evidence,"50867841821")
                self.assertTrue((evidence/"coordinator-reconciliation.json").is_file())
