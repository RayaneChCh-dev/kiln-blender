"""The MCP screenshot tool in a real window: a whole, readable PNG comes back over HTTP."""

import base64
import json
import sys
import threading
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sim import check, click, module, rect, run, until  # noqa: E402

REPORT = sys.argv[-2]
mcp, answers = module(".mcpserver"), []


def ask(source):
    """From another thread, like Claude Code: Blender's main thread takes the picture."""
    def work():
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "screenshot", "arguments": {"source": source, "max_size": 2048}}}
        request = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(request, timeout=20) as response:
            answers.append(json.loads(response.read())["result"])

    url, token = mcp.state.server.url, mcp.token()
    threading.Thread(target=work, daemon=True).start()


def picture():
    content = answers[-1]["content"]
    data = base64.b64decode(next(c["data"] for c in content if c["type"] == "image"))
    size = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    return data.startswith(b"\x89PNG") and data.endswith(b"IEND\xaeB`\x82"), size


run([
    lambda: click(rect("pill")),
    until(lambda: mcp.state.server is not None),
    lambda: ask("viewport"),
    until(lambda: len(answers) == 1),
    lambda: check("viewport: whole PNG", picture()[0] and picture()[1][0] > 300, answers),
    lambda: check("the bar is back after the capture", not module(".overlay").state.hidden),
    lambda: ask("camera"),
    until(lambda: len(answers) == 2),
    lambda: check("camera: whole PNG", picture()[0], answers),
], REPORT)
