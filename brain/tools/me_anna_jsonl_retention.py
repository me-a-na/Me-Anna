#!/usr/bin/env python3
"""Lifecycle JSONL retention helpers for ME-ANNA runtime-floor logs."""

from __future__ import annotations

import gzip
import json
import pathlib
import shutil
from datetime import datetime, timedelta, timezone
from typing import Any


POLICY_REL = pathlib.Path("brain") / "config" / "me_anna_jsonl_retention_policy.json"
LIFECYCLE_REL = pathlib.Path("brain") / "_state" / "lifecycle"
ARCHIVE_DIRNAME = "_archive"

DEFAULT_POLICY_DOCUMENT: dict[str, Any] = {
    "kind": "me_anna_jsonl_retention_policy_v1",
    "defaultPolicy": {
        "rotateMaxBytes": 2 * 1024 * 1024,
        "rotateMaxAgeHours": 24,
        "retentionDays": 30,
        "maxArchiveFiles": 40,
        "gzipArchives": True,
    },
    "overrides": {
        "temporal-awareness-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "implementation-awareness-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "backvoice-worker-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "deferred-due-task-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "temporal-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "temporal-mirror-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "outbound-action-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "main-lifecycle-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "controller-daemon-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "semantic-control-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
        "stage-resume-events.jsonl": {
            "rotateMaxBytes": 8 * 1024 * 1024,
            "rotateMaxAgeHours": 12,
            "retentionDays": 21,
            "maxArchiveFiles": 64,
            "gzipArchives": True,
        },
    },
}

_POLICY_CACHE: dict[str, dict[str, Any]] = {}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def now_iso() -> str:
    return now_utc().replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def ensure_default_policy_file(workspace: pathlib.Path) -> pathlib.Path:
    path = workspace / POLICY_REL
    if path.exists():
        return path
    ensure_parent(path)
    path.write_text(json.dumps(DEFAULT_POLICY_DOCUMENT, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return path


def policy_path_for_workspace(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / POLICY_REL


def lifecycle_root_for_path(path: pathlib.Path) -> pathlib.Path | None:
    target = path.resolve()
    for candidate in [target.parent, *target.parents]:
        if (
            candidate.name == "lifecycle"
            and candidate.parent.name == "_state"
            and candidate.parent.parent.name == "brain"
        ):
            return candidate
    return None


def workspace_root_for_path(path: pathlib.Path) -> pathlib.Path | None:
    lifecycle_root = lifecycle_root_for_path(path)
    if lifecycle_root is None:
        return None
    return lifecycle_root.parent.parent.parent


def is_lifecycle_hot_jsonl(path: pathlib.Path) -> bool:
    lifecycle_root = lifecycle_root_for_path(path)
    if lifecycle_root is None:
        return False
    return path.parent == lifecycle_root and path.suffix.lower() == ".jsonl"


def archive_root_for_hot_path(path: pathlib.Path) -> pathlib.Path | None:
    if not is_lifecycle_hot_jsonl(path):
        return None
    lifecycle_root = lifecycle_root_for_path(path)
    if lifecycle_root is None:
        return None
    return lifecycle_root / ARCHIVE_DIRNAME / path.stem


def normalize_policy_entry(value: Any, fallback: dict[str, Any]) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = {
        "rotateMaxBytes": coerce_int(fallback.get("rotateMaxBytes"), 2 * 1024 * 1024),
        "rotateMaxAgeHours": coerce_int(fallback.get("rotateMaxAgeHours"), 24),
        "retentionDays": coerce_int(fallback.get("retentionDays"), 30),
        "maxArchiveFiles": coerce_int(fallback.get("maxArchiveFiles"), 40),
        "gzipArchives": bool(fallback.get("gzipArchives", True)),
    }
    base["rotateMaxBytes"] = max(1, coerce_int(payload.get("rotateMaxBytes"), base["rotateMaxBytes"]))
    base["rotateMaxAgeHours"] = max(1, coerce_int(payload.get("rotateMaxAgeHours"), base["rotateMaxAgeHours"]))
    base["retentionDays"] = max(1, coerce_int(payload.get("retentionDays"), base["retentionDays"]))
    base["maxArchiveFiles"] = max(1, coerce_int(payload.get("maxArchiveFiles"), base["maxArchiveFiles"]))
    if "gzipArchives" in payload:
        base["gzipArchives"] = bool(payload.get("gzipArchives"))
    return base


def normalize_policy_document(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    default_entry = normalize_policy_entry(
        payload.get("defaultPolicy"),
        DEFAULT_POLICY_DOCUMENT["defaultPolicy"],
    )
    overrides_raw = payload.get("overrides") if isinstance(payload.get("overrides"), dict) else {}
    overrides: dict[str, dict[str, Any]] = {}
    for key, entry in overrides_raw.items():
        name = coerce_text(key)
        if not name:
            continue
        overrides[name] = normalize_policy_entry(entry, default_entry)
    return {
        "kind": coerce_text(payload.get("kind")) or DEFAULT_POLICY_DOCUMENT["kind"],
        "defaultPolicy": default_entry,
        "overrides": overrides,
    }


def load_policy_document_for_workspace(workspace: pathlib.Path) -> dict[str, Any]:
    target = ensure_default_policy_file(workspace).resolve()
    cache_key = str(target)
    cached = _POLICY_CACHE.get(cache_key)
    if cached is not None:
        return cached
    try:
        raw = json.loads(target.read_text(encoding="utf-8-sig"))
    except Exception:
        raw = DEFAULT_POLICY_DOCUMENT
    normalized = normalize_policy_document(raw)
    _POLICY_CACHE[cache_key] = normalized
    return normalized


def resolve_policy_entry(path: pathlib.Path, policy: Any = None) -> dict[str, Any]:
    if isinstance(policy, dict) and "defaultPolicy" in policy:
        document = normalize_policy_document(policy)
    elif isinstance(policy, dict) and {"rotateMaxBytes", "rotateMaxAgeHours", "retentionDays", "maxArchiveFiles"} <= set(policy.keys()):
        return normalize_policy_entry(policy, DEFAULT_POLICY_DOCUMENT["defaultPolicy"])
    else:
        workspace = workspace_root_for_path(path)
        if workspace is None:
            document = normalize_policy_document(DEFAULT_POLICY_DOCUMENT)
        else:
            document = load_policy_document_for_workspace(workspace)
    filename = path.name
    overrides = document.get("overrides") if isinstance(document.get("overrides"), dict) else {}
    if filename in overrides and isinstance(overrides[filename], dict):
        return normalize_policy_entry(overrides[filename], document["defaultPolicy"])
    return normalize_policy_entry(document.get("defaultPolicy"), DEFAULT_POLICY_DOCUMENT["defaultPolicy"])


def archive_name_for(path: pathlib.Path, dt: datetime) -> str:
    stamp = dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H-%M-%S-%fZ")
    return f"{path.stem}_{stamp}.jsonl"


def prune_archives(
    archive_dir: pathlib.Path,
    retention_days: int,
    max_archives: int,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    current = now or now_utc()
    files = [
        item
        for item in archive_dir.rglob("*")
        if item.is_file() and (item.name.endswith(".jsonl") or item.name.endswith(".jsonl.gz"))
    ] if archive_dir.exists() else []
    removed_paths: list[str] = []
    kept: list[pathlib.Path] = []
    age_cutoff = current - timedelta(days=max(1, int(retention_days or 1)))
    for item in sorted(files, key=lambda candidate: candidate.stat().st_mtime, reverse=True):
        item_dt = datetime.fromtimestamp(item.stat().st_mtime, tz=timezone.utc)
        if item_dt < age_cutoff:
            item.unlink(missing_ok=True)
            removed_paths.append(str(item))
        else:
            kept.append(item)
    if max_archives > 0 and len(kept) > max_archives:
        extras = kept[max_archives:]
        kept = kept[:max_archives]
        for item in extras:
            item.unlink(missing_ok=True)
            removed_paths.append(str(item))
    for candidate in sorted([archive_dir, *archive_dir.rglob("*")], key=lambda item: len(item.parts), reverse=True):
        if candidate.is_dir():
            try:
                next(candidate.iterdir())
            except StopIteration:
                if candidate != archive_dir:
                    candidate.rmdir()
            except Exception:
                continue
    return {
        "status": "PASS",
        "archiveDir": str(archive_dir),
        "retentionDays": max(1, int(retention_days or 1)),
        "maxArchiveFiles": max(1, int(max_archives or 1)),
        "removedCount": len(removed_paths),
        "removedPaths": removed_paths,
        "keptCount": len(kept),
    }


def rotate_if_needed(
    path: pathlib.Path,
    policy: Any = None,
    *,
    now: datetime | None = None,
    pending_bytes: int = 0,
) -> dict[str, Any]:
    target = pathlib.Path(path)
    if not is_lifecycle_hot_jsonl(target):
        return {
            "status": "SKIP",
            "reason": "not_lifecycle_hot_jsonl",
            "rotated": False,
            "path": str(target),
        }
    if not target.exists():
        return {
            "status": "PASS",
            "reason": "missing_hot_file",
            "rotated": False,
            "path": str(target),
        }
    entry = resolve_policy_entry(target, policy)
    current = now or now_utc()
    stat = target.stat()
    current_bytes = int(stat.st_size or 0)
    age_hours = max(0.0, (current - datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)).total_seconds() / 3600.0)
    size_due = current_bytes > 0 and (current_bytes + max(0, int(pending_bytes or 0))) > int(entry["rotateMaxBytes"])
    age_due = current_bytes > 0 and age_hours >= float(entry["rotateMaxAgeHours"])
    if not size_due and not age_due:
        return {
            "status": "PASS",
            "reason": "within_policy",
            "rotated": False,
            "path": str(target),
            "currentBytes": current_bytes,
            "ageHours": round(age_hours, 3),
            "policy": entry,
        }
    archive_root = archive_root_for_hot_path(target)
    if archive_root is None:
        return {
            "status": "FAIL",
            "reason": "archive_root_unavailable",
            "rotated": False,
            "path": str(target),
            "policy": entry,
        }
    day_dir = archive_root / current.astimezone(timezone.utc).strftime("%Y-%m-%d")
    archive_name = archive_name_for(target, current)
    raw_archive = day_dir / archive_name
    final_archive = raw_archive.with_suffix(raw_archive.suffix + ".gz") if bool(entry.get("gzipArchives")) else raw_archive
    counter = 1
    while raw_archive.exists() or final_archive.exists():
        raw_archive = day_dir / f"{target.stem}_{current.astimezone(timezone.utc).strftime('%Y-%m-%dT%H-%M-%S-%fZ')}_{counter}.jsonl"
        final_archive = raw_archive.with_suffix(raw_archive.suffix + ".gz") if bool(entry.get("gzipArchives")) else raw_archive
        counter += 1
    ensure_parent(raw_archive)
    target.replace(raw_archive)
    target.touch(exist_ok=True)
    written_archive = raw_archive
    if bool(entry.get("gzipArchives")):
        with raw_archive.open("rb") as source, gzip.open(final_archive, "wb", compresslevel=6) as zipped:
            shutil.copyfileobj(source, zipped)
        raw_archive.unlink(missing_ok=True)
        written_archive = final_archive
    prune_result = prune_archives(
        archive_root,
        int(entry["retentionDays"]),
        int(entry["maxArchiveFiles"]),
        now=current,
    )
    return {
        "status": "PASS",
        "reason": "rotated",
        "rotated": True,
        "path": str(target),
        "archivePath": str(written_archive),
        "currentBytes": current_bytes,
        "ageHours": round(age_hours, 3),
        "rotationReasons": [reason for reason, enabled in (("size", size_due), ("age", age_due)) if enabled],
        "policy": entry,
        "prune": prune_result,
    }


def append_jsonl_with_retention(path: pathlib.Path, payload: Any, policy: Any = None) -> dict[str, Any]:
    target = pathlib.Path(path)
    ensure_parent(target)
    encoded = (json.dumps(payload, ensure_ascii=True) + "\n").encode("utf-8")
    rotation_result = {
        "status": "PASS",
        "reason": "plain_append",
        "rotated": False,
        "path": str(target),
    }
    if is_lifecycle_hot_jsonl(target):
        rotation_result = rotate_if_needed(target, policy, pending_bytes=len(encoded))
    with target.open("ab") as handle:
        handle.write(encoded)
    return rotation_result


def sweep_directory(root: pathlib.Path, policy_map: Any = None, *, now: datetime | None = None) -> dict[str, Any]:
    lifecycle_root = pathlib.Path(root)
    current = now or now_utc()
    hot_files = [item for item in sorted(lifecycle_root.glob("*.jsonl")) if item.is_file()]
    rotated: list[dict[str, Any]] = []
    pruned: list[dict[str, Any]] = []
    skipped: list[str] = []
    for path in hot_files:
        if not is_lifecycle_hot_jsonl(path):
            skipped.append(str(path))
            continue
        result = rotate_if_needed(path, policy_map, now=current)
        if bool(result.get("rotated")):
            rotated.append(result)
        else:
            entry = resolve_policy_entry(path, policy_map)
            archive_root = archive_root_for_hot_path(path)
            if archive_root is not None and archive_root.exists():
                prune_result = prune_archives(
                    archive_root,
                    int(entry["retentionDays"]),
                    int(entry["maxArchiveFiles"]),
                    now=current,
                )
                if int(prune_result.get("removedCount") or 0) > 0:
                    pruned.append(prune_result)
    return {
        "status": "PASS",
        "root": str(lifecycle_root),
        "filesConsidered": len(hot_files),
        "rotatedCount": len(rotated),
        "rotated": rotated,
        "prunedCount": sum(int(item.get("removedCount") or 0) for item in pruned),
        "pruned": pruned,
        "skipped": skipped,
        "finishedAt": current.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }


def largest_hot_files(root: pathlib.Path, *, limit: int = 10) -> list[dict[str, Any]]:
    lifecycle_root = pathlib.Path(root)
    rows: list[dict[str, Any]] = []
    for path in lifecycle_root.glob("*.jsonl"):
        if not path.is_file():
            continue
        stat = path.stat()
        rows.append(
            {
                "name": path.name,
                "path": str(path),
                "bytes": int(stat.st_size or 0),
                "modifiedAt": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            }
        )
    rows.sort(key=lambda item: (-int(item["bytes"]), str(item["name"])))
    return rows[: max(1, int(limit or 1))]
