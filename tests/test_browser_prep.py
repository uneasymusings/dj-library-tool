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


def fake_drives(tmp_path, monkeypatch):
    from djlib.interfaces import browser_usb

    volumes = {}
    for number, name in enumerate(["source", "destination"], 1):
        folder = tmp_path / name
        folder.mkdir()
        volumes[name] = {
            "id": name,
            "path": str(folder),
            "identity": name,
            "device": number,
            "disk": name,
            "free": 100000,
        }
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setattr(browser_usb, "drives", lambda: volumes)
    return volumes


def usb_action(http, **changes):
    import time

    reply = http.post(
        "/prep/usb",
        json={"mode": "copy", "source": "source", "destination": "destination", **changes},
    ).json()
    if not reply["ok"]:
        return reply["error"]
    for _ in range(200):
        state = http.get("/prep/usb/status").json()["result"]
        if state["state"] != "running":
            return state
        time.sleep(0.02)
    raise AssertionError("USB job did not finish")


def test_transfer_preview_bound_to_drive_and_audio(tmp_path, monkeypatch, library_http):
    volumes = fake_drives(tmp_path, monkeypatch)
    song = tmp_path / "source" / "track.mp3"
    song.write_bytes(b"main")
    out = tmp_path / "destination" / song.name

    def action(**kw):
        return usb_action(library_http, **kw)

    assert action(source=str(tmp_path))["state"] == "failed"
    assert action(destination="source")["state"] == "failed"
    token = action()["result"]["confirmation"]
    assert not out.exists()
    assert action(confirmation=token, mode="merge")["code"] == "USB_STALE"
    song.write_bytes(b"edit")
    assert action(confirmation=token)["state"] == "failed" and not out.exists()
    assert action(confirmation=token)["code"] == "USB_STALE"
    token = action()["result"]["confirmation"]
    destination = volumes.pop("destination")
    assert action(confirmation=token)["state"] == "failed" and not out.exists()
    volumes["destination"] = destination
    token = action()["result"]["confirmation"]
    assert action(confirmation=token)["result"]["applied"]
    assert out.read_bytes() == b"edit"
    assert action(confirmation=token)["code"] == "USB_STALE"
    assert action(mode="merge")["result"]["reused_files"] == 1


def test_freeze_and_check_usb_pair(tmp_path, monkeypatch, library_http, audio_factory):
    from djlib.exporting import gig_pair
    from tests.test_library_transports import catalog

    fake_drives(tmp_path, monkeypatch)
    _, tracks = catalog(library_http, audio_factory)
    edition = library_http.post(
        "/prep/editions",
        json={"name": "Play", "revisions": [t["asset_revision_id"] for t in tracks]},
    ).json()["result"]
    route = "/collections/" + edition["collection_id"]
    body = {
        "name": "Club",
        "date": "2026-12-13",
        "venue": "Hall",
        "deck": "cdj-3000",
        "playlist": "Play",
        "fingerprint": "outdated",
    }
    assert library_http.post(route + "/freeze", json=body).status_code == 409
    body["fingerprint"] = library_http.get(route + "/workflow").json()["result"]["fingerprint"]
    saved = library_http.post(route + "/freeze", json=body).json()["result"]
    assert saved["packed"] == 2

    def mounted(path):
        return {
            "is_mount_point": True,
            "volume_unchanged": True,
            "native_markers": {},
            "volume_identity": {"value": path, "stat_device": int(path.endswith("source"))},
        }

    monkeypatch.setattr(gig_pair, "inspect_device", mounted)
    assert not usb_action(library_http, mode="inventory", gig="Club")["result"]["pair_verified"]
    empty = usb_action(library_http, mode="check", gig="Club")["result"]
    assert empty["main"]["status"] == "unavailable" and not empty["pair_verified"]
    for name in ["source", "destination"]:
        (tmp_path / name / "Contents").mkdir()
    result = usb_action(library_http, mode="check", gig="Club")["result"]
    assert not result["pair_verified"] and len(result["differences"]) == 2
    assert library_http.get("/prep/usb").json()["result"]["gigs"][0]["last_check_at"]
