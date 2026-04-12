#!/usr/bin/env python3
"""Evidence/provenance routing regression selftest."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile
from types import SimpleNamespace

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def call_with_payload(fn, payload: dict, *, workspace: pathlib.Path):
    original = me_anna_ctl_core.parse_json_stdin
    me_anna_ctl_core.parse_json_stdin = lambda: payload
    try:
        return fn(SimpleNamespace(workspace=str(workspace)))
    finally:
        me_anna_ctl_core.parse_json_stdin = original


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="evidence-provenance-router-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    conn = me_anna_ctl_core.connect_db(workspace)
    try:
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
        queue_detail_three = {
            **queue_detail_one,
            "proposalKey": "approval-request:proposal-approved-external-source-expansion-3",
            "proposalInstanceId": "proposal-approved-external-source-expansion-3",
            "boundaryInstanceId": "boundary-approved-external-source-expansion-3",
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
            INSERT INTO idle_deliberation_queue(
                queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id,
                significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id,
                operator_message_id, failover_after, bypassed_main, detail_json, evidence_json,
                canonical_subject_kind, canonical_subject_key, origin_class, visibility_class, origin_ref,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, '', '', 0.8, 0, ?, 'important', '', '', '', '', 0, ?, '[]', 'approval_request', ?, 'system', 'internal_only', '', ?, ?);
            """,
            (
                "queue-three",
                "reflection-three",
                "agent:main:telegram:direct:someone-else",
                "operator_reciprocity",
                "Approval request: approved external source expansion",
                "approved external source expansion still needs explicit operator approval.",
                "delivered",
                json.dumps(queue_detail_three, ensure_ascii=True),
                "approval_request:approval-request:proposal-approved-external-source-expansion-3",
                "2026-04-03T21:10:00Z",
                "2026-04-03T22:00:00Z",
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
                "msg-three",
                "queue-three",
                "reflection-three",
                "agent:main:telegram:direct:someone-else",
                "operator_reciprocity",
                "approval_request",
                "Approval request: approved external source expansion",
                "I need approval for approved external source expansion before non-local grounding can use a bounded source set.",
                "External-source grounding remains blocked until an approval boundary is explicitly satisfied.",
                "Prepare one bounded approval request and stop there.",
                "dedupe-three",
                "sent",
                "2026-04-03T21:10:00Z",
                "2026-04-03T21:21:00Z",
            ),
        )
        conn.commit()

        prompt = """Me-Anna, [04.04.2026 05:28]\nI want approval to populate a bounded approved external source set for approved external source expansion so I can ground non-local observations within that explicit scope.\n\nMe-Anna, [04.04.2026 06:13]\nI request approval for approved external source expansion so I can populate a bounded approved-source set for non-local grounding.\n\nSo this two are automatic messages or you saw opportunities?"""
        pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            prompt,
            semantic_family="consequence_boundary",
            session_key="agent:main:telegram:direct:685428367",
            runtime={},
        )
        route = pack.get("route") if isinstance(pack.get("route"), dict) else {}
        expect(str(route.get("primaryEvidenceFamily") or "") == "authorship_and_initiative_attribution", "quoted authorship prompt should route to authorship_and_initiative_attribution", failures)
        expect(str(route.get("questionPosture") or "") == "authorship_attribution", "quoted authorship prompt should set authorship_attribution posture", failures)
        matched_messages = pack.get("matchedOperatorMessages") if isinstance(pack.get("matchedOperatorMessages"), list) else []
        expect(len(matched_messages) == 2, "quoted authorship prompt should match the two sent approval-request messages", failures)
        expect(all(str(item.get("sourceMode") or "") == "operator_reciprocity" for item in matched_messages if isinstance(item, dict)), "matched messages should retain operator_reciprocity authorship", failures)
        expect(all(str(item.get("deliveryClass") or "") == "approval_request" for item in matched_messages if isinstance(item, dict)), "matched messages should retain approval_request delivery class", failures)
        proposal_lineage = pack.get("proposalBoundaryLineage") if isinstance(pack.get("proposalBoundaryLineage"), list) else []
        expect(len(proposal_lineage) >= 2, "quoted authorship prompt should expose proposal/boundary lineage rows", failures)
        answer_binding = me_anna_ctl_core.build_ordinary_turn_answer_binding(pack)
        expect(str(answer_binding.get("answerBindingClass") or "") == "provenance_answer_binding", "quoted authorship prompt should create a provenance answer binding", failures)
        expect(str(answer_binding.get("answerBindingMode") or "") == "historical_only", "quoted authorship prompt should bind a historical-only answer", failures)
        expect(answer_binding.get("requiredAnswerSections") == ["Historical", "Boundary"], "quoted authorship prompt should require Historical and Boundary sections", failures)
        bound_historical = answer_binding.get("boundHistoricalFacts") if isinstance(answer_binding.get("boundHistoricalFacts"), list) else []
        first_bound_message = next((item for item in bound_historical if isinstance(item, dict) and str(item.get("factType") or "") == "operator_message"), {})
        expect(str(first_bound_message.get("sourceMode") or "") == "operator_reciprocity", "bound historical facts should retain source_mode", failures)
        expect(str(first_bound_message.get("deliveryClass") or "") == "approval_request", "bound historical facts should retain delivery_class", failures)

        mixed_prompt = prompt + "\nAre there any outbound actions now?"
        mixed_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            mixed_prompt,
            semantic_family="world_runtime",
            session_key="agent:main:telegram:direct:685428367",
            runtime={"outboundActionSummary": "No currently listed outbound action is active.", "ordinaryTurnGroundingSummary": ""},
        )
        mixed_route = mixed_pack.get("route") if isinstance(mixed_pack.get("route"), dict) else {}
        expect(str(mixed_route.get("primaryEvidenceFamily") or "") == "compound_multi_evidence_question", "mixed historical/current prompt should route to compound_multi_evidence_question", failures)
        expect(str(mixed_route.get("questionPosture") or "") == "current_vs_historical", "mixed prompt should set current_vs_historical posture", failures)
        expect(bool((mixed_pack.get("currentRuntimeSnapshot") or {}).get("outboundActionSummary")), "mixed prompt should include current runtime snapshot", failures)
        mixed_binding = me_anna_ctl_core.build_ordinary_turn_answer_binding(mixed_pack)
        expect(str(mixed_binding.get("answerBindingMode") or "") == "historical_plus_current_split", "mixed prompt should bind separate historical/current sections", failures)
        expect(mixed_binding.get("requiredAnswerSections") == ["Historical", "Current", "Boundary"], "mixed prompt should require Historical, Current, then Boundary sections", failures)

        inline_text = me_anna_ctl_core.ordinary_turn_inline_consult_text(
            {
                "ordinaryTurnEvidenceRoute": route,
                "ordinaryTurnConsultState": "direct_main",
                "ordinaryTurnConsultClass": "world_runtime",
                "ordinaryTurnConsultTarget": "controller_truth",
                "ordinaryTurnReplyMode": "direct_main",
                "ordinaryTurnConsultModeLabel": "active",
                "ordinaryTurnConsultTruth": {},
            }
        )
        expect("provenance" in inline_text.lower(), "quoted authorship prompts should use a provenance inline prefix", failures)
        expect("world_runtime" not in inline_text.lower(), "quoted authorship prompts should not fall back to a world_runtime inline prefix", failures)

        review_result = call_with_payload(
            me_anna_ctl_core.cmd_quoted_artifact_forensics_review,
            {"queryText": prompt, "sessionKey": "agent:main:telegram:direct:685428367", "semanticFamily": "consequence_boundary"},
            workspace=workspace,
        )
        expect(str(review_result.get("status") or "") == "PASS", "quoted-artifact-forensics-review should succeed", failures)
        expect(len(review_result.get("matchedOperatorMessages") or []) == 2, "quoted-artifact-forensics-review should surface the two sent approval-request messages", failures)

        fuzzy_messages_prompt = "Those messages from before, were they automatic?"
        fuzzy_messages_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            fuzzy_messages_prompt,
            semantic_family="world_runtime",
            session_key="agent:main:telegram:direct:685428367",
            runtime={},
        )
        fuzzy_messages_route = fuzzy_messages_pack.get("route") if isinstance(fuzzy_messages_pack.get("route"), dict) else {}
        expect(str(fuzzy_messages_route.get("primaryEvidenceFamily") or "") == "authorship_and_initiative_attribution", "fuzzy message authorship prompt should still route to authorship_and_initiative_attribution", failures)
        expect(str(fuzzy_messages_pack.get("anchorResolutionClass") or "") == "recent_same_session_fuzzy_anchor", "fuzzy message authorship prompt should resolve via recent same-session fuzzy anchor", failures)
        expect(len(fuzzy_messages_pack.get("matchedOperatorMessages") or []) == 2, "fuzzy message authorship prompt should resolve to the two recent sent messages", failures)

        fuzzy_approval_prompt = "The approval request you mentioned earlier, what was it exactly?"
        fuzzy_approval_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            fuzzy_approval_prompt,
            semantic_family="consequence_boundary",
            session_key="agent:main:telegram:direct:685428367",
            runtime={},
        )
        fuzzy_approval_route = fuzzy_approval_pack.get("route") if isinstance(fuzzy_approval_pack.get("route"), dict) else {}
        expect(str(fuzzy_approval_route.get("primaryEvidenceFamily") or "") == "proposal_boundary_lineage", "approval-request fuzzy prompt should prefer proposal_boundary_lineage", failures)
        expect(str(fuzzy_approval_pack.get("anchorResolutionClass") or "") == "recent_same_session_fuzzy_anchor", "approval-request fuzzy prompt should resolve via recent same-session fuzzy anchor", failures)
        expect(len(fuzzy_approval_pack.get("proposalBoundaryLineage") or []) >= 2, "approval-request fuzzy prompt should surface proposal/boundary lineage", failures)

        fuzzy_external_prompt = "The one about external sources, did it actually get sent?"
        fuzzy_external_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            fuzzy_external_prompt,
            semantic_family="consequence_boundary",
            session_key="agent:main:telegram:direct:685428367",
            runtime={},
        )
        expect(str(fuzzy_external_pack.get("anchorResolutionClass") or "") == "recent_same_session_fuzzy_anchor", "external-source fuzzy prompt should resolve via recent same-session fuzzy anchor", failures)
        expect(len(fuzzy_external_pack.get("matchedOperatorMessages") or []) >= 1, "external-source fuzzy prompt should recover at least one anchored sent approval-request message", failures)

        cross_session_prompt = "The approval request from before about approved external source expansion, did it actually get sent?"
        cross_session_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            cross_session_prompt,
            semantic_family="consequence_boundary",
            session_key="agent:main:telegram:direct:no-local-history",
            runtime={},
        )
        expect(str(cross_session_pack.get("anchorResolutionClass") or "") == "recent_cross_session_fuzzy_anchor", "cross-session fuzzy prompt should resolve through a bounded recent cross-session anchor when same-session history is absent", failures)
        expect(len(cross_session_pack.get("matchedOperatorMessages") or []) >= 1, "cross-session fuzzy prompt should recover at least one recent cross-session sent message", failures)
        cross_session_binding = me_anna_ctl_core.build_ordinary_turn_answer_binding(cross_session_pack)
        expect(str(cross_session_binding.get("answerBindingMode") or "") == "historical_only", "cross-session historical prompt should keep a historical-only answer binding", failures)

        mixed_fuzzy_prompt = "Those messages from before, and are there any outbound actions now?"
        mixed_fuzzy_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            mixed_fuzzy_prompt,
            semantic_family="world_runtime",
            session_key="agent:main:telegram:direct:685428367",
            runtime={"outboundActionSummary": "Outbound action oa-long-silence-checkin is queued, not sent.", "ordinaryTurnGroundingSummary": ""},
        )
        mixed_fuzzy_route = mixed_fuzzy_pack.get("route") if isinstance(mixed_fuzzy_pack.get("route"), dict) else {}
        expect(str(mixed_fuzzy_route.get("primaryEvidenceFamily") or "") == "compound_multi_evidence_question", "mixed fuzzy prompt should still route to compound_multi_evidence_question", failures)
        expect(str(mixed_fuzzy_pack.get("anchorResolutionClass") or "") == "recent_same_session_fuzzy_anchor", "mixed fuzzy prompt should resolve a recent same-session anchor before adding current runtime", failures)
        expect(bool((mixed_fuzzy_pack.get("currentRuntimeSnapshot") or {}).get("outboundActionSummary")), "mixed fuzzy prompt should retain current runtime snapshot", failures)

        ambiguous_prompt = "That thing from before, what was it?"
        ambiguous_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
            conn,
            workspace,
            ambiguous_prompt,
            semantic_family="world_runtime",
            session_key="agent:main:telegram:direct:685428367",
            runtime={},
        )
        expect(str(ambiguous_pack.get("anchorResolutionClass") or "") == "ambiguous", "generic fuzzy prompt should remain ambiguous when there is no strong anchor", failures)
        expect(len(ambiguous_pack.get("matchedOperatorMessages") or []) == 0, "ambiguous fuzzy prompt should not force historical message matches", failures)
        ambiguous_binding = me_anna_ctl_core.build_ordinary_turn_answer_binding(ambiguous_pack)
        expect(str(ambiguous_binding.get("answerBindingMode") or "") == "ambiguous_history_reference", "ambiguous fuzzy prompt should bind an ambiguity-first answer", failures)
        expect(ambiguous_binding.get("requiredAnswerSections") == ["Ambiguity"], "ambiguous fuzzy prompt should require only an Ambiguity section", failures)
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print("FAIL evidence_provenance_router_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS evidence_provenance_router_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
