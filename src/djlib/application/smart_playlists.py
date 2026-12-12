"""Preview catalog matches and save the reviewed order as an ordinary exportable crate."""

import hashlib
import json
import re

from sqlalchemy import select

from djlib.application.catalog_paging import dj_summary
from djlib.application.service import new_id
from djlib.domain.errors import AppError
from djlib.domain.playlist_rules import PlaylistRules, SavePlaylist
from djlib.persistence.database import search_fold
from djlib.persistence.models import (
    Asset,
    AssetRevision,
    Collection,
    FileLocation,
    Membership,
    Recording,
)
from djlib.persistence.organization_models import RecordingAnnotation


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def matches(rules, artist, dj, genres, tags):
    if rules.artist and search_fold(rules.artist) not in search_fold(artist):
        return False
    for wanted, labels in [
        (rules.genre, genres),
        (rules.tag, tags),
        (rules.key, [dj["key"]]),
        (rules.set_role, [dj["set_role"]]),
    ]:
        if wanted and search_fold(wanted) not in {search_fold(label) for label in labels}:
            return False
    for value, lo, hi in [
        (dj["bpm"], rules.bpm_min, rules.bpm_max),
        (dj["energy"], rules.energy_min, rules.energy_max),
    ]:
        if lo is not None and (value is None or value < lo):
            return False
        if hi is not None and (value is None or value > hi):
            return False
    return True


def order_value(track, field):
    if field in {"bpm", "energy", "key"}:
        value = track["dj"][field]
        if field == "key" and value:
            wheel = re.fullmatch(r"(\d{1,2})([ABdm])", value)
            return (0, int(wheel[1]), wheel[2]) if wheel else (1, 0, value.casefold())
        return value
    return search_fold(track[field])


def selection(session, rules, *, pins=(), excludes=()):
    statement = (
        select(
            Recording.id,
            Recording.artist,
            Recording.title,
            Recording.version,
            AssetRevision.id,
            AssetRevision.sha256,
            AssetRevision.properties,
            RecordingAnnotation.annotations,
        )
        .select_from(Recording)
        .join(Asset, Asset.recording_id == Recording.id)
        .join(AssetRevision, AssetRevision.asset_id == Asset.id)
        .outerjoin(RecordingAnnotation, RecordingAnnotation.asset_revision_id == AssetRevision.id)
        .where(select(FileLocation.id).where(FileLocation.revision_id == AssetRevision.id).exists())
        .order_by(
            Recording.artist,
            Recording.title,
            Recording.id,
            AssetRevision.created_at.desc(),
            AssetRevision.id,
        )
    )
    known, unknown, selected = [], [], set()
    pinned, pin_ids, excluded = {}, set(pins), set(excludes)
    if len(pin_ids) != len(pins) or len(pins) > rules.limit or pin_ids & excluded:
        raise AppError(
            "PLAYLIST_RULE_INVALID",
            "Pins must be unique, within the track limit and outside the exclusions.",
        )
    missing_bpm, known_bpm = set(), set()
    for (
        recording_id,
        artist,
        title,
        version,
        revision_id,
        sha256,
        properties,
        annotations,
    ) in session.execute(statement.execution_options(yield_per=500)):
        annotations = annotations or {}
        embedded = properties.get("dj_tags") or {}
        genres = annotations.get("genres")
        dj = dj_summary(annotations, embedded)
        if dj["bpm"] is None:
            missing_bpm.add(recording_id)
        else:
            known_bpm.add(recording_id)
        pin = revision_id in pin_ids
        if revision_id in excluded or (
            not pin
            and (
                recording_id in selected
                or not matches(
                    rules,
                    artist,
                    dj,
                    embedded.get("genres", []) if genres is None else genres,
                    annotations.get("tags") or [],
                )
            )
        ):
            continue
        selected.add(recording_id)
        track = {
            "recording_id": recording_id,
            "asset_revision_id": revision_id,
            "artist": artist,
            "title": title,
            "version": version,
            "ref": sha256[:12],
            "properties": {"duration_seconds": properties.get("duration_seconds")},
            "dj": dj,
        }
        if pin:
            pinned[revision_id] = track
        else:
            (unknown if order_value(track, rules.sort_by) is None else known).append(track)
    pinned_recordings = {track["recording_id"] for track in pinned.values()}
    if len(pinned) != len(pins) or len(pinned_recordings) != len(pins):
        raise AppError(
            "PIN_UNAVAILABLE",
            "Every pinned file needs a catalog location and a distinct recording.",
        )
    known.sort(key=lambda track: order_value(track, rules.sort_by), reverse=rules.descending)
    tracks = [pinned[ref] for ref in pins] + [
        row for row in known + unknown if row["recording_id"] not in pinned_recordings
    ]
    tracks = tracks[: rules.limit]
    return {
        "rules": rules.model_dump(exclude_none=True),
        "tracks": tracks,
        "matched": len(selected),
        "library_missing_bpm": len(missing_bpm - known_bpm),
        "preview_id": digest([rules.model_dump(), tracks]),
    }


def preview(app, rules: PlaylistRules):
    with app.db.transaction() as session:
        return selection(session, rules)


def save(app, body: SavePlaylist):
    collection_id = "collection_" + digest(body.model_dump())[:32]
    with app.db.transaction() as session:
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        existing = session.get(Collection, collection_id)
        if existing:
            return {"collection_id": collection_id, "name": existing.name, "reused": True}
        result = selection(session, body.rules)
        if body.preview_id != result["preview_id"]:
            raise AppError(
                "PLAYLIST_STALE", "The selection changed. Preview the playlist again.", 409
            )
        if not result["tracks"]:
            raise AppError("PLAYLIST_EMPTY", "No tracks match. Broaden the rules or add metadata.")
        session.add(Collection(id=collection_id, name=body.name))
        session.flush()
        for position, track in enumerate(result["tracks"]):
            session.add(
                Membership(
                    id=new_id("membership"),
                    collection_id=collection_id,
                    recording_id=track["recording_id"],
                    revision_id=track["asset_revision_id"],
                    position=position,
                )
            )
    return {"collection_id": collection_id, "name": body.name, "reused": False}
