"""Claude Desktop: its settings file, and the stdin/stdout bridge without Blender."""

import importlib
import io
import json

import pytest

desktop = importlib.import_module("fpb.desktop")
bridge = importlib.import_module("fpb.mcpserver.bridge")
SERVER = {"command": "python", "args": ["-I", "bridge.py", "c.json"]}


def read(place):
    return json.loads((place / desktop.FILE).read_text(encoding="utf-8"))


def test_folders(tmp_path):
    env = {"APPDATA": str(tmp_path / "Roaming"), "LOCALAPPDATA": str(tmp_path / "Local")}
    assert desktop.folders("win32", env, tmp_path) == [tmp_path / "Roaming" / "Claude"]
    assert not desktop.installed(desktop.folders("win32", env, tmp_path))
    (tmp_path / "Local" / "Packages" / "Claude_abc").mkdir(parents=True)
    places = desktop.folders("win32", env, tmp_path)
    assert places[1] == tmp_path / "Local" / "Packages" / "Claude_abc" / "LocalCache" / "Roaming" / "Claude"
    assert desktop.installed(places)
    assert desktop.folders("darwin", {}, tmp_path)[0].parts[-2:] == ("Application Support", "Claude")


def test_add_keeps_everything(tmp_path):
    main, packaged = tmp_path / "a", tmp_path / "b"
    main.mkdir()
    (main / desktop.FILE).write_text('{"mcpServers": {"x": {"command": "é"}}, "k": 1}', encoding="utf-8-sig")
    assert len(desktop.add([main, packaged], SERVER)) == 2
    for place in (main, packaged):  # the new packaged copy starts from the documented file
        assert read(place) == {"mcpServers": {"x": {"command": "é"}, desktop.NAME: SERVER}, "k": 1}
    assert (main / (desktop.FILE + ".before-kiln")).exists()
    assert desktop.add([main, packaged], SERVER) == []


@pytest.mark.parametrize("text", ["{broken", "[]", '{"mcpServers": []}'])
def test_bad_file_is_left_alone(tmp_path, text):
    good, bad = tmp_path / "good", tmp_path / "bad"
    bad.mkdir()
    (bad / desktop.FILE).write_text(text)
    with pytest.raises(ValueError):
        desktop.add([good, bad], SERVER)
    assert (bad / desktop.FILE).read_text() == text and not good.exists()


def test_bridge_without_blender(tmp_path):
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "x"}},
                {"jsonrpc": "2.0", "id": 3, "method": "resources/list"}]
    out = io.BytesIO()
    bridge.main(str(tmp_path / "none.json"), io.BytesIO(b"junk\n" + b"".join(
        json.dumps(m).encode() + b"\n" for m in messages)), out)
    replies = {r["id"]: r for r in map(json.loads, out.getvalue().splitlines())}
    assert set(replies) == {1, 2, 3}
    assert replies[1]["result"]["protocolVersion"] and replies[2]["result"]["isError"]
    assert replies[3]["error"]["code"] == -32601


def test_long_waits_are_shortened():
    def wait(name, **arguments):
        message = {"method": "tools/call", "params": {"name": name, "arguments": arguments}}
        return bridge.shorten_wait(message)["params"]["arguments"].get("wait")

    assert wait("generate") == bridge.MAX_WAIT and wait("assets", wait=600) == bridge.MAX_WAIT
    assert wait("generate", wait=5) == 5 and wait("scene_summary") is None
