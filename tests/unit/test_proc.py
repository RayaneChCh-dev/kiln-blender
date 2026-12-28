"""Starting programs: Windows paths, claude.exe before claude.cmd, install command."""

import importlib
import os

proc = importlib.import_module("fpb.proc")


def test_split_command():
    assert proc.split_command("uvx mcp-for-blender", windows=False) == ["uvx", "mcp-for-blender"]
    assert proc.split_command(r"C:\Tools\uvx.exe mcp-for-blender", windows=True) == [r"C:\Tools\uvx.exe",
                                                                                   "mcp-for-blender"]
    assert proc.split_command(r'"C:\Program Files\uv\uvx.exe" x', windows=True) == [r"C:\Program Files\uv\uvx.exe",
                                                                                  "x"]
    assert proc.split_command("", windows=True) == []


def test_claude_exe_wins_on_windows(tmp_path):
    npm, native = tmp_path / "npm", tmp_path / "native"
    for folder, name in ((npm, "claude.cmd" if os.name == "nt" else "claude"), (native, "claude.exe")):
        folder.mkdir()
        (folder / name).write_text("")
        (folder / name).chmod(0o755)
    path = os.pathsep.join([str(npm), str(native)])
    assert proc.find_claude(path, windows=True).lower().endswith("claude.exe")
    assert proc.find_claude(str(tmp_path / "empty"), windows=True) is None


def test_install_command():
    assert "install.ps1" in proc.claude_install_command(windows=True)
    assert "install.sh" in proc.claude_install_command(windows=False)
