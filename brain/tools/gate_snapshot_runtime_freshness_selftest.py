#!/usr/bin/env python3
"""Regression selftest for stale runtime windows in gate_snapshot."""

from __future__ import annotations

import json
import sqlite3
import tempfile
from dataclasses import dataclass
from pathlib import Path

import body_v1_tick_once as body


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def make_workspace(prefix: str) -> Path:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    (workspace / "brain" / "_state" / "runs").mkdir(parents=True, exist_ok=True)
    return workspace


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def append_jsonl(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def stale_structural_row(at: str) -> dict[str, object]:
    return {
        "at": at,
        "actions": {
            "continuityReadMode": "json_fallback",
            "continuityReadFallbackReason": "low_overlap",
            "continuityInjectedLineCount": 0,
            "continuitySqliteShadowJsonLineCount": 0,
            "continuitySqliteShadowSqliteLineCount": 0,
        },
        "recall": {
            "structuralCount": 1,
            "structuralSqliteShadowJsonCount": 1,
            "structuralSqliteShadowSqliteCount": 1,
            "structuralSqliteShadowOverlap": 0.0,
            "structuralSqliteShadowRankDrift": 0.0,
            "structuralSqliteShadowMissingCriticalCount": 0,
            "structuralReadMode": "sqlite_canary",
        },
    }


def stale_rows_dropped_case() -> TestResult:
    workspace = make_workspace("gate-runtime-freshness-drop-")
    stale_at = body.to_iso(body.now_utc() - body.timedelta(minutes=30))
    append_jsonl(workspace / "brain" / "_state" / "runs" / "stale.jsonl", stale_structural_row(stale_at))
    snapshot, _ = body.collect_runtime_snapshot(
        workspace,
        guard_min_overlap=body.MIN_GUARD_OVERLAP,
        guard_max_drift=body.MAX_GUARD_DRIFT,
        guard_max_missing_critical=body.MAX_GUARD_MISSING_CRITICAL,
        limit=120,
    )
    ok = (
        int(snapshot.get("sampleSize") or 0) == 0
        and int(snapshot.get("staleRowsDropped") or 0) == 1
        and int(snapshot.get("gateBreachRows") or 0) == 0
        and int(snapshot.get("structuralGateBreachCount") or 0) == 0
    )
    return TestResult("stale_rows_dropped", ok, json.dumps(snapshot, ensure_ascii=False))


def runtime_surface_stale_classification_case() -> TestResult:
    workspace = make_workspace("gate-runtime-freshness-classify-")
    stale_at = body.to_iso(body.now_utc() - body.timedelta(minutes=30))
    append_jsonl(workspace / "brain" / "_state" / "runs" / "stale.jsonl", stale_structural_row(stale_at))
    snapshot, _ = body.collect_runtime_snapshot(
        workspace,
        guard_min_overlap=body.MIN_GUARD_OVERLAP,
        guard_max_drift=body.MAX_GUARD_DRIFT,
        guard_max_missing_critical=body.MAX_GUARD_MISSING_CRITICAL,
        limit=120,
    )
    integrity_snapshot = {"ok": True}
    signals = body.build_strong_signals(snapshot, integrity_snapshot, [])
    classification = body.classify_primary_fault(snapshot, integrity_snapshot, signals)
    ok = (
        str(classification.get("primaryFault") or "") == "runtime_surface_stale"
        and str(classification.get("faultDomain") or "") == "runtime"
        and str(classification.get("nextAction") or "") == body.GATE_RUNTIME_STALE_NEXT_ACTION
    )
    return TestResult("runtime_surface_stale_classification", ok, json.dumps(classification, ensure_ascii=False))


def plan_gate_snapshot_warns_case() -> TestResult:
    workspace = make_workspace("gate-runtime-freshness-plan-")
    stale_at = body.to_iso(body.now_utc() - body.timedelta(minutes=30))
    append_jsonl(workspace / "brain" / "_state" / "runs" / "stale.jsonl", stale_structural_row(stale_at))
    db_path = workspace / "brain" / "_state" / "brain.db"
    sqlite3.connect(db_path).close()
    constitution, _ = body.resolve_constitution({})
    result = body.plan_gate_snapshot(workspace, db_path, [], constitution)
    classification = (result.get("result") or {}).get("classification") if isinstance(result.get("result"), dict) else {}
    ok = (
        str(result.get("status") or "") == "WARN"
        and str((classification or {}).get("primaryFault") or "") == "runtime_surface_stale"
    )
    return TestResult("plan_gate_snapshot_warns", ok, json.dumps(result, ensure_ascii=False))


def main() -> int:
    tests = [
        stale_rows_dropped_case(),
        runtime_surface_stale_classification_case(),
        plan_gate_snapshot_warns_case(),
    ]
    passed = sum(1 for test in tests if test.ok)
    for test in tests:
        marker = "PASS" if test.ok else "FAIL"
        print(f"{marker} {test.name}: {test.detail}")
    print(f"PASS {passed}/{len(tests)}")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
