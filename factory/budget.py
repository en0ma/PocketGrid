"""Thread-safe reservation ledger; not a network spending guarantee."""
from decimal import Decimal
from threading import Lock

def money(value):
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise ValueError("invalid amount")
    return amount

class Budget:
    def __init__(self, limit):
        self.limit = money(limit)
        self.spent = Decimal(0)
        self.pending = {}
        self.seen = set()
        self.stopped = False
        self.lock = Lock()

    def reserve(self, request_id, maximum):
        amount = money(maximum)
        with self.lock:
            if self.stopped:
                raise ValueError("session stopped")
            if not isinstance(request_id, str) or not request_id or request_id in self.seen:
                raise ValueError("invalid or replayed reservation")
            if self.spent + sum(self.pending.values()) + amount > self.limit:
                raise ValueError("budget exhausted")
            self.pending[request_id] = amount
            self.seen.add(request_id)

    def settle(self, request_id, actual):
        with self.lock:
            if request_id not in self.pending:
                raise ValueError("unknown reservation")
            try:
                amount = money(actual)
            except Exception:
                self.stopped = True
                raise
            maximum = self.pending.pop(request_id)
            self.spent += amount
            if amount > maximum or self.spent > self.limit:
                self.stopped = True
                raise RuntimeError("reservation exceeded; stop session")

    def uncertain(self, request_id):
        """Conservatively charge reservation and stop on unknown upstream outcome."""
        with self.lock:
            self.spent += self.pending.pop(request_id)
            self.stopped = True
