"""Install the built wheel into a separate environment, then test natural invocation."""
import json,subprocess,sys,tempfile,venv,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
evidence=root/"evidence";evidence.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp);venv.EnvBuilder(with_pip=True).create(path/"venv")
    py=path/"venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    wheel=next((root/"dist").glob("*.whl"))
    subprocess.run([str(py),"-m","pip","install","-c",str(root/"requirements.lock"),str(wheel)],check=True,cwd=path)
    def run(*args):
        return subprocess.check_output([str(py),"-m","aethermathstudio",*map(str,args)],cwd=path,text=True)
    doctor=json.loads(run("doctor"));run("validate",root/"examples/harmonics.json")
    out=path/"test.png";run("render",root/"examples/harmonics.json","--output",out,"--width",640,"--height",480)
    assert out.read_bytes().startswith(b"\x89PNG")
    subprocess.run([str(py),"-c","from importlib.resources import files; from aethermathstudio.gallery import presets; assert len(presets())>=24; assert files('aethermathstudio').joinpath('web/index.html').is_file()"],cwd=path,check=True)
    (evidence/"wheel-smoke.json").write_text(json.dumps(doctor,indent=2),encoding="utf-8")
    (evidence/"wheel-smoke.png").write_bytes(out.read_bytes())
