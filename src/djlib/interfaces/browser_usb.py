"""Mounted USBs only. The browser never supplies paths for reads or writes."""

import asyncio
import ctypes
import json
import os
import plistlib
import secrets
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Literal

from filelock import Timeout
from pydantic import Field

from djlib.application import gig_book
from djlib.application.prep_records import Records
from djlib.application.smart_playlists import digest
from djlib.domain.contracts import Contract
from djlib.domain.errors import AppError
from djlib.domain.playlist_rules import CrateName
from djlib.exporting import device_readback, usb_transfer
from djlib.exporting.gig_pair import check_and_remember
from djlib.exporting.targets import target_profiles
from djlib.interfaces.desktop_workflow import action_lock, collection_fingerprint
from djlib.interfaces.envelope import envelope


class Freeze(Contract):
    name: CrateName
    venue: CrateName
    date: str
    playlist: CrateName
    deck: str
    fingerprint: str


class Operation(Contract):
    mode: Literal["copy", "merge", "check", "inventory"]
    source: str
    destination: str
    gig: CrateName | None = None
    confirmation: str | None = Field(None, min_length=16, max_length=100)


def linux_roots(rows, external=False):
    for row in rows:
        usb = external or row.get("tran") == "usb" or row.get("rm") in (True, "1")
        if usb and row.get("mountpoint"):
            yield Path(row["mountpoint"])
        yield from linux_roots(row.get("children", []), usb)


def mounts():
    if sys.platform == "darwin":
        for path in Path("/Volumes").iterdir():
            if path.is_symlink() or not path.is_mount():
                continue
            try:
                info = device_readback._diskutil_info(str(path))
                if info.get("Internal") is False and info.get("BusProtocol") == "USB":
                    yield path
            except (ValueError, OSError, plistlib.InvalidFileException, subprocess.SubprocessError):
                continue
    elif sys.platform == "win32":
        for value in os.listdrives():
            if ctypes.windll.kernel32.GetDriveTypeW(value) == 2:
                yield Path(value)
    elif sys.platform.startswith("linux"):
        listed = subprocess.run(
            ["lsblk", "-J", "-o", "NAME,TRAN,RM,MOUNTPOINT"],
            capture_output=True,
            timeout=8,
            check=True,
        )
        yield from linux_roots(json.loads(listed.stdout)["blockdevices"])


def drives():
    result = {}
    try:
        for path in mounts():
            try:
                if (
                    path.is_symlink()
                    or path.resolve() != path
                    or path == Path("/")
                    or not path.is_mount()
                ):
                    continue
                device = device_readback.inspect_device(str(path))
                if not device["is_mount_point"] or not device["volume_unchanged"]:
                    continue
                info = device["volume_identity"]
                key = digest([str(path), info])
                result[key] = {
                    "id": key,
                    "path": str(path),
                    "free": shutil.disk_usage(path).free,
                    "filesystem": info.get("filesystem"),
                    "identity": info["value"],
                    "device": info["stat_device"],
                    "disk": info.get("parent_device_identifier"),
                }
            except (OSError, AppError):
                continue
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise AppError("USB_LIST", "Could not list USBs. Check the mounts and try again.") from exc
    return result


def pair(body):
    available = drives()
    a, b = available.get(body.source), available.get(body.destination)
    if not a or not b:
        raise AppError("USB_CHANGED", "Drive missing or changed. Refresh the drive list.")
    for key in ("identity", "device", "disk"):
        if a[key] is not None and a[key] == b[key]:
            raise AppError("SAME_VOLUME", "Choose two separate physical USBs.")
    return Path(a["path"]), Path(b["path"])


class USBRunner:
    """Keep one operation per coordinator and one single-use transfer confirmation."""

    def __init__(self, store):
        self.store = store
        self.task = None
        self.current = None
        self.pending = None

    @property
    def active(self):
        return self.task and not self.task.done()

    def start(self, body):
        if self.active:
            raise AppError("USB_BUSY", "Wait for the current USB action to finish.", 409)
        binding = (body.mode, body.source, body.destination)
        expected = None
        if body.confirmation:
            if not self.pending or self.pending[:2] != (body.confirmation, binding):
                raise AppError("USB_STALE", "Preview this transfer again.", 409)
            expected = self.pending[2]
        self.pending = None
        self.current = {
            "id": secrets.token_hex(16),
            "state": "running",
            "mode": body.mode,
            "source": body.source,
            "destination": body.destination,
            "gig": body.gig,
            "progress": "Checking mounted drives…",
        }
        self.task = asyncio.create_task(self.run(body, binding, expected))
        return self.current.copy()

    async def run(self, body, binding, expected):
        def progress(text):
            self.current["progress"] = text

        def execute():
            with action_lock().acquire(timeout=0):
                source, destination = pair(body)
                if body.mode in ("check", "inventory"):
                    if not body.gig:
                        raise AppError("GIG_REQUIRED", "Choose a frozen gig.")
                    return check_and_remember(
                        self.store,
                        self.store.read(body.gig),
                        source,
                        destination,
                        body.mode == "inventory",
                        progress=progress,
                    )
                return usb_transfer.transfer(
                    source,
                    destination,
                    merge=body.mode == "merge",
                    apply=expected is not None,
                    progress=progress,
                    expected_plan=expected,
                    before_write=lambda: pair(body),
                )

        try:
            result = await asyncio.to_thread(execute)
            if result.get("applied") is False and result["has_space"] and result["new_files"]:
                token = secrets.token_urlsafe()
                self.pending = (token, binding, result["plan_id"])
                result["confirmation"] = token
            self.current.update(state="completed", result=result)
        except Timeout:
            self.current.update(
                state="failed", error="Finish the current rekordbox or USB action first."
            )
        except (AppError, OSError, ValueError) as exc:
            self.current.update(state="failed", error=str(exc))
        except Exception:
            self.current.update(
                state="failed", error="USB action interrupted. Check both drives before retrying."
            )


def register_http(app, application):
    store = Records(application.workspace, "gigs")
    runner = USBRunner(store)
    app.state.usb_runner = runner

    @app.get("/prep/usb")
    def options():
        return envelope(
            {
                "drives": list(drives().values()),
                "gigs": [
                    {**gig_book.overview(g), "collection_id": g["collection_id"]}
                    for g in sorted(store.all(), key=lambda g: g["date"], reverse=True)
                ],
                "decks": {key: p["name"] for key, p in target_profiles().items()},
            }
        )

    @app.post("/collections/{collection_id}/freeze")
    def freeze(collection_id: str, body: Freeze):
        crate = application.collection(collection_id)
        if collection_fingerprint(crate) != body.fingerprint:
            raise AppError("CRATE_CHANGED", "The crate changed. Review the order again.", 409)
        record = gig_book.freeze(
            store, body.name, crate, body.venue, body.date, body.deck, body.playlist
        )
        return envelope(gig_book.overview(record))

    @app.get("/prep/usb/status")
    async def status():
        return envelope(runner.current or {"state": "idle"})

    @app.post("/prep/usb")
    async def start(body: Operation):
        return envelope(runner.start(body))
