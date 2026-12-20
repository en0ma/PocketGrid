"""Offline-testable inference admission. No credentials or network transport."""
from decimal import Decimal
from budget import money

class Gateway:
    def __init__(self, budget, catalog, transport, count_tokens):
        self.budget = budget
        self.catalog = {m["id"]: m for m in catalog}
        self.transport = transport
        self.count_tokens = count_tokens

    def complete(self, request_id, model, messages, max_tokens):
        if type(max_tokens) is not int or not 1 <= max_tokens <= 8192:
            raise ValueError("invalid output bound")
        if not isinstance(messages, list) or not messages:
            raise ValueError("invalid messages")
        for m in messages:
            if not isinstance(m, dict) or set(m) != {"role", "content"} or m["role"] not in ("system", "user", "assistant") or not isinstance(m["content"], str):
                raise ValueError("unsupported message")
        pricing = self.catalog[model]["pricing"]
        # Reject pricing schemes not covered by this prototype.
        for k, v in pricing.items():
            if k not in ("prompt", "completion") and money(v) != 0:
                raise ValueError("unsupported pricing")
        tokens = self.count_tokens(model, messages)
        if type(tokens) is not int or tokens < 0:
            raise ValueError("invalid token bound")
        maximum = money(pricing["prompt"]) * tokens + money(pricing["completion"]) * max_tokens
        self.budget.reserve(request_id, maximum)
        try:
            response = self.transport({"model": model, "messages": messages, "max_tokens": max_tokens, "stream": False, "provider": {"allow_fallbacks": False}})
            cost = money(response["usage"]["cost"])
        except Exception:
            self.budget.uncertain(request_id)
            raise
        self.budget.settle(request_id, cost)
        return response
