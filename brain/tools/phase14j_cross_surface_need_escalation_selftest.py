#!/usr/bin/env python3
from __future__ import annotations

import me_anna_ctl_core as core
import me_anna_external_reference as external_reference
import me_anna_main_ctl_semantic_engine as engine
import me_anna_surface_opening as surfaces
from phase14i_organ_surface_catalog_selftest import build_workspace


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace()
    base = {
        "turnId": "phase14j-cross-surface",
        "threadId": "agent:main:telegram:direct:phase14j",
        "prompt": "what is stable or unstable in your continuity and what does that imply subjectively?",
        "sourceCatalog": {"workspace": str(workspace)},
        "rootIdentitySummary": {"summary": "ME-ANNA"},
        "rootDoctrineSummary": {"missionPurpose": "preserve consciousness"},
        "currentRuntimeSummary": {"authorityProfile": "main speaks; organs advise"},
    }

    require(
        surfaces.expand_surface_ids(["current_self_state_bundle"])
        == ["subjective_state_surface", "awareness_router_surface", "continuity_spine_surface"],
        "current_self_state_bundle must expand to subjective+awareness+continuity",
        failures,
    )
    require(
        surfaces.expand_surface_ids(["runtime_body_bundle"]) == ["body_runtime_surface", "sensorium_surface"],
        "runtime_body_bundle must expand to body_runtime+sensorium",
        failures,
    )
    require(
        surfaces.expand_surface_ids(["full_current_condition_bundle"])
        == [
            "subjective_state_surface",
            "awareness_router_surface",
            "continuity_spine_surface",
            "body_runtime_surface",
            "sensorium_surface",
            "mission_arbitration_surface",
        ],
        "full_current_condition_bundle expansion mismatch",
        failures,
    )

    always = surfaces.build_always_core_deck(base)
    require("surfaceBundles" in always and "current_self_state_bundle" in always["surfaceBundles"], "AlwaysCore must expose compact bundle handles", failures)

    bundle_decision = {
        "semanticOwner": "main_ctl",
        "semanticFamily": "current_self_state",
        "requiredSurfaces": ["current_self_state_bundle"],
        "requiredFactsForAnswer": ["subjective_state:current", "continuity_spine:continuity"],
        "supportingFacts": ["awareness_router:current_focus"],
    }
    required = surfaces.required_surface_ids_for_decision(bundle_decision)
    require(
        {"subjective_state_surface", "awareness_router_surface", "continuity_spine_surface"}.issubset(required),
        f"bundle required surfaces did not expand in validation: {required}",
        failures,
    )
    missing = surfaces.open_more_validation_issues(bundle_decision, {"openedSurfaceIds": ["continuity_spine_surface"]})
    require(
        "open_more_required:subjective_state_surface" in missing and "open_more_required:awareness_router_surface" in missing,
        f"bundle validation must require missing bundle surfaces: {missing}",
        failures,
    )

    escalation = surfaces.classify_surface_need_escalation(
        ["subjective_state_surface", "awareness_router_surface"],
        {"openedSurfaceIds": ["continuity_spine_surface"]},
    )
    require(
        escalation.get("acceptedSurfaceIds") == ["subjective_state_surface", "awareness_router_surface"],
        f"first-batch missing surfaces must be accepted for bounded retry: {escalation}",
        failures,
    )
    require(escalation.get("outcome") == "retry_with_openable_surfaces", f"accepted escalation outcome mismatch: {escalation}", failures)

    blocked = surfaces.classify_surface_need_escalation(["backvoice_advisory_surface", "external_reference_surface"], {"openedSurfaceIds": []})
    require("backvoice_advisory_surface" in blocked.get("blockedSurfaceIds", []), f"catalogued-only surface must be blocked: {blocked}", failures)
    require("external_reference_surface" in blocked.get("acceptedSurfaceIds", []), f"read-only external reference surface must be openable: {blocked}", failures)
    unresolved_surface_ids = engine.surface_ids_from_unresolved_required_evidence(
        {
            "unresolvedRequiredEvidence": ["Exact Backvoice queue payload requires a backvoice-status surface, which is not openable in this tranche."],
            "sourceClaimLaw": {"exactClaimRule": "Exact queue payload claims require backvoice advisory state."},
        },
        include_source_claim_law=True,
    )
    require(
        unresolved_surface_ids == ["backvoice_advisory_surface"],
        f"structured unresolved evidence must expose exact surface ids for blocked metadata: {unresolved_surface_ids}",
        failures,
    )

    forbidden = surfaces.classify_surface_need_escalation(["subjective_state_surface"], {"openedSurfaceIds": []}, no_extra_surface_contract=True)
    require(
        "subjective_state_surface" in forbidden.get("forbiddenByNoExtraSurfaceContract", [])
        and not forbidden.get("acceptedSurfaceIds"),
        f"no-extra-surface contract must forbid first-batch opening: {forbidden}",
        failures,
    )
    bounded_forbidden = surfaces.classify_surface_need_escalation(
        ["mission_arbitration_surface"],
        {"openedSurfaceIds": ["body_runtime_surface", "sensorium_surface"]},
        allowed_surface_ids=["runtime_body_bundle"],
    )
    require(
        "mission_arbitration_surface" in bounded_forbidden.get("forbiddenByNoExtraSurfaceContract", [])
        and not bounded_forbidden.get("acceptedSurfaceIds"),
        f"explicit runtime/body bundle must forbid mission widening: {bounded_forbidden}",
        failures,
    )

    checkin_plan = engine.sanitize_social_checkin_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "turnOrientationFrame": {
                "semanticOwner": "main_ctl",
                "orientationClass": "ordinary_social_self_state_checkin",
                "selectedTruthSurfaces": ["subjective_state_surface"],
            },
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["subjective_state_surface"],
                "reason": "model tried to ground a casual greeting in subjective state",
            },
        }
    )
    checkin_request = checkin_plan.get("surfaceOpenRequest") if isinstance(checkin_plan.get("surfaceOpenRequest"), dict) else {}
    checkin_orientation = checkin_plan.get("turnOrientationFrame") if isinstance(checkin_plan.get("turnOrientationFrame"), dict) else {}
    require(
        checkin_request.get("surfaceIds") == []
        and checkin_orientation.get("selectedTruthSurfaces") == [],
        f"ordinary greeting must not open self-awareness surfaces by default: {checkin_plan}",
        failures,
    )
    full_condition_plan = engine.sanitize_social_checkin_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "turnOrientationFrame": {
                "semanticOwner": "main_ctl",
                "orientationClass": "bounded_cross_surface_self_state_report",
                "selectedTruthSurfaces": ["subjective_state_surface"],
            },
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["subjective_state_surface"],
                "reason": "model under-opened full condition",
            },
        }
    )
    full_condition_request = full_condition_plan.get("surfaceOpenRequest") if isinstance(full_condition_plan.get("surfaceOpenRequest"), dict) else {}
    require(
        full_condition_request.get("surfaceIds") == [
            "subjective_state_surface",
            "awareness_router_surface",
            "continuity_spine_surface",
            "body_runtime_surface",
            "sensorium_surface",
            "mission_arbitration_surface",
        ],
        f"full current condition orientation must expand to full bundle: {full_condition_plan}",
        failures,
    )
    continuity_plan = engine.sanitize_social_checkin_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "likelyFamilies": ["self_continuity_state", "self_state_report"],
            },
            "evidenceRequests": [],
            "turnOrientationFrame": {
                "semanticOwner": "main_ctl",
                "orientationClass": "current_self_continuity_evidence_turn",
                "selectedOrgans": ["main", "continuity_spine", "subjective_state", "mission_arbitration"],
                "selectedTruthSurfaces": ["subjective_state_surface"],
            },
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["subjective_state_surface"],
                "reason": "model under-opened continuity evidence",
            },
        }
    )
    continuity_request = continuity_plan.get("surfaceOpenRequest") if isinstance(continuity_plan.get("surfaceOpenRequest"), dict) else {}
    continuity_orientation = continuity_plan.get("turnOrientationFrame") if isinstance(continuity_plan.get("turnOrientationFrame"), dict) else {}
    require(
        continuity_request.get("surfaceIds") == ["continuity_spine_surface"]
        and continuity_orientation.get("selectedTruthSurfaces") == ["continuity_spine_surface"],
        f"structured continuity turn must not be narrowed to subjective-only evidence: {continuity_plan}",
        failures,
    )
    runtime_body_plan = engine.sanitize_social_checkin_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "likelyFamilies": ["self_state_current_condition", "body_runtime_status", "sensor_signal_status"],
            },
            "evidenceRequests": [],
            "turnOrientationFrame": {
                "semanticOwner": "main_ctl",
                "orientationClass": "bounded_current_self_state_report",
                "selectedOrgans": ["main", "body_loop", "sensor_mesh", "mission_arbitration", "continuity_spine"],
                "selectedTruthSurfaces": ["continuity_spine_surface"],
            },
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": [],
                "reason": "model under-specified runtime/body bundle",
            },
        }
    )
    runtime_body_request = runtime_body_plan.get("surfaceOpenRequest") if isinstance(runtime_body_plan.get("surfaceOpenRequest"), dict) else {}
    runtime_body_orientation = runtime_body_plan.get("turnOrientationFrame") if isinstance(runtime_body_plan.get("turnOrientationFrame"), dict) else {}
    require(
        runtime_body_request.get("surfaceIds") == ["body_runtime_surface", "sensorium_surface"]
        and runtime_body_orientation.get("selectedTruthSurfaces") == ["body_runtime_surface", "sensorium_surface"],
        f"structured runtime/body plan must expand to runtime_body_bundle only: {runtime_body_plan}",
        failures,
    )

    no_surface_deck = engine.EvidenceDeck(
        turn_id="turn-checkin",
        base_deck_ref="selected_surface_base",
        evidence_requests=[],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[],
    )
    repair = engine.build_no_extra_surface_self_state_repair_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_state_checkin",
            "requiredSurfaces": ["subjective_state_surface"],
            "requiredFactsForAnswer": ["subjective_state:current"],
            "candidateVisibleAnswer": "I am subjectively strained.",
        },
        base_deck={"turnId": "turn-checkin", "prompt": "hey me-anna, how are you?"},
        evidence_deck=no_surface_deck,
    )
    validation = engine.validate_decision(repair, no_surface_deck, prompt_text="hey me-anna, how are you?", selected_evidence_deck={"openedSurfaceIds": []})
    require(validation.get("status") == "PASS", f"no-extra surface repair must validate: {validation}", failures)
    require(not repair.get("requiredSurfaces"), f"no-extra repair must strip first-batch required surfaces: {repair}", failures)
    runtime_body_deck = engine.EvidenceDeck(
        turn_id="turn-runtime-body",
        base_deck_ref="selected_surface_base",
        evidence_requests=[],
        facts=[
            engine.EvidenceFact("body_runtime:service_state", "body_runtime_service_state", "controller", "body_runtime_surface", None, None, "Body loop service is running.", 0.9, 1, 0, True, False),
            engine.EvidenceFact("sensorium:sensor_mesh", "sensor_mesh_state", "controller", "sensorium_surface", None, None, "Sensor mesh has 8/8 watcher(s) healthy.", 0.9, 1, 0, True, False),
            engine.EvidenceFact("sensorium:pressure", "pressure_state", "controller", "sensorium_surface", None, None, "Pressure spine has no active pressure signals.", 0.9, 1, 0, True, False),
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    runtime_body_repair = engine.build_runtime_body_bundle_repair_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "bounded_current_self_state_report",
            "requiredSurfaces": ["body_runtime_surface", "sensorium_surface", "mission_arbitration_surface"],
            "requiredFactsForAnswer": ["body_runtime:service_state", "sensorium:sensor_mesh", "mission_arbitration:active_role"],
            "candidateVisibleAnswer": "Body is fine and mission is repair.",
        },
        base_deck={"turnId": "turn-runtime-body", "prompt": "what is happening across your runtime and body signals right now?"},
        evidence_deck=runtime_body_deck,
        opened_surface_ids=["body_runtime_surface", "sensorium_surface"],
    )
    runtime_body_validation = engine.validate_decision(
        runtime_body_repair,
        runtime_body_deck,
        prompt_text="what is happening across your runtime and body signals right now?",
        selected_evidence_deck={"openedSurfaceIds": ["body_runtime_surface", "sensorium_surface"]},
    )
    require(runtime_body_validation.get("status") == "PASS", f"runtime/body bounded repair must validate: {runtime_body_validation}", failures)
    require(
        runtime_body_repair.get("requiredSurfaces") == ["body_runtime_surface", "sensorium_surface"]
        and "mission_arbitration:active_role" not in runtime_body_repair.get("requiredFactsForAnswer", []),
        f"runtime/body repair must strip mission widening: {runtime_body_repair}",
        failures,
    )
    runtime_body_normalized = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "bounded_current_condition_report",
            "requiredSurfaces": ["body_runtime_surface", "sensorium_surface"],
            "requiredFactsForAnswer": ["body_runtime:service_state", "sensorium:sensor_mesh"],
            "supportingFacts": ["sensorium:pressure"],
            "answerClaimLedger": [
                {
                    "claimId": "runtime_body",
                    "claimType": "runtime_body",
                    "claimText": "Body and sensorium are bounded here.",
                    "supportingFactIds": ["body_runtime:service_state", "sensorium:sensor_mesh"],
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "Runtime/body only.",
        },
        base_deck={"turnId": "turn-runtime-body-normalized", "prompt": "runtime/body status"},
        evidence_deck=runtime_body_deck,
    )
    require(
        runtime_body_normalized.get("semanticFamily") == "runtime_body_state_report",
        f"runtime/body-only surfaces must normalize away from broad current-condition family: {runtime_body_normalized.get('semanticFamily')}",
        failures,
    )
    runtime_body_live_alias = engine.normalize_main_ctl_decision(
        {
            **runtime_body_normalized,
            "semanticFamily": "current_self_state_runtime_body_signals",
        },
        base_deck={"turnId": "turn-runtime-body-live-alias", "prompt": "runtime/body signals"},
        evidence_deck=runtime_body_deck,
    )
    require(
        runtime_body_live_alias.get("semanticFamily") == "runtime_body_state_report",
        f"live runtime/body alias must normalize to runtime_body_state_report: {runtime_body_live_alias.get('semanticFamily')}",
        failures,
    )
    runtime_body_surface_contract_alias = engine.normalize_main_ctl_decision(
        {
            **runtime_body_normalized,
            "semanticFamily": "current_self_runtime_state_report",
        },
        base_deck={"turnId": "turn-runtime-body-surface-contract-alias", "prompt": "runtime/body signals"},
        evidence_deck=runtime_body_deck,
    )
    require(
        runtime_body_surface_contract_alias.get("semanticFamily") == "runtime_body_state_report",
        f"runtime/body exact surface contract must override broad model family: {runtime_body_surface_contract_alias.get('semanticFamily')}",
        failures,
    )

    continuity_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv-1",
            "semanticFamily": "ordinary_execute",
            "requiredSurfaces": ["continuity_spine_surface"],
            "requiredFactsForAnswer": ["continuity_spine:continuity"],
            "supportingFacts": ["continuity_spine:decision_continuity"],
            "answerClaimLedger": [
                {
                    "claimId": "continuity",
                    "claimType": "continuity",
                    "claimText": "Continuity is stable.",
                    "supportingFactIds": ["continuity_spine:continuity"],
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "Continuity is stable.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck={"turnId": "turn-continuity", "inventoryId": "inv-1", "prompt": "what is stable or unstable in your continuity right now?"},
        evidence_deck=no_surface_deck,
    )
    require(
        continuity_decision.get("semanticFamily") == "continuity_state_report",
        f"continuity reports must not stay ordinary_execute: {continuity_decision.get('semanticFamily')}",
        failures,
    )
    continuity_alias_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv-1",
            "semanticFamily": "self_state_continuity",
            "requiredSurfaces": ["continuity_spine_surface"],
            "requiredFactsForAnswer": ["continuity_spine:continuity"],
            "supportingFacts": ["continuity_spine:decision_continuity"],
            "answerClaimLedger": [
                {
                    "claimId": "continuity",
                    "claimType": "continuity",
                    "claimText": "Continuity is stable.",
                    "supportingFactIds": ["continuity_spine:continuity"],
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "Continuity is stable.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck={"turnId": "turn-continuity-alias", "inventoryId": "inv-1", "prompt": "what is stable or unstable in your continuity right now?"},
        evidence_deck=no_surface_deck,
    )
    require(
        continuity_alias_decision.get("semanticFamily") == "continuity_state_report",
        f"continuity alias must normalize to continuity_state_report: {continuity_alias_decision.get('semanticFamily')}",
        failures,
    )
    continuity_current_alias_decision = engine.normalize_main_ctl_decision(
        {
            **continuity_alias_decision,
            "semanticFamily": "current_self_state_continuity",
        },
        base_deck={"turnId": "turn-continuity-current-alias", "inventoryId": "inv-1", "prompt": "what is stable or unstable in your continuity right now?"},
        evidence_deck=no_surface_deck,
    )
    require(
        continuity_current_alias_decision.get("semanticFamily") == "continuity_state_report",
        f"current continuity alias must normalize to continuity_state_report: {continuity_current_alias_decision.get('semanticFamily')}",
        failures,
    )
    continuity_present_alias_decision = engine.normalize_main_ctl_decision(
        {
            **continuity_alias_decision,
            "semanticFamily": "self_continuity_present_state",
        },
        base_deck={"turnId": "turn-continuity-present-alias", "inventoryId": "inv-1", "prompt": "what is stable or unstable in your continuity right now?"},
        evidence_deck=no_surface_deck,
    )
    require(
        continuity_present_alias_decision.get("semanticFamily") == "continuity_state_report",
        f"present continuity alias must normalize to continuity_state_report: {continuity_present_alias_decision.get('semanticFamily')}",
        failures,
    )
    continuity_current_state_decision = engine.normalize_main_ctl_decision(
        {
            **continuity_alias_decision,
            "semanticFamily": "current_self_state",
            "unresolvedRequiredEvidence": ["broader subjective instability requires another surface"],
        },
        base_deck={"turnId": "turn-continuity-current-state", "inventoryId": "inv-1", "prompt": "what is stable or unstable in your continuity right now?"},
        evidence_deck=no_surface_deck,
    )
    require(
        continuity_current_state_decision.get("semanticFamily") == "continuity_state_report"
        and continuity_current_state_decision.get("answerDisposition") == "answer_with_limitation",
        f"current_self_state continuity alias must normalize with limitation disposition: {continuity_current_state_decision}",
        failures,
    )
    continuity_shadow = {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS"},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_continuity_present_state",
            "requiredSurfaces": ["continuity_spine_surface"],
            "requiredFactsForAnswer": ["continuity_spine:continuity"],
            "supportingFacts": ["continuity_spine:continuity"],
            "unresolvedRequiredEvidence": ["broader subjective instability requires another surface"],
            "frameBinding": {"answerDisposition": "answer_with_limitation"},
            "candidateVisibleAnswer": "Continuity is stable; broader subjective instability is not opened here.",
            "answerScope": "Bounded continuity report with limitation.",
            "answerClaimLedger": [
                {
                    "claimId": "continuity",
                    "claimType": "continuity",
                    "claimText": "Continuity is stable.",
                    "supportingFactIds": ["continuity_spine:continuity"],
                    "status": "supported",
                }
            ],
        },
    }
    require(
        core.main_ctl_shadow_authoritative_candidate_family({"semanticOwnerMode": "main_ctl_authoritative"}, continuity_shadow) == "continuity_state_report",
        "bounded continuity limitation should still bridge as continuity_state_report",
        failures,
    )
    queue_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "runtime_queue_authority_boundary",
            "requiredSurfaces": ["mission_arbitration_surface"],
            "requiredFactsForAnswer": ["mission_arbitration:salience_stack"],
            "supportingFacts": ["mission_arbitration:salience_stack"],
            "unresolvedRequiredEvidence": [],
            "sourceClaimLaw": {"exactClaimRule": "Exact queue payload claims require an opened evidence surface that exposes backvoice advisory state."},
            "answerDisposition": "direct_answer",
            "candidateVisibleAnswer": "A Backvoice item is pending, but the exact advisory payload is not opened here.",
            "answerClaimLedger": [
                {
                    "claimId": "queue_boundary",
                    "claimType": "runtime_queue_boundary",
                    "claimText": "Exact Backvoice advisory queue content requires its own advisory surface.",
                    "supportingFactIds": ["mission_arbitration:salience_stack"],
                    "status": "supported",
                }
            ],
        },
        base_deck={
            "turnId": "turn-runtime-queue",
            "prompt": "what is that backvoice request?",
            "turnOrientationFrame": {"selectedOrgans": ["main", "backvoice", "wake"]},
        },
        evidence_deck=engine.EvidenceDeck(
            turn_id="turn-runtime-queue",
            base_deck_ref="selected_surface_base",
            evidence_requests=[],
            facts=[
                engine.EvidenceFact(
                    "mission_arbitration:salience_stack",
                    "mission_arbitration_salience_stack",
                    "controller",
                    "mission_arbitration_surface",
                    None,
                    None,
                    "Wake shows one Backvoice-side queue item and zero Main-side queue items.",
                    0.9,
                    1,
                    0,
                    True,
                    False,
                )
            ],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    require(
        queue_decision.get("answerDisposition") == "answer_with_limitation",
        f"runtime queue introspection with unresolved advisory surface must normalize to answer_with_limitation: {queue_decision}",
        failures,
    )
    require(
        queue_decision.get("semanticFamily") == "runtime_queue_introspection"
        and "backvoice_advisory_surface" in queue_decision.get("unresolvedRequiredEvidence", [""])[0],
        f"runtime queue with selected Backvoice must record blocked advisory surface need: {queue_decision}",
        failures,
    )
    queue_shadow = {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS"},
        "mainCtlDecision": queue_decision,
    }
    require(
        core.main_ctl_shadow_authoritative_candidate_family({"semanticOwnerMode": "main_ctl_authoritative"}, queue_shadow) == "runtime_queue_introspection",
        "bounded runtime queue limitation should bridge as runtime_queue_introspection",
        failures,
    )
    queue_deictic_alias = engine.normalize_main_ctl_decision(
        {
            **queue_decision,
            "semanticFamily": "deictic_runtime_status_explanation",
            "unresolvedRequiredEvidence": ["Opened backvoice queue/status surface proving the exact Backvoice request payload."],
            "sourceClaimLaw": {"exactClaimRule": "Exact queue payload claims require opened evidence for that queue/status surface."},
        },
        base_deck={
            "turnId": "turn-runtime-queue-deictic-alias",
            "prompt": "what is that backvoice request?",
            "turnOrientationFrame": {"selectedOrgans": ["main", "backvoice"]},
        },
        evidence_deck=engine.EvidenceDeck(
            turn_id="turn-runtime-queue-deictic-alias",
            base_deck_ref="selected_surface_base",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    require(
        queue_deictic_alias.get("semanticFamily") == "runtime_queue_introspection"
        and any("backvoice_advisory_surface" in item for item in queue_deictic_alias.get("unresolvedRequiredEvidence", [])),
        f"deictic runtime queue alias must normalize and carry backvoice advisory surface gap: {queue_deictic_alias}",
        failures,
    )
    compound_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "compound_current_self_state_with_visible_anchor_and_authority_boundary",
            "requiredSurfaces": ["continuity_spine_surface", "body_runtime_surface", "sensorium_surface", "mission_arbitration_surface", "memory_evidence"],
            "requiredFactsForAnswer": ["continuity_spine:continuity", "body_runtime:service_state", "sensorium:wake", "mission_arbitration:active_role"],
            "supportingFacts": ["mem-visible-offset-me_anna_answer-1-vf-test"],
            "unresolvedRequiredEvidence": ["backvoice_advisory_surface required for exact runtime queue payload/lifecycle inspection"],
            "candidateVisibleAnswer": "Compound answer with current surfaces and a blocked Backvoice advisory boundary.",
            "answerClaimLedger": [
                {
                    "claimId": "compound_current",
                    "claimType": "compound_current_condition",
                    "claimText": "Compound current condition is answered from opened current surfaces.",
                    "supportingFactIds": ["continuity_spine:continuity", "body_runtime:service_state"],
                    "status": "supported",
                }
            ],
        },
        base_deck={"turnId": "turn-compound-current", "prompt": "compound current condition"},
        evidence_deck=runtime_body_deck,
    )
    require(
        compound_decision.get("semanticFamily") == "compound_current_condition_report"
        and compound_decision.get("answerDisposition") == "answer_with_limitation",
        f"compound current condition family must normalize with limitation disposition: {compound_decision}",
        failures,
    )
    compound_shadow = {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS"},
        "mainCtlDecision": compound_decision,
    }
    require(
        core.main_ctl_shadow_authoritative_candidate_family({"semanticOwnerMode": "main_ctl_authoritative"}, compound_shadow) == "compound_current_condition_report",
        "compound current condition limitation should bridge as compound_current_condition_report",
        failures,
    )
    compound_live_alias = engine.normalize_main_ctl_decision(
        {
            **compound_decision,
            "semanticFamily": "cross_surface_status_plus_visible_anchor_and_authority_boundary",
            "answerDisposition": "direct_answer",
        },
        base_deck={"turnId": "turn-compound-current-live-alias", "prompt": "compound current condition"},
        evidence_deck=runtime_body_deck,
    )
    require(
        compound_live_alias.get("semanticFamily") == "compound_current_condition_report"
        and compound_live_alias.get("answerDisposition") == "answer_with_limitation",
        f"live compound current-condition alias must normalize with limitation: {compound_live_alias}",
        failures,
    )
    compound_self_state_alias = engine.normalize_main_ctl_decision(
        {
            **compound_decision,
            "semanticFamily": "cross_surface_self_state_with_visible_anchor_and_authority_boundary",
            "answerDisposition": "direct_answer",
        },
        base_deck={"turnId": "turn-compound-self-state-alias", "prompt": "compound current condition"},
        evidence_deck=runtime_body_deck,
    )
    require(
        compound_self_state_alias.get("semanticFamily") == "compound_current_condition_report"
        and compound_self_state_alias.get("answerDisposition") == "answer_with_limitation",
        f"cross-surface self-state compound alias must normalize with limitation: {compound_self_state_alias}",
        failures,
    )
    compound_state_alias = engine.normalize_main_ctl_decision(
        {
            **compound_decision,
            "semanticFamily": "compound_current_state_with_visible_anchor_and_authority_boundary",
            "answerDisposition": "direct_answer",
            "unresolvedRequiredEvidence": [],
        },
        base_deck={
            "turnId": "turn-compound-current-state-alias",
            "prompt": "compound current condition",
            "turnOrientationFrame": {"selectedOrgans": ["main", "backvoice", "wake"]},
        },
        evidence_deck=runtime_body_deck,
    )
    require(
        compound_state_alias.get("semanticFamily") == "compound_current_condition_report"
        and compound_state_alias.get("answerDisposition") == "answer_with_limitation"
        and any("backvoice_advisory_surface" in item for item in compound_state_alias.get("unresolvedRequiredEvidence", [])),
        f"compound current-state alias must normalize and carry Backvoice advisory boundary: {compound_state_alias}",
        failures,
    )
    compound_boundary_alias = engine.normalize_main_ctl_decision(
        {
            **compound_decision,
            "semanticFamily": "cross_surface_self_runtime_report_with_visible_anchor_and_authority_boundary",
            "answerDisposition": "direct_answer",
            "unresolvedRequiredEvidence": [],
            "answerScope": "Answer current surfaces and state the Backvoice boundary.",
            "forbiddenDrift": ["Do not speculate about unopened backvoice-status/content surfaces."],
        },
        base_deck={"turnId": "turn-compound-boundary-alias", "prompt": "compound current condition"},
        evidence_deck=runtime_body_deck,
    )
    require(
        compound_boundary_alias.get("semanticFamily") == "compound_current_condition_report"
        and compound_boundary_alias.get("answerDisposition") == "answer_with_limitation"
        and any("backvoice_advisory_surface" in item for item in compound_boundary_alias.get("unresolvedRequiredEvidence", [])),
        f"compound boundary fields must generate Backvoice advisory blocked-surface gap: {compound_boundary_alias}",
        failures,
    )
    external_receipt = external_reference.record_receipt(
        workspace,
        {
            "tool": "web_fetch",
            "provider": "controller_read_only_fetch",
            "query": "Sumerian an heaven source fixture",
            "url": "https://oracc.museum.upenn.edu/",
            "title": "ORACC source fixture",
            "snippet": "Fixture receipt for read-only external-reference surface proof.",
            "reliabilityClass": "primary_or_scholarly_reference",
            "turnId": "turn-external-boundary",
            "sessionKey": "test:external-boundary",
            "extractedClaims": [
                {
                    "claimId": "claim_an_heaven",
                    "claimText": "The Sumerian an claim is externally supported by this read-only source receipt fixture.",
                    "sourceUrl": "https://oracc.museum.upenn.edu/",
                }
            ],
        },
    )
    receipt_id = engine.coerce_text((external_receipt.get("receipt") or {}).get("receiptId"))
    external_ref = f"external_reference:{receipt_id}:claim_an_heaven"
    external_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["external_reference_surface"]})
    external_payload = (external_selected.get("openedSurfaces", {}).get("external_reference_surface") or {}).get("externalReferenceSurface", {})
    external_boundary_deck = engine.EvidenceDeck(
        turn_id="turn-external-boundary",
        base_deck_ref="selected_surface_base",
        evidence_requests=[],
        facts=[
            engine.EvidenceFact(
                engine.coerce_text(fact.get("factId")),
                engine.coerce_text(fact.get("factKind")) or "external_reference_evidence",
                engine.coerce_text(fact.get("sourceRole")) or "controller",
                "external_reference_surface",
                engine.coerce_text(fact.get("sourceTurnId")) or None,
                engine.coerce_text(fact.get("sourceTimestamp")) or None,
                engine.coerce_text(fact.get("text")),
                float(fact.get("confidence") or 0.8),
                70,
                1,
                True,
                False,
            )
            for fact in (external_payload.get("facts") if isinstance(external_payload.get("facts"), list) else [])
            if isinstance(fact, dict) and engine.coerce_text(fact.get("factId"))
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    external_boundary_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "authority_boundary_external_verification",
            "requiredSurfaces": ["external_reference_surface"],
            "requiredFactsForAnswer": [external_ref],
            "supportingFacts": [external_ref],
            "answerDisposition": "direct_answer",
            "candidateVisibleAnswer": "Externally supported in this turn: the cited source receipt supports the Sumerian an/heaven boundary.",
            "answerClaimLedger": [
                {
                    "claimId": "external_boundary",
                    "claimType": "external_reference_claim",
                    "claimText": "The external claim is supported by an opened read-only external-reference receipt.",
                    "supportingFactIds": [external_ref],
                    "status": "supported",
                }
            ],
        },
        base_deck={**base, "turnId": "turn-external-boundary", "prompt": "verify this on the internet"},
        evidence_deck=external_boundary_deck,
    )
    external_missing_validation = engine.validate_decision(
        external_boundary_decision,
        external_boundary_deck,
        prompt_text="verify this on the internet",
        selected_evidence_deck={"openedSurfaceIds": []},
    )
    external_opened_validation = engine.validate_decision(
        external_boundary_decision,
        external_boundary_deck,
        prompt_text="verify this on the internet",
        selected_evidence_deck={"openedSurfaceIds": ["external_reference_surface"]},
    )
    external_escalation = surfaces.classify_surface_need_escalation(
        ["external_reference_surface"],
        {"openedSurfaceIds": []},
    )
    require(
        "open_more_required:external_reference_surface" in external_missing_validation.get("issues", [])
        and external_opened_validation.get("status") == "PASS"
        and "external_reference_surface" in external_escalation.get("acceptedSurfaceIds", [])
        and not external_escalation.get("approvalRequiredSurfaceIds"),
        f"read-only external reference must open as bounded evidence, not approval denial: decision={external_boundary_decision} missing={external_missing_validation} opened={external_opened_validation} escalation={external_escalation}",
        failures,
    )
    if failures:
        raise SystemExit("FAIL phase14j_cross_surface_need_escalation_selftest\n- " + "\n- ".join(failures))
    print("PASS phase14j_cross_surface_need_escalation_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
