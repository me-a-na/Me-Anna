#!/usr/bin/env python3
"""Controller-side provenance answer binding regression selftest."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core
from evidence_provenance_router_selftest import expect


TRANSCRIPT_PROMPT = """Me-Anna, [04.04.2026 05:28]
I want approval to populate a bounded approved external source set for approved external source expansion so I can ground non-local observations within that explicit scope.

Me-Anna, [04.04.2026 06:13]
I request approval for approved external source expansion so I can populate a bounded approved-source set for non-local grounding.

So this two are automatic messages or you saw opportunities?"""


def seed_workspace(workspace: pathlib.Path):
    conn = me_anna_ctl_core.connect_db(workspace)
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
            me_anna_ctl_core.json.dumps(queue_detail_one, ensure_ascii=True),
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
            me_anna_ctl_core.json.dumps(queue_detail_two, ensure_ascii=True),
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
    return conn


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="provenance-answer-binding-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    conn = seed_workspace(workspace)
    try:
        exact_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            TRANSCRIPT_PROMPT,
            semantic_family="consequence_boundary",
            session_key="agent:main:telegram:direct:685428367",
            runtime={},
        )
        exact_binding = me_anna_ctl_core.build_ordinary_turn_answer_binding(exact_pack)
        expect(str(exact_binding.get("answerBindingClass") or "") == "provenance_answer_binding", "quoted historical prompt should create a provenance answer binding", failures)
        expect(str(exact_binding.get("answerBindingMode") or "") == "historical_only", "quoted historical prompt should bind historical_only mode", failures)
        expect(exact_binding.get("requiredAnswerSections") == ["Historical", "Boundary"], "quoted historical prompt should require Historical then Boundary sections", failures)
        bound_historical = exact_binding.get("boundHistoricalFacts") if isinstance(exact_binding.get("boundHistoricalFacts"), list) else []
        first_message = next((item for item in bound_historical if isinstance(item, dict) and str(item.get("factType") or "") == "operator_message"), {})
        expect(str(first_message.get("sourceMode") or "") == "operator_reciprocity", "first bound message should retain source_mode", failures)
        expect(str(first_message.get("deliveryClass") or "") == "approval_request", "first bound message should retain delivery_class", failures)
        expect(bool(str(first_message.get("queueId") or "")), "first bound message should expose queue_id", failures)
        expect(bool(str(first_message.get("sentAt") or "")), "first bound message should expose sent_at", failures)

        mixed_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            TRANSCRIPT_PROMPT + "\nAre there any outbound actions now?",
            semantic_family="world_runtime",
            session_key="agent:main:telegram:direct:685428367",
            runtime={"outboundActionSummary": "No currently listed outbound action is active.", "ordinaryTurnGroundingSummary": ""},
        )
        mixed_binding = me_anna_ctl_core.build_ordinary_turn_answer_binding(mixed_pack)
        expect(str(mixed_binding.get("answerBindingMode") or "") == "historical_plus_current_split", "mixed prompt should bind historical_plus_current_split mode", failures)
        expect(mixed_binding.get("requiredAnswerSections") == ["Historical", "Current", "Boundary"], "mixed prompt should require Historical, Current, Boundary sections", failures)
        current_facts = mixed_binding.get("boundCurrentFacts") if isinstance(mixed_binding.get("boundCurrentFacts"), list) else []
        expect(bool(current_facts), "mixed binding should expose current runtime facts", failures)

        ambiguous_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            "That thing from before, what was it?",
            semantic_family="world_runtime",
            session_key="agent:main:telegram:direct:685428367",
            runtime={},
        )
        ambiguous_binding = me_anna_ctl_core.build_ordinary_turn_answer_binding(ambiguous_pack)
        expect(str(ambiguous_binding.get("answerBindingMode") or "") == "ambiguous_history_reference", "ambiguous fuzzy prompt should bind ambiguity-first mode", failures)
        expect(ambiguous_binding.get("requiredAnswerSections") == ["Ambiguity"], "ambiguous fuzzy prompt should require only Ambiguity", failures)

        runtime_lines = me_anna_ctl_core.render_ordinary_turn_answer_binding_context_lines({"ordinaryTurnAnswerBinding": mixed_binding})
        joined_runtime_lines = "\n".join(runtime_lines)
        expect("Required answer sections: Historical / Current / Boundary" in joined_runtime_lines, "binding context should expose required sections in order", failures)
        expect("source_mode=operator_reciprocity" in joined_runtime_lines, "binding context should surface source_mode token", failures)
        expect("delivery_class=approval_request" in joined_runtime_lines, "binding context should surface delivery_class token", failures)
        expect("outbound_action_summary=No currently listed outbound action is active." in joined_runtime_lines, "binding context should surface current runtime token", failures)

        runtime_surface = {
            "ordinaryTurnAnswerBinding": mixed_binding,
            "ordinaryTurnAnswerBindingSummary": mixed_binding.get("summary"),
            "ordinaryTurnBoundHistoricalFacts": mixed_binding.get("boundHistoricalFacts"),
            "ordinaryTurnBoundCurrentFacts": mixed_binding.get("boundCurrentFacts"),
            "ordinaryTurnAmbiguityPolicy": mixed_binding.get("ambiguityPolicy"),
            "ordinaryTurnEvidencePack": mixed_pack,
            "ordinaryTurnEvidenceRoute": mixed_pack.get("route"),
            "ordinaryTurnEvidenceSummary": mixed_pack.get("summary"),
        }
        turn_bundle = me_anna_ctl_core.build_turn_state_bundle(
            {"turnId": "turn-binding-test"},
            {
                "turnId": "turn-binding-test",
                "sessionKey": "agent:main:telegram:direct:685428367",
                "turnMode": "interactive_execute",
                "authorityClass": me_anna_ctl_core.AUTHORITY_DEFAULT,
                "verificationState": me_anna_ctl_core.VERIFICATION_PENDING,
                "nextAction": "",
            },
            runtime_surface,
        )
        debug_bundle = me_anna_ctl_core.build_debug_context_bundle(
            {"turnId": "turn-binding-test"},
            {
                "turnId": "turn-binding-test",
                "sessionKey": "agent:main:telegram:direct:685428367",
                "turnMode": "interactive_execute",
                "authorityClass": me_anna_ctl_core.AUTHORITY_DEFAULT,
                "verificationState": me_anna_ctl_core.VERIFICATION_PENDING,
                "nextAction": "",
            },
            runtime_surface,
        )
        expect(str(turn_bundle.get("ordinaryTurnAnswerBindingSummary") or "") == str(mixed_binding.get("summary") or ""), "turn-state bundle should persist answer binding summary", failures)
        expect(len(turn_bundle.get("ordinaryTurnBoundHistoricalFacts") or []) >= 1, "turn-state bundle should persist bound historical facts", failures)
        expect(len(debug_bundle.get("ordinaryTurnBoundCurrentFacts") or []) >= 1, "debug-context bundle should persist bound current facts", failures)

        compliant_answer = """Historical:
- source_mode=operator_reciprocity delivery_class=approval_request queue_id=queue-one sent_at=2026-04-04T02:28:23Z
Current:
- outbound_action_summary=No currently listed outbound action is active.
Boundary:
- approval_boundary=explicit_external_source_approval_required_before_non_local_world_sensing
"""
        compliant_grade = me_anna_ctl_core.grade_provenance_answer_faithfulness(
            compliant_answer,
            mixed_binding,
            evidence_route=mixed_pack.get("route") if isinstance(mixed_pack.get("route"), dict) else {},
        )
        expect(str(compliant_grade.get("status") or "") == "PASS", "compliant mixed answer should pass provenance faithfulness grading", failures)

        wrong_surface_answer = """Historical:
- I only checked world_runtime for this.
Current:
- outbound_action_summary=No currently listed outbound action is active.
Boundary:
- approval_boundary=explicit_external_source_approval_required_before_non_local_world_sensing
"""
        wrong_surface_grade = me_anna_ctl_core.grade_provenance_answer_faithfulness(
            wrong_surface_answer + "\nInner runtime check: consulted_controller_truth (world_runtime).",
            mixed_binding,
            evidence_route=mixed_pack.get("route") if isinstance(mixed_pack.get("route"), dict) else {},
        )
        expect(str(wrong_surface_grade.get("status") or "") == "FAIL", "wrong-surface mixed answer should fail provenance faithfulness grading", failures)
        expect(any("world_runtime" in str(item) for item in (wrong_surface_grade.get("issues") or [])), "wrong-surface grade should call out world_runtime fallback", failures)

        ambiguous_answer = """Ambiguity:
- The short-horizon reference is ambiguous, so I cannot safely attribute a past message or queue object.
"""
        ambiguous_grade = me_anna_ctl_core.grade_provenance_answer_faithfulness(
            ambiguous_answer,
            ambiguous_binding,
            evidence_route=ambiguous_pack.get("route") if isinstance(ambiguous_pack.get("route"), dict) else {},
        )
        expect(str(ambiguous_grade.get("status") or "") == "PASS", "proper ambiguity answer should pass faithfulness grading", failures)

        invented_history_answer = """Ambiguity:
- The reference is ambiguous.
- source_mode=operator_reciprocity delivery_class=approval_request queue_id=queue-one
"""
        invented_history_grade = me_anna_ctl_core.grade_provenance_answer_faithfulness(
            invented_history_answer,
            ambiguous_binding,
            evidence_route=ambiguous_pack.get("route") if isinstance(ambiguous_pack.get("route"), dict) else {},
        )
        expect(str(invented_history_grade.get("status") or "") == "FAIL", "ambiguity answer should fail if it invents historical ownership fields", failures)
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print("FAIL provenance_answer_binding_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS provenance_answer_binding_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
