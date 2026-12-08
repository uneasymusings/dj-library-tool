"""Catalog predicates an assistant can supply without choosing files or inventing tracks."""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from djlib.domain.contracts import Contract

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]


class PlaylistRules(Contract):
    artist: Label | None = None
    genre: Label | None = None
    tag: Label | None = None
    set_role: Label | None = None
    key: Label | None = None
    bpm_min: float | None = Field(None, ge=20, le=400)
    bpm_max: float | None = Field(None, ge=20, le=400)
    energy_min: int | None = Field(None, ge=1, le=10)
    energy_max: int | None = Field(None, ge=1, le=10)
    sort_by: Literal["bpm", "artist", "title", "energy", "key"] = "bpm"
    descending: bool = False
    limit: int = Field(50, ge=1, le=1000)

    @model_validator(mode="after")
    def check_ranges(self):
        for lo, hi in [(self.bpm_min, self.bpm_max), (self.energy_min, self.energy_max)]:
            if lo is not None and hi is not None and lo > hi:
                raise ValueError("The minimum cannot exceed the maximum.")
        return self


class PlaylistPrompt(Contract):
    prompt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    model: Label | None = None


CrateName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=300, pattern=r"^[^\x00-\x1f\x7f]+$"
    ),
]


class SavePlaylist(Contract):
    name: CrateName
    rules: PlaylistRules
    preview_id: str = Field(pattern=r"^[0-9a-f]{64}$")
