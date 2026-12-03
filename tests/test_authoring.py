import io
import pytest
import numpy as np
from PIL import Image
from pypdf import PdfReader
from aethermathstudio.schema import validate_scene,RenderSpec
from aethermathstudio.core import compute_scene
from aethermathstudio.render import render_scene
from aethermathstudio.workflows import Timeline
from aethermathstudio.gallery import presets
def sample(id):return next(s for s in presets() if s.id==id)
def test_formula():
    r=compute_scene(sample("formula-polynomial"))
    assert r.metrics["coefficients"]=={"0":"4","1":"4","2":"1"}
    raw=sample("formula-polynomial").model_dump(mode="json")
    raw["model"]["expressions"]=["x/x","1"]
    with pytest.raises(ValueError):compute_scene(validate_scene(raw))
    raw["model"]["expressions"]=["x+1","x+2"]
    raw["model"]["step"]=0
    with pytest.raises(ValueError):compute_scene(validate_scene(raw))
def test_panels():
    s=sample("textbook-calculus");r=compute_scene(s)
    assert len(r.children)==2 and "panel0_x" in r.arrays
    for fmt in ("png","pdf"):
        data=render_scene(r,s.view,RenderSpec(width=1000,height=600),fmt)
        if fmt=="png":
            im=np.asarray(Image.open(io.BytesIO(data)));assert im.shape[:2]==(600,1000);assert im[:,:500].std()>5 and im[:,500:].std()>5
        else:assert len(PdfReader(io.BytesIO(data)).pages)==1
def test_annotation_track():
    raw=sample("formula-polynomial").model_dump(mode="json");raw["view"]["annotations"]=["First","Second"]
    s=validate_scene(raw)
    t=Timeline(scene=s,duration=2,fps=4,tracks=[{"property":"view.annotation_index","interpolation":"step","keyframes":[{"time":0,"value":1},{"time":1,"value":2},{"time":2,"value":2}]}])
    assert t.at(.99).view.annotation_index==1 and t.at(1).view.annotation_index==2
    assert render_scene(compute_scene(t.at(1)),t.at(1).view).startswith(b"\x89PNG")
