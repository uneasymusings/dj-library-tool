"""Named smart rules with track overrides, reviewable changes and frozen editions."""

import typer

from djlib.application.playlist_prompt import interpret
from djlib.application.prep_records import Records
from djlib.domain.errors import AppError
from djlib.domain.playlist_rules import PlaylistPrompt
from djlib.interfaces.envelope import envelope


def selection(local, doc):
    return local.request(
        "POST", "/prep/rules/preview", data={k: doc[k] for k in ("rules", "pins", "excludes")}
    )["result"]


def refs(local, values):
    return [
        local.request("GET", "/prep/revisions/" + v)["result"]["asset_revision_id"] for v in values
    ]


def list_tracks(rows):
    return [
        {
            "track": f"{r['artist']} – {r['title']}"
            + (f" ({r['version']})" if r["version"] else ""),
            "revision": r["asset_revision_id"],
            "bpm": r["dj"]["bpm"],
            "key": r["dj"]["key"],
            "ref": r.get("ref"),
            "duration_seconds": r.get("properties", {}).get("duration_seconds"),
        }
        for r in rows
    ]


def changes(old, new):
    a = {r["revision"]: i for i, r in enumerate(old, 1)}
    b = {r["revision"]: i for i, r in enumerate(new, 1)}
    return {
        "added": [r for r in new if r["revision"] not in a],
        "removed": [r for r in old if r["revision"] not in b],
        "moved": [
            {"track": r["track"], "from": a[r["revision"]], "to": i}
            for i, r in enumerate(new, 1)
            if r["revision"] in a and a[r["revision"]] != i
        ],
    }


def rule_preview(doc, result):
    rows = list_tracks(result["tracks"])
    return envelope(
        {
            **{k: doc[k] for k in ("name", "rules", "pins", "excludes")},
            **{k: result[k] for k in ("preview_id", "matched", "library_missing_bpm")},
            **changes(doc["baseline"], rows),
            "tracks": rows,
        }
    )


def register_rules(app, client, emit, handled, panel):
    rules = typer.Typer(
        help="Save a smart rule, review changes and freeze a crate.", no_args_is_help=True
    )
    app.add_typer(rules, name="rules", rich_help_panel=panel)

    @rules.command("set")
    @handled
    def set_rule(
        ctx: typer.Context,
        name: str,
        prompt: str | None = typer.Argument(None),
        pin: list[str] | None = typer.Option(None),
        exclude: list[str] | None = typer.Option(None),
        skip_played: list[str] | None = typer.Option(
            None,
            "--skip-played",
            help="Exclude packed edits matched in this gig history. Repeat for more gigs.",
        ),
        clear_pins: bool = typer.Option(False, "--clear-pins"),
        clear_excludes: bool = typer.Option(False, "--clear-excludes"),
        model: str | None = typer.Option(None),
    ):
        """Create or edit a rule. --pin and --exclude each replace that list of exact files."""
        local = client(ctx)
        new_rules = (
            interpret(PlaylistPrompt(prompt=prompt, model=model)).model_dump(exclude_none=True)
            if prompt
            else None
        )
        pins, excludes = refs(local, pin or []), refs(local, exclude or [])
        history_excludes = []
        for gig_name in skip_played or []:
            gig = Records(ctx.obj, "gigs").read(gig_name)
            if "history" not in gig:
                raise AppError("HISTORY_REQUIRED", f"Import a play history for {gig_name} first.")
            played = {r["packed_sha256"] for r in gig["history"]["played"]}
            history_excludes.extend(
                r["asset_revision_id"] for r in gig["tracks"] if r["sha256"] in played
            )

        preview = {}

        def save(old):
            if old is None and not new_rules:
                raise AppError("RULE_REQUIRED", "Describe the playlist when creating a rule.")
            doc = {
                **(old or {}),
                "rules": new_rules or old["rules"],
                "pins": pins if pin or clear_pins else (old or {}).get("pins", []),
                "excludes": excludes
                if exclude or clear_excludes
                else (old or {}).get("excludes", []),
            }
            doc["excludes"] = list(dict.fromkeys(doc["excludes"] + history_excludes))
            preview.update(selection(local, doc))
            if "baseline" not in doc:
                doc["baseline"] = list_tracks(preview["tracks"])
            return doc

        doc = Records(ctx.obj, "rules").update(name, save)
        emit(rule_preview(doc, preview))

    @rules.command("list")
    @handled
    def list_rules(ctx: typer.Context):
        """List saved smart rules."""
        emit(envelope({"rules": [r["name"] for r in Records(ctx.obj, "rules").all()]}))

    @rules.command("review")
    @handled
    def review(ctx: typer.Context, name: str):
        """Re-evaluate against today's catalog and compare with the last edition."""
        doc = Records(ctx.obj, "rules").read(name)
        emit(rule_preview(doc, selection(client(ctx), doc)))

    @rules.command("freeze")
    @handled
    def freeze(
        ctx: typer.Context,
        name: str,
        edition: str,
        preview_id: str | None = typer.Option(
            None, help="Require the exact selection from review."
        ),
    ):
        """Save the current running order as an exportable crate and remember this baseline."""
        local = client(ctx)

        def save(doc):
            if doc is None:
                raise AppError("NOT_FOUND", "Create the rule first.")
            result = selection(local, doc)
            if preview_id and preview_id != result["preview_id"]:
                raise AppError("PLAYLIST_STALE", "The selection changed. Review the rule again.")
            rows = list_tracks(result["tracks"])
            if not rows:
                raise AppError("PLAYLIST_EMPTY", "Broaden the rules before freezing this edition.")
            created = local.request(
                "POST",
                "/prep/editions",
                data={"name": edition, "revisions": [r["revision"] for r in rows]},
            )["result"]
            return {**doc, "baseline": rows, "edition": created}

        doc = Records(ctx.obj, "rules").update(name, save)
        emit(envelope(doc["edition"]))
