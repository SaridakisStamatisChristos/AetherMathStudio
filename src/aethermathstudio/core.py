"""Pure numerical results, independent of plotting and HTTP."""
from dataclasses import dataclass,field
import hashlib,json,platform,time
import numpy as np
from . import __version__
from .schema import validate_scene
from .expression import compile_expression

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()

@dataclass
class SceneResult:
    kind: str
    title: str
    arrays: dict[str,np.ndarray]
    method: str
    diagnostics: list[str]=field(default_factory=list)
    metrics: dict=field(default_factory=dict)
    manifest: dict=field(default_factory=dict)
    children:tuple=field(default_factory=tuple)

def semantic_digest(arrays):
    h=hashlib.sha256()
    for name,a in sorted(arrays.items()):
        a=np.asarray(a)
        if a.dtype.kind not in "biufc": raise ValueError("Non-numeric result")
        a=np.array(a,dtype=a.dtype.newbyteorder("<"),order="C",copy=True)
        mask=np.isfinite(a)
        a[~mask]=0
        a[a==0]=0
        h.update(canonical([name,a.dtype.str,list(a.shape)]))
        h.update(mask.tobytes());h.update(a.tobytes())
    return h.hexdigest()

def evaluate(spec, expressions, env, shape, complex_mode=False):
    variables=tuple(env)
    return [compile_expression(e,variables,complex_mode).evaluate(env,shape) for e in expressions]

def grid(domain,n):
    x=np.linspace(*domain,n)
    if not np.all(np.diff(x)>0):raise ValueError("Grid cannot resolve distinct floating-point coordinates")
    return x

def line_breaks(x,y,mid):
    # Detect unresolved poles using midpoint disagreement, not a proof of continuity.
    y=np.array(y,copy=True)
    with np.errstate(all="ignore"):
        scale=np.maximum(1,np.maximum(np.abs(y[:-1]),np.abs(y[1:])))
        bad=(~np.isfinite(mid)) | (np.abs(mid-(y[:-1]+y[1:])/2)>2*scale)
        bad |= (y[:-1]*y[1:]<0)&(np.minimum(np.abs(y[:-1]),np.abs(y[1:]))>20)&(
            np.abs(y[1:]-y[:-1])>20)
    # Insert NaN between samples, retaining both actual endpoints.
    outx=np.empty(2*len(x)-1);outy=np.empty_like(outx)
    outx[::2]=x;outy[::2]=y;outx[1::2]=(x[:-1]+x[1:])/2
    outy[1::2]=np.where(bad,np.nan,mid)
    return outx,outy,int(bad.sum())

def _plots(s,cancel):
    m=s.typed_model(); env=s.env(); a={}; d=[]
    if s.kind=="function_2d":
        x=grid(m.x_domain,m.samples)
        for j,e in enumerate(m.expressions):
            f=compile_expression(e,("x",*env))
            y=f.evaluate({"x":x,**env},x.shape)
            mid=f.evaluate({"x":(x[:-1]+x[1:])/2,**env},(len(x)-1,))
            xx,yy,n=line_breaks(x,y,mid)
            a["x"]=xx;a[f"y{j}"]=yy
            if n:d.append(f"{n} suspected discontinuity segments broken in curve {j+1}")
        d.append("Finite midpoint sampling cannot certify continuity or resolve all high frequencies.")
        return SceneResult(s.kind,s.title,a,"uniform endpoints + midpoint pole heuristic",d)
    if s.kind in {"parametric_2d","parametric_3d","polar"}:
        t=grid(m.t_domain,m.samples)
        vs=evaluate(s,m.expressions,{"t":t,**env},t.shape)
        if s.kind=="polar": vs=[vs[0]*np.cos(t),vs[0]*np.sin(t)]
        a={"t":t,**dict(zip("xyz",vs))}
        return SceneResult(s.kind,s.title,a,"uniform parameter sampling",["Finite samples may miss discontinuities."])
    x,y=np.meshgrid(grid(m.x_domain,m.resolution),grid(m.y_domain,m.resolution),indexing="xy")
    if s.kind=="parametric_surface":
        vs=evaluate(s,m.expressions,{"u":x,"v":y,**env},x.shape)
        a=dict(zip("xyz",vs))
    else:
        z=evaluate(s,m.expressions,{"x":x,"y":y,**env},x.shape)[0]
        a={"x":x,"y":y,"z":z}
    return SceneResult(s.kind,s.title,a,"uniform xy grid",["Finite grid; masked cells and unresolved features are not topology certificates."],{"level":m.level})

HANDLERS={}
def compute_scene(spec,*,cancel=lambda:False):
    if not hasattr(spec,"typed_model"): spec=validate_scene(spec)
    # Revalidate nested mutable JSON and avoid relying on stale validation.
    spec=validate_scene(spec.model_dump(mode="json"))
    if cancel(): raise InterruptedError("Cancelled")
    start=time.perf_counter()
    from .science import HANDLERS as science_handlers
    from .advanced import HANDLERS as advanced_handlers
    from .topology_lab import HANDLERS as topology_handlers
    from .pde import HANDLERS as pde_handlers
    from .discrete import HANDLERS as discrete_handlers
    from .authoring import HANDLERS as authoring_handlers
    from .extensions import HANDLERS as extension_handlers
    handler=(science_handlers|advanced_handlers|topology_handlers|pde_handlers|discrete_handlers|authoring_handlers|extension_handlers).get(spec.kind,_plots)
    r=handler(spec,cancel)
    if cancel(): raise InterruptedError("Cancelled")
    invalid=sum(int((~np.isfinite(a)).sum()) for a in r.arrays.values())
    if invalid:r.diagnostics.append(f"{invalid} nonfinite array entries; exported as masks/nulls.")
    def clean_metrics(value):
        if isinstance(value,dict):return {k:clean_metrics(v) for k,v in value.items()}
        if isinstance(value,(list,tuple)):return [clean_metrics(v) for v in value]
        if isinstance(value,(float,np.floating)) and not np.isfinite(value):
            if "Nonfinite metric encoded as undefined." not in r.diagnostics:r.diagnostics.append("Nonfinite metric encoded as undefined.")
            return None
        return value
    r.metrics=clean_metrics(r.metrics)
    import scipy,sympy
    r.manifest={"manifest_version":1,"scene_sha256":digest(spec.model_dump(mode="json")),
       "data_sha256":semantic_digest(r.arrays),"engine_version":__version__,"kind":spec.kind,
       "method":r.method,"expressions":list(getattr(spec.typed_model(),"expressions",())),"seed":spec.seed,"rng":"PCG64" if spec.kind=="probability" else None,"environment":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"sympy":sympy.__version__,"platform":platform.platform()},
       "elapsed_seconds":time.perf_counter()-start,
       "arrays":{k:{"shape":list(a.shape),"dtype":str(a.dtype)} for k,a in r.arrays.items()}}
    return r
