"""Share selected crate metadata and compare two DJs' proposed running orders."""

from collections import defaultdict
from typing import Literal

from pydantic import Field

from djlib.domain.contracts import Contract, base_form, label_form


class ShortTrack(Contract):
    artist: str = Field(max_length=2000)
    title: str = Field(max_length=2000)
    version: str = Field(max_length=2000)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class Shortlist(Contract):
    format: Literal["djlib-shortlist-v1"]
    name: str = Field(min_length=1, max_length=300)
    tracks: list[ShortTrack] = Field(max_length=10000)


def shortlist(crate):
    return Shortlist(
        format="djlib-shortlist-v1",
        name=crate["name"],
        tracks=[
            ShortTrack(**{k: row[k] for k in ("artist", "title", "version", "sha256")})
            for row in crate["tracks"]
        ],
    )


def keys(row):
    return (
        row.sha256,
        label_form(row.artist, row.title, row.version, fold=False),
        base_form(row.artist, row.title),
    )


def display(pos, row):
    return {"position": pos, **row.model_dump()}


def compare(mine, theirs):
    indexes = [defaultdict(list) for _ in range(3)]
    for pos, track in enumerate(theirs.tracks, 1):
        for index, key in zip(indexes, keys(track), strict=True):
            index[key].append(pos)
    result = {
        k: [] for k in ("shared_files", "same_labels_other_files", "alternate_edits", "only_mine")
    }
    related = set()
    for pos, row in enumerate(mine.tracks, 1):
        matches = [index.get(key, []) for index, key in zip(indexes, keys(row), strict=True)]
        # Report alternate edits even if a partner also has the exact file.
        seen = set()
        for category, positions in zip(
            ("shared_files", "same_labels_other_files", "alternate_edits"), matches, strict=True
        ):
            remaining = [p for p in positions if p not in seen]
            if remaining:
                result[category].append(
                    {
                        "mine": display(pos, row),
                        "theirs": [display(p, theirs.tracks[p - 1]) for p in remaining],
                    }
                )
                seen.update(remaining)
        if not seen:
            result["only_mine"].append(display(pos, row))
        related.update(seen)
    return {
        "mine": mine.name,
        "theirs": theirs.name,
        **result,
        "only_theirs": [
            display(pos, row) for pos, row in enumerate(theirs.tracks, 1) if pos not in related
        ],
    }
