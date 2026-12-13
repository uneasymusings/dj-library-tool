"""File-level backup and additive DJ library merge, run locally by the operator."""

import ctypes
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import sys
import unicodedata
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from uuid import uuid4

from djlib.audio.inspection import SUPPORTED_EXTENSIONS, checksum
from djlib.domain.errors import AppError
from djlib.exporting import rekordbox_pdb

SYSTEM = {
    ".ds_store",
    ".trashes",
    ".spotlight-v100",
    ".fseventsd",
    "system volume information",
    "$recycle.bin",
    ".temporaryitems",
    ".metadata_never_index",
}
AUDIO = SUPPORTED_EXTENSIONS | {".aifc", ".aac", ".ogg", ".opus", ".alac", ".wave"}
PLAYLISTS = {".m3u", ".m3u8"}


def fail(message):
    return AppError("USB_TRANSFER_BLOCKED", message)


def folded(path):
    return unicodedata.normalize("NFC", str(path)).casefold()


def identity(path):
    info = path.lstat()
    return info.st_dev, info.st_ino


def signature(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def check_entry(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise fail(f"Linked entries cannot be transferred: {path}")
    return info


@dataclass
class Inventory:
    root: Path
    files: dict
    folders: dict
    root_id: tuple
    signatures: dict

    @classmethod
    def read(cls, root):
        root = root.expanduser().resolve(strict=True)
        system_root = root == Path(root.anchor) and (
            os.name != "nt" or root.drive.upper() == os.environ.get("SYSTEMDRIVE", "C:").upper()
        )
        if not root.is_dir() or system_root:
            raise fail("Choose a USB volume or library folder.")
        root_id = identity(root)
        files, folders, signatures = {}, {}, {}
        pending = [Path(".")]
        while pending:
            parent = pending.pop()
            for entry in sorted((root / parent).iterdir()):
                if (
                    entry.name.casefold() in SYSTEM
                    or entry.name.startswith("._")
                    or re.fullmatch(r"\.djlib-transfer-[0-9a-f]{32}\.tmp", entry.name)
                ):
                    continue
                rel = parent / entry.name
                info = check_entry(entry)
                if info.st_dev != root_id[0] or entry.is_mount():
                    raise fail(f"A nested volume is mounted at {entry}.")
                key = folded(rel)
                if key in folders or key in files:
                    raise fail(f"Names collide on a case-insensitive USB: {rel}")
                if stat.S_ISDIR(info.st_mode):
                    folders[key] = rel
                    pending.append(rel)
                elif stat.S_ISREG(info.st_mode):
                    files[key] = rel
                    signatures[rel] = signature(info)
                else:
                    raise fail(f"Unsupported filesystem entry: {entry}")
        return cls(root, files, folders, root_id, signatures)

    def path(self, rel):
        if identity(self.root) != self.root_id:
            raise fail(f"The drive changed during transfer: {self.root}")
        path = self.root
        for part in rel.parts:
            path /= part
            if os.path.lexists(path) and check_entry(path).st_dev != self.root_id[0]:
                raise fail(f"A nested volume appeared at {path}.")
        return path

    def verify(self, paths):
        for rel in paths:
            if signature(check_entry(self.path(rel))) != self.signatures[rel]:
                raise fail(f"File changed during the transfer: {self.root / rel}. Retry.")

    @contextmanager
    def open_folder(self, rel):
        """Create missing folders relative to the held USB, refusing redirected parents."""
        if os.name == "nt":
            folder = self.path(rel)
            folder.mkdir(parents=True, exist_ok=True)
            yield None
            return
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        fd = os.open(self.root, flags)
        try:
            root = os.fstat(fd)
            if (root.st_dev, root.st_ino) != self.root_id:
                raise fail(f"The destination drive changed: {self.root}")
            for part in rel.parts:
                try:
                    child = os.open(part, flags, dir_fd=fd)
                except FileNotFoundError:
                    with suppress(FileExistsError):
                        os.mkdir(part, dir_fd=fd)
                    child = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = child
                if os.fstat(fd).st_dev != root.st_dev:
                    raise fail(f"A nested volume appeared at {rel}.")
            yield fd
        finally:
            os.close(fd)


@dataclass
class Entry:
    target: Path
    digest: str
    size: int
    source: Path | None = None
    content: bytes | None = None


def playlists(source, mapping):
    """Resolve every entry through the inventoried audio, retaining order and repeats."""

    def audio(ref, parent):
        # Native device paths are volume-relative; M3Us may also name the mounted path.
        ref = ref.replace("\\", "/")
        full = Path(ref)
        if full.is_absolute() and full.is_relative_to(source.root):
            rel = full.relative_to(source.root)
        else:
            rel = Path(ref.lstrip("/")) if ref.startswith("/") else parent / ref
        return mapping.get(folded(os.path.normpath(rel)))

    pdb = source.files.get(folded(Path("PIONEER/rekordbox/export.pdb")))
    if pdb:
        try:
            path = source.path(pdb)
            if path.stat().st_size > rekordbox_pdb.MAX_BYTES:
                raise fail("The device library exceeds the supported size.")
            lib = rekordbox_pdb.DeviceLibrary(path.read_bytes())
            tracks = lib.tracks()
            for row in lib.playlists():
                refs = [
                    audio(tracks.get(i, {}).get("file_path", ""), Path("."))
                    for i in row["track_ids"]
                ]
                yield row["name"], refs
        except (struct.error, IndexError) as exc:
            raise fail("The source rekordbox device library could not be decoded.") from exc
    for rel in source.files.values():
        if rel.suffix.lower() in PLAYLISTS:
            path = source.path(rel)
            if path.stat().st_size > 16 * 1024**2:
                raise fail(f"Playlist is too large to read: {rel}")
            try:
                lines = path.read_text(encoding="utf-8-sig").splitlines()
            except UnicodeError as exc:
                raise fail(f"Save the playlist as UTF-8 and retry: {rel}") from exc
            yield (
                rel.stem,
                [
                    audio(line.strip(), rel.parent)
                    for line in lines
                    if line.strip() and not line.lstrip().startswith("#")
                ],
            )


def publish(temp, path, directory):
    """Atomic no-replace rename, including on FAT/exFAT volumes without hard links."""
    if os.name == "nt":
        os.rename(temp, path)  # Windows rename fails if the destination exists.
        return
    libc = ctypes.CDLL(None, use_errno=True)
    args = (os.fsencode(temp), os.fsencode(path))
    if sys.platform == "darwin":
        result = libc.renameatx_np(directory, args[0], directory, args[1], 4)  # RENAME_EXCL
    elif hasattr(libc, "renameat2"):
        result = libc.renameat2(directory, args[0], directory, args[1], 1)  # RENAME_NOREPLACE
    else:
        os.link(temp, path, src_dir_fd=directory, dst_dir_fd=directory)
        return
    if result:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(path))


def write_entry(src, dst, entry):
    with dst.open_folder(entry.target.parent) as directory:
        path = dst.path(entry.target)
        temp_name = ".djlib-transfer-" + uuid4().hex + ".tmp"
        temp = path.with_name(temp_name) if directory is None else Path(temp_name)
        target = path if directory is None else Path(path.name)
        fd = os.open(
            temp,
            os.O_RDWR | os.O_EXCL | os.O_CREAT | getattr(os, "O_BINARY", 0),
            0o600,
            dir_fd=directory,
        )
        try:
            with os.fdopen(fd, "w+b") as out:
                if entry.source is not None:
                    with src.path(entry.source).open("rb") as inp:
                        shutil.copyfileobj(inp, out, length=1024**2)
                else:
                    out.write(entry.content)
                out.flush()
                os.fsync(out.fileno())
                out.seek(0)
                if hashlib.file_digest(out, "sha256").hexdigest() != entry.digest:
                    raise fail(f"File verification failed for {entry.target}. Retry the transfer.")
            dst.path(entry.target)
            publish(temp, target, directory)
        finally:
            with suppress(FileNotFoundError):
                os.unlink(temp, dir_fd=directory)


def transfer(
    source_dir: Path,
    destination_dir: Path,
    *,
    merge: bool,
    apply: bool,
    progress=None,
    expected_plan: str | None = None,
    before_write=None,
) -> dict:
    src_root, dst_root = (
        p.expanduser().resolve(strict=True) for p in (source_dir, destination_dir)
    )
    if src_root.is_relative_to(dst_root) or dst_root.is_relative_to(src_root):
        raise fail("Choose separate source and destination folders.")
    if any(src_root.samefile(p) for p in (dst_root, *dst_root.parents)) or any(
        dst_root.samefile(p) for p in src_root.parents
    ):
        raise fail("Choose separate source and destination folders.")
    src, dst = Inventory.read(src_root), Inventory.read(dst_root)
    entries, mapping, warnings = [], {}, []
    occupied = dict(dst.files)
    if not merge and (
        dst.files.keys() - src.files.keys() or dst.folders.keys() - src.folders.keys()
    ):
        raise fail("Copy needs an empty destination or a matching partial backup. Use usb merge.")
    hashes, by_digest = {}, {}
    audio_sizes = {
        src.path(rel).stat().st_size
        for rel in src.files.values()
        if merge and rel.suffix.lower() in AUDIO
    }
    for n, (key, rel) in enumerate(dst.files.items(), 1):
        candidate = rel.suffix.lower() in AUDIO and dst.path(rel).stat().st_size in audio_sizes
        if not merge or candidate or rel.suffix.lower() in PLAYLISTS:
            if progress:
                progress(f"Checking destination files · {n}/{len(dst.files)}")
            hashes[key] = checksum(dst.path(rel))
            if rel.suffix.lower() in AUDIO:
                by_digest.setdefault(hashes[key], rel)

    def destination_path(target):
        # Reuse actual spelling on case-sensitive disks as well as FAT and exFAT.
        for parent in (target, *target.parents):
            if existing := dst.folders.get(folded(parent)):
                return existing / target.relative_to(parent)
        return target

    def place(target, digest, size, source=None, content=None):
        target = destination_path(target)
        key = folded(target)
        if key in occupied and hashes.get(key) == digest:
            return occupied[key]
        if key in occupied or key in dst.folders:
            if not merge:
                raise fail(f"Different destination entry at {target}. Use usb merge.")
            target = target.with_name(f"{target.stem} [{digest[:12]}]{target.suffix}")
            key = folded(target)
            if key in occupied and hashes.get(key) == digest:
                return occupied[key]
            if key in occupied or key in dst.folders:
                raise fail(f"Destination name is already taken: {target}")
        for parent in target.parents:
            if folded(parent) in occupied:
                raise fail(f"A file occupies the destination folder {parent}.")
        occupied[key], hashes[key] = target, digest
        entries.append(Entry(target, digest, size, source, content))
        return target

    reused = 0
    for n, (key, rel) in enumerate(src.files.items(), 1):
        if merge and rel.suffix.lower() not in AUDIO:
            continue
        path = src.path(rel)
        if progress:
            progress(f"Checking source files · {n}/{len(src.files)}")
        digest = checksum(path)
        before = len(entries)
        target = by_digest.get(digest) if merge else None
        if target is None:
            target = place(
                Path("DJLIB/Music") / rel if merge else rel, digest, path.stat().st_size, source=rel
            )
        mapping[key] = target
        by_digest[digest] = target
        reused += len(entries) == before

    playlist_count = 0
    if merge:
        folder = destination_path(Path("DJLIB/Playlists"))
        for name, refs in playlists(src, mapping):
            missing = refs.count(None)
            if missing:
                warnings.append(f"{name}: {missing} unavailable playlist entries omitted.")
            if refs and missing == len(refs):
                continue
            name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .") or "Playlist"
            if PureWindowsPath(name + ".m3u8").is_reserved():
                name = "_" + name
            lines = [Path(os.path.relpath(ref, folder)).as_posix() for ref in refs if ref]
            lines = ["./" + line if line.startswith("#") else line for line in lines]
            if any("\n" in line or "\r" in line for line in lines):
                raise fail("A filename contains a line break and cannot be put in a playlist.")
            data = ("\n".join(["#EXTM3U", *lines]) + "\n").encode()
            place(
                folder / f"{name[:80]}.m3u8",
                hashlib.sha256(data).hexdigest(),
                len(data),
                content=data,
            )
            playlist_count += 1
        if (
            folded(Path("PIONEER/rekordbox/export.pdb")) not in src.files
            and folded(Path("PIONEER/rekordbox/exportLibrary.db")) in src.files
        ):
            warnings.append(
                "OneLibrary-only source: its native playlists cannot be read. "
                "Audio and available M3U playlists are included."
            )

    needed = sum(entry.size for entry in entries)
    free = shutil.disk_usage(dst.root).free
    folders = [] if merge else [destination_path(rel) for rel in src.folders.values()]
    for rel in folders:
        if folded(rel) in occupied:
            raise fail(f"A file occupies the destination folder {rel}.")
    # Bind a browser confirmation to the actual bytes and destinations. Free space
    # can change between passes and is checked separately.
    plan_id = hashlib.sha256(
        json.dumps(
            [
                merge,
                str(src.root),
                src.root_id,
                str(dst.root),
                dst.root_id,
                [(str(e.target), e.size, e.digest) for e in entries],
                [str(folder) for folder in folders],
                reused,
                warnings,
                playlist_count,
                sorted(hashes.items()),
            ]
        ).encode()
    ).hexdigest()
    if expected_plan is not None and plan_id != expected_plan:
        raise fail("The transfer changed. Preview both drives again before writing.")
    if apply:
        if before_write:
            before_write()
        if needed > free:
            raise fail(f"The transfer needs {needed} bytes; the destination has {free} free.")
        for rel in folders:
            with dst.open_folder(rel):
                pass
        # Publish native databases after their dependencies during a backup.
        src.verify(src.files.values())
        dst.verify(dst.files[key] for key in hashes if key in dst.files)
        ordered = sorted(entries, key=lambda e: e.target.suffix.lower() in {".pdb", ".db"})
        for n, entry in enumerate(ordered, 1):
            if progress:
                progress(f"Copying and verifying · {n}/{len(entries)}")
            write_entry(src, dst, entry)
        src.verify(src.files.values())
        dst.verify(dst.files[key] for key in hashes if key in dst.files)
    return {
        "mode": "merge" if merge else "copy",
        "plan_id": plan_id,
        "applied": apply,
        "source": str(src.root),
        "destination": str(dst.root),
        "new_files": len(entries),
        "reused_files": reused,
        "bytes_to_copy": needed,
        "free_bytes": free,
        "has_space": needed <= free,
        "playlists": playlist_count,
        "files": [str(e.target) for e in entries],
        "warnings": warnings,
    }
