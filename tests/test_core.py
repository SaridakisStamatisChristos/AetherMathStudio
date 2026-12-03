import math
import numpy as np
import pytest
from aethermathstudio.expression import compile_expression
from aethermathstudio.schema import validate_scene
from aethermathstudio.core import compute_scene
from aethermathstudio.render import render_scene

def scene(kind="function_2d",model=None):
    return validate_scene({"id":"test","kind":kind,"title":"Test","model":model or {"expressions":["sin(x)"]}})
@pytest.mark.parametrize("s",["__import__('os')","x.__class__","x[0]","lambda: 1","[1]","sin(x=1)","True","1e999","2//3","real(x)","sin(x,x)"])
def test_reject(s):
    with pytest.raises(ValueError):compile_expression(s)
def test_scalar_oracle():
    f=compile_expression("sin(x)^2+cos(x)^2")
    x=np.linspace(-10,10,101)
    np.testing.assert_allclose(f.evaluate({"x":x}),[math.sin(t)**2+math.cos(t)**2 for t in x],atol=1e-14)
def test_real_domain():
    y=compile_expression("sqrt(x)").evaluate({"x":np.array([-1,0,1])})
    assert np.isnan(y[0]);np.testing.assert_equal(y[1:],[0,1])
def test_circle():
    r=compute_scene(scene("parametric_2d",{"expressions":["cos(t)","sin(t)"]}))
    np.testing.assert_allclose(r.arrays["x"]**2+r.arrays["y"]**2,1,atol=1e-14)
def test_pole():
    r=compute_scene(scene(model={"expressions":["1/x"],"x_domain":[-1,1],"samples":100}))
    assert np.isnan(r.arrays["y0"]).any()
def test_roundtrip():
    s=scene();a=compute_scene(s);b=compute_scene(s)
    assert a.manifest["data_sha256"]==b.manifest["data_sha256"]
    assert render_scene(a,s.view).startswith(b"\x89PNG")
    assert b"<svg" in render_scene(a,s.view,format="svg")
    assert render_scene(a,s.view,format="pdf").startswith(b"%PDF")
@pytest.mark.parametrize("model",[{"expressions":["x"],"x_domain":[1,1]},{"expressions":["x"],"samples":999999},{"expressions":["x"],"bogus":1}])
def test_schema(model):
    with pytest.raises(ValueError):scene(model=model)
