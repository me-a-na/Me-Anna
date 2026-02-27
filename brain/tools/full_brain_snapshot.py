#!/usr/bin/env python3
"""Create a restorable FULL_BRAIN snapshot (workspace runtime + OpenClaw state).

Safe by default:
- excludes secrets unless --include-secrets is provided.
- supports no-op mode based on assistant message activity.
"""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


WORKSPACE_ITEMS = [
    "MEMORY.md",
    "memory",
    "brain/nodes",
    "brain/scratch",
    "brain/_state",
    "TASKLIST.md",
    "docs",
]

STATE_ITEMS_SAFE = [
    "agents",
    "memory",
    "cron",
    "telegram",
    "completions",
    "devices",
    "identity",
    "update-check.json",
]

STATE_ITEMS_SECRETS = [
    "openclaw.json",
    "credentials",
]


def now_stamp() -> str:
    return datetime.now(tz=UTC).strftime("%Y-%m-%dT%H-%M-%SZ")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create FULL_BRAIN snapshot")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--state-dir", default=str(Path.home() / ".openclaw-fastlane"))
    parser.add_argument("--out-root", default="brain/restore_snapshots")
    parser.add_argument("--label", default="")
    parser.add_argument("--include-secrets", action="store_true", help="Include openclaw.json + credentials")
    parser.add_argument("--mode", choices=["assistant", "always"], default="assistant")
    parser.add_argument("--session-rollup-state", default="brain/_state/body/session-rollup-state.json")
    parser.add_argument("--snapshot-state", default="brain/_state/body/full-brain-snapshot-state.json")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def looks_secret_key(key: str) -> bool:
    k = key.lower()
    exact = {
        "token",
        "bottoken",
        "apikey",
        "api_key",
        "accesstoken",
        "refreshtoken",
        "password",
        "secret",
        "clientsecret",
    }
    if k in exact:
        return True
    return any(x in k for x in ["token", "apikey", "password", "secret"])


def redact(obj: Any) -> Any:
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if looks_secret_key(str(k)):
                out[k] = "__REDACTED__"
            else:
                out[k] = redact(v)
        return out
    if isinstance(obj, list):
        return [redact(x) for x in obj]
    return obj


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


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    state_dir = Path(args.state_dir).resolve()
    out_root = resolve_path(workspace, args.out_root)
    session_rollup_state = resolve_path(workspace, args.session_rollup_state)
    snapshot_state_file = resolve_path(workspace, args.snapshot_state)

    # Safety guard: snapshot root must not live inside copied workspace sections
    for rel in WORKSPACE_ITEMS:
        src = (workspace / rel).resolve()
        try:
            out_root.relative_to(src)
            print(
                json.dumps(
                    {
                        "status": "ERROR",
                        "error": f"out-root must be outside copied workspace path: {out_root} inside {src}",
                        "hint": "Use --out-root brain/restore_snapshots (commit-friendly) or a path outside workspace.",
                    },
                    ensure_ascii=True,
                )
            )
            return 2
        except ValueError:
            pass

    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2
    if not state_dir.exists():
        print(json.dumps({"status": "ERROR", "error": f"state dir missing: {state_dir}"}, ensure_ascii=True))
        return 2

    rollup_state = read_json(session_rollup_state, default={})
    snapshot_state = read_json(snapshot_state_file, default={})

    assistant_total = int(rollup_state.get("assistantMessagesTotal", 0)) if isinstance(rollup_state, dict) else 0
    prev_assistant_total = int(snapshot_state.get("assistantMessagesTotal", 0)) if isinstance(snapshot_state, dict) else 0
    assistant_delta = assistant_total - prev_assistant_total

    if args.mode == "assistant" and not args.force and assistant_delta <= 0:
        print(
            json.dumps(
                {
                    "status": "ok",
                    "saved": False,
                    "reason": "no-new-assistant-replies",
                    "assistantMessagesTotal": assistant_total,
                    "assistantDelta": assistant_delta,
                },
                ensure_ascii=True,
            )
        )
        return 0

    stamp = now_stamp()
    label = (args.label or "").strip().replace(" ", "-")
    snapshot_id = f"{stamp}-{label}" if label else stamp
    snapshot_dir = out_root / snapshot_id

    manifest: dict[str, Any] = {
        "snapshotId": snapshot_id,
        "createdAt": datetime.now(tz=UTC).isoformat().replace("+00:00", "Z"),
        "workspace": str(workspace),
        "stateDir": str(state_dir),
        "includeSecrets": bool(args.include_secrets),
        "mode": args.mode,
        "assistantMessagesTotal": assistant_total,
        "assistantDelta": assistant_delta,
        "copied": {
            "workspace": [],
            "openclawState": [],
            "files": 0,
            "bytes": 0,
        },
        "warnings": [],
    }

    for rel in WORKSPACE_ITEMS:
        src = workspace / rel
        dst = snapshot_dir / "workspace" / rel
        files, size = (0, 0)
        if not args.dry_run:
            files, size = copy_any(src, dst)
        elif src.exists():
            if src.is_file():
                files = 1
                size = src.stat().st_size
            else:
                files = sum(1 for p in src.rglob("*") if p.is_file())
                size = sum((p.stat().st_size for p in src.rglob("*") if p.is_file()), 0)

        manifest["copied"]["workspace"].append({"path": rel, "files": files, "bytes": size})
        manifest["copied"]["files"] += files
        manifest["copied"]["bytes"] += size

    state_items = list(STATE_ITEMS_SAFE)
    if args.include_secrets:
        state_items.extend(STATE_ITEMS_SECRETS)

    for rel in state_items:
        src = state_dir / rel
        dst = snapshot_dir / "openclaw-state" / rel

        if rel == "openclaw.json" and not args.include_secrets:
            # Should not happen due state_items, but keep guard.
            continue

        files, size = (0, 0)
        if not args.dry_run:
            files, size = copy_any(src, dst)
        elif src.exists():
            if src.is_file():
                files = 1
                size = src.stat().st_size
            else:
                files = sum(1 for p in src.rglob("*") if p.is_file())
                size = sum((p.stat().st_size for p in src.rglob("*") if p.is_file()), 0)

        manifest["copied"]["openclawState"].append({"path": rel, "files": files, "bytes": size})
        manifest["copied"]["files"] += files
        manifest["copied"]["bytes"] += size

    # Always write redacted config in safe mode for reproducible diagnostics.
    redacted_cfg_path = snapshot_dir / "openclaw-state" / "openclaw.json.redacted"
    cfg_src = state_dir / "openclaw.json"
    if cfg_src.exists():
        cfg_obj = read_json(cfg_src, default={})
        if isinstance(cfg_obj, dict):
            redacted = redact(cfg_obj)
            if not args.dry_run:
                redacted_cfg_path.parent.mkdir(parents=True, exist_ok=True)
                redacted_cfg_path.write_text(json.dumps(redacted, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    if not args.include_secrets:
        manifest["warnings"].append("secrets excluded (use --include-secrets for local-only full replay)")

    if not args.dry_run:
        write_json(snapshot_dir / "manifest.json", manifest)
        write_json(
            snapshot_state_file,
            {
                "updatedAt": datetime.now(tz=UTC).isoformat().replace("+00:00", "Z"),
                "lastSnapshotId": snapshot_id,
                "lastSnapshotPath": str(snapshot_dir),
                "assistantMessagesTotal": assistant_total,
            },
        )

    print(
        json.dumps(
            {
                "status": "ok",
                "saved": not args.dry_run,
                "dryRun": bool(args.dry_run),
                "snapshotId": snapshot_id,
                "snapshotPath": str(snapshot_dir),
                "includeSecrets": bool(args.include_secrets),
                "assistantDelta": assistant_delta,
                "files": manifest["copied"]["files"],
                "bytes": manifest["copied"]["bytes"],
                "warnings": manifest["warnings"],
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
