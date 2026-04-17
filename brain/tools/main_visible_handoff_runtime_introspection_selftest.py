#!/usr/bin/env python3
"""Focused selftest for 11D/runtime handoff preservation."""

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
            "selfTurnFacet": "organ_role_map",
            "selfAnswerSurfaceClass": "current_self_topology",
            "selfAnswerSurfaceId": "11d_learning",
            "selfAnswerSurfaceSummary": "11D is a controller-owned current self-topology referent.",
            "preferredCurrentSelfTopologyAnswer": {
                "entityId": "11d_learning",
                "entityLabel": "11D",
                "summary": "11D is a controller-owned current self-topology referent.",
                "factSummary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
            },
            "ordinaryTurnAnswerBinding": {
                "answerBindingClass": "runtime_answer_binding",
                "answerBindingMode": "current_self_topology",
                "boundCurrentFacts": [
                    {
                        "factType": "self_topology_fact",
                        "entityId": "11d_learning",
                        "entityLabel": "11D",
                        "summary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
                        "factValueSummary": "11D is the current runtime/topology referent for this turn.",
                        "factItems": [
                            {
                                "label": "route misclassification / reply surface / dp you know what 11d is now?",
                                "canonicalPromptIdentity": "dp you know what 11d is now?",
                                "reasonSummary": "Manual review required.",
                            }
                        ],
                    }
                ],
                "summary": "bound current self-topology fact(s)",
            },
            "turnSelfPacket": {
                "available": True,
                "packetHash": "packet-11d-1",
                "routeFamily": "awareness_self",
                "consultClass": "self_identity",
                "consultTarget": "both",
                "typedActiveReferent": {
                    "referentId": "11d_learning",
                    "referentLabel": "11D",
                    "referentClass": "self_runtime_introspection",
                    "referentKind": "organ",
                },
            },
            "authoritySeal": {
                "available": True,
                "packetHash": "packet-11d-1",
                "routeFamily": "awareness_self",
                "consultClass": "self_identity",
                "consultTarget": "both",
                "renderPermissionClass": "main_visible_current_truth",
            },
        }
    )
    plan = {
        "turnId": "turn-handoff-11d",
        "sessionKey": "agent:main:test",
        "turnMode": "interactive_execute",
        "authorityClass": "safe_prepare",
        "verificationState": "pending",
        "planSummary": "what is the reason summary for that group?",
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
                    "reasoning": "11d handoff selftest",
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
    expect(core.coerce_text(handoff.get("activeReferentId")) == "11d_learning", "runtime handoff should preserve the 11D active referent", failures)
    expect(core.coerce_text(handoff.get("selfAnswerSurfaceClass")) == "current_self_topology", "runtime handoff should preserve current_self_topology", failures)
    expect("Current self topology surface is bound" in core.coerce_text(handoff.get("routeCompactSummary")), "runtime handoff should preserve the topology compact line", failures)
    if failures:
        raise SystemExit("FAIL main_visible_handoff_runtime_introspection_selftest\n- " + "\n- ".join(failures))
    print("PASS main_visible_handoff_runtime_introspection_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
