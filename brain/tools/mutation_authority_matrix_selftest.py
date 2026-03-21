#!/usr/bin/env python3
"""Mutation authority matrix regression selftest."""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

import body_v1_tick_once as body
import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def ensure_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(db_path), timeout=5) as conn:
        cur = conn.cursor()
        for sql in body.SQL_STATEMENTS:
            cur.execute(sql)
        conn.commit()


def make_plan(payload: dict) -> dict:
    return {
        "plan_id": "adopt_mutation",
        "kind": "adopt_mutation",
        "payload": payload,
    }


def run_case(workspace: Path, db_path: Path, payload: dict) -> dict:
    constitution, _ = body.resolve_constitution({})
    return body.plan_adopt_mutation(workspace, db_path, make_plan(payload), constitution)


def base_payload() -> dict:
    return {
        "evidenceRefs": ["evref-test-001"],
        "rollbackHandle": "rollback-test-001",
        "mutationPatch": {},
        "adoptionMode": "shadow",
    }


def main() -> int:
    failures: list[str] = []
    temp_root = Path(tempfile.mkdtemp(prefix="mutation-authority-matrix-"))
    workspace = temp_root / "workspace"
    db_path = workspace / "brain" / "_state" / "brain.db"
    ensure_db(db_path)

    payload = base_payload()
    deny_missing = run_case(workspace, db_path, payload)
    expect(str(deny_missing.get("status") or "") == "FAIL", "mutation must deny missing authority envelope", failures)

    payload = base_payload()
    payload["authorityEnvelope"] = {
        "surface": "main",
        "mode": "plan",
        "operatorAuthorized": True,
        "actor": "operator",
    }
    deny_wrong_mode = run_case(workspace, db_path, payload)
    deny_reason = str(((deny_wrong_mode.get("result") or {}).get("authorityDeniedReasons") or [""])[0])
    expect(str(deny_wrong_mode.get("status") or "") == "FAIL" and "mode_not_execute" in deny_reason, "mutation must deny wrong authority mode", failures)

    payload = base_payload()
    payload["authorityEnvelope"] = {
        "surface": "main",
        "mode": "execute",
        "operatorAuthorized": True,
        "actor": "operator",
    }
    allow_execute = run_case(workspace, db_path, payload)
    effective_mode = str(((allow_execute.get("result") or {}).get("effectiveMode")) or "")
    expect(str(allow_execute.get("status") or "") in {"PASS", "WARN"} and effective_mode == "execute", "mutation must allow only explicit execute authority", failures)

    with sqlite3.connect(str(db_path), timeout=5) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO mutation_queue(
                mutation_id, run_id, plan_id, created_at, status, risk_level, mutation_class,
                payload_json, evidence_ids_json, evidence_refs_json, rollback_handle, note, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "mutation-blocked-001",
                "run-001",
                "plan-001",
                me_anna_ctl.now_iso(),
                "pending_manual",
                "risky",
                "runtime_change",
                "{}",
                "[]",
                '["evref-test-001"]',
                "rollback-test-001",
                "Awaiting explicit manual decision.",
                me_anna_ctl.now_iso(),
            ),
        )
        conn.commit()

    conn = me_anna_ctl.connect_db(workspace)
    runtime = me_anna_ctl.default_runtime_state({})
    matrix = me_anna_ctl.build_critical_blocker_matrix(conn, workspace, runtime)
    mutation_entry = next((item for item in matrix if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("subsystem")) == "mutation_authority"), {})
    expect(bool(mutation_entry.get("blocking")), "critical blocker matrix should surface pending manual mutation authority as blocking", failures)
    expect(me_anna_ctl.coerce_text(mutation_entry.get("state")) == "pending_manual", "critical blocker matrix should report pending_manual mutation state", failures)
    expect(me_anna_ctl.coerce_text(mutation_entry.get("resolveCommand")), "critical blocker matrix should advertise an explicit mutation resolution command", failures)

    if failures:
        raise SystemExit("FAIL mutation_authority_matrix_selftest\n- " + "\n- ".join(failures))
    print("PASS mutation_authority_matrix_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
