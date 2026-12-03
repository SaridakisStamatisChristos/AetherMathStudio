"""Headless publishing, deterministic sweeps and timeline rendering."""
import csv,hashlib,io,json,math,os,shutil,subprocess,tempfile,time
from pathlib import Path
from typing import Literal
import numpy as np
from pydantic import Field,model_validator
from .schema import Model,SceneSpec,RenderSpec,Finite,validate_scene
from .core import compute_scene,canonical,digest
from .render import render_scene
from .projects import atomic_write

def finite_data(a):
    a=np.asarray(a)
    if np.iscomplexobj(a):return {"real":finite_data(a.real),"imag":finite_data(a.imag)}
    if a.dtype.kind=="f":
        b=a.astype(object);b[~np.isfinite(a)]=None;return b.tolist()
    return a.tolist()

def payload(s,r):
    return {"scene":s.model_dump(mode="json"),"metrics":r.metrics,"diagnostics":r.diagnostics,
      "manifest":r.manifest,"arrays":{k:finite_data(v) for k,v in r.arrays.items()}}

def export_bytes(s,r,fmt,render=None):
    if fmt in ("png","svg","pdf"):return render_scene(r,s.view,render,fmt)
    if fmt in ("json","csv") and sum(a.size for a in r.arrays.values())>2_000_000:raise ValueError("Tabular export element limit; use NPZ for large arrays")
    if fmt=="json":return canonical(payload(s,r))
    if fmt=="npz":
        b=io.BytesIO();arrays={}
        for k,v in r.arrays.items():
            arrays[k]=np.where(np.isfinite(v),v,0);arrays[k+"__valid"]=np.isfinite(v)
        arrays["__manifest"]=np.frombuffer(canonical(r.manifest),dtype=np.uint8)
        np.savez_compressed(b,**arrays);return b.getvalue()
    if fmt=="csv":
        b=io.StringIO();w=csv.writer(b);w.writerow(["array","index","real","imag","valid"])
        for k,a in r.arrays.items():
            for i,v in enumerate(a.flat):
                valid=bool(np.isfinite(v));w.writerow([k,i,str(v.real) if valid else "",str(v.imag) if valid and np.iscomplexobj(a) else "",int(valid)])
        return b.getvalue().encode()
    raise ValueError("Unsupported export format")

def artifact_info(p):
    p=Path(p);return {"path":p.name,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}

def provenance(s,r,fmt,path,render=None):
    import matplotlib
    spec=render or RenderSpec()
    return {"result":r.manifest,"artifact":artifact_info(path),"scene":s.model_dump(mode="json"),
        "format":fmt,"render":spec.model_dump(mode="json") if fmt in ("png","svg","pdf") else None,
        "renderer":{"name":"Matplotlib/Agg","version":matplotlib.__version__},"diagnostics":r.diagnostics,
        "metrics":r.metrics}

def export(s,fmt,path,render=None):
    r=compute_scene(s);path=Path(path)
    if path.with_suffix(path.suffix+'.manifest.json').exists():raise FileExistsError('Export manifest exists')
    atomic_write(path,export_bytes(s,r,fmt,render))
    report=provenance(s,r,fmt,path,render)
    try:atomic_write(path.with_suffix(path.suffix+'.manifest.json'),canonical(report))
    except BaseException:
        path.unlink();raise
    return report

def estimate_work(s):
    m=s.typed_model()
    if s.kind in ("mandelbrot","julia"):return m.width*m.height*m.iterations
    if s.kind=="ode":return m.steps*len(m.initial)*8
    if s.kind in ("heat","wave"):return m.resolution*(m.steps+1)
    if s.kind=="pde_convergence":return 5_000_000*m.levels
    if s.kind=="cellular":return m.width*m.height*(m.steps+1)*8
    if s.kind=="panels":return sum(estimate_work(validate_scene(p)) for p in m.panels)
    if s.kind=="extension":return estimate_work(validate_scene(m.base_scene))
    if hasattr(m,"resolution"):return m.resolution**2
    return getattr(m,"samples",1000)

class Sweep(Model):
    scene:SceneSpec
    parameter:str
    values:tuple[Finite,...]=Field(min_length=1,max_length=100)
    metrics:tuple[str,...]=Field(default=("valid_fraction","min","max","mean"),min_length=1,max_length=20)
    continue_on_error:bool=False
    @model_validator(mode="after")
    def check(self):
        p=next((x for x in self.scene.parameters if x.name==self.parameter),None)
        if p is None or any(not p.min<=v<=p.max for v in self.values):raise ValueError("Invalid sweep parameter or values")
        if estimate_work(self.scene)*len(self.values)>2_000_000_000:raise ValueError("Sweep work budget exceeded")
        return self

def changed(s,name,value):
    raw=s.model_dump(mode="json")
    if name.startswith("view."):
        key=name.split(".",1)[1]
        if key not in ("azimuth","elevation","annotation_index"):raise ValueError("Unsupported view track")
        raw["view"][key]=int(value) if key=="annotation_index" and value==int(value) else value
    elif name.startswith("model."):
        key=name.split(".",1)[1]
        if key in ("c_real","c_imag") and s.kind=="julia":
            c=list(s.typed_model().c);c[0 if key=="c_real" else 1]=value;raw["model"]["c"]=c
            return validate_scene(raw)
        if key not in ("point","rectangles","blend","frame","step"):raise ValueError("Unsupported model track")
        raw["model"][key]=int(value) if key in ("rectangles","step") and value==int(value) else value
    else:
        p=next((p for p in raw["parameters"] if p["name"]==name),None)
        if p is None:raise ValueError("Unknown parameter")
        p["value"]=value
    return validate_scene(raw)

def sweep(spec,cancel=lambda:False,progress=lambda done,total:None):
    rows=[]
    for i,v in enumerate(spec.values):
        if cancel():raise InterruptedError("Cancelled")
        start=time.perf_counter()
        try:
            r=compute_scene(changed(spec.scene,spec.parameter,v),cancel=cancel)
            a=next((r.arrays[k] for k in ("y0","z","paths","counts","density","y","value","sample","transformed","points") if k in r.arrays),None)
            if a is None:a=next(iter(r.arrays.values()))
            if np.iscomplexobj(a):a=np.abs(a)
            finite=a[np.isfinite(a)]
            metrics={"valid_fraction":float(len(finite)/a.size) if a.size else None,
              "min":float(finite.min()) if finite.size else None,"max":float(finite.max()) if finite.size else None,
              "mean":float(finite.mean()) if finite.size else None,**r.metrics}
            if set(spec.metrics)-set(metrics):raise ValueError("Unsupported metric: "+str(set(spec.metrics)-set(metrics)))
            row={"index":i,"value":v,"status":"success","metrics":{k:metrics[k] for k in spec.metrics},
               "diagnostics":r.diagnostics,"data_sha256":r.manifest["data_sha256"]}
        except InterruptedError:raise
        except Exception as e:
            if not spec.continue_on_error:raise
            row={"index":i,"value":v,"status":"failed","error":str(e),"metrics":{}}
        row["elapsed_seconds"]=time.perf_counter()-start;rows.append(row);progress(i+1,len(spec.values))
    return {"spec":spec.model_dump(mode="json"),"seed_strategy":"fixed per run","rows":rows}

def sweep_plot(report):
    from .core import SceneResult
    from .schema import View
    rows=report["rows"];arrays={"x":np.array([r["value"] for r in rows],dtype=float)}
    names=[]
    for metric in report["spec"]["metrics"]:
        vals=[r["metrics"].get(metric) if r["status"]=="success" else None for r in rows]
        if any(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in vals):
            names.append(metric)
            arrays["y"+str(len(names)-1)]=np.array([v if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) else np.nan for v in vals],dtype=float)
    result=SceneResult("sweep_comparison","Parameter sweep comparison",arrays,"Recorded scalar metrics",metrics={"labels":names,"parameter":report["spec"]["parameter"]})
    return render_scene(result,View(),RenderSpec(width=1000,height=620))

def publish_sweep(spec,path):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    report=sweep(spec)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage=Path(tmp)/"sweep";stage.mkdir()
        (stage/"report.json").write_bytes(canonical(report))
        b=io.StringIO();w=csv.writer(b);w.writerow(["index","value","status",*spec.metrics,"data_sha256"])
        for row in report["rows"]:w.writerow([row["index"],row["value"],row["status"],*(json.dumps(row["metrics"].get(k)) for k in spec.metrics),row.get("data_sha256","")])
        (stage/"report.csv").write_text(b.getvalue(),encoding="utf-8")
        (stage/"comparison.png").write_bytes(sweep_plot(report))
        stage.rename(path)
    return report

class Keyframe(Model):
    time:float=Field(ge=0,allow_inf_nan=False)
    value:Finite
class Track(Model):
    property:str
    keyframes:tuple[Keyframe,...]=Field(min_length=2,max_length=100)
    interpolation:Literal["linear","step","smoothstep"]="linear"
    @model_validator(mode="after")
    def check(self):
        if any(a.time>=b.time for a,b in zip(self.keyframes,self.keyframes[1:])):raise ValueError("Keyframes must increase")
        return self
class Timeline(Model):
    scene:SceneSpec
    duration:float=Field(gt=0,le=900,allow_inf_nan=False)
    fps:int=Field(default=24,ge=1,le=60)
    tracks:tuple[Track,...]=Field(min_length=1,max_length=16)
    render:RenderSpec=RenderSpec(width=1280,height=720)
    @model_validator(mode="after")
    def check(self):
        frames=self.duration*self.fps
        if not frames.is_integer() or not 1<=frames<=900:raise ValueError("Timeline needs integral 1..900 frames")
        if frames*self.render.width*self.render.height>2_000_000_000:raise ValueError("Animation pixel budget")
        if frames*estimate_work(self.scene)>2_000_000_000:raise ValueError("Animation numerical work budget")
        if len({t.property for t in self.tracks})!=len(self.tracks):raise ValueError("Duplicate timeline property")
        for t in self.tracks:
            if t.keyframes[0].time!=0 or t.keyframes[-1].time!=self.duration:raise ValueError("Track must cover timeline")
            for k in t.keyframes:changed(self.scene,t.property,k.value)
            if t.property in ("model.rectangles","model.step","view.annotation_index") and t.interpolation!="step":raise ValueError("Integer refinement needs step interpolation")
        return self
    def at(self,time):
        if not 0<=time<=self.duration:raise ValueError("Timeline time out of range")
        scene=self.scene
        for t in self.tracks:
            k=t.keyframes
            for a,b in zip(k,k[1:]):
                if time<b.time:
                    u=(time-a.time)/(b.time-a.time)
                    if t.interpolation=="step":u=0
                    elif t.interpolation=="smoothstep":u=u*u*(3-2*u)
                    value=a.value+(b.value-a.value)*u;break
            else:value=k[-1].value
            scene=changed(scene,t.property,value)
        return scene

def probe_video(path):
    probe=shutil.which("ffprobe")
    if not probe:raise RuntimeError("ffprobe missing")
    out=subprocess.run([probe,"-v","error","-count_frames","-select_streams","v:0","-show_streams","-of","json",str(path)],capture_output=True,check=True,timeout=60)
    return json.loads(out.stdout)["streams"][0]

def animate(timeline,path,video=True,cancel=lambda:False,progress=lambda done,total:None):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    if video and (not shutil.which("ffmpeg") or not shutil.which("ffprobe")):raise RuntimeError("FFmpeg/ffprobe missing; use frames instead")
    if video and (timeline.render.width%2 or timeline.render.height%2):raise ValueError("H.264 requires even dimensions")
    path.parent.mkdir(parents=True,exist_ok=True)
    n=int(timeline.duration*timeline.fps)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage=Path(tmp);frames=stage/"frames";frames.mkdir();records=[];total=0
        for i in range(n):
            if cancel():raise InterruptedError("Cancelled")
            s=timeline.at(i/timeline.fps);r=compute_scene(s,cancel=cancel)
            p=frames/f"frame_{i:06d}.png";p.write_bytes(render_scene(r,s.view,timeline.render))
            total+=p.stat().st_size
            if total>2*1024**3:raise ValueError("Frame disk budget exceeded")
            records.append({**artifact_info(p),"scene_sha256":r.manifest["scene_sha256"],"data_sha256":r.manifest["data_sha256"]})
            progress(i+1,n)
        manifest={"timeline":timeline.model_dump(mode="json"),"frames":records,"fps":timeline.fps,"color_space":"sRGB figure input","frame_convention":"i/fps, endpoint excluded"}
        if video:
            if path.with_suffix(path.suffix+".json").exists():raise FileExistsError("Video manifest exists")
            p=stage/"video.mp4"
            cmd=[shutil.which("ffmpeg"),"-v","error","-nostdin","-framerate",str(timeline.fps),"-i",str(frames/"frame_%06d.png"),
                 "-c:v","libx264","-pix_fmt","yuv420p","-threads","2",str(p)]
            with subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as process:
                try:
                    deadline=time.monotonic()+300
                    while process.poll() is None:
                        if cancel() or time.monotonic()>deadline:raise InterruptedError("Encode cancelled or timed out")
                        time.sleep(.1)
                    if process.returncode:raise RuntimeError("FFmpeg encode failed")
                finally:
                    if process.poll() is None:process.kill();process.wait()
            probe=probe_video(p)
            if int(probe["nb_read_frames"])!=n or probe["codec_name"]!="h264" or probe["pix_fmt"]!="yuv420p" or abs(float(probe["duration"])-timeline.duration)>1/timeline.fps:
                raise RuntimeError("Encoded video failed verification")
            manifest["video"]={**artifact_info(p),"probe":probe}
            os.link(p,path)
            try:atomic_write(path.with_suffix(path.suffix+".json"),canonical(manifest))
            except BaseException:
                path.unlink();raise
        else:
            (frames/"manifest.json").write_bytes(canonical(manifest));frames.rename(path)
    return manifest
