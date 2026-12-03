"""Scientific panel compositions and exact polynomial transformation steps."""
from fractions import Fraction
import numpy as np
from pydantic import Field,model_validator
from typing import Literal
from .schema import Model,SceneSpec,Expr,REGISTRY,validate_scene
from .expression import compile_expression
from .core import SceneResult,compute_scene

class Panels(Model):
    panels:tuple[dict,...]=Field(min_length=2,max_length=4)
    columns:int=Field(default=2,ge=1,le=2)
    @model_validator(mode="before")
    @classmethod
    def reject_recursive(cls,raw):
        if isinstance(raw,dict):
            for p in raw.get("panels",[]):
                if not isinstance(p,dict) or p.get("kind")=="panels":raise ValueError("Nested panels not supported")
        return raw
    @model_validator(mode="after")
    def check(self):
        from .workflows import estimate_work
        specs=[validate_scene(p) for p in self.panels]
        if len({s.id for s in specs})!=len(specs):raise ValueError("Panel IDs must be unique")
        if sum(estimate_work(s) for s in specs)>50_000_000:raise ValueError("Panel work budget")
        return self

class Formula(Model):
    expressions:tuple[Expr,...]=Field(min_length=2,max_length=12)
    step:int=Field(default=0,ge=0,le=11)
    @model_validator(mode="after")
    def check(self):
        if self.step>=len(self.expressions):raise ValueError("Formula step outside sequence")
        return self

def polynomial(ir):
    """Exact rational coefficient arithmetic; deliberately restricted to polynomials."""
    def clean(p):
        p={k:v for k,v in p.items() if v}
        if any(k>64 or max(abs(v.numerator).bit_length(),v.denominator.bit_length())>4096 for k,v in p.items()):
            raise ValueError("Polynomial coefficient/degree budget")
        return p
    def add(a,b,sign=1):
        p=a.copy()
        for k,v in b.items():p[k]=p.get(k,Fraction(0))+sign*v
        return clean(p)
    def mul(a,b):
        p={}
        for i,u in a.items():
            for j,v in b.items():
                if i+j>64:raise ValueError("Polynomial degree budget")
                p[i+j]=p.get(i+j,Fraction(0))+u*v
        return clean(p)
    def walk(n):
        op=n[0]
        if op=="number":return clean({0:Fraction(str(n[1]))})
        if op=="name" and n[1]=="x":return {1:Fraction(1)}
        if op in ("pos","neg"):return {k:v*(-1 if op=="neg" else 1) for k,v in walk(n[1]).items()}
        if op not in ("+","-","*","/","**"):raise ValueError("Formula equivalence supports rational polynomials only")
        a,b=walk(n[1]),walk(n[2])
        if op=="+":return add(a,b)
        if op=="-":return add(a,b,-1)
        if op=="*":return mul(a,b)
        if op=="/":
            if set(b)!={0} or not b[0]:raise ValueError("Nonconstant or zero denominator changes domain")
            return clean({k:v/b[0] for k,v in a.items()})
        e=b.get(0,Fraction(0))
        if set(b)-{0} or e.denominator!=1 or not 0<=e<=16:raise ValueError("Polynomial power must be integer 0..16")
        if not a and e==0:raise ValueError("Undefined zero to zero in formula mode")
        p={0:Fraction(1)}
        for _ in range(int(e)):p=mul(p,a)
        return p
    return walk(ir.root)

def formula(s,cancel):
    m=s.typed_model()
    if s.parameters:raise ValueError("Formula transformations do not accept free parameters")
    polys=[polynomial(compile_expression(e,("x",))) for e in m.expressions]
    if any(p!=polys[0] for p in polys[1:]):raise ValueError("Formula transformation changes exact polynomial")
    coeff={str(k):str(v) for k,v in sorted(polys[0].items())}
    return SceneResult(s.kind,s.title,{"degrees":np.array(sorted(polys[0]),dtype=int)},"exact rational polynomial normal form",["Equivalence established within the restricted rational-polynomial grammar; not a general CAS proof."],{"steps":list(m.expressions),"step":m.step,"coefficients":coeff,"equivalent":True})

def panels(s,cancel):
    m=s.typed_model();specs=[validate_scene(p) for p in m.panels];children=[]
    for spec in specs:
        if cancel():raise InterruptedError("Cancelled")
        children.append(compute_scene(spec,cancel=cancel))
    arrays={f"panel{i}_{k}":a for i,r in enumerate(children) for k,a in r.arrays.items()}
    if sum(a.nbytes for a in arrays.values())>128*1024*1024:raise ValueError("Panel result memory budget")
    r=SceneResult(s.kind,s.title,arrays,"ordered multi-panel composition of independently validated scenes",
       [f"Panel {i+1}: {d}" for i,c in enumerate(children) for d in c.diagnostics],{"columns":m.columns,"panels":[{"id":spec.id,"kind":spec.kind,"metrics":r.metrics,"manifest":r.manifest} for spec,r in zip(specs,children)]})
    r.children=tuple(zip(children,(spec.view for spec in specs)))
    return r

REGISTRY.update({"panels":(Panels,(),None),"formula":(Formula,("x",),None)})
HANDLERS={"panels":panels,"formula":formula}
