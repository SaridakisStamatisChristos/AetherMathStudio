"""Local-only HTTP workbench. Trusted OS user, hostile remote websites/imports."""
from contextlib import asynccontextmanager
from pathlib import Path
from importlib.resources import files
import json,secrets
from typing import Literal
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import FileResponse,JSONResponse,Response
from pydantic import Field,model_validator
from .schema import Model,SceneSpec,RenderSpec
from .workflows import Sweep,Timeline
from .projects import ProjectStore,Project
from .gallery import presets
from .jobs import Jobs
from .expression import compile_expression

class JobRequest(Model):
    kind:Literal["preview","export","compute","sweep","animation","symbolic","timeline_preview"]
    scene:SceneSpec|None=None
    render:RenderSpec=RenderSpec(width=1000,height=620)
    format:Literal["png","svg","pdf","csv","json","npz"]="png"
    sweep:Sweep|None=None
    timeline:Timeline|None=None
    video:bool=True
    time:float=Field(default=0,ge=0,allow_inf_nan=False)
    expression:str|None=Field(default=None,max_length=2048)
    variable:str="x"
    operation:Literal["simplify","differentiate","integrate","substitute"]="differentiate"
    @model_validator(mode="after")
    def check(self):
        if self.kind in ("preview","export","compute") and self.scene is None:raise ValueError("Scene required")
        if self.kind=="sweep" and self.sweep is None:raise ValueError("Sweep required")
        if self.kind in ("animation","timeline_preview") and self.timeline is None:raise ValueError("Timeline required")
        if self.kind=="symbolic":
            if self.expression is None:raise ValueError("Expression required")
            compile_expression(self.expression,(self.variable,))
        return self

def create_app(root,port=8765):
    root=Path(root);store=ProjectStore(root/"projects")
    # Unique directory per server session: stale jobs never masquerade as current jobs.
    jobs=Jobs(root/"jobs"/secrets.token_hex(12));token=secrets.token_urlsafe(32)
    hosts={f"127.0.0.1:{port}",f"localhost:{port}"}
    origins={"http://"+h for h in hosts}
    @asynccontextmanager
    async def lifespan(app):
        yield
        jobs.close()
    app=FastAPI(title="AetherMathStudio",docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    @app.middleware("http")
    async def boundary(request:Request,call_next):
        if request.headers.get("host") not in hosts:return JSONResponse({"error":"Invalid Host"},403)
        if request.headers.get("origin") and request.headers["origin"] not in origins:return JSONResponse({"error":"Invalid Origin"},403)
        if request.method not in ("GET","HEAD"):
            if request.headers.get("x-aether-token")!=token:return JSONResponse({"error":"Invalid session token"},403)
            if request.headers.get("content-type","").split(";")[0]!="application/json":return JSONResponse({"error":"Expected JSON"},415)
            data=bytearray()
            async for chunk in request.stream():
                data.extend(chunk)
                if len(data)>1048576:return JSONResponse({"error":"Request body limit"},413)
            async def receive():return {"type":"http.request","body":bytes(data),"more_body":False}
            request=Request(request.scope,receive)
        response=await call_next(request)
        response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Cache-Control"]="no-store"
        return response
    @app.get("/")
    def index():return Response(files("aethermathstudio").joinpath("web/index.html").read_bytes(),media_type="text/html")
    @app.get("/app.js")
    def js():return Response(files("aethermathstudio").joinpath("web/app.js").read_bytes(),media_type="application/javascript")
    @app.get("/style.css")
    def css():return Response(files("aethermathstudio").joinpath("web/style.css").read_bytes(),media_type="text/css")
    @app.get("/api/health")
    def health():return {"status":"ok","renderer":"CPU / Agg"}
    @app.get("/api/session")
    def session():return {"token":token}
    @app.get("/api/presets")
    def gallery():return [s.model_dump(mode="json")|{"model":s.typed_model().model_dump(mode="json")} for s in presets()]
    @app.get("/api/capabilities")
    def capabilities():
        import shutil
        return {"ffmpeg":bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),"formats":["png","svg","pdf","csv","json","npz"],"queue_limit":4}
    @app.post("/api/validate")
    def validate(scene:SceneSpec):return scene.model_dump(mode="json")
    @app.post("/api/jobs",status_code=202)
    def submit(job:JobRequest):
        try:return jobs.submit(job.model_dump(mode="json",exclude_none=True))
        except RuntimeError as e:raise HTTPException(429,str(e)) from e
    @app.get("/api/jobs/{id}")
    def status(id:str):
        try:return jobs.get(id)
        except KeyError:raise HTTPException(404,"Unknown job")
    @app.post("/api/jobs/{id}/cancel")
    def cancel(id:str):
        try:return jobs.cancel(id)
        except KeyError:raise HTTPException(404,"Unknown job")
    @app.get("/api/jobs/{id}/artifacts/{name}")
    def artifact(id:str,name:str):
        try:p=jobs.artifact(id,name)
        except KeyError:raise HTTPException(404,"Unknown artifact")
        return FileResponse(p)
    @app.get("/api/projects")
    def projects():return store.list()
    @app.get("/api/projects/{id}")
    def load(id:str):
        try:return store.load(id)
        except FileNotFoundError:raise HTTPException(404,"Unknown project")
        except ValueError as e:raise HTTPException(400,str(e))
    @app.post("/api/projects",status_code=201)
    def save(project:Project):
        try:store.save(project)
        except FileExistsError:raise HTTPException(409,"Project already exists")
        except ValueError as e:raise HTTPException(400,str(e))
        return {"id":project.id}
    @app.put("/api/projects/{id}")
    def update(id:str,project:Project):
        if id!=project.id:raise HTTPException(400,"Project ID mismatch")
        try:store.save(project,True)
        except ValueError as e:raise HTTPException(400,str(e))
        return {"id":id}
    return app
