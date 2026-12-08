import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from djlib.domain.errors import AppError
from djlib.exporting import usb_transfer as usb
from djlib.interfaces.cli import app
from tests import pdb_fixture as pdb


def put(root, relative, data):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_copy_through_cli_includes_native_files_and_resumes(tmp_path):
    src, dst = tmp_path / "Music USB", tmp_path / "Backup USB"
    dst.mkdir()
    put(src, "Contents/song.wav", b"song")
    put(src, "PIONEER/rekordbox/export.pdb", b"native")
    (src / "empty").mkdir()
    args = ["--json", "usb", "copy", str(src), str(dst)]
    runner = CliRunner()
    preview = runner.invoke(app, args)
    assert json.loads(preview.stdout)["result"]["new_files"] == 2
    assert not list(dst.iterdir())
    put(dst, "Contents/song.wav", b"song")
    done = runner.invoke(app, args + ["--apply"])
    assert json.loads(done.stdout)["result"]["reused_files"] == 1
    assert snapshot(src) == snapshot(dst) and (dst / "empty").is_dir()
    assert json.loads(runner.invoke(app, args).stdout)["result"]["new_files"] == 0


def test_merge_keeps_native_and_both_versions_and_rewrites_playlists(tmp_path):
    src, dst = tmp_path / "A", tmp_path / "B"
    put(src, "Contents/first.mp3", b"same")
    put(src, "Contents/second.flac", b"extended")
    put(src, "sets/Last.m3u", b"../Contents/second.flac\n../Contents/missing.wav\n")
    put(
        src,
        "PIONEER/rekordbox/export.pdb",
        pdb.library(
            {
                0: [
                    pdb.track_row(i, name, "/Contents/" + name, 4, 120, 0, 0)
                    for i, name in enumerate(["first.mp3", "second.flac"], 1)
                ],
                7: [pdb.tree_row(1, "Friday")],
                8: [pdb.entry_row(n, i, 1) for n, i in enumerate([2, 1, 2], 1)],
            }
        ),
    )
    put(dst, "PIONEER/rekordbox/export.pdb", b"destination database")
    put(dst, "different name.mp3", b"same")
    put(dst, "DJLIB/Music/Contents/second.flac", b"radio edit")
    put(dst, "DJLIB/Playlists/Friday.m3u8", b"my previous set")
    original_src, original_dst = snapshot(src), snapshot(dst)
    plan = usb.transfer(src, dst, merge=True, apply=False)
    assert plan["new_files"] == 3 and plan["reused_files"] == 1 and plan["warnings"]
    assert original_dst == snapshot(dst)
    usb.transfer(src, dst, merge=True, apply=True)
    assert original_src == snapshot(src)
    assert all((dst / path).read_bytes() == data for path, data in original_dst.items())
    friday = next(path for path in (dst / "DJLIB/Playlists").glob("Friday *.m3u8"))
    assert [(friday.parent / p).read_bytes() for p in friday.read_text().splitlines()[1:]] == [
        b"extended",
        b"same",
        b"extended",
    ]
    assert usb.transfer(src, dst, merge=True, apply=True)["new_files"] == 0


def test_interrupt_retries_and_never_replaces_racing_destination(tmp_path, monkeypatch):
    src, dst = tmp_path / "A", tmp_path / "B"
    dst.mkdir()
    put(src, "a.mp3", b"a")
    put(src, "b.mp3", b"b")
    publish = usb.publish

    def unplug(temp, target, directory):
        if target.name == "b.mp3":
            raise OSError("unplugged")
        publish(temp, target, directory)

    monkeypatch.setattr(usb, "publish", unplug)
    with pytest.raises(OSError):
        usb.transfer(src, dst, merge=False, apply=True)
    assert list(snapshot(dst)) == [Path("a.mp3")]

    def race(temp, target, directory):
        (dst / target).write_bytes(b"someone else's mix")
        publish(temp, target, directory)

    monkeypatch.setattr(usb, "publish", race)
    with pytest.raises(FileExistsError):
        usb.transfer(src, dst, merge=False, apply=True)
    assert (dst / "b.mp3").read_bytes() == b"someone else's mix"
    with pytest.raises(AppError, match="Different destination"):
        usb.transfer(src, dst, merge=False, apply=True)


def test_overlapping_roots_links_and_space(tmp_path, monkeypatch):
    src, dst = tmp_path / "A", tmp_path / "B"
    dst.mkdir()
    put(src, "Music/a.mp3", b"track")
    with pytest.raises(AppError, match="separate"):
        usb.transfer(src, src / "Music", merge=True, apply=True)
    monkeypatch.setattr(usb.shutil, "disk_usage", lambda path: type("Usage", (), {"free": 0})())
    assert not usb.transfer(src, dst, merge=True, apply=False)["has_space"]
    with pytest.raises(AppError, match="bytes"):
        usb.transfer(src, dst, merge=True, apply=True)
    assert not list(dst.iterdir())
    try:
        (dst / "DJLIB").symlink_to(src, target_is_directory=True)
    except OSError:
        pytest.skip("Creating a symlink needs permission on this system")
    with pytest.raises(AppError, match="Linked"):
        usb.transfer(src, dst, merge=True, apply=True)


def test_merge_onelibrary_only_reports_native_playlist_limit(tmp_path):
    src, dst = tmp_path / "A", tmp_path / "B"
    dst.mkdir()
    put(src, "PIONEER/rekordbox/exportLibrary.db", b"native db")
    put(src, "Contents/song.flac", b"track")
    result = usb.transfer(src, dst, merge=True, apply=True)
    assert result["playlists"] == 0 and "OneLibrary-only" in result["warnings"][0]
    assert list(snapshot(dst).values()) == [b"track"]


def test_source_change_after_planning_never_publishes_wrong_bytes(tmp_path, monkeypatch):
    src, dst = tmp_path / "A", tmp_path / "B"
    dst.mkdir()
    song = put(src, "song.flac", b"planned")
    original = usb.write_entry

    def changed(*args):
        song.write_bytes(b"replacement")
        original(*args)

    monkeypatch.setattr(usb, "write_entry", changed)
    with pytest.raises(AppError, match="verification failed"):
        usb.transfer(src, dst, merge=False, apply=True)
    assert not snapshot(dst)
