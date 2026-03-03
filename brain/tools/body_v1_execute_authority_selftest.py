#!/usr/bin/env python3
"""Deterministic selftest for adopt_mutation execute-authority gate."""

from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import body_v1_tick_once as body


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def ensure_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(db_path), timeout=5) as conn:
        cur = conn.cursor()
        for sql in body.SQL_STATEMENTS:
            cur.execute(sql)


def make_plan(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "plan_id": "adopt_mutation",
        "kind": "adopt_mutation",
        "payload": payload,
    }


def run_case(workspace: Path, db_path: Path, payload: dict[str, Any]) -> dict[str, Any]:
    constitution, _ = body.resolve_constitution({})
    return body.plan_adopt_mutation(workspace, db_path, make_plan(payload), constitution)


def base_payload() -> dict[str, Any]:
    return {
        "evidenceRefs": ["evref-test-001"],
        "rollbackHandle": "rollback-test-001",
        "mutationPatch": {},
        "adoptionMode": "shadow",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Body v1 execute-authority selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    _ = parser.parse_args()

    results: list[TestResult] = []

    temp_root = Path(tempfile.mkdtemp(prefix="bodyv1-exec-authority-"))
    ws = temp_root / "workspace"
    db_path = ws / "brain" / "_state" / "brain.db"
    ensure_db(db_path)

    payload = base_payload()
    out = run_case(ws, db_path, payload)
    ok = str(out.get("status") or "") == "FAIL" and "execute authority gate" in str(out.get("summary") or "")
    results.append(TestResult("deny_missing_envelope", ok, f"status={out.get('status')} summary={out.get('summary')}"))

    payload = base_payload()
    payload["authorityEnvelope"] = {
        "surface": "main",
        "mode": "plan",
        "operatorAuthorized": True,
        "actor": "operator",
    }
    out = run_case(ws, db_path, payload)
    reason = str(((out.get("result") or {}).get("authorityDeniedReasons") or [""])[0])
    ok = str(out.get("status") or "") == "FAIL" and "mode_not_execute" in reason
    results.append(TestResult("deny_main_plan", ok, f"status={out.get('status')} reason={reason}"))

    payload = base_payload()
    payload["authorityEnvelope"] = {
        "surface": "internal_voice",
        "mode": "execute",
        "operatorAuthorized": True,
        "actor": "operator",
    }
    out = run_case(ws, db_path, payload)
    reasons = list((out.get("result") or {}).get("authorityDeniedReasons") or [])
    ok = str(out.get("status") or "") == "FAIL" and any("surface_not_main" in str(item) for item in reasons)
    results.append(TestResult("deny_internal_execute", ok, f"status={out.get('status')} reasons={reasons}"))

    payload = base_payload()
    payload["authorityEnvelope"] = {
        "surface": "main",
        "mode": "execute",
        "operatorAuthorized": True,
        "actor": "operator",
    }
    out = run_case(ws, db_path, payload)
    status = str(out.get("status") or "")
    result_payload = out.get("result") or {}
    effective_mode = str(result_payload.get("effectiveMode") or "")
    queue_status = str(result_payload.get("mutationQueueStatus") or "")
    mode_indicator = result_payload.get("modeIndicator") if isinstance(result_payload, dict) else {}
    next_mode = str((mode_indicator or {}).get("nextMode") or "")
    auto_return = bool((mode_indicator or {}).get("autoReturnToPlan"))
    auto_return_applied = bool((mode_indicator or {}).get("autoReturnApplied"))
    ok = (
        status in {"PASS", "WARN"}
        and effective_mode == "execute"
        and queue_status in {"approved_safe", "pending_manual"}
        and next_mode == "plan"
        and auto_return
        and auto_return_applied
    )
    results.append(
        TestResult(
            "allow_main_execute_operator",
            ok,
            f"status={status} effectiveMode={effective_mode} queue={queue_status} nextMode={next_mode} autoReturn={auto_return} applied={auto_return_applied}",
        )
    )

    audit_path = ws / "brain" / "_state" / "body" / "mutation-authority-audit.jsonl"
    audit_rows: list[dict[str, Any]] = []
    if audit_path.exists():
        for line in audit_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                audit_rows.append(row)
    ok = len(audit_rows) >= 4 and any(bool(row.get("allowed")) for row in audit_rows) and any(
        not bool(row.get("allowed")) for row in audit_rows
    )
    results.append(TestResult("audit_rows_written", ok, f"rows={len(audit_rows)} path={audit_path}"))

    passed = sum(1 for item in results if item.ok)
    total = len(results)
    status = "PASS" if passed == total else "FAIL"

    payload_out = {
        "status": status,
        "passed": passed,
        "total": total,
        "tempWorkspace": str(ws),
        "tests": [{"name": item.name, "ok": item.ok, "detail": item.detail} for item in results],
    }
    print(json.dumps(payload_out, ensure_ascii=True, indent=2))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
