"""Versioned JSON project storage with atomic replacement and local-root checks."""
import json,os,tempfile
from pathlib import Path
from pydantic import Field,model_validator
from typing import Literal
from .schema import Model,SceneSpec,ID
from .core import canonical

class Project(Model):
    schema_version:Literal[1]=1
    id:ID
    title:str=Field(min_length=1,max_length=160)
    scenes:tuple[SceneSpec,...]=Field(min_length=1,max_length=100)
    active_scene:ID
    timelines:dict[str,dict]=Field(default_factory=dict,max_length=100)
    @model_validator(mode="after")
    def check(self):
        ids=[s.id for s in self.scenes]
        if len(set(ids))!=len(ids) or self.active_scene not in ids:raise ValueError("Invalid project scene IDs")
        from .workflows import Timeline
        for key,raw in self.timelines.items():
            if key not in ids:raise ValueError('Timeline references unknown scene')
            t=Timeline.model_validate(raw)
            if t.scene.id!=key:raise ValueError('Timeline scene ID mismatch')
        return self

def read_json(path,limit=10*1024*1024):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError("Duplicate JSON key")
            d[k]=v
        return d
    with open(path,"rb") as f:raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError("JSON file too large")
    def invalid(x):raise ValueError("Nonfinite JSON constant")
    data=json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
    canonical(data)
    return data
def atomic_write(path,data,overwrite=False):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_symlink():raise ValueError("Symlink destination rejected")
    fd,name=tempfile.mkstemp(prefix=".aether-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        if overwrite:os.replace(name,path)
        else:
            # Atomic publication without replacing an existing name.
            os.link(name,path);os.unlink(name)
    finally:
        if os.path.exists(name):os.unlink(name)
    return path

class ProjectStore:
    def __init__(self,root):
        self.root=Path(root).resolve();self.root.mkdir(parents=True,exist_ok=True)
    def path(self,id):
        import re
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}",id):raise ValueError("Invalid project ID")
        p=self.root/(id+".json")
        if p.is_symlink() or p.resolve().parent!=self.root:raise ValueError("Project path rejected")
        return p
    def save(self,project,overwrite=False):
        p=Project.model_validate(project)
        return atomic_write(self.path(p.id),canonical(p.model_dump(mode="json")),overwrite)
    def load(self,id):return Project.model_validate(read_json(self.path(id)))
    def list(self):return sorted(p.stem for p in self.root.glob("*.json") if not p.is_symlink())
