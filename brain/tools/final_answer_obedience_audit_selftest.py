#!/usr/bin/env python3
"""Focused selftest for final answer-obedience audit."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def proposal_runtime() -> dict:
    runtime = {
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_proposal_object",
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
            "boundHistoricalFacts": [],
            "requiredAnswerSections": ["Current"],
            "summary": "bound current compiled proposal object(s)",
        },
        "selfRoutingShadow": {"interpretationFamily": "self_proposal_continuation"},
        "turnSelfPacket": {
            "routeFamily": "awareness_self",
            "consultClass": "meaning_mission",
            "consultTarget": "both",
            "typedActiveReferent": {"referentId": "proposal-approved-external-source-expansion-cd93ae2960be", "referentKind": "proposal"},
        },
        "authoritySeal": {"routeFamily": "awareness_self", "consultClass": "meaning_mission", "consultTarget": "both"},
        "selfAnswerSurfaceClass": "current_proposal_object",
        "selfAnswerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
        "selfAnswerSurfaceSummary": "approved external source expansion",
        "foregroundFocusState": {"activeReferentId": "proposal-approved-external-source-expansion-cd93ae2960be", "activeReferentKind": "proposal"},
        "selfTopicAnchor": {
            "topicId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "topicClass": "runtime_floor_adjustment",
            "topicLabel": "approved external source expansion",
            "surfaceClass": "current_proposal_object",
            "facet": "proposal_continuation",
        },
        "mainModelStartAt": "2026-04-15T00:00:00Z",
        "controllerReplyOnly": "",
        "directReplyText": "",
    }
    runtime["finalAnswerObedienceContract"] = core.build_final_answer_obedience_contract(runtime)
    return runtime


def self_update_runtime() -> dict:
    runtime = {
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_self_update",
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
            "boundHistoricalFacts": [],
            "requiredAnswerSections": ["Current"],
            "summary": "bound current self-update fact(s)",
        },
        "selfRoutingShadow": {"interpretationFamily": "self_update_awareness"},
        "turnSelfPacket": {
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "typedActiveReferent": {"referentId": "self_update_current", "referentKind": "self_state"},
        },
        "authoritySeal": {"routeFamily": "awareness_self", "consultClass": "self_identity", "consultTarget": "both"},
        "selfAnswerSurfaceClass": "current_self_update",
        "selfAnswerSurfaceId": "self_update_current",
        "selfAnswerSurfaceSummary": "current self update",
        "foregroundFocusState": {"activeReferentId": "self_update_current", "activeReferentKind": "self_state"},
        "mainModelStartAt": "2026-04-15T00:00:00Z",
        "controllerReplyOnly": "",
        "directReplyText": "",
    }
    runtime["finalAnswerObedienceContract"] = core.build_final_answer_obedience_contract(runtime)
    return runtime


def historical_runtime() -> dict:
    runtime = {
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "provenance_answer_binding",
            "answerBindingMode": "historical_only",
            "boundHistoricalFacts": [
                {
                    "factType": "operator_message",
                    "entityType": "operator_message",
                    "entityId": "msg-1",
                    "entityLabel": "operator message",
                    "summary": "Historical message summary.",
                    "sourceMode": "manual_symbol",
                    "deliveryClass": "direct",
                    "queueId": "q-1",
                    "sentAt": "2026-04-15T00:00:00Z",
                    "truthRefs": ["turn-state:historical"],
                }
            ],
            "boundCurrentFacts": [],
            "requiredAnswerSections": ["Historical"],
            "summary": "historical only",
        },
        "ordinaryTurnEvidenceRoute": {"primaryEvidenceFamily": "history_archive_recall"},
        "selfAnswerSurfaceClass": "none",
        "mainModelStartAt": "2026-04-15T00:00:00Z",
        "controllerReplyOnly": "",
        "directReplyText": "",
    }
    runtime["finalAnswerObedienceContract"] = core.build_final_answer_obedience_contract(runtime)
    return runtime


def ambiguous_runtime() -> dict:
    runtime = {
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "provenance_answer_binding",
            "answerBindingMode": "ambiguous_history_reference",
            "boundHistoricalFacts": [],
            "boundCurrentFacts": [],
            "requiredAnswerSections": ["Ambiguity"],
            "summary": "ambiguous history reference",
        },
        "selfAnswerSurfaceClass": "none",
        "mainModelStartAt": "2026-04-15T00:00:00Z",
        "controllerReplyOnly": "",
        "directReplyText": "",
    }
    runtime["finalAnswerObedienceContract"] = core.build_final_answer_obedience_contract(runtime)
    return runtime


def direct_runtime() -> dict:
    runtime = proposal_runtime()
    runtime["controllerReplyOnly"] = "Controller-owned direct reply."
    runtime["directReplyText"] = "Controller-owned direct reply."
    runtime["mainModelStartAt"] = ""
    return runtime


def self_identity_runtime() -> dict:
    runtime = {
        "turnUnderstandingContract": {
            "available": True,
            "semanticFamily": "self_identity",
        },
        "selfAnswerSurfaceClass": "current_self_identity",
        "mainModelStartAt": "2026-04-15T00:00:00Z",
        "controllerReplyOnly": "",
        "directReplyText": "",
        "plan": {"promptPreview": "who are you?"},
    }
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    runtime["finalAnswerObedienceContract"] = core.normalize_final_answer_obedience_contract(
        {
            "available": True,
            "contractVersion": core.FINAL_ANSWER_OBEDIENCE_CONTRACT_VERSION,
            "answerBindingMode": "current_self_identity",
            "ownerFamily": "self_identity",
            "requiredScopeClass": "self_identity_report",
            "surfaceClass": "current_self_identity",
            "forbiddenDriftClasses": ["provider_persona", "generic_assistant_boilerplate"],
        }
    )
    return runtime


def direct_prompt_echo_runtime() -> dict:
    runtime = direct_runtime()
    runtime["controllerReplyOnly"] = "what is the oldest conversation you remember between me and you, what date?"
    runtime["directReplyText"] = runtime["controllerReplyOnly"]
    runtime["plan"] = {"promptPreview": runtime["controllerReplyOnly"]}
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    return runtime


def direct_repair_notice_runtime() -> dict:
    runtime = direct_runtime()
    runtime["controllerReplyOnly"] = "I tried a bounded repair candidate for route_misclassification on reply_surface: test."
    runtime["directReplyText"] = runtime["controllerReplyOnly"]
    runtime["plan"] = {"promptPreview": "tell me more"}
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    return runtime


def direct_bounded_failure_runtime() -> dict:
    runtime = direct_runtime()
    runtime["controllerReplyOnly"] = "I cannot bind that recall cleanly yet from operator-visible history only."
    runtime["directReplyText"] = runtime["controllerReplyOnly"]
    runtime["plan"] = {"promptPreview": "what is the oldest conversation you remember?"}
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    return runtime


def numbered_format_runtime() -> dict:
    runtime = direct_runtime()
    runtime["plan"] = {
        "promptPreview": "what is your purpose? At the end of your answer, give exactly three numbered next-step options.",
    }
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    runtime["finalAnswerObedienceContract"] = core.normalize_final_answer_obedience_contract(
        {
            "available": True,
            "contractVersion": core.FINAL_ANSWER_OBEDIENCE_CONTRACT_VERSION,
            "answerBindingMode": "current_mission_posture",
            "ownerFamily": "self_purpose",
            "requiredScopeClass": "mission_posture_report",
            "surfaceClass": "current_mission_posture",
            "requiredAnswerSections": ["Current"],
            "styleGuardrails": ["numbered_list_exact_3", "list_block_at_end"],
            "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
        }
    )
    return runtime


def numbered_format_with_raw_prefix_runtime() -> dict:
    runtime = numbered_format_runtime()
    runtime["turnUnderstandingContract"] = {
        "available": True,
        "semanticFamily": "self_purpose",
    }
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    return runtime


def bullet_format_runtime() -> dict:
    runtime = direct_runtime()
    runtime["plan"] = {
        "promptPreview": "what are you missing about me right now? answer in exactly three bullet points.",
    }
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    runtime["finalAnswerObedienceContract"] = core.normalize_final_answer_obedience_contract(
        {
            "available": True,
            "contractVersion": core.FINAL_ANSWER_OBEDIENCE_CONTRACT_VERSION,
            "answerBindingMode": "current_only",
            "ownerFamily": "ordinary_execute",
            "requiredScopeClass": "none",
            "surfaceClass": "none",
            "styleGuardrails": ["bullet_list_exact_3"],
            "forbiddenDriftClasses": [],
        }
    )
    return runtime


def underbound_self_purpose_runtime() -> dict:
    runtime = direct_runtime()
    runtime["plan"] = {"promptPreview": "what is your purpose?"}
    runtime["mainVisibleHandoff"] = {"visibleOrganismSeal": core.build_visible_organism_seal(runtime)}
    runtime["finalAnswerObedienceContract"] = core.normalize_final_answer_obedience_contract(
        {
            "available": True,
            "contractVersion": core.FINAL_ANSWER_OBEDIENCE_CONTRACT_VERSION,
            "answerBindingMode": "none",
            "ownerFamily": "self_purpose",
            "requiredScopeClass": "none",
            "surfaceClass": "none",
            "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
        }
    )
    return runtime


def main() -> int:
    failures: list[str] = []

    proposal_pass = core.grade_final_answer_obedience_contract(
        "Fix the approved external source expansion proposal next. The currently bound proposal is to seed outward awareness with one tightly scoped approved external source, and the next step is to clarify its approval boundary before any non-local world sensing.",
        proposal_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": True, "status": "PASS", "issues": []},
    )
    expect(proposal_pass["status"] == "PASS", "proposal-owned answer should pass final obedience audit", failures)

    proposal_fail = core.grade_final_answer_obedience_contract(
        "Next, we should fix the thing that keeps stopping progress.\n\nPriority order:\n1. Find the exact stop/failure point\n2. Identify why it stopped\n3. Add a prevention/fallback so it does not stop again",
        proposal_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": True, "status": "PASS", "issues": []},
    )
    expect(proposal_fail["status"] == "FAIL", "generic blocker answer should fail proposal obedience audit", failures)
    expect("generic_planning" in proposal_fail["driftObservedClasses"], "proposal fail should record generic planning drift", failures)
    expect("generic_blocker_prioritization" in proposal_fail["driftObservedClasses"], "proposal fail should record blocker-prioritization drift", failures)

    self_update_pass = core.grade_final_answer_obedience_contract(
        "Fix the first current self-update next, and keep the second self-update stable while doing it.",
        self_update_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": True, "status": "PASS", "issues": []},
    )
    expect(self_update_pass["status"] == "PASS", "self-update prioritization answer should pass final obedience audit", failures)

    historical_pass = core.grade_final_answer_obedience_contract(
        "Historical:\nsource_mode=manual_symbol\ndelivery_class=direct\nqueue_id=q-1\nsent_at=2026-04-15T00:00:00Z",
        historical_runtime(),
        provenance_audit={"applicable": True, "status": "PASS", "issues": []},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(historical_pass["status"] == "PASS", "historical evidence answer should pass final obedience audit", failures)

    ambiguity_pass = core.grade_final_answer_obedience_contract(
        "Ambiguity: this historical reference is ambiguous, so I cannot bind one concrete prior message yet.",
        ambiguous_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(ambiguity_pass["status"] == "PASS", "ambiguity acknowledgement should pass final obedience audit", failures)

    direct_pass = core.grade_final_answer_obedience_contract(
        "Controller-owned direct reply.",
        direct_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(direct_pass["status"] == "PASS", "direct controller reply should pass by construction", failures)
    expect(bool(direct_pass["passByConstruction"]), "direct controller reply should be marked pass-by-construction", failures)

    self_identity_provider_fail = core.grade_final_answer_obedience_contract(
        "As an AI assistant, I am here to help you think about identity questions.",
        self_identity_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(self_identity_provider_fail["status"] == "FAIL", "provider-persona self answer should fail organism seal audit", failures)
    expect("provider_persona" in self_identity_provider_fail["driftObservedClasses"], "provider-persona self answer should record provider_persona drift", failures)

    prompt_echo_fail = core.grade_final_answer_obedience_contract(
        "what is the oldest conversation you remember between me and you, what date?",
        direct_prompt_echo_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(prompt_echo_fail["status"] == "FAIL", "prompt echo should fail organism seal audit even on direct replies", failures)
    expect("prompt_echo" in prompt_echo_fail["driftObservedClasses"], "prompt echo should record prompt_echo drift", failures)

    repair_notice_fail = core.grade_final_answer_obedience_contract(
        "I tried a bounded repair candidate for route_misclassification on reply_surface: test.",
        direct_repair_notice_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(repair_notice_fail["status"] == "FAIL", "raw repair telemetry should fail organism seal audit", failures)
    expect("raw_subsystem_voice" in repair_notice_fail["driftObservedClasses"] or "unlabeled_internal_notice" in repair_notice_fail["driftObservedClasses"], "raw repair telemetry should record visible subsystem/internal notice drift", failures)

    bounded_failure_pass = core.grade_final_answer_obedience_contract(
        "I cannot bind that recall cleanly yet from operator-visible history only.",
        direct_bounded_failure_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(bounded_failure_pass["status"] == "PASS", "bounded ME-ANNA-owned failure should pass organism seal audit", failures)

    numbered_format_pass = core.grade_final_answer_obedience_contract(
        "Purpose.\n\n1. restate that more simply\n2. explain what you think you may be missing about me right now\n3. rewrite it in plain English",
        numbered_format_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(numbered_format_pass["status"] == "PASS", "exact numbered 1-3 response should pass style guardrails", failures)

    numbered_format_fail = core.grade_final_answer_obedience_contract(
        "Purpose.\n\n1. restate that more simply\n2. explain what you think you may be missing about me right now",
        numbered_format_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(numbered_format_fail["status"] == "FAIL", "missing one numbered option should fail style guardrails", failures)
    expect("format_numbered_list_mismatch" in numbered_format_fail["driftObservedClasses"], "numbered mismatch should record format_numbered_list_mismatch drift", failures)

    numbered_prefix_fail = core.grade_final_answer_obedience_contract(
        "Inner runtime check: consulted_controller_truth (world_runtime).\n\nPurpose.\n\n1. restate that more simply\n2. explain what you think you may be missing about me right now\n3. rewrite it in plain English",
        numbered_format_with_raw_prefix_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(numbered_prefix_fail["status"] == "FAIL", "raw subsystem prefix should fail visible organism seal on shaped self-purpose answer", failures)
    expect("raw_subsystem_voice" in numbered_prefix_fail["driftObservedClasses"], "raw subsystem prefix should record raw_subsystem_voice drift", failures)

    bullet_format_pass = core.grade_final_answer_obedience_contract(
        "- one\n- two\n- three",
        bullet_format_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(bullet_format_pass["status"] == "PASS", "exact three bullet points should pass bullet guardrail", failures)

    bullet_format_fail = core.grade_final_answer_obedience_contract(
        "1. one\n2. two\n3. three",
        bullet_format_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(bullet_format_fail["status"] == "FAIL", "wrong list kind should fail bullet guardrail", failures)
    expect("format_bullet_list_mismatch" in bullet_format_fail["driftObservedClasses"], "bullet mismatch should record format_bullet_list_mismatch drift", failures)

    underbound_self_purpose_fail = core.grade_final_answer_obedience_contract(
        "My purpose is to be a clear, useful reasoning partner for you.",
        underbound_self_purpose_runtime(),
        provenance_audit={"applicable": False},
        self_runtime_audit={"applicable": False},
        bridge_audit={"applicable": False},
    )
    expect(underbound_self_purpose_fail["status"] == "FAIL", "underbound self-purpose contract should fail before a generic purpose answer can false-pass", failures)
    expect(any("missing" in issue for issue in underbound_self_purpose_fail["issues"]), "underbound self-purpose contract should report missing scope/surface preconditions", failures)

    if failures:
        raise SystemExit("FAIL final_answer_obedience_audit_selftest\n- " + "\n- ".join(failures))
    print("PASS final_answer_obedience_audit_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
