#!/usr/bin/env python3
"""Restore FULL_BRAIN snapshot into workspace + OpenClaw state directories."""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Restore FULL_BRAIN snapshot")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--state-dir", default=str(Path.home() / ".openclaw-fastlane"))
    parser.add_argument("--snapshot", required=True, help="Snapshot dir or .zip created by full_brain_snapshot.py")
    parser.add_argument("--restore-secrets", action="store_true", help="Restore openclaw.json/credentials if present")
    parser.add_argument("--apply", action="store_true", help="Perform restore (default is dry-run)")
    return parser.parse_args()


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def copy_any(src: Path, dst: Path) -> tuple[int, int]:
    if not src.exists():
        return (0, 0)
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return (1, src.stat().st_size)
    if src.is_dir():
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        files = 0
        size = 0
        for p in dst.rglob("*"):
            if p.is_file():
                files += 1
                try:
                    size += p.stat().st_size
                except OSError:
                    pass
        return (files, size)
    return (0, 0)


def resolve_snapshot_root(snapshot_arg: str) -> tuple[Path, tempfile.TemporaryDirectory[str] | None]:
    p = Path(snapshot_arg).resolve()
    temp_dir: tempfile.TemporaryDirectory[str] | None = None

    if p.is_dir():
        return p, None

    if p.is_file() and p.suffix.lower() == ".zip":
        temp_dir = tempfile.TemporaryDirectory(prefix="full-brain-restore-")
        shutil.unpack_archive(str(p), temp_dir.name)
        root = Path(temp_dir.name)
        if (root / "manifest.json").exists():
            return root, temp_dir
        children = [x for x in root.iterdir() if x.is_dir()]
        for child in children:
            if (child / "manifest.json").exists():
                return child, temp_dir
        return root, temp_dir

    raise FileNotFoundError(f"snapshot not found/unsupported: {snapshot_arg}")


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    state_dir = Path(args.state_dir).resolve()

    try:
        snapshot_root, temp_dir = resolve_snapshot_root(args.snapshot)
    except FileNotFoundError as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=True))
        return 2

    manifest_path = snapshot_root / "manifest.json"
    manifest = read_json(manifest_path, default={})

    workspace_src = snapshot_root / "workspace"
    state_src = snapshot_root / "openclaw-state"

    if not workspace_src.exists() and not state_src.exists():
        print(json.dumps({"status": "ERROR", "error": f"snapshot payload missing: {snapshot_root}"}, ensure_ascii=True))
        if temp_dir:
            temp_dir.cleanup()
        return 2

    copied_files = 0
    copied_bytes = 0
    restored_workspace: list[str] = []
    restored_state: list[str] = []
    skipped_state: list[str] = []

    # Workspace restore
    if workspace_src.exists():
        for item in sorted(workspace_src.iterdir()):
            dst = workspace / item.name
            if args.apply:
                files, size = copy_any(item, dst)
            else:
                if item.is_file():
                    files, size = 1, item.stat().st_size
                else:
                    files = sum(1 for p in item.rglob("*") if p.is_file())
                    size = sum((p.stat().st_size for p in item.rglob("*") if p.is_file()), 0)
            copied_files += files
            copied_bytes += size
            restored_workspace.append(item.name)

    # OpenClaw state restore
    if state_src.exists():
        for item in sorted(state_src.iterdir()):
            name = item.name
            if name in {"openclaw.json", "credentials"} and not args.restore_secrets:
                skipped_state.append(name)
                continue
            # redacted file is for diagnostics only
            if name.endswith(".redacted"):
                skipped_state.append(name)
                continue

            dst = state_dir / name
            if args.apply:
                files, size = copy_any(item, dst)
            else:
                if item.is_file():
                    files, size = 1, item.stat().st_size
                else:
                    files = sum(1 for p in item.rglob("*") if p.is_file())
                    size = sum((p.stat().st_size for p in item.rglob("*") if p.is_file()), 0)
            copied_files += files
            copied_bytes += size
            restored_state.append(name)

    payload = {
        "status": "ok",
        "applied": bool(args.apply),
        "snapshotRoot": str(snapshot_root),
        "workspace": str(workspace),
        "stateDir": str(state_dir),
        "manifestPath": str(manifest_path),
        "snapshotId": manifest.get("snapshotId") if isinstance(manifest, dict) else "",
        "copiedFiles": copied_files,
        "copiedBytes": copied_bytes,
        "restoredWorkspaceItems": restored_workspace,
        "restoredStateItems": restored_state,
        "skippedStateItems": skipped_state,
        "note": "dry-run only" if not args.apply else "restore applied",
    }

    print(json.dumps(payload, ensure_ascii=True))

    if temp_dir:
        temp_dir.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
