"""Check both physical exports against the same frozen playlist, collecting each result."""

from pathlib import Path

from djlib.domain.errors import AppError
from djlib.exporting import usb_check
from djlib.exporting.device_readback import inspect_device
from djlib.exporting.targets import target_profiles
from djlib.persistence.models import timestamp


def check_side(path, gig, quick, on_progress=None):
    root = Path(path).expanduser().resolve()
    device = inspect_device(str(root))
    if not device["is_mount_point"] or not device["volume_unchanged"]:
        raise AppError("NOT_MOUNTED", f"Choose the mounted USB root for {root}.")
    stamp = usb_check.library_state(root)
    info = device["volume_identity"]
    profile = target_profiles()[gig["deck"]]
    blockers = []
    fs = (info.get("filesystem") or "").casefold()
    fs = {
        "ms-dos fat32": "fat32",
        "ms-dos fat16": "fat16",
        "hfs": "hfs+",
        "journaled hfs+": "hfs+",
    }.get(fs, fs)
    if fs not in {s.casefold() for s in profile["filesystems"]}:
        blockers.append("filesystem_unknown_or_unsupported")
    scheme = (info.get("partition_scheme") or "").upper()
    if (
        not scheme
        or ("GPT" if "GUID" in scheme else scheme) in profile["unsupported_partition_schemes"]
    ):
        blockers.append("partition_scheme_unknown_or_unsupported")
    kind = profile["library_format"]
    if not device["native_markers"].get(kind, {}).get("present"):
        blockers.append("required_device_library_missing")
    if quick:
        found, _ = usb_check.copy_progress(root, gig["tracks"])
        readback = {"size_candidates": found, "expected": len(gig["tracks"])}
        status = "inventory_only"
    else:
        checked = usb_check.check_playlists(
            root, {gig["playlist"]: gig["tracks"]}, include_positions=True, on_progress=on_progress
        )
        readback = checked["playlists"][gig["playlist"]]
        if not checked["verified"] or readback.get("same_name_playlists") != 1:
            blockers.append("playlist_order_or_exact_audio_unverified")
        if kind == "onelibrary":
            blockers.append("onelibrary_playlist_order_unverified")
        status = "needs_review" if blockers else "playlist_and_audio_verified"
    after = inspect_device(str(root))
    if (
        not after["is_mount_point"]
        or info != after["volume_identity"]
        or not after["volume_unchanged"]
    ):
        raise AppError("DEVICE_CHANGED", "The mounted device changed during the check. Retry.")
    if usb_check.library_state(root) != stamp:
        raise AppError("DEVICE_CHANGED", "The device library changed during readback. Retry.")
    return {
        "library_stamp": stamp,
        "volume": str(root),
        "identity": info["value"],
        "device": info["stat_device"],
        "parent_disk": info.get("parent_device_identifier"),
        "status": status,
        "blockers": blockers,
        **readback,
    }


def check_and_remember(store, record, main, backup, quick=False, *, progress=None):
    previous = record.get("last_check", {})
    result = check_pair(record, main, backup, quick, progress=progress)
    result["changed_volumes"] = [
        role
        for role in ("main", "backup")
        if previous.get(role, {}).get("identity")
        and result[role].get("identity")
        and previous[role]["identity"] != result[role]["identity"]
    ]
    key = "last_inventory" if quick else "last_check"

    def remember(old):
        if old.get(key, {}).get("checked_at", "") > result["checked_at"]:
            return old
        return {**old, key: result}

    store.update(record["name"], remember)
    return result


def check_pair(gig, main, backup, quick=False, *, progress=None):
    if main.expanduser().resolve() == backup.expanduser().resolve():
        raise AppError("SAME_VOLUME", "Select two distinct USB volumes.")
    sides = {}
    for role, path in (("main", main), ("backup", backup)):
        try:

            def update(done, total, role=role):
                progress(f"Checking {role} USB · {done}/{total} tracks")

            if progress:
                update(0, len(gig["tracks"]))
            sides[role] = check_side(path, gig, quick, update if progress else None)
        except (AppError, OSError) as exc:
            sides[role] = {"volume": str(path), "status": "unavailable", "message": str(exc)}
    a, b = sides.values()
    for key in ("device", "identity", "parent_disk"):
        if a.get(key) is not None and a[key] == b.get(key):
            raise AppError(
                "SAME_VOLUME", "The two paths identify the same volume or physical disk."
            )
    # Hashing the backup can take minutes. Don't report success for a removed
    # main drive or a library that was re-exported in the meantime.
    if "identity" in a:
        try:
            current = inspect_device(a["volume"])
            identity = current["volume_identity"]
            if (
                not current["is_mount_point"]
                or not current["volume_unchanged"]
                or identity.get("value") != a["identity"]
                or identity.get("stat_device") != a["device"]
                or usb_check.library_state(Path(a["volume"])) != a["library_stamp"]
            ):
                raise AppError("DEVICE_CHANGED", "Main USB changed during backup check. Retry.")
        except (AppError, OSError) as exc:
            sides["main"] = a = {
                "volume": a["volume"],
                "status": "unavailable",
                "message": str(exc),
            }

    misses = {
        role: set(side["unmatched_positions"])
        for role, side in sides.items()
        if "unmatched_positions" in side
    }

    def outcome(role, position):
        if role not in misses:
            return "unchecked"
        return "unmatched" if position in misses[role] else "matched"

    differences = [
        {
            "position": i,
            "track": gig["tracks"][i - 1]["label"],
            "main": outcome("main", i),
            "backup": outcome("backup", i),
        }
        for i in sorted(set().union(*misses.values()))
    ]
    issues = [
        {"track": row["label"], "issues": row["deck_issues"]}
        for row in gig["tracks"]
        if row["deck_issues"]
    ]
    return {
        "gig": gig["name"],
        "checked_at": timestamp(),
        "mode": "inventory" if quick else "full",
        "pair_verified": not quick
        and not issues
        and all(s["status"] == "playlist_and_audio_verified" for s in sides.values()),
        "deck": gig["deck"],
        "deck_issues": issues,
        "differences": differences,
        **sides,
        "physical_disks_distinguished": bool(
            a.get("parent_disk") and b.get("parent_disk") and a["parent_disk"] != b["parent_disk"]
        ),
        "player_playback_verified": False,
    }
