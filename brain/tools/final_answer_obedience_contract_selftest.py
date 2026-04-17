#!/usr/bin/env python3
"""Focused selftest for final answer-obedience contract building."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def current_fact(fact_type: str, entity_type: str, entity_id: str, entity_label: str, summary: str, **extra) -> dict:
    return {
        "factType": fact_type,
        "entityType": entity_type,
        "entityId": entity_id,
        "entityLabel": entity_label,
        "summary": summary,
        "factValueSummary": extra.get("factValueSummary", summary),
        "truthRefs": extra.get("truthRefs", ["turn-state:selftest"]),
        **extra,
    }


def base_runtime(binding_mode: str, *, current_facts: list[dict] | None = None, historical_facts: list[dict] | None = None, surface_class: str = "", surface_id: str = "", surface_summary: str = "", family: str = "") -> dict:
    return {
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding" if binding_mode not in {"historical_only", "historical_plus_current_split", "ambiguous_history_reference"} else "provenance_answer_binding",
            "answerBindingMode": binding_mode,
            "boundCurrentFacts": current_facts or [],
            "boundHistoricalFacts": historical_facts or [],
            "requiredAnswerSections": ["Historical", "Current"] if binding_mode == "historical_plus_current_split" else ["Historical"] if binding_mode == "historical_only" else ["Ambiguity"] if binding_mode == "ambiguous_history_reference" else [],
            "summary": binding_mode,
        },
        "selfRoutingShadow": {"interpretationFamily": family},
        "selfAnswerSurfaceClass": surface_class,
        "selfAnswerSurfaceId": surface_id,
        "selfAnswerSurfaceSummary": surface_summary,
        "foregroundFocusState": {"activeReferentId": surface_id, "activeReferentKind": "proposal" if binding_mode == "current_proposal_object" else "self_state"},
        "preferredCurrentSelfRuntimeAnswer": {"entityId": "temporal_orchestration", "entityLabel": "Temporal", "factSummary": "Temporal mirror scaffold tracks active intents."},
        "preferredCurrentSelfTopologyAnswer": {"entityId": "11d_learning", "entityLabel": "11D", "factSummary": "11D is the learning/noticing/proposal organ."},
        "preferredCurrentSelfIdentityAnswer": {"entityId": "me_anna_identity_current", "entityLabel": "ME-ANNA", "factSummary": "ME-ANNA is one bounded operator-facing self."},
        "preferredCurrentMissionAnswer": {"entityId": "mission_posture_current", "entityLabel": "repair_recovery", "factSummary": "Repair or recovery pressure currently outranks growth work."},
        "preferredCurrentOperatorRelationshipAnswer": {"entityId": "operator_relationship_current", "entityLabel": "operator relationship", "factSummary": "Operator relationship remains bounded and controller-owned."},
        "preferredCurrentUncertaintyAnswer": {"entityId": "uncertainty_current", "entityLabel": "uncertainty", "factSummary": "Current uncertainty is explicit and bounded."},
        "preferredCurrentSelfUpdateAnswer": {"entityId": "self_update_current", "entityLabel": "self update", "factSummary": "Current self-update remains bound and stable."},
        "selfTopicAnchor": {"topicId": surface_id, "topicClass": surface_class.replace("current_", ""), "surfaceClass": surface_class, "summary": surface_summary, "truthRefs": ["turn-state:selftest"]},
    }


def main() -> int:
    failures: list[str] = []

    proposal_runtime = base_runtime(
        "current_proposal_object",
        current_facts=[
            current_fact(
                "proposal_object",
                "proposal_object",
                "proposal-approved-external-source-expansion-cd93ae2960be",
                "approved external source expansion",
                "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                approvalBoundary="explicit_external_source_approval_required_before_non_local_world_sensing",
            )
        ],
        surface_class="current_proposal_object",
        surface_id="proposal-approved-external-source-expansion-cd93ae2960be",
        surface_summary="approved external source expansion",
        family="self_proposal_continuation",
    )
    proposal_contract = core.build_final_answer_obedience_contract(proposal_runtime)
    expect(proposal_contract["available"], "proposal contract should be available", failures)
    expect(proposal_contract["requiredScopeClass"] == "proposal_decision_or_drilldown", "proposal contract should use proposal scope", failures)
    expect("generic_planning" in proposal_contract["forbiddenDriftClasses"], "proposal contract should forbid generic planning", failures)
    expect("generic_blocker_prioritization" in proposal_contract["forbiddenDriftClasses"], "proposal contract should forbid blocker prioritization drift", failures)
    expect("bound proposal" in proposal_contract["contextInstruction"].lower() or "bound proposal" in proposal_contract["summary"].lower() or "proposal" in proposal_contract["contextInstruction"].lower(), "proposal contract should produce proposal-owned instruction", failures)

    self_update_runtime = base_runtime(
        "current_self_update",
        current_facts=[
            current_fact(
                "self_update_fact",
                "self_update",
                "self_update_current",
                "self update",
                "Current self-update remains bound and stable.",
            )
        ],
        surface_class="current_self_update",
        surface_id="self_update_current",
        surface_summary="current self update",
        family="self_update_awareness",
    )
    self_update_contract = core.build_final_answer_obedience_contract(self_update_runtime)
    expect(self_update_contract["requiredScopeClass"] == "self_update_report_or_prioritization", "self-update contract should use self-update scope", failures)
    expect("proposal_leak" in self_update_contract["forbiddenDriftClasses"], "self-update contract should forbid proposal leak", failures)

    runtime_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "current_self_runtime",
            current_facts=[
                current_fact(
                    "self_runtime_fact",
                    "self_runtime",
                    "temporal_orchestration",
                    "Temporal",
                    "Temporal mirror scaffold tracks active intents.",
                )
            ],
            surface_class="current_self_runtime",
            surface_id="temporal_orchestration",
            surface_summary="Temporal mirror scaffold tracks active intents.",
            family="self_runtime_introspection",
        )
    )
    expect(runtime_contract["requiredScopeClass"] == "self_runtime_report", "runtime contract should use runtime scope", failures)
    expect("false_absence" in runtime_contract["forbiddenDriftClasses"], "runtime contract should forbid false absence", failures)

    topology_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "current_self_topology",
            current_facts=[
                current_fact(
                    "self_topology_fact",
                    "self_topology",
                    "11d_learning",
                    "11D",
                    "11D is the learning/noticing/proposal organ.",
                )
            ],
            surface_class="current_self_topology",
            surface_id="11d_learning",
            surface_summary="11D is the learning/noticing/proposal organ.",
            family="self_runtime_introspection",
        )
    )
    expect(topology_contract["requiredScopeClass"] == "self_topology_report", "topology contract should use topology scope", failures)

    identity_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "current_self_identity",
            current_facts=[
                current_fact(
                    "identity_fact",
                    "identity_doctrine",
                    "me_anna_identity_current",
                    "ME-ANNA",
                    "ME-ANNA is one bounded operator-facing self.",
                )
            ],
            surface_class="current_self_identity",
            surface_id="me_anna_identity_current",
            surface_summary="ME-ANNA is one bounded operator-facing self.",
            family="route_inherit",
        )
    )
    expect(identity_contract["requiredScopeClass"] == "self_identity_report", "identity contract should use identity scope", failures)
    expect("provider_persona" in identity_contract["forbiddenDriftClasses"], "identity contract should forbid provider persona drift", failures)

    mission_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "current_mission_posture",
            current_facts=[
                current_fact(
                    "mission_posture_fact",
                    "mission_posture",
                    "mission_posture_current",
                    "repair_recovery",
                    "Repair or recovery pressure currently outranks growth work.",
                )
            ],
            surface_class="current_mission_posture",
            surface_id="mission_posture_current",
            surface_summary="Repair or recovery pressure currently outranks growth work.",
            family="route_inherit",
        )
    )
    expect(mission_contract["requiredScopeClass"] == "mission_posture_report", "mission contract should use mission scope", failures)
    expect("proposal_carry_leak" in mission_contract["forbiddenDriftClasses"], "mission contract should forbid proposal carry leak", failures)

    historical_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "historical_only",
            historical_facts=[
                current_fact(
                    "operator_message",
                    "operator_message",
                    "msg-1",
                    "historical operator message",
                    "The operator previously asked a historical question.",
                )
            ],
            surface_class="none",
            surface_id="",
            surface_summary="",
            family="route_inherit",
        )
    )
    expect(historical_contract["requiredScopeClass"] == "historical_evidence_report", "historical contract should use historical evidence scope", failures)
    expect(historical_contract["requiredAnswerSections"] == ["Historical"], "historical contract should require Historical section", failures)

    split_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "historical_plus_current_split",
            historical_facts=[
                current_fact(
                    "operator_message",
                    "operator_message",
                    "msg-2",
                    "historical operator message",
                    "Historical message summary.",
                )
            ],
            current_facts=[
                current_fact(
                    "proposal_object",
                    "proposal_object",
                    "proposal-memory-compression-upgrade-e4cb32e77554",
                    "memory compression upgrade",
                    "Research bounded compression before live memory change.",
                )
            ],
            surface_class="current_proposal_object",
            surface_id="proposal-memory-compression-upgrade-e4cb32e77554",
            surface_summary="memory compression upgrade",
            family="self_proposal_continuation",
        )
    )
    expect(split_contract["requiredScopeClass"] == "historical_plus_current_split_report", "split contract should use split scope", failures)
    expect(split_contract["requiredAnswerSections"] == ["Historical", "Current"], "split contract should keep required split sections", failures)

    ambiguity_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "ambiguous_history_reference",
            surface_class="none",
            surface_id="",
            surface_summary="",
            family="route_inherit",
        )
    )
    expect(ambiguity_contract["requiredScopeClass"] == "ambiguity_acknowledgement", "ambiguity contract should use ambiguity scope", failures)
    expect("fake_concrete_resolution" in ambiguity_contract["forbiddenDriftClasses"], "ambiguity contract should forbid fake concrete resolution", failures)

    unbound_contract = core.build_final_answer_obedience_contract(
        base_runtime(
            "none",
            surface_class="self_turn_unbound",
            surface_id="",
            surface_summary="",
            family="same_self_followup",
        )
    )
    expect(unbound_contract["requiredScopeClass"] == "unbound_fail_closed", "unbound contract should fail closed", failures)

    if failures:
        raise SystemExit("FAIL final_answer_obedience_contract_selftest\n- " + "\n- ".join(failures))
    print("PASS final_answer_obedience_contract_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
