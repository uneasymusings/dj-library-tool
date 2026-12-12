import json

import httpx
import pytest
from mcp import Client
from sqlalchemy import select
from typer.testing import CliRunner

from djlib.application.playlist_prompt import interpret
from djlib.domain.errors import AppError
from djlib.domain.playlist_rules import PlaylistPrompt
from djlib.interfaces.cli import app
from djlib.interfaces.mcp_server import build_server
from djlib.persistence.models import AssetRevision
from tests.test_library_transports import annotation_body, catalog


async def test_prompt_cli_mcp_and_crate_order(application, library_http, audio_factory):
    _, tracks = catalog(library_http, audio_factory)
    # BPM comes from a file tag on one song and an operator annotation on the other.
    body = annotation_body(tracks[1])
    body["bpm"]["value"] = 124
    assert library_http.post("/annotations", json=body).json()["ok"]
    args = ["--json", "playlist", "2 house songs from 118 to 124 BPM, sorted by BPM descending"]
    preview = json.loads(CliRunner().invoke(app, args).stdout)["result"]
    assert [t["dj"]["bpm"] for t in preview["tracks"]] == [124, 118]
    assert preview["rules"]["genre"] == "house" and preview["rules"]["limit"] == 2
    async with Client(build_server(application.workspace)) as client:
        r = await client.call_tool("djlib_preview_playlist", {"rules": preview["rules"]})
        assert r.structured_content["result"] == preview
        selection = {
            "name": "Friday",
            "rules": preview["rules"],
            "preview_id": preview["preview_id"],
        }
        r = await client.call_tool("djlib_save_playlist", {"selection": selection})
        cid = r.structured_content["result"]["collection_id"]
    repeated = json.loads(CliRunner().invoke(app, args + ["--save", "Friday"]).stdout)["result"]
    assert repeated["collection_id"] == cid and repeated["reused"]
    saved = library_http.get(f"/collections/{cid}").json()["result"]
    assert [t["recording_id"] for t in saved["tracks"]] == [
        t["recording_id"] for t in reversed(tracks)
    ]


def test_unknowns_stale_and_no_empty_crate(application, library_http, audio_factory):
    _, tracks = catalog(library_http, audio_factory)
    route = "/playlists/smart/"
    plan = library_http.post(route + "preview", json={"descending": True}).json()["result"]
    assert [t["dj"]["bpm"] for t in plan["tracks"]] == [118, None]
    assert plan["library_missing_bpm"] == 1
    body = annotation_body(tracks[1])
    body["bpm"]["value"] = 142
    library_http.post("/annotations", json=body)

    def save(plan):
        return library_http.post(
            route + "save",
            json={
                "name": "Tonight",
                "rules": plan["rules"],
                "preview_id": plan["preview_id"],
            },
        ).json()

    assert save(plan)["error"]["code"] == "PLAYLIST_STALE"
    empty = library_http.post(route + "preview", json={"bpm_min": 180}).json()["result"]
    assert not empty["tracks"]
    assert save(empty)["error"]["code"] == "PLAYLIST_EMPTY"
    response = library_http.post(route + "prompt", json={"prompt": "10 songs 165-80 BPM"})
    assert response.json()["error"]["code"] == "PLAYLIST_RULE_INVALID"
    assert not library_http.get("/collections", params={"query": "Tonight"}).json()["result"][
        "total"
    ]


def test_rescan_fills_missing_tags_in_old_catalog(application, library_http, audio_factory):
    sources, _ = catalog(library_http, audio_factory)
    with application.db.transaction() as session:
        for rev in session.scalars(select(AssetRevision)):
            rev.properties = {k: v for k, v in rev.properties.items() if k != "dj_tags"}
    from tests.test_delivery_transports import finish

    job = library_http.post(
        "/scans", json={"path": str(sources[0].parent), "idempotency_key": "refresh-tags"}
    ).json()["result"]
    finish(library_http, job["job_id"])
    reply = library_http.post("/playlists/smart/preview", json={"genre": "HOUSE"}).json()
    assert [t["dj"]["bpm"] for t in reply["result"]["tracks"]] == [118]


def test_model_interprets_only_prompt_and_rejects_malformed_response(monkeypatch):
    original = httpx.Client
    reply = {"rules": {"genre": "House", "bpm_min": 118, "bpm_max": 126}, "clarification": None}

    def respond(request):
        body = json.loads(request.content)
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        assert body["messages"][1]["content"] == "Make a house warm-up"
        assert body["format"]["additionalProperties"] is False and not body["stream"]
        return httpx.Response(200, json={"message": {"content": json.dumps(reply)}})

    monkeypatch.setattr(
        httpx, "Client", lambda **kw: original(transport=httpx.MockTransport(respond), **kw)
    )
    prompt = PlaylistPrompt(prompt="Make a house warm-up", model="installed-model")
    assert interpret(prompt).genre == "House"
    reply["rules"] = {"sql": "something"}
    with pytest.raises(AppError, match="invalid rules"):
        interpret(prompt)
    reply.update(rules=None, clarification="Which tempo range?")
    with pytest.raises(AppError, match="Which tempo range"):
        interpret(prompt)


def test_sort_my_tracks_and_compact_bpm():
    assert interpret(PlaylistPrompt(prompt="sort my tracks by BPM")).genre is None
    rules = interpret(PlaylistPrompt(prompt="sort my house tracks by BPM fastest first"))
    assert rules.genre == "house" and rules.descending
    rules = interpret(PlaylistPrompt(prompt="20 house tracks 118–124bpm"))
    assert (rules.bpm_min, rules.bpm_max) == (118, 124)


def test_plain_language_playlist_request_includes_direction_and_limit():
    rules = interpret(
        PlaylistPrompt(
            prompt=(
                "Make me a playlist of 12 house tracks between 119 and 125 BPM, "
                "sorted by BPM from highest to lowest"
            )
        )
    )
    assert (rules.limit, rules.genre, rules.bpm_min, rules.bpm_max, rules.descending) == (
        12,
        "house",
        119,
        125,
        True,
    )
