import unittest
from model_router import choose
from budget import Budget
class RoutingTests(unittest.TestCase):
    def test_select(self):
        catalog=[{"id":"a","context_length":32000,"supported_parameters":["tools"],"pricing":{"prompt":"0.000001","completion":"0.000002"}}]
        self.assertEqual(choose(catalog,{},1)[0],"a")
        with self.assertRaises(ValueError): choose(catalog,{},0)
    def test_reserve(self):
        b=Budget(5)
        b.reserve("a",4)
        with self.assertRaises(ValueError): b.reserve("b",2)
        b.settle("a",3)
        b.reserve("b",2)
    def test_overrun(self):
        b=Budget(5)
        b.reserve("a",1)
        with self.assertRaises(RuntimeError): b.settle("a",2)
