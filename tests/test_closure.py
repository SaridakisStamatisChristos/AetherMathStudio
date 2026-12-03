import hashlib,json,math
from pathlib import Path
import numpy as np
import pytest
from aethermathstudio.gallery import presets
from aethermathstudio.projects import ProjectStore
from aethermathstudio.workflows import Timeline,export
from aethermathstudio.symbolic import symbolic
from aethermathstudio.schema import validate_scene
from aethermathstudio.core import compute_scene

def harmonic():return next(s for s in presets() if s.id=="harmonics")
def test_export_sidecar(tmp_path):
    p=tmp_path/"figure.png";r=export(harmonic(),"png",p)
    m=json.loads(p.with_suffix(".png.manifest.json").read_text())
    assert m["artifact"]["sha256"]==hashlib.sha256(p.read_bytes()).hexdigest()
    assert m["render"]["width"]==1200
    assert m==r
    p.unlink()
    with pytest.raises(FileExistsError):export(harmonic(),"png",p)
    assert not p.exists()
def test_persist_multitrack(tmp_path):
    s=harmonic();t=Timeline(scene=s,duration=2,fps=4,tracks=[
      {"property":"a","keyframes":[{"time":0,"value":0},{"time":1,"value":2},{"time":2,"value":0}]},
      {"property":"view.azimuth","keyframes":[{"time":0,"value":-60},{"time":2,"value":60}]}])
    p={"id":"project","title":"Research","scenes":[s.model_dump(mode="json")],"active_scene":s.id,"timelines":{s.id:t.model_dump(mode="json")}}
    store=ProjectStore(tmp_path);store.save(p)
    q=Timeline.model_validate(store.load("project").timelines[s.id])
    assert q.at(1).parameters[0].value==2
    assert q.at(1).view.azimuth==0
    assert q.at(1.5).parameters[0].value==1
def test_symbolic_substitution():
    assert symbolic("x^2+1",operation="substitute",value=3)["text"]=="10"
def test_endpoint_derivative():
    s=validate_scene({"id":"c","title":"calculus","kind":"calculus","model":{"expressions":["x^2"],"x_domain":[1,2],"point":1}})
    assert compute_scene(s).metrics["derivative"]==pytest.approx(2,abs=1e-8)

def test_sample_coordinates():
    from aethermathstudio.worker import sampled_rows
    r=compute_scene(harmonic());rows=sampled_rows(r.arrays)
    for k,a in rows["columns"].items():
        np.testing.assert_array_equal(a,r.arrays[k][rows["indices"]])
    assert len(rows["indices"])<=200
