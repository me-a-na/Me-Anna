#!/usr/bin/env python3
"""Focused selftest for Temporal self-runtime routing/binding."""

from __future__ import annotations

import me_anna_ctl_core as core
import me_anna_self_unification


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_runtime() -> dict:
    return {
        "selfRoutingShadow": {
            "interpretationFamily": "self_runtime_introspection",
        },
        "ordinaryTurnConsultClass": "self_identity",
        "foregroundFocusState": {
            "activeReferentId": "temporal_orchestration",
            "activeReferentLabel": "Temporal",
            "activeReferentClass": "self_runtime_introspection",
        },
        "activeSelfWorkspace": {
            "summary": "ME-ANNA active self workspace is anchored in whole same-self continuity.",
        },
        "selfTopology": {
            "organs": [
                {
                    "organId": "temporal_runtime",
                    "name": "Temporal Runtime",
                    "summary": "Temporal runtime reached 127.0.0.1:9233 in namespace default.",
                    "role": "Self-hosted durable execution server for ME-ANNA's time-axis orchestration.",
                },
                {
                    "organId": "temporal_worker",
                    "name": "Temporal Worker",
                    "summary": "Temporal worker is running for ME-ANNA mirror execution.",
                    "role": "Executes ME-ANNA Temporal workflows and controller-owned Temporal activities.",
                },
                {
                    "organId": "temporal_orchestration",
                    "name": "Temporal Orchestration",
                    "summary": "Temporal mirror scaffold tracks 31 operator-contact intent(s).",
                    "role": "Controller-owned Temporal mirror/live orchestration layer that links canonical intents to durable workflows.",
                },
            ]
        },
        "organismIdentityState": {
            "summary": "ME-ANNA remains one organism with many organs.",
            "explicitSelfFacts": [],
            "primaryReflectiveOrganIds": ["codex_backvoice"],
        },
        "temporalRuntimeState": {
            "summary": "Temporal runtime reached 127.0.0.1:9233 in namespace default.",
        },
        "temporalWorkerState": {
            "summary": "Temporal worker is running for ME-ANNA mirror execution.",
        },
        "temporalAwarenessState": {
            "summary": "posture due_now / next deferred_task:ti-oa-long-silence-checkin / overdue=0 / queued_messages=0",
            "currentTemporalPosture": "due_now",
            "nextDueRef": "deferred_task:ti-oa-long-silence-checkin",
            "overdueCount": 0,
            "queuedOperatorMessageCount": 0,
            "activeIntentCount": 31,
            "mirroredWorkflowCount": 31,
            "liveWorkflowCount": 12,
            "terminalWorkflowCount": 8,
            "staleWorkflowCount": 6,
            "errorWorkflowCount": 5,
            "syncedWorkflowCount": 12,
        },
        "temporalMirrorState": {
            "summary": "Temporal mirror scaffold tracks 31 operator-contact intent(s).",
            "entries": [
                {"temporalIntentId": "ti-1", "mirrorStatus": "synced"},
                {"temporalIntentId": "ti-2", "mirrorStatus": "synced"},
                {"temporalIntentId": "ti-3", "mirrorStatus": "stale"},
                {"temporalIntentId": "ti-4", "mirrorStatus": "error"},
                {"temporalIntentId": "ti-5", "mirrorStatus": "terminal"},
            ],
        },
    }


def accepted_consult() -> dict:
    return {
        "status": "pass",
        "selectedResult": {
            "status": "pass",
            "summary": "Temporal is part of ME-ANNA's live runtime substrate and should answer from controller truth.",
            "providerMessage": "Use bound temporal runtime facts only.",
            "evidencePaths": [],
        },
    }


def main() -> int:
    failures: list[str] = []
    previous_focus = {
        "activeReferentId": "11d_learning",
        "activeReferentLabel": "11D",
        "activeReferentClass": "self_runtime_introspection",
    }
    workspace_state = {"summary": "ME-ANNA active self workspace is anchored in whole same-self continuity."}
    shadow = me_anna_self_unification.build_self_routing_shadow(
        "do you know what temporal is currently doing for you?",
        {"routeFrame": {"primary_family": "world_runtime"}},
        workspace_state,
        previous_focus,
        {"primaryReflectiveOrganIds": ["codex_backvoice"]},
    )
    expect(
        str(shadow.get("interpretationFamily") or "") == "self_runtime_introspection",
        "Temporal prompt should route as self_runtime_introspection",
        failures,
    )
    referent = me_anna_self_unification.derive_active_referent(
        "do you know what temporal is currently doing for you?",
        shadow,
        workspace_state,
        previous_focus,
    )
    expect(
        str(referent.get("activeReferentId") or "") == "temporal_orchestration",
        "Temporal prompt should override stale carried referents and bind temporal_orchestration",
        failures,
    )

    runtime = sample_runtime()
    consult = accepted_consult()
    self_runtime_facts = core.bound_current_self_runtime_facts(runtime, backvoice_consult=consult)
    expect(len(self_runtime_facts) == 1, "Temporal runtime should bind one current self-runtime fact", failures)
    fact = self_runtime_facts[0] if self_runtime_facts else {}
    expect(
        "temporal mirror scaffold tracks 31 operator-contact intent(s)." in str(fact.get("summary") or "").lower(),
        "Temporal bound fact should use the controller-tracked temporal orchestration summary",
        failures,
    )
    value_summary = str(fact.get("factValueSummary") or "").lower()
    expect("temporal runtime reached 127.0.0.1:9233 in namespace default." in value_summary, "Temporal value summary should include runtime state", failures)
    expect("temporal worker is running for me-anna mirror execution." in value_summary, "Temporal value summary should include worker state", failures)
    expect("posture due_now" in value_summary, "Temporal value summary should include temporal awareness posture", failures)
    fact_items = fact.get("factItems") if isinstance(fact.get("factItems"), list) else []
    expect(len(fact_items) >= 3, "Temporal current self-runtime fact should carry multiple runtime items", failures)
    expect(
        any("runtime reached 127.0.0.1:9233" in str((item or {}).get("canonicalPromptIdentity") or "").lower() for item in fact_items),
        "Temporal fact items should include the runtime connectivity item",
        failures,
    )
    binding = core.build_ordinary_turn_answer_binding(
        {"route": {"primaryEvidenceFamily": "current_runtime_snapshot", "questionPosture": "current_state"}},
        runtime=runtime,
        backvoice_consult=consult,
    )
    expect(
        str(binding.get("answerBindingMode") or "") == "current_self_runtime",
        "Temporal self-runtime turn should bind as current_self_runtime",
        failures,
    )
    runtime["ordinaryTurnAnswerBinding"] = binding
    lines = core.render_ordinary_turn_answer_binding_context_lines(runtime)
    joined = "\n".join(lines).lower()
    expect("current self-runtime fact: entity=temporal" in joined, "Temporal answer binding should expose the temporal entity", failures)
    expect("current self-runtime item 1:" in joined, "Temporal answer binding should render separate temporal items", failures)
    expect("identity=temporal runtime reached 127.0.0.1:9233 in namespace default." in joined, "Temporal answer binding should keep full runtime identity text", failures)
    preferred_without_consult = core.build_preferred_current_self_runtime_answer(runtime, backvoice_consult=None)
    expect(core.coerce_text(preferred_without_consult.get("entityLabel")) == "Temporal", "Temporal preferred answer should still bind without accepted backvoice", failures)
    expect(not core.coerce_text(preferred_without_consult.get("consultSummary")), "Temporal preferred answer should not invent consult summary when consult is absent", failures)
    runtime["preferredCurrentSelfRuntimeAnswer"] = core.build_preferred_current_self_runtime_answer(runtime, backvoice_consult=consult)
    runtime = core.apply_self_answer_surface_runtime_state(runtime, backvoice_consult=consult)
    explanation = runtime.get("currentSelfRuntimeExplanation") if isinstance(runtime.get("currentSelfRuntimeExplanation"), dict) else {}
    expect(core.coerce_text(explanation.get("currentTemporalPosture")) == "due_now", "Runtime explanation should expose the current posture", failures)
    expect(core.coerce_int(explanation.get("trackedIntentCount")) == 5, "Runtime explanation should expose tracked mirror entry count", failures)
    expect(core.coerce_int(explanation.get("staleWorkflowCount")) == 1, "Runtime explanation should expose stale mirror count", failures)
    expect(core.coerce_int(explanation.get("errorWorkflowCount")) == 1, "Runtime explanation should expose error mirror count", failures)
    detailed_answer = core.render_detailed_current_self_runtime_answer(explanation)
    expect("Current Temporal runtime/orchestration status for me:" in detailed_answer, "Detailed runtime answer should use the structured explanation surface", failures)
    expect("Mirror workflow health:" in detailed_answer, "Detailed runtime answer should expose mirror health breakdown", failures)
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
                    "reasoning": "temporal self-runtime introspection selftest",
                    "suppressed_triggers": [],
                }
            ),
            "turnMode": "interactive_execute",
            "contextSliceIds": ["base", "awareness_self"],
            "backvoiceRequirement": {"required": True, "reason": "ordinary_turn:self_identity"},
            "rolloutMode": "cutover",
        }
    )
    prompt_context = core.build_turn_prompt_context(
        {
            "turnId": "turn-temporal",
            "sessionKey": "agent:main:test",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "promptPreview": "do you know what temporal is currently doing for you?",
            "planSummary": "do you know what temporal is currently doing for you?",
            "nextAction": "answer the user directly",
        },
        [],
        [],
        {},
        {"identitySummary": "ME-ANNA is one organism."},
        [],
        [],
        runtime=runtime,
        route_result=route_result,
    )
    context_sections = prompt_context.get("contextSections") if isinstance(prompt_context.get("contextSections"), list) else []
    route_section = next((item for item in context_sections if isinstance(item, dict) and core.coerce_text(item.get("key")) == "route_driven"), {})
    route_compact = core.coerce_text(route_section.get("compactText"))
    lowered_route_compact = route_compact.lower()
    expect("self runtime report" in lowered_route_compact, "route-driven compact text should be contract-driven for self-runtime turns", failures)
    expect("temporal" in lowered_route_compact, "route-driven compact text should name Temporal rather than hardcoding 11D", failures)
    expect("do not deny the bound fact" in lowered_route_compact, "route-driven compact text should include the contract-driven no-denial rule", failures)

    if failures:
        raise SystemExit("FAIL temporal_self_runtime_introspection_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_self_runtime_introspection_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
