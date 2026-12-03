import json
import numpy as np
import pytest
from aethermathstudio.schema import validate_scene
from aethermathstudio.core import compute_scene
from aethermathstudio.gallery import presets
from aethermathstudio.research import run_experiment
from aethermathstudio.acceleration import history
def sample(id):return next(s for s in presets() if s.id==id)
def test_exact_literal():
    raw=sample("formula-polynomial").model_dump(mode="json");raw["model"]={"expressions":["9007199254740992+x","9007199254740993+x"],"step":0}
    with pytest.raises(ValueError):compute_scene(validate_scene(raw))
    raw["model"]={"expressions":["0.1*x+0.2*x","0.3*x"],"step":0}
    assert compute_scene(validate_scene(raw)).metrics["coefficients"]=={"1":"3/10"}
def test_extension():
    s=sample("extension-wave");r=compute_scene(s)
    np.testing.assert_allclose(r.arrays["y0"],np.sin(r.arrays["x"])+.5*np.cos(3*r.arrays["x"]),atol=1e-14)
    raw=s.model_dump(mode="json");raw["model"]["base_scene"]=s.model_dump(mode="json")
    with pytest.raises(ValueError):validate_scene(raw)
def test_checkpoint(tmp_path):
    s=sample("harmonics");spec={"scene":s.model_dump(mode="json"),"parameter":"a","values":[0,1,2]}
    root=tmp_path/"experiment";stop=[False]
    with pytest.raises(InterruptedError):run_experiment(spec,root,cancel=lambda:stop[0],progress=lambda d,n:stop.__setitem__(0,True))
    assert len(list(root.glob("run_*.json")))==1
    actual=run_experiment(spec,root,resume=True)
    full=run_experiment(spec,tmp_path/"full")
    assert [r["data_sha256"] for r in actual["rows"]]==[r["data_sha256"] for r in full["rows"]]
    with pytest.raises(ValueError):run_experiment({**spec,"values":[1,2]},root,resume=True)
    p=root/"run_0000.json";x=json.loads(p.read_text());x["row"]["value"]=9;p.write_text(json.dumps(x))
    with pytest.raises(ValueError):run_experiment(spec,root,resume=True)
def test_cpu_fallback(monkeypatch):
    from aethermathstudio import acceleration as a
    def unavailable():raise RuntimeError("test device unavailable")
    monkeypatch.setattr(a,"gpu_module",unavailable)
    initial=np.zeros((8,8),np.uint8);initial[3,2:5]=1
    expected,_,_=history(initial,5,(3,),(2,3),"torus","cpu",lambda:False)
    actual,used,errors=history(initial,5,(3,),(2,3),"torus","gpu",lambda:False)
    assert used=="cpu" and errors
    np.testing.assert_equal(actual,expected)

def test_lock_crash_recovery(tmp_path):
    import subprocess,sys
    from aethermathstudio.research import acquire_lock
    p=tmp_path/"lock"
    script="from aethermathstudio.research import acquire_lock;import sys,time;f=acquire_lock(sys.argv[1] if False else __import__('pathlib').Path(sys.argv[1]));print('locked',flush=True);time.sleep(60)"
    proc=subprocess.Popen([sys.executable,"-c",script,str(p)],stdout=subprocess.PIPE,text=True)
    try:
        assert proc.stdout.readline().strip()=="locked"
        with pytest.raises(RuntimeError,match="already running"):acquire_lock(p)
    finally:
        proc.kill();proc.wait(timeout=10)
        proc.stdout.close()
    with acquire_lock(p):pass
