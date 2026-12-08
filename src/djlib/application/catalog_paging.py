"""Bounded rediscovery with query-bound keyset cursors and an insertion cutoff."""

import base64
import hashlib
import json
from collections import defaultdict
from datetime import datetime

from sqlalchemy import func, or_, select, tuple_

from djlib.domain.errors import AppError
from djlib.persistence.database import search_fold
from djlib.persistence.models import (
    Asset,
    AssetRevision,
    Collection,
    Delivery,
    FileLocation,
    Job,
    Membership,
    Recording,
    timestamp,
)
from djlib.persistence.organization_models import RecordingAnnotation
from djlib.persistence.request_models import RequestLedger


def _fold(column):
    return func.djlib_fold(column)


def _terms(query: str) -> list[str]:
    return (search_fold(query) or "").split()[:12]


def _context(kind, query, limit, after, key_size=2):
    if (
        not isinstance(query, str)
        or len(query) > 500
        or type(limit) is not int
        or not 1 <= limit <= 100
    ):
        raise AppError(
            "PAGE_INVALID", "Use a query up to 500 characters and a limit from 1 to 100."
        )
    scope = hashlib.sha256(json.dumps([kind, query]).encode()).hexdigest()
    if after is None:
        return {"scope": scope, "cutoff": timestamp(), "key": None}
    try:
        if not isinstance(after, str) or not 1 <= len(after) <= 8000:
            raise ValueError
        data = json.loads(base64.urlsafe_b64decode(after + "=" * (-len(after) % 4)))
        if set(data) != {"scope", "cutoff", "key"} or data["scope"] != scope:
            raise ValueError
        if not isinstance(data["cutoff"], str) or len(data["cutoff"]) > 40:
            raise ValueError
        if datetime.fromisoformat(data["cutoff"]).tzinfo is None:
            raise ValueError
        key = data["key"]
        if not isinstance(key, list) or len(key) != key_size:
            raise ValueError
        # Leading sort labels may be empty; trailing identifiers never are.
        if any(not isinstance(x, str) or len(x) > 1000 for x in key[:-2]):
            raise ValueError
        if any(not isinstance(x, str) or not 1 <= len(x) <= 200 for x in key[-2:]):
            raise ValueError
        return data
    except (ValueError, TypeError, KeyError, UnicodeError):
        raise AppError(
            "CURSOR_INVALID", "Use the next_cursor from the same listing and query."
        ) from None


def _result(kind, rows, total, limit, context, key):
    more = len(rows) > limit
    cursor = None
    if more:
        data = {**context, "key": key(rows[limit - 1])}
        cursor = (
            base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode())
            .decode()
            .rstrip("=")
        )
    return {
        kind: rows[:limit],
        "total": total,
        "limit": limit,
        "next_cursor": cursor,
        "snapshot_at": context["cutoff"],
        "snapshot_scope": "membership_created_by_cutoff; current_metadata_and_locations",
    }


def dj_summary(annotations: dict, tags: dict | None = None) -> dict:
    """Saved BPM/key with their provenance; embedded tags are read per track, not here."""
    tags = tags or {}
    bpm = annotations.get("bpm") or tags.get("bpm") or {}
    key = annotations.get("key") or tags.get("key") or {}
    return {
        "bpm": bpm.get("value"),
        "key": key.get("value"),
        "bpm_source": bpm.get("source"),
        "key_source": key.get("source"),
        "bpm_verified": bool(bpm.get("verified")),
        "key_verified": bool(key.get("verified")),
        "energy": annotations.get("energy"),
        "set_role": annotations.get("set_role"),
    }


def attach_dj(app, tracks: list[dict]) -> list[dict]:
    """Add saved BPM/key summaries to a page of tracks without changing frozen snapshots."""
    revisions = [track["asset_revision_id"] for track in tracks]
    with app.db.transaction() as session:
        saved = {
            row.asset_revision_id: row.annotations
            for row in session.scalars(
                select(RecordingAnnotation).where(
                    RecordingAnnotation.asset_revision_id.in_(revisions)
                )
            )
        }
    return [
        {
            **track,
            "dj": dj_summary(
                saved.get(track["asset_revision_id"]) or {},
                track.get("properties", {}).get("dj_tags"),
            ),
        }
        for track in tracks
    ]


def library(app, query="", limit=20, after=None):
    context = _context("library", query, limit, after, key_size=5)
    statement = (
        select(Recording, AssetRevision)
        .join(Asset, Asset.recording_id == Recording.id)
        .join(AssetRevision, AssetRevision.asset_id == Asset.id)
        .where(AssetRevision.created_at <= context["cutoff"])
    )
    # Every word must appear in the artist, title or version, ignoring case and accents.
    for term in _terms(query):
        statement = statement.where(
            or_(
                _fold(Recording.artist).contains(term, autoescape=True),
                _fold(Recording.title).contains(term, autoescape=True),
                _fold(Recording.version).contains(term, autoescape=True),
            )
        )
    order = (
        _fold(Recording.artist),
        _fold(Recording.title),
        _fold(Recording.version),
        Recording.id,
        AssetRevision.id,
    )
    with app.db.transaction() as session:
        total = session.scalar(select(func.count()).select_from(statement.subquery()))
        if context["key"]:
            statement = statement.where(tuple_(*order) > tuple(context["key"]))
        rows = session.execute(statement.order_by(*order).limit(limit + 1)).all()
        locations = defaultdict(list)
        if rows:
            for location in session.scalars(
                select(FileLocation)
                .where(FileLocation.revision_id.in_([r.id for _, r in rows]))
                .order_by(FileLocation.managed.desc(), FileLocation.path, FileLocation.id)
            ):
                locations[location.revision_id].append(location)
        annotations = (
            {
                row.asset_revision_id: row.annotations
                for row in session.scalars(
                    select(RecordingAnnotation).where(
                        RecordingAnnotation.asset_revision_id.in_([r.id for _, r in rows])
                    )
                )
            }
            if rows
            else {}
        )
        tracks = []
        for recording, revision in rows:
            candidates = locations[revision.id]
            primary = candidates[0] if candidates else None
            tracks.append(
                {
                    "recording_id": recording.id,
                    "asset_revision_id": revision.id,
                    "artist": recording.artist,
                    "title": recording.title,
                    "version": recording.version,
                    "sha256": revision.sha256,
                    "properties": revision.properties,
                    "path": primary.path if primary else None,
                    "managed": primary.managed if primary else False,
                    "identity_evidence": recording.evidence,
                    "locations": [
                        {"location_id": loc.id, "path": loc.path, "managed": loc.managed}
                        for loc in candidates
                    ],
                    "location_count": len(candidates),
                    "availability": "not_checked" if candidates else "no_recorded_location",
                    "last_known_path": revision.properties.get("last_known_path")
                    or revision.properties.get("indexed_path"),
                    "dj": dj_summary(
                        annotations.get(revision.id) or {}, revision.properties.get("dj_tags")
                    ),
                }
            )
    return _result(
        "tracks",
        tracks,
        total,
        limit,
        context,
        lambda r: [
            search_fold(r["artist"]) or "",
            search_fold(r["title"]) or "",
            search_fold(r["version"]) or "",
            r["recording_id"],
            r["asset_revision_id"],
        ],
    )


def saved(app, kind, query="", limit=20, after=None):
    context = _context(kind, query, limit, after)
    model, identifier = {
        "collections": (Collection, "collection_id"),
        "requests": (RequestLedger, "request_id"),
        "deliveries": (Delivery, "delivery_id"),
        "jobs": (Job, "job_id"),
    }[kind]
    name = model.request["name"].as_string() if kind in {"jobs", "deliveries"} else model.name
    columns = [model.id.label(identifier), name.label("name"), model.created_at]
    if kind == "collections":
        count = (
            select(func.count())
            .select_from(Membership)
            .where(Membership.collection_id == Collection.id)
            .scalar_subquery()
        )
        columns += [model.revision, count.label("track_count")]
    elif kind == "requests":
        columns += [
            model.revision,
            model.updated_at,
            func.json_array_length(model.items).label("total_items"),
            model.items.label("items"),
            model.request["hidden_tracks"].as_integer().label("hidden_tracks"),
        ]
    elif kind == "deliveries":
        columns += [
            model.revision,
            model.updated_at,
            model.job_id,
            model.request["workflow"].as_string().label("workflow"),
            model.request["phase"].as_string().label("phase"),
        ]
        for stage in (
            "imported",
            "analyzed",
            "native_exported",
            "device_library_checked",
            "hardware_playback",
        ):
            columns.append(model.evidence[stage]["outcome"].as_string().label(stage))
    else:
        columns += [model.kind, model.state, model.outcome, model.updated_at]
    statement = select(*columns).where(model.created_at <= context["cutoff"])
    searchable = [_fold(name), model.id]
    if kind == "jobs":
        searchable.append(model.kind)
    for term in _terms(query):
        statement = statement.where(
            or_(*(column.contains(term, autoescape=True) for column in searchable))
        )
    # Sets come newest first by when they were last checked: checking one again (which reuses
    # its saved list) brings it back to the top. The rest are newest first as made.
    newest = model.updated_at if kind == "requests" else model.created_at
    with app.db.transaction() as session:
        total = session.scalar(select(func.count()).select_from(statement.subquery()))
        if context["key"]:
            statement = statement.where(tuple_(newest, model.id) < tuple(context["key"]))
        rows = [
            dict(row)
            for row in session.execute(
                statement.order_by(newest.desc(), model.id.desc()).limit(limit + 1)
            ).mappings()
        ]
        made_from = (
            _made_from(session, [row["collection_id"] for row in rows])
            if kind == "collections"
            else {}
        )
    for row in rows:
        if kind == "deliveries":
            row["fresh_verification_performed"] = False
            row["evidence_scope"] = (
                "stored_operator_observations; inspect_and_verify_delivery_before_use"
            )
        if kind == "collections":
            row.update(app_state="not_tracked_here", device_state="not_tracked_here")
            row["request_id"] = made_from.get(row["collection_id"])
        if kind == "requests":
            row["counts"] = request_counts(row.pop("items"))
            if row.get("hidden_tracks") is None:  # a list copied whole, as most are
                row.pop("hidden_tracks", None)
    when = "updated_at" if kind == "requests" else "created_at"
    return _result(kind, rows, total, limit, context, lambda r: [r[when], r[identifier]])


def _made_from(session, collection_ids: list[str]) -> dict[str, str | None]:
    """The set each crate was collected from, by the collect job's key (None for a crate made
    another way): every Shazam import is called "Shazam", so a name alone can pair a new set
    with an old set's crate."""
    from djlib.persistence.models import Submission

    made_from: dict[str, str | None] = dict.fromkeys(collection_ids, None)
    if not made_from:
        return made_from
    for key, collection_id in session.execute(
        select(Submission.key, Job.result["collection_id"].as_string())
        .join(Job, Job.id == Submission.job_id)
        .where(
            Submission.key.startswith("request-collection:", autoescape=True),
            Job.result["collection_id"].as_string().in_(list(made_from)),
        )
        .order_by(Job.created_at)
    ):
        made_from[collection_id] = key.split(":")[1]
    return made_from


def crate_of(session, request_id: str) -> dict | None:
    """The newest crate collected from a set: ``{collection_id, name, created_at, tracks}``."""
    from djlib.persistence.models import Submission

    row = session.execute(
        select(Collection.id, Collection.name, Collection.created_at)
        .join(Job, Job.result["collection_id"].as_string() == Collection.id)
        .join(Submission, Submission.job_id == Job.id)
        .where(Submission.key.startswith(f"request-collection:{request_id}:", autoescape=True))
        .order_by(Collection.created_at.desc(), Collection.id.desc())
        .limit(1)
    ).first()
    if row is None:
        return None
    tracks = session.scalar(
        select(func.count()).select_from(Membership).where(Membership.collection_id == row.id)
    )
    return {
        "collection_id": row.id,
        "name": row.name,
        "created_at": row.created_at,
        "tracks": tracks or 0,
    }


def latest(app) -> dict:
    """What ``last`` names: the set checked most recently (a set checked again counts as new),
    and the crate made or used last, which is that set's crate when nothing newer was made."""
    with app.db.transaction() as session:
        newest_set = session.execute(
            select(RequestLedger.id, RequestLedger.updated_at)
            .order_by(RequestLedger.updated_at.desc(), RequestLedger.id.desc())
            .limit(1)
        ).first()
        newest_crate = session.execute(
            select(Collection.id, Collection.created_at)
            .order_by(Collection.created_at.desc(), Collection.id.desc())
            .limit(1)
        ).first()
        crate = newest_crate.id if newest_crate else None
        mine = crate_of(session, newest_set.id) if newest_set is not None else None
        # The set was checked after the newest crate was made: its own crate is the last one.
        if mine and (newest_crate is None or newest_set.updated_at >= newest_crate.created_at):
            crate = mine["collection_id"]
    return {"request_id": newest_set.id if newest_set else None, "collection_id": crate}


# The library holds the exact mix: one verified copy, several to pick from, or a copy djlib
# can't read just now. Same as `djlib set` (rekordbox_cli.OWNED_STATES).
OWNED_STATES = frozenset({"satisfied", "ambiguous", "unavailable"})


def request_counts(items: list[dict] | None) -> dict:
    """A saved set's tally in DJ words, the same as `djlib set`'s own column: owned (the exact
    mix), ids, other_mix (only another mix of it), maybe (a file under other credits the DJ can
    confirm) and missing. Only satisfied songs go into the crate; an owned song with two copies
    or an unreadable file waits until that is sorted, and ``to_check`` counts those (they are
    in ``owned`` too)."""
    counts = {"owned": 0, "missing": 0, "other_mix": 0, "ids": 0, "to_check": 0, "maybe": 0}
    for item in items or []:
        matches = {candidate.get("identity_match") for candidate in item.get("candidates") or []}
        if item.get("state") in OWNED_STATES:
            counts["owned"] += 1
            counts["to_check"] += item.get("state") != "satisfied"
        elif (item.get("input") or {}).get("kind") == "unknown":
            counts["ids"] += 1
        elif "similar_credits" in matches:
            # A file with the same title and mix under a shorter or longer artist credit.
            counts["maybe"] += 1
        elif any(
            candidate.get("identity_match") == "different_version"
            for candidate in item.get("candidates") or []
        ):
            counts["other_mix"] += 1
        else:
            counts["missing"] += 1
    return counts


def in_crate(items: list[dict] | None) -> int:
    """How many files a crate from these items holds: one per owned file, however often the
    set lists the song."""
    return len(
        {
            (item.get("accepted") or {}).get("asset_revision_id") or item.get("item_id")
            for item in items or []
            if item.get("state") == "satisfied"
        }
    )


def summary(app, recent: int = 5) -> dict:
    """Counts for a home screen: catalog, analysis coverage, saved work and active jobs."""
    import json as _json

    from djlib.persistence.models import Collection, Delivery, Job

    with app.db.transaction() as session:
        tracks = session.scalar(select(func.count()).select_from(Recording)) or 0
        annotations = list(session.scalars(select(RecordingAnnotation.annotations)))
        collections = [
            {"collection_id": c.id, "name": c.name, "created_at": c.created_at, "tracks": n}
            for c, n in session.execute(
                select(
                    Collection,
                    select(func.count())
                    .select_from(Membership)
                    .where(Membership.collection_id == Collection.id)
                    .scalar_subquery(),
                )
                .order_by(Collection.created_at.desc())
                .limit(recent)
            )
        ]
        made_from = _made_from(session, [row["collection_id"] for row in collections])
        for row in collections:
            row["request_id"] = made_from[row["collection_id"]]
        requests = []
        for ledger in session.scalars(
            select(RequestLedger).order_by(RequestLedger.updated_at.desc()).limit(recent)
        ):
            states = [item.get("state") for item in ledger.items or []]
            requests.append(
                {
                    "request_id": ledger.id,
                    "revision": ledger.revision,
                    "name": ledger.name,
                    "songs": len(states),
                    "needs_check": sum(1 for s in states if s in {"unavailable", "ambiguous"}),
                    # Two copies of one owned song: the DJ picks one (djlib ui).
                    "to_pick": states.count("ambiguous"),
                    "owned": states.count("satisfied"),
                    # What a crate holds: a song listed twice is one file in it.
                    "in_crate": in_crate(ledger.items),
                    "missing": states.count("missing"),
                    "unresolved": sum(1 for s in states if s not in {"satisfied"}),
                    # The tally `djlib requests` shows, so both screens agree.
                    "counts": request_counts(ledger.items),
                    # A copied tracklist cut short: the songs it hid were never checked.
                    **(
                        {"hidden_tracks": hidden}
                        if (hidden := (ledger.request or {}).get("hidden_tracks"))
                        else {}
                    ),
                }
            )
        # A set checked again comes back to the top while its crate may be older than the
        # newest five: its line still shows that crate, rather than asking for a new one.
        listed = {row["collection_id"] for row in collections}
        for row in requests:
            crate = crate_of(session, row["request_id"])
            if crate is not None and crate["collection_id"] not in listed:
                listed.add(crate["collection_id"])
                collections.append({**crate, "request_id": row["request_id"]})
        counts = {
            "collections": session.scalar(select(func.count()).select_from(Collection)) or 0,
            "request_lists": session.scalar(select(func.count()).select_from(RequestLedger)) or 0,
            "deliveries": session.scalar(select(func.count()).select_from(Delivery)) or 0,
            "active_jobs": session.scalar(
                select(func.count()).select_from(Job).where(Job.state.in_(("queued", "running")))
            )
            or 0,
        }
    try:
        synced = _json.loads(
            (app.workspace.runtime / "rekordbox-anlz.json").read_text(encoding="utf-8")
        ).get("synced_at")
    except (OSError, ValueError):
        synced = None
    return {
        "workspace": str(app.workspace.root),
        "tracks": tracks,
        "with_bpm": sum(1 for a in annotations if (a or {}).get("bpm")),
        "with_key": sum(1 for a in annotations if (a or {}).get("key")),
        "rekordbox_analysis_synced_at": synced,
        **counts,
        "recent_collections": collections,
        "recent_requests": requests,
        "last": latest(app),
    }
