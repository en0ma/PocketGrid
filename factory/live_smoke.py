"""Manual live inference experiment, not an autonomous agent or hard billing cap."""
import ast,json,os,re,urllib.request
from decimal import Decimal
from budget import Budget
from inference import Gateway
from model_router import choose
from openrouter_transport import OpenRouterTransport

PROMPT="Return only Python source defining clamp(value, lower, upper). Return value bounded inclusively by lower and upper. No imports, markdown, or other functions."
def verify(source):
    source=source.strip()
    fenced=re.fullmatch(r"```(?:python|py)?[ \t]*\n(.*?)\n```",source,re.DOTALL)
    if fenced: source=fenced.group(1)
    try:
        tree=ast.parse(source)
    except SyntaxError:
        raise ValueError("candidate is not valid Python") from None
    allowed=(ast.Module,ast.Expr,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.If,ast.Compare,ast.Name,ast.Load,ast.Constant,ast.Lt,ast.Gt,ast.LtE,ast.GtE,ast.IfExp,ast.Call,ast.BoolOp,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.UnaryOp,ast.Not)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef) or tree.body[0].name!="clamp":
        raise ValueError("unexpected candidate structure")
    for node in ast.walk(tree):
        if not isinstance(node,allowed): raise ValueError("unsupported candidate syntax: "+type(node).__name__)
        if isinstance(node,ast.Expr) and not (isinstance(node.value,ast.Constant) and isinstance(node.value.value,str)):
            raise ValueError("unsupported standalone expression")
        if isinstance(node,ast.Call) and (not isinstance(node.func,ast.Name) or node.func.id not in ("min","max")): raise ValueError("unsupported call")
        if isinstance(node,ast.Name) and node.id not in ("value","lower","upper","min","max","int","float"): raise ValueError("unsupported name")
    fn=tree.body[0]
    if fn.decorator_list or fn.args.defaults or fn.args.kw_defaults or fn.args.vararg or fn.args.kwarg or fn.args.kwonlyargs or fn.args.posonlyargs or [a.arg for a in fn.args.args]!=["value","lower","upper"]:
        raise ValueError("unexpected signature")
    for annotation in [fn.returns]+[a.annotation for a in fn.args.args]:
        if annotation is not None and (not isinstance(annotation,ast.Name) or annotation.id not in ("int","float")):
            raise ValueError("unsupported annotation")
    fn.returns=None
    for arg in fn.args.args: arg.annotation=None
    scope={"__builtins__":{"min":min,"max":max}}
    exec(compile(tree,"candidate","exec"),scope)
    for lo in range(-5,6):
        for hi in range(lo,6):
            for x in range(-10,11):
                if scope["clamp"](x,lo,hi)!=min(max(x,lo),hi): raise ValueError("oracle mismatch")
    return 1386

def eligible_models(catalog):
    accepted=[]
    for model in catalog:
        try:
            pricing=model["pricing"]
            if all(Decimal(str(v)).is_finite() and Decimal(str(v)) == 0 for k,v in pricing.items() if k not in ("prompt","completion")):
                accepted.append(model)
        except (ArithmeticError,TypeError,ValueError,KeyError,AttributeError):
            continue
    return accepted

def main():
    key=os.environ.get("OPENROUTER_API_KEY")
    if not key: raise SystemExit("OPENROUTER_API_KEY missing")
    if os.environ.get("POCKETGRID_LIVE_APPROVED")!="yes": raise SystemExit("manual approval required")
    with urllib.request.urlopen("https://openrouter.ai/api/v1/models",timeout=30) as response:
        catalog=json.load(response)["data"]
    eligible=eligible_models(catalog)
    # Paid smoke avoids shared free-tier capacity and auto-routing aliases.
    eligible=[m for m in eligible if not m["id"].endswith(":free") and Decimal(str(m["pricing"]["prompt"]))>0 and Decimal(str(m["pricing"]["completion"]))>0]
    model,_=choose(eligible,{},0.05,input_tokens=4096,output_tokens=256)
    print(json.dumps({"selected_model":model}),flush=True)
    budget=Budget("0.05")
    gateway=Gateway(budget,eligible,OpenRouterTransport(key,enabled=True),lambda m,msg:4096)
    result=gateway.complete("live-smoke-1",model,[{"role":"user","content":PROMPT}],256)
    print(json.dumps({"inference_received":True,"cost_usd":str(budget.spent),"finish_reason":result["choices"][0].get("finish_reason")}),flush=True)
    source=result["choices"][0]["message"]["content"]
    if not isinstance(source,str) or len(source)>4096: raise ValueError("invalid candidate")
    count=verify(source)
    print(json.dumps({"model":model,"cost_usd":str(budget.spent),"oracle_cases":count,"status":"passed"}))
if __name__=="__main__":
    main()
