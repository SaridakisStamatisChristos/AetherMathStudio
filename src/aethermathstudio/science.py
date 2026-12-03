"""Numerical engines with explicit bounds, methods and diagnostics."""
import math
import numpy as np
from scipy import integrate,stats
from pydantic import Field,model_validator
from typing import Literal
from .schema import Model,Finite,Domain,Expr,REGISTRY
from .expression import compile_expression
from .core import SceneResult,evaluate,grid,line_breaks

class Calculus(Model):
    expressions: tuple[Expr,...]=Field(min_length=1,max_length=2)
    x_domain: Domain=(-2,2)
    samples:int=Field(default=1001,ge=3,le=20000)
    point:Finite=0
    h:float=Field(default=1e-4,gt=0,le=1)
    rectangles:int=Field(default=12,ge=1,le=2000)
    @model_validator(mode="after")
    def check(self):
        if not self.x_domain[0]<=self.point<=self.x_domain[1]:raise ValueError("Tangent point outside domain")
        return self

class Matrix(Model):
    matrix:tuple[tuple[Finite,...],...]
    vector:tuple[Finite,...]
    blend:float=Field(default=1,ge=0,le=1)
    @model_validator(mode="after")
    def check(self):
        n=len(self.matrix)
        if n not in (2,3) or any(len(r)!=n for r in self.matrix) or len(self.vector)!=n:
            raise ValueError("Visualization requires square 2x2 or 3x3 matrix and matching vector")
        if max(abs(x) for r in self.matrix for x in r)>1e100 or max(map(abs,self.vector))>1e100:
            raise ValueError("Matrix magnitude limit")
        return self

class Field2D(Model):
    expressions:tuple[Expr,...]=Field(min_length=2,max_length=2)
    x_domain:Domain=(-3,3)
    y_domain:Domain=(-3,3)
    resolution:int=Field(default=31,ge=5,le=128)
    normalize:bool=False

class Ode(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=3)
    t_domain:Domain=(0,10)
    initial:tuple[tuple[Finite,...],...]=Field(min_length=1,max_length=16)
    method:Literal["rk4","rk45"]="rk4"
    steps:int=Field(default=1000,ge=2,le=100000)
    rtol:float=Field(default=1e-7,ge=1e-12,le=.1)
    atol:float=Field(default=1e-9,ge=1e-14,le=.1)
    view_mode:Literal["time","phase"]="phase"
    @model_validator(mode="after")
    def check(self):
        if any(len(x)!=len(self.expressions) for x in self.initial):raise ValueError("Initial state dimension mismatch")
        if self.steps*len(self.initial)>100000:raise ValueError("ODE total step budget")
        return self

class Fractal(Model):
    x_domain:Domain=(-2.2,1.0)
    y_domain:Domain=(-1.5,1.5)
    width:int=Field(default=512,ge=2,le=4096)
    height:int=Field(default=512,ge=2,le=4096)
    iterations:int=Field(default=200,ge=1,le=5000)
    c:tuple[Finite,Finite]=(-.8,.156)
    @model_validator(mode="after")
    def check(self):
        if max(map(abs,self.c))>1e100:raise ValueError("Complex constant magnitude limit")
        if self.width*self.height*self.iterations>2_000_000_000:raise ValueError("Fractal work budget exceeded")
        for (lo,hi),n in [(self.x_domain,self.width),(self.y_domain,self.height)]:
            if (hi-lo)/n<=2*np.spacing(max(abs(lo),abs(hi))):raise ValueError("Pixel precision exhausted")
        return self

class ComplexField(Model):
    expressions:tuple[Expr,...]=Field(min_length=1,max_length=1)
    x_domain:Domain=(-3,3)
    y_domain:Domain=(-3,3)
    resolution:int=Field(default=400,ge=8,le=512)

class Geometry(Model):
    vertices:tuple[tuple[Finite,Finite],...]=Field(min_length=1,max_length=500)
    primitive:Literal["polygon","segment","point","circle"]="polygon"
    radius:float=Field(default=1,gt=0,le=1e50)
    transform:tuple[tuple[Finite,Finite],tuple[Finite,Finite]]=((1,0),(0,1))
    @model_validator(mode="after")
    def check(self):
        required={"point":1,"circle":1,"segment":2,"polygon":3}[self.primitive]
        if len(self.vertices)<required or (self.primitive!="polygon" and len(self.vertices)!=required):raise ValueError("Wrong number of vertices")
        if max(abs(x) for v in self.vertices for x in v)>1e50 or max(abs(x) for v in self.transform for x in v)>1e50:raise ValueError("Geometry magnitude limit")
        return self

class GeometrySurface(Model):
    surface:Literal["sphere","torus","mobius"]="sphere"
    major:float=Field(default=2,gt=0,le=1e100)
    minor:float=Field(default=.7,gt=0,le=1e100)
    resolution:int=Field(default=120,ge=8,le=512)
    @model_validator(mode="after")
    def check(self):
        if self.surface!="sphere" and self.major<=self.minor:raise ValueError("Require major radius > minor radius > 0")
        return self
class Topology(Model):
    simplices:tuple[tuple[int,...],...]=Field(min_length=1,max_length=20000)
    @model_validator(mode="after")
    def check(self):
        if any(not 1<=len(s)<=3 or len(set(s))!=len(s) or any(v<0 or v>1000000 for v in s) for s in self.simplices):
            raise ValueError("Invalid simplex")
        return self
class Probability(Model):
    distribution:Literal["normal","uniform","exponential","binomial","poisson","monte_carlo"]="normal"
    a:Finite=0
    b:Finite=1
    sample_count:int=Field(default=1000,ge=2,le=100000)
    bins:int=Field(default=30,ge=2,le=200)
    histogram:Literal["density","count"]="density"
    @model_validator(mode="after")
    def check(self):
        if self.distribution in ("normal","uniform") and self.b<=0:raise ValueError("Scale must be positive")
        if self.distribution=="exponential" and self.b<=0:raise ValueError("Scale must be positive")
        if self.distribution=="binomial" and (not 0<=self.a<=10000 or self.a!=int(self.a) or not 0<=self.b<=1):
            raise ValueError("Binomial requires integer n and probability")
        if self.distribution=="poisson" and not 0<=self.a<=10000:raise ValueError("Invalid Poisson rate")
        return self

def calculus(s,cancel):
    m=s.typed_model(); env=s.env()
    fs=[compile_expression(e,("x",*env)) for e in m.expressions]
    def f(x):return fs[0].evaluate({"x":x,**env})-(fs[1].evaluate({"x":x,**env}) if len(fs)==2 else 0)
    x=grid(m.x_domain,m.samples);y=np.broadcast_to(f(x),x.shape).copy()
    a=m.point;h=m.h; left,right=m.x_domain
    v=float(f(a)); diagnostics=["Sampled trapezoid estimates; no certification of improper convergence."]
    deriv=None
    if left<=a-h and a+h<=right:
        dl=float((f(a)-f(a-h))/h);dr=float((f(a+h)-f(a))/h)
        if np.isfinite([dl,dr]).all() and abs(dl-dr)<=max(1e-3,1e-2*max(abs(dl),abs(dr))):deriv=(dl+dr)/2
    elif a==left and a+2*h<=right:
        d=float((-3*f(a)+4*f(a+h)-f(a+2*h))/(2*h))
        if math.isfinite(d):deriv=d;diagnostics.append("Right one-sided derivative at domain boundary.")
    elif a==right and a-2*h>=left:
        d=float((3*f(a)-4*f(a-h)+f(a-2*h))/(2*h))
        if math.isfinite(d):deriv=d;diagnostics.append("Left one-sided derivative at domain boundary.")
    else: diagnostics.append("Tangent needs a resolved neighborhood.")
    if deriv is None:diagnostics.append("No accepted derivative: nonsmooth, boundary or nonfinite evidence.")
    metrics={"derivative":deriv,"signed_integral":None,"area":None,"estimated_error":None}
    arrays={"x":x,"y":y}
    mid=np.broadcast_to(f((x[1:]+x[:-1])/2),(len(x)-1,))
    px,py,break_count=line_breaks(x,y,mid)
    suspect=bool(break_count)
    arrays["plot_x"]=px;arrays["plot_y"]=py
    if np.isfinite(y).all() and np.isfinite(mid).all() and not suspect:
        fine=float(np.trapezoid(y,x))
        coarse=float(np.trapezoid(y[::2],x[::2])) if len(x)%2 else float(np.trapezoid(np.r_[y[::2],y[-1]],np.r_[x[::2],x[-1]]))
        metrics.update(signed_integral=fine,area=float(np.trapezoid(abs(y),x)),estimated_error=abs(fine-coarse)/3)
    else:diagnostics.append("Undefined or suspected discontinuity: integral not accepted.")
    if deriv is not None and math.isfinite(v): arrays["tangent"]=v+deriv*(x-a)
    edges=np.linspace(left,right,m.rectangles+1);midpoints=(edges[1:]+edges[:-1])/2
    heights=np.broadcast_to(f(midpoints),midpoints.shape).copy()
    arrays.update(rect_x=midpoints,rect_y=heights)
    metrics["rectangle_width"]=float(edges[1]-edges[0])
    metrics["riemann_sum"]=float(np.sum(heights)*(edges[1]-edges[0])) if np.isfinite(heights).all() else None
    return SceneResult(s.kind,s.title,arrays,"two-sided finite differences and composite trapezoid",diagnostics,metrics)

def matrix(s,cancel):
    m=s.typed_model();v=np.asarray(m.vector);n=len(v)
    A=np.eye(n)+(np.asarray(m.matrix)-np.eye(n))*m.blend
    u,d,vt=np.linalg.svd(A);tol=float(d[0]*max(A.shape)*np.finfo(float).eps)
    rank=int((d>tol).sum());eig,vec=np.linalg.eig(A)
    cond=float(d[0]/d[-1]) if d[-1]>0 else None
    det=float(np.linalg.det(A))
    residual=float(np.linalg.norm(A@vec-vec*eig))
    solution=np.linalg.solve(A,v) if rank==n else None
    metrics={"determinant":det if math.isfinite(det) else None,"rank":rank,"rank_tolerance":tol,
        "condition":cond if cond is not None and math.isfinite(cond) else None,
        "eigen_residual":residual,"svd_residual":float(np.linalg.norm(A-(u*d)@vt)),
        "unique_solve":solution.tolist() if solution is not None else None,
        "solve_residual":float(np.linalg.norm(A@solution-v)) if solution is not None else None,
        "inverse":np.linalg.inv(A).tolist() if rank==n else None}
    return SceneResult(s.kind,s.title,{"matrix":A,"vector":v,"transformed":A@v,"eigenvalues":eig,"eigenvectors":vec,
        "u":u,"singular_values":d,"vt":vt},"LAPACK eig/SVD; column vectors",
        ["Complex eigenvectors are not drawn as real directions.","Rank is tolerance-dependent."],metrics)

def field(s,cancel):
    m=s.typed_model();x,y=np.meshgrid(grid(m.x_domain,m.resolution),grid(m.y_domain,m.resolution))
    p,q=evaluate(s,m.expressions,{"x":x,"y":y,**s.env()},x.shape)
    dy=y[1,0]-y[0,0];dx=x[0,1]-x[0,0]
    div=np.gradient(p,dx,axis=1)+np.gradient(q,dy,axis=0)
    curl=np.gradient(q,dx,axis=1)-np.gradient(p,dy,axis=0)
    mag=np.hypot(p,q)
    from scipy.interpolate import RegularGridInterpolator
    interp=RegularGridInterpolator((y[:,0],x[0]),np.stack([p,q],axis=-1),bounds_error=False,fill_value=np.nan)
    seeds=np.array([(xx,yy) for xx in np.linspace(*m.x_domain,7)[1:-1] for yy in np.linspace(*m.y_domain,7)[1:-1]])
    ds=min(dx,dy)*.4;paths=[]
    for seed in seeds:
        if cancel():raise InterruptedError("Cancelled")
        halves=[]
        for direction in (-1,1):
            points=[seed.copy()]
            def direction_at(pos):
                vec=interp(pos[::-1][None,:])[0];norm=np.linalg.norm(vec)
                return vec/norm if np.isfinite(norm) and norm>1e-14 else None
            for _ in range(300):
                v=direction_at(points[-1])
                if v is None:break
                w=direction_at(points[-1]+direction*ds*v/2)
                if w is None:break
                nxt=points[-1]+direction*ds*w
                if not(m.x_domain[0]<=nxt[0]<=m.x_domain[1] and m.y_domain[0]<=nxt[1]<=m.y_domain[1]):break
                points.append(nxt)
                if len(points)>20 and np.linalg.norm(nxt-seed)<ds:break
            halves.append(points)
        path=np.array(halves[0][::-1]+halves[1][1:]);padded=np.full((601,2),np.nan);padded[:len(path)]=path;paths.append(padded)
    return SceneResult(s.kind,s.title,{"x":x,"y":y,"p":p,"q":q,"magnitude":mag,"divergence":div,"curl":curl,"streamlines":np.stack(paths)},
        "uniform grid; finite differences; bounded bilinear midpoint streamline integration",["Streamlines are frozen-field approximations, not time trajectories; bounded length."],{"normalize":m.normalize})

def ode(s,cancel):
    m=s.typed_model();n=len(m.expressions); env=s.env(); names=("t","x","y","z")[:n+1]
    fs=[compile_expression(e,(*names,*env)) for e in m.expressions]
    calls=0
    def rhs(t,y):
        nonlocal calls
        calls+=1
        if cancel():raise InterruptedError("Cancelled")
        if calls>1000000:raise ValueError("RHS budget exceeded")
        vals=np.array([f.evaluate(dict(zip(names,[t,*y]))|env).item() for f in fs])
        if not np.isfinite(vals).all():raise ValueError("Nonfinite derivative")
        return vals
    t=grid(m.t_domain,m.steps+1);paths=[];diagnostics=[]
    for initial in m.initial:
        if m.method=="rk45":
            sol=integrate.solve_ivp(rhs,m.t_domain,initial,t_eval=t,rtol=m.rtol,atol=m.atol,max_step=(t[-1]-t[0])/m.steps)
            path=np.full((len(t),n),np.nan);path[:len(sol.t)]=sol.y.T
            if not sol.success:diagnostics.append("Partial solution: "+sol.message)
        else:
            path=np.full((len(t),n),np.nan);path[0]=initial
            for j in range(len(t)-1):
                h=t[j+1]-t[j];y=path[j];a=rhs(t[j],y);b=rhs(t[j]+h/2,y+h*a/2)
                c=rhs(t[j]+h/2,y+h*b/2);d=rhs(t[j+1],y+h*c)
                path[j+1]=y+h*(a+2*b+2*c+d)/6
                if not np.isfinite(path[j+1]).all():raise ValueError("Nonfinite trajectory")
        paths.append(path)
    values=np.stack(paths);arrays={"t":t,"paths":values}
    if n==3 and m.view_mode=="phase":arrays["z"]=values[0,:,2]
    return SceneResult(s.kind,s.title,arrays,m.method,diagnostics+["Chaotic trajectories are tolerance-sensitive."],
        {"rhs_calls":calls,"view_mode":m.view_mode,"final_state":[float(v) if np.isfinite(v) else None for v in values[0,-1]],"status":"partial" if diagnostics else "success"})

def pixel_axis(domain,n):
    lo,hi=domain;return lo+(np.arange(n)+.5)*(hi-lo)/n

def fractal(s,cancel):
    m=s.typed_model();xs=pixel_axis(m.x_domain,m.width);ys=pixel_axis(m.y_domain,m.height)
    counts=np.full((m.height,m.width),m.iterations,dtype=np.int32);escaped=np.zeros_like(counts,dtype=bool)
    radius=2 if s.kind=="mandelbrot" else max(2,abs(complex(*m.c))+1)
    for start in range(0,m.height,64):
        if cancel():raise InterruptedError("Cancelled")
        stop=min(start+64,m.height);pixels=xs[None,:]+1j*ys[start:stop,None]
        z=np.zeros_like(pixels) if s.kind=="mandelbrot" else pixels.copy()
        c=pixels if s.kind=="mandelbrot" else complex(*m.c)
        active=np.ones(z.shape,bool);cc=counts[start:stop];ee=escaped[start:stop]
        for step in range(1,m.iterations+1):
            if step%16==0 and cancel():raise InterruptedError("Cancelled")
            if not active.any():break
            with np.errstate(over="ignore",invalid="ignore"):
                z[active]=z[active]**2+(c[active] if np.ndim(c) else c)
                hit=active&(np.abs(z)>radius)
            cc[hit]=step;ee[hit]=True;active[hit]=False
    return SceneResult(s.kind,s.title,{"x":xs,"y":ys,"counts":counts,"escaped":escaped},"tiled complex128 escape time, first update=1",
        ["Unescaped within iteration cap does not prove membership."],{"radius":radius,"escaped_fraction":float(escaped.mean()),"mean_iterations":float(counts.mean()),"extent":[*m.x_domain,*m.y_domain]})

def complex_field(s,cancel):
    m=s.typed_model();x=pixel_axis(m.x_domain,m.resolution);y=pixel_axis(m.y_domain,m.resolution)
    z=x[None,:]+1j*y[:,None];v=evaluate(s,m.expressions,{"z":z,**s.env()},z.shape,True)[0]
    return SceneResult(s.kind,s.title,{"x":x,"y":y,"value":v,"phase":np.angle(v),"magnitude":np.abs(v)},
        "principal complex branches; pixel centers",["Zeros black, nonfinite white; hue encodes phase."],{"extent":[*m.x_domain,*m.y_domain]})

def geometry(s,cancel):
    m=s.typed_model();base=np.asarray(m.vertices);A=np.asarray(m.transform);p=base@A.T
    if m.primitive=="point":return SceneResult(s.kind,s.title,{"vertices":p},"column-vector transformation",[],{"primitive":"point"})
    if m.primitive=="segment":return SceneResult(s.kind,s.title,{"vertices":p},"Euclidean distance",[],{"primitive":"segment","distance":float(np.linalg.norm(p[1]-p[0]))})
    if m.primitive=="circle":
        t=np.linspace(0,2*np.pi,500);curve=(base[0]+m.radius*np.column_stack([np.cos(t),np.sin(t)]))@A.T
        return SceneResult(s.kind,s.title,{"vertices":curve},"sampled circle and linear transform",[],{"primitive":"circle","source_radius":m.radius,"area":float(abs(np.linalg.det(A))*np.pi*m.radius**2)})
    q=np.roll(p,-1,axis=0)
    def orient(a,b,c):return float((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    def on(a,b,c):return orient(a,b,c)==0 and np.all(c>=np.minimum(a,b)) and np.all(c<=np.maximum(a,b))
    crossing=False
    for i in range(len(p)):
        for j in range(i+1,len(p)):
            if j in (i+1,) or (i==0 and j==len(p)-1):continue
            a,b,c,d=p[i],q[i],p[j],q[j]
            if (orient(a,b,c)*orient(a,b,d)<0 and orient(c,d,a)*orient(c,d,b)<0) or any((on(a,b,c),on(a,b,d),on(c,d,a),on(c,d,b))):crossing=True
    lengths=np.linalg.norm(q-p,axis=1)
    signed=float(np.sum(p[:,0]*q[:,1]-p[:,1]*q[:,0])/2)
    angles=[]
    for i,b in enumerate(p):
        u=p[i-1]-b;v=q[i]-b;den=np.linalg.norm(u)*np.linalg.norm(v)
        angles.append(float(np.arccos(np.clip(np.dot(u,v)/den,-1,1))) if den>0 and np.isfinite(den) else None)
    return SceneResult(s.kind,s.title,{"vertices":p,"edge_lengths":lengths},"shoelace and segment intersection",
        ["Self-intersection or degenerate edge: ordinary polygon area undefined."] if crossing or np.any(lengths==0) else [],
        {"primitive":"polygon","signed_winding_area":signed,"area":None if crossing or np.any(lengths==0) else abs(signed),"perimeter":float(lengths.sum()),"unsigned_vertex_angles_rad":angles})

def geometry_surface(s,cancel):
    m=s.typed_model();R,r=m.major,m.minor
    u,v=np.meshgrid(np.linspace(0,2*np.pi,m.resolution),
        np.linspace(*((0,np.pi) if m.surface=="sphere" else (0,2*np.pi) if m.surface=="torus" else (-r,r)),m.resolution))
    if m.surface=="sphere":
        x=R*np.sin(v)*np.cos(u);y=R*np.sin(v)*np.sin(u);z=R*np.cos(v);seam="Azimuth periodic; polar endpoints collapse to poles."
    elif m.surface=="torus":
        x=(R+r*np.cos(v))*np.cos(u);y=(R+r*np.cos(v))*np.sin(u);z=r*np.sin(v);seam="Both coordinate directions periodic."
    else:
        x=(R+v*np.cos(u/2))*np.cos(u);y=(R+v*np.cos(u/2))*np.sin(u);z=v*np.sin(u/2);seam="(0,v) identifies with (2π,-v)."
    return SceneResult(s.kind,s.title,{"x":x,"y":y,"z":z},"analytic parametric surface on uniform grid",
        [seam,"A visual mesh is not a topological proof."],{"surface":m.surface})

def topology(s,cancel):
    from itertools import combinations
    vertices=set();edges=set();faces=set()
    for simplex in s.typed_model().simplices:
        v=tuple(sorted(simplex));vertices.update(v);edges.update(combinations(v,2))
        if len(v)==3:faces.add(v)
    labels=sorted(vertices);idx={v:i for i,v in enumerate(labels)};parent=list(range(len(labels)))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for a,b in edges:parent[root(idx[a])]=root(idx[b])
    return SceneResult(s.kind,s.title,{"vertices":np.array(labels),"edges":np.array(sorted(edges),dtype=int).reshape(-1,2),
        "faces":np.array(sorted(faces),dtype=int).reshape(-1,3)},"canonical simplicial closure",
        ["Abstract incidence diagram; Euler characteristic alone does not determine orientability or Betti numbers."],
        {"V":len(vertices),"E":len(edges),"F":len(faces),"chi":len(vertices)-len(edges)+len(faces),"components":len({root(i) for i in range(len(labels))})})

def probability(s,cancel):
    m=s.typed_model();rng=np.random.Generator(np.random.PCG64(s.seed))
    if m.distribution=="monte_carlo":
        xy=rng.random((m.sample_count,2));inside=(xy**2).sum(axis=1)<=1;p=float(inside.mean());n=len(xy)
        z=1.959963984540054;center=(p+z*z/(2*n))/(1+z*z/n);delta=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
        return SceneResult(s.kind,s.title,{"points":xy,"inside":inside},"PCG64 quarter-circle Monte Carlo / Wilson interval",[],
          {"estimate":4*p,"standard_error":4*math.sqrt(p*(1-p)/n),"interval95":[4*(center-delta),4*(center+delta)]})
    name=m.distribution
    dist={"normal":lambda:stats.norm(loc=m.a,scale=m.b),"uniform":lambda:stats.uniform(loc=m.a,scale=m.b),
      "exponential":lambda:stats.expon(loc=m.a,scale=m.b),"binomial":lambda:stats.binom(int(m.a),m.b),
      "poisson":lambda:stats.poisson(m.a)}[name]()
    discrete=name in ("binomial","poisson");lo,hi=dist.ppf([.0001,.9999])
    if discrete:x=np.arange(max(0,int(lo)),int(hi)+1);density=dist.pmf(x)
    else:x=np.linspace(lo,hi,600);density=dist.pdf(x)
    sample=dist.rvs(size=m.sample_count,random_state=rng)
    hist,edges=np.histogram(sample,bins=m.bins,density=m.histogram=="density")
    return SceneResult(s.kind,s.title,{"x":x,"density":density,"cdf":dist.cdf(x),"sample":sample,
        "quantiles":dist.ppf([.025,.25,.5,.75,.975]),"histogram":hist,"bin_edges":edges},"SciPy distributions and PCG64",
        ["Plot shows central quantile range, not all tails."],{"discrete":discrete,"mean":float(dist.mean()),"variance":float(dist.var()),
        "sample_mean":float(np.mean(sample)),"sample_variance":float(np.var(sample,ddof=1)),"bins":m.bins,"histogram_mode":m.histogram})

REGISTRY.update({
 "calculus":(Calculus,("x",),None),"matrix":(Matrix,(),None),"field":(Field2D,("x","y"),2),
 "ode":(Ode,("t","x","y","z"),None),"mandelbrot":(Fractal,(),None),"julia":(Fractal,(),None),
 "complex":(ComplexField,("z",),1),"geometry":(Geometry,(),None),"geometry_surface":(GeometrySurface,(),None),"topology":(Topology,(),None),"probability":(Probability,(),None)})
HANDLERS={"calculus":calculus,"matrix":matrix,"field":field,"ode":ode,"mandelbrot":fractal,"julia":fractal,
"complex":complex_field,"geometry":geometry,"geometry_surface":geometry_surface,"topology":topology,"probability":probability}
