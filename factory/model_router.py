"""Select eligible models from an OpenRouter catalog; no network or credentials."""
from decimal import Decimal
def choose(catalog, scores, budget, input_tokens=12000, output_tokens=4000, exclude=()):
    candidates=[]
    for m in catalog:
        try:
            name=m["id"]
            if name in exclude or "tools" not in m.get("supported_parameters",[]): continue
            if m["context_length"] < input_tokens+output_tokens: continue
            p=m["pricing"]
            a,b=Decimal(p["prompt"]),Decimal(p["completion"])
            if not a.is_finite() or not b.is_finite() or min(a,b)<0: continue
            cost=a*input_tokens+b*output_tokens
            if cost>Decimal(str(budget)): continue
            quality=Decimal(str(scores.get(name,0.5)))
            candidates.append((cost/max(quality,Decimal("0.05")),name,cost))
        except (KeyError,ValueError,ArithmeticError,TypeError): continue
    if not candidates: raise ValueError("no eligible model")
    _,name,cost=min(candidates)
    return name,cost

# Explicit provisional capability policy, not measured benchmark scores.
# Fail closed rather than silently select an unqualified cheap model.
PREFERRED = ("qwen/qwen3-coder", "deepseek/deepseek-v3.2", "minimax/minimax-m2.5", "z-ai/glm-4.7")
def choose_curated(catalog, budget):
    for name in PREFERRED:
        try:
            return choose([m for m in catalog if m.get("id")==name], {}, budget)
        except ValueError:
            continue
    raise ValueError("No approved coding model fits the estimated request budget")
