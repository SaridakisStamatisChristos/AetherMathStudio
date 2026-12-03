"""Bounded geometry, GF(2) homology and persistence labs."""
from itertools import combinations
import numpy as np
from pydantic import Field,model_validator
from typing import Literal
from .schema import Model,Finite,Domain,Expr,REGISTRY
from .core import SceneResult,grid
from .expression import compile_expression

class Construction(Model):
    vertices:tuple[tuple[Finite,Finite],tuple[Finite,Finite],tuple[Finite,Finite]]
    @model_validator(mode="after")
    def check(self):
        if max(abs(x) for v in self.vertices for x in v)>1e50:raise ValueError("Coordinate magnitude limit")
        return self
class Curvature(Model):
    expressions:tuple[Expr,...]=Field(min_length=2,max_length=2)
    t_domain:Domain=(0,6.283185307179586)
    samples:int=Field(default=1001,ge=5,le=20000)
class Homology(Model):
    simplices:tuple[tuple[int,...],...]=Field(min_length=1,max_length=2000)
    @model_validator(mode="after")
    def check(self):
        if any(not 1<=len(s)<=3 or len(set(s))!=len(s) or any(v<0 or v>1000000 for v in s) for s in self.simplices):raise ValueError("Invalid simplex")
        return self
class Persistence(Model):
    points:tuple[tuple[Finite,Finite],...]=Field(min_length=2,max_length=150)
    threshold:float|None=Field(default=None,gt=0,le=1e100)
    @model_validator(mode="after")
    def check(self):
        if max(abs(x) for p in self.points for x in p)>1e50:raise ValueError("Coordinate magnitude limit")
        return self
class Seam(Model):
    surface:Literal["sphere","torus","mobius"]="torus"
    major:float=Field(default=2,gt=0,le=1e50)
    minor:float=Field(default=.5,gt=0,le=1e50)
    resolution:int=Field(default=80,ge=8,le=256)
    @model_validator(mode="after")
    def check(self):
        if self.surface!="sphere" and self.major<=self.minor:raise ValueError("Require major radius > minor radius")
        return self

def construction(s,cancel):
    p=np.asarray(s.typed_model().vertices);a,b,c=p
    A=2*(p[1:]-a);rhs=np.sum((p[1:]-a)**2,axis=1)
    if np.linalg.matrix_rank(A)<2:raise ValueError("Collinear or numerically degenerate triangle")
    center=a+np.linalg.solve(A,rhs);lengths=np.linalg.norm(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0),axis=1)
    inc=lengths@p/lengths.sum();radius=float(np.linalg.norm(center-a))
    area=float(abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2)
    inradius=2*area/lengths.sum()
    return SceneResult(s.kind,s.title,{"vertices":p,"circumcenter":center,"incenter":inc,"midpoints":(p+np.roll(p,-1,axis=0))/2},"linear circumcenter solve and side-weighted incenter",[],{"circumradius":radius,"inradius":float(inradius),"area":area})

def curvature(s,cancel):
    m=s.typed_model();t=grid(m.t_domain,m.samples);env=s.env()
    x,y=[compile_expression(e,("t",*env)).evaluate({"t":t,**env},t.shape) for e in m.expressions]
    dx,dy=np.gradient(x,t,edge_order=2),np.gradient(y,t,edge_order=2)
    ddx,ddy=np.gradient(dx,t,edge_order=2),np.gradient(dy,t,edge_order=2)
    speed=np.hypot(dx,dy)
    with np.errstate(all="ignore"):k=(dx*ddy-dy*ddx)/speed**3
    k=np.where((speed>1e-12)&np.isfinite(k),k,np.nan)
    return SceneResult(s.kind,s.title,{"t":t,"x":x,"y":y,"curvature":k,"speed":speed},"signed planar curvature by finite differences",["Near-zero speed masked; endpoints use one-sided differences. Curvature is a numerical estimate."],{"valid_fraction":float(np.isfinite(k).mean())})

def gf2_rank(columns):
    pivots={}
    for col in columns:
        while col:
            k=col.bit_length()-1
            if k not in pivots:pivots[k]=col;break
            col^=pivots[k]
    return len(pivots)

def boundaries(simplices):
    sets=[set(),set(),set()]
    for simplex in simplices:
        for n in range(1,len(simplex)+1):sets[n-1].update(combinations(sorted(simplex),n))
    V,E,F=map(sorted,sets);vi={v:i for i,v in enumerate(V)};ei={e:i for i,e in enumerate(E)}
    d1=[(1<<vi[(a,)])|(1<<vi[(b,)]) for a,b in E]
    d2=[sum(1<<ei[e] for e in combinations(f,2)) for f in F]
    for f in F:
        if len(f)!=3:raise AssertionError("Invalid face")
        chain=0
        for e in combinations(f,2):chain^=d1[ei[e]]
        if chain:raise AssertionError("Boundary composition nonzero")
    return V,E,F,d1,d2

def homology(s,cancel):
    V,E,F,d1,d2=boundaries(s.typed_model().simplices);r1=gf2_rank(d1);r2=gf2_rank(d2)
    b=[len(V)-r1,len(E)-r1-r2,len(F)-r2]
    # Sparse actual boundary matrices as row/column index pairs.
    def coo(cols):
        return np.asarray([(i,j) for j,c in enumerate(cols) for i in range(c.bit_length()) if c>>i&1],dtype=int).reshape(-1,2)
    return SceneResult(s.kind,s.title,{"vertices":np.array([v[0] for v in V]),"edges":np.array(E,dtype=int).reshape(-1,2),"faces":np.array(F,dtype=int).reshape(-1,3),"d1_coo":coo(d1),"d2_coo":coo(d2)},"canonical closure and exact bit-packed GF(2) elimination",["Betti numbers over F2; no integer torsion or orientability claim."],{"betti":b,"ranks":[r1,r2],"chi":len(V)-len(E)+len(F),"boundary_shapes":[[len(V),len(E)],[len(E),len(F)]],"boundary_squared_zero":True})

def persistence(s,cancel):
    try:
        from ripser import ripser
    except ImportError as e:raise RuntimeError("Optional ripser backend unavailable; install the research extra") from e
    m=s.typed_model();points=np.asarray(m.points)
    kw={"maxdim":1}
    if m.threshold is not None:kw["thresh"]=m.threshold
    d=ripser(points,**kw)["dgms"]
    a={f"H{i}":np.asarray(x,dtype=float) for i,x in enumerate(d)}
    for k in list(a):
        a[k+"_essential"]=np.isposinf(a[k][:,1]);a[k]=np.where(np.isfinite(a[k]),a[k],np.nan)
    return SceneResult(s.kind,s.title,{"points":points,**a},"Ripser Vietoris–Rips persistence over F2",["Infinite death represented by mask plus essential flag; thresholded runs mean survival to cutoff, not globally essential."],{"threshold":m.threshold,"counts":[len(x) for x in d]})

def seam(s,cancel):
    from .science import geometry_surface
    from .schema import validate_scene
    m=s.typed_model();spec=validate_scene({"id":s.id,"title":s.title,"kind":"geometry_surface","model":m.model_dump(mode="json")})
    r=geometry_surface(spec,cancel);a=r.arrays
    xyz=np.stack([a[k] for k in "xyz"],axis=-1)
    right=xyz[::-1,-1] if m.surface=="mobius" else xyz[:,-1]
    error=np.linalg.norm(xyz[:,0]-right,axis=1)
    metrics={"seam_max":float(error.max()),"seam_rms":float(np.sqrt(np.mean(error**2))),"reversed":m.surface=="mobius"}
    if m.surface=="torus":metrics["second_seam_max"]=float(np.linalg.norm(xyz[0]-xyz[-1],axis=1).max())
    if m.surface=="sphere":metrics["pole_spread"]=float(max(np.linalg.norm(xyz[0]-xyz[0,0],axis=1).max(),np.linalg.norm(xyz[-1]-xyz[-1,0],axis=1).max()))
    return SceneResult(s.kind,s.title,{**a,"seam_error":error},"parametric seam residual",r.diagnostics+["Residual is numerical evidence, not proof of topology."],metrics)

REGISTRY.update({"construction":(Construction,(),None),"curvature":(Curvature,("t",),2),"homology":(Homology,(),None),"persistence":(Persistence,(),None),"seam":(Seam,(),None)})
HANDLERS={"construction":construction,"curvature":curvature,"homology":homology,"persistence":persistence,"seam":seam}
