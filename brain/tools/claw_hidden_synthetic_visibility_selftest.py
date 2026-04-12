#!/usr/bin/env python3
"""Regression test for claw-wrapper hidden synthetic turn visibility."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import tempfile

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def plan_payload(turn_id: str, prompt_preview: str, updated_at: str) -> dict:
    return {
        "turnId": turn_id,
        "sessionKey": "agent:main:telegram:direct:685428367",
        "agentId": "main",
        "turnMode": "interactive_execute",
        "authorityClass": "safe_prepare",
        "verificationState": "verified",
        "promptHash": me_anna_ctl.text_hash(prompt_preview),
        "promptPreview": prompt_preview,
        "planSummary": prompt_preview,
        "nextAction": "answer the user directly",
        "recoveryMode": False,
        "createdAt": updated_at,
        "updatedAt": updated_at,
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
    }


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="claw-hidden-synthetic-"))
    artifact_dir = workspace / "brain" / "_state" / "lifecycle" / "turn-state"
    artifact_dir.mkdir(parents=True, exist_ok=True)

    conn = me_anna_ctl.connect_db(workspace)
    try:
        visible_plan = plan_payload(
            "visible-turn",
            "How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?",
            "2026-04-02T10:30:00Z",
        )
        claw_plan = plan_payload(
            "claw-turn-upsert",
            "[Thu 2026-04-02 13:46 GMT+3] [CLAW wrapper hidden synthetic main]",
            "2026-04-02T10:46:00Z",
        )
        compare_plan = plan_payload(
            "claw-turn-compare-upsert",
            "[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only.",
            "2026-04-02T10:45:00Z",
        )
        me_anna_ctl.upsert_turn_plan(conn, visible_plan)
        me_anna_ctl.upsert_turn_plan(conn, claw_plan)
        me_anna_ctl.upsert_turn_plan(conn, compare_plan)

        row = conn.execute(
            "SELECT origin_class, visibility_class FROM turn_plans WHERE turn_id = ?",
            ("claw-turn-upsert",),
        ).fetchone()
        expect(bool(row), "upserted claw turn should exist", failures)
        expect(str(row["visibility_class"]) == "hidden_synthetic", "upserted claw turn should be forced hidden_synthetic", failures)
        compare_row = conn.execute(
            "SELECT origin_class, visibility_class FROM turn_plans WHERE turn_id = ?",
            ("claw-turn-compare-upsert",),
        ).fetchone()
        expect(bool(compare_row), "upserted claw compare turn should exist", failures)
        expect(str(compare_row["visibility_class"]) == "hidden_synthetic", "upserted claw compare turn should be forced hidden_synthetic", failures)

        latest = me_anna_ctl.latest_visible_turn_plan(conn, "agent:main:telegram:direct:685428367")
        expect(bool(latest), "latest visible turn should exist after synthetic filtering", failures)
        expect(str(latest["turn_id"]) == "visible-turn", "latest visible turn should skip the hidden claw prompt", failures)
    finally:
        conn.close()

    bad_db = workspace / me_anna_ctl.DB_REL
    conn_bad = sqlite3.connect(str(bad_db))
    try:
        conn_bad.execute(
            """
            INSERT INTO turn_plans(
              turn_id, session_key, agent_id, turn_mode, authority_class, verification_state,
              prompt_hash, prompt_preview, plan_summary, next_action, recovery_mode,
              origin_class, visibility_class, origin_ref, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "claw-turn-backfill",
                "agent:main:telegram:direct:685428367",
                "main",
                "interactive_execute",
                "safe_prepare",
                "verified",
                me_anna_ctl.text_hash("[Thu 2026-04-02 13:40 GMT+3] [CLAW wrapper hidden synthetic main]"),
                "[Thu 2026-04-02 13:40 GMT+3] [CLAW wrapper hidden synthetic main]",
                "[Thu 2026-04-02 13:40 GMT+3] [CLAW wrapper hidden synthetic main]",
                "answer the user directly",
                0,
                "operator",
                "operator_visible",
                "",
                "2026-04-02T10:40:00Z",
                "2026-04-02T10:40:00Z",
            ),
        )
        conn_bad.execute(
            """
            INSERT INTO turn_plans(
              turn_id, session_key, agent_id, turn_mode, authority_class, verification_state,
              prompt_hash, prompt_preview, plan_summary, next_action, recovery_mode,
              origin_class, visibility_class, origin_ref, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "claw-turn-backfill-compare",
                "agent:main:telegram:direct:685428367",
                "main",
                "interactive_execute",
                "safe_prepare",
                "verified",
                me_anna_ctl.text_hash("[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only."),
                "[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only.",
                "[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only.",
                "answer the user directly",
                0,
                "operator",
                "operator_visible",
                "",
                "2026-04-02T10:45:00Z",
                "2026-04-02T10:45:00Z",
            ),
        )
        conn_bad.commit()
    finally:
        conn_bad.close()

    stale_artifact = {
        "kind": "me_anna_turn_state_v1",
        "available": True,
        "turnId": "claw-turn-backfill-compare",
        "reason": "[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only.",
        "plan": {
            "turnId": "claw-turn-backfill-compare",
            "promptPreview": "[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only.",
            "planSummary": "[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only.",
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": "",
        },
        "mainRequestAttribution": {
            "baggage": "request_id=req-test,turn_id=claw-turn-backfill-compare,origin_class=operator,visibility_class=operator_visible",
            "baggageItems": {
                "origin_class": "operator",
                "visibility_class": "operator_visible",
            },
        },
    }
    artifact_path = artifact_dir / "claw-turn-backfill-compare.json"
    artifact_path.write_text(json.dumps(stale_artifact, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    conn_reopen = me_anna_ctl.connect_db(workspace)
    try:
        backfilled = conn_reopen.execute(
            "SELECT origin_class, visibility_class FROM turn_plans WHERE turn_id = ?",
            ("claw-turn-backfill",),
        ).fetchone()
        expect(bool(backfilled), "backfilled claw turn should exist", failures)
        expect(str(backfilled["visibility_class"]) == "hidden_synthetic", "connect_db backfill should hide leaked claw rows", failures)
        backfilled_compare = conn_reopen.execute(
            "SELECT origin_class, visibility_class FROM turn_plans WHERE turn_id = ?",
            ("claw-turn-backfill-compare",),
        ).fetchone()
        expect(bool(backfilled_compare), "backfilled claw compare turn should exist", failures)
        expect(str(backfilled_compare["visibility_class"]) == "hidden_synthetic", "connect_db backfill should hide leaked claw compare rows", failures)

        artifact_payload = json.loads(artifact_path.read_text(encoding="utf-8"))
        plan = artifact_payload.get("plan") if isinstance(artifact_payload.get("plan"), dict) else {}
        attribution = artifact_payload.get("mainRequestAttribution") if isinstance(artifact_payload.get("mainRequestAttribution"), dict) else {}
        baggage_items = attribution.get("baggageItems") if isinstance(attribution.get("baggageItems"), dict) else {}
        expect(str(plan.get("originClass") or "") == "synthetic_probe", "artifact scrub should rewrite plan originClass", failures)
        expect(str(plan.get("visibilityClass") or "") == "hidden_synthetic", "artifact scrub should rewrite plan visibilityClass", failures)
        expect("origin_class=synthetic_probe" in str(attribution.get("baggage") or ""), "artifact scrub should rewrite attribution baggage origin_class", failures)
        expect("visibility_class=hidden_synthetic" in str(attribution.get("baggage") or ""), "artifact scrub should rewrite attribution baggage visibility_class", failures)
        expect(str(baggage_items.get("origin_class") or "") == "synthetic_probe", "artifact scrub should rewrite baggageItems origin_class", failures)
        expect(str(baggage_items.get("visibility_class") or "") == "hidden_synthetic", "artifact scrub should rewrite baggageItems visibility_class", failures)

        latest = me_anna_ctl.latest_visible_turn_plan(conn_reopen, "agent:main:telegram:direct:685428367")
        expect(bool(latest), "latest visible turn should remain available after backfill", failures)
        expect(str(latest["turn_id"]) == "visible-turn", "backfilled claw row should not become latest visible turn", failures)
    finally:
        conn_reopen.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: claw hidden synthetic visibility selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
