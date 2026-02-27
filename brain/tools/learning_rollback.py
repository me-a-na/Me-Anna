#!/usr/bin/env python3
"""Rollback active learning candidate to previous safe candidate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_text, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rollback learning candidate")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--registry", default="brain/_state/learning/registry.json")
    parser.add_argument("--reports-dir", default="brain/_state/reports")
    parser.add_argument("--candidate-id", default="", help="Active candidate id to rollback (optional)")
    parser.add_argument("--rollback-to", default="", help="Target candidate id (optional)")
    parser.add_argument("--reason", default="manual_rollback")
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    registry_path = resolve_path(workspace, args.registry)
    reports_dir = resolve_path(workspace, args.reports_dir)

    registry = load_json(registry_path, default={})
    if not isinstance(registry, dict):
        print(json.dumps({"status": "ERROR", "error": f"invalid registry: {registry_path}"}, ensure_ascii=True))
        return 2

    entries = registry.get("entries") if isinstance(registry.get("entries"), list) else []
    entries = [entry for entry in entries if isinstance(entry, dict)]
    if not entries:
        print(json.dumps({"status": "ERROR", "error": "registry has no entries"}, ensure_ascii=True))
        return 2

    active_id = as_text(args.candidate_id).strip() or as_text(registry.get("activeCandidateId")).strip()
    if not active_id:
        print(json.dumps({"status": "ERROR", "error": "no active candidate to rollback"}, ensure_ascii=True))
        return 2

    active_entry = None
    for entry in reversed(entries):
        if as_text(entry.get("candidateId")) == active_id and as_text(entry.get("status")) == "active":
            active_entry = entry
            break
    if active_entry is None:
        print(json.dumps({"status": "ERROR", "error": f"active entry not found: {active_id}"}, ensure_ascii=True))
        return 2

    rollback_to = as_text(args.rollback_to).strip() or as_text(active_entry.get("rollbackTo")).strip()
    if not rollback_to:
        for entry in reversed(entries):
            candidate = as_text(entry.get("candidateId"))
            if candidate and candidate != active_id:
                rollback_to = candidate
                break

    if not rollback_to:
        print(json.dumps({"status": "ERROR", "error": "no rollback target found"}, ensure_ascii=True))
        return 2

    now = now_iso_utc()
    active_entry["status"] = "rolled_back"
    active_entry["rolledBackAt"] = now
    active_entry["rollbackReason"] = as_text(args.reason)
    active_entry["rolledBackTo"] = rollback_to

    target_found = False
    for entry in entries:
        if as_text(entry.get("candidateId")) == rollback_to:
            entry["status"] = "active"
            entry["reactivatedAt"] = now
            entry["reactivationReason"] = f"rollback_from:{active_id}"
            target_found = True

    if not target_found:
        entries.append(
            {
                "candidateId": rollback_to,
                "version": 1 + max([int(e.get("version", 0)) for e in entries] + [0]),
                "status": "active",
                "promotedAt": now,
                "reason": "rollback_target_injected",
                "sourceGateReport": "",
                "rollbackTo": "",
            }
        )

    registry["updatedAt"] = now
    registry["activeCandidateId"] = rollback_to
    registry["entries"] = entries

    if registry_path.exists():
        backup = registry_path.with_name(f"registry.backup-{now.replace(':', '-')}.json")
        write_json(backup, load_json(registry_path, default={}))
    write_json(registry_path, registry)

    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"learning-rollback-{now.replace(':', '-')}.json"
    write_json(
        report_path,
        {
            "generatedAt": now,
            "status": "PASS",
            "rolledBackCandidate": active_id,
            "rollbackTarget": rollback_to,
            "reason": as_text(args.reason),
            "registryPath": str(registry_path),
        },
    )

    print(
        json.dumps(
            {
                "status": "PASS",
                "rolledBackCandidate": active_id,
                "rollbackTarget": rollback_to,
                "registryPath": str(registry_path),
                "reportPath": str(report_path),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
