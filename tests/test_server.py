import time
from fastapi.testclient import TestClient
from aethermathstudio.server import create_app
from aethermathstudio.gallery import presets
def test_boundary_and_job(tmp_path):
    with TestClient(create_app(tmp_path),base_url="http://127.0.0.1:8765") as c:
        assert c.get("/api/health").status_code==200
        assert c.get("/api/health",headers={"Host":"evil.test"}).status_code==403
        assert c.get("/api/health",headers={"Origin":"http://evil.test"}).status_code==403
        assert c.post("/api/jobs",json={}).status_code==403
        h={"X-Aether-Token":c.get("/api/session").json()["token"]}
        scene=presets()[0].model_dump(mode="json")
        j=c.post("/api/jobs",json={"kind":"preview","scene":scene},headers=h)
        assert j.status_code==202,j.text
        id=j.json()["id"]
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            r=c.get("/api/jobs/"+id).json()
            if r["state"] not in ("queued","running"):break
            time.sleep(.1)
        assert r["state"]=="succeeded",r
        assert c.get("/api/jobs/"+id+"/artifacts/figure.png").content.startswith(b"\x89PNG")
        assert c.get("/api/jobs/"+id+"/artifacts/input.json").status_code==404
        assert c.post("/api/jobs/"+id+"/cancel",json={},headers=h).json()["state"]=="succeeded"
        assert c.post("/api/validate",json={**scene,"model":{"expressions":["__import__('os')"]}},headers=h).status_code==422

def test_strict_http_and_cancel(tmp_path):
    with TestClient(create_app(tmp_path),base_url="http://127.0.0.1:8765") as c:
        h={"X-Aether-Token":c.get("/api/session").json()["token"],"Content-Type":"application/json"}
        for raw in ('{"x":NaN}','{"x":1,"x":2}','{"x":1e999}'):
            assert c.post("/api/validate",content=raw,headers=h).status_code==400
        assert c.post("/api/validate",content=b"x"*1048577,headers=h).status_code==413
        scene={"id":"slow","title":"Slow","kind":"mandelbrot","model":{"x_domain":[-.1,.1],"y_domain":[-.1,.1],"width":512,"height":512,"iterations":5000}}
        j=c.post("/api/jobs",json={"kind":"preview","scene":scene},headers=h).json()["id"]
        deadline=time.monotonic()+15
        while c.get("/api/jobs/"+j).json()["state"]=="queued" and time.monotonic()<deadline:time.sleep(.02)
        assert c.get("/api/jobs/"+j).json()["state"]=="running"
        q=c.post("/api/jobs",json={"kind":"preview","scene":scene},headers=h).json()["id"]
        assert c.post("/api/jobs/"+q+"/cancel",json={},headers=h).json()["state"]=="cancelled"
        c.post("/api/jobs/"+j+"/cancel",json={},headers=h)
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            r=c.get("/api/jobs/"+j).json()
            if r["state"] not in ("queued","running"):break
            time.sleep(.05)
        assert r["state"]=="cancelled",r
        assert c.get("/api/jobs/"+j+"/artifacts/figure.png").status_code==404
