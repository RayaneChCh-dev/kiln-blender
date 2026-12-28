"""Sketchfab search filters, license rules and download errors."""

import importlib

import pytest

sketchfab = importlib.import_module("fpb.providers.sketchfab")
net = importlib.import_module("fpb.net")
UID = "0123456789abcdef" * 2


def model(uid, label="CC Attribution", **extra):
    return {"uid": uid, "name": uid, "user": {"displayName": "Amina"}, "license": {"label": label},
            "faceCount": 10, **extra}


@pytest.mark.parametrize(("label", "allowed"), [
    ("CC Attribution", True), ("CC0 Public Domain", True), ("CC Attribution-ShareAlike", True),
    ("Free Standard", True), ("CC Attribution-NonCommercial", False), ("CC Attribution-NoDerivs", False),
    ("CC Attribution-NonCommercial-ShareAlike", False), ("Editorial", False), ("", False), (None, False)])
def test_licenses_for_games(label, allowed):
    assert sketchfab.for_games(label) is allowed


def test_search_reads_on_when_filters_drop_results(monkeypatch):
    pages = {"2": {"results": [model("c")], "next": None}}
    urls = []

    def request(method, url, **_kwargs):
        urls.append(url)
        return pages.get(url[-1]) or {"next": "https://next/2", "results": [
            model("a"), model("b", "CC Attribution-NonCommercial"), model("x", isAgeRestricted=True)]}

    monkeypatch.setattr(sketchfab, "request_json", request)
    assert [m["id"] for m in sketchfab.search("a chair", 20_000, True)] == ["a", "c"]
    assert "q=a+chair" in urls[0] and "max_face_count=20000" in urls[0] and "downloadable=true" in urls[0]


def test_search_survives_missing_fields(monkeypatch):
    monkeypatch.setattr(sketchfab, "request_json", lambda *a, **k: {"results": [{"uid": "a", "license": None}]})
    assert sketchfab.search() == [{"id": "a", "name": "a", "author": "unknown", "license": "", "faces": 0}]


@pytest.mark.parametrize("uid", ["", None, "../x", UID + "/download", UID.upper()])
def test_only_a_uid_is_accepted(uid):
    with pytest.raises(net.ApiError, match="Not a Sketchfab"):
        sketchfab.glb_url(uid, "token")


@pytest.mark.parametrize(("status", "message"), [(401, "refused the API token"), (403, "this account"),
                                                 (429, "limit reached"), (500, "HTTP 500")])
def test_download_errors_are_explained(monkeypatch, status, message):
    def request(*_args, **_kwargs):
        raise net.ApiError(f"HTTP {status} on https://api: detail")

    monkeypatch.setattr(sketchfab, "request_json", request)
    with pytest.raises(net.ApiError, match=message):
        sketchfab.glb_url(UID, "token")


def test_no_glb(monkeypatch):
    monkeypatch.setattr(sketchfab, "request_json", lambda *a, **k: {"gltf": {"url": "https://x"}})
    with pytest.raises(net.ApiError, match="no GLB"):
        sketchfab.glb_url(UID, "token")
