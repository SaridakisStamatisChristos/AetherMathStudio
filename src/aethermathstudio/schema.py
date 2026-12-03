"""Versioned strict scenes and model registry."""
from typing import Literal, Annotated
import math
import re
from pydantic import BaseModel, ConfigDict, Field, model_validator

Finite = Annotated[float, Field(strict=True,allow_inf_nan=False)]
Domain = tuple[Finite,Finite]
Expr = Annotated[str, Field(min_length=1,max_length=2048)]
ID = Annotated[str,Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")]
class Model(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False,frozen=True)
    @model_validator(mode="after")
    def domains(self):
        for k in type(self).model_fields:
            if k.endswith("_domain"):
                lo,hi=getattr(self,k)
                if not lo<hi or not math.isfinite(hi-lo) or max(abs(lo),abs(hi))>1e100: raise ValueError("Domain must be finite and increasing")
        return self

class Parameter(Model):
    name: str
    value: Finite
    min: Finite
    max: Finite
    step: Annotated[float,Field(gt=0,allow_inf_nan=False)]
    @model_validator(mode="after")
    def check(self):
        from .expression import RESERVED
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,31}",self.name) or self.name in RESERVED:
            raise ValueError("Invalid parameter name")
        if not self.min<=self.value<=self.max or self.min>=self.max or max(abs(self.min),abs(self.max))>1e100:
            raise ValueError("Invalid parameter range")
        return self

class View(Model):
    theme: Literal["midnight","paper","chalkboard","cinematic"]="midnight"
    grid: bool=True
    legend: bool=True
    axes: bool=True
    equal: bool=False
    azimuth: Annotated[float,Field(ge=-360,le=360)]=-60
    elevation: Annotated[float,Field(ge=-90,le=90)]=30
    annotations:tuple[Annotated[str,Field(max_length=180)],...]=Field(default=(),max_length=16)
    annotation_index:int=Field(default=0,ge=0,le=16)
    @model_validator(mode="after")
    def annotation_bounds(self):
        if self.annotation_index>len(self.annotations):raise ValueError("Annotation index outside list")
        return self

class Curves(Model):
    expressions: tuple[Expr,...]=Field(min_length=1,max_length=8)
    x_domain: Domain=(-6.283185307,6.283185307)
    samples: int=Field(default=1200,ge=3,le=20000)
class Parametric(Model):
    expressions: tuple[Expr,...]=Field(min_length=1,max_length=3)
    t_domain: Domain=(0,6.283185307179586)
    samples: int=Field(default=1000,ge=3,le=20000)
class Surface(Model):
    expressions: tuple[Expr,...]=Field(min_length=1,max_length=3)
    x_domain: Domain=(-3,3)
    y_domain: Domain=(-3,3)
    resolution: int=Field(default=120,ge=3,le=512)
    level: Finite=0
REGISTRY={"function_2d":(Curves,("x",),None),"parametric_2d":(Parametric,("t",),2),
          "parametric_3d":(Parametric,("t",),3),"polar":(Parametric,("t",),1),
          "implicit_2d":(Surface,("x","y"),1),"surface_3d":(Surface,("x","y"),1),
          "parametric_surface":(Surface,("u","v"),3)}

class SceneSpec(Model):
    schema_version: Literal[1]=1
    id: ID
    kind: str
    title: Annotated[str,Field(min_length=1,max_length=160)]
    parameters: tuple[Parameter,...]=Field(default=(),max_length=16)
    model: dict
    view: View=View()
    seed: int=Field(default=42,ge=0,le=2**32-1)
    description: Annotated[str,Field(max_length=4000)]=""
    @model_validator(mode="after")
    def check(self):
        from .expression import compile_expression
        if self.kind not in REGISTRY:
            from . import science, advanced, topology_lab, pde, discrete, authoring, extensions  # register domain models lazily
        if self.kind not in REGISTRY: raise ValueError("Unknown scene kind")
        names=tuple(p.name for p in self.parameters)
        if len(set(names))!=len(names): raise ValueError("Duplicate parameter")
        cls,variables,count=REGISTRY[self.kind]
        m=cls.model_validate(self.model)
        expr=getattr(m,"expressions",())
        if count is not None and len(expr)!=count: raise ValueError("Wrong expression count")
        if self.kind=="ode": variables=variables[:len(expr)+1]
        for e in expr: compile_expression(e,variables+names,self.kind=="complex")
        return self
    def typed_model(self): return REGISTRY[self.kind][0].model_validate(self.model)
    def env(self): return {p.name:p.value for p in self.parameters}

def validate_scene(raw):
    return SceneSpec.model_validate(raw)

class RenderSpec(Model):
    width: int=Field(default=1200,ge=320,le=4096)
    height: int=Field(default=720,ge=240,le=4096)
    dpi: int=Field(default=100,ge=72,le=300)
    transparent: bool=False
