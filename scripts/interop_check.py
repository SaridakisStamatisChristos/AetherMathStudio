"""Exercise pinned external consumers, not mocks or self-authored validators."""
import json,sys,subprocess
from pathlib import Path
import numpy as np
from aethermathstudio.gallery import presets
from aethermathstudio.core import compute_scene,canonical
from aethermathstudio.interop import handoff,CONSUMERS
from aethermathstudio.discrete import aetherlife_checkpoint
out=Path("evidence").resolve();out.mkdir(exist_ok=True)
consumers=Path(".consumers").resolve()
for name,sha in CONSUMERS.items():
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=consumers/name,text=True).strip()==sha
scenes={s.id:s for s in presets()}
bundle=out/"handoff";report=handoff(scenes["harmonics"],bundle)
def load(name):return json.loads((bundle/name).read_text(encoding="utf-8"))
sys.path.insert(0,str(consumers/"AetherRendering"/"src"))
from ai_director import validate_plan
validate_plan(load("rendering-storyboard.json"))
sys.path.pop(0)
sys.path.insert(0,str(consumers/"AetherCartoonStudio"))
from aethercartoon.screenplay import parse
parse(load("cartoon-screenplay.json"),settings=None,library=load("cast.json"))
sys.path.pop(0)
request=bundle/"motion-request.json"
js="""import fs from 'node:fs'; import {request} from './src/director/schema.js'; import {validateComposition} from './src/core/composition.js'; const d=JSON.parse(fs.readFileSync(process.argv[1],'utf8')); request(d); validateComposition(d.visuals[0].composition,'math handoff');"""
subprocess.run(["node","--input-type=module","-e",js,str(request)],cwd=consumers/"AetherMotionStudio",check=True,timeout=60)
sys.path.insert(0,str(consumers/"AetherLife"))
from aetherlife.storage import restore
from aetherlife.models import life_step
s=scenes["cellular-glider"];r=compute_scene(s);checkpoint=aetherlife_checkpoint(s,r)
(out/"life-checkpoint.npz").write_bytes(checkpoint)
state=restore(checkpoint)
from aethermathstudio.discrete import life_step as studio_step
# Compare independent consumer transition with the studio's exact transition.
field=state.arrays["field"];cfg=state.cfg
np.testing.assert_array_equal(life_step(field,cfg["birth"],cfg["survival"],cfg["boundary"]),studio_step(field,cfg["birth"],cfg["survival"],cfg["boundary"]))
(out/"interop.json").write_bytes(canonical({"consumers":CONSUMERS,"verified":["Rendering validate_plan","Cartoon parse","Motion request and composition","Life restore and transition"],"scope":report["scope"]}))
