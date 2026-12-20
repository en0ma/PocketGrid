import unittest
from model_router import choose_curated

def model(name, price="0.000001"):
    return {"id":name,"supported_parameters":["tools"],"context_length":64000,"pricing":{"prompt":price,"completion":price}}

class CuratedRoutingTests(unittest.TestCase):
    def test_cheap_unapproved_model_not_selected(self):
        self.assertEqual(choose_curated([model("cheap", "0.00000001"),model("qwen/qwen3-coder")], .05)[0],"qwen/qwen3-coder")
    def test_no_approved_model_fails_closed(self):
        with self.assertRaises(ValueError): choose_curated([model("cheap")], .05)
    def test_budget_fallback(self):
        self.assertEqual(choose_curated([model("qwen/qwen3-coder","0.01"),model("deepseek/deepseek-v3.2")], .05)[0],"deepseek/deepseek-v3.2")
