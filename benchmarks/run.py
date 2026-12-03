"""Raw repeat timings; runner evidence, not desktop promises."""
import json,os,platform,statistics,time
from pathlib import Path
import numpy as np
from aethermathstudio.gallery import presets
from aethermathstudio.core import compute_scene
from aethermathstudio.schema import validate_scene,RenderSpec
from aethermathstudio.render import render_scene
scenes={s.id:s for s in presets()}
def scene(name,**model):
    raw=scenes[name].model_dump(mode="json");raw["model"].update(model);return validate_scene(raw)
workloads=[("curve_2000_compute_preview",scene("harmonics",samples=2000),True,1000,620),
 ("surface_150_compute_preview",scene("gaussian",resolution=150),True,1000,620),
 ("mandelbrot_512_200_compute",scenes["mandelbrot"],False,0,0),
 ("rk4_5000_compute",scene("oscillator",steps=5000,initial=[[1,0]]),False,0,0),
 ("1080p_static_compute_render",scenes["harmonics"],True,1920,1080)]
rows=[]
for name,s,render,w,h in workloads:
    def run():
        r=compute_scene(s)
        if render:render_scene(r,s.view,RenderSpec(width=w,height=h))
    t=time.perf_counter();run();cold=time.perf_counter()-t
    times=[]
    for _ in range(5):
        t=time.perf_counter();run();times.append(time.perf_counter()-t)
    rows.append({"name":name,"scene":s.model_dump(mode="json"),"render":[w,h] if render else None,"first_call_seconds":cold,
        "warm_seconds":times,"median_seconds":statistics.median(times),"min_seconds":min(times),"max_seconds":max(times)})
import importlib.metadata as md
meta={"platform":platform.platform(),"python":platform.python_version(),"machine":platform.machine(),"processor":platform.processor(),"logical_cpus":os.cpu_count(),
    "thread_settings":{k:os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS")},
    "deps":{k:md.version(k) for k in ("numpy","scipy","matplotlib","sympy")}}
try:
    import resource
    meta["peak_rss_native_units"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    meta["peak_rss_units"]="KiB on Linux"
    meta["memory_bytes"]=os.sysconf("SC_PHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")
except (ImportError,ValueError,AttributeError):pass
Path("evidence").mkdir(exist_ok=True);Path("evidence/benchmark.json").write_text(json.dumps({"environment":meta,"workloads":rows},indent=2),encoding="utf-8")
