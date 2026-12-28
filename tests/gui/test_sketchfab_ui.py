"""Assets › Sketchfab in the viewport bar: pick the source, filter, search, click a model."""

import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from fakes import CHAIR, LAMP, fake_sketchfab  # noqa: E402
from sim import check, click, key, module, rect, run, type_text, until  # noqa: E402

REPORT = sys.argv[-2]
os.environ.pop("SKETCHFAB_API_TOKEN", None)
bar = module(".overlay")
module(".providers.sketchfab").request_json = fake_sketchfab
imported = []


def props():
    return bpy.context.scene.free_plugin


def on_screen(hit_id):
    try:
        return bool(rect(hit_id))
    except LookupError:
        return False


def fake_import():
    """The import itself is covered in tests/blender; here, that the click reaches it."""
    prefs = bpy.context.preferences.addons[module().__name__].preferences
    prefs.sketchfab_token = "sf-token"

    def download(url, dest, timeout=300):
        imported.append(url)
        raise module(".net").ApiError("stopped by the test")

    module(".net").download = download


run([
    lambda: click(rect("pill")),
    lambda: click(rect("tab:assets")),
    lambda: click(rect("source")),
    lambda: key("S"),
    lambda: check("source menu → Sketchfab", props().assets_source == "SKETCHFAB", props().assets_source),
    lambda: check("banner asks for the token", "Sketchfab API token" in bar._banner(bpy.context, "assets")[0]),
    lambda: click(rect("text")),
    lambda: type_text("chair"),
    lambda: key("RET"),
    until(lambda: len(props().sf_results) == 2),
    lambda: check("search works without a token", on_screen(f"asset:{CHAIR}") and on_screen(f"asset:{LAMP}")),
    lambda: click(rect(f"asset:{CHAIR}")),
    lambda: check("no token: notice, nothing started", "API token" in bar.state.notice[0]
                  and not any(t.label.startswith("Sketchfab model") for t in module(".tasks").TASKS), bar.state.notice),
    lambda: click(rect("model")),
    lambda: key("L"),
    lambda: check("menu → licenses for games", props().sf_games and "for games" in bar._model_label(
        bpy.context, "assets")),
    lambda: click(rect("generate")),
    until(lambda: len(props().sf_results) == 1),
    lambda: check("NonCommercial model gone", not on_screen(f"asset:{LAMP}")),
    fake_import,
    lambda: None,
    lambda: check("token set: no banner", bar._banner(bpy.context, "assets") is None),
    lambda: click(rect(f"asset:{CHAIR}")),
    until(lambda: bool(imported)),
    lambda: check("click downloads the model", imported == ["https://x/chair.glb?signature=1"], imported),
], REPORT)
