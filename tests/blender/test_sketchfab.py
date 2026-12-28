"""Sketchfab: search, filters, import at the 3D cursor, credits (fake API, no network, no token)."""

import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import harness  # noqa: E402
from fakes import CHAIR, LAMP, fake_sketchfab, sketchfab_calls  # noqa: E402


def test():
    harness.enable()
    os.environ.pop("SKETCHFAB_API_TOKEN", None)
    prefs, net = harness.module(".prefs"), harness.module(".net")
    harness.module(".providers.sketchfab").request_json = fake_sketchfab
    fake, downloads = harness.fake_download(*harness.fixture_files()), []

    def download(url, dest, timeout=300):
        downloads.append(url)
        return fake(url, dest, timeout)

    net.download = download
    scene = bpy.context.scene
    props = scene.free_plugin

    props.sf_query = "chair"
    bpy.ops.freeplugin.sketchfab_search()
    harness.wait()
    harness.check("search lists models", [r.asset_id for r in props.sf_results] == [CHAIR, LAMP])
    harness.check("author, license and size", (props.sf_results[0].author, props.sf_results[0].license,
                                               props.sf_results[0].faces) == ("Amina", "CC Attribution", 1200))
    harness.check("no token sent to search", not sketchfab_calls[-1][1])
    props.sf_games, props.sf_faces = True, "20K"
    bpy.ops.freeplugin.sketchfab_search()
    harness.wait()
    harness.check("NonCommercial hidden for games", [r.asset_id for r in props.sf_results] == [CHAIR])
    harness.check("Roblox limit sent", "max_face_count=20000" in sketchfab_calls[-1][0], sketchfab_calls[-1])

    def refused(**kwargs):
        try:
            return "CANCELLED" in bpy.ops.freeplugin.sketchfab_import(**kwargs)
        except RuntimeError as error:  # an ERROR report raises when called from Python
            return str(error)

    harness.check("no token: refused", "API token" in str(refused(asset_id=CHAIR)))
    bpy.context.preferences.addons[harness.MODULE].preferences.sketchfab_token = "sf-token"
    harness.check("bad id: refused", "Not a Sketchfab" in str(refused(asset_id="../../etc")))

    scene.cursor.location = (3, 4, 5)
    before = set(bpy.data.objects)
    bpy.ops.freeplugin.sketchfab_import(asset_id=CHAIR)
    done = harness.wait()
    new = [o for o in bpy.data.objects if o not in before]
    harness.check("imported", done and done[0].state == "done" and len(new) == 1, done and done[0].detail)
    sent = [headers for url, headers in sketchfab_calls if url.endswith("/download")]
    harness.check("token sent to the download endpoint", sent == [{"Authorization": "Token sf-token"}], sent)
    bpy.context.view_layer.update()
    # The fixture is a 2 m cube: standing on the cursor puts its centre 1 m above.
    harness.check("stands on the 3D cursor", (new[0].matrix_world.translation - scene.cursor.location).z > 0.99
                  and abs(new[0].matrix_world.translation.x - 3) < 1e-3, new[0].matrix_world.translation)
    harness.check("credit kept on the object", "Amina" in new[0]["sketchfab_credit"]
                  and "CC Attribution" in new[0]["sketchfab_credit"])

    bpy.ops.freeplugin.sketchfab_import(asset_id=CHAIR)
    harness.wait()
    folder = prefs.output_dir("sketchfab")
    harness.check("second import reuses the file", len(downloads) == 1, downloads)
    harness.check("credited once", (folder / "CREDITS.txt").read_text().count("Amina") == 1)
    harness.check("only the model and the credits on disk",
                  sorted(p.name for p in folder.iterdir()) == ["CREDITS.txt", f"{CHAIR}.glb"])


harness.run(test)
