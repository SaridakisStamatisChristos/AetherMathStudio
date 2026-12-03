"""Restricted immutable expression tree. No Python or CAS source execution."""
from dataclasses import dataclass
import ast
import math
import re,io,tokenize
import numpy as np

FUNCTIONS = {
    "sin": (np.sin,1), "cos": (np.cos,1), "tan": (np.tan,1),
    "asin": (np.arcsin,1), "acos": (np.arccos,1), "atan": (np.arctan,1),
    "atan2": (np.arctan2,2), "sinh": (np.sinh,1), "cosh": (np.cosh,1),
    "tanh": (np.tanh,1), "exp": (np.exp,1), "log": (np.log,1),
    "log10": (np.log10,1), "sqrt": (np.sqrt,1), "abs": (np.abs,1),
    "floor": (np.floor,1), "ceil": (np.ceil,1), "sign": (np.sign,1),
    "min": (np.minimum,2), "max": (np.maximum,2), "real": (np.real,1),
    "imag": (np.imag,1), "conj": (np.conj,1), "arg": (np.angle,1),
}
COMPLEX_ONLY = {"real","imag","conj","arg"}
REAL_ONLY = {"atan2","floor","ceil","min","max","sign"}
CONSTANTS = {"pi": math.pi, "e": math.e, "i": 1j}
RESERVED = set(FUNCTIONS) | set(CONSTANTS) | set("xyztuv")
OPS = {ast.Add: "+",ast.Sub:"-",ast.Mult:"*",ast.Div:"/",ast.Pow:"**"}
NUMERIC = {"+":np.add,"-":np.subtract,"*":np.multiply,"/":np.divide,"**":np.power}

@dataclass(frozen=True)
class ExpressionIR:
    root: tuple
    variables: tuple[str,...]
    complex_mode: bool = False

    def evaluate(self, values, shape=None):
        if set(values) != set(self.variables):
            raise ValueError("Expression variable mismatch")
        dtype = np.complex128 if self.complex_mode else np.float64
        env = {}
        for k,v in values.items():
            a = np.asarray(v)
            if not self.complex_mode and np.iscomplexobj(a):
                raise ValueError("Complex input in real expression")
            env[k] = np.asarray(a,dtype=dtype)
        def walk(n):
            op = n[0]
            if op == "number": return dtype(n[1])
            if op == "name": return env[n[1]] if n[1] in env else dtype(CONSTANTS[n[1]])
            if op == "neg": return np.negative(walk(n[1]))
            if op == "pos": return walk(n[1])
            if op == "call": return FUNCTIONS[n[1]][0](*(walk(x) for x in n[2:]))
            return NUMERIC[op](walk(n[1]),walk(n[2]))
        with np.errstate(all="ignore"):
            result = np.asarray(walk(self.root),dtype=dtype)
        if shape is not None:
            result = np.broadcast_to(result,shape).copy()
        return np.where(np.isfinite(result),result,np.nan)

    def symbolic(self):
        import sympy as sp
        names = {v:sp.Symbol(v, real=not self.complex_mode) for v in self.variables}
        fun = {"sin":sp.sin,"cos":sp.cos,"tan":sp.tan,"asin":sp.asin,"acos":sp.acos,
               "atan":sp.atan,"atan2":sp.atan2,"sinh":sp.sinh,"cosh":sp.cosh,"tanh":sp.tanh,
               "exp":sp.exp,"log":sp.log,"log10":lambda x:sp.log(x,10),"sqrt":sp.sqrt,
               "abs":sp.Abs,"floor":sp.floor,"ceil":sp.ceiling,"sign":sp.sign,
               "min":sp.Min,"max":sp.Max,"real":sp.re,"imag":sp.im,"conj":sp.conjugate,"arg":sp.arg}
        def walk(n):
            op = n[0]
            if op=="number": return sp.Rational(n[2])
            if op=="name": return names[n[1]] if n[1] in names else {"pi":sp.pi,"e":sp.E,"i":sp.I}[n[1]]
            if op=="neg": return -walk(n[1])
            if op=="pos": return walk(n[1])
            if op=="call": return fun[n[1]](*(walk(x) for x in n[2:]))
            a,b = walk(n[1]),walk(n[2])
            if op=="**":
                if not b.is_Integer or abs(b)>32: raise ValueError("Symbolic power must be integer in [-32,32]")
                return sp.Pow(a,b,evaluate=False)
            if op=="+": return sp.Add(a,b,evaluate=False)
            if op=="-": return sp.Add(a,-b,evaluate=False)
            if op=="*": return sp.Mul(a,b,evaluate=False)
            return sp.Mul(a,sp.Pow(b,-1,evaluate=False),evaluate=False)
        return walk(self.root),names

def compile_expression(source, variables=("x",), complex_mode=False):
    if not isinstance(source,str) or not 1<=len(source)<=2048:
        raise ValueError("Expression length must be 1..2048")
    if len(variables)>22 or len(set(variables))!=len(variables) or any(
        not v.isidentifier() or v.startswith("_") or v in FUNCTIONS or v in CONSTANTS for v in variables):
        raise ValueError("Invalid variable names")
    try:
        normalized=source.replace("^","**").strip()
        for tok in tokenize.generate_tokens(io.StringIO(normalized).readline):
            if tok.type==tokenize.NUMBER and not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",tok.string):
                raise ValueError("Only decimal/scientific literals are supported")
            if tok.type==tokenize.COMMENT:raise ValueError("Comments are not expression syntax")
            if tok.type==tokenize.NAME and not tok.string.isascii():raise ValueError("Only ASCII variable names are supported")
        tree=ast.parse(normalized,mode="eval")
    except (SyntaxError,RecursionError,tokenize.TokenError) as e: raise ValueError("Invalid expression syntax") from e
    count=0
    def visit(n,depth=0):
        nonlocal count
        count+=1
        if count>256 or depth>32: raise ValueError("Expression complexity limit")
        child=lambda x:visit(x,depth+1)
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            try: value=float(n.value)
            except OverflowError as e: raise ValueError("Literal overflow") from e
            if not math.isfinite(value) or abs(value)>1e100: raise ValueError("Literal magnitude limit")
            literal=ast.get_source_segment(normalized,n)
            if literal is None or len(literal)>128:raise ValueError("Literal digit budget")
            parts=re.split("[eE]",literal)
            if len(parts)==2 and abs(int(parts[1]))>400:raise ValueError("Literal exponent budget")
            return ("number",value,literal)
        if isinstance(n,ast.Name) and (n.id in variables or n.id in ("pi","e") or (complex_mode and n.id=="i")):
            return ("name",n.id)
        if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):
            return ("neg" if isinstance(n.op,ast.USub) else "pos",child(n.operand))
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            return (OPS[type(n.op)],child(n.left),child(n.right))
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
            name=n.func.id
            if (name in FUNCTIONS and not n.keywords and len(n.args)==FUNCTIONS[name][1]
                and (complex_mode or name not in COMPLEX_ONLY) and (not complex_mode or name not in REAL_ONLY)):
                return ("call",name,*(child(x) for x in n.args))
        raise ValueError("Forbidden expression syntax or function")
    return ExpressionIR(visit(tree.body),tuple(variables),complex_mode)
