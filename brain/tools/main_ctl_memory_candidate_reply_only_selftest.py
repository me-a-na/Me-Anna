#!/usr/bin/env python3
from __future__ import annotations

import me_anna_ctl_core as core


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    candidate = (
        'The exact visible ME-ANNA answer at answer-offset 100 was: "ME-ANNA seed answer 45". '
        "Those are exact visible-ledger records, not a summary."
    )
    for family in (
        "historical_plus_current_split",
        "previous_answer_audit",
        "history_recall",
        "exact_visible_memory_lookup",
        "self_reflective_change_request",
        "self_planning_followup",
        "self_design_recommendation",
        "execution_planning",
        "advisory_plan",
        "implementation_plan",
        "self_doctrine_planning_followup",
    ):
        runtime = {
            "turnUnderstandingContract": {
                "available": True,
                "contractId": f"test_contract_{family}",
                "turnId": "test_turn_memory_candidate_reply_only",
                "semanticFamily": family,
                "frameSource": "main_ctl_shadow_authoritative",
                "answerSeed": {
                    "candidateVisibleAnswer": candidate,
                    "failClosedNotice": candidate,
                },
            },
            "turnUnderstandingRolloutMeta": {
                "rolloutMode": "authoritative",
                "authoritativeSource": "main_ctl_shadow",
            },
        }
        require(core.committed_main_ctl_controller_truth_turn(runtime), f"{family} must be treated as committed Main/CTL controller-truth output", failures)
        require(core.main_ctl_controller_truth_candidate_reply_only(runtime) == candidate, f"{family} must deliver the committed candidate as controllerReplyOnly", failures)
        direct_reply, _surface = core.build_controller_direct_self_reply(runtime, "what exactly did you say 100 turns ago?")
        require(not direct_reply, f"{family} must not fall through to direct self fastpath rendering", failures)
    shadow = {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS"},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_planning_followup",
            "primaryQuestion": "Can ME-ANNA devise a plan for each change?",
            "answerScope": "Produce the bounded plan.",
            "candidateVisibleAnswer": candidate,
        },
    }
    require(
        core.main_ctl_shadow_authoritative_candidate_family({"semanticOwnerMode": "main_ctl_authoritative"}, shadow) == "self_planning_followup",
        "self_planning_followup must be an allowed Main/CTL authoritative candidate family",
        failures,
    )
    override = core.build_main_ctl_authoritative_contract_override(
        {
            "available": True,
            "contractId": "baseline",
            "turnId": "test_turn_self_plan_bridge",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {"mustStayAbout": "legacy ordinary plan path"},
        },
        shadow,
        prompt_text="can you devise a plan for each of you listed changes?",
    )
    require(override.get("semanticFamily") == "self_planning_followup", "self planning bridge must commit the Main/CTL family", failures)
    require(
        ((override.get("answerSeed") or {}) if isinstance(override.get("answerSeed"), dict) else {}).get("candidateVisibleAnswer") == candidate,
        "self planning bridge must preserve the Main/CTL candidate answer",
        failures,
    )
    execution_shadow = {
        **shadow,
        "mainCtlDecision": {
            **shadow["mainCtlDecision"],
            "semanticFamily": "execution_planning",
        },
    }
    execution_override = core.build_main_ctl_authoritative_contract_override(
        {
            "available": True,
            "contractId": "baseline_execution",
            "turnId": "test_turn_execution_plan_bridge",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {"mustStayAbout": "legacy ordinary plan path"},
        },
        execution_shadow,
        prompt_text="devise a plan",
    )
    require(execution_override.get("semanticFamily") == "execution_planning", "execution_planning bridge must commit the Main/CTL family", failures)
    require(
        ((execution_override.get("answerSeed") or {}) if isinstance(execution_override.get("answerSeed"), dict) else {}).get("candidateVisibleAnswer") == candidate,
        "execution_planning bridge must preserve the Main/CTL candidate answer",
        failures,
    )
    generic_shadow = {
        **shadow,
        "mainCtlDecision": {
            **shadow["mainCtlDecision"],
            "semanticFamily": "self_doctrine_planning_followup",
        },
    }
    require(
        core.main_ctl_shadow_authoritative_candidate_family({"semanticOwnerMode": "main_ctl_authoritative"}, generic_shadow) == "self_doctrine_planning_followup",
        "candidate-bearing Main/CTL families should commit through the generic candidate bridge",
        failures,
    )
    generic_override = core.build_main_ctl_authoritative_contract_override(
        {
            "available": True,
            "contractId": "baseline_generic",
            "turnId": "test_turn_generic_candidate_bridge",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {"mustStayAbout": "legacy ordinary plan path"},
        },
        generic_shadow,
        prompt_text="devise a plan",
    )
    require(generic_override.get("semanticFamily") == "self_doctrine_planning_followup", "generic candidate bridge must commit the structured family", failures)
    require(
        ((generic_override.get("answerSeed") or {}) if isinstance(generic_override.get("answerSeed"), dict) else {}).get("candidateVisibleAnswer") == candidate,
        "generic candidate bridge must preserve the Main/CTL candidate answer",
        failures,
    )
    limited_shadow = {
        **shadow,
        "mainCtlDecision": {
            **shadow["mainCtlDecision"],
            "semanticFamily": "self_mission_aligned_update_planning",
            "frameBinding": {"answerDisposition": "answer_with_limitation"},
            "unresolvedRequiredEvidence": [
                "implementation/code truth surface needed for code-specific findings"
            ],
            "answerClaimLedger": [
                {
                    "claimId": "claim_1",
                    "claimText": "This is a bounded plan, not a code-inspection result.",
                    "status": "supported",
                    "allowedIfUnsupported": False,
                }
            ],
        },
    }
    require(
        core.main_ctl_shadow_authoritative_candidate_family({"semanticOwnerMode": "main_ctl_authoritative"}, limited_shadow) == "self_mission_aligned_update_planning",
        "answer_with_limitation candidates must bridge when unresolved evidence is disclosed as a boundary",
        failures,
    )
    unsupported_shadow = {
        **limited_shadow,
        "mainCtlDecision": {
            **limited_shadow["mainCtlDecision"],
            "answerClaimLedger": [
                {
                    "claimId": "claim_unsupported",
                    "claimText": "I inspected the code.",
                    "status": "unsupported",
                    "allowedIfUnsupported": False,
                }
            ],
        },
    }
    require(
        not core.main_ctl_shadow_authoritative_candidate_family({"semanticOwnerMode": "main_ctl_authoritative"}, unsupported_shadow),
        "answer_with_limitation must not bridge unsupported required claims",
        failures,
    )
    checkin_candidate = "Hey. I am here, present, and functioning in a bounded way."
    checkin_shadow = {
        **shadow,
        "mainCtlDecision": {
            **shadow["mainCtlDecision"],
            "semanticFamily": "self_state_checkin",
            "requiredSurfaceClass": "canonical_self_truth_with_turn_orientation",
            "candidateVisibleAnswer": checkin_candidate,
            "answerClaimLedger": [
                {
                    "claimId": "claim_1",
                    "claimText": "The answer should be a simple status check-in, not a deep internal-state report.",
                    "inventoryFieldRef": "canonicalName.nameMeaningSummary",
                    "status": "supported",
                },
                {
                    "claimId": "claim_2",
                    "claimText": "The visible answer should use short paragraphs.",
                    "status": "supported",
                },
            ],
        },
    }
    require(
        core.main_ctl_shadow_bridge_family(checkin_shadow["mainCtlDecision"]) == "self_state_checkin",
        "claim-ledger refs must not reclassify a status check-in as name_doctrine",
        failures,
    )
    checkin_override = core.build_main_ctl_authoritative_contract_override(
        {
            "available": True,
            "contractId": "baseline_checkin",
            "turnId": "test_turn_status_checkin_bridge",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {"mustStayAbout": "legacy check-in path"},
        },
        checkin_shadow,
        prompt_text="hey me-anna, how are you?",
    )
    require(checkin_override.get("semanticFamily") == "self_state_checkin", "status check-in bridge must preserve the Main/CTL family", failures)
    checkin_runtime = {
        "turnUnderstandingContract": checkin_override,
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "main_ctl_shadow",
        },
    }
    require(
        core.main_ctl_controller_truth_candidate_reply_only(checkin_runtime) == checkin_candidate,
        "status check-in must deliver candidateVisibleAnswer, not claim-ledger obligations",
        failures,
    )
    if failures:
        raise SystemExit("FAIL main_ctl_memory_candidate_reply_only_selftest\n- " + "\n- ".join(failures))
    print("PASS main_ctl_memory_candidate_reply_only_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
