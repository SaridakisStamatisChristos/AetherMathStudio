"""Optional compiled and GPU CA kernels; deterministic CPU reference fallback."""
import numpy as np
from functools import lru_cache

def _native_step(a,birth,survival,torus):
    h,w=a.shape;out=np.empty_like(a)
    for y in range(h):
        for x in range(w):
            count=0
            for dy in range(-1,2):
                for dx in range(-1,2):
                    if dy==0 and dx==0:continue
                    yy,xx=y+dy,x+dx
                    if torus:count+=a[yy%h,xx%w]
                    elif 0<=yy<h and 0<=xx<w:count+=a[yy,xx]
            out[y,x]=survival[count] if a[y,x] else birth[count]
    return out

@lru_cache(maxsize=1)
def native_kernel():
    from numba import njit
    return njit(cache=True)(_native_step)

def gpu_module():
    import cupy as cp
    if cp.cuda.runtime.getDeviceCount()<1:raise RuntimeError("No compatible CUDA device")
    # Allocation and synchronization are part of the actual capability probe.
    a=cp.asarray([1,2],dtype=cp.uint8)
    if int(a.sum().get())!=3:raise RuntimeError("CUDA arithmetic probe failed")
    return cp

def capabilities():
    import importlib.util
    result={"cpu":{"available":True},"native":{"installed":importlib.util.find_spec("numba") is not None},"gpu":{"available":False}}
    try:
        cp=gpu_module()
        result["gpu"]={"available":True,"devices":int(cp.cuda.runtime.getDeviceCount()),"version":cp.__version__}
    except Exception as e:result["gpu"]["reason"]=str(e)[:200]
    return result

def _rule(values):
    b=np.zeros(9,np.uint8);b[list(values)]=1;return b

def history(initial,steps,birth,survival,boundary,requested,cancel):
    from .discrete import life_step
    if cancel():raise InterruptedError("Cancelled")
    bm,sm=_rule(birth),_rule(survival);errors=[]
    candidates=["gpu","native","cpu"] if requested=="auto" else [requested,"cpu"] if requested!="cpu" else ["cpu"]
    for backend in candidates:
        try:
            a=np.array(initial,dtype=np.uint8,copy=True)
            out=np.empty((steps+1,*a.shape),np.uint8);out[0]=a
            if backend=="native":
                kernel=native_kernel()
                for i in range(steps):
                    if cancel():raise InterruptedError("Cancelled")
                    a=kernel(a,bm,sm,boundary=="torus");out[i+1]=a
            elif backend=="gpu":
                cp=gpu_module();d=cp.asarray(a);B,S=cp.asarray(bm),cp.asarray(sm);h,w=a.shape
                for i in range(steps):
                    if cancel():raise InterruptedError("Cancelled")
                    n=cp.zeros_like(d)
                    if boundary=="torus":
                        for dy in (-1,0,1):
                            for dx in (-1,0,1):
                                if dy or dx:n+=cp.roll(d,(dy,dx),(0,1))
                    else:
                        p=cp.pad(d,1)
                        for dy in (-1,0,1):
                            for dx in (-1,0,1):
                                if dy or dx:n+=p[1+dy:1+dy+h,1+dx:1+dx+w]
                    d=cp.where(d,S[n],B[n]).astype(cp.uint8)
                    out[i+1]=cp.asnumpy(d)
            else:
                for i in range(steps):
                    if cancel():raise InterruptedError("Cancelled")
                    out[i+1]=life_step(out[i],birth,survival,boundary)
            return out,backend,errors
        except InterruptedError:raise
        except Exception as e:
            if backend=="cpu":raise
            errors.append(f"{backend} unavailable or failed: {str(e)[:200]}; restarted from original state.")
    raise RuntimeError("No CA backend available")
