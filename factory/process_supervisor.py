"""Trusted runner-side process lifecycle. Not a security sandbox."""
import os
import signal
import subprocess
import time

class ProcessSupervisor:
    def __init__(self):
        self.children = {}
        self.draining = False

    def launch(self, task_id, argv, *, cwd, env):
        if self.draining or task_id in self.children or len(self.children) >= 10:
            raise RuntimeError("admission denied")
        if not argv or not isinstance(argv, (list, tuple)):
            raise ValueError("explicit argument vector required")
        p = subprocess.Popen(argv, cwd=cwd, env=dict(env), start_new_session=True,
                             stdin=subprocess.DEVNULL)
        self.children[task_id] = p
        return p.pid

    def reap(self):
        # Keep group ownership until shutdown, including after leader exit.
        return {key: p.poll() for key, p in self.children.items()}

    def drain(self):
        self.draining = True

    def shutdown(self, grace=5):
        if not 0 <= grace <= 30:
            raise ValueError("invalid grace")
        self.drain()
        for p in self.children.values():
            self._signal(p.pid, signal.SIGTERM)
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline:
            if all(p.poll() is not None for p in self.children.values()):
                break
            time.sleep(min(0.05, max(0, deadline-time.monotonic())))
        for p in self.children.values():
            self._signal(p.pid, signal.SIGKILL)
        results = {key: p.wait(timeout=5) for key,p in self.children.items()}
        self.children.clear()
        return results

    @staticmethod
    def _signal(group, sig):
        try:
            os.killpg(group, sig)
        except ProcessLookupError:
            pass
