"""Versioned resumable experiments. Local trusted output directory, no HTTP paths."""
from pathlib import Path
import math,os
from pydantic import Field,model_validator
from .schema import Model,SceneSpec,Finite
from .workflows import Sweep,sweep,estimate_work
from .core import canonical,digest
from .projects import atomic_write,read_json
from . import __version__

class Experiment(Model):
    scene:SceneSpec
    parameter:str
    values:tuple[Finite,...]=Field(min_length=1,max_length=1000)
    metrics:tuple[str,...]=Field(default=("min","max","mean"),min_length=1,max_length=20)
    continue_on_error:bool=False
    @model_validator(mode="after")
    def check(self):
        p=next((x for x in self.scene.parameters if x.name==self.parameter),None)
        if p is None or any(not p.min<=v<=p.max for v in self.values):raise ValueError("Invalid experiment values")
        if len(set(self.metrics))!=len(self.metrics):raise ValueError("Duplicate metrics")
        if estimate_work(self.scene)*len(self.values)>10_000_000_000:raise ValueError("Experiment work budget")
        return self

def run_experiment(spec,root,resume=False,cancel=lambda:False,progress=lambda done,total:None):
    spec=Experiment.model_validate(spec.model_dump(mode="json") if isinstance(spec,Experiment) else spec)
    root=Path(root)
    if root.is_symlink():raise ValueError("Checkpoint root must not be a symlink")
    if resume:
        if not root.is_dir():raise ValueError("Resume directory not found")
    else:root.mkdir(parents=True,exist_ok=False)
    root=root.resolve();lock=root/".running"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        with os.fdopen(fd,"w") as f:f.write(str(os.getpid()))
        import numpy,scipy,sympy,platform
        identity={"schema":1,"engine":__version__,"python":platform.python_version(),"numpy":numpy.__version__,"scipy":scipy.__version__,"sympy":sympy.__version__,"platform":platform.platform(),"spec":spec.model_dump(mode="json")}
        signature=digest(identity)
        header={"identity":identity,"sha256":signature}
        path=root/"experiment.json"
        if resume:
            if path.is_symlink() or read_json(path)!=header:raise ValueError("Checkpoint spec/environment mismatch")
        else:atomic_write(path,canonical(header))
        expected={f"run_{i:04d}.json" for i in range(len(spec.values))}
        if any(p.name not in expected for p in root.glob("run_*.json")):raise ValueError("Unexpected checkpoint rows")
        rows=[]
        for i,v in enumerate(spec.values):
            if cancel():raise InterruptedError("Cancelled; completed checkpoints retained")
            p=root/f"run_{i:04d}.json"
            if p.is_symlink():raise ValueError("Symlink checkpoint rejected")
            if p.exists():
                entry=read_json(p);row=entry.get("row")
                if entry.get("experiment")!=signature or entry.get("sha256")!=digest(row) or row.get("index")!=i or row.get("value")!=v:
                    raise ValueError(f"Corrupt checkpoint row {i}")
            else:
                one=Sweep(scene=spec.scene,parameter=spec.parameter,values=[v],metrics=spec.metrics,continue_on_error=spec.continue_on_error)
                row=sweep(one,cancel)["rows"][0];row["index"]=i
                atomic_write(p,canonical({"experiment":signature,"row":row,"sha256":digest(row)}))
            rows.append(row);progress(i+1,len(spec.values))
        report={"schema":1,"experiment_sha256":signature,"rows":rows}
        p=root/"report.json"
        if p.is_symlink():raise ValueError("Symlink report rejected")
        if p.exists():
            if read_json(p)!=report:raise ValueError("Existing report differs from checkpoints")
        else:atomic_write(p,canonical(report))
        return report
    finally:
        lock.unlink(missing_ok=True)
