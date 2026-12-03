"""CAS work runs in a separate process with a hard wall-clock timeout."""
import json,subprocess,sys
from .expression import compile_expression
def symbolic(expression,variable="x",operation="differentiate",timeout=8):
    compile_expression(expression,(variable,))
    if operation not in ("differentiate","simplify","integrate","substitute"):raise ValueError("Unsupported symbolic operation")
    try:
        r=subprocess.run([sys.executable,"-m","aethermathstudio.symbolic"],input=json.dumps({"expression":expression,"variable":variable,"operation":operation}),
                         capture_output=True,text=True,timeout=timeout,check=True)
    except subprocess.TimeoutExpired:return {"status":"timeout","caveat":"No result accepted"}
    return json.loads(r.stdout)
def worker(raw):
    import sympy as sp
    ir=compile_expression(raw["expression"],(raw["variable"],));expr,names=ir.symbolic();x=names[raw["variable"]]
    result={"differentiate":lambda:sp.diff(expr,x),"simplify":lambda:sp.simplify(expr),"integrate":lambda:sp.integrate(expr,x),
            "substitute":lambda:expr.subs(x,1)}[raw["operation"]]()
    return {"status":"unevaluated" if result.has(sp.Integral,sp.Derivative) else "success","text":str(result),"latex":sp.latex(result),
            "caveat":"Real variable assumption; transformations may change excluded points. Substitution uses x=1; no domain-equivalence claim."}
if __name__=="__main__":
    try:print(json.dumps(worker(json.load(sys.stdin))))
    except Exception as e:print(json.dumps({"status":"failed","message":str(e)}))
