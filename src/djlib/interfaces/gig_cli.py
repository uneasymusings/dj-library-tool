"""Gig snapshots, pair readback, venue history and edit-specific booth notes."""

from contextlib import nullcontext
from pathlib import Path
from typing import Annotated

import typer

from djlib.application import gig_book
from djlib.application.prep_records import Records
from djlib.domain.errors import AppError
from djlib.exporting.device_readback import inspect_device
from djlib.exporting.gig_pair import check_pair
from djlib.exporting.usb_check import library_state
from djlib.interfaces import handles, terminal
from djlib.interfaces.envelope import envelope
from djlib.interfaces.rekordbox_cli import remembered
from djlib.persistence.models import timestamp


def crate(local, reference):
    cid = handles.resolve(local, "collection", reference)
    return local.request("GET", f"/prep/crates/{cid}")["result"]


def input_text(path):
    with path.open("rb") as f:
        data = f.read(10_000_001)
    if len(data) > 10_000_000:
        raise AppError("INPUT_TOO_LARGE", "Choose an export under 10 MB.")
    try:
        return data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeError as exc:
        raise AppError("INPUT_INVALID", "Use a UTF-8 or BOM-marked UTF-16 text export.") from exc


def register_gig(app, client, emit, handled, panel):
    gig = typer.Typer(
        help="Pack a gig, check both sticks and review the night.", no_args_is_help=True
    )
    app.add_typer(gig, name="gig", rich_help_panel=panel)

    @gig.command("freeze")
    @handled
    def freeze(
        ctx: typer.Context,
        name: str,
        source: str = typer.Option(..., "--crate"),
        venue: str = typer.Option(...),
        date: str = typer.Option(..., help="YYYY-MM-DD"),
        deck: str = typer.Option(..., help="cdj-2000nxs, cdj-3000, xdj-rx3 or opus-quad"),
        playlist: str | None = typer.Option(None, help="Exact playlist name on the player."),
    ):
        """Freeze this crate's exact edits and order for one night."""
        selected = crate(client(ctx), source)
        native = remembered(ctx.obj).get(selected["collection_id"], {}).get("playlist")
        record = gig_book.freeze(
            Records(ctx.obj, "gigs"),
            name,
            selected,
            venue,
            date,
            deck,
            playlist or native or selected["name"],
        )
        emit(envelope(gig_book.overview(record)))

    @gig.command("crate")
    @handled
    def recall_crate(ctx: typer.Context, name: str, save: str | None = typer.Option(None)):
        """Recover the frozen running order as a regular crate for export."""
        record = Records(ctx.obj, "gigs").read(name)
        emit(
            client(ctx).request(
                "POST",
                "/prep/editions",
                data={
                    "name": save or record["playlist"],
                    "revisions": [row["asset_revision_id"] for row in record["tracks"]],
                },
            )
        )

    @gig.command("list")
    @handled
    def list_gigs(ctx: typer.Context):
        """List the gigs saved in this workspace."""
        records = sorted(Records(ctx.obj, "gigs").all(), key=lambda g: g["date"], reverse=True)
        emit(envelope({"gigs": [gig_book.overview(g) for g in records]}))

    @gig.command("show")
    @handled
    def show(ctx: typer.Context, name: str):
        """See the frozen tracks, last dated readback, history and booth notes."""
        emit(envelope(Records(ctx.obj, "gigs").read(name)))

    @gig.command("status")
    @handled
    def status(ctx: typer.Context, name: str):
        """Check if a previous full readback is visibly stale, without reading audio."""
        gig_doc = Records(ctx.obj, "gigs").read(name)
        last = gig_doc.get("last_check")
        if not last:
            emit(envelope({"gig": name, "status": "full_check_needed"}))
            return
        statuses = {}
        for role in ("main", "backup"):
            side = last[role]
            try:
                device = inspect_device(side["volume"])
                if not device["is_mount_point"]:
                    state = "offline"
                elif device["volume_identity"]["value"] != side.get("identity"):
                    state = "volume_changed"
                elif library_state(Path(side["volume"])) != side.get("library_stamp"):
                    state = "device_library_changed"
                else:
                    state = "audio_recheck_needed"
            except (OSError, AppError):
                state = "offline"
            statuses[role] = state
        emit(
            envelope(
                {
                    "gig": name,
                    "last_full_check": last["checked_at"],
                    "previously_verified": last["pair_verified"],
                    **statuses,
                }
            )
        )

    @gig.command("check")
    @handled
    def check(
        ctx: typer.Context,
        name: str,
        main: Annotated[Path | None, typer.Argument(help="Main USB mount path.")] = None,
        backup: Annotated[Path | None, typer.Argument(help="Backup USB mount path.")] = None,
        quick: bool = typer.Option(False, "--quick"),
    ):
        """Read both mounted USBs. Use --quick for file-size inventory only."""
        store = Records(ctx.obj, "gigs")
        record = store.read(name)
        previous = record.get("last_check", {})
        prior_paths = previous or record.get("last_inventory")
        if main is None and backup is None and prior_paths:
            main, backup = (Path(prior_paths[role]["volume"]) for role in ("main", "backup"))
        if main is None or backup is None:
            raise AppError("PAIR_REQUIRED", "Pass both USB mount paths for the first full check.")
        term = terminal.current()
        with nullcontext() if term.json else term.err.status("Reading USB volumes…") as status:
            result = check_pair(
                record, main, backup, quick, progress=status.update if status else None
            )
        result["changed_volumes"] = [
            role
            for role in ("main", "backup")
            if previous.get(role, {}).get("identity")
            and result[role].get("identity")
            and previous[role]["identity"] != result[role]["identity"]
        ]
        key = "last_inventory" if quick else "last_check"

        def remember(old):
            if old.get(key, {}).get("checked_at", "") > result["checked_at"]:
                return old
            return {**old, key: result}

        store.update(name, remember)
        emit(envelope(result))
        if (not quick and not result["pair_verified"]) or any(
            result[r]["status"] == "unavailable" for r in ("main", "backup")
        ):
            raise typer.Exit(4)

    @gig.command("history")
    @handled
    def history(
        ctx: typer.Context, name: str, file: Path, replace: bool = typer.Option(False, "--replace")
    ):
        """Import played order from an artist/title CSV, TSV or tracklist."""
        store = Records(ctx.obj, "gigs")
        report = gig_book.history(store.read(name), input_text(file))

        def save(old):
            if old.get("history") not in (None, report) and not replace:
                raise AppError(
                    "HISTORY_EXISTS",
                    "This gig already has a different history. Use --replace to correct it.",
                )
            return {**old, "history": report}

        store.update(name, save)
        emit(envelope(report))

    @gig.command("rotation")
    @handled
    def rotation(ctx: typer.Context, venue: str):
        """Show plays and repeat nights across this venue's imported histories."""
        emit(envelope(gig_book.rotation(Records(ctx.obj, "gigs").all(), venue)))

    @gig.command("note")
    @handled
    def note(
        ctx: typer.Context,
        name: str,
        text: str,
        track: str | None = typer.Option(None, help="File hash prefix from gig show."),
    ):
        """Save a booth observation, optionally attached to one exact bounce."""
        if not text.strip():
            raise AppError("INPUT_INVALID", "Enter a booth note.")

        def add(old):
            if old is None:
                raise AppError("NOT_FOUND", "Freeze this gig first.")
            row = {"text": text.strip(), "at": timestamp()}
            if track:
                matches = [r for r in old["tracks"] if r["sha256"].startswith(track.lower())]
                if len(matches) != 1:
                    raise AppError("TRACK_UNRESOLVED", "Choose a unique hash from gig show.")
                row.update(track=matches[0]["label"], sha256=matches[0]["sha256"])
            return {**old, "notes": [*old.get("notes", []), row]}

        result = Records(ctx.obj, "gigs").update(name, add)
        emit(envelope(result["notes"][-1]))
