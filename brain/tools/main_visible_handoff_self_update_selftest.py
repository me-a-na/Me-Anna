#!/usr/bin/env python3
"""Focused selftest for self-update handoff preservation."""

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
            "selfTurnFacet": "self_update",
            "selfAnswerSurfaceClass": "current_self_update",
            "selfAnswerSurfaceId": "self_update_current",
            "selfAnswerSurfaceSummary": "Controller truth records two current self-updates: the handoff contract is persisted and reciprocity semantics are the next judge-backed frontier.",
            "preferredCurrentSelfUpdateAnswer": {
                "entityId": "self_update_current",
                "entityLabel": "current self update",
                "summary": "Controller truth records current self-updates for this turn.",
                "factSummary": "Current self-updates include persisted visible-answer handoff truth and the next reciprocity semantic-owner closure.",
                "factValueSummary": "The latest self-update surface is active and bound for this turn.",
            },
            "ordinaryTurnAnswerBinding": {
                "answerBindingClass": "runtime_answer_binding",
                "answerBindingMode": "current_self_update",
                "boundCurrentFacts": [
                    {
                        "factType": "self_update_fact",
                        "entityId": "self_update_current",
                        "entityLabel": "current self update",
                        "summary": "Current self-updates include persisted visible-answer handoff truth and the next reciprocity semantic-owner closure.",
                        "factValueSummary": "The latest self-update surface is active and bound for this turn.",
                    }
                ],
                "summary": "bound current self-update fact(s)",
            },
            "turnSelfPacket": {
                "available": True,
                "packetHash": "packet-self-update-1",
                "routeFamily": "awareness_self",
                "consultClass": "self_identity",
                "consultTarget": "both",
                "typedActiveReferent": {
                    "referentId": "self_update_current",
                    "referentLabel": "current self update",
                    "referentClass": "self_update_awareness",
                    "referentKind": "self_update",
                },
            },
            "authoritySeal": {
                "available": True,
                "packetHash": "packet-self-update-1",
                "routeFamily": "awareness_self",
                "consultClass": "self_identity",
                "consultTarget": "both",
                "renderPermissionClass": "main_visible_current_truth",
            },
        }
    )
    plan = {
        "turnId": "turn-handoff-self-update",
        "sessionKey": "agent:main:test",
        "turnMode": "interactive_execute",
        "authorityClass": "safe_prepare",
        "verificationState": "pending",
        "planSummary": "what changed in you?",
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
                    "reasoning": "self-update handoff selftest",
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
    expect(core.coerce_text(handoff.get("activeReferentId")) == "self_update_current", "self-update handoff should preserve the active referent", failures)
    expect(core.coerce_text(handoff.get("selfAnswerSurfaceClass")) == "current_self_update", "self-update handoff should preserve current_self_update", failures)
    expect("Current self update is bound." in core.coerce_text(handoff.get("routeCompactSummary")), "self-update handoff should preserve the bound self-update compact line", failures)
    expect("generic identity fallback" in core.coerce_text(handoff.get("routeCompactSummary")).lower(), "self-update handoff should preserve the anti-fallback wording", failures)
    if failures:
        raise SystemExit("FAIL main_visible_handoff_self_update_selftest\n- " + "\n- ".join(failures))
    print("PASS main_visible_handoff_self_update_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
