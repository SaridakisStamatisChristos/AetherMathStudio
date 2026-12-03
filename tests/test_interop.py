import json
import numpy as np
import pytest
from aethermathstudio.gallery import presets
from aethermathstudio.core import compute_scene
from aethermathstudio.interop import handoff
def test_handoff(tmp_path):
    s=next(s for s in presets() if s.id=="harmonics")
    target=tmp_path/"handoff";r=handoff(s,target)
    d=json.loads((target/"motion-request.json").read_text())
    points=d["visuals"][0]["composition"]["items"][0]["shapes"]
    a=compute_scene(s).arrays
    assert 2<=len(points)<=24
    for p in points:assert np.any((a["x"]==p["at"][0])&(a["y0"]==p["at"][1]))
    assert r["figure"]["artifact"]["sha256"]==next(a["sha256"] for a in r["artifacts"] if a["path"]=="figure.png")
    with pytest.raises(FileExistsError):handoff(s,target)
