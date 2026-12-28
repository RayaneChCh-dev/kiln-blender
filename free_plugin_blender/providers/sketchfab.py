"""Sketchfab: community 3D models under Creative Commons and similar licenses.

API: https://docs.sketchfab.com/data-api/v3/. Searching is open; downloading needs
the user's own API token (free account). Most licenses require crediting the
author, so every result carries its author, license and page.
"""

from __future__ import annotations

import re
import urllib.parse

from ..net import ApiError, request_json

API = "https://api.sketchfab.com/v3"
TOKEN_URL = "https://sketchfab.com/settings/password"
PAGE_SIZE = 24  # the most the API returns at once
MAX_PAGES = 3  # read further only when the filters below drop results

# Filter key → (label, most triangles). Roblox takes at most 20,000 triangles per mesh.
FACES = (("ANY", "Any size", 0), ("20K", "Up to 20k triangles (Roblox)", 20_000),
         ("100K", "Up to 100k triangles", 100_000))
# A game is distributed, often earns money, and usually needs the model changed (scale, decimation).
_NOT_FOR_GAMES = ("noncommercial", "noderivs", "editorial")
_UID = re.compile(r"[0-9a-f]{32}")


def max_faces(key):
    return next((count for k, _label, count in FACES if k == key), 0)


def for_games(license_label):
    """Whether the license lets the model ship in a game that may earn money. Unknown: no."""
    label = re.sub(r"[^a-z]", "", (license_label or "").lower())
    return bool(label) and not any(word in label for word in _NOT_FOR_GAMES)


def _entry(model):
    user = model.get("user") or {}
    return {
        "id": model["uid"],
        "name": model.get("name") or model["uid"],
        "author": user.get("displayName") or user.get("username") or "unknown",
        "license": (model.get("license") or {}).get("label") or "",
        "faces": model.get("faceCount") or 0,
    }


def search(query="", faces=0, games_only=False, limit=PAGE_SIZE):
    """Downloadable models, best match first: [{id, name, author, license, faces}]."""
    params = {"type": "models", "downloadable": "true", "count": PAGE_SIZE, "q": query.strip()}
    if faces:
        params["max_face_count"] = faces
    url = f"{API}/search?{urllib.parse.urlencode(params)}"
    found = []
    for _page in range(MAX_PAGES):
        page = request_json("GET", url)
        for model in page.get("results", []):
            entry = _entry(model)
            if model.get("isAgeRestricted") or (games_only and not for_games(entry["license"])):
                continue
            found.append(entry)
        url = page.get("next")
        if len(found) >= limit or not url:
            break
    return found[:limit]


def check_uid(uid):
    """The id goes into a URL and a file name: accept nothing but a Sketchfab uid."""
    if not _UID.fullmatch(uid or ""):
        raise ApiError(f"Not a Sketchfab model id: {uid!r}")
    return uid


def credit(uid):
    """{name, author, license, url, text}: what to show wherever the model is used."""
    model = request_json("GET", f"{API}/models/{check_uid(uid)}")
    entry = _entry(model)
    url = model.get("viewerUrl") or f"https://sketchfab.com/3d-models/{uid}"
    text = f'"{entry["name"]}" ({url}) by {entry["author"]}, license: {entry["license"] or "see the page"}'
    return {"name": entry["name"], "author": entry["author"], "license": entry["license"], "url": url, "text": text}


def glb_url(uid, token):
    """A temporary link to the model as one GLB file."""
    if not token:
        raise ApiError("Add your Sketchfab API token in the add-on preferences (free account)")
    try:
        files = request_json("GET", f"{API}/models/{check_uid(uid)}/download",
                             headers={"Authorization": f"Token {token}"})
    except ApiError as error:
        message = str(error)
        if message.startswith("HTTP 401"):
            raise ApiError("Sketchfab refused the API token: copy it again from your Sketchfab settings") from None
        if message.startswith("HTTP 403"):
            raise ApiError("Sketchfab does not let this account download this model") from None
        if message.startswith("HTTP 429"):
            raise ApiError("Sketchfab download limit reached: try again later") from None
        raise
    url = (files.get("glb") or {}).get("url")
    if not url:
        raise ApiError("Sketchfab has no GLB file for this model: pick another one")
    return url
