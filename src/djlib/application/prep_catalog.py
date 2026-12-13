"""Exact catalog revisions for gig preparation and immutable, ordered crate editions."""

import re

from pydantic import Field
from sqlalchemy import select

from djlib.application import smart_playlists
from djlib.application.catalog_paging import dj_summary
from djlib.application.service import new_id
from djlib.domain.contracts import Contract
from djlib.domain.errors import AppError
from djlib.domain.playlist_rules import CrateName, PlaylistRules
from djlib.persistence.models import (
    Asset,
    AssetRevision,
    Collection,
    FileLocation,
    Membership,
    Recording,
)
from djlib.persistence.organization_models import RecordingAnnotation


class Edition(Contract):
    name: CrateName
    revisions: list[str] = Field(min_length=1, max_length=10000)


class AlternateEdition(Contract):
    name: CrateName
    revision: int = Field(ge=1)
    alternates: dict[str, str] = Field(min_length=1, max_length=1000)


class LiveSelection(Contract):
    rules: PlaylistRules
    pins: list[str] = Field(default_factory=list, max_length=1000)
    excludes: list[str] = Field(default_factory=list, max_length=10000)


def revision_track(app, session, revision):
    asset = session.get(Asset, revision.asset_id)
    recording = session.get(Recording, asset.recording_id)
    locations = session.scalars(
        select(FileLocation)
        .where(FileLocation.revision_id == revision.id)
        .order_by(FileLocation.managed.desc(), FileLocation.path)
    ).all()
    track = app._track(recording, revision, locations[0] if locations else None)
    track["locations"] = [loc.path for loc in locations]
    annotation = session.get(RecordingAnnotation, revision.id)
    annotations = annotation.annotations if annotation else {}

    track["dj"] = dj_summary(annotations, revision.properties.get("dj_tags"))
    track["analysis"] = annotations.get("rekordbox") or {}
    return track


def resolve_revision(app, ref):
    with app.db.transaction() as session:
        revision = session.get(AssetRevision, ref)
        if revision is None and re.fullmatch("[0-9a-fA-F]{8,64}", ref):
            matches = session.scalars(
                select(AssetRevision).where(AssetRevision.sha256.startswith(ref.lower())).limit(2)
            ).all()
            if len(matches) > 1:
                raise AppError("AMBIGUOUS", "Use more characters of the file hash.")
            revision = next(iter(matches), None)
        if revision is None:
            raise AppError("NOT_FOUND", "Find a track reference with djlib edits search.", 404)
        return revision_track(app, session, revision)


def save_edition(app, body):
    cid = "collection_" + smart_playlists.digest(["gig-edition", body.name, body.revisions])[:32]
    with app.db.transaction() as session:
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        if session.get(Collection, cid):
            return {"collection_id": cid, "name": body.name, "reused": True}
        recordings = dict(
            session.execute(
                select(AssetRevision.id, Asset.recording_id)
                .join(Asset, AssetRevision.asset_id == Asset.id)
                .where(AssetRevision.id.in_(body.revisions))
            ).all()
        )
        if set(body.revisions) != recordings.keys():
            raise AppError("NOT_FOUND", "One of the selected edits is no longer in the catalog.")
        if len(set(recordings.values())) != len(body.revisions):
            raise AppError(
                "DUPLICATE_RECORDING",
                "A crate holds one file per recording. Choose one of these two revisions.",
            )
        session.add(Collection(id=cid, name=body.name))
        session.flush()
        session.add_all(
            Membership(
                id=new_id("membership"),
                collection_id=cid,
                recording_id=recordings[rev],
                revision_id=rev,
                position=pos,
            )
            for pos, rev in enumerate(body.revisions)
        )
    return {"collection_id": cid, "name": body.name, "reused": False}
