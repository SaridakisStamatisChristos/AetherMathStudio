"""Declarative, non-executable extension API over the trusted scene registry."""
from pydantic import Field,model_validator
from .schema import Model,ID,REGISTRY,validate_scene
from .core import SceneResult,compute_scene

class Extension(Model):
    extension_version:int=Field(default=1,ge=1,le=1)
    name:ID
    base_scene:dict
    bindings:dict[str,str]=Field(default_factory=dict,max_length=16)
    @model_validator(mode="before")
    @classmethod
    def guard(cls,raw):
        if isinstance(raw,dict):
            base=raw.get("base_scene")
            if not isinstance(base,dict) or base.get("kind") in ("extension","panels"):raise ValueError("Extensions cannot recursively compose scenes")
        return raw
    @model_validator(mode="after")
    def check(self):
        from .workflows import estimate_work
        s=validate_scene(self.base_scene);target={p.name for p in s.parameters}
        if set(self.bindings.values())-target or len(set(self.bindings.values()))!=len(self.bindings):raise ValueError("Unknown or duplicate extension binding")
        if estimate_work(s)>50_000_000:raise ValueError("Extension work budget")
        return self

def expand(scene):
    m=scene.typed_model();raw=validate_scene(m.base_scene).model_dump(mode="json")
    params={p.name:p.value for p in scene.parameters}
    if set(params)!=set(m.bindings):raise ValueError("Extension parameters must exactly match declared bindings")
    for p in raw["parameters"]:
        for source,target in m.bindings.items():
            if p["name"]==target:p["value"]=params[source]
    raw["view"]=scene.view.model_dump(mode="json");raw["seed"]=scene.seed
    return validate_scene(raw)

def compute(s,cancel):
    inner=expand(s);r=compute_scene(inner,cancel=cancel)
    return SceneResult(s.kind,s.title,r.arrays,"declarative extension over "+r.method,r.diagnostics,
      {"extension":s.typed_model().name,"inner_kind":inner.kind,"result":r.metrics,"inner_manifest":r.manifest},children=((r,inner.view),))

REGISTRY["extension"]=(Extension,(),None)
HANDLERS={"extension":compute}
