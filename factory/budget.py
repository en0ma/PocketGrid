"""Thread-safe in-process reservation ledger; not an inference proxy."""
from decimal import Decimal
from threading import Lock
class Budget:
    def __init__(self, limit):
        self.limit=Decimal(str(limit))
        self.spent=Decimal(0)
        self.pending={}
        self.lock=Lock()
    def reserve(self, request_id, maximum):
        amount=Decimal(str(maximum))
        with self.lock:
            if not amount.is_finite() or amount<0 or request_id in self.pending: raise ValueError("invalid reservation")
            if self.spent+sum(self.pending.values())+amount>self.limit: raise ValueError("budget exhausted")
            self.pending[request_id]=amount
    def settle(self, request_id, actual):
        amount=Decimal(str(actual))
        with self.lock:
            if not amount.is_finite() or amount<0: raise ValueError("invalid cost")
            maximum=self.pending.pop(request_id)
            self.spent+=amount
            if amount>maximum: raise RuntimeError("reservation exceeded; stop session")
