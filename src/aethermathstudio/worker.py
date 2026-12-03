"""Isolated worker for loopback jobs; accepts only validated JSON and owned job directory."""
import json,sys
from pathlib import Path
from .schema import validate_scene,RenderSpec
from .core import compute_scene,canonical
from .workflows import export_bytes,payload,finite_data,Sweep,Timeline,sweep,animate,artifact_info,provenance,sweep_plot
from .symbolic import symbolic

def sampled_rows(arrays):
    # Expose bounded, aligned actual coordinates from the numerical result.
    import numpy as np
    x=arrays.get("x")
    if x is None or x.ndim!=1:return None
    keys=[k for k in ("x","y0","y1","y2","y","z","slice","reconstruction","curvature") if k in arrays and arrays[k].shape==x.shape and not np.iscomplexobj(arrays[k])]
    if len(keys)<2:return None
    ids=np.linspace(0,len(x)-1,min(len(x),200),dtype=int)
    return {"indices":ids.tolist(),"columns":{k:finite_data(arrays[k][ids]) for k in keys}}

def run(root,raw):
    cancel=lambda:(root/"cancel").exists()
    kind=raw["kind"];artifacts={};summary={}
    def progress(done,total):
        tmp=root/"progress.tmp";tmp.write_bytes(canonical({"completed":done,"total":total}));tmp.replace(root/"progress.json")
    def write(name,data):
        if cancel():raise InterruptedError("Cancelled")
        p=root/name;p.write_bytes(data);artifacts[name]=artifact_info(p)
    if kind in ("preview","export","compute","timeline_preview"):
        s=Timeline.model_validate(raw["timeline"]).at(raw["time"]) if kind=="timeline_preview" else validate_scene(raw["scene"]);render=RenderSpec.model_validate(raw.get("render",{}))
        r=compute_scene(s,cancel=cancel)
        fmt=raw.get("format","png") if kind=="export" else ("json" if kind=="compute" else "png")
        write("figure."+fmt,export_bytes(s,r,fmt,render))
        if kind=="export":write("manifest.json",canonical(provenance(s,r,fmt,root/("figure."+fmt),render)))
        summary={"metrics":r.metrics,"diagnostics":r.diagnostics,"manifest":r.manifest,
          "samples":sampled_rows(r.arrays),"data":{k:finite_data(v.ravel()[:30]) for k,v in r.arrays.items()}}
    elif kind=="sweep":
        spec=Sweep.model_validate(raw["sweep"]);report=sweep(spec,cancel,progress)
        write("sweep.json",canonical(report))
        import csv,io
        b=io.StringIO();w=csv.writer(b);w.writerow(["index","value","status",*spec.metrics])
        for row in report["rows"]:w.writerow([row["index"],row["value"],row["status"],*(json.dumps(row["metrics"].get(k)) for k in spec.metrics)])
        write("sweep.csv",b.getvalue().encode());write("comparison.png",sweep_plot(report));summary=report
    elif kind=="animation":
        t=Timeline.model_validate(raw["timeline"])
        video=raw.get("video",True)
        path=root/("animation.mp4" if video else "frames")
        summary=animate(t,path,video,cancel,progress)
        if video:
            for p in (path,path.with_suffix(".mp4.json")):artifacts[p.name]=artifact_info(p)
        else:
            import zipfile
            with zipfile.ZipFile(root/"frames.zip","w",zipfile.ZIP_DEFLATED) as z:
                for p in sorted(path.iterdir()):z.write(p,p.name)
            artifacts["frames.zip"]=artifact_info(root/"frames.zip")
            for f in summary["frames"]:
                name=f["path"];artifacts[name]=artifact_info(path/name)
                (path/name).replace(root/name)
    elif kind=="symbolic":
        summary=symbolic(raw["expression"],raw.get("variable","x"),raw.get("operation","differentiate"),value=raw.get("value",1))
    else:raise ValueError("Unknown job type")
    if cancel():raise InterruptedError("Cancelled")
    (root/"result.json").write_bytes(canonical({"summary":summary,"artifacts":artifacts}))
if __name__=="__main__":
    root=Path(sys.argv[1])
    try:run(root,json.loads((root/"input.json").read_text(encoding="utf-8")))
    except InterruptedError:sys.exit(3)
    except Exception as e:
        (root/"error.txt").write_text(str(e)[:4000],encoding="utf-8");sys.exit(2)
