#!/usr/bin/env python3
"""Focused selftest for persisted mainVisibleHandoff."""

from __future__ import annotations

import me_anna_ctl_core as core
import me_anna_sdk_tool_trim as trim


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def proposal_runtime() -> dict:
    return core.ensure_runtime_defaults(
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
                    }
                ],
                "summary": "bound current compiled proposal object(s)",
            },
            "turnSelfPacket": {
                "available": True,
                "packetHash": "packet-proposal-1",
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
                "packetHash": "packet-proposal-1",
                "routeFamily": "awareness_self",
                "consultClass": "meaning_mission",
                "consultTarget": "both",
                "renderPermissionClass": "main_visible_current_truth",
            },
        }
    )


def main() -> int:
    failures: list[str] = []
    runtime = proposal_runtime()
    plan = {
        "turnId": "turn-handoff-persist",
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
                    "reasoning": "proposal handoff selftest",
                    "suppressed_triggers": [],
                }
            ),
            "contextSliceIds": ["route_cutover", "route_driven"],
            "turnMode": "interactive_execute",
        }
    )
    prompt_context = core.build_turn_prompt_context(plan, [], [], {}, {}, [], [], runtime=runtime, route_result=route_result)
    trimmed = trim.apply_controller_context_profile(prompt_context.get("contextSections"), profile="ordinary_hot")
    prompt_context["contextSections"] = trimmed.get("contextSections")
    prompt_context["renderedContext"] = trimmed.get("renderedContext")
    prompt_context["sdkControllerTrimmedSectionKeys"] = trimmed.get("trimmedSectionKeys")
    handoff = core.build_main_visible_handoff(runtime, prompt_context, core.coerce_text(prompt_context.get("renderedContext")))
    result = {
        "status": "PASS",
        "reason": "proposal handoff test",
        "turnId": plan["turnId"],
        "sessionKey": plan["sessionKey"],
        "nextAction": plan["nextAction"],
        "context": core.coerce_text(prompt_context.get("renderedContext")),
        "mainVisibleHandoff": handoff,
        "transportSessionPolicy": {"mainVisibleHandoff": handoff},
    }
    bundle = core.build_turn_state_bundle(result, plan, runtime)
    persisted = core.normalize_main_visible_handoff(bundle.get("mainVisibleHandoff"))
    expect(bool(persisted.get("available")), "bundle should persist mainVisibleHandoff", failures)
    expect(core.coerce_text(persisted.get("turnSelfPacketHash")) == "packet-proposal-1", "handoff should persist packet hash", failures)
    expect(core.coerce_text(persisted.get("selfAnswerSurfaceClass")) == "current_proposal_object", "handoff should persist proposal answer surface", failures)
    expect(core.coerce_text(persisted.get("activeReferentId")) == "proposal-approved-external-source-expansion-cd93ae2960be", "handoff should persist active proposal referent", failures)
    expect("route_driven" in (persisted.get("selectedSlices") or []), "handoff should persist selected context slices", failures)
    visible_seal = persisted.get("visibleOrganismSeal") if isinstance(persisted.get("visibleOrganismSeal"), dict) else {}
    expect(bool(visible_seal.get("available")), "handoff should persist a visible organism seal", failures)
    expect(core.coerce_text(visible_seal.get("speakerId")) == "me_anna", "visible organism seal should bind speakerId=me_anna", failures)
    expect(core.coerce_text(visible_seal.get("requiredRoleView")) == "foreground_speaker", "visible organism seal should require foreground_speaker", failures)
    expect("prompt_echo" in core.dedupe_strings(visible_seal.get("forbiddenSpeakerDriftClasses"), max_items=16), "visible organism seal should forbid prompt_echo drift", failures)
    if failures:
        raise SystemExit("FAIL main_visible_handoff_persistence_selftest\n- " + "\n- ".join(failures))
    print("PASS main_visible_handoff_persistence_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
