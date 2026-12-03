import json
import numpy as np
import pytest
from aethermathstudio.schema import validate_scene,RenderSpec
from aethermathstudio.core import compute_scene
from aethermathstudio.projects import ProjectStore
from aethermathstudio.workflows import Sweep,sweep,Timeline,export_bytes
from aethermathstudio.symbolic import symbolic
from PIL import Image
from pypdf import PdfReader
import io,xml.etree.ElementTree as ET
def scene():
    return validate_scene({"id":"wave","title":"Wave","kind":"function_2d","model":{"expressions":["a*sin(x)"]},
       "parameters":[{"name":"a","value":1,"min":0,"max":2,"step":.1}]})
def test_exports():
    s=scene();r=compute_scene(s);v=RenderSpec(width=640,height=480)
    im=Image.open(io.BytesIO(export_bytes(s,r,"png",v)));assert im.size==(640,480)
    assert np.asarray(im).std()>5
    ET.fromstring(export_bytes(s,r,"svg",v))
    assert len(PdfReader(io.BytesIO(export_bytes(s,r,"pdf",v))).pages)==1
    assert json.loads(export_bytes(s,r,"json"))["manifest"]["data_sha256"]==r.manifest["data_sha256"]
    with np.load(io.BytesIO(export_bytes(s,r,"npz")),allow_pickle=False) as z:
        np.testing.assert_equal(z["y0"],r.arrays["y0"])
    assert export_bytes(s,r,"csv").startswith(b"array,index")
def test_store(tmp_path):
    store=ProjectStore(tmp_path);p={"id":"p","title":"P","scenes":[scene().model_dump(mode="json")],"active_scene":"wave"}
    store.save(p)
    assert store.load("p").active_scene=="wave"
    with pytest.raises(FileExistsError):store.save(p)
    with pytest.raises(ValueError):store.load("../evil")
    with pytest.raises(ValueError):store.save({**p,"active_scene":"bad"},True)
    assert store.load("p").active_scene=="wave"
def test_sweep():
    s=Sweep(scene=scene(),parameter="a",values=[0,1,2],metrics=["max"])
    a=sweep(s);b=sweep(s)
    assert [r["data_sha256"] for r in a["rows"]]==[r["data_sha256"] for r in b["rows"]]
    assert a["rows"][2]["metrics"]["max"]==pytest.approx(2,abs=1e-4)
def test_timeline():
    t=Timeline(scene=scene(),duration=1,fps=4,tracks=[{"property":"a","keyframes":[{"time":0,"value":0},{"time":1,"value":2}]}])
    assert t.at(.75).parameters[0].value==1.5
    assert t.at(1).parameters[0].value==2
def test_symbolic():
    assert symbolic("x^2")["text"]=="2*x"
