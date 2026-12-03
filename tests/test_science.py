import numpy as np
import pytest
from aethermathstudio.core import compute_scene
from aethermathstudio.schema import validate_scene
from aethermathstudio.render import render_scene

def run(kind,model,**kwargs):
    s=validate_scene(dict(id="test",kind=kind,title=kind,model=model,**kwargs))
    return compute_scene(s)
def test_calculus():
    r=run("calculus",{"expressions":["x^2"],"x_domain":[-1,1],"point":.5})
    assert r.metrics["derivative"]==pytest.approx(1,abs=1e-8)
    assert r.metrics["signed_integral"]==pytest.approx(2/3,abs=2e-6)
    assert run("calculus",{"expressions":["abs(x)"]}).metrics["derivative"] is None
def test_matrix():
    r=run("matrix",{"matrix":[[0,-1],[1,0]],"vector":[1,2]})
    np.testing.assert_equal(r.arrays["transformed"],[-2,1])
    assert r.metrics["determinant"]==pytest.approx(1)
    assert r.metrics["eigen_residual"]<1e-12
    assert r.metrics["svd_residual"]<1e-12
    assert run("matrix",{"matrix":[[1,1],[1,1]],"vector":[1,2]}).metrics["unique_solve"] is None
def test_field():
    r=run("field",{"expressions":["-y","x"]})
    np.testing.assert_allclose(r.arrays["curl"],2,atol=1e-13)
    np.testing.assert_allclose(r.arrays["divergence"],0,atol=1e-13)
def test_ode():
    errors=[]
    for steps in (10,20):
        r=run("ode",{"expressions":["-x"],"initial":[[1]],"t_domain":[0,1],"steps":steps})
        errors.append(abs(r.metrics["final_state"][0]-np.exp(-1)))
    assert 15<errors[0]/errors[1]<18
    r=run("ode",{"expressions":["-x"],"initial":[[1]],"t_domain":[0,1],"steps":20,"method":"rk45"})
    assert r.metrics["final_state"][0]==pytest.approx(np.exp(-1),abs=1e-8)
def test_fractal_scalar():
    r=run("mandelbrot",{"width":17,"height":13,"iterations":30})
    for j,y in enumerate(r.arrays["y"]):
        for i,x in enumerate(r.arrays["x"]):
            z=0j;c=complex(x,y);escaped=False
            for k in range(1,31):
                z=z*z+c
                if abs(z)>2:escaped=True;break
            assert bool(r.arrays["escaped"][j,i])==escaped
            assert r.arrays["counts"][j,i]==k
def test_complex():
    r=run("complex",{"expressions":["conj(z)"],"resolution":10})
    np.testing.assert_allclose(r.arrays["value"],r.arrays["x"][None,:]-1j*r.arrays["y"][:,None])
def test_geometry():
    r=run("geometry",{"vertices":[[0,0],[1,0],[1,1],[0,1]]})
    assert r.metrics["area"]==1
    assert run("geometry",{"vertices":[[0,0],[1,1],[0,1],[1,0]]}).metrics["area"] is None
def test_topology():
    r=run("topology",{"simplices":[[0,1,2],[0,1,3],[0,2,3],[1,2,3]]})
    assert r.metrics["chi"]==2
    faces=[]
    for i in range(4):
        for j in range(4):
            a=i*4+j;b=((i+1)%4)*4+j;c=i*4+(j+1)%4;d=((i+1)%4)*4+(j+1)%4
            faces.extend([[a,b,d],[a,c,d]])
    assert run("topology",{"simplices":faces}).metrics["chi"]==0
def test_probability():
    a=run("probability",{"distribution":"normal"});b=run("probability",{"distribution":"normal"})
    np.testing.assert_equal(a.arrays["sample"],b.arrays["sample"])
    assert np.trapezoid(a.arrays["density"],a.arrays["x"])==pytest.approx(.9998,abs=1e-5)
    p=run("probability",{"distribution":"monte_carlo","sample_count":10000})
    assert abs(p.metrics["estimate"]-np.pi)<.1
