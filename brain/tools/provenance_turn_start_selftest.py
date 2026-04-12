#!/usr/bin/env python3
"""Turn-start provenance regression selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import tempfile

import me_anna_ctl_core
from ordinary_turn_inner_consult_selftest import route_result_for_prompt, seed_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def call_with_payload(func, payload: dict, *, workspace: pathlib.Path):
    original = me_anna_ctl_core.parse_json_stdin
    me_anna_ctl_core.parse_json_stdin = lambda: payload
    try:
        return func(argparse.Namespace(workspace=str(workspace)))
    finally:
        me_anna_ctl_core.parse_json_stdin = original


def store_runtime(conn, runtime: dict) -> None:
    me_anna_ctl_core.save_runtime_state(conn, runtime)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="provenance-turn-start-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    conn = me_anna_ctl_core.connect_db(workspace)
    original_temporal_proposal = me_anna_ctl_core.run_openclaw_main_temporal_directive_proposal
    try:
        now_iso = me_anna_ctl_core.now_iso()
        session_key = "agent:main:telegram:direct:provenance-turn-start-selftest"
        store_runtime(conn, seed_runtime(now_iso, session_key))

        queue_detail_one = {
            "initiativeClass": "approval_request",
            "reasonClass": "approval_boundary_pending",
            "title": "Approval request: approved external source expansion",
            "summary": "approved external source expansion now needs operator approval.",
            "proposalKey": "approval-request:proposal-approved-external-source-expansion-1",
            "proposalInstanceId": "proposal-approved-external-source-expansion-1",
            "boundaryInstanceId": "boundary-approved-external-source-expansion-1",
            "sourceGapId": "approved-external-source-expansion",
            "approvalBoundary": "explicit_external_source_approval_required_before_non_local_world_sensing",
            "approvalStopAt": "Stop after approving a bounded source and recording observations; do not widen sensing authority beyond the approved scope.",
        }
        queue_detail_two = {
            **queue_detail_one,
            "proposalKey": "approval-request:proposal-approved-external-source-expansion-2",
            "proposalInstanceId": "proposal-approved-external-source-expansion-2",
            "boundaryInstanceId": "boundary-approved-external-source-expansion-2",
        }
        conn.execute(
            """
            INSERT INTO idle_deliberation_queue(
                queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id,
                significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id,
                operator_message_id, failover_after, bypassed_main, detail_json, evidence_json,
                canonical_subject_kind, canonical_subject_key, origin_class, visibility_class, origin_ref,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, '', '', 0.8, 0, ?, 'important', '', '', '', '', 0, ?, '[]', 'approval_request', ?, 'system', 'internal_only', '', ?, ?);
            """,
            (
                "queue-one",
                "reflection-one",
                "agent:main:telegram:direct:685428367",
                "operator_reciprocity",
                "Approval request: approved external source expansion",
                "approved external source expansion now needs operator approval.",
                "archived",
                json.dumps(queue_detail_one, ensure_ascii=True),
                "approval_request:approval-request:proposal-approved-external-source-expansion-1",
                "2026-04-04T02:13:56Z",
                "2026-04-04T08:26:54Z",
            ),
        )
        conn.execute(
            """
            INSERT INTO idle_deliberation_queue(
                queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id,
                significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id,
                operator_message_id, failover_after, bypassed_main, detail_json, evidence_json,
                canonical_subject_kind, canonical_subject_key, origin_class, visibility_class, origin_ref,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, '', '', 0.8, 0, ?, 'important', '', '', '', '', 0, ?, '[]', 'approval_request', ?, 'system', 'internal_only', '', ?, ?);
            """,
            (
                "queue-two",
                "reflection-two",
                "agent:main:telegram:direct:685428367",
                "operator_reciprocity",
                "Approval request: approved external source expansion",
                "approved external source expansion now needs operator approval.",
                "delivered",
                json.dumps(queue_detail_two, ensure_ascii=True),
                "approval_request:approval-request:proposal-approved-external-source-expansion-2",
                "2026-04-04T02:50:59Z",
                "2026-04-04T08:26:54Z",
            ),
        )
        conn.execute(
            """
            INSERT INTO operator_messages(
                message_id, queue_id, reflection_id, session_key, source_mode, severity, delivery_class, title, message,
                why_now, bounded_next_action, packet_id, scratch_path, main_review_id, backvoice_review_id, bypassed_main,
                channel, dedupe_key, status, evidence_json, deliver_after, origin_class, visibility_class, origin_ref,
                created_at, sent_at, context_json
            ) VALUES (?, ?, ?, ?, ?, 'important', ?, ?, ?, ?, ?, '', '', '', '', 0, 'telegram', ?, ?, '[]', '', 'system', 'internal_only', '', ?, ?, '{}');
            """,
            (
                "msg-one",
                "queue-one",
                "reflection-one",
                "agent:main:telegram:direct:685428367",
                "operator_reciprocity",
                "approval_request",
                "Approval request: approved external source expansion",
                "I want approval to populate a bounded approved external source set for approved external source expansion so I can ground non-local observations within that explicit scope.",
                "approved external source expansion is approval-gated and now needed because outward-awareness is landed but remains materially limited until an approved source set exists.",
                "Draft one unsent operator-facing approval request that names the bounded approved source scope and required observation recording.",
                "dedupe-one",
                "sent",
                "2026-04-04T02:13:56Z",
                "2026-04-04T02:28:23Z",
            ),
        )
        conn.execute(
            """
            INSERT INTO operator_messages(
                message_id, queue_id, reflection_id, session_key, source_mode, severity, delivery_class, title, message,
                why_now, bounded_next_action, packet_id, scratch_path, main_review_id, backvoice_review_id, bypassed_main,
                channel, dedupe_key, status, evidence_json, deliver_after, origin_class, visibility_class, origin_ref,
                created_at, sent_at, context_json
            ) VALUES (?, ?, ?, ?, ?, 'important', ?, ?, ?, ?, ?, '', '', '', '', 0, 'telegram', ?, ?, '[]', '', 'system', 'internal_only', '', ?, ?, '{}');
            """,
            (
                "msg-two",
                "queue-two",
                "reflection-two",
                "agent:main:telegram:direct:685428367",
                "operator_reciprocity",
                "approval_request",
                "Approval request: approved external source expansion",
                "I request approval for approved external source expansion so I can populate a bounded approved-source set for non-local grounding.",
                "Outward-awareness is landed, but approved-external-source-expansion must be explicitly authorized before non-local grounding can proceed usefully.",
                "Create one unsent operator-facing approval draft for approved-external-source-expansion and stop there.",
                "dedupe-two",
                "sent",
                "2026-04-04T02:50:59Z",
                "2026-04-04T03:13:00Z",
            ),
        )
        conn.commit()

        temporal_called = {"value": False}

        def fake_temporal_proposal(*_args, **_kwargs):
            temporal_called["value"] = True
            raise AssertionError("future-action proposal runner should be skipped for provenance/history prompts")

        me_anna_ctl_core.run_openclaw_main_temporal_directive_proposal = fake_temporal_proposal

        prompt = "The approval request from before about approved external source expansion, did it actually get sent?"
        result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "agentId": "main",
                "sessionKey": session_key,
                "routeDecision": route_result_for_prompt(prompt, "world_runtime"),
            },
            workspace=workspace,
        )
        turn_id = me_anna_ctl_core.coerce_text(result.get("turnId"))
        turn_state = call_with_payload(me_anna_ctl_core.cmd_turn_state, {"turnId": turn_id}, workspace=workspace)
        bundle = turn_state.get("turnState") if isinstance(turn_state.get("turnState"), dict) else {}

        expect(not temporal_called["value"], "turn-start provenance prompt should not call the temporal-directive proposal runner", failures)
        expect(not me_anna_ctl_core.coerce_text(result.get("controllerReplyOnly")), "turn-start provenance prompt should not emit a controller clarification notice", failures)
        expect("provenance" in me_anna_ctl_core.coerce_text(result.get("inlineReplyPrefix")).lower(), "turn-start provenance prompt should use a provenance inline prefix", failures)
        expect(str(((bundle.get("ordinaryTurnEvidenceRoute") or {}) if isinstance(bundle.get("ordinaryTurnEvidenceRoute"), dict) else {}).get("primaryEvidenceFamily") or "") == "historical_operator_message_provenance", "turn-start provenance prompt should keep historical evidence routing", failures)
        expect(str(((bundle.get("ordinaryTurnEvidencePack") or {}) if isinstance(bundle.get("ordinaryTurnEvidencePack"), dict) else {}).get("anchorResolutionClass") or "") == "recent_cross_session_fuzzy_anchor", "turn-start provenance prompt should resolve a recent cross-session anchor", failures)
        answer_binding = bundle.get("ordinaryTurnAnswerBinding") if isinstance(bundle.get("ordinaryTurnAnswerBinding"), dict) else {}
        expect(str(answer_binding.get("answerBindingMode") or "") == "historical_only", "turn-start provenance prompt should keep a historical-only answer binding", failures)
        expect(answer_binding.get("requiredAnswerSections") == ["Historical", "Boundary"], "turn-start provenance prompt should require Historical then Boundary sections", failures)
    finally:
        me_anna_ctl_core.run_openclaw_main_temporal_directive_proposal = original_temporal_proposal
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print("FAIL provenance_turn_start_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS provenance_turn_start_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
