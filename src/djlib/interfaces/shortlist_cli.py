"""Local audition and metadata-only handoffs for two DJs."""

import os
import tempfile
import webbrowser
from enum import StrEnum
from pathlib import Path

import typer

from djlib.application.gig_book import title
from djlib.application.prep_records import Records
from djlib.application.shortlists import Shortlist, compare, shortlist
from djlib.domain.errors import AppError
from djlib.exporting.usb_transfer import publish
from djlib.interfaces import terminal
from djlib.interfaces.edit_audition import audition_page, edit_choice
from djlib.interfaces.envelope import envelope
from djlib.interfaces.gig_cli import crate, input_text


class Pick(StrEnum):
    a = "a"
    b = "b"
    both = "both"


def pair(local, a, b):
    tracks = [local.request("GET", f"/prep/revisions/{ref}")["result"] for ref in (a, b)]
    if tracks[0]["sha256"] == tracks[1]["sha256"]:
        raise AppError("SAME_FILE", "Choose two different files.")
    return tracks


def pair_key(tracks):
    return "-".join(sorted(t["sha256"] for t in tracks))


def register_shortlists(app, client, emit, handled, panel):
    edits = typer.Typer(help="Hear two edits and choose files for a crate.", no_args_is_help=True)
    b2b = typer.Typer(help="Compare just the music two DJs shortlisted.", no_args_is_help=True)
    app.add_typer(edits, name="edits", rich_help_panel=panel)
    app.add_typer(b2b, name="b2b", rich_help_panel=panel)

    @edits.command("search")
    @handled
    def search(
        ctx: typer.Context,
        query: str,
        limit: int | None = typer.Option(
            None, min=1, help="Show up to 50 by default, all in JSON."
        ),
    ):
        """Find edit references by artist, title or mix name."""
        local = client(ctx)
        if limit is None and not terminal.current().json:
            limit = 50
        params = {"query": query, "limit": min(limit or 100, 100)}
        rows = []
        while True:
            page = local.request("GET", "/library", params=params)["result"]
            rows.extend(
                {
                    "ref": r["sha256"][:12],
                    "track": title(r),
                    "seconds": r["properties"].get("duration_seconds"),
                    "bpm": r["dj"]["bpm"],
                    "key": r["dj"]["key"],
                }
                for r in page["tracks"]
            )
            if not page["next_cursor"] or (limit is not None and len(rows) >= limit):
                break
            params["after"] = page["next_cursor"]
        emit(envelope({"edits": rows[:limit], "total": page["total"]}))

    @edits.command("log")
    @handled
    def edit_log(ctx: typer.Context, reference: str):
        """Trace one exact edit through gig packs, USB reports and booth notes."""
        row = client(ctx).request("GET", f"/prep/revisions/{reference}")["result"]
        digest = row["sha256"]
        nights = []
        for gig in sorted(Records(ctx.obj, "gigs").all(), key=lambda g: g["date"], reverse=True):
            if any(t["sha256"] == digest for t in gig["tracks"]):
                nights.append(
                    {
                        "gig": gig["name"],
                        "date": gig["date"],
                        "venue": gig["venue"],
                        "pair_verified_at_last_check": gig.get("last_check", {}).get(
                            "pair_verified"
                        ),
                        "label_plays": sum(
                            p["packed_sha256"] == digest for p in gig["history"]["played"]
                        )
                        if "history" in gig
                        else None,
                        "booth_notes": [
                            n["text"] for n in gig.get("notes", []) if n.get("sha256") == digest
                        ],
                    }
                )
        emit(envelope({"track": title(row), "sha256": digest, "gigs": nights}))

    @edits.command("audition")
    @handled
    def audition(
        ctx: typer.Context, a: str, b: str, open_page: bool = typer.Option(True, "--open/--no-open")
    ):
        """Listen to intros and endings and switch at the same elapsed time."""
        tracks = pair(client(ctx), a, b)
        page = audition_page(ctx.obj, tracks)
        if open_page:
            webbrowser.open(page.as_uri())
        store = Records(ctx.obj, "edit-preferences")
        key = pair_key(tracks)
        preference = store.read(key)["keep"] if store.path(key).exists() else None
        emit(
            envelope(
                {
                    "page": str(page),
                    "a": title(tracks[0]),
                    "b": title(tracks[1]),
                    "preferred_files": preference,
                }
            )
        )

    @edits.command("choose")
    @handled
    def choose(
        ctx: typer.Context,
        a: str,
        b: str,
        pick: Pick | None = typer.Option(None),
        remember: bool = typer.Option(False, "--remember"),
        source: str | None = typer.Option(None, "--crate"),
        save: str | None = typer.Option(None, help="Name of the edited crate edition."),
    ):
        """Keep A, B or both. Omit --pick to reuse your saved preference for this pair."""
        if bool(source) != bool(save) or not (source or remember):
            raise AppError(
                "INPUT_INVALID",
                "Use --crate and --save together, or --remember to save a preference.",
            )
        local = client(ctx)
        tracks = pair(local, a, b)
        key = pair_key(tracks)
        store = Records(ctx.obj, "edit-preferences")
        hashes = [r["sha256"] for r in tracks]
        if pick is None:
            keep = store.read(key)["keep"]
            pick = Pick.both if len(keep) == 2 else Pick.a if hashes[0] in keep else Pick.b
        keep = {"a": hashes[:1], "b": hashes[1:], "both": hashes}[pick]
        result = {"keep": keep}
        if source:
            revisions = edit_choice(tracks, pick, crate(local, source))
            result.update(
                local.request(
                    "POST", "/prep/editions", data={"name": save, "revisions": revisions}
                )["result"]
            )
        if remember:
            store.update(key, lambda _: {"keep": keep})
        emit(envelope(result))

    @b2b.command("export")
    @handled
    def export(ctx: typer.Context, source: str, file: Path):
        """Share the selected crate's order, labels and file fingerprints."""
        data = shortlist(crate(client(ctx), source)).model_dump_json(indent=2)
        try:
            with tempfile.TemporaryDirectory(dir=file.parent, prefix=".djlib-shortlist-") as folder:
                staged = Path(folder).resolve() / "shortlist.json"
                with staged.open("w", encoding="utf-8") as out:
                    out.write(data)
                    out.flush()
                    os.fsync(out.fileno())
                directory = os.open(file.parent, os.O_RDONLY) if os.name != "nt" else None
                try:
                    publish(staged, file.absolute(), directory)
                finally:
                    if directory is not None:
                        os.close(directory)
        except FileExistsError as exc:
            raise AppError("FILE_EXISTS", "Choose a new filename for the shortlist.") from exc
        emit(envelope({"shortlist": str(file.resolve())}))

    @b2b.command("compare")
    @handled
    def compare_lists(ctx: typer.Context, source: str, partner: Path):
        """Find shared handoff tracks, different edits and each DJ's unique picks."""
        mine = shortlist(crate(client(ctx), source))
        theirs = Shortlist.model_validate_json(input_text(partner))
        emit(envelope(compare(mine, theirs)))
