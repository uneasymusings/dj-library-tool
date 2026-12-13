"""Play an authorized catalog revision without exposing a path or token in a media URL."""

import hashlib
import tempfile
from contextlib import ExitStack

from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from djlib.application.prep_catalog import resolve_revision
from djlib.audio.file_identity import descriptor_snapshot, is_cloud_placeholder, path_snapshot
from djlib.domain.errors import AppError

TYPES = {
    ".mp3": "audio/mpeg",
    ".flac": "audio/flac",
    ".wav": "audio/wav",
    ".aif": "audio/aiff",
    ".aiff": "audio/aiff",
    ".m4a": "audio/mp4",
}
MAX_AUDIO = 192 * 1024**2


def audition(application, reference):
    track = resolve_revision(application, reference)
    size = track["properties"]["size_bytes"]
    if size > MAX_AUDIO:
        raise AppError("PREVIEW_TOO_LARGE", "Choose a track under 192 MiB for browser playback.")
    for value in track["locations"]:
        try:
            path = application.workspace.authorize(value)
            mime = TYPES.get(path.suffix.lower())
            before = path_snapshot(path)
            if not mime or not before.is_regular or before.is_reparse or is_cloud_placeholder(path):
                continue
            with ExitStack() as stack:
                buffer = stack.enter_context(tempfile.SpooledTemporaryFile(max_size=4 * 1024**2))
                # Serve exactly what we hashed, even if the original is replaced mid-play.
                digest = hashlib.sha256()
                with path.open("rb") as reader:
                    if descriptor_snapshot(reader.fileno()).signature != before.signature:
                        continue
                    while chunk := reader.read(min(1024**2, size + 1 - buffer.tell())):
                        digest.update(chunk)
                        buffer.write(chunk)
                if buffer.tell() != size or digest.hexdigest() != track["sha256"]:
                    continue
                buffer.seek(0)
                response = StreamingResponse(
                    chunks(buffer),
                    media_type=mime,
                    background=BackgroundTask(buffer.close),
                    headers={
                        "Cache-Control": "no-store",
                        "Content-Length": str(size),
                        "X-Content-Type-Options": "nosniff",
                    },
                )
                stack.pop_all()  # StreamingResponse now owns the buffer.
                return response
        except (AppError, OSError):
            continue
    raise AppError(
        "FILE_UNAVAILABLE", "Reconnect or rescan the original file before listening.", 409
    )


def chunks(buffer):
    with buffer:
        while data := buffer.read(256 * 1024):
            yield data
