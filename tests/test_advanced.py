import math
import numpy as np
import pytest
from aethermathstudio.schema import validate_scene
from aethermathstudio.core import compute_scene

def run(kind,model):
    return compute_scene(validate_scene({"id":"test","title":kind,"kind":kind,"model":model}))
def test_root():
    r=run("root",{"expressions":["x^2-2"]});assert r.metrics["root"]==pytest.approx(math.sqrt(2),abs=1e-9)
    assert r.metrics["residual"]<1e-7
    assert run("root",{"expressions":["x"],"x_domain":[0,1]}).metrics["root"]==0
    with pytest.raises(ValueError):run("root",{"expressions":["x^2+1"]})
    r=run("root",{"expressions":["1/(x-.13)"],"x_domain":[-1,1]})
    assert r.metrics["root"] is None
def test_minimize():
    r=run("optimization",{"expressions":["(x-1.25)^2+2"]})
    assert r.metrics["candidate"]==pytest.approx(1.25,abs=1e-6)
    assert run("optimization",{"expressions":["x"],"x_domain":[0,1]}).metrics["candidate"]==0
@pytest.mark.parametrize("method",["linear","pchip","cubic"])
def test_interpolation(method):
    r=run("interpolation",{"knots":[[0,0],[1,1],[2,2],[3,3]],"method":method})
    np.testing.assert_allclose(r.arrays["x"],r.arrays["y"],atol=1e-13)
    with pytest.raises(ValueError):run("interpolation",{"knots":[[0,0],[0,1]],"method":method})
@pytest.mark.parametrize("n",[511,512])
def test_fft(n):
    r=run("fourier",{"expressions":["2+3*sin(5*x)"],"samples":n,"harmonics":6})
    assert r.arrays["amplitude"][0]==pytest.approx(2)
    assert r.arrays["amplitude"][5]==pytest.approx(3)
    assert r.metrics["parseval_residual"]<1e-12
    np.testing.assert_allclose(r.arrays["y"],r.arrays["reconstruction"],atol=1e-12)
def test_quadrature():
    r=run("quadrature",{"expressions":["exp(x)"],"exact":math.e-1,"levels":4})
    assert r.arrays["trapezoid_error"][1]/r.arrays["trapezoid_error"][2]==pytest.approx(4,rel=.01)
    assert r.arrays["simpson_error"][1]/r.arrays["simpson_error"][2]==pytest.approx(16,rel=.01)
    with pytest.raises(ValueError):run("quadrature",{"expressions":["1/(x-.5)"]})
