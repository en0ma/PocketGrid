import unittest
from concurrent.futures import ThreadPoolExecutor
from budget import Budget
from inference import Gateway

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.budget = Budget(5)
        self.calls = []
        self.catalog = [{"id":"test","pricing":{"prompt":"0.01","completion":"0.01"}}]
        self.messages = [{"role":"user","content":"fixture"}]
        def transport(body):
            self.calls.append(body)
            return {"usage":{"cost":"0.5"}}
        self.gateway = Gateway(self.budget,self.catalog,transport,lambda *_: 50)

    def test_admission_and_replay(self):
        self.gateway.complete("one","test",self.messages,50)
        with self.assertRaises(ValueError):
            self.gateway.complete("one","test",self.messages,50)
        self.assertEqual(len(self.calls),1)

    def test_reject_before_transport(self):
        with self.assertRaises(ValueError):
            self.gateway.complete("one","test",self.messages,500)
        self.assertEqual(self.calls,[])

    def test_uncertain(self):
        self.gateway.transport = lambda _: {}
        with self.assertRaises(KeyError):
            self.gateway.complete("one","test",self.messages,50)
        self.assertTrue(self.budget.stopped)
        self.assertEqual(self.budget.spent,1)
        with self.assertRaises(ValueError):
            self.gateway.complete("two","test",self.messages,50)

    def test_concurrent_reservations(self):
        def reserve(i):
            try:
                self.budget.reserve(str(i),1)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=10) as pool:
            self.assertEqual(sum(pool.map(reserve,range(10))),5)

    def test_overrun_latches(self):
        self.budget.reserve("one",1)
        with self.assertRaises(RuntimeError):
            self.budget.settle("one",2)
        with self.assertRaises(ValueError):
            self.budget.reserve("two",1)

    def test_unsupported_pricing(self):
        self.catalog[0]["pricing"]["request"] = "0.01"
        with self.assertRaises(ValueError):
            self.gateway.complete("one","test",self.messages,50)
        self.assertEqual(self.calls,[])

    def test_output_bounds(self):
        for bound in (0,8193,True,None):
            with self.assertRaises(ValueError):
                self.gateway.complete("one","test",self.messages,bound)
        self.assertEqual(self.calls,[])

    def test_malformed_messages(self):
        for messages in ([],[{"role":"tool","content":"x"}],[{"role":"user","content":[1]}]):
            with self.assertRaises(ValueError):
                self.gateway.complete("one","test",messages,50)
        self.assertEqual(self.calls,[])
