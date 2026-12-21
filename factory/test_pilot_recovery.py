import unittest
from recovery_snapshot import ROLE, allowed

class PilotRecoveryTests(unittest.TestCase):
    def test_pilot_role(self):
        self.assertTrue(ROLE.fullmatch("work-engineer"))
        self.assertTrue(ROLE.fullmatch("work-engineer-4"))
        self.assertFalse(ROLE.fullmatch("work-engineer-5"))
    def test_product_tests(self):
        self.assertTrue(allowed("factory/test_guest_memory.py"))
        self.assertTrue(allowed("runtime/guest_memory.py"))
        self.assertFalse(allowed("factory/native_pilot.sh"))
        self.assertFalse(allowed("factory/test_secret.py"))
