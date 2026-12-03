"""Actual static, numerical, sweep and video artifacts, independently decoded."""
import io,json,time,zipfile,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from pypdf import PdfReader
import xml.etree.ElementTree as ET
from aethermathstudio.gallery import presets
from aethermathstudio.schema import RenderSpec
from aethermathstudio.core import compute_scene,canonical
from aethermathstudio.workflows import export,Timeline,animate,Sweep,publish_sweep,probe_video
out=Path("evidence");out.mkdir(exist_ok=True)
scenes={s.id:s for s in presets()};records=[]
for id in ("harmonics","gaussian","lorenz","mandelbrot","mobius","periodic-torus","normal"):
    s=scenes[id];p=out/(id+".png");rec=export(s,"png",p,RenderSpec(width=1920,height=1080))
    im=Image.open(p);im.load();assert im.size==(1920,1080) and np.asarray(im).std()>5
    records.append(rec)
p=out/"mandelbrot-4k.png";records.append(export(scenes["mandelbrot"],"png",p,RenderSpec(width=3840,height=2160)))
assert Image.open(p).size==(3840,2160)
for fmt in ("svg","pdf","csv","json","npz"):
    p=out/("harmonics."+fmt);records.append(export(scenes["harmonics"],fmt,p))
    if fmt=="svg":ET.parse(p)
    if fmt=="pdf":assert len(PdfReader(p).pages)==1
    if fmt=="npz":
        with np.load(p,allow_pickle=False) as data:assert data["y0"].size>100
sweep_spec=Sweep(scene=scenes["harmonics"],parameter="a",values=[0,.5,1,1.5,2],metrics=["min","max","mean"])
publish_sweep(sweep_spec,out/"sweep")
s=scenes["harmonics"]
def timeline(duration,fps,width,height):
    return Timeline(scene=s,duration=duration,fps=fps,tracks=[{"property":"a","interpolation":"smoothstep","keyframes":[{"time":0,"value":0},{"time":duration/2,"value":2},{"time":duration,"value":0}]}],render=RenderSpec(width=width,height=height))
frame_manifest=animate(timeline(1,4,640,480),out/"frames",False)
assert len(list((out/"frames").glob("frame_*.png")))==4
video=animate(timeline(2,12,1920,1080),out/"demo-1080p.mp4")
probe=probe_video(out/"demo-1080p.mp4");assert int(probe["nb_read_frames"])==24 and probe["width"]==1920 and probe["height"]==1080
start=time.perf_counter()
long=animate(timeline(10,24,1280,720),out/"education-10s.mp4")
elapsed=time.perf_counter()-start
assert int(long["video"]["probe"]["nb_read_frames"])==240
(out/"publishing.json").write_bytes(canonical({"exports":records,"demo_probe":probe,"education_probe":long["video"]["probe"],"education_seconds":elapsed,"education_frame_bytes":sum(x["bytes"] for x in long["frames"]),"frame_count":len(frame_manifest["frames"])}))

for id in ("textbook-calculus","lecture-wave","pde-convergence","homology-tetrahedron","graph-paths","formula-polynomial"):
    s=scenes[id];p=out/(id+".pdf");export(s,"pdf",p)
    assert len(PdfReader(p).pages)==1
    export(s,"png",out/(id+".png"),RenderSpec(width=1280,height=720))
t=Timeline.model_validate(json.loads(Path("examples/heat-animation.json").read_text()))
p=out/"heat-evolution.mp4";animate(t,p);assert int(probe_video(p)["nb_read_frames"])==12
assert (out/"sweep"/"comparison.png").exists()
