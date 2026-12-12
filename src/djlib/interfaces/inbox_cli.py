"""Scan incoming purchases and promos, then recheck unresolved set requests."""

import os
import time
from pathlib import Path
from uuid import uuid4

import typer

from djlib.application.prep_records import Records
from djlib.audio.inspection import SUPPORTED_EXTENSIONS
from djlib.domain.errors import AppError
from djlib.interfaces import handles
from djlib.interfaces.envelope import envelope
from djlib.persistence.models import timestamp


def request_items(local, rid):
    rows, offset, revision = [], 0, None
    while True:
        page = local.request("GET", f"/requests/{rid}", params={"after": offset, "limit": 100})[
            "result"
        ]
        if revision is not None and revision != page["revision"]:
            raise AppError(
                "REQUEST_STALE", "This set changed during review. Run inbox check again."
            )
        revision = page["revision"]
        rows.extend(page["items"])
        offset = page.get("next_offset")
        if offset is None:
            return rows, revision


def recheck(local, rid):
    before, revision = request_items(local, rid)
    pending = {
        row["item_id"]
        for row in before
        if row["state"] != "satisfied" and row["input"]["kind"] == "named"
    }
    if not pending:
        return []
    local.request(
        "POST", f"/requests/{rid}/refresh", data={"revision": revision, "item_ids": sorted(pending)}
    )
    after, _ = request_items(local, rid)
    return [
        {
            "item_id": row["item_id"],
            "artist": row["accepted"]["artist"],
            "title": row["accepted"]["title"],
            "version": row["accepted"]["version"],
            "asset_revision_id": row["accepted"]["asset_revision_id"],
        }
        for row in after
        if row["item_id"] in pending and row["state"] == "satisfied"
    ]


def arrivals(local, job_id):
    params = {"limit": 100, "state": "succeeded"}
    result = []
    while True:
        page = local.request("GET", f"/jobs/{job_id}/items", params=params)["result"]
        for item in page["items"]:
            if item["result"].get("reused") is False:
                track = item["input"]
                result.append(
                    {
                        "artist": track["artist"],
                        "title": track["title"],
                        "version": track.get("version", ""),
                        "asset_revision_id": item["result"]["asset_revision_id"],
                    }
                )
        if page["next_cursor"] is None:
            return result
        params["after"] = page["next_cursor"]


def folder_signature(folders):
    entries = []
    for folder in folders:
        entries.append((folder, Path(folder).is_dir()))
        for root, _, names in os.walk(folder):
            for name in names:
                path = Path(root) / name
                if name.startswith("._") or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue
                try:
                    info = path.lstat()
                    entries.append((str(path), info.st_size, info.st_mtime_ns, info.st_ino))
                except FileNotFoundError:
                    continue
    return sorted(entries)


def register_inbox(app, client, emit, handled, panel):
    inbox = typer.Typer(
        help="Index incoming music and find newly filled track requests.", no_args_is_help=True
    )
    app.add_typer(inbox, name="inbox", rich_help_panel=panel)

    @inbox.command("add")
    @handled
    def add(ctx: typer.Context, folder: Path):
        """Allow and remember an incoming music folder for future inbox checks."""
        path = str(folder.expanduser().resolve())
        ctx.obj.add_roots([Path(path)])
        doc = Records(ctx.obj, "inbox").update(
            "folders", lambda old: {"folders": sorted({*(old or {}).get("folders", []), path})}
        )
        emit(envelope({"folders": doc["folders"]}))

    @inbox.command("list")
    @handled
    def folders(ctx: typer.Context):
        """List incoming music folders."""
        store = Records(ctx.obj, "inbox")
        emit(
            envelope(
                {
                    "folders": store.read("folders")["folders"]
                    if store.path("folders").exists()
                    else []
                }
            )
        )

    @inbox.command("remove")
    @handled
    def remove(ctx: typer.Context, folder: Path):
        """Stop watching a folder. Previously indexed tracks stay in the library."""
        path = str(folder.expanduser().resolve())

        def drop(old):
            if not old or path not in old["folders"]:
                raise AppError("NOT_FOUND", "This folder is outside the inbox.")
            return {"folders": [f for f in old["folders"] if f != path]}

        doc = Records(ctx.obj, "inbox").update("folders", drop)
        emit(envelope({"folders": doc["folders"]}))

    @inbox.command("recent")
    @handled
    def recent(ctx: typer.Context, limit: int = typer.Option(20, min=1, max=1000)):
        """List the latest newly indexed purchases and promos, including unrequested tracks."""
        batches = sorted(
            Records(ctx.obj, "inbox-arrivals").all(), key=lambda b: b["at"], reverse=True
        )
        tracks = [{"indexed_at": b["at"], **t} for b in batches for t in b["tracks"]]
        emit(envelope({"arrivals": tracks[:limit]}))

    @inbox.command("check")
    @handled
    def check(
        ctx: typer.Context,
        requested: str | None = typer.Option(
            None, "--set", help="Limit request matching to one set or wishlist."
        ),
    ):
        """Scan registered folders now, then show newly matched requests by set."""
        if not check_once(ctx, requested):
            raise typer.Exit(4)

    @inbox.command("watch")
    @handled
    def watch(
        ctx: typer.Context,
        interval: int = typer.Option(30, min=2, help="Seconds between directory checks."),
        requested: str | None = typer.Option(None, "--set"),
    ):
        """Check now, then recheck as music arrives. Ctrl+C stops watching."""
        store = Records(ctx.obj, "inbox")
        previous = None
        while True:
            signature = (
                folder_signature(store.read("folders")["folders"])
                if store.path("folders").exists()
                else []
            )
            if signature != previous:
                success = check_once(ctx, requested)
                previous = signature if success else None
            time.sleep(interval)

    def check_once(ctx, requested):
        local = client(ctx)
        store = Records(ctx.obj, "inbox")
        if not store.path("folders").exists() or not store.read("folders")["folders"]:
            raise AppError(
                "INBOX_EMPTY", "Register a purchase or promo folder with djlib inbox add."
            )
        target = handles.resolve(local, "request", requested) if requested else None
        scans, failed, incoming = [], [], []
        for path in store.read("folders")["folders"]:
            try:
                job = local.request(
                    "POST", "/scans", data={"path": path, "idempotency_key": f"inbox:{uuid4().hex}"}
                )["result"]
                done = local.wait(job["job_id"], timeout=3600)["result"]
                scans.append(
                    {
                        "folder": path,
                        "job_id": job["job_id"],
                        "state": done["state"],
                        "outcome": done.get("outcome"),
                    }
                )
                if done.get("result", {}).get("new_tracks"):
                    batch = arrivals(local, job["job_id"])
                    Records(ctx.obj, "inbox-arrivals").update(
                        job["job_id"], lambda _, batch=batch: {"at": timestamp(), "tracks": batch}
                    )
                    incoming.extend(batch)
                if done["state"] != "completed" or done.get("outcome") != "complete":
                    failed.append(path)
            except AppError as exc:
                failed.append(path)
                scans.append({"folder": path, "error": exc.message})
        sets = [{"request_id": target, "name": requested}] if target else []
        if not target:
            # Snapshot the list before refreshes change its sort order.
            params = {"limit": 100}
            while True:
                page = local.request("GET", "/requests", params=params)["result"]
                sets.extend(page["requests"])
                if not page["next_cursor"]:
                    break
                params["after"] = page["next_cursor"]
        matches, errors = [], []
        for row in sets:
            counts = row.get("counts")
            if counts and not any(
                counts.get(k, 1) for k in ("missing", "other_mix", "maybe", "to_check")
            ):
                # Only satisfied tracks and unidentified IDs remain. Neither can
                # be filled by refreshing named requests.
                continue
            try:
                added = recheck(local, row["request_id"])
                matches.extend({"set": row["name"], **track} for track in added)
            except AppError as exc:
                errors.append({"set": row["name"], "error": exc.message})
        emit(
            envelope(
                {
                    "scans": scans,
                    "arrivals": incoming,
                    "newly_satisfied": matches,
                    "request_errors": errors,
                }
            )
        )
        return not failed and not errors
