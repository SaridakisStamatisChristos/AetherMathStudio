"""Independently derived oracles and rejection tests."""
import json,math
from pathlib import Path
import numpy as np
import pytest
from aethermathstudio.expression import compile_expression
from aethermathstudio.schema import validate_scene
from aethermathstudio.core import compute_scene,semantic_digest
from aethermathstudio.projects import ProjectStore,read_json
from aethermathstudio.science import pixel_axis
from aethermathstudio.workflows import Timeline,changed,Sweep,sweep,export
from aethermathstudio.gallery import presets
def make(kind,model):
    return validate_scene({"id":"check","title":"Check","kind":kind,"model":model})
@pytest.mark.parametrize("expr",["0x12","1_000","1j","x # comment","\u212a","2**"*50+"2","x or 1","sin(*x)"])
def test_lexical_and_depth(expr):
    with pytest.raises(ValueError):compile_expression(expr)
def test_precision_exhaustion():
    s=make("function_2d",{"expressions":["x"],"x_domain":[1.0,math.nextafter(1.,2.)],"samples":100})
    with pytest.raises(ValueError):compute_scene(s)
@pytest.mark.parametrize("expr,pole,domain",[("1/x",0,[-1,1]),("tan(x)",math.pi/2,[1,2]),("1/(x^2-1)",1,[.5,1.5])])
def test_no_bridge(expr,pole,domain):
    r=compute_scene(make("function_2d",{"expressions":[expr],"x_domain":domain,"samples":100}))
    x,y=r.arrays["x"],r.arrays["y0"]
    for a,b,c,d in zip(x[:-1],x[1:],y[:-1],y[1:]):
        assert not(a<=pole<=b and np.isfinite(c) and np.isfinite(d)),(a,b,c,d)
def test_signed_area():
    r=compute_scene(make("calculus",{"expressions":["x"],"x_domain":[-1,1]}))
    assert r.metrics["signed_integral"]==pytest.approx(0,abs=1e-14)
    assert r.metrics["area"]==pytest.approx(1,abs=1e-14)
def test_discrete_probability():
    r=compute_scene(make("probability",{"distribution":"binomial","a":8,"b":.3}))
    x=r.arrays["x"]
    np.testing.assert_allclose(r.arrays["density"],[math.comb(8,int(i))*.3**i*.7**(8-i) for i in x],atol=1e-14)
    assert np.all(np.diff(r.arrays["cdf"])>=0)
    assert r.metrics["mean"]==pytest.approx(2.4)
def test_complex_branch():
    ir=compile_expression("sqrt(z)",("z",),True)
    assert ir.evaluate({"z":-1+0j}).item()==1j
    assert compile_expression("log(z)",("z",),True).evaluate({"z":-1+0j}).item()==pytest.approx(1j*math.pi)
def test_julia_scalar():
    s=make("julia",{"width":17,"height":13,"iterations":30,"c":[0,0],"x_domain":[-2,2],"y_domain":[-2,2]})
    r=compute_scene(s);x=r.arrays["x"];y=r.arrays["y"]
    for j,b in enumerate(y):
        for i,a in enumerate(x):
            z=complex(a,b);escaped=False
            for k in range(1,31):
                z=z*z
                if abs(z)>2:escaped=True;break
            assert bool(r.arrays["escaped"][j,i])==escaped
            assert int(r.arrays["counts"][j,i])==k
    assert np.allclose(pixel_axis((-2,2),4),[-1.5,-.5,.5,1.5])
def test_seams():
    for name in ("sphere","torus","mobius"):
        r=compute_scene(next(s for s in presets() if s.id==name))
        for a in r.arrays.values():
            if name=="mobius":np.testing.assert_allclose(a[:,0],a[::-1,-1],atol=1e-13)
            else:np.testing.assert_allclose(a[:,0],a[:,-1],atol=1e-13)
def test_geometry_and_matrix():
    r=compute_scene(make("geometry",{"primitive":"segment","vertices":[[0,0],[3,4]]}))
    assert r.metrics["distance"]==5
    with pytest.raises(ValueError):make("geometry_surface",{"surface":"torus","major":1,"minor":2})
    s=make("matrix",{"matrix":[[0,-1],[1,0]],"vector":[1,2],"blend":0})
    np.testing.assert_equal(compute_scene(s).arrays["transformed"],[1,2])
def test_topology_validation():
    for bad in ([[0,0]],[[1,2,3,4]],[[-1]]):
        with pytest.raises(ValueError):make("topology",{"simplices":bad})
    for simplices,chi in [([[0]],1),([[0,1],[1,2],[0,2]],0),([[0,1,2]],1)]:
        assert compute_scene(make("topology",{"simplices":simplices})).metrics["chi"]==chi
def test_rng_and_digest():
    a=np.array([0.,-0.,np.nan]);b=np.array([-0.,0.,np.inf])
    assert semantic_digest({"a":a})==semantic_digest({"a":b})
    assert semantic_digest({"a":a})!=semantic_digest({"a":np.zeros(3)})
def test_json_and_file_no_overwrite(tmp_path):
    p=tmp_path/"invalid.json";p.write_text('{"a":1,"a":2}')
    with pytest.raises(ValueError):read_json(p)
    p.write_text('{"x":NaN}')
    with pytest.raises(ValueError):read_json(p)
    s=next(s for s in presets() if s.id=="harmonics")
    target=tmp_path/"figure.png";target.write_bytes(b"old")
    with pytest.raises(FileExistsError):export(s,"png",target)
    assert target.read_bytes()==b"old"
def test_cancel_and_limits():
    s=make("mandelbrot",{"width":32,"height":32,"iterations":20})
    with pytest.raises(InterruptedError):compute_scene(s,cancel=lambda:True)
    with pytest.raises(ValueError):make("mandelbrot",{"width":4096,"height":4096,"iterations":5000})
    with pytest.raises(ValueError):make("function_2d",{"expressions":["x"],"x_domain":[True,2]})
def test_timeline_constraints():
    s=next(s for s in presets() if s.id=="harmonics")
    with pytest.raises(ValueError):
        Timeline(scene=s,duration=.11,fps=24,tracks=[{"property":"a","keyframes":[{"time":0,"value":0},{"time":.11,"value":1}]}])
    with pytest.raises(ValueError):changed(s,"a",9)
    with pytest.raises(ValueError):sweep(Sweep(scene=s,parameter="a",values=[1],metrics=["not-real"]))
