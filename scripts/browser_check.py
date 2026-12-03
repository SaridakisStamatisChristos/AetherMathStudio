"""Launch real local app and exercise user flows in Chromium."""
import json,os,subprocess,sys,tempfile,time,socket,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
evidence=Path("evidence");evidence.mkdir(exist_ok=True)
with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
base=f"http://127.0.0.1:{port}"
with tempfile.TemporaryDirectory() as root,open(evidence/"server.log","w",encoding="utf-8") as log:
    proc=subprocess.Popen([sys.executable,"-m","aethermathstudio","serve","--port",str(port),"--root",root],stdout=log,stderr=log)
    try:
        until=time.monotonic()+30
        while True:
            try:
                with urllib.request.urlopen(base+"/api/health",timeout=1) as r:
                    if r.status==200:break
            except OSError:
                if time.monotonic()>until:raise RuntimeError("Server startup deadline")
                time.sleep(.2)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            page=browser.new_page(viewport={"width":1366,"height":768},accept_downloads=True)
            errors=[];external=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if not r.url.startswith(base) and not r.url.startswith("blob:") else None)
            page.on("dialog",lambda d:d.accept())
            page.goto(base)
            def wait(predicate,timeout=90000):
                deadline=time.monotonic()+timeout/1000
                while time.monotonic()<deadline:
                    if predicate():return
                    page.wait_for_timeout(100)
                raise AssertionError("Browser state timeout: "+page.locator("#status").inner_text())
            def ready(previous=None):
                wait(lambda: page.locator("#status").inner_text()=="succeeded" and page.evaluate("document.querySelector(\'#plot\').complete && document.querySelector(\'#plot\').naturalWidth>0") and (previous is None or page.locator("#plot").get_attribute("src")!=previous))
            ready();assert page.locator("#title").inner_text()=="Harmonic superposition"
            page.screenshot(path=str(evidence/"01-functions-1366.png"),full_page=True)
            old=page.locator("#plot").get_attribute("src")
            page.get_by_label("Expression 1",exact=True).fill("a*cos(x)")
            page.get_by_label("Expression 1",exact=True).press("Tab")
            assert page.locator("#stale").is_visible()
            page.locator("#apply").click();ready(old)
            old=page.locator("#plot").get_attribute("src")
            slider=page.get_by_role("slider",name="a",exact=True);slider.focus();slider.press("End")
            ready(old)
            page.locator("#save").click();wait(lambda: page.locator("#dirty").inner_text()=="Saved")
            selected=page.locator("#projects option").nth(1).get_attribute("value")
            page.reload();ready();old=page.locator("#plot").get_attribute("src");page.locator("#projects").select_option(selected);ready(old)
            wait(lambda: page.locator("#dirty").inner_text()=="Saved")
            assert page.get_by_label("Expression 1",exact=True).input_value()=="a*cos(x)"
            page.get_by_role("button",name="Experiment",exact=True).click()
            page.get_by_role("button",name="Run sweep",exact=True).click()
            wait(lambda: page.locator("#status").inner_text()=="succeeded")
            assert page.get_by_text("sweep.csv",exact=True).is_visible()
            assert page.get_by_alt_text("Recorded sweep metrics").is_visible()
            old=page.locator("#plot").get_attribute("src");page.locator("#apply").click();ready(old)
            page.get_by_role("button",name="Data",exact=True).click()
            sample=page.get_by_role("slider",name="Sample index");assert sample.is_visible();sample.focus();sample.press("End")
            assert "array_index" in page.locator("#panel").inner_text()
            page.get_by_role("button",name="Timeline",exact=True).click()
            tracks=[{"property":"a","keyframes":[{"time":0,"value":0},{"time":.5,"value":2},{"time":1,"value":1}]},{"property":"view.azimuth","keyframes":[{"time":0,"value":-60},{"time":1,"value":60}]}]
            page.get_by_label("Seconds",exact=True).fill("1");page.get_by_label("FPS",exact=True).fill("4")
            page.get_by_label("Keyframe tracks",exact=False).fill(json.dumps(tracks))
            page.get_by_role("button",name="Save timeline",exact=True).click()
            wait(lambda: "Timeline saved" in page.locator("#status").inner_text())
            page.locator("#save").click();wait(lambda: page.locator("#dirty").inner_text()=="Saved")
            page.reload();ready();old=page.locator("#plot").get_attribute("src");page.locator("#projects").select_option(selected);ready(old)
            page.get_by_role("button",name="Timeline",exact=True).click()
            assert json.loads(page.get_by_label("Keyframe tracks",exact=False).input_value())==tracks
            page.get_by_role("button",name="PNG sequence",exact=True).click()
            wait(lambda: page.locator("#status").inner_text()=="succeeded")
            frame=page.get_by_alt_text("Rendered timeline frame");assert frame.is_visible()
            fs=page.get_by_role("slider",name="Frame",exact=True);fs.focus();fs.press("End")
            assert frame.get_attribute("src").endswith("frame_000003.png")
            page.screenshot(path=str(evidence/"09-timeline-playback.png"),full_page=True)
            page.get_by_role("button",name="Preview time",exact=True).click()
            wait(lambda: "Timeline preview" in page.locator("#stale").inner_text())
            page.get_by_role("button",name="Export",exact=True).click()
            page.get_by_label("Width",exact=True).fill("640");page.get_by_label("Height",exact=True).fill("480")
            page.get_by_role("button",name="Export artifact",exact=True).click()
            wait(lambda: page.locator("#status").inner_text()=="succeeded")
            with page.expect_download() as download:page.get_by_role("link",name="figure.png",exact=True).click()
            download.value.save_as(evidence/"browser-export.png")
            assert page.get_by_role("link",name="manifest.json",exact=True).is_visible()
            for title,name in [("Gaussian surface","02-surface"),("Lorenz attractor","03-dynamics"),("Mandelbrot escape times","04-fractal"),("Möbius strip","05-topology"),("Normal distribution","06-probability")]:
                page.get_by_role("button",name=title,exact=True).click()
                old=page.locator("#plot").get_attribute("src")
                page.locator("#apply").click();ready(old)
                page.get_by_role("button",name="Diagnostics",exact=True).click()
                page.screenshot(path=str(evidence/(name+"-1366.png")),full_page=True)
                if title=="Gaussian surface":
                    old=page.locator("#plot").get_attribute("src")
                    page.get_by_label("azimuth",exact=True).fill("30");page.get_by_label("azimuth",exact=True).press("Tab")
                    page.locator("#apply").click();ready(old)
            page.set_viewport_size({"width":1024,"height":768})
            page.screenshot(path=str(evidence/"07-workspace-1024.png"),full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            page.get_by_role("button",name="New",exact=True).click();ready()
            page.get_by_label("Expression 1",exact=True).fill("__import__('os')")
            page.get_by_label("Expression 1",exact=True).press("Tab");page.locator("#apply").click()
            wait(lambda: "Forbidden" in page.locator("#status").inner_text(),30000)
            assert page.locator("#stale").is_visible()
            page.screenshot(path=str(evidence/"08-error-state.png"),full_page=True)
            assert not errors,errors
            assert not external,external
            (evidence/"browser-result.json").write_text(json.dumps({"viewport_sizes":[[1366,768],[1024,768]],"page_errors":errors,"external_requests":external,"browser":browser.version,"journey":"gallery, expression edit, slider, save, reopen, sweep, timeline preview, export, camera, invalid input"},indent=2),encoding="utf-8")
            browser.close()
    finally:
        proc.terminate()
        try:proc.wait(timeout=15)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
