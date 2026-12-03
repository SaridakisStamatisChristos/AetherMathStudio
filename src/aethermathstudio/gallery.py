"""Packaged editable scene fixtures."""
import json
from importlib.resources import files
from .schema import validate_scene
def presets():
    root=files("aethermathstudio").joinpath("examples")
    import importlib.util
    return [validate_scene(json.loads(p.read_text(encoding="utf-8"))) for p in sorted(root.iterdir(),key=lambda x:x.name) if p.name.endswith(".json") and (p.name!="persistence-square.json" or importlib.util.find_spec("ripser") is not None)]
