"""Export data-only handoffs; external engines remain independent consumers."""
import tempfile,re
from pathlib import Path
import numpy as np
from .core import compute_scene,canonical
from .workflows import export_bytes,artifact_info,provenance
from .schema import RenderSpec,validate_scene

CONSUMERS={
 "AetherLife":"32c98769e4227195e601fe21590fe08330614e05",
 "AetherRendering":"1547bf5f689140ea0c1ea642a9991d5afcb3e551",
 "AetherMotionStudio":"11125c86ca47279a6baa4b7a09fdda97dd3aab6a",
 "AetherCartoonStudio":"4b6603a226f3c9b22af156b3bd9c5dcebcc31dbc"}

def motion_composition(result):
    a=result.arrays;x=a.get("x");y=a.get("y0",a.get("y"))
    if x is None or y is None or x.ndim!=1 or y.shape!=x.shape or np.iscomplexobj(x) or np.iscomplexobj(y):return None
    ids=np.flatnonzero(np.isfinite(x)&np.isfinite(y))
    if len(ids)<2:return None
    ids=ids[np.linspace(0,len(ids)-1,min(24,len(ids)),dtype=int)]
    pts=np.column_stack([x[ids],y[ids]])
    if np.max(np.abs(pts))>9e5:return None
    def bounds(v):
        lo,hi=float(v.min()),float(v.max());pad=max((hi-lo)*.05,1e-6,max(abs(lo),abs(hi))*1e-8)
        return [lo-pad,hi+pad]
    return {"version":"compose-v2","region":"full","font":"arial","items":[{"id":"math-plot","type":"plot","box":[0,.02,1,.8],"x":bounds(pts[:,0]),"y":bounds(pts[:,1]),"axes":True,"grid":True,"shapes":[{"kind":"point","at":p.tolist()} for p in pts]}]}

def handoff(scene,path):
    s=validate_scene(scene.model_dump(mode="json") if hasattr(scene,"model_dump") else scene)
    r=compute_scene(s);path=Path(path)
    if path.exists():raise FileExistsError(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    label=s.title.strip()[:70] or "Mathematical scene"
    slug=re.sub(r"[^a-z0-9-]","-",s.id.lower())[:48].strip("-") or "math"
    sentence="These are sampled values from a mathematical scene."
    second="The numerical result is an approximation, not a proof."
    storyboard={"topic":("Mathematics: "+label)[:180],"accent":"#20b8c5","scenes":[
        {"title":label,"subtitle":"Computed mathematical scene","narration":sentence,"duration":6,"motion":"rise","visual":"abstract"},
        {"title":"Interpretation","subtitle":"Numerical evidence and its limits","narration":second,"duration":6,"motion":"slide","visual":"abstract"}]}
    screenplay={"id":slug,"title":label,"description":"Mathematical narration; figure delivered separately.","output":{"width":1280,"height":720,"fps":24,"quality":"draft"},"transition":{"kind":"cut"},"poster":False,"library":"cast.json","scenes":[{"id":"math","characters":["narrator"],"script":[{"who":"narrator","say":sentence},{"who":"narrator","say":second}],"camera":False,"captions":True}]}
    composition=motion_composition(r)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage=Path(tmp)/"handoff";stage.mkdir()
        (stage/"figure.png").write_bytes(export_bytes(s,r,"png",RenderSpec(width=1920,height=1080)))
        (stage/"scene.json").write_bytes(canonical(s.model_dump(mode="json")))
        (stage/"rendering-storyboard.json").write_bytes(canonical(storyboard))
        (stage/"cartoon-screenplay.json").write_bytes(canonical(screenplay))
        (stage/"cast.json").write_bytes(canonical({"narrator":{"narrator":True,"voice":"af_heart","lang":"en-us"}}))
        if composition:
            request={"version":1,"id":slug,"topic":"Mathematics: "+label,"seconds":12,"audience":"general","tone":"educational","style":"clean","language":"en-us","voice":"af_heart","backend":"cpu","profile":"original","seed":s.seed%(2**31),"content":"typography-v1","font":"arial","script":sentence+" "+second,"visuals":[{"at":sentence,"composition":composition}]}
            (stage/"motion-request.json").write_bytes(canonical(request))
        report={"schema_version":1,"source":r.manifest,"figure":provenance(s,r,"png",stage/"figure.png",RenderSpec(width=1920,height=1080)),"consumer_revisions":CONSUMERS,"scope":{"AetherRendering":"narration storyboard; figure separate","AetherCartoonStudio":"narration screenplay; figure separate","AetherMotionStudio":"up to 24 actual sample points; not continuous curve" if composition else "unsupported native geometry; figure separate"},"artifacts":[artifact_info(p) for p in sorted(stage.iterdir())]}
        (stage/"manifest.json").write_bytes(canonical(report));stage.rename(path)
    return report
