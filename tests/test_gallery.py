from aethermathstudio.gallery import presets
from aethermathstudio.core import compute_scene
from aethermathstudio.render import render_scene
from aethermathstudio.schema import RenderSpec
def test_gallery():
    scenes=presets();assert len(scenes)>=24
    for s in scenes:
        r=compute_scene(s)
        assert render_scene(r,s.view,RenderSpec(width=480,height=320)).startswith(b"\x89PNG"),s.id
