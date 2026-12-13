"""Shared thin HTTP and MCP adapters for request ledgers and DJ organization."""

import asyncio

from fastapi import Query

from djlib.application.organization import (
    annotate_recording,
    annotation_status,
    inspect_metadata,
    organize_collection,
)
from djlib.application.requests import (
    collect_request,
    create_request,
    export_missing_report,
    get_request,
    refresh_request,
    resolve_request,
    save_alternate_edition,
)
from djlib.domain.contracts import ResponseEnvelope
from djlib.domain.organization_contracts import (
    AnalysisImport,
    AnnotationRequest,
    OrganizationRequest,
)
from djlib.domain.playlist_rules import PlaylistPrompt, PlaylistRules, SavePlaylist
from djlib.domain.request_contracts import (
    RequestCollect,
    RequestCreate,
    RequestRefresh,
    RequestResolution,
)


def register_http(app, application, envelope):
    from djlib.application import prep_catalog, smart_playlists
    from djlib.application.playlist_prompt import interpret

    @app.get("/prep/revisions/{reference}/audio")
    def prep_audio(reference: str):
        from djlib.interfaces.browser_audio import audition

        return audition(application, reference)

    @app.get("/prep/revisions/{reference}")
    def prep_revision(reference: str):
        return envelope(prep_catalog.resolve_revision(application, reference))

    @app.get("/prep/crates/{collection_id}")
    def prep_crate(collection_id: str):
        return envelope(application.collection(collection_id))

    @app.post("/prep/editions")
    def prep_edition(body: prep_catalog.Edition):
        return envelope(prep_catalog.save_edition(application, body))

    @app.post("/prep/rules/preview")
    def prep_preview(body: prep_catalog.LiveSelection):
        with application.db.transaction() as session:
            return envelope(
                smart_playlists.selection(
                    session, body.rules, pins=body.pins, excludes=body.excludes
                )
            )

    @app.post("/playlists/smart/prompt")
    async def playlist_prompt(body: PlaylistPrompt):
        rules = await asyncio.to_thread(interpret, body)
        return envelope(await asyncio.to_thread(smart_playlists.preview, application, rules))

    @app.post("/playlists/smart/preview")
    async def smart_preview(body: PlaylistRules):
        return envelope(await asyncio.to_thread(smart_playlists.preview, application, body))

    @app.post("/playlists/smart/save")
    async def smart_save(body: SavePlaylist):
        return envelope(await asyncio.to_thread(smart_playlists.save, application, body))

    @app.post("/requests")
    async def request_create(body: RequestCreate, same_list: bool = Query(default=False)):
        # same_list: the CLI's set commands update the list a set made before (see create_request).
        return envelope(await asyncio.to_thread(create_request, application, body, same_list))

    @app.get("/requests/{request_id}")
    async def request_get(
        request_id: str,
        after: int = Query(default=0, ge=0),
        limit: int = Query(default=100, ge=1, le=100),
    ):
        return envelope(get_request(application, request_id, after, limit))

    @app.post("/requests/{request_id}/refresh")
    async def request_refresh(request_id: str, body: RequestRefresh):
        return envelope(await asyncio.to_thread(refresh_request, application, request_id, body))

    @app.post("/requests/{request_id}/items/{item_id}")
    async def request_resolve(request_id: str, item_id: str, body: RequestResolution):
        return envelope(
            await asyncio.to_thread(resolve_request, application, request_id, item_id, body)
        )

    @app.post("/requests/{request_id}/report")
    async def request_report(request_id: str, body: RequestRefresh):
        return envelope(
            await asyncio.to_thread(export_missing_report, application, request_id, body.revision)
        )

    @app.get("/latest")
    async def latest_route():
        from djlib.application.catalog_paging import latest

        return envelope(await asyncio.to_thread(latest, application))

    @app.get("/summary")
    async def summary_route():
        from djlib.application.catalog_paging import summary

        return envelope(await asyncio.to_thread(summary, application))

    @app.post("/requests/{request_id}/edition")
    def alternate_edition(request_id: str, body: prep_catalog.AlternateEdition):
        return envelope(save_alternate_edition(application, request_id, body))

    @app.post("/requests/{request_id}/collection")
    async def request_collect(request_id: str, body: RequestCollect):
        return envelope(
            await asyncio.to_thread(
                collect_request, application, request_id, body.revision, body.name
            )
        )

    @app.post("/analysis/rekordbox")
    async def analysis_import(body: AnalysisImport):
        from djlib.application.native_analysis import (
            import_rekordbox_analysis,
            sync_rekordbox_analysis,
        )

        if body.path is None:
            return envelope(await asyncio.to_thread(sync_rekordbox_analysis, application))
        return envelope(await asyncio.to_thread(import_rekordbox_analysis, application, body.path))

    @app.get("/recordings/{recording_id}/metadata")
    async def track_metadata(
        recording_id: str, asset_revision_id: str = Query(min_length=1, max_length=200)
    ):
        return envelope(
            await asyncio.to_thread(inspect_metadata, application, recording_id, asset_revision_id)
        )

    @app.get("/recordings/{recording_id}/annotations")
    async def annotations(
        recording_id: str, asset_revision_id: str = Query(min_length=1, max_length=200)
    ):
        return envelope(annotation_status(application, recording_id, asset_revision_id))

    @app.post("/annotations")
    async def annotate(body: AnnotationRequest):
        return envelope(await asyncio.to_thread(annotate_recording, application, body))

    @app.post("/organization")
    async def organize(body: OrganizationRequest):
        return envelope(await asyncio.to_thread(organize_collection, application, body))


def register_mcp(server, request, read, write, intent):
    @server.tool(structured_output=True, annotations=read)
    async def djlib_preview_playlist(rules: PlaylistRules) -> ResponseEnvelope:
        """Translate the DJ's words into rules, then preview matching catalog tracks in set order.
        Genres, tags and keys match saved labels. Ask about unsupported constraints.
        """
        return await request("POST", "/playlists/smart/preview", rules.model_dump(mode="json"))

    @server.tool(structured_output=True, annotations=write)
    async def djlib_save_playlist(selection: SavePlaylist) -> ResponseEnvelope:
        """Save the reviewed smart playlist as a crate using its rules and preview_id."""
        return await request("POST", "/playlists/smart/save", selection.model_dump(mode="json"))

    @server.tool(structured_output=True, annotations=write)
    async def djlib_create_request(request_body: RequestCreate) -> ResponseEnvelope:
        """Check a tracklist against the user's music: owned (exact version), missing, other
        versions they own, IDs."""
        return await request("POST", "/requests", request_body.model_dump(mode="json"))

    @server.tool(structured_output=True, annotations=read)
    async def djlib_request(request_id: str, after: int = 0, limit: int = 100) -> ResponseEnvelope:
        """Read a saved set's songs page by page: owned, missing, another mix the user owns,
        maybe theirs, or an ID, with candidates. A picked source is not a download."""
        return await request(
            "GET", f"/requests/{request_id}", params={"after": after, "limit": limit}
        )

    @server.tool(structured_output=True, annotations=intent)
    async def djlib_refresh_request(
        request_id: str, revision: int, item_ids: list[str] | None = None
    ) -> ResponseEnvelope:
        """Check a saved set against the user's music again (after a scan or download).
        revision: the set's current revision, from djlib_request."""
        body = {"revision": revision}
        if item_ids is not None:
            body["item_ids"] = item_ids
        return await request("POST", f"/requests/{request_id}/refresh", body)

    @server.tool(structured_output=True, annotations=intent)
    async def djlib_resolve_request(
        request_id: str, item_id: str, resolution: RequestResolution
    ) -> ResponseEnvelope:
        """Pick the file (exact catalog IDs) or the source for one song in a saved set."""
        return await request(
            "POST", f"/requests/{request_id}/items/{item_id}", resolution.model_dump(mode="json")
        )

    @server.tool(structured_output=True, annotations=read)
    async def djlib_request_report(request_id: str, revision: int) -> ResponseEnvelope:
        """Save the report of a saved set's missing songs in djlib's folder; no downloads."""
        return await request("POST", f"/requests/{request_id}/report", {"revision": revision})

    @server.tool(structured_output=True, annotations=write)
    async def djlib_collect_request(
        request_id: str, revision: int, name: str | None = None
    ) -> ResponseEnvelope:
        """Make the crate: a saved set's owned songs, in set order.

        Missing songs, IDs and owned songs still to check (two copies, a file not found) stay
        out. Wait for the returned job, then use its collection_id (the crate).
        """
        body = {"revision": revision}
        if name is not None:
            body["name"] = name
        return await request("POST", f"/requests/{request_id}/collection", body)

    @server.tool(structured_output=True, annotations=write)
    async def djlib_import_rekordbox_analysis(path: str | None = None) -> ResponseEnvelope:
        """Bring rekordbox's analysis into catalog annotations.

        Without a path, read rekordbox's own analysis files in the background (BPM and cue
        counts, matched by unique file name; no key). With the path of a Collection XML export
        inside an allowed folder, read BPM and key matched by exact file location. Values keep
        source rekordbox_analysis and verified false; operator-chosen values are kept.
        """
        return await request("POST", "/analysis/rekordbox", {"path": path})

    @server.tool(structured_output=True, annotations=read)
    async def djlib_track_metadata(recording_id: str, asset_revision_id: str) -> ResponseEnvelope:
        """Read tagged BPM/key/genre/comment evidence for exact bytes; no acoustic analysis."""
        return await request(
            "GET",
            f"/recordings/{recording_id}/metadata",
            params={"asset_revision_id": asset_revision_id},
        )

    @server.tool(structured_output=True, annotations=read)
    async def djlib_annotations(recording_id: str, asset_revision_id: str) -> ResponseEnvelope:
        """Read stored DJ notes, categories and analysis provenance for one exact byte revision."""
        return await request(
            "GET",
            f"/recordings/{recording_id}/annotations",
            params={"asset_revision_id": asset_revision_id},
        )

    @server.tool(structured_output=True, annotations=write)
    async def djlib_annotate(request_body: AnnotationRequest) -> ResponseEnvelope:
        """Patch revision-checked catalog annotations; preserve original audio and tags."""
        return await request(
            "POST", "/annotations", request_body.model_dump(mode="json", exclude_unset=True)
        )

    @server.tool(structured_output=True, annotations=write)
    async def djlib_organize(request_body: OrganizationRequest) -> ResponseEnvelope:
        """Create an ordered collection from exact catalog IDs with explicit BPM/key/tag filters."""
        return await request("POST", "/organization", request_body.model_dump(mode="json"))
