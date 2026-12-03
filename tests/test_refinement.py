import pytest
import numpy as np
from aethermathstudio.schema import validate_scene
from aethermathstudio.core import compute_scene
@pytest.mark.parametrize("equation",["heat","wave","poisson"])
def test_manufactured_refinement(equation):
    s=validate_scene({"id":"refine","title":"Refinement","kind":"pde_convergence","model":{"equation":equation}})
    r=compute_scene(s)
    assert np.all(np.diff(r.arrays["error"])<0)
    assert 1.7<r.metrics["orders"][-1]<2.3
    assert np.all(r.arrays["cfl"]<=.5)
