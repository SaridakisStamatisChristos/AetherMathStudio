import math
import numpy as np
import pytest
from aethermathstudio.core import compute_scene
from aethermathstudio.schema import validate_scene
def run(kind,model):
    return compute_scene(validate_scene({"id":"test","kind":kind,"title":kind,"model":model}))
def test_triangle():
    r=run("construction",{"vertices":[[0,0],[4,0],[0,3]]})
    np.testing.assert_allclose(r.arrays["circumcenter"],[2,1.5])
    np.testing.assert_allclose(r.arrays["incenter"],[1,1])
    assert r.metrics["inradius"]==pytest.approx(1)
    with pytest.raises(ValueError):run("construction",{"vertices":[[0,0],[1,1],[2,2]]})
def test_curvature():
    r=run("curvature",{"expressions":["2*cos(t)","2*sin(t)"]})
    np.testing.assert_allclose(r.arrays["curvature"][2:-2],.5,atol=1e-8)
def test_homology():
    from aethermathstudio.topology_lab import boundaries,gf2_rank
    fixtures=[([[0]],[1,0,0]),([[0,1],[1,2],[0,2]],[1,1,0]),([[0,1,2]],[1,0,0]),([[0,1,2],[0,1,3],[0,2,3],[1,2,3]],[1,0,1])]
    faces=[]
    for i in range(4):
        for j in range(4):
            a=i*4+j;b=((i+1)%4)*4+j;c=i*4+(j+1)%4;d=((i+1)%4)*4+(j+1)%4
            faces.extend([[a,b,d],[a,c,d]])
    fixtures.append((faces,[1,2,1]))
    for simplices,b in fixtures:
        r=run("homology",{"simplices":simplices});assert r.metrics["betti"]==b
        V,E,F,d1,d2=boundaries(simplices)
        for cols in (d1,d2):
            # Independent exhaustive span for small matrices only.
            if len(cols)<=12:
                span={0}
                for c in cols:span|={v^c for v in span}
                assert len(span)==2**gf2_rank(cols)
def test_seam():
    for k in ("sphere","torus","mobius"):
        r=run("seam",{"surface":k});assert r.metrics["seam_max"]<1e-12
def test_heat():
    r=run("heat",{"expressions":["sin(pi*x)"],"resolution":41,"steps":400,"duration":.1})
    exact=np.exp(-math.pi**2*.1)*np.sin(math.pi*r.arrays["x"])
    np.testing.assert_allclose(r.arrays["slice"],exact,atol=4e-4)
    with pytest.raises(ValueError):run("heat",{"expressions":["sin(pi*x)"],"steps":2})
def test_wave():
    r=run("wave",{"expressions":["sin(pi*x)","0"],"resolution":41,"steps":200,"duration":.5})
    np.testing.assert_allclose(r.arrays["slice"],0,atol=5e-4)
    with pytest.raises(ValueError):run("wave",{"expressions":["sin(pi*x)"],"steps":2,"duration":1})
def test_poisson():
    errors=[]
    for n in (21,41):
        r=run("poisson",{"expressions":["2*pi^2*sin(pi*x)*sin(pi*y)","sin(pi*x)*sin(pi*y)"],"resolution":n})
        assert r.metrics["residual_inf"]<1e-9;errors.append(r.metrics["error_inf"])
    assert 3.9<errors[0]/errors[1]<4.1
