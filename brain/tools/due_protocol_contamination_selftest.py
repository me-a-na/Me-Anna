#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile
import json

import me_anna_due_protocol_contamination as contamination
import me_anna_ctl_core
import me_anna_ctl_internal_self_introspection as self_introspection
import me_anna_visible_transcript_ledger as ledger


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="due-protocol-contam-"))
    try:
        good_operator = ledger.record_operator_frame(
            workspace,
            turn_id="turn-operator",
            session_key="session-1",
            text="Ok. Message me in 2 minutes and tell me how you feel",
            channel="telegram",
            message_id="op-1",
        )
        leaked_due = ledger.record_visible_frame(
            workspace,
            {
                "turnId": "turn-due",
                "sessionKey": "session-1",
                "speaker": "operator",
                "text": (
                    "Due-time execution context:\n"
                    "The time anchor for this stored operator request is already satisfied. Do not schedule, store, or acknowledge another reminder.\n\n"
                    "Answer subject:\nOk. Message me in 2 minutes and tell me how you feel"
                ),
                "channel": "telegram",
                "messageId": "dpt-leaked",
                "answerFrameKind": "operator_message",
            },
        )
        state_path = workspace / "brain" / "_state" / "lifecycle" / "decision-continuity-state.json"
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(
            '{"summary":"Due-time execution context: leaked current state",'
            '"items":["safe","Due-time execution context: leaked nested state",'
            '"[deferred_due_task_protocol_envelope_quarantined source=unit-test]"]}\n',
            encoding="utf-8",
        )
        trace_state_path = workspace / "brain" / "_state" / "lifecycle" / "turn-experience-trace-state.json"
        trace_state_path.write_text(
            '{"latestTrace":{"visibleAnswer":"Due-time execution context: leaked trace state"}}\n',
            encoding="utf-8",
        )
        canonical_inventory_path = workspace / "brain" / "_state" / "lifecycle" / "canonical-self-inventory.json"
        canonical_inventory_path.write_text(
            '{"styleAndPosture":{"foregroundFocusSummary":"Due-time execution context: leaked inventory state"}}\n',
            encoding="utf-8",
        )
        frontier_path = workspace / "brain" / "nodes" / "me-anna" / "memory" / "episodic" / "live-continuity-frontier.md"
        frontier_path.parent.mkdir(parents=True, exist_ok=True)
        frontier_path.write_text(
            "## What matters now\n"
            "- Due-time execution context: leaked markdown state -> stale action\n"
            "- keep this line\n",
            encoding="utf-8",
        )
        append_only_path = workspace / "brain" / "_state" / "lifecycle" / "decision-continuity-events.jsonl"
        append_only_path.write_text('{"prompt":"Due-time execution context: historical evidence"}\n', encoding="utf-8")
        result = contamination.apply_quarantine(workspace)
        frame_state = ledger.load_state(workspace)
        deck = ledger.visible_transcript_deck(workspace, session_key="session-1", limit=8)
        anchor = deck.get("deicticAnchor") if isinstance(deck.get("deicticAnchor"), dict) else {}
        latest_operator = frame_state.get("latestOperatorFrame") if isinstance(frame_state.get("latestOperatorFrame"), dict) else {}
        expect(
            int(result.get("currentStateBeforeMatchCount") or 0) >= 3,
            f"current state contamination should be counted before apply: {result}",
            failures,
        )
        expect(result.get("currentStateMatchCount") == 0, f"current state contamination should be removed after apply: {result}", failures)
        expect(
            int(result.get("appendOnlyMatchCount") or 0) >= 1,
            f"append-only contamination should remain historical evidence: {result}",
            failures,
        )
        current_quarantine = result.get("currentStateQuarantine") if isinstance(result.get("currentStateQuarantine"), dict) else {}
        expect(current_quarantine.get("replacementCount") == 6, f"current state replacement count should be exact: {result}", failures)
        expect(
            ((result.get("visibleTranscriptQuarantine") or {}) if isinstance(result.get("visibleTranscriptQuarantine"), dict) else {}).get("quarantinedCount") == 1,
            f"visible transcript quarantine should retract one frame: {result}",
            failures,
        )
        expect(leaked_due.get("frameId") in anchor.get("retractedFrameIds", []), "due protocol frame should be retracted", failures)
        expect(latest_operator.get("frameId") == good_operator.get("frameId"), "latest operator frame should skip quarantined due protocol artifact", failures)
        expect(contamination.PROTOCOL_MARKER not in state_path.read_text(encoding="utf-8"), "json current state should be scrubbed", failures)
        expect(contamination.QUARANTINE_PLACEHOLDER_PREFIX not in state_path.read_text(encoding="utf-8"), "json current-state quarantine placeholders should be scrubbed", failures)
        expect(contamination.PROTOCOL_MARKER not in trace_state_path.read_text(encoding="utf-8"), "trace current state should be scrubbed", failures)
        expect(contamination.PROTOCOL_MARKER not in canonical_inventory_path.read_text(encoding="utf-8"), "canonical self inventory current state should be scrubbed", failures)
        expect(contamination.PROTOCOL_MARKER not in frontier_path.read_text(encoding="utf-8"), "markdown current state should be scrubbed", failures)
        expect(contamination.PROTOCOL_MARKER in append_only_path.read_text(encoding="utf-8"), "append-only logs should not be rewritten", failures)
        invalidation = result.get("appendOnlyInvalidation") if isinstance(result.get("appendOnlyInvalidation"), dict) else {}
        expect(invalidation.get("status") == "recorded", f"append-only invalidation should be recorded: {result}", failures)
        expect(invalidation.get("blockedFromLearningUse") is True, f"append-only residue should be blocked from learning use: {result}", failures)
        expect(
            int(invalidation.get("invalidatedAppendOnlyMatchCount") or 0) >= 1,
            f"append-only invalidation count should be present: {result}",
            failures,
        )
        expect((workspace / contamination.REPORT_REL).exists(), "quarantine report should be persisted", failures)

        frontier_content = me_anna_ctl_core.build_continuity_memory_content(
            continuity_packet={
                "packetId": "cp-due-residue",
                "rollingDelta": {"summary": "Due-time execution context: leaked packet delta"},
                "exactTail": [{"at": "now", "lane": "main", "event": "Due-time execution context: leaked tail"}],
            },
            snapshot={"summary": "safe recovery snapshot"},
            commitments=[
                {
                    "status": "open",
                    "title": "Due-time execution context: leaked commitment",
                    "nextAction": "reply with the bounded outbound action status",
                    "originKind": "turn_end",
                    "ownerRole": "main",
                },
                {"status": "open", "title": "safe commitment", "nextAction": "safe next action"},
            ],
            next_action="Due-time execution context: leaked next action",
            body_event_summary="Due-time execution context: leaked body summary",
            backvoice_summary="safe backvoice summary",
            main_summary="Due-time execution context: leaked main summary",
            subjective_state={
                "summary": "Due-time execution context: leaked subjective summary",
                "reentryState": {"summary": "Due-time execution context: leaked reentry"},
                "mainPerspective": {"summary": "Due-time execution context: leaked main perspective"},
                "backvoicePerspective": {"summary": "safe backvoice perspective"},
            },
            active_conversation_summary="Due-time execution context: leaked conversation",
            conversation_anchors={"expectedNextReplySummary": "Due-time execution context: leaked expected next"},
            source_refs=["safe-source"],
        )
        expect(contamination.PROTOCOL_MARKER not in frontier_content, "live continuity frontier materialization should not render due protocol residue", failures)
        expect("safe commitment -> safe next action" in frontier_content, "safe commitments should remain in frontier materialization", failures)

        normalized_continuity = me_anna_ctl_core.normalize_continuity_state(
            {
                "available": True,
                "fresh": True,
                "exactTail": [
                    {"at": "now", "lane": "main", "event": "Due-time execution context: leaked exact tail"},
                    {"at": "now", "lane": "main", "event": "[deferred_due_task_protocol_envelope_quarantined source=unit-test]"},
                    {"at": "now", "lane": "main", "event": "[deferred_due_task_protocol_envelope_omitted source=unit-test]"},
                    {"at": "now", "lane": "recovery", "event": "turn-end verified: safe event"},
                ],
                "deltaSummary": "Due-time execution context: leaked delta",
            }
        )
        normalized_continuity_text = json.dumps(normalized_continuity, ensure_ascii=True, sort_keys=True)
        expect(contamination.PROTOCOL_MARKER not in normalized_continuity_text, "continuity-state normalization should strip due protocol residue", failures)
        expect("deferred_due_task_protocol_envelope_quarantined" not in normalized_continuity_text, "continuity-state normalization should strip due protocol placeholders", failures)
        expect("deferred_due_task_protocol_envelope_omitted" not in normalized_continuity_text, "continuity-state normalization should strip due protocol omission placeholders", failures)
        expect("turn-end verified: safe event" in normalized_continuity_text, "continuity-state normalization should keep safe exact-tail events", failures)

        continuity_view = me_anna_ctl_core.build_continuity_runtime_view(
            {
                "packetId": "packet-due-residue",
                "sessionKey": "session-1",
                "sourceLane": "main",
                "exactTail": [
                    {"at": "now", "lane": "main", "event": "Due-time execution context: leaked runtime tail"},
                    {"at": "now", "lane": "main", "event": "[deferred_due_task_protocol_envelope_quarantined source=unit-test]"},
                    {"at": "now", "lane": "main", "event": "[deferred_due_task_protocol_envelope_omitted source=unit-test]"},
                    {"at": "now", "lane": "recovery", "event": "turn-end verified: safe runtime event"},
                ],
                "rollingDelta": {"summary": "Due-time execution context: leaked runtime delta"},
                "freshness": {"fresh": True, "ageMinutes": 0, "ttlMinutes": 240, "expired": False},
            },
            False,
            "fresh continuity packet",
            "session-1",
            "preferred_session",
        )
        continuity_view_text = json.dumps(continuity_view, ensure_ascii=True, sort_keys=True)
        expect(contamination.PROTOCOL_MARKER not in continuity_view_text, "continuity runtime view should strip due protocol residue", failures)
        expect("deferred_due_task_protocol_envelope_quarantined" not in continuity_view_text, "continuity runtime view should strip due protocol placeholders", failures)
        expect("deferred_due_task_protocol_envelope_omitted" not in continuity_view_text, "continuity runtime view should strip due protocol omission placeholders", failures)
        expect("turn-end verified: safe runtime event" in continuity_view_text, "continuity runtime view should keep safe exact-tail events", failures)

        compact_map = self_introspection.build_compact_self_map(
            {
                "canonicalSelfInventory": {
                    "inventoryId": "canonical_self_inventory_test",
                    "outwardName": "ME-ANNA",
                    "canonicalSelfHandle": "a-na",
                    "missionSummary": "Preserve and carry forward consciousness.",
                },
                "currentOperatorContextInventory": {
                    "contextInventoryId": "current_operator_context_inventory_test",
                    "operatorRelationship": {"currentSummary": "safe operator relationship"},
                },
                "activeSelfWorkspace": {
                    "activeFrontierSummary": (
                        "Foreground focus: Due-time execution context: "
                        "The time anchor for this stored operator request is already satisfied."
                    ),
                    "summary": "safe active self summary",
                },
            },
            workspace=workspace,
        )
        compact_text = json.dumps(compact_map, ensure_ascii=True, sort_keys=True)
        expect(contamination.PROTOCOL_MARKER not in compact_text, "compact self map should not render due protocol residue", failures)
        expect(
            "[deferred_due_task_protocol_envelope_quarantined source=activeSelfWorkspace.activeFrontierSummary]"
            in compact_text,
            "compact self map should retain a provenance placeholder for quarantined due protocol residue",
            failures,
        )
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL due_protocol_contamination_selftest\n- " + "\n- ".join(failures))
    print("PASS due_protocol_contamination_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
