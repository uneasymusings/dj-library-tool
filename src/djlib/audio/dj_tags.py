"""Read saved DJ metadata from audio file tags."""

import math

import mutagen

from djlib.domain.errors import AppError
from djlib.domain.organization_contracts import clean_key


def _tag_values(tags, names):
    values = []
    if tags is None:
        return values
    for name, value in tags.items():
        if str(name).casefold().split(":", 1)[0] not in names and str(name).casefold() not in names:
            continue
        entries = getattr(value, "text", value)
        if not isinstance(entries, (list, tuple)):
            entries = [entries]
        for entry in entries[:32]:
            if isinstance(entry, bytes):
                entry = entry.decode("utf-8", errors="replace")
            text = str(entry).strip()[:4000]
            if text and text not in values:
                values.append(text)
            if len(values) >= 32:
                return values
    return values


def _scalar(values, kind):
    parsed = []
    for value in values:
        try:
            number = float(value) if kind == "bpm" else clean_key(value)
            if kind == "bpm" and (not math.isfinite(number) or not 20 <= number <= 400):
                continue
            if number not in parsed:
                parsed.append(number)
        except ValueError:
            continue
    known = len(parsed) == 1 and len(values) == 1
    return {
        "value": parsed[0] if known else None,
        "known": known,
        "raw_values": values,
        "source": "embedded_tag" if values else "unknown",
        "verified": False,
        "accuracy": "unverified" if known else "unknown",
    }


def embedded(path):
    try:
        media = mutagen.File(path)
        tags = media.tags if media is not None else None
    except (mutagen.MutagenError, ValueError, OSError) as exc:
        raise AppError("METADATA_UNREADABLE", "Embedded metadata could not be read.") from exc
    bpm = _tag_values(
        tags, {"tbpm", "bpm", "tempo", "tmpo", "txxx:bpm", "----:com.apple.itunes:bpm"}
    )
    key = _tag_values(
        tags, {"tkey", "initialkey", "key", "txxx:initialkey", "----:com.apple.itunes:initialkey"}
    )
    genres = _tag_values(tags, {"tcon", "genre", "©gen"})
    comments = _tag_values(tags, {"comm", "comment", "description", "©cmt"})
    return {
        "bpm": _scalar(bpm, "bpm"),
        "key": _scalar(key, "key"),
        "genres": {"values": genres, "source": "embedded_tag" if genres else "unknown"},
        "comments": {"values": comments, "source": "embedded_tag" if comments else "unknown"},
    }
