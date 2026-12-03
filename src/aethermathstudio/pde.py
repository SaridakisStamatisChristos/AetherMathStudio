"""Explicit stable 1D time integrators and sparse 2D Poisson solver."""
import math
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from pydantic import Field,model_validator
from .schema import Model,Finite,Domain,Expr,REGISTRY,validate_scene
from typing import Literal
from .core import SceneResult,grid
from .expression import compile_expression

class Evolution(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=2)
    x_domain:Domain=(0,1)
    duration:float=Field(default=.1,gt=0,le=100)
    diffusivity:float=Field(default=1,gt=0,le=100)
    speed:float=Field(default=1,gt=0,le=100)
    resolution:int=Field(default=81,ge=5,le=512)
    steps:int=Field(default=1600,ge=2,le=100000)
    frame:float=Field(default=1,ge=0,le=1)
    @model_validator(mode="after")
    def check(self):
        if self.resolution*(self.steps+1)>5_000_000:raise ValueError("PDE cell-time budget")
        return self
class Poisson(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=2)
    x_domain:Domain=(0,1)
    y_domain:Domain=(0,1)
    resolution:int=Field(default=41,ge=5,le=160)

def evolution(s,cancel):
    m=s.typed_model();x=grid(m.x_domain,m.resolution);dx=x[1]-x[0];dt=m.duration/m.steps
    heat=s.kind=="heat";ratio=m.diffusivity*dt/dx**2 if heat else m.speed*dt/dx
    if not math.isfinite(ratio) or ratio>(.5 if heat else 1):raise ValueError("Unstable explicit PDE: reduce time step or spatial resolution (CFL)")
    env=s.env();f=[compile_expression(e,("x",*env)).evaluate({"x":x,**env},x.shape) for e in m.expressions]
    if heat and len(f)!=1:raise ValueError("Heat requires one initial expression")
    if not all(np.isfinite(a).all() for a in f):raise ValueError("Nonfinite initial condition")
    for a in f:
        if max(abs(a[0]),abs(a[-1]))>1e-10*max(1,float(np.max(abs(a)))):raise ValueError("Initial data incompatible with zero Dirichlet boundaries")
    u=np.zeros((m.steps+1,len(x)));u[0]=f[0];u[0,[0,-1]]=0
    def lap(a):return a[:-2]-2*a[1:-1]+a[2:]
    if not heat:
        velocity=f[1] if len(f)==2 else np.zeros_like(x)
        u[1,1:-1]=u[0,1:-1]+dt*velocity[1:-1]+.5*ratio**2*lap(u[0])
    for n in range(0 if heat else 1,m.steps):
        if n%64==0 and cancel():raise InterruptedError("Cancelled")
        if heat:u[n+1,1:-1]=u[n,1:-1]+ratio*lap(u[n])
        else:u[n+1,1:-1]=2*u[n,1:-1]-u[n-1,1:-1]+ratio**2*lap(u[n])
        if not np.isfinite(u[n+1]).all():raise ValueError("Nonfinite PDE solution")
    t=np.linspace(0,m.duration,m.steps+1);idx=min(m.steps,int(m.frame*m.steps+.5))
    return SceneResult(s.kind,s.title,{"x":x,"t":t,"u":u,"slice":u[idx]},"FTCS heat" if heat else "centered wave; Taylor first step",["Zero Dirichlet boundaries; stability check is not a universal accuracy guarantee."],{"cfl":float(ratio),"dt":dt,"dx":float(dx),"time_index":idx,"slice_time":float(t[idx])})

def poisson(s,cancel):
    m=s.typed_model();n=m.resolution-2;x=grid(m.x_domain,m.resolution);y=grid(m.y_domain,m.resolution)
    X,Y=np.meshgrid(x,y);env=s.env()
    f=compile_expression(m.expressions[0],("x","y",*env)).evaluate({"x":X, "y":Y,**env},X.shape)
    if not np.isfinite(f).all():raise ValueError("Nonfinite forcing")
    def D(h):return sparse.diags([-np.ones(n-1),2*np.ones(n),-np.ones(n-1)],[-1,0,1],format="csr")/h**2
    A=sparse.kronsum(D(x[1]-x[0]),D(y[1]-y[0]),format="csr")
    b=f[1:-1,1:-1].ravel();sol=spsolve(A,b)
    if cancel():raise InterruptedError("Cancelled")
    if not np.isfinite(sol).all():raise ValueError("Poisson solve failed")
    u=np.zeros_like(X);u[1:-1,1:-1]=sol.reshape(n,n)
    metrics={"residual_inf":float(np.max(abs(A@sol-b))),"unknowns":n*n};arrays={"x":X,"y":Y,"z":u,"forcing":f}
    if len(m.expressions)==2:
        ref=compile_expression(m.expressions[1],("x","y",*env)).evaluate({"x":X,"y":Y,**env},X.shape)
        arrays["reference"]=ref;metrics["error_inf"]=float(np.max(abs(ref-u))) if np.isfinite(ref).all() else None
    return SceneResult(s.kind,s.title,arrays,"five-point negative Laplacian, sparse direct solve",["Reference expression is supplied, not proved. Zero Dirichlet boundaries."],metrics)

class Refinement(Model):
    equation:Literal["heat","wave","poisson"]="heat"
    base_intervals:int=Field(default=8,ge=4,le=16)
    levels:int=Field(default=4,ge=2,le=4)
    duration:float=Field(default=.1,gt=0,le=.2)

def refinement(s,cancel):
    m=s.typed_model();hs=[];errs=[];steps=[];ratios=[]
    for level in range(m.levels):
        if cancel():raise InterruptedError("Cancelled")
        n=m.base_intervals*2**level;h=1/n
        if m.equation=="poisson":
            child=validate_scene({"id":"refinement","title":"Manufactured Poisson","kind":"poisson","model":{"resolution":n+1,"expressions":["2*pi^2*sin(pi*x)*sin(pi*y)","sin(pi*x)*sin(pi*y)"]}})
            r=poisson(child,cancel);error=r.metrics["error_inf"];step=0;ratio=0.
        else:
            step=max(2,math.ceil(m.duration/(.4*h*h if m.equation=="heat" else .4*h)))
            child=validate_scene({"id":"refinement","title":"Manufactured evolution","kind":m.equation,"model":{"resolution":n+1,"steps":step,"duration":m.duration,"expressions":["sin(pi*x)"]}})
            r=evolution(child,cancel);x=r.arrays["x"]
            exact=np.sin(np.pi*x)*(np.exp(-np.pi**2*m.duration) if m.equation=="heat" else np.cos(np.pi*m.duration))
            error=float(np.max(np.abs(r.arrays["slice"]-exact)));ratio=r.metrics["cfl"]
        hs.append(h);errs.append(error);steps.append(step);ratios.append(ratio)
    orders=[float(np.log2(a/b)) if a>0 and b>0 else None for a,b in zip(errs,errs[1:])]
    return SceneResult(s.kind,s.title,{"h":np.array(hs),"error":np.array(errs),"steps":np.array(steps),"cfl":np.array(ratios)},"Manufactured sine-mode grid refinement",["Observed orders are evidence for this manufactured problem, not a general convergence proof."],{"equation":m.equation,"orders":orders,"boundary":"zero Dirichlet","error_norm":"L infinity"})

REGISTRY.update({"pde_convergence":(Refinement,(),None),"heat":(Evolution,("x",),None),"wave":(Evolution,("x",),None),"poisson":(Poisson,("x","y"),None)})
HANDLERS={"pde_convergence":refinement,"heat":evolution,"wave":evolution,"poisson":poisson}
