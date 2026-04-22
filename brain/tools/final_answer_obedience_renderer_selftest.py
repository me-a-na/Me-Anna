#!/usr/bin/env python3
"""Focused selftest for contract-driven route rendering and handoff."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def proposal_runtime() -> dict:
    runtime = {
        "turnSelfPacket": {
            "packetHash": "packet-proposal",
            "routeFamily": "awareness_self",
            "consultClass": "meaning_mission",
            "consultTarget": "both",
            "turnId": "turn-proposal",
            "typedActiveReferent": {
                "referentId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "referentKind": "proposal",
            },
        },
        "authoritySeal": {
            "routeFamily": "awareness_self",
            "consultClass": "meaning_mission",
            "consultTarget": "both",
            "renderPermissionClass": "main_visible_current_truth",
        },
        "selfRoutingShadow": {
            "interpretationFamily": "self_proposal_continuation",
        },
        "ordinaryTurnConsultClass": "meaning_mission",
        "ordinaryTurnConsultTarget": "both",
        "ordinaryTurnConsultState": "consulted_backvoice",
        "ordinaryTurnReplyMode": "direct_main",
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_proposal_object",
            "boundHistoricalFacts": [],
            "boundCurrentFacts": [
                {
                    "factType": "proposal_object",
                    "entityType": "proposal_object",
                    "entityId": "proposal-approved-external-source-expansion-cd93ae2960be",
                    "entityLabel": "approved external source expansion",
                    "summary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                    "factValueSummary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                    "approvalBoundary": "explicit_external_source_approval_required_before_non_local_world_sensing",
                    "truthRefs": ["turn-state:proposal"],
                }
            ],
            "requiredAnswerSections": ["Current"],
            "ambiguityPolicy": "proposal",
            "summary": "bound current compiled proposal object(s)",
        },
        "selfAnswerSurfaceClass": "current_proposal_object",
        "selfAnswerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
        "selfAnswerSurfaceSummary": "approved external source expansion",
        "selfTurnFacet": "proposal_continuation",
        "selfTopicAnchor": {
            "topicId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "topicClass": "runtime_floor_adjustment",
            "topicLabel": "approved external source expansion",
            "facet": "proposal_continuation",
            "surfaceClass": "current_proposal_object",
            "truthRefs": ["turn-state:proposal"],
        },
        "foregroundFocusState": {
            "activeReferentId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "activeReferentKind": "proposal",
        },
        "finalAnswerObedienceContract": {},
    }
    runtime["finalAnswerObedienceContract"] = core.build_final_answer_obedience_contract(runtime)
    return runtime


def self_update_runtime() -> dict:
    runtime = {
        "turnSelfPacket": {
            "packetHash": "packet-update",
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "turnId": "turn-update",
            "typedActiveReferent": {
                "referentId": "self_update_current",
                "referentKind": "self_state",
            },
        },
        "authoritySeal": {
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "renderPermissionClass": "main_visible_current_truth",
        },
        "selfRoutingShadow": {
            "interpretationFamily": "self_update_awareness",
        },
        "ordinaryTurnConsultClass": "self_identity",
        "ordinaryTurnConsultTarget": "both",
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_self_update",
            "boundHistoricalFacts": [],
            "boundCurrentFacts": [
                {
                    "factType": "self_update_fact",
                    "entityType": "self_update",
                    "entityId": "self_update_current",
                    "entityLabel": "self update",
                    "summary": "Current self-update remains bound and stable.",
                    "factValueSummary": "Current self-update remains bound and stable.",
                    "truthRefs": ["turn-state:self-update"],
                }
            ],
            "requiredAnswerSections": ["Current"],
            "ambiguityPolicy": "self_update",
            "summary": "bound current self-update fact(s)",
        },
        "selfAnswerSurfaceClass": "current_self_update",
        "selfAnswerSurfaceId": "self_update_current",
        "selfAnswerSurfaceSummary": "current self update",
        "selfTurnFacet": "self_update",
        "selfTopicAnchor": {},
        "foregroundFocusState": {
            "activeReferentId": "self_update_current",
            "activeReferentKind": "self_state",
        },
        "finalAnswerObedienceContract": {},
    }
    runtime["finalAnswerObedienceContract"] = core.build_final_answer_obedience_contract(runtime)
    return runtime


def main() -> int:
    failures: list[str] = []

    route_result = core.normalize_route_turn_result(
        {
            "status": "PASS",
            "routeFrame": core.build_route_frame(
                {
                    "primary_family": "awareness_self",
                    "requested_mode": "inspect",
                    "change_target": "none",
                    "confidence": 0.99,
                    "invocation_class": "declared_family",
                    "reasoning": "final answer obedience renderer selftest",
                    "suppressed_triggers": [],
                }
            ),
            "turnMode": "interactive_execute",
            "contextSliceIds": ["base", "awareness_self"],
            "backvoiceRequirement": {"required": True, "reason": "ordinary_turn:meaning_mission"},
            "rolloutMode": "cutover",
        }
    )

    proposal = proposal_runtime()
    proposal_context = core.build_turn_prompt_context(
        {
            "turnId": "turn-proposal",
            "sessionKey": "agent:main:test",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "planSummary": "what should we fix next?",
        },
        [],
        [],
        {},
        {"identitySummary": "ME-ANNA is one organism."},
        [],
        [],
        runtime=proposal,
        route_result=route_result,
    )
    route_summary = str(proposal_context.get("routeCompactSummary") or "").lower()
    expect("proposal decision" in route_summary or "proposal drilldown" in route_summary, "proposal route compact summary should be contract-driven", failures)
    expect("generic planning" in route_summary, "proposal route compact summary should forbid generic planning drift", failures)
    expect(".. answer this prompt" not in route_summary, "route compact summary should not introduce doubled punctuation between the compact contract line and context instruction", failures)
    route_text = core.render_route_driven_turn_context(
        {"turnMode": "interactive_execute", "authorityClass": "safe_prepare", "verificationState": "pending"},
        {"identitySummary": "ME-ANNA is one organism."},
        route_result,
        proposal,
        "what should we fix next?",
    ).lower()
    expect("final answer contract" in route_text, "route-driven context should render final answer contract lines", failures)
    expect("required scope:" in route_text, "route-driven context should include required scope line", failures)
    expect("override rule:" in route_text, "route-driven context should include override rule line", failures)
    proposal_handoff = core.build_main_visible_handoff(proposal, proposal_context, str(proposal_context.get("renderedContext") or ""))
    compact = proposal_handoff.get("finalAnswerContract") if isinstance(proposal_handoff.get("finalAnswerContract"), dict) else {}
    expect(core.coerce_text(compact.get("requiredScopeClass")) == "proposal_decision_or_drilldown", "handoff should mirror proposal contract scope", failures)
    expect("generic_planning" in (compact.get("forbiddenDriftClasses") if isinstance(compact.get("forbiddenDriftClasses"), list) else []), "handoff should mirror forbidden drift classes", failures)

    self_update = self_update_runtime()
    update_context = core.build_turn_prompt_context(
        {
            "turnId": "turn-update",
            "sessionKey": "agent:main:test",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "planSummary": "which of those should we fix next?",
        },
        [],
        [],
        {},
        {"identitySummary": "ME-ANNA is one organism."},
        [],
        [],
        runtime=self_update,
        route_result=route_result,
    )
    update_summary = str(update_context.get("routeCompactSummary") or "").lower()
    expect("self-update" in update_summary, "self-update route compact summary should stay on self-update truth", failures)
    expect("rank within the listed self-updates" in update_summary or "current self-update" in update_summary, "self-update route compact summary should include the contract-driven self-update instruction", failures)

    if failures:
        raise SystemExit("FAIL final_answer_obedience_renderer_selftest\n- " + "\n- ".join(failures))
    print("PASS final_answer_obedience_renderer_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
