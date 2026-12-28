"""Claude Desktop ↔ this Blender: MCP on stdin/stdout, forwarded to the Free Plugin MCP server. No bpy.

Claude Desktop only starts local servers that talk on stdin/stdout, and its web connectors cannot
reach 127.0.0.1. It runs this file with the Python that ships with Blender:

    python -I bridge.py <connection file>

The connection file is written by Blender each time its server starts (address, token, tool list) and
read again for every message, so the port can change and Blender can start after Claude Desktop.
While Blender is closed the tools stay listed, and calling one says to open Blender.
Standalone: it must not import the rest of the add-on.
"""

import json
import sys
import threading
import urllib.error
import urllib.request

CLOSED = ("Blender is not open, or its Free Plugin MCP server is off. Ask the user to open Blender "
          "(with the Kiln / Free Plugin add-on enabled), then try again.")
# A desktop app stops waiting for a slow tool. The work goes on in Blender: task_status follows it.
MAX_WAIT = 45
TIMEOUT = 960


def connection(path):
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def shorten_wait(message):
    """Cap how long `generate` and `assets` hold the call (they answer "still running" after that)."""
    params = message.get("params") or {}
    if message.get("method") == "tools/call" and params.get("name") in ("generate", "assets"):
        arguments = params.get("arguments") or {}
        wait = arguments.get("wait", MAX_WAIT)
        if isinstance(wait, (int, float)):
            params["arguments"] = {**arguments, "wait": min(wait, MAX_WAIT)}
            message["params"] = params
    return message


def forward(message, link):
    """Blender's answer (None for a notification). Raises OSError when Blender cannot be reached."""
    request = urllib.request.Request(link["url"], data=json.dumps(message).encode(), method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {link['token']}"})
    # No proxy: a company proxy must never see a request for 127.0.0.1.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=TIMEOUT) as response:
        raw = response.read()
    return json.loads(raw) if raw else None


def offline(message, link):
    """What to answer while Blender is closed."""
    request_id, method = message.get("id"), message.get("method")
    if request_id is None:
        return None
    if method == "initialize":
        result = link.get("initialize") or {
            "protocolVersion": "2025-06-18", "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "free-plugin-blender", "version": "0"}}
    elif method == "tools/list":
        result = {"tools": link.get("tools") or []}
    elif method == "ping":
        result = {}
    elif method == "tools/call":
        result = {"content": [{"type": "text", "text": CLOSED}], "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def answer(message, path):
    link = connection(path)
    if link.get("url"):
        try:
            return forward(shorten_wait(message), link)
        except (OSError, ValueError) as error:  # closed, restarted with another token, cut in the middle
            print(f"Blender did not answer: {error}", file=sys.stderr, flush=True)
    return offline(message, link)


def main(path, source=None, target=None):
    # Bytes, not text: Windows would use its own encoding and line endings.
    source, target = source or sys.stdin.buffer, target or sys.stdout.buffer
    lock, threads = threading.Lock(), []

    def work(message):
        reply = answer(message, path)
        if reply is not None:
            with lock:
                target.write(json.dumps(reply).encode() + b"\n")
                target.flush()

    for line in iter(source.readline, b""):
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if not isinstance(message, dict):
            continue
        thread = threading.Thread(target=work, args=(message,), daemon=True)
        thread.start()  # a slow tool must not block a ping
        threads = [t for t in threads if t.is_alive()] + [thread]
    for thread in threads:
        thread.join(2)


if __name__ == "__main__":
    main(sys.argv[1])
