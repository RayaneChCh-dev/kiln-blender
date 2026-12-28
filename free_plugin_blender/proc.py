"""Starting other programs the same way on Linux, macOS and Windows (no bpy)."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess

WINDOWS = os.name == "nt"
# Blender has no console on Windows: without this, every program we start flashes one.
NO_WINDOW = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {}


def split_command(text, windows=WINDOWS):
    r"""Split a typed command. On Windows, backslashes are kept: C:\Tools\uvx.exe is a path."""
    if not windows:
        return shlex.split(text)
    parts = shlex.split(text, posix=False)
    return [p[1:-1] if len(p) > 1 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]


def find_claude(path, windows=WINDOWS):
    """The `claude` command on `path`. On Windows the .exe wins over npm's claude.cmd, which cuts
    arguments at the first line break (our system prompt has many)."""
    return (shutil.which("claude.exe", path=path) if windows else None) or shutil.which("claude", path=path)


def claude_install_command(windows=WINDOWS):
    if windows:
        return "irm https://claude.ai/install.ps1 | iex"
    return "curl -fsSL https://claude.ai/install.sh | bash"
