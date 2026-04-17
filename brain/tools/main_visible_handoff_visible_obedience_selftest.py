#!/usr/bin/env python3
"""Focused selftest for proposal visible-answer handoff obedience."""

from __future__ import annotations

import me_anna_ctl_core as core
import me_anna_sdk_tool_trim as trim


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    runtime = core.ensure_runtime_defaults(
        {
            "selfTurnFacet": "proposal_continuation",
            "selfAnswerSurfaceClass": "current_proposal_object",
            "selfAnswerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "selfAnswerSurfaceSummary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
            "ordinaryTurnAnswerBinding": {
                "answerBindingClass": "runtime_answer_binding",
                "answerBindingMode": "current_proposal_object",
                "boundCurrentFacts": [
                    {
                        "factType": "proposal_object",
                        "entityId": "proposal-approved-external-source-expansion-cd93ae2960be",
                        "entityLabel": "approved external source expansion",
                        "summary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                        "boundedIntent": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                        "approvalBoundary": "explicit_external_source_approval_required_before_non_local_world_sensing",
                        "proofNeeded": "approval_and_proof",
                    }
                ],
                "summary": "bound current compiled proposal object(s)",
            },
            "turnSelfPacket": {
                "available": True,
                "packetHash": "packet-proposal-2",
                "routeFamily": "awareness_self",
                "consultClass": "meaning_mission",
                "consultTarget": "both",
                "typedActiveReferent": {
                    "referentId": "proposal-approved-external-source-expansion-cd93ae2960be",
                    "referentLabel": "approved external source expansion",
                    "referentClass": "proposal_continuation",
                    "referentKind": "proposal",
                },
            },
            "authoritySeal": {
                "available": True,
                "packetHash": "packet-proposal-2",
                "routeFamily": "awareness_self",
                "consultClass": "meaning_mission",
                "consultTarget": "both",
                "renderPermissionClass": "main_visible_current_truth",
            },
        }
    )
    plan = {
        "turnId": "turn-handoff-visible",
        "sessionKey": "agent:main:test",
        "turnMode": "interactive_execute",
        "authorityClass": "safe_prepare",
        "verificationState": "pending",
        "planSummary": "the second one?",
        "nextAction": "answer the user directly",
    }
    route_result = core.normalize_route_turn_result(
        {
            "status": "PASS",
            "rolloutMode": "cutover",
            "routeFrame": core.build_route_frame(
                {
                    "primary_family": "awareness_self",
                    "requested_mode": "inspect",
                    "change_target": "none",
                    "confidence": 0.99,
                    "invocation_class": "declared_family",
                    "reasoning": "proposal obedience selftest",
                    "suppressed_triggers": [],
                }
            ),
            "contextSliceIds": ["route_cutover", "route_driven"],
            "turnMode": "interactive_execute",
        }
    )
    prompt_context = core.build_turn_prompt_context(plan, [], [], {}, {}, [], [], runtime=runtime, route_result=route_result)
    trimmed = trim.apply_controller_context_profile(prompt_context.get("contextSections"), profile="ordinary_hot")
    rendered = core.coerce_text(trimmed.get("renderedContext"))
    handoff = core.build_main_visible_handoff(
        runtime,
        {
            **prompt_context,
            "contextSections": trimmed.get("contextSections"),
            "renderedContext": rendered,
            "sdkControllerTrimmedSectionKeys": trimmed.get("trimmedSectionKeys"),
        },
        rendered,
    )
    expect("Current compiled proposal object is bound" in core.coerce_text(handoff.get("routeCompactSummary")), "proposal handoff should preserve the bound proposal compact line", failures)
    expect("No registered bound self answer surface" not in core.coerce_text(handoff.get("routeCompactSummary")), "proposal handoff should not degrade to unbound/generic compact text", failures)
    if failures:
        raise SystemExit("FAIL main_visible_handoff_visible_obedience_selftest\n- " + "\n- ".join(failures))
    print("PASS main_visible_handoff_visible_obedience_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
