import unittest
from session_policy import SessionPolicy

class SessionPolicyTests(unittest.TestCase):
    def test_normal_admission(self):
        self.assertEqual(SessionPolicy().decide(0,0,3),{"phase":"run","admit":7,"checkpoint":False})
    def test_checkpoint_boundary(self):
        p=SessionPolicy()
        self.assertFalse(p.decide(599,0,10)["checkpoint"])
        self.assertTrue(p.decide(600,0,10)["checkpoint"])
        self.assertFalse(p.decide(601,600,10)["checkpoint"])
    def test_drain_and_stop(self):
        p=SessionPolicy()
        self.assertEqual(p.decide(6299,6000,0)["phase"],"run")
        self.assertEqual(p.decide(6300,6000,0),{"phase":"drain","admit":0,"checkpoint":True})
        self.assertEqual(p.decide(7200,6600,2)["phase"],"stop")
    def test_fail_closed(self):
        p=SessionPolicy()
        for kwargs in ({"budget_stopped":True},{"stop_requested":True}):
            self.assertEqual(p.decide(1,0,0,**kwargs)["admit"],0)
        self.assertEqual(p.decide(1,0,11)["phase"],"drain")
    def test_invalid_policy(self):
        for kwargs in ({"max_agents":11},{"duration":7201},{"shutdown_reserve":7200},{"checkpoint_interval":0}):
            with self.assertRaises(ValueError): SessionPolicy(**kwargs)
    def test_invalid_state(self):
        for args in ((-1,0,0),(0,1,0),(0,0,-1),(float("nan"),0,0)):
            with self.assertRaises(ValueError): SessionPolicy().decide(*args)
