"""Bounded advanced numerical methods. No renderer or HTTP dependency."""
import math
import numpy as np
from scipy import optimize,interpolate,integrate
from pydantic import Field,model_validator
from typing import Literal
from .schema import Model,Finite,Domain,Expr,REGISTRY
from .core import SceneResult,grid
from .expression import compile_expression

class Root(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=1)
    x_domain:Domain=(0,2)
    tolerance:float=Field(default=1e-10,ge=1e-14,le=.01)
    residual_tolerance:float=Field(default=1e-7,gt=0,le=.1)
    max_iterations:int=Field(default=100,ge=1,le=500)
    samples:int=Field(default=801,ge=3,le=20000)
class Optimize(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=1)
    x_domain:Domain=(-3,3)
    tolerance:float=Field(default=1e-8,ge=1e-14,le=.01)
    max_iterations:int=Field(default=200,ge=1,le=1000)
    samples:int=Field(default=801,ge=3,le=20000)
class Interpolate(Model):
    knots:tuple[tuple[Finite,Finite],...]=Field(min_length=2,max_length=1000)
    method:Literal["linear","pchip","cubic"]="pchip"
    samples:int=Field(default=600,ge=3,le=20000)
    @model_validator(mode="after")
    def check(self):
        if any(a[0]>=b[0] for a,b in zip(self.knots,self.knots[1:])):raise ValueError("Knots must be strictly increasing")
        if self.method=="cubic" and len(self.knots)<4:raise ValueError("Cubic interpolation needs four knots")
        if max(abs(x) for k in self.knots for x in k)>1e100:raise ValueError("Knot magnitude limit")
        return self
class Fourier(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=1)
    x_domain:Domain=(0,6.283185307179586)
    samples:int=Field(default=512,ge=4,le=16384)
    harmonics:int=Field(default=8,ge=1,le=8192)
    @model_validator(mode="after")
    def check(self):
        if self.harmonics>self.samples//2:raise ValueError("Harmonics exceed Nyquist bin")
        return self
class Quadrature(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=2)
    x_domain:Domain=(0,1)
    initial_intervals:int=Field(default=8,ge=2,le=256,multiple_of=2)
    levels:int=Field(default=6,ge=2,le=10)
    exact:Finite|None=None
    @model_validator(mode="after")
    def check(self):
        if self.initial_intervals*2**(self.levels-1)>32768:raise ValueError("Quadrature sample budget")
        return self

def evaluator(s):
    m=s.typed_model();env=s.env();ir=[compile_expression(e,("x",*env)) for e in m.expressions]
    def f(x):
        shape=np.shape(x);values=[e.evaluate({"x":x,**env},shape) for e in ir]
        return values[0] if len(values)==1 else values[0]-values[1]
    return f

def root(s,cancel):
    m=s.typed_model();f=evaluator(s);x=grid(m.x_domain,m.samples);y=f(x)
    lo,hi=m.x_domain
    def scalar(t):
        if cancel():raise InterruptedError("Cancelled")
        v=float(f(t))
        if not math.isfinite(v):raise ValueError("Nonfinite bracket evaluation")
        return v
    a,b=scalar(lo),scalar(hi);steps=[]
    if a==0:best=lo
    elif b==0:best=hi
    elif np.signbit(a)==np.signbit(b):raise ValueError("No sign-changing bracket")
    else:
        for i in range(m.max_iterations):
            best=lo+(hi-lo)/2
            c=scalar(best);steps.append([lo,hi,best,abs(c)])
            if c==0 or hi-lo<=m.tolerance:break
            if np.signbit(c)==np.signbit(a):lo=best;a=c
            else:hi=best;b=c
    residual=abs(scalar(best));accepted=residual<=m.residual_tolerance
    return SceneResult(s.kind,s.title,{"x":x,"y":y,"history":np.asarray(steps,dtype=float).reshape(-1,4)},
        "bounded bisection",["A sign change may be a discontinuity; acceptance requires a small residual, not a continuity proof."],
        {"status":"accepted" if accepted else "unresolved","root":best if accepted else None,"candidate":best,"residual":residual,"bracket":[lo,hi],"iterations":len(steps)})

def minimize(s,cancel):
    m=s.typed_model();f=evaluator(s);x=grid(m.x_domain,m.samples);y=f(x);history=[]
    def objective(t):
        if cancel():raise InterruptedError("Cancelled")
        v=float(f(t))
        if not math.isfinite(v):raise ValueError("Nonfinite objective")
        history.append([t,v]);return v
    if not np.isfinite(y).all():raise ValueError("Nonfinite objective on sampled interval")
    r=optimize.minimize_scalar(objective,bounds=m.x_domain,method="bounded",options={"xatol":m.tolerance,"maxiter":m.max_iterations})
    candidates=[(float(r.x),float(r.fun)),*((a,objective(a)) for a in m.x_domain)]
    best,value=min(candidates,key=lambda q:q[1])
    return SceneResult(s.kind,s.title,{"x":x,"y":y,"history":np.asarray(history)},"bounded scalar minimization with endpoint checks",
       ["Local scalar search; global minimum is not guaranteed for multimodal objectives."],
       {"status":"converged" if r.success else "unresolved","candidate":best,"value":value,"iterations":int(r.nit),"evaluations":len(history),"solver_message":str(r.message)})

def interpolation(s,cancel):
    m=s.typed_model();knots=np.asarray(m.knots);x=grid((knots[0,0],knots[-1,0]),m.samples)
    xx,yy=knots.T
    f=(lambda q:np.interp(q,xx,yy)) if m.method=="linear" else (interpolate.PchipInterpolator(xx,yy,extrapolate=False) if m.method=="pchip" else interpolate.CubicSpline(xx,yy,extrapolate=False))
    y=f(x);err=float(np.max(abs(f(xx)-yy)))
    return SceneResult(s.kind,s.title,{"x":x,"y":y,"knots":knots},"interpolation: "+m.method,["No extrapolation; knot agreement does not guarantee between-knot accuracy."],{"knot_residual":err})

def fourier(s,cancel):
    m=s.typed_model();n=m.samples;lo,hi=m.x_domain;dx=(hi-lo)/n;x=lo+np.arange(n)*dx
    if np.any(np.diff(x)<=0):raise ValueError("Fourier grid precision exhausted")
    y=evaluator(s)(x)
    if not np.isfinite(y).all():raise ValueError("FFT requires finite samples")
    coeff=np.fft.rfft(y)/n;amplitude=abs(coeff)*2;amplitude[0]/=2
    if n%2==0:amplitude[-1]/=2
    truncated=coeff.copy();truncated[m.harmonics+1:]=0
    reconstruction=np.fft.irfft(truncated*n,n=n)
    weights=np.full(len(coeff),2.);weights[0]=1
    if n%2==0:weights[-1]=1
    return SceneResult(s.kind,s.title,{"x":x,"y":y,"reconstruction":reconstruction,"frequency":np.fft.rfftfreq(n,dx),"amplitude":amplitude,"coefficients":coeff},
       "rFFT/N, one-sided amplitudes, endpoint excluded",["Periodic extension assumed; leakage and aliasing are possible."],
       {"parseval_residual":float(abs(np.mean(y*y)-np.sum(weights*abs(coeff)**2))),"rmse":float(np.sqrt(np.mean((y-reconstruction)**2))),"sample_spacing":dx})

def quadrature(s,cancel):
    m=s.typed_model();f=evaluator(s);rows=[]
    for level in range(m.levels):
        if cancel():raise InterruptedError("Cancelled")
        n=m.initial_intervals*2**level;x=grid(m.x_domain,n+1);y=f(x)
        mid=f((x[:-1]+x[1:])/2)
        from .core import line_breaks
        if not np.isfinite(y).all() or not np.isfinite(mid).all() or line_breaks(x,y,mid)[2]:
            raise ValueError("Nonfinite or suspected discontinuous integrand")
        rows.append([n,float(np.trapezoid(y,x)),float(integrate.simpson(y,x=x))])
    data=np.asarray(rows);exact=m.exact
    arrays={"x":x,"y":y,"intervals":data[:,0].astype(int),"trapezoid":data[:,1],"simpson":data[:,2]}
    if exact is not None:
        arrays["trapezoid_error"]=abs(data[:,1]-exact);arrays["simpson_error"]=abs(data[:,2]-exact)
    return SceneResult(s.kind,s.title,arrays,"composite trapezoid and Simpson refinement",
        ["User reference is not independently proved; finite refinement cannot certify improper convergence."],
        {"trapezoid":rows[-1][1],"simpson":rows[-1][2],"reference":exact,"last_simpson_difference":abs(rows[-1][2]-rows[-2][2])})

MODELS={"root":(Root,("x",),1),"optimization":(Optimize,("x",),1),"interpolation":(Interpolate,(),None),"fourier":(Fourier,("x",),1),"quadrature":(Quadrature,("x",),None)}
HANDLERS={"root":root,"optimization":minimize,"interpolation":interpolation,"fourier":fourier,"quadrature":quadrature}
REGISTRY.update(MODELS)
