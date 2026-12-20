import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"conformance"))
import compare_geometry,compare_hit_testing,compare_layout

class NativeReferenceTests(unittest.TestCase):
    def test_saved_native_observations(self):
        data=json.loads((ROOT/"conformance/reference/uikit.json").read_text())
        self.assertEqual(compare_geometry.compare(data["geometry"]),6)
        self.assertEqual(compare_hit_testing.compare(data["hit"]),12)
        self.assertEqual(compare_layout.compare(data["layout"]),5)

    def test_saved_scroll_observations(self):
        import compare_scroll
        data=json.loads((ROOT/"conformance/reference/scroll.json").read_text())
        self.assertEqual(compare_scroll.compare(data["rows"]),6)

    def test_saved_layer_observations(self):
        import compare_layer
        data=json.loads((ROOT/"conformance/reference/layer.json").read_text())
        self.assertEqual(compare_layer.compare(data["rows"]),6)
