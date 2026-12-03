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
            def ready(previous=None):
                page.wait_for_function("""prev => {const i=document.querySelector('#plot');return document.querySelector('#status').textContent==='succeeded' && i.complete && i.naturalWidth>0 && (!prev || i.getAttribute('src')!==prev)}""",arg=previous,timeout=90000)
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
            page.locator("#save").click();page.wait_for_function("document.querySelector('#dirty').textContent==='Saved'")
            selected=page.locator("#projects option").nth(1).get_attribute("value")
            page.reload();ready();page.locator("#projects").select_option(selected);ready()
            page.wait_for_function("document.querySelector('#dirty').textContent==='Saved'")
            assert page.get_by_label("Expression 1",exact=True).input_value()=="a*cos(x)"
            page.get_by_role("button",name="Experiment",exact=True).click()
            page.get_by_role("button",name="Run sweep",exact=True).click()
            page.wait_for_function("document.querySelector('#status').textContent==='succeeded'",timeout=90000)
            assert page.get_by_text("sweep.csv",exact=True).is_visible()
            page.get_by_role("button",name="Timeline",exact=True).click()
            page.get_by_role("button",name="Preview time",exact=True).click()
            page.wait_for_function("document.querySelector('#stale').textContent.includes('Timeline preview')",timeout=90000)
            page.get_by_role("button",name="Export",exact=True).click()
            page.get_by_label("Width",exact=True).fill("640");page.get_by_label("Height",exact=True).fill("480")
            page.get_by_role("button",name="Export artifact",exact=True).click()
            page.wait_for_function("document.querySelector('#status').textContent==='succeeded'",timeout=90000)
            with page.expect_download() as download:page.get_by_role("link",name="figure.png",exact=True).click()
            download.value.save_as(evidence/"browser-export.png")
            for title,name in [("Gaussian surface","02-surface"),("Lorenz attractor","03-dynamics"),("Mandelbrot escape times","04-fractal"),("Möbius strip","05-topology"),("Normal distribution","06-probability")]:
                page.locator(".gallery-item").get_by_text(title,exact=True).click()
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
            page.wait_for_function("document.querySelector('#status').textContent.includes('Forbidden')",timeout=30000)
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
