"""Mandatory evidence lane when testing optional scientific/compiled features."""
import json,platform,time,statistics
from pathlib import Path
import numpy as np
from aethermathstudio.acceleration import history,capabilities
from aethermathstudio.core import compute_scene,canonical
from aethermathstudio.gallery import presets
from aethermathstudio.render import render_scene
from aethermathstudio.schema import RenderSpec
from aethermathstudio.discrete import life_step
import numba,ripser
out=Path("evidence");out.mkdir(exist_ok=True)
p=next(s for s in presets() if s.id=="persistence-square");r=compute_scene(p)
h=r.arrays["H1"];assert h.shape==(1,2);np.testing.assert_allclose(h[0],[1,np.sqrt(2)],atol=1e-6)
(out/"persistence.png").write_bytes(render_scene(r,p.view,RenderSpec(width=1000,height=620)))
rng=np.random.default_rng(42);records=[]
for boundary in ("dead","torus"):
    for shape in ((3,3),(7,13),(128,128)):
        a=rng.integers(0,2,shape,dtype=np.uint8)
        expected,_,_=history(a,20,(3,6),(2,3),boundary,"cpu",lambda:False)
        actual,used,errors=history(a,20,(3,6),(2,3),boundary,"native",lambda:False)
        assert used=="native",errors
        np.testing.assert_equal(actual,expected)
        gpu,used_gpu,errors_gpu=history(a,20,(3,6),(2,3),boundary,"gpu",lambda:False)
        np.testing.assert_equal(gpu,expected)
        records.append({"shape":shape,"boundary":boundary,"gpu_actual":used_gpu,"gpu_diagnostics":errors_gpu})
a=rng.integers(0,2,(192,192),dtype=np.uint8);timings={}
for backend in ("cpu","native"):
    history(a,50,(3,),(2,3),"torus",backend,lambda:False)
    times=[]
    for i in range(5):
        t=time.perf_counter();r,used,err=history(a,50,(3,),(2,3),"torus",backend,lambda:False);times.append(time.perf_counter()-t)
        assert used==backend,err
    timings[backend]={"seconds":times,"median_seconds":statistics.median(times)}
(out/"optional-research.json").write_bytes(canonical({"parity":records,"capabilities":capabilities(),"benchmarks":timings,"platform":platform.platform(),"python":platform.python_version(),"numpy":np.__version__,"numba":numba.__version__,"ripser":ripser.__version__}))
