#!/usr/bin/env python3
"""Validate a forced-fallback sovereignty drill from existing run logs.

Usage pattern:
1) Run one agent turn with BRAIN_SQLITE_FORCE_FALLBACK=1
2) Run one normal agent turn without that env var
3) Run this script to confirm forced->normal recovery sequence
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate forced fallback sovereignty drill from run logs")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain\workspace",
        help="Workspace root containing brain/_state/runs",
    )
    parser.add_argument(
        "--surface",
        choices=["continuity", "structural", "both"],
        default="both",
        help="Which read-path surface to validate",
    )
    parser.add_argument(
        "--expect-overlap",
        type=float,
        default=1.0,
        help="Required minimum continuity overlap on recovery row",
    )
    parser.add_argument(
        "--max-drift",
        type=int,
        default=0,
        help="Required maximum continuity run-count drift on recovery row",
    )
    parser.add_argument(
        "--max-missing-critical",
        type=int,
        default=0,
        help="Required maximum continuity missing-critical count on recovery row",
    )
    parser.add_argument(
        "--max-gap-rows",
        type=int,
        default=8,
        help="Maximum allowed row distance between forced and recovery rows",
    )
    parser.add_argument(
        "--prompt-token",
        default="",
        help="Optional token that must appear in both forced and recovery promptPreview",
    )
    return parser.parse_args()


def load_run_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows: list[dict[str, Any]] = []
    for path in sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def continuity_snapshot(row: dict[str, Any]) -> dict[str, Any]:
    actions = row.get("actions") or {}
    return {
        "mode": str(actions.get("continuityReadMode") or ""),
        "reason": str(actions.get("continuityReadFallbackReason") or ""),
        "overlap": as_float(actions.get("continuitySqliteShadowOverlap"), 0.0),
        "drift": as_int(actions.get("continuitySqliteShadowRunCountDrift"), 0),
        "missing": as_int(actions.get("continuitySqliteShadowMissingCriticalCount"), 0),
    }


def structural_snapshot(row: dict[str, Any]) -> dict[str, Any]:
    recall = row.get("recall") or {}
    return {
        "mode": str(recall.get("structuralReadMode") or ""),
        "reason": str(recall.get("structuralReadFallbackReason") or ""),
    }


def is_forced_row(row: dict[str, Any], surface: str) -> bool:
    if surface in {"continuity", "both"}:
        c = continuity_snapshot(row)
        if c["mode"] == "json_fallback" and c["reason"] == "forced_drill":
            return True
    if surface in {"structural", "both"}:
        s = structural_snapshot(row)
        if s["mode"] == "json_fallback" and s["reason"] == "forced_drill":
            return True
    return False


def is_recovery_row(row: dict[str, Any], surface: str) -> bool:
    if surface in {"continuity", "both"}:
        c = continuity_snapshot(row)
        if not c["mode"].startswith("sqlite") or c["reason"] == "forced_drill":
            return False
    if surface in {"structural", "both"}:
        s = structural_snapshot(row)
        if not s["mode"].startswith("sqlite") or s["reason"] == "forced_drill":
            return False
    return True


def row_preview(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "at": row.get("at"),
        "prompt": row.get("promptPreview"),
        "continuity": continuity_snapshot(row),
        "structural": structural_snapshot(row),
    }


def row_matches_token(row: dict[str, Any], token: str) -> bool:
    tok = token.strip()
    if not tok:
        return True
    preview = str(row.get("promptPreview") or "")
    return tok in preview


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    rows = load_run_rows(workspace)
    if not rows:
        print(json.dumps({"status": "FAIL", "failures": ["no run rows found"]}, ensure_ascii=True))
        return 1

    forced_idx = -1
    recovery_idx = -1
    latest_forced_idx = -1
    for idx in range(len(rows) - 1, -1, -1):
        if not row_matches_token(rows[idx], args.prompt_token):
            continue
        if not is_forced_row(rows[idx], args.surface):
            continue
        if latest_forced_idx < 0:
            latest_forced_idx = idx
        limit = min(len(rows), idx + 1 + int(args.max_gap_rows))
        probe_recovery = -1
        for j in range(idx + 1, limit):
            if not row_matches_token(rows[j], args.prompt_token):
                continue
            if is_recovery_row(rows[j], args.surface):
                probe_recovery = j
                break
        if probe_recovery >= 0:
            forced_idx = idx
            recovery_idx = probe_recovery
            break

    failures: list[str] = []
    if forced_idx < 0:
        failures.append("no recent forced_drill fallback row found")
        payload = {"status": "FAIL", "workspace": str(workspace), "surface": args.surface, "failures": failures}
        print(json.dumps(payload, ensure_ascii=True))
        return 1

    if recovery_idx < 0:
        if latest_forced_idx >= 0:
            failures.append("no clean sqlite recovery row found after recent forced_drill rows")
        else:
            failures.append("no recent forced_drill fallback row found")
    else:
        if args.surface in {"continuity", "both"}:
            c = continuity_snapshot(rows[recovery_idx])
            if c["overlap"] < float(args.expect_overlap):
                failures.append(f"recovery continuity overlap {c['overlap']} < {args.expect_overlap}")
            if c["drift"] > int(args.max_drift):
                failures.append(f"recovery continuity drift {c['drift']} > {args.max_drift}")
            if c["missing"] > int(args.max_missing_critical):
                failures.append(f"recovery continuity missing {c['missing']} > {args.max_missing_critical}")

    payload = {
        "status": "PASS" if not failures else "FAIL",
        "workspace": str(workspace),
        "surface": args.surface,
        "promptToken": args.prompt_token,
        "latestForcedIndex": latest_forced_idx,
        "forcedIndex": forced_idx,
        "recoveryIndex": recovery_idx,
        "forcedRow": row_preview(rows[forced_idx]) if forced_idx >= 0 else None,
        "recoveryRow": row_preview(rows[recovery_idx]) if recovery_idx >= 0 else None,
        "maxGapRows": int(args.max_gap_rows),
        "failures": failures,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
