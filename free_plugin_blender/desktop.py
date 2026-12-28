"""Adds the Free Plugin MCP server to Claude Desktop's settings file. No bpy."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

NAME = "blender-kiln"
FILE = "claude_desktop_config.json"


def folders(platform=sys.platform, env=os.environ, home=None):
    """Folders where Claude Desktop may keep its settings, on this computer.

    On Windows, the packaged app (MSIX) can read a private copy under Packages, not the documented
    %APPDATA%: both are filled, because the wrong one alone fails without any message.
    """
    home = Path(home or Path.home())
    if platform == "darwin":
        return [home / "Library" / "Application Support" / "Claude"]
    if platform != "win32":
        return [Path(env.get("XDG_CONFIG_HOME") or home / ".config") / "Claude"]
    roaming = Path(env.get("APPDATA") or home / "AppData" / "Roaming")
    local = Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local")
    packaged = sorted(p for p in (local / "Packages").glob("Claude_*") if p.is_dir())
    return [roaming / "Claude"] + [p / "LocalCache" / "Roaming" / "Claude" for p in packaged]


def installed(places):
    return any(place.is_dir() for place in places) or len(places) > 1


def entry(python, bridge, connection):
    return {"command": str(python), "args": ["-I", str(bridge), str(connection)]}


def add(places, server):
    """Write `server` in each settings file, keeping everything else. Returns the files changed.

    Raises ValueError, before writing anything, when a file is not valid JSON: it is the user's.
    """
    plans = []
    for place in places:
        path = place / FILE
        # A packaged copy that does not exist yet starts from the documented file: it will hide it.
        settings = dict(plans[0][1]) if plans else {}
        if path.exists():
            text = path.read_text(encoding="utf-8-sig")
            try:
                settings = json.loads(text) if text.strip() else {}
            except ValueError as error:
                raise ValueError(f"{path} is not valid JSON ({error}): fix it first") from None
            if not isinstance(settings, dict) or not isinstance(settings.get("mcpServers", {}), dict):
                raise ValueError(f"{path} has an unexpected content: nothing was changed")
        plans.append((path, settings))
    changed = []
    for path, settings in plans:
        if settings.get("mcpServers", {}).get(NAME) == server:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path.with_name(FILE + ".before-kiln").write_bytes(path.read_bytes())
        settings["mcpServers"] = {**settings.get("mcpServers", {}), NAME: server}
        fresh = path.with_name(FILE + ".new")
        fresh.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(fresh, path)
        changed.append(path)
    return changed
