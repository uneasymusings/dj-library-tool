"""Local browser tools share the library's permission and revision checks."""

from types import SimpleNamespace

from djlib.interfaces import service


def test_picker_is_authenticated_and_does_not_authorize_a_root(library_http, monkeypatch):
    before = library_http.get("/roots").json()
    assert library_http.post("/ui/folder", headers={"Authorization": ""}).status_code == 401
    monkeypatch.setattr(service, "sys", SimpleNamespace(platform="darwin"))
    reply = SimpleNamespace(returncode=0, stdout="/DJ Music\n")
    monkeypatch.setattr(service.subprocess, "run", lambda *a, **kw: reply)
    assert library_http.post("/ui/folder").json()["result"] == {"path": "/DJ Music"}
    reply.returncode = 1
    reply.stderr = "User canceled. (-128)"
    assert library_http.post("/ui/folder").json()["result"] == {"path": None}
    assert library_http.get("/roots").json()["result"] == before["result"]


def test_listen_and_build_separate_edition(library_http, audio_factory):
    from tests.test_library_transports import catalog

    paths, tracks = catalog(library_http, audio_factory)
    ref = tracks[0]["asset_revision_id"]
    url = "/prep/revisions/" + ref + "/audio"
    assert library_http.get(url, headers={"Authorization": ""}).status_code == 401
    assert library_http.get(url, headers={"Origin": "https://other.example"}).status_code == 403
    reply = library_http.get(url)
    assert reply.headers["content-type"] == "audio/wav"
    assert reply.headers["cache-control"] == "no-store"
    assert reply.content == paths[0].read_bytes()

    ledger = library_http.post(
        "/requests",
        json={
            "name": "Friday",
            "idempotency_key": "edition-test",
            "items": [
                {"artist": "Test Artist", "title": "Original tone 1"},
                {"artist": "Test Artist", "title": "Original tone 0", "version": "Club Remix"},
            ],
        },
    ).json()["result"]
    route = "/requests/" + ledger["request_id"]
    item = ledger["items"][1]
    assert item["state"] == "missing"
    body = {
        "name": "My Friday",
        "revision": ledger["revision"],
        "alternates": {item["item_id"]: ref},
    }

    def save(**changes):
        return library_http.post(route + "/edition", json={**body, **changes}).json()

    assert save(revision=50)["error"]["code"] == "REQUEST_STALE"
    assert (
        save(alternates={item["item_id"]: tracks[1]["asset_revision_id"]})["error"]["code"]
        == "INVALID_EDIT"
    )
    created = save()["result"]
    assert save()["result"]["reused"]
    playlist = library_http.get("/collections/" + created["collection_id"]).json()["result"]
    assert [t["sha256"] for t in playlist["tracks"]] == [t["sha256"] for t in reversed(tracks)]
    after = library_http.get(route).json()["result"]
    assert after["items"][1]["state"] == "missing" and after["crate"] is None
    for file in library_http.get("/prep/revisions/" + ref).json()["result"]["locations"]:
        from pathlib import Path

        path = Path(file)
        path.write_bytes(b"X" * path.stat().st_size)
    assert library_http.get(url).json()["error"]["code"] == "FILE_UNAVAILABLE"
    assert save()["error"]["code"] == "FILE_UNAVAILABLE"
