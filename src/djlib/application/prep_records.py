"""Named, private gig-prep documents outside the catalog, with atomic updates per document."""

import json
from collections.abc import Callable
from hashlib import sha256

from filelock import FileLock, Timeout

from djlib.domain.errors import AppError
from djlib.workspace import atomic_json


class Records:
    def __init__(self, workspace, kind):
        workspace.config()
        self.folder = workspace.root / "prep" / kind

    def path(self, name):
        key = name.strip().casefold()
        if not key or len(key) > 300 or any(ord(char) < 32 for char in key):
            raise AppError("INPUT_INVALID", "Choose a name between 1 and 300 printable characters.")
        return self.folder / (sha256(key.encode()).hexdigest() + ".json")

    def read(self, name):
        path = self.path(name)
        if not path.exists():
            raise AppError("NOT_FOUND", f"No saved entry named {name}.", 404)
        return json.loads(path.read_text(encoding="utf-8"))

    def all(self):
        return [
            json.loads(p.read_text(encoding="utf-8")) for p in sorted(self.folder.glob("*.json"))
        ]

    def update(self, name, transform: Callable):
        path = self.path(name)
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            with FileLock(str(path) + ".lock", timeout=10):
                old = self.read(name) if path.exists() else None
                value = {**transform(old), "name": name.strip()}
                atomic_json(path, value)
                return value
        except Timeout as exc:
            raise AppError(
                "PREP_BUSY", "Another prep command is saving this entry. Retry."
            ) from exc


def create_once(store, name, value):
    def create(old):
        if old is not None:
            if any(old.get(key) != val for key, val in value.items()):
                raise AppError(
                    "NAME_IN_USE",
                    "This name already holds a different edition. Choose another name.",
                )
            return old
        return value

    return store.update(name, create)
