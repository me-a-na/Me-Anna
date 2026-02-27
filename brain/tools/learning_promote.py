#!/usr/bin/env python3
"""Promote a gated learning candidate into active registry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_text, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Promote learning candidate")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--gate-report", default="brain/_state/learning/gates/latest.json")
    parser.add_argument("--registry", default="brain/_state/learning/registry.json")
    parser.add_argument("--reports-dir", default="brain/_state/reports")
    parser.add_argument("--candidate-id", default="")
    parser.add_argument("--reason", default="gate_pass")
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def init_registry() -> dict[str, Any]:
    return {
        "version": 1,
        "updatedAt": now_iso_utc(),
        "activeCandidateId": "",
        "entries": [],
    }


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    gate_path = resolve_path(workspace, args.gate_report)
    registry_path = resolve_path(workspace, args.registry)
    reports_dir = resolve_path(workspace, args.reports_dir)

    gate = load_json(gate_path, default={})
    if not isinstance(gate, dict) or as_text(gate.get("status")) != "PASS":
        print(json.dumps({"status": "ERROR", "error": f"gate not PASS: {gate_path}"}, ensure_ascii=True))
        return 2

    passed = gate.get("passedCandidates") if isinstance(gate.get("passedCandidates"), list) else []
    passed_ids = {as_text(row.get("candidateId")) for row in passed if isinstance(row, dict)}

    candidate_id = as_text(args.candidate_id).strip() or as_text(gate.get("recommendedCandidateId")).strip()
    if not candidate_id:
        print(json.dumps({"status": "ERROR", "error": "no candidate id provided/recommended"}, ensure_ascii=True))
        return 2
    if candidate_id not in passed_ids:
        print(json.dumps({"status": "ERROR", "error": f"candidate not gate-passed: {candidate_id}"}, ensure_ascii=True))
        return 2

    registry = load_json(registry_path, default=None)
    if not isinstance(registry, dict):
        registry = init_registry()
    if not isinstance(registry.get("entries"), list):
        registry["entries"] = []

    entries: list[dict[str, Any]] = [entry for entry in registry["entries"] if isinstance(entry, dict)]
    active_before = as_text(registry.get("activeCandidateId"))

    if active_before == candidate_id:
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "candidateId": candidate_id,
                    "activeBefore": active_before,
                    "activeAfter": active_before,
                    "registryPath": str(registry_path),
                    "reportPath": "",
                    "noop": True,
                },
                ensure_ascii=True,
            )
        )
        return 0

    now = now_iso_utc()
    for entry in entries:
        if as_text(entry.get("status")) == "active":
            entry["status"] = "superseded"
            entry["supersededAt"] = now
            entry["supersededBy"] = candidate_id

    next_version = 1 + max([int(entry.get("version", 0)) for entry in entries] + [0])
    promoted_entry = {
        "candidateId": candidate_id,
        "version": next_version,
        "status": "active",
        "promotedAt": now,
        "reason": as_text(args.reason),
        "sourceGateReport": str(gate_path),
        "rollbackTo": active_before,
    }
    entries.append(promoted_entry)

    registry["updatedAt"] = now
    registry["activeCandidateId"] = candidate_id
    registry["entries"] = entries

    if registry_path.exists():
        backup = registry_path.with_name(f"registry.backup-{now.replace(':', '-')}.json")
        write_json(backup, load_json(registry_path, default={}))

    write_json(registry_path, registry)

    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"learning-promotion-{now.replace(':', '-')}.json"
    write_json(
        report_path,
        {
            "generatedAt": now,
            "status": "PASS",
            "candidateId": candidate_id,
            "activeBefore": active_before,
            "activeAfter": candidate_id,
            "registryPath": str(registry_path),
            "reportPath": str(report_path),
            "sourceGateReport": str(gate_path),
            "entry": promoted_entry,
        },
    )

    print(
        json.dumps(
            {
                "status": "PASS",
                "candidateId": candidate_id,
                "activeBefore": active_before,
                "activeAfter": candidate_id,
                "registryPath": str(registry_path),
                "reportPath": str(report_path),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
