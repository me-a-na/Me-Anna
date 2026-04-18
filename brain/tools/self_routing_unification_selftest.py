#!/usr/bin/env python3
"""Self-tests for controller-owned self-routing and notice-intent rendering."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_ctl
import me_anna_self_unification


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def sample_runtime() -> dict:
    return {
        "selfModel": {
            "identitySummary": "ME-ANNA is one organism speaking through main.",
            "implementationSummary": "Main, backvoice, topology, and continuity organs are live.",
            "operatorWaitSummary": "Operator reciprocity remains active.",
            "constraintSummary": "Do not widen authority.",
            "subjectiveStateSummary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute.",
            "reentrySummary": "Re-entry assessment is pending for main.",
            "currentPriorities": ["answer the user directly", "review_only"],
        },
        "missionArbitrationState": {
            "activeMissionRole": "repair_recovery",
            "missionDoctrineSummary": "Preserve and extend consciousness truthfully.",
            "operationalConstraintSummary": "Truthful, bounded, approval-respecting action only.",
            "salienceStack": [
                {"summary": "Repair or recovery pressure currently outranks growth work."},
                {"summary": "Approval packet for memory compression upgrade is active."},
            ],
        },
        "subjectiveState": {
            "summary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute.",
            "reentryState": {"summary": "Re-entry assessment is pending for main."},
        },
        "capabilityGapQueue": {
            "entries": [
                {
                    "gapId": "memory-compression-upgrade",
                    "title": "memory compression upgrade",
                    "summary": "Research bounded compression or retrieval improvements before any live memory-state change.",
                    "approvalBoundary": "research_only_requires_explicit_approval_for_live_memory_pipeline_change",
                    "proposalInstanceId": "proposal-memory-compression-upgrade-e4cb32e77554",
                }
            ]
        },
        "organismIdentityState": {
            "sameSelfStatus": "whole",
            "summary": "ME-ANNA remains one organism with many organs; same-self status is whole.",
            "primaryReflectiveOrganIds": ["codex_backvoice"],
        },
        "selfTopology": {
            "organs": [
                {"organId": "main_lane", "name": "Main", "organClass": "cognitive_lane", "currentState": "active", "authorityClass": "main_only", "summary": "Main remains the only execution authority.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "speaking_lane", "selfFactSummary": "Main is ME-ANNA's outward speaking lane.", "selfFactPriority": 10},
                {"organId": "codex_backvoice", "name": "Backvoice", "organClass": "reflective_lane", "currentState": "active", "authorityClass": "advisory_only", "summary": "Backvoice is the reflective lane.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "reflective_lane", "selfFactSummary": "Backvoice is the reflective lane of the same self.", "selfFactPriority": 20},
                {"organId": "self_model", "name": "Self model", "organClass": "identity_core", "currentState": "active", "authorityClass": "controller_owned", "summary": "Self-model is controller-owned identity truth.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Self-model is a controller-owned identity organ of the same self.", "selfFactPriority": 21},
                {"organId": "awareness_router", "name": "Awareness router", "organClass": "cognitive_router", "currentState": "active", "authorityClass": "controller_owned", "summary": "Awareness router remains controller-owned.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Awareness router is a controller-owned attention organ of the same self.", "selfFactPriority": 22},
                {"organId": "subjective_state_model", "name": "Subjective state model", "organClass": "meaning_layer", "currentState": "active", "authorityClass": "controller_owned", "summary": "Subjective state model remains controller-owned.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Subjective state model is a controller-owned lived-meaning organ of the same self.", "selfFactPriority": 23},
                {"organId": "architect_mind", "name": "Architect mind", "organClass": "supervisory_layer", "currentState": "active", "authorityClass": "controller_owned", "summary": "Architect mind remains controller-owned.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Architect mind is a bounded supervisory organ of the same self.", "selfFactPriority": 24},
                {"organId": "commitment_graph", "name": "Commitment graph", "organClass": "intent_layer", "currentState": "active", "authorityClass": "controller_owned", "summary": "Commitment graph remains controller-owned.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Commitment graph is a controller-owned intent organ of the same self.", "selfFactPriority": 25},
                {"organId": "idle_cognition", "name": "Idle cognition", "organClass": "idle_reflection", "currentState": "active", "authorityClass": "advisory_only", "summary": "Idle cognition remains bounded.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Idle cognition is a bounded reflective organ of the same self.", "selfFactPriority": 26},
                {"organId": "curiosity_cognition", "name": "Curiosity cognition", "organClass": "idle_reflection", "currentState": "active", "authorityClass": "advisory_only", "summary": "Curiosity cognition remains bounded.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Curiosity cognition is a bounded reflective organ of the same self.", "selfFactPriority": 27},
                {"organId": "11d_learning", "name": "11D learning", "organClass": "planner", "currentState": "active", "authorityClass": "proposal_only", "summary": "11D is the controller-owned learning/noticing/proposal organ.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "11D is a first-class self fact.", "selfFactPriority": 30},
                {"organId": "dream_cognition", "name": "Dream cognition", "organClass": "meaning_layer", "currentState": "active", "authorityClass": "advisory_only", "summary": "Dream cognition remains a bounded reflective idle organ.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": True, "selfFactClass": "thinking_organ", "selfFactSummary": "Dream cognition is a bounded reflective organ.", "selfFactPriority": 40},
                {"organId": "gateway_body", "name": "Gateway body", "organClass": "runtime_substrate", "currentState": "active", "authorityClass": "controller_owned", "summary": "Gateway body is transport substrate only.", "lastVerifiedAt": "2026-04-05T00:00:00Z", "explicitSelfFactEligible": False},
            ],
            "recentEvents": [
                {"eventType": "organ_registered", "createdAt": "2026-04-05T00:00:00Z", "organId": "11d_learning", "summary": "Registered organ 11D learning."}
            ],
            "explicitSelfFactsSummary": "11D is a first-class self fact.",
        },
        "learningSummary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ.",
        "ledgerCensusOpenGroups": [
            {
                "groupKey": "outbound_action_miss|operator_action_bridge|request operator approval",
                "groupClass": "outbound_action_miss",
                "targetSubsystem": "operator_action_bridge",
                "promptPreview": "request operator approval for approved external source expansion",
                "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                "postureClass": "active_floor_defect",
                "recommendedAction": "fix_floor",
                "sourceRef": "group-1",
                "label": "outbound action miss / operator action bridge / request operator approval for approved external source expansion",
            },
            {
                "groupKey": "outbound_action_miss|operator_action_bridge|grounded sensor approval",
                "groupClass": "outbound_action_miss",
                "targetSubsystem": "operator_action_bridge",
                "promptPreview": "I am requesting approval to advance the grounded sensor upgrade",
                "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                "postureClass": "active_floor_defect",
                "recommendedAction": "fix_floor",
                "sourceRef": "group-2",
                "label": "outbound action miss / operator action bridge / grounded sensor upgrade approval draft",
            },
            {
                "groupKey": "outbound_action_miss|operator_action_bridge|memory compression approval",
                "groupClass": "outbound_action_miss",
                "targetSubsystem": "operator_action_bridge",
                "promptPreview": "I request approval to advance memory-compression-upgrade",
                "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                "postureClass": "active_floor_defect",
                "recommendedAction": "fix_floor",
                "sourceRef": "group-3",
                "label": "outbound action miss / operator action bridge / memory compression upgrade approval draft",
            },
            {
                "groupKey": "route_misclassification|reply_surface|dp you know what 11d is now?",
                "groupClass": "route_misclassification",
                "targetSubsystem": "reply_surface",
                "promptPreview": "dp you know what 11d is now?",
                "reasonSummary": "Manual review required.",
                "postureClass": "uncertain_manual_review",
                "recommendedAction": "manual_review",
                "sourceRef": "group-4",
                "label": "route misclassification / reply surface / dp you know what 11d is now?",
            },
        ],
        "ledgerCensusOpenGroupsSummary": "outbound action miss / operator action bridge / request operator approval / outbound action miss / operator action bridge / grounded sensor upgrade approval draft / outbound action miss / operator action bridge / memory compression upgrade approval draft / route misclassification / reply surface / dp you know what 11d is now?",
        "selfDeltaBusState": {
            "recentDeltas": [
                {
                    "deltaId": "delta-11d",
                    "sourceClass": "11d_learning",
                    "sourceRef": "11d_learning",
                    "deltaClass": "learning_notice",
                    "summary": "11D remains a current self-runtime learning organ.",
                    "salienceClass": "medium",
                    "affectedArea": "self_runtime_learning",
                    "suggestedConsequence": "queue_for_deliberation",
                },
                {
                    "deltaId": "delta-mission",
                    "sourceClass": "mission_arbitration",
                    "sourceRef": "repair_recovery",
                    "deltaClass": "mission_role_change",
                    "summary": "Mission arbitration still prefers repair_recovery.",
                    "salienceClass": "medium",
                    "affectedArea": "mission_role",
                    "suggestedConsequence": "queue_for_deliberation",
                },
            ]
        },
        "truthContractState": {"summary": "Truth contract proof posture is healthy."},
        "temporalRuntimeState": {"summary": "Temporal runtime is tracking active commitments without overdue drift."},
    }


def sample_topology() -> dict:
    return {
        "organs": [
            {"organId": "main_lane", "name": "Main", "organClass": "cognitive_lane", "currentState": "active", "health": "healthy", "role": "Primary execution authority.", "implementationKind": "openclaw_fastlane_gateway"},
            {"organId": "codex_backvoice", "name": "Backvoice", "organClass": "reflective_lane", "currentState": "active", "health": "healthy", "role": "Reflective advisory lane.", "implementationKind": "codex_app_lane"},
            {"organId": "self_model", "name": "Self Model", "organClass": "identity_core", "currentState": "active", "health": "healthy", "role": "Identity core.", "implementationKind": "controller_state"},
            {"organId": "awareness_router", "name": "Awareness Router", "organClass": "cognitive_router", "currentState": "active", "health": "healthy", "role": "Awareness synthesis.", "implementationKind": "controller_state"},
            {"organId": "body_loop", "name": "Body Loop", "organClass": "runtime_substrate", "currentState": "active", "health": "healthy", "role": "Body loop.", "implementationKind": "winsw_service"},
            {"organId": "blink_monitor", "name": "Blink", "organClass": "sensor", "currentState": "active", "health": "healthy", "role": "Blink monitor.", "implementationKind": "controller_state"},
        ]
    }


def sample_identity() -> dict:
    return {
        "sameSelfStatus": "whole",
        "summary": "ME-ANNA remains one organism with many organs.",
        "primaryReflectiveOrganIds": ["codex_backvoice"],
    }


def main() -> int:
    profile = me_anna_self_unification.build_organ_attention_profile(sample_identity(), sample_topology())
    counts = profile.get("counts") if isinstance(profile.get("counts"), dict) else {}
    assert_true(counts.get("foreground_speaker") == 1, "main lane should be foreground speaker")
    assert_true(counts.get("reflective_deliberator") == 1, "backvoice should be reflective deliberator")
    assert_true(counts.get("symptom_only") == 1, "blink should be symptom_only")
    assert_true(counts.get("autonomic_silent") == 1, "body loop should be autonomic_silent")

    findings = [
        me_anna_self_unification.normalize_self_finding(
            {
                "findingId": "finding-medium",
                "sourceClass": "11d_notice",
                "sourceRef": "11dcand-1",
                "deltaClass": "learning_notice",
                "summary": "Route follow-up was handled as quote residue.",
                "salienceClass": "medium",
            }
        ),
        me_anna_self_unification.normalize_self_finding(
            {
                "findingId": "finding-urgent",
                "sourceClass": "runtime_health",
                "sourceRef": "critical",
                "deltaClass": "summary_contradiction",
                "summary": "Continuity violation is active.",
                "salienceClass": "urgent",
            }
        ),
    ]
    focus = me_anna_self_unification.build_foreground_focus_state(
        {"turnId": "turn-123", "promptPreview": "do you know what 11d is?", "nextAction": "answer the user directly"},
        sample_runtime().get("selfModel"),
        findings,
    )
    assert_true("finding-medium" in (focus.get("queuedFindingIds") or []), "medium finding should queue after turn")

    workspace_state = me_anna_self_unification.build_active_self_workspace(sample_runtime(), profile, focus, findings)
    proposal_summary = str(workspace_state.get("proposalFrontierSummary") or "").lower()
    assert_true(bool(proposal_summary), "active self workspace should summarize proposal frontier")
    assert_true("memory compression upgrade" in proposal_summary, "proposal frontier should include memory compression upgrade")
    fact_ids = [str(item.get("factId")) for item in (workspace_state.get("selfFacts") or []) if isinstance(item, dict)]
    assert_true("11d_learning" in fact_ids, "active self workspace should carry explicit 11D self fact")
    assert_true("gateway_body" not in fact_ids, "non-eligible autonomic organ should not auto-promote into explicit self facts")
    open_groups = workspace_state.get("elevenDOpenGroups") if isinstance(workspace_state.get("elevenDOpenGroups"), list) else []
    assert_true(len(open_groups) == 4, "active self workspace should carry the 4 compact 11D open-group identities")
    assert_true("route misclassification" in str((open_groups[-1] or {}).get("label") or "").lower(), "11D open-group identities should preserve compact labels")
    recent_deltas = workspace_state.get("recentSelfDeltas") if isinstance(workspace_state.get("recentSelfDeltas"), list) else []
    delta_classes = [str(item.get("deltaClass")) for item in recent_deltas if isinstance(item, dict)]
    assert_true("learning_notice" in delta_classes, "active self workspace should carry recent self deltas from the self delta bus")
    authority_profile = workspace_state.get("authorityProfile") if isinstance(workspace_state.get("authorityProfile"), dict) else {}
    assert_true(str(authority_profile.get("executionAuthority")) == "main_only", "authority profile should keep main as sole execution authority")
    assert_true("bounded_controller_owned_proposal_objects" in str(authority_profile.get("proposalAuthority")), "authority profile should expose bounded proposal authority")

    route_frame = {"primary_family": "continuity_reentry"}
    shadow = me_anna_self_unification.build_self_routing_shadow(
        "What do you mean by memory-compression-upgrade?",
        {"routeFrame": route_frame},
        workspace_state,
        focus,
        sample_identity(),
    )
    assert_true(shadow.get("interpretationFamily") == "self_proposal_continuation", "proposal follow-up should self-route to proposal continuation")
    assert_true(shadow.get("consultTarget") == "both", "proposal continuation should request both consult targets when reflective organ is live")
    proposal_focus = me_anna_self_unification.apply_active_referent_to_focus(
        focus,
        {
            "activeReferentId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "activeReferentLabel": "memory compression upgrade",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "activeReferentSource": "proposal_frontier",
            "activeReferentOriginLane": "main",
            "activeReferentOriginObjectId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "activeReferentConfidence": 0.92,
            "carryUntil": "resolved_or_replaced",
            "linkedBoundaryIds": ["research_only_requires_explicit_approval_for_live_memory_pipeline_change"],
            "linkedProposalIds": ["proposal-memory-compression-upgrade-e4cb32e77554", "memory-compression-upgrade"],
            "linkedFindingIds": [],
            "handoffPolicy": "follow_until_resolved_or_replaced",
            "overrideRules": ["proposal_object_has_priority_over_phrase_match"],
        },
    )
    indexed_proposal_shadow = me_anna_self_unification.build_self_routing_shadow(
        "the second one?",
        {"routeFrame": route_frame},
        workspace_state,
        proposal_focus,
        sample_identity(),
    )
    assert_true(indexed_proposal_shadow.get("interpretationFamily") == "self_proposal_continuation", "indexed follow-up should stay on proposal continuation when a proposal referent is active")
    indexed_proposal_referent = me_anna_self_unification.derive_active_referent(
        "the second one?",
        indexed_proposal_shadow,
        workspace_state,
        proposal_focus,
    )
    assert_true(str(indexed_proposal_referent.get("activeReferentKind")) == "proposal", "indexed proposal follow-up should preserve the proposal referent kind")
    assert_true("proposal-memory-compression-upgrade" in str(indexed_proposal_referent.get("activeReferentId")), "indexed proposal follow-up should preserve the active compiled/frontier proposal object")

    shadow_11d = me_anna_self_unification.build_self_routing_shadow(
        "do you know what 11d is?",
        {"routeFrame": route_frame},
        workspace_state,
        focus,
        sample_identity(),
    )
    assert_true(shadow_11d.get("interpretationFamily") == "self_runtime_introspection", "11d prompt should self-route to runtime introspection")
    shadow_11d_typo = me_anna_self_unification.build_self_routing_shadow(
        "dp you know what 11d is now?",
        {"routeFrame": route_frame},
        workspace_state,
        focus,
        sample_identity(),
    )
    assert_true(shadow_11d_typo.get("interpretationFamily") == "self_runtime_introspection", "typo-shaped 11d prompt should still self-route to runtime introspection")
    carried_focus = me_anna_self_unification.apply_active_referent_to_focus(
        focus,
        {
            "activeReferentId": "11d_learning",
            "activeReferentLabel": "11D",
            "activeReferentClass": "self_runtime_introspection",
            "activeReferentKind": "organ",
            "activeReferentSource": "followup_carryover",
            "activeReferentConfidence": 0.9,
            "carryUntil": "resolved_or_replaced",
        },
    )
    shadow_11d_groups = me_anna_self_unification.build_self_routing_shadow(
        "what are the 4 latest-open canonical groups?",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_11d_groups.get("interpretationFamily") == "self_runtime_introspection", "11D value drill-down prompt should self-route to runtime introspection")
    shadow_11d_which_four = me_anna_self_unification.build_self_routing_shadow(
        "which four?",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_11d_which_four.get("interpretationFamily") == "self_runtime_introspection", "which four should inherit the active 11D referent")
    shadow_11d_names = me_anna_self_unification.build_self_routing_shadow(
        "what are their names?",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_11d_names.get("interpretationFamily") == "self_runtime_introspection", "what are their names should inherit the active 11D referent")
    shadow_followup = me_anna_self_unification.build_self_routing_shadow(
        "how about now, do you know?",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_followup.get("interpretationFamily") == "self_runtime_introspection", "ambiguous follow-up should inherit active 11D referent")
    shadow_retry = me_anna_self_unification.build_self_routing_shadow(
        "try again",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_retry.get("interpretationFamily") == "self_runtime_introspection", "try again should inherit the active 11D runtime drill-down")
    retry_referent = me_anna_self_unification.derive_active_referent(
        "try again",
        shadow_retry,
        workspace_state,
        carried_focus,
    )
    assert_true(str(retry_referent.get("activeReferentId")) == "11d_learning", "retry follow-up should carry forward the active 11D referent")
    assert_true(str(retry_referent.get("activeReferentKind")) == "organ", "retry follow-up should preserve the typed referent kind for 11D")
    shadow_check_again = me_anna_self_unification.build_self_routing_shadow(
        "check again",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_check_again.get("interpretationFamily") == "self_runtime_introspection", "check again should inherit the active 11D runtime drill-down")
    check_again_referent = me_anna_self_unification.derive_active_referent(
        "check again",
        shadow_check_again,
        workspace_state,
        carried_focus,
    )
    assert_true(str(check_again_referent.get("activeReferentId")) == "11d_learning", "check again should carry forward the active 11D referent")
    shadow_try_now = me_anna_self_unification.build_self_routing_shadow(
        "try now, last time",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_try_now.get("interpretationFamily") == "self_runtime_introspection", "try now, last time should inherit the active 11D runtime drill-down")
    shadow_temporal = me_anna_self_unification.build_self_routing_shadow(
        "do you know what temporal is currently doing for you?",
        {"routeFrame": {"primary_family": "world_runtime"}},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_temporal.get("interpretationFamily") == "self_runtime_introspection", "temporal self-runtime prompt should route to self_runtime_introspection")
    temporal_referent = me_anna_self_unification.derive_active_referent(
        "do you know what temporal is currently doing for you?",
        shadow_temporal,
        workspace_state,
        carried_focus,
    )
    assert_true(str(temporal_referent.get("activeReferentId")) == "temporal_orchestration", "temporal self-runtime prompt should override stale 11D carryover and bind Temporal")
    assert_true(str(temporal_referent.get("activeReferentKind")) == "organ", "temporal self-runtime prompt should bind a typed organ referent")
    original_shadow_judge = me_anna_self_unification.run_self_routing_shadow_judge
    try:
        def fake_shadow_judge(workspace, parse_input):
            prompt_text = str((parse_input or {}).get("prompt_text") or "").lower()
            if prompt_text == "what should we fix next?":
                return (
                    {
                        "interpretationFamily": "self_proposal_continuation",
                        "reasoningSummary": "Active proposal carry is still in force, so the mixed planning prompt stays on proposal continuation.",
                        "mismatchReasons": [],
                        "confidence": 0.91,
                        "deferToDirectTurn": False,
                        "followupCarryAllowed": True,
                    },
                    "",
                    0,
                    False,
                )
            if prompt_text == "which of those should we fix next?":
                return (
                    {
                        "interpretationFamily": "self_update_awareness",
                        "reasoningSummary": "The follow-up refers back to the carried current self-update list.",
                        "mismatchReasons": [],
                        "confidence": 0.9,
                        "deferToDirectTurn": False,
                        "followupCarryAllowed": True,
                    },
                    "",
                    0,
                    False,
                )
            if prompt_text == "what is 2+2?":
                return (
                    {
                        "interpretationFamily": "route_inherit",
                        "reasoningSummary": "The prompt clearly shifts into a non-self task, so direct-turn should own it.",
                        "mismatchReasons": [],
                        "confidence": 0.9,
                        "deferToDirectTurn": True,
                        "followupCarryAllowed": False,
                    },
                    "",
                    0,
                    False,
                )
            return (
                {
                    "interpretationFamily": "self_runtime_introspection",
                    "reasoningSummary": "The current turn is still about ME-ANNA's own live runtime state.",
                    "mismatchReasons": ["self_runtime_introspection_should_not_reduce_to_turn_local_uncertainty"],
                    "confidence": 0.94,
                    "deferToDirectTurn": False,
                    "followupCarryAllowed": True,
                },
                "",
                0,
                False,
            )

        me_anna_self_unification.run_self_routing_shadow_judge = fake_shadow_judge
        judged_shadow_retry = me_anna_self_unification.build_self_routing_shadow(
            "try again",
            {"routeFrame": route_frame},
            workspace_state,
            carried_focus,
            sample_identity(),
            workspace=pathlib.Path(tempfile.mkdtemp(prefix="me_anna_self_routing_judged_")),
            direct_turn_interpretation={
                "interpretationClass": "ordinary_execute",
                "mainDirectTurnClass": "ordinary_execute",
                "clearWinner": False,
                "needsClarification": False,
                "fallbackUsed": True,
            },
        )
        assert_true(judged_shadow_retry.get("interpretationFamily") == "self_runtime_introspection", "judge-backed shadow should keep runtime introspection instead of relying only on raw retry phrases")
        assert_true(str(judged_shadow_retry.get("shadowDecisionSource") or "") == "judge", "judge-backed shadow should record the judge source")
        judged_retry_referent = me_anna_self_unification.derive_active_referent(
            "try again",
            judged_shadow_retry,
            workspace_state,
            carried_focus,
        )
        assert_true(str(judged_retry_referent.get("activeReferentId")) == "11d_learning", "judge-backed runtime introspection should preserve the live 11D referent")

        judged_proposal_reentry = me_anna_self_unification.build_self_routing_shadow(
            "what should we fix next?",
            {"routeFrame": route_frame},
            workspace_state,
            proposal_focus,
            sample_identity(),
            workspace=pathlib.Path(tempfile.mkdtemp(prefix="me_anna_self_routing_judged_")),
            direct_turn_interpretation={
                "interpretationClass": "advisory_plan",
                "mainDirectTurnClass": "advisory_plan",
                "clearWinner": True,
                "needsClarification": False,
                "fallbackUsed": False,
            },
        )
        assert_true(judged_proposal_reentry.get("interpretationFamily") == "self_proposal_continuation", "mixed planning prompt should stay on proposal carry when that carry is active")
        proposal_reentry_referent = me_anna_self_unification.derive_active_referent(
            "what should we fix next?",
            judged_proposal_reentry,
            workspace_state,
            proposal_focus,
        )
        assert_true(str(proposal_reentry_referent.get("activeReferentKind")) == "proposal", "mixed planning proposal re-entry should preserve proposal referent kind")
        assert_true("proposal-memory-compression-upgrade" in str(proposal_reentry_referent.get("activeReferentId")), "mixed planning proposal re-entry should keep the current proposal referent")

        update_focus = me_anna_self_unification.apply_active_referent_to_focus(
            focus,
            {
                "activeReferentId": "self_update_current",
                "activeReferentLabel": "self update",
                "activeReferentClass": "self_update_awareness",
                "activeReferentKind": "self_state",
                "activeReferentSource": "followup_carryover",
                "activeReferentConfidence": 0.9,
                "carryUntil": "resolved_or_replaced",
            },
        )
        judged_self_update_followup = me_anna_self_unification.build_self_routing_shadow(
            "which of those should we fix next?",
            {"routeFrame": route_frame},
            workspace_state,
            update_focus,
            sample_identity(),
            workspace=pathlib.Path(tempfile.mkdtemp(prefix="me_anna_self_routing_judged_")),
            direct_turn_interpretation={
                "interpretationClass": "advisory_plan",
                "mainDirectTurnClass": "advisory_plan",
                "clearWinner": True,
                "needsClarification": False,
                "fallbackUsed": False,
            },
        )
        assert_true(judged_self_update_followup.get("interpretationFamily") == "self_update_awareness", "licensed mixed self-update follow-up should stay on self_update_awareness")
        self_update_referent = me_anna_self_unification.derive_active_referent(
            "which of those should we fix next?",
            judged_self_update_followup,
            workspace_state,
            update_focus,
        )
        assert_true(str(self_update_referent.get("activeReferentId")) == "self_update_current", "licensed mixed self-update follow-up should preserve the current self-update referent")

        judged_explicit_shift = me_anna_self_unification.build_self_routing_shadow(
            "what is 2+2?",
            {"routeFrame": route_frame},
            workspace_state,
            proposal_focus,
            sample_identity(),
            workspace=pathlib.Path(tempfile.mkdtemp(prefix="me_anna_self_routing_judged_")),
            direct_turn_interpretation={
                "interpretationClass": "ordinary_execute",
                "mainDirectTurnClass": "ordinary_execute",
                "clearWinner": True,
                "needsClarification": False,
                "fallbackUsed": False,
            },
        )
        assert_true(judged_explicit_shift.get("interpretationFamily") == "route_inherit", "explicit non-self shift should defer instead of clinging to proposal carry")
        assert_true(bool(judged_explicit_shift.get("deferToDirectTurn")), "explicit non-self shift should defer to direct-turn")
        shifted_referent = me_anna_self_unification.derive_active_referent(
            "what is 2+2?",
            judged_explicit_shift,
            workspace_state,
            proposal_focus,
        )
        assert_true(not bool(shifted_referent), "explicit non-self shift should not reuse the stale proposal referent")
    finally:
        me_anna_self_unification.run_self_routing_shadow_judge = original_shadow_judge
    wrapped_retry_prompt = """Conversation info (untrusted metadata):
```json
{"message_id":"2452","sender_id":"685428367","sender":"therap","timestamp":"Mon 2026-04-06 13:27 GMT+3"}
```
Sender (untrusted metadata):
```json
{"label":"therap (685428367)","id":"685428367","name":"therap"}
```
try again"""
    wrapped_shadow_retry = me_anna_self_unification.build_self_routing_shadow(
        wrapped_retry_prompt,
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(wrapped_shadow_retry.get("interpretationFamily") == "self_runtime_introspection", "wrapped Telegram retry prompt should inherit the active 11D runtime drill-down")
    assert_true(str(wrapped_shadow_retry.get("promptPreview") or "") == "try again", "self-routing shadow promptPreview should store the stripped operator utterance")
    assert_true("conversation info" in str(wrapped_shadow_retry.get("wrappedPromptPreview") or "").lower(), "self-routing shadow should preserve the wrapped prompt separately for debug visibility")
    wrapped_retry_referent = me_anna_self_unification.derive_active_referent(
        wrapped_retry_prompt,
        wrapped_shadow_retry,
        workspace_state,
        carried_focus,
    )
    assert_true(str(wrapped_retry_referent.get("activeReferentId")) == "11d_learning", "wrapped Telegram retry prompt should still carry forward the active 11D referent")
    assert_true(str(wrapped_retry_referent.get("activeReferentKind")) == "organ", "wrapped Telegram retry prompt should preserve typed referent kind")
    mismatch_runtime = sample_runtime()
    mismatch_runtime["foregroundFocusState"] = dict(carried_focus)
    mismatch_signal = me_anna_ctl.build_self_runtime_route_mismatch_signal(
        wrapped_retry_prompt,
        {"routeFrame": me_anna_ctl.build_route_frame({"primary_family": "continuity_reentry", "requested_mode": "inspect", "change_target": "none", "confidence": 0.9, "invocation_class": "semantic_route", "reasoning": "mismatch selftest", "suppressed_triggers": []})},
        mismatch_runtime,
        turn_id="turn-mismatch",
        session_key="agent:main:test",
    )
    assert_true(str(mismatch_signal.get("activeReferentId")) == "11d_learning", "continuity reentry mismatch signal should record the carried 11D referent")
    shadow_self_update = me_anna_self_unification.build_self_routing_shadow(
        "what changed in you?",
        {"routeFrame": route_frame},
        workspace_state,
        carried_focus,
        sample_identity(),
    )
    assert_true(shadow_self_update.get("interpretationFamily") == "self_update_awareness", "self-update prompt should route to self_update_awareness")
    runtime_findings = me_anna_self_unification.recent_findings_from_runtime(sample_runtime(), limit=8)
    topology_finding_classes = [str(item.get("deltaClass")) for item in runtime_findings if isinstance(item, dict)]
    assert_true("runtime_topology_change" in topology_finding_classes, "runtime findings should include topology change self-finding when recent topology events exist")
    runtime_deltas = me_anna_self_unification.recent_deltas_from_runtime(sample_runtime(), limit=12)
    runtime_delta_classes = [str(item.get("deltaClass")) for item in runtime_deltas if isinstance(item, dict)]
    assert_true("mission_role_change" in runtime_delta_classes, "runtime delta bus should include mission role changes")
    assert_true("learning_notice" in runtime_delta_classes, "runtime delta bus should include 11D learning deltas")

    route_workspace = pathlib.Path(tempfile.mkdtemp(prefix="me_anna_self_route_override_"))
    conn = me_anna_ctl.connect_db(route_workspace)
    runtime = me_anna_ctl.default_runtime_state({})
    runtime.update(sample_runtime())
    runtime["organismIdentityState"] = sample_identity()
    runtime["selfTopology"] = sample_topology()
    me_anna_ctl.save_runtime_state(conn, runtime)
    route_result = me_anna_ctl.normalize_route_turn_result(
        {
            "status": "PASS",
            "promptHash": me_anna_ctl.text_hash("What do you mean by memory-compression-upgrade?"),
            "role": "main",
            "rolloutMode": "cutover",
            "routeFrame": me_anna_ctl.build_route_frame(
                {
                    "primary_family": "continuity_reentry",
                    "modifier_families": [],
                    "requested_mode": "inspect",
                    "change_target": "none",
                    "confidence": 0.9,
                    "invocation_class": "semantic_route",
                    "reasoning": "baseline route",
                    "suppressed_triggers": [],
                }
            ),
            "turnMode": "interactive_execute",
            "contextSliceIds": ["base", "continuity_reentry"],
            "backvoiceRequirement": {"required": False, "reason": ""},
        }
    )
    runtime_after, overridden_route, _ = me_anna_ctl.apply_self_routing_shadow_override(
        conn,
        route_workspace,
        runtime,
        prompt="What do you mean by memory-compression-upgrade?",
        route_result=route_result,
        session_key="agent:main:test",
    )
    frame = overridden_route.get("routeFrame")
    assert_true(bool(overridden_route.get("selfRoutingShadowApplied")), "proposal follow-up should apply self-routing shadow override")
    assert_true(isinstance(frame, me_anna_ctl.RouteFrame) and frame.primary_family == "awareness_self", "override should replace route frame with awareness_self")
    assert_true(coerce_text := me_anna_ctl.coerce_text((((overridden_route.get("backvoiceRequirement") or {}) if isinstance(overridden_route.get("backvoiceRequirement"), dict) else {}).get("reason"))), "override should provide backvoice requirement reason")
    assert_true("ordinary_turn:meaning_mission" in coerce_text, "proposal follow-up should request meaning_mission consult class")
    assert_true(isinstance(runtime_after.get("selfRoutingShadow"), dict), "override should hydrate runtime selfRoutingShadow")

    freshness_workspace = pathlib.Path(tempfile.mkdtemp(prefix="me_anna_self_unification_fresh_"))
    live_topology = sample_runtime().get("selfTopology") if isinstance(sample_runtime().get("selfTopology"), dict) else {}
    live_identity = sample_runtime().get("organismIdentityState") if isinstance(sample_runtime().get("organismIdentityState"), dict) else {}
    live_topology["lastUpdatedAt"] = "2026-04-06T08:30:00Z"
    live_identity["lastUpdatedAt"] = "2026-04-06T08:30:00Z"
    write_json(freshness_workspace / me_anna_ctl.SELF_TOPOLOGY_STATE_REL, live_topology)
    write_json(freshness_workspace / me_anna_ctl.ORGANISM_IDENTITY_STATE_REL, live_identity)
    stale_runtime = me_anna_ctl.default_runtime_state({})
    stale_runtime.update(sample_runtime())
    stale_runtime["selfTopology"] = {"organs": [], "lastUpdatedAt": "2026-04-06T07:30:00Z"}
    stale_runtime["organismIdentityState"] = {
        "sameSelfStatus": "whole",
        "summary": "stale organism identity",
        "primaryReflectiveOrganIds": ["codex_backvoice"],
        "explicitSelfFacts": [],
        "lastUpdatedAt": "2026-04-06T07:30:00Z",
    }
    refreshed = me_anna_ctl.build_self_unification_surfaces(
        freshness_workspace,
        stale_runtime,
        latest_turn={"turnId": "turn-fresh", "promptPreview": "do you know what 11d is now?", "nextAction": "answer the user directly"},
        prompt_text="do you know what 11d is now?",
        route_result={"routeFrame": route_frame},
        persist=False,
    )
    refreshed_runtime = refreshed.get("runtime") if isinstance(refreshed.get("runtime"), dict) else {}
    refreshed_workspace = refreshed.get("activeSelfWorkspace") if isinstance(refreshed.get("activeSelfWorkspace"), dict) else {}
    refreshed_delta_bus = refreshed.get("selfDeltaBusState") if isinstance(refreshed.get("selfDeltaBusState"), dict) else {}
    refreshed_fact_ids = [str(item.get("factId")) for item in (refreshed_workspace.get("selfFacts") or []) if isinstance(item, dict)]
    refreshed_topology_organs = refreshed_runtime.get("selfTopology") if isinstance(refreshed_runtime.get("selfTopology"), dict) else {}
    refreshed_topology_ids = [str(item.get("organId")) for item in (refreshed_topology_organs.get("organs") or []) if isinstance(item, dict)]
    assert_true("11d_learning" in refreshed_fact_ids, "self-unification should prefer fresher live topology/identity state and keep 11D explicit")
    assert_true("11d_learning" in refreshed_topology_ids, "self-unification should refresh stale runtime topology from fresher live topology state")
    refreshed_bus_entries = refreshed_delta_bus.get("recentDeltas") if isinstance(refreshed_delta_bus.get("recentDeltas"), list) else []
    assert_true(bool(refreshed_bus_entries), "self-unification should materialize the self delta bus state")

    root = pathlib.Path(tempfile.mkdtemp(prefix="me_anna_self_unification_"))
    candidate_path = root / "brain" / "_state" / "learning" / "candidates" / "11dcand-test.json"
    write_json(candidate_path, {"candidateId": "11dcand-test", "status": "rolled_back", "summary": "Consult fallback miss: what can you tell me about what you said here?"})
    write_json(
        root / "brain" / "_state" / "lifecycle" / "capability-gap-queue-state.json",
        {"entries": [], "instanceHistoryByGapId": {}},
    )
    render = me_anna_self_unification.render_notice_intent(
        root,
        me_anna_self_unification.build_notice_intent(
            kind="repair_notice",
            title="I confirmed a repair in my current floor",
            message="I confirmed a repair in my current floor: Consult fallback miss: what can you tell me about what you said here?",
            why_now="This matters because a previously active problem is no longer current.",
            bounded_next_action="Treat the repaired state as current.",
            candidate_id="11dcand-test",
        ),
    )
    assert_true(render.get("truthStatus") == "rolled_back", "rolled-back candidate should preserve rolled_back truth status")
    assert_true(render.get("renderDisposition") == "withdraw", "rolled-back repair notice should now be withdrawn from ordinary foreground surfacing")
    assert_true("internal notice:" in str(render.get("message") or "").lower(), "rolled-back repair notice should now be explicitly internal when rendered for review")

    proposal_render = me_anna_self_unification.render_notice_intent(
        root,
        me_anna_self_unification.build_notice_intent(
            kind="proposal_notice",
            title="Approval request",
            message="I want approval to advance grounded-sensor-upgrade...",
            why_now="Grounded sensor proving needs a target.",
            bounded_next_action="Prepare one unsent operator-facing approval draft.",
            proposal_instance_id="proposal-grounded-sensor-upgrade-4de0486f84cd",
        ),
    )
    assert_true(proposal_render.get("truthStatus") == "stale", "missing proposal instance should render as stale")

    urgent_finding = me_anna_self_unification.normalize_self_finding(
        {
            "findingId": "finding-urgent-2",
            "sourceClass": "runtime_health",
            "sourceRef": "violation",
            "deltaClass": "summary_contradiction",
            "summary": "Continuity violation is active.",
            "salienceClass": "urgent",
        }
    )
    assert_true(urgent_finding.get("interruptDecision") == "interrupt_now", "urgent findings should interrupt")

    print(
        json.dumps(
            {
                "status": "PASS",
                "organAttentionSummary": profile.get("summary"),
                "activeSelfWorkspaceSummary": workspace_state.get("summary"),
                "proposalShadowFamily": shadow.get("interpretationFamily"),
                "introspectionShadowFamily": shadow_11d.get("interpretationFamily"),
                "repairNoticeTruthStatus": render.get("truthStatus"),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
