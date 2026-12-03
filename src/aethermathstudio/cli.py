"""CLI and headless workflows."""
import argparse,json,sys,shutil
from pathlib import Path
from . import __version__
from .schema import validate_scene,RenderSpec
from .core import canonical,compute_scene
from .projects import read_json,atomic_write
from .workflows import export,Timeline,Sweep,animate,publish_sweep

def main(argv=None):
    p=argparse.ArgumentParser(prog="aethermath");p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("doctor")
    v=sub.add_parser("validate");v.add_argument("scene")
    for cmd in ("render","compute","animate","sweep","aetherlife","experiment","expand","handoff"):
        c=sub.add_parser(cmd);c.add_argument("scene");c.add_argument("--output",required=True)
        if cmd=="render":
            c.add_argument("--format",choices=["png","svg","pdf","csv","json","npz"],default="png")
            c.add_argument("--width",type=int,default=1200);c.add_argument("--height",type=int,default=720)
            c.add_argument("--dpi",type=int,default=100);c.add_argument("--transparent",action="store_true")
        if cmd=="animate":c.add_argument("--frames",action="store_true")
        if cmd=="experiment":c.add_argument("--resume",action="store_true")
    s=sub.add_parser("serve");s.add_argument("--host",default="127.0.0.1");s.add_argument("--port",type=int,default=8765)
    s.add_argument("--root",default=str(Path.home()/".aethermathstudio"))
    a=p.parse_args(argv)
    try:
        if a.cmd=="doctor":
            import importlib.metadata as md
            from tempfile import TemporaryDirectory
            root=Path.home()/".aethermathstudio"
            writable={}
            for name in ("projects","outputs"):
                try:
                    p=root/name;p.mkdir(parents=True,exist_ok=True)
                    with TemporaryDirectory(dir=p):pass
                    writable[name]={"path":str(p),"writable":True}
                except OSError as e:writable[name]={"path":str(p),"writable":False,"error":str(e)}
            from .acceleration import capabilities
            print(json.dumps({"acceleration":capabilities(),"roots":writable,"version":__version__,"python":sys.version,"renderer":"Matplotlib/Agg CPU",
               "dependencies":{k:md.version(k) for k in ("numpy","scipy","sympy","matplotlib","fastapi","pydantic","uvicorn")},
               "ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe")},indent=2));return 0
        if a.cmd=="serve":
            if a.host not in ("127.0.0.1","localhost"):raise ValueError("Only IPv4 loopback is supported")
            import uvicorn
            from .server import create_app
            uvicorn.run(create_app(Path(a.root),a.port),host="127.0.0.1",port=a.port);return 0
        raw=read_json(a.scene)
        if a.cmd=="experiment":
            from .research import run_experiment
            result=run_experiment(raw,a.output,a.resume)
        elif a.cmd=="animate":result=animate(Timeline.model_validate(raw),a.output,not a.frames)
        elif a.cmd=="sweep":result=publish_sweep(Sweep.model_validate(raw),a.output)
        else:
            s=validate_scene(raw)
            if a.cmd=="validate":print(canonical(s.model_dump(mode="json")).decode());return 0
            if a.cmd=="handoff":
                from .interop import handoff
                result=handoff(s,a.output)
            elif a.cmd=="expand":
                from .extensions import expand
                atomic_write(a.output,canonical(expand(s).model_dump(mode="json")));result={}
            elif a.cmd=="aetherlife":
                from .discrete import aetherlife_checkpoint
                atomic_write(a.output,aetherlife_checkpoint(s,compute_scene(s)))
                result={}
            elif a.cmd=="compute":result=export(s,"json",a.output)
            else:result=export(s,a.format,a.output,RenderSpec(width=a.width,height=a.height,dpi=a.dpi,transparent=a.transparent))
        print(json.dumps({"status":"success","output":a.output}));return 0
    except KeyboardInterrupt:
        print("Interrupted; completed checkpoints retained",file=sys.stderr);return 130
    except (ValueError,OSError,RuntimeError,ImportError) as e:
        print(str(e),file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
