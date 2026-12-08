"""Freeze a gig's running order and relate played labels and listening notes to its edits."""

from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from djlib.application.playlist_import import PlaylistImport, preview_playlist
from djlib.application.prep_records import create_once
from djlib.domain.contracts import label_form
from djlib.domain.errors import AppError
from djlib.exporting.targets import assess_track, target_profiles


def title(row):
    name = f"{row['artist']} – {row['title']}"
    return f"{name} ({row['version']})" if row.get("version") else name


def freeze(store, name, crate, venue, day, deck, playlist):
    if deck not in target_profiles():
        raise AppError("TARGET_UNKNOWN", "Choose a deck from " + ", ".join(target_profiles()))
    try:
        day = date.fromisoformat(day).isoformat()
    except ValueError as exc:
        raise AppError("DATE_INVALID", "Enter the gig date as YYYY-MM-DD.") from exc
    if not venue.strip() or not playlist.strip() or not crate["tracks"]:
        raise AppError("GIG_INCOMPLETE", "Choose a venue, a playlist name and a nonempty crate.")
    tracks = []
    for row in crate["tracks"]:
        props = row["properties"]
        suffix = Path(row.get("path") or row.get("last_known_path") or "").suffix
        tracks.append(
            {
                **{
                    k: row[k] for k in ("artist", "title", "version", "asset_revision_id", "sha256")
                },
                "label": title(row),
                "size_bytes": props["size_bytes"],
                "deck_issues": assess_track(deck, props, file_extension=suffix),
            }
        )
    return create_once(
        store,
        name,
        {
            "venue": venue.strip(),
            "date": day,
            "deck": deck,
            "playlist": playlist,
            "collection_id": crate["collection_id"],
            "tracks": tracks,
        },
    )


def overview(gig):
    return {
        "name": gig["name"],
        "venue": gig["venue"],
        "date": gig["date"],
        "deck": gig["deck"],
        "playlist": gig["playlist"],
        "packed": len(gig["tracks"]),
        "history_loaded": "history" in gig,
        "notes_count": len(gig.get("notes", [])),
        "last_check_at": gig.get("last_check", {}).get("checked_at"),
    }


def identity(row):
    return label_form(row["artist"], row["title"], row.get("version") or "", fold=False)


def history(gig, text):
    data = preview_playlist(PlaylistImport(name=gig["name"], text=text))
    packed = defaultdict(list)
    for row in gig["tracks"]:
        packed[identity(row)].append(row)
    played, seen = [], set()
    for row in data["tracks"]:
        candidates = packed.get(identity(row), []) if row.get("kind") == "named" else []
        match = candidates[0] if len(candidates) == 1 else None
        if match:
            seen.add(match["sha256"])
        played.append(
            {
                "position": row["source_position"],
                "label": title(row)
                if row.get("kind") == "named"
                else row.get("label") or "Unknown",
                "artist": row.get("artist"),
                "title": row.get("title"),
                "version": row.get("version"),
                "match": "packed_label"
                if match
                else "ambiguous_label"
                if candidates
                else "unmatched",
                "packed_sha256": match["sha256"] if match else None,
            }
        )
    return {
        "played": played,
        "packed_without_history_match": [
            {"label": row["label"], "sha256": row["sha256"]}
            for row in gig["tracks"]
            if row["sha256"] not in seen
        ],
        "warnings": data["warnings"],
        "matching_basis": "artist_title_and_version_labels",
    }


def rotation(gigs, venue):
    gigs = sorted(
        (g for g in gigs if g["venue"].casefold() == venue.strip().casefold()),
        key=lambda g: (g["date"], g["name"]),
    )
    plays, nights, last, labels = Counter(), Counter(), {}, {}
    for gig in gigs:
        seen = set()
        for row in gig.get("history", {}).get("played", []):
            if not row.get("artist") or not row.get("title"):
                continue
            key = identity(row)
            plays[key] += 1
            seen.add(key)
            labels[key], last[key] = row["label"], gig["date"]
        nights.update(seen)
    return {
        "venue": venue,
        "gigs": [overview(g) for g in gigs],
        "rotation": [
            {"track": labels[k], "plays": n, "gigs_played": nights[k], "last_played": last[k]}
            for k, n in plays.most_common()
        ],
    }
