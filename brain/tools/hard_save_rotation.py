#!/usr/bin/env python3
"""Create dated ME-ANNA hard-save archives and maintain retention."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import me_anna_ctl as ctl


BACKUP_LEDGER_NAME = "backup-ledger.jsonl"
LATEST_POINTERS = {
    "hourly": "latest-hourly.json",
    "daily": "latest-daily.json",
    "monthly": "latest-monthly.json",
    "yearly": "latest-yearly.json",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def manifest_timestamp_text(manifest: dict[str, Any]) -> str:
    return ctl.coerce_text(manifest.get("createdAt")) or ctl.now_iso()


def manifest_timestamp_dt(manifest: dict[str, Any]) -> datetime:
    return ctl.parse_iso(manifest_timestamp_text(manifest)) or utc_now()


def iso_filename_stamp(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def backup_policy(workspace: Path) -> dict[str, Any]:
    return ctl.load_backup_policy(workspace)


def archive_root(workspace: Path) -> Path:
    policy = backup_policy(workspace)
    return ctl.resolve_user_scoped_path(ctl.coerce_text(policy.get("archiveRootResolved")) or ctl.coerce_text(policy.get("archiveRoot")))


def full_save_root(workspace: Path) -> Path:
    return workspace / ctl.FULL_SAVE_MANIFEST_REL.parent


def manifest_path(workspace: Path) -> Path:
    return workspace / ctl.FULL_SAVE_MANIFEST_REL


def read_manifest(workspace: Path) -> dict[str, Any]:
    payload = ctl.read_json(manifest_path(workspace), {})
    return payload if isinstance(payload, dict) else {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    ctl.write_json_file(path, payload)


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    ctl.append_jsonl(path, payload)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def zip_full_save(source_root: Path, archive_path: Path) -> None:
    ctl.ensure_parent(archive_path)
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for item in sorted(source_root.rglob("*")):
            if item.is_file():
                zf.write(item, item.relative_to(source_root))


def checksum_path_for(archive_path: Path) -> Path:
    return archive_path.with_suffix(archive_path.suffix + ".sha256")


def sidecar_path_for(archive_path: Path) -> Path:
    return archive_path.with_suffix(archive_path.suffix + ".snapshot.json")


def snapshot_dir_for(root: Path, tier: str, source_dt: datetime) -> Path:
    year = source_dt.strftime("%Y")
    year_month = source_dt.strftime("%Y-%m")
    day = source_dt.strftime("%Y-%m-%d")
    if tier == "hourly":
        return root / "hourly" / year / year_month / day
    if tier == "daily":
        return root / "daily" / year / year_month / day
    if tier == "monthly":
        return root / "monthly" / year / year_month
    return root / "yearly" / year


def archive_name_for(tier: str, source_dt: datetime) -> str:
    if tier == "hourly":
        return f"me-anna-full-save_{iso_filename_stamp(source_dt)}.zip"
    if tier == "daily":
        return f"me-anna-full-save_daily_{source_dt.strftime('%Y-%m-%d')}.zip"
    if tier == "monthly":
        return f"me-anna-full-save_monthly_{source_dt.strftime('%Y-%m')}.zip"
    return f"me-anna-full-save_yearly_{source_dt.strftime('%Y')}.zip"


def snapshot_id_for(tier: str, source_dt: datetime) -> str:
    if tier == "hourly":
        return f"{tier}:{iso_filename_stamp(source_dt)}"
    if tier == "daily":
        return f"{tier}:{source_dt.strftime('%Y-%m-%d')}"
    if tier == "monthly":
        return f"{tier}:{source_dt.strftime('%Y-%m')}"
    return f"{tier}:{source_dt.strftime('%Y')}"


def build_snapshot_metadata(
    *,
    workspace: Path,
    tier: str,
    archive_path: Path,
    checksum_path: Path,
    manifest: dict[str, Any],
    sha256: str,
    promoted_from: str = "",
    offsite_state: str = "",
) -> dict[str, Any]:
    created_dt = manifest_timestamp_dt(manifest)
    return {
        "snapshotId": snapshot_id_for(tier, created_dt),
        "tier": tier,
        "createdAt": created_dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "archivePath": str(archive_path),
        "archiveBytes": archive_path.stat().st_size if archive_path.exists() else 0,
        "sha256": sha256,
        "checksumPath": str(checksum_path),
        "metadataPath": str(sidecar_path_for(archive_path)),
        "manifestCreatedAt": manifest_timestamp_text(manifest),
        "sourceManifestPath": str(workspace / ctl.FULL_SAVE_MANIFEST_REL),
        "promotedFrom": promoted_from,
        "offsiteState": offsite_state,
        "verified": True,
        "summary": f"{tier.title()} hard-save snapshot from {manifest_timestamp_text(manifest)}.",
    }


def write_snapshot_sidecars(metadata: dict[str, Any]) -> None:
    archive_path = Path(metadata["archivePath"])
    checksum_path = Path(metadata["checksumPath"])
    sidecar_path = Path(metadata["metadataPath"])
    ctl.ensure_parent(checksum_path)
    checksum_path.write_text(f"{metadata['sha256']} *{archive_path.name}\n", encoding="utf-8")
    write_json(sidecar_path, metadata)


def read_snapshot_metadata(path: Path) -> dict[str, Any]:
    payload = ctl.read_json(path, {})
    return payload if isinstance(payload, dict) else {}


def snapshot_metadata_paths(root: Path, tier: str) -> list[Path]:
    tier_root = root / tier
    if not tier_root.exists():
        return []
    return sorted(tier_root.rglob("*.snapshot.json"))


def latest_snapshot_for_tier(root: Path, tier: str) -> dict[str, Any]:
    best: dict[str, Any] = {}
    best_dt: datetime | None = None
    for sidecar in snapshot_metadata_paths(root, tier):
        meta = read_snapshot_metadata(sidecar)
        candidate_dt = ctl.parse_iso(ctl.coerce_text(meta.get("createdAt")))
        if candidate_dt and (best_dt is None or candidate_dt > best_dt):
            best = meta
            best_dt = candidate_dt
    return ctl.normalize_backup_snapshot(best)


def collect_recent_snapshots(root: Path, limit: int = 6) -> list[dict[str, Any]]:
    items: list[tuple[datetime, dict[str, Any]]] = []
    for tier in ("hourly", "daily", "monthly", "yearly"):
        for sidecar in snapshot_metadata_paths(root, tier):
            meta = read_snapshot_metadata(sidecar)
            candidate_dt = ctl.parse_iso(ctl.coerce_text(meta.get("createdAt")))
            if candidate_dt:
                items.append((candidate_dt, ctl.normalize_backup_snapshot(meta)))
    items.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in items[:limit]]


def write_latest_pointer(root: Path, tier: str, metadata: dict[str, Any]) -> None:
    pointer_name = LATEST_POINTERS.get(tier)
    if not pointer_name:
        return
    write_json(root / pointer_name, ctl.normalize_backup_snapshot(metadata))


def copy_snapshot_to_tier(root: Path, source_metadata: dict[str, Any], target_tier: str, *, offsite_state: str = "") -> dict[str, Any]:
    source_dt = ctl.parse_iso(ctl.coerce_text(source_metadata.get("createdAt"))) or utc_now()
    source_archive = Path(ctl.coerce_text(source_metadata.get("archivePath")))
    target_dir = snapshot_dir_for(root, target_tier, source_dt)
    target_archive = target_dir / archive_name_for(target_tier, source_dt)
    target_checksum = checksum_path_for(target_archive)
    target_sidecar = sidecar_path_for(target_archive)
    ctl.ensure_parent(target_archive)
    shutil.copy2(source_archive, target_archive)
    shutil.copy2(Path(ctl.coerce_text(source_metadata.get("checksumPath"))), target_checksum)
    metadata = dict(source_metadata)
    metadata["snapshotId"] = snapshot_id_for(target_tier, source_dt)
    metadata["tier"] = target_tier
    metadata["archivePath"] = str(target_archive)
    metadata["checksumPath"] = str(target_checksum)
    metadata["metadataPath"] = str(target_sidecar)
    metadata["promotedFrom"] = ctl.coerce_text(source_metadata.get("archivePath"))
    if offsite_state:
        metadata["offsiteState"] = offsite_state
    write_json(target_sidecar, metadata)
    write_latest_pointer(root, target_tier, metadata)
    return ctl.normalize_backup_snapshot(metadata)


def prune_old_snapshots(root: Path, policy: dict[str, Any]) -> dict[str, int]:
    now = utc_now()
    hourly_days = int(policy.get("hourlyDays") or 7)
    monthly_count = int(policy.get("monthlyCount") or 12)
    counts = {"hourly": 0, "daily": 0, "monthly": 0}
    for sidecar in snapshot_metadata_paths(root, "hourly"):
        meta = read_snapshot_metadata(sidecar)
        created = ctl.parse_iso(ctl.coerce_text(meta.get("createdAt")))
        if created and (now - created).total_seconds() > hourly_days * 86400:
            delete_snapshot(meta)
            counts["hourly"] += 1
    for sidecar in snapshot_metadata_paths(root, "daily"):
        meta = read_snapshot_metadata(sidecar)
        created = ctl.parse_iso(ctl.coerce_text(meta.get("createdAt")))
        if created and (created.year != now.year or created.month != now.month):
            delete_snapshot(meta)
            counts["daily"] += 1
    for sidecar in snapshot_metadata_paths(root, "monthly"):
        meta = read_snapshot_metadata(sidecar)
        created = ctl.parse_iso(ctl.coerce_text(meta.get("createdAt")))
        if created:
            months_old = (now.year - created.year) * 12 + (now.month - created.month)
            if months_old >= monthly_count:
                delete_snapshot(meta)
                counts["monthly"] += 1
    return counts


def delete_snapshot(metadata: dict[str, Any]) -> None:
    for key in ("archivePath", "checksumPath", "metadataPath"):
        path = Path(ctl.coerce_text(metadata.get(key)))
        if path.exists():
            path.unlink()


def run_export_private_state(workspace: Path) -> dict[str, Any]:
    script_path = workspace / "brain" / "tools" / "export_private_state.ps1"
    proc = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script_path),
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(Path.home()),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr or proc.stdout or "export_private_state.ps1 failed")
    payload = json.loads(proc.stdout)
    if not isinstance(payload, dict):
        raise RuntimeError("export_private_state.ps1 returned non-object JSON")
    return payload


def compact_export_result(payload: dict[str, Any] | None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    return {
        "status": ctl.coerce_text(item.get("status")) or ("SKIP" if not item else "PASS"),
        "manifestPath": ctl.coerce_text(item.get("manifestPath")),
        "outputRoot": ctl.coerce_text(item.get("outputRoot")),
        "copiedFiles": max(0, int(item.get("copiedFiles") or 0)),
        "copiedBytes": max(0, int(item.get("copiedBytes") or 0)),
    }


def maybe_mirror_daily_snapshot(workspace: Path, metadata: dict[str, Any], policy: dict[str, Any]) -> str:
    repo_path_text = ctl.coerce_text(policy.get("operatorBackupRepoPathResolved")) or ctl.coerce_text(policy.get("operatorBackupRepoPath"))
    if not repo_path_text:
        return "skipped_unconfigured"
    repo_path = ctl.resolve_user_scoped_path(repo_path_text)
    if not repo_path.exists():
        return "mirror_failed_missing_repo"
    code, _ = ctl.git_command_text(repo_path, "rev-parse", "--is-inside-work-tree")
    if code != 0:
        return "mirror_failed_not_git_repo"
    source_dt = ctl.parse_iso(ctl.coerce_text(metadata.get("createdAt"))) or utc_now()
    target_dir = repo_path / "snapshots" / "daily" / source_dt.strftime("%Y") / source_dt.strftime("%Y-%m") / source_dt.strftime("%Y-%m-%d")
    target_archive = target_dir / Path(ctl.coerce_text(metadata.get("archivePath"))).name
    target_checksum = target_archive.with_suffix(target_archive.suffix + ".sha256")
    target_sidecar = target_archive.with_suffix(target_archive.suffix + ".snapshot.json")
    ctl.ensure_parent(target_archive)
    shutil.copy2(Path(metadata["archivePath"]), target_archive)
    shutil.copy2(Path(metadata["checksumPath"]), target_checksum)
    shutil.copy2(Path(metadata["metadataPath"]), target_sidecar)
    write_json(repo_path / "latest-daily.json", ctl.normalize_backup_snapshot({**metadata, "archivePath": str(target_archive), "checksumPath": str(target_checksum), "metadataPath": str(target_sidecar)}))
    subprocess.run(["git", "-C", str(repo_path), "add", "."], check=False, capture_output=True)
    status_proc = subprocess.run(["git", "-C", str(repo_path), "status", "--short"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if status_proc.returncode != 0:
        return "mirror_failed_status"
    if status_proc.stdout.strip():
        commit_proc = subprocess.run(
            ["git", "-C", str(repo_path), "commit", "-m", f"backup: daily snapshot {source_dt.strftime('%Y-%m-%d')}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if commit_proc.returncode != 0:
            return "mirror_failed_commit"
    remote_name = ctl.coerce_text(policy.get("operatorBackupRemoteName")) or "origin"
    push_proc = subprocess.run(
        ["git", "-C", str(repo_path), "push", remote_name],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if push_proc.returncode != 0:
        return "mirror_failed_push"
    return "mirrored"


def build_backup_state(workspace: Path, *, manifest: dict[str, Any], export_result: dict[str, Any] | None, root: Path, latest: dict[str, dict[str, Any]], summary: str) -> dict[str, Any]:
    policy = backup_policy(workspace)
    return ctl.normalize_backup_state(
        {
            "available": True,
            "configured": bool(root),
            "archiveRoot": str(root),
            "schedulerIntervalMinutes": int(policy.get("schedulerIntervalMinutes") or 60),
            "latestCanonicalCreatedAt": manifest_timestamp_text(manifest),
            "latestCanonicalSizeBytes": ctl.directory_size_bytes(full_save_root(workspace)),
            "lastSuccessfulExportAt": manifest_timestamp_text(manifest) if export_result else ctl.coerce_text((latest.get("hourly") or {}).get("manifestCreatedAt")),
            "latestHourlySnapshot": latest.get("hourly") or {},
            "latestDailySnapshot": latest.get("daily") or {},
            "latestMonthlySnapshot": latest.get("monthly") or {},
            "latestYearlySnapshot": latest.get("yearly") or {},
            "recentSnapshots": collect_recent_snapshots(root, limit=8),
            "retention": {
                "hourlyDays": int(policy.get("hourlyDays") or 7),
                "monthlyCount": int(policy.get("monthlyCount") or 12),
                "dailyMirrorEnabled": bool(policy.get("dailyMirrorEnabled", True)),
            },
            "summary": summary,
            "statePath": str(ctl.BACKUP_STATE_REL),
            "lastUpdatedAt": ctl.now_iso(),
        }
    )


def run_tick(workspace: Path, *, force: bool, skip_export: bool) -> dict[str, Any]:
    policy = backup_policy(workspace)
    root = archive_root(workspace)
    root.mkdir(parents=True, exist_ok=True)
    current_state = ctl.build_backup_state_runtime(workspace)
    last_hourly = current_state.get("latestHourlySnapshot") if isinstance(current_state.get("latestHourlySnapshot"), dict) else {}
    last_hourly_at = ctl.parse_iso(ctl.coerce_text(last_hourly.get("manifestCreatedAt")) or ctl.coerce_text(last_hourly.get("createdAt")))
    due = force or last_hourly_at is None or (utc_now() - last_hourly_at).total_seconds() >= int(policy.get("schedulerIntervalMinutes") or 60) * 60
    export_result: dict[str, Any] | None = None
    if due:
        export_result = None if skip_export else run_export_private_state(workspace)
        manifest = read_manifest(workspace)
        source_dt = manifest_timestamp_dt(manifest)
        archive_path = snapshot_dir_for(root, "hourly", source_dt) / archive_name_for("hourly", source_dt)
        zip_full_save(full_save_root(workspace), archive_path)
        digest = sha256_file(archive_path)
        metadata = build_snapshot_metadata(
            workspace=workspace,
            tier="hourly",
            archive_path=archive_path,
            checksum_path=checksum_path_for(archive_path),
            manifest=manifest,
            sha256=digest,
        )
        write_snapshot_sidecars(metadata)
        write_latest_pointer(root, "hourly", metadata)
        daily_meta = copy_snapshot_to_tier(root, metadata, "daily")
        offsite_state = maybe_mirror_daily_snapshot(workspace, daily_meta, policy) if bool(policy.get("dailyMirrorEnabled", True)) else "daily_mirror_disabled"
        daily_meta = copy_snapshot_to_tier(root, metadata, "daily", offsite_state=offsite_state)
        monthly_meta = copy_snapshot_to_tier(root, daily_meta, "monthly", offsite_state=offsite_state)
        yearly_meta = copy_snapshot_to_tier(root, monthly_meta, "yearly", offsite_state=offsite_state)
        pruned = prune_old_snapshots(root, policy)
        ledger_entry = {
            "loggedAt": ctl.now_iso(),
            "snapshotId": metadata["snapshotId"],
            "manifestCreatedAt": metadata["manifestCreatedAt"],
            "archivePath": metadata["archivePath"],
            "retentionClass": "hourly",
            "promotions": {
                "daily": daily_meta["archivePath"],
                "monthly": monthly_meta["archivePath"],
                "yearly": yearly_meta["archivePath"],
            },
            "offsiteState": offsite_state,
            "pruned": pruned,
        }
        append_jsonl(root / BACKUP_LEDGER_NAME, ledger_entry)
        latest = {
            "hourly": metadata,
            "daily": daily_meta,
            "monthly": monthly_meta,
            "yearly": yearly_meta,
        }
        summary = f"Created hourly hard-save archive from {metadata['manifestCreatedAt']} and refreshed promoted tiers."
        state = build_backup_state(workspace, manifest=manifest, export_result=export_result, root=root, latest=latest, summary=summary)
        write_json(workspace / ctl.BACKUP_STATE_REL, state)
        return {
            "status": "PASS",
            "reason": summary,
            "due": True,
            "exportResult": compact_export_result(export_result),
            "latest": latest,
            "backupState": state,
            "evidencePaths": [str(workspace / ctl.BACKUP_STATE_REL), str(root / BACKUP_LEDGER_NAME)],
        }

    manifest = read_manifest(workspace)
    latest = {
        "hourly": latest_snapshot_for_tier(root, "hourly"),
        "daily": latest_snapshot_for_tier(root, "daily"),
        "monthly": latest_snapshot_for_tier(root, "monthly"),
        "yearly": latest_snapshot_for_tier(root, "yearly"),
    }
    summary = f"Hard-save rotation not due yet; latest hourly archive remains {ctl.coerce_text((latest['hourly'] or {}).get('createdAt')) or 'unavailable'}."
    state = build_backup_state(workspace, manifest=manifest, export_result=None, root=root, latest=latest, summary=summary)
    write_json(workspace / ctl.BACKUP_STATE_REL, state)
    return {
        "status": "SKIP",
        "reason": summary,
        "due": False,
        "backupState": state,
        "evidencePaths": [str(workspace / ctl.BACKUP_STATE_REL)],
    }


def cmd_status(workspace: Path) -> dict[str, Any]:
    state = ctl.build_backup_state_runtime(workspace)
    return {
        "status": "PASS",
        "reason": ctl.coerce_text(state.get("summary")),
        "backupState": state,
        "evidencePaths": [str(workspace / ctl.BACKUP_STATE_REL)],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create dated ME-ANNA hard-save archives.")
    parser.add_argument("--workspace", default=str(Path(__file__).resolve().parents[2]))
    sub = parser.add_subparsers(dest="command", required=True)
    tick = sub.add_parser("tick")
    tick.add_argument("--force", action="store_true")
    tick.add_argument("--skip-export", action="store_true")
    sub.add_parser("status")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    workspace = Path(args.workspace).resolve()
    if args.command == "tick":
        result = run_tick(workspace, force=bool(args.force), skip_export=bool(args.skip_export))
    else:
        result = cmd_status(workspace)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
