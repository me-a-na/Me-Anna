#!/usr/bin/env python3
"""PF-3 procedural replay/consolidation selftest."""

from __future__ import annotations

import json
import pathlib
import shutil
import sqlite3
import tempfile

import me_anna_ctl_core
import me_anna_due_tasks
import me_anna_outbound_actions
import me_anna_procedural_replay_consolidation
import me_anna_procedural_schema_registry


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="pf3-procedural-replay-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    try:
        registry_state = me_anna_procedural_schema_registry.refresh_registry_state(
            workspace,
            action_kinds=["long_silence_checkin", "timed_commitment", "bounded_followup"],
            due_task_classes=["deferred_live_turn_due_task", "directive_state_write_due_task"],
            consult_registry={
                "topLevelClasses": [
                    {"classKey": "self_identity", "summary": "Identity consult."},
                    {"classKey": "operator_relationship", "summary": "Relationship consult."},
                ]
            },
        )

        sent_action = me_anna_outbound_actions.normalize_action_record(
            {
                "actionId": "oa-pf3-sent",
                "actionKind": "timed_commitment",
                "state": "sent",
                "summary": "Visible timed commitment was sent.",
                "proofPath": "brain/_state/lifecycle/outbound-action-proofs/oa-pf3-sent.json",
                "createdAt": "2026-03-30T10:00:00Z",
                "updatedAt": "2026-03-30T10:05:00Z",
                "originClass": "operator",
                "visibilityClass": "operator_visible",
            }
        )
        hidden_action = me_anna_outbound_actions.normalize_action_record(
            {
                "actionId": "oa-pf3-hidden",
                "actionKind": "timed_commitment",
                "state": "sent",
                "summary": "Hidden synthetic timed commitment should stay invisible.",
                "createdAt": "2026-03-30T10:06:00Z",
                "updatedAt": "2026-03-30T10:07:00Z",
                "originClass": "synthetic_acceptance",
                "visibilityClass": "hidden_synthetic",
                "originRef": "pf3_hidden_outbound",
            }
        )
        me_anna_outbound_actions.write_state(
            workspace,
            me_anna_outbound_actions.state_for_actions([sent_action, hidden_action], include_synthetic=True),
        )

        completed_due_task = me_anna_due_tasks.normalize_due_task_entry(
            {
                "packetId": "ddt-pf3-complete",
                "taskClass": "deferred_live_turn_due_task",
                "state": "completed",
                "summary": "Visible due task completed.",
                "createdAt": "2026-03-30T10:08:00Z",
                "updatedAt": "2026-03-30T10:10:00Z",
                "originClass": "operator",
                "visibilityClass": "operator_visible",
            }
        )
        me_anna_due_tasks.write_due_task_state(
            workspace,
            {
                "entries": [completed_due_task],
            },
        )

        visible_turn_state = {
            "kind": "me_anna_turn_state_v1",
            "available": True,
            "turnId": "turn-pf3-visible",
            "status": "PASS",
            "verificationState": "verified",
            "reason": "Visible turn completed on the obvious timed outbound fast path.",
            "fastpathUsed": True,
            "fastpathClass": "obvious_timed_outbound",
            "proceduralSchemaId": me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound"),
            "proceduralExecutionAllowlist": {"allowed": True, "reasonClass": "allowlisted"},
            "plan": {
                "createdAt": "2026-03-30T10:11:00Z",
                "updatedAt": "2026-03-30T10:12:00Z",
                "planSummary": "Visible obvious timed outbound turn.",
                "originClass": "operator",
                "visibilityClass": "operator_visible",
            },
        }
        hidden_turn_state = {
            "kind": "me_anna_turn_state_v1",
            "available": True,
            "turnId": "turn-pf3-hidden",
            "status": "PASS",
            "verificationState": "verified",
            "reason": "Hidden synthetic turn should stay invisible.",
            "fastpathUsed": True,
            "fastpathClass": "obvious_timed_outbound",
            "proceduralSchemaId": me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound"),
            "proceduralExecutionAllowlist": {"allowed": True, "reasonClass": "allowlisted"},
            "plan": {
                "createdAt": "2026-03-30T10:13:00Z",
                "updatedAt": "2026-03-30T10:14:00Z",
                "planSummary": "Hidden obvious timed outbound turn.",
                "originClass": "synthetic_acceptance",
                "visibilityClass": "hidden_synthetic",
                "originRef": "pf3_hidden_turn",
            },
        }
        write_json(workspace / me_anna_procedural_replay_consolidation.TURN_STATE_DIR_REL / "turn-pf3-visible.json", visible_turn_state)
        write_json(workspace / me_anna_procedural_replay_consolidation.TURN_STATE_DIR_REL / "turn-pf3-hidden.json", hidden_turn_state)

        refreshed = me_anna_procedural_replay_consolidation.refresh_state(workspace, registry_state=registry_state)
        expect(int(refreshed.get("schemaCount") or 0) == int(registry_state.get("schemaCount") or 0), "PF-3 should create one replay slice per PF-0 schema entry", failures)
        expect(int(refreshed.get("candidateSliceCount") or 0) >= 3, "PF-3 should mark visible sent/completed/allowlisted schemas as replay candidates", failures)

        slices = refreshed.get("slices") if isinstance(refreshed.get("slices"), list) else []
        obvious_timed_outbound = next((item for item in slices if str(item.get("schemaId") or "") == me_anna_procedural_schema_registry.fastpath_case_schema_id("obvious_timed_outbound")), {})
        timed_commitment = next((item for item in slices if str(item.get("schemaId") or "") == me_anna_procedural_schema_registry.action_kind_schema_id("timed_commitment")), {})
        deferred_live_turn_due_task = next((item for item in slices if str(item.get("schemaId") or "") == me_anna_procedural_schema_registry.due_task_class_schema_id("deferred_live_turn_due_task")), {})

        expect(int(obvious_timed_outbound.get("observationCount") or 0) == 1, "PF-3 should ignore hidden synthetic turn-state observations by default", failures)
        expect(int(obvious_timed_outbound.get("allowlistedObservationCount") or 0) == 1, "PF-3 should count visible allowlisted turn-state observations", failures)
        expect(str(obvious_timed_outbound.get("readinessClass") or "") == "replay_candidate", "PF-3 should classify visible allowlisted obvious timed outbound as replay_candidate", failures)

        expect(int(timed_commitment.get("successfulObservationCount") or 0) == 1, "PF-3 should count visible sent timed commitments as successful observations", failures)
        expect(str(timed_commitment.get("readinessClass") or "") == "replay_candidate", "PF-3 should classify visible sent timed commitments as replay_candidate", failures)

        expect(int(deferred_live_turn_due_task.get("successfulObservationCount") or 0) == 1, "PF-3 should count visible completed live-turn due tasks as successful observations", failures)
        expect(str(deferred_live_turn_due_task.get("readinessClass") or "") == "replay_candidate", "PF-3 should classify visible completed live-turn due tasks as replay_candidate", failures)

        runtime = me_anna_ctl_core.apply_procedural_replay_consolidation_runtime_state(
            me_anna_ctl_core.default_runtime_state(),
            refreshed,
        )
        expect(bool(str(runtime.get("proceduralReplayConsolidationSummary") or "")), "runtime should expose PF-3 replay/consolidation summary", failures)

        refresh_result = me_anna_ctl_core.cmd_procedural_replay_consolidation_refresh(
            type("Args", (), {"workspace": str(workspace)})()
        )
        expect(bool(str(refresh_result.get("proceduralReplayConsolidationSummary") or "")), "PF-3 refresh command should expose replay/consolidation summary", failures)

        review_result = me_anna_ctl_core.cmd_procedural_replay_consolidation_review(
            type("Args", (), {"workspace": str(workspace)})()
        )
        expect(bool(str(review_result.get("proceduralReplayConsolidationSummary") or "")), "PF-3 review command should expose replay/consolidation summary", failures)
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: procedural_replay_consolidation_pf3_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
