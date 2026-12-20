import os
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path
from process_supervisor import ProcessSupervisor

@unittest.skipUnless(os.name == "posix", "POSIX process groups required")
class ProcessSupervisorTests(unittest.TestCase):
    def test_force_shutdown_and_drain(self):
        with tempfile.TemporaryDirectory() as directory:
            s=ProcessSupervisor()
            self.addCleanup(s.shutdown,0)
            code="import signal,time,pathlib; signal.signal(signal.SIGTERM,signal.SIG_IGN); pathlib.Path('ready').touch(); time.sleep(60)"
            s.launch("one",[sys.executable,"-c",code],cwd=directory,env={})
            deadline=time.monotonic()+5
            while not Path(directory,"ready").exists() and time.monotonic()<deadline:
                time.sleep(.02)
            self.assertTrue(Path(directory,"ready").exists())
            s.drain()
            with self.assertRaises(RuntimeError):
                s.launch("two",[sys.executable,"-c","pass"],cwd=directory,env={})
            self.assertEqual(s.shutdown(.1),{"one":-signal.SIGKILL})
    def test_duplicate_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            s=ProcessSupervisor()
            self.addCleanup(s.shutdown,0)
            s.launch("one",[sys.executable,"-c","import time; time.sleep(60)"],cwd=directory,env={})
            with self.assertRaises(RuntimeError):
                s.launch("one",[sys.executable,"-c","pass"],cwd=directory,env={})
