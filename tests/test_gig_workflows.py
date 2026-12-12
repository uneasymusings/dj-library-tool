"""Exercise the operator commands against the real catalog with generated media."""

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from djlib.application.shortlists import Shortlist, compare
from djlib.domain.errors import AppError
from djlib.exporting import gig_pair
from djlib.interfaces.cli import app
from tests.test_library_transports import catalog
from tests.test_usb_batch_check import shared_playlists


@pytest.fixture
def run(application):
    def call(*args, code=0):
        r = CliRunner().invoke(
            app, ["--workspace", str(application.workspace.root), "--json", *map(str, args)]
        )
        assert r.exit_code == code, (r.output, repr(r.exception))
        data = json.loads(r.stdout)
        return data.get("result") if data["ok"] else data["error"]

    return call


def test_operator_previews(application, library_http, audio_factory, run):
    _, tracks = catalog(library_http, audio_factory)
    result = run("edits", "search", "Original tone", "--limit", "1")
    assert result["total"] == 2 and len(result["edits"]) == 1

    def pretty(*args):
        from tests.test_cli_ux import run as invoke

        reply = invoke(*args, workspace=application.workspace.root, pretty=True)
        assert reply.exit_code == 0, (reply.output, repr(reply.exception))
        return reply.stdout

    edits = pretty("edits", "search", "Original tone")
    assert "edits audition" in edits and tracks[0]["sha256"][:12] in edits
    preview = pretty("rules", "set", "Opener", "house tracks")
    assert "118 BPM" in preview and "--preview-id" in preview
    assert "No matches" in pretty("rules", "set", "Empty", "tracks at 200 BPM")


def test_rules_preference_and_frozen_edition(library_http, audio_factory, run):
    paths, tracks = catalog(library_http, audio_factory)
    a, b = [r["sha256"][:12] for r in tracks]
    assert run("edits", "search", "Original tone")["edits"][0]["ref"] == a
    audition = run("edits", "audition", a, b, "--no-open")
    page = Path(audition["page"]).read_text()
    assert all(path.as_uri() in page for path in paths)
    assert page.count("<audio ") == 2
    run("edits", "choose", a, b, "--pick", "a", "--remember")
    edition = run("edits", "choose", b, a, "--crate", "last", "--save", "Gig edit")
    chosen = library_http.get("/collections/" + edition["collection_id"]).json()["result"]["tracks"]
    assert [r["sha256"][:12] for r in chosen] == [a]
    saved = run("rules", "set", "Residency", "house tracks sorted by BPM")
    first = run("rules", "review", "Residency")
    assert saved == first
    assert first["tracks"][0]["ref"] == a
    assert len(first["tracks"]) == 1
    run("rules", "set", "Residency", "--pin", b)
    second = run("rules", "review", "Residency")
    assert (
        len(second["added"]) == 1
        and second["tracks"][0]["revision"] == tracks[1]["asset_revision_id"]
    )
    stale = run(
        "rules", "freeze", "Residency", "Friday", "--preview-id", first["preview_id"], code=2
    )
    assert stale["code"] == "PLAYLIST_STALE"
    friday = run("rules", "freeze", "Residency", "Friday", "--preview-id", second["preview_id"])
    assert run("rules", "freeze", "Residency", "Friday")["reused"]
    run("rules", "set", "Residency", "--clear-pins", "--exclude", a)
    assert not run("rules", "review", "Residency")["tracks"]
    assert (
        library_http.get("/collections/" + friday["collection_id"]).json()["result"]["track_count"]
        == 2
    )
    paths[0].write_bytes(b"changed after indexing")
    assert run("edits", "audition", a, b, "--no-open", code=2)["code"] == "FILE_UNAVAILABLE"


def test_gig_history_notes_and_metadata_handoff(tmp_path, library_http, audio_factory, run):
    paths, tracks = catalog(library_http, audio_factory)
    args = [
        "gig",
        "freeze",
        "Friday",
        "--crate",
        "last",
        "--venue",
        "Room 2",
        "--date",
        "2026-12-11",
        "--deck",
        "cdj-3000",
    ]
    assert run(*args)["packed"] == 2
    assert run("gig", "status", "Friday")["status"] == "full_check_needed"
    csv = tmp_path / "history.txt"
    csv.write_text(
        "Artist\tTrack Title\nTest Artist\tOriginal tone 0\n"
        "Test Artist\tOriginal tone 0\nTest Artist\tOriginal tone 1 (Dub)\n",
        encoding="utf-16",
    )
    report = run("gig", "history", "Friday", csv)
    assert [r["match"] for r in report["played"]] == ["packed_label", "packed_label", "unmatched"]
    assert len(report["packed_without_history_match"]) == 1
    run(
        "gig", "note", "Friday", "Kick too loud in this bounce", "--track", tracks[0]["sha256"][:12]
    )
    assert run("gig", "show", "Friday")["notes"][0]["sha256"] == tracks[0]["sha256"]
    assert run(*args)["notes_count"] == 1
    assert run("gig", "rotation", "room 2")["rotation"][0]["plays"] == 2
    log = run("edits", "log", tracks[0]["sha256"][:12])["gigs"][0]
    assert log["label_plays"] == 2 and log["booth_notes"] == ["Kick too loud in this bounce"]
    run("rules", "set", "Next Friday", "house tracks", "--skip-played", "Friday")
    assert not run("rules", "review", "Next Friday")["tracks"]
    recalled = run("gig", "crate", "Friday", "--save", "Recalled")
    assert (
        library_http.get("/collections/" + recalled["collection_id"]).json()["result"][
            "track_count"
        ]
        == 2
    )
    file = tmp_path / "partner.json"
    run("b2b", "export", "last", file)
    raw = file.read_text()
    assert all(str(p) not in raw for p in paths) and "asset_revision_id" not in raw
    data = json.loads(raw)
    data["tracks"][1]["sha256"] = "e" * 64
    file.write_text(json.dumps(data))
    diff = run("b2b", "compare", "last", file)
    assert len(diff["shared_files"]) == len(diff["same_labels_other_files"]) == 1
    assert run("b2b", "export", "last", file, code=2)["code"] == "FILE_EXISTS"
    assert run("gig", "check", "Friday", tmp_path, tmp_path, code=2)["code"] == "SAME_VOLUME"
    csv.write_text("Artist,Title\nSomeone,Another\n")
    assert run("gig", "history", "Friday", csv, code=2)["code"] == "HISTORY_EXISTS"


def test_compare_reports_both_exact_and_alternate():
    def track(version, digest):
        return {"artist": "A", "title": "Music", "version": version, "sha256": digest * 64}

    def crate(rows):
        return Shortlist(format="djlib-shortlist-v1", name="list", tracks=rows)

    result = compare(
        crate([track("", "a")]),
        crate([track("", "a"), track("Dub", "b"), {**track("", "c"), "artist": "Other"}]),
    )
    assert (
        len(result["shared_files"])
        == len(result["alternate_edits"])
        == len(result["only_theirs"])
        == 1
    )


def test_pair_inventory_full_mismatch_and_target_limits(tmp_path, monkeypatch, application, run):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    playlists = shared_playlists(a)
    shutil.copytree(a, b)
    gig = {
        "name": "Friday",
        "playlist": "All Music",
        "deck": "cdj-3000",
        "tracks": [
            {**t, "label": f"song {i}", "deck_issues": []}
            for i, t in enumerate(playlists["All Music"])
        ],
    }

    def mounted(path):
        root = Path(path)
        return {
            "is_mount_point": True,
            "volume_unchanged": True,
            "volume_identity": {
                "value": root.name,
                "stat_device": 1 if root == a else 2,
                "filesystem": "FAT32",
                "partition_scheme": "MBR",
            },
            "native_markers": {"device_library": {"present": True}},
        }

    monkeypatch.setattr(gig_pair, "inspect_device", mounted)
    assert gig_pair.check_pair(gig, a, b)["pair_verified"]
    from djlib.application.prep_records import Records
    from djlib.interfaces import gig_cli

    Records(application.workspace, "gigs").update("Friday", lambda _: gig)
    monkeypatch.setattr(gig_cli, "inspect_device", mounted)
    assert not run("gig", "check", "Friday", a, b, "--quick")["pair_verified"]
    assert run("gig", "check", "Friday")["pair_verified"]
    assert run("gig", "check", "Friday", a, b)["pair_verified"]
    assert run("gig", "check", "Friday")["pair_verified"]
    assert run("gig", "status", "Friday")["main"] == "audio_recheck_needed"
    (a / "PIONEER" / "rekordbox" / "export.pdb").touch()
    assert run("gig", "status", "Friday")["main"] == "device_library_changed"
    assert not gig_pair.check_pair(gig, a, b, quick=True)["pair_verified"]
    song = b / "Contents" / "one.mp3"
    song.write_bytes(b"x" * song.stat().st_size)
    result = gig_pair.check_pair(gig, a, b)
    assert not result["pair_verified"] and result["differences"] == [
        {"position": 1, "track": "song 0", "main": "matched", "backup": "unmatched"}
    ]
    checked_backup = False

    def disconnect_main(path):
        nonlocal checked_backup
        if Path(path) == b:
            checked_backup = True
        elif checked_backup:
            raise OSError("Main drive disconnected")
        return mounted(path)

    with monkeypatch.context() as m:
        m.setattr(gig_pair, "inspect_device", disconnect_main)
        for _ in range(2):  # Disconnect during the first pass, then start without main.
            partial = gig_pair.check_pair(gig, a, b)
            assert not partial["pair_verified"] and partial["main"]["status"] == "unavailable"
            assert partial["differences"] == [
                {"position": 1, "track": "song 0", "main": "unchecked", "backup": "unmatched"}
            ]
    gig["deck"] = "opus-quad"
    assert (
        "onelibrary_playlist_order_unverified" in gig_pair.check_pair(gig, a, b)["main"]["blockers"]
    )
    with pytest.raises(AppError, match="distinct"):
        gig_pair.check_pair(gig, a, a)


def test_incoming_purchase_fills_named_request(library_http, audio_factory, run, monkeypatch):
    request = library_http.post(
        "/requests",
        json={
            "name": "Want list",
            "idempotency_key": "inbox-test",
            "items": [{"artist": "DJ Test", "title": "New promo"}],
        },
    ).json()["result"]
    assert request["counts"]["missing"] == 1
    path = audio_factory("incoming/promo.wav", artist="DJ Test", title="New promo")
    run("inbox", "add", path.parent)
    assert run("inbox", "list")["folders"] == [str(path.parent)]
    report = run("inbox", "check")
    assert [r["title"] for r in report["newly_satisfied"]] == ["New promo"]
    assert [r["title"] for r in report["arrivals"]] == ["New promo"]
    assert (
        run("inbox", "recent")["arrivals"][0]["asset_revision_id"]
        == report["arrivals"][0]["asset_revision_id"]
    )
    assert not run("inbox", "check", "--set", "Want list")["newly_satisfied"]
    from djlib.interfaces import inbox_cli

    monkeypatch.setattr(inbox_cli, "recheck", lambda *_: pytest.fail("Reopened a completed set"))
    assert not run("inbox", "check")["newly_satisfied"]
    assert not run("inbox", "remove", path.parent)["folders"]


def test_watch_detects_an_arrival_while_running(
    application, library_http, audio_factory, run, monkeypatch
):
    from types import SimpleNamespace

    from djlib.interfaces import inbox_cli

    folder = Path(application.workspace.config().allowed_roots[0]) / "incoming"
    folder.mkdir()
    run("inbox", "add", folder)
    polls = []

    def advance(_):
        polls.append(None)
        if len(polls) == 2:
            audio_factory("incoming/bounce.wav", artist="DJ Test", title="Club test 3")
        elif len(polls) == 3:
            raise KeyboardInterrupt

    monkeypatch.setattr(inbox_cli, "time", SimpleNamespace(sleep=advance))
    CliRunner().invoke(
        app, ["--workspace", str(application.workspace.root), "--json", "inbox", "watch"]
    )
    assert len(polls) == 3
    recent = run("inbox", "recent")["arrivals"]
    assert [t["title"] for t in recent] == ["Club test 3"]
