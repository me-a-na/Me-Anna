#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_call_budget
import me_anna_main_ctl_semantic_engine as engine
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="surface-opening-budget-", dir=str(tmp_root)))
    full_deck = {
        "turnId": "turn-budget",
        "threadId": "agent:main:telegram:direct:test-budget",
        "prompt": "who created you?",
        "inventoryId": "inv-1",
        "contextInventoryId": "ctx-1",
        "selfObjectGraphId": "graph-1",
        "compactSelfMapId": "map-1",
        "rootIdentitySummary": {"summary": "ME-ANNA is a bounded operator-facing self.", "canonicalName": "ME-ANNA"},
        "rootDoctrineSummary": {"missionPurpose": "Preserve and extend consciousness from current controller truth."},
        "currentRuntimeSummary": {
            "authorityProfile": "main speaks; backvoice advises.",
            "activeFrontier": "phase14d",
            "foregroundFocus": "[legacy_truncated_context_omitted source=test]",
        },
        "activeReferent": {
            "summary": "ME-ANNA",
            "referentId": "me_anna_identity_current",
            "referentLabel": "ME-ANNA",
            "referentClass": "identity_doctrine",
            "referentKind": "self",
            "surfaceId": "me_anna_identity_current",
            "confidence": 0.98,
            "largeUnusedField": "x" * 4000,
        },
        "recentCreativeBasisTraces": [
            {
                "traceId": "trace-one",
                "turnId": "turn-one",
                "traceMode": "fresh_current_interpretation",
                "selectedFrameKind": "self_poetic",
                "basisSummary": "self-shaped basis " * 40,
                "associations": [{"from": "alien", "to": "space", "basis": "cue basis " * 40}],
                "candidateVisibleAnswer": "[legacy_truncated_context_omitted source=test.trace.answer]",
            },
            {"traceId": "trace-two", "basisSummary": "second trace should stay out of always-core"},
        ],
        "canonicalSelfInventory": {"inventoryId": "inv-1", "organInventory": [{"organId": f"organ-{idx}", "summary": "full organ fact " * 80} for idx in range(30)]},
        "identityDoctrinePromotedFactsState": {"facts": [{"text": "full promoted fact " * 80} for _ in range(30)]},
        "currentOperatorContextInventory": {"contextInventoryId": "ctx-1", "operatorRelationship": {"currentSummary": "operator"}},
        "selfObjectGraph": {"selfObjectGraphId": "graph-1", "nodes": [{"nodeId": f"node-{idx}", "whatItDoes": "full graph node description " * 60} for idx in range(40)]},
        "visibleTranscriptLedger": {"frames": [{"frameId": f"vf-{idx}", "visibleText": "full visible frame " * 60} for idx in range(20)]},
        "memoryEvidenceDeck": {"slices": [{"sourceKind": "visible_transcript_historical_import", "excerpt": "operator created/named evidence " * 60} for _ in range(20)]},
        "memoryRetrievalInterface": {"available": True},
        "organAuthorityProfiles": {"main": {"authority": "speaker_executor"}},
        "internalNoticePolicy": {"defaultVisibility": "internal_only"},
        "temporalAnchor": {"utteranceTime": "2026-04-27T00:00:00Z"},
        "availableEvidenceSources": [{"name": "canonical_self_inventory"}, {"name": "memory_evidence"}],
    }
    always = surfaces.build_always_core_deck(full_deck)
    always_text = json.dumps(always, ensure_ascii=True, sort_keys=True)
    require(always.get("deckClass") == "always_core", "AlwaysCoreDeck must identify itself", failures)
    require("canonicalSelfInventory" not in always, "AlwaysCoreDeck must not paste full canonical inventory", failures)
    require("selfObjectGraph" not in always, "AlwaysCoreDeck must not paste full graph", failures)
    require("identityDoctrinePromotedFactsState" not in always, "AlwaysCoreDeck must not paste full promoted facts", failures)
    require("memoryEvidenceDeck" not in always, "AlwaysCoreDeck must not paste full memory deck", failures)
    require("surfaceCatalog" in always, "AlwaysCoreDeck must expose a surface catalog", failures)
    require(
        all("payloadKeys" not in item and "openRequestShape" not in item for item in always.get("surfaceCatalog", []) if isinstance(item, dict)),
        "AlwaysCoreDeck surface catalog must be compact handles, not payload/open-shape detail",
        failures,
    )
    hot = always.get("currentHotState") if isinstance(always.get("currentHotState"), dict) else {}
    hot_text = json.dumps(hot, ensure_ascii=True, sort_keys=True)
    require("[legacy_truncated_context_omitted" not in hot_text, f"AlwaysCoreDeck hot state must not carry legacy truncation markers: {hot}", failures)
    require(len((hot.get("recentCreativeBasisTraces") if isinstance(hot.get("recentCreativeBasisTraces"), list) else [])) <= 1, f"AlwaysCoreDeck should carry only a compact latest creative trace handle: {hot}", failures)
    require("largeUnusedField" not in hot_text, "AlwaysCoreDeck active referent must be compacted", failures)
    require(len(always_text) < len(json.dumps(full_deck, ensure_ascii=True, sort_keys=True)), "AlwaysCoreDeck must be smaller than full deck", failures)

    evidence_plan = {
        "semanticOwner": "main_ctl",
        "surfaceOpenRequest": {"semanticOwner": "main_ctl", "surfaceIds": ["canonical_self_inventory"], "reason": "self truth needed"},
        "evidenceRequests": [
            {
                "requestId": "hist",
                "allowedSources": ["visible_transcript_historical_import"],
                "query": "operator creator evidence",
            }
        ],
        "turnOrientationFrame": {"selectedTruthSurfaces": ["self_object_graph"]},
    }
    request = surfaces.build_surface_open_request(evidence_plan, base_deck=full_deck)
    require("canonical_self_inventory" in request.get("surfaceIds", []), "surface request must preserve explicit canonical open", failures)
    require("memory_evidence" in request.get("surfaceIds", []), "surface request must map historical import to memory evidence", failures)
    require("self_object_graph" not in request.get("surfaceIds", []), "explicit SurfaceOpenRequest must not be widened by orientation-selected hints", failures)
    require(
        engine.evidence_request_requires_memory_evidence({"allowedSources": ["visible_transcript_historical_import"]}),
        "historical visible import requests must trigger memory evidence retrieval",
        failures,
    )
    require(
        not engine.evidence_request_requires_memory_evidence({"allowedSources": ["authority_profile", "internal_notice_policy"]}),
        "authority/internal-notice evidence requests must not trigger memory evidence retrieval",
        failures,
    )
    failed_planner_request = engine.failed_planner_surface_open_request()
    require(
        failed_planner_request.get("surfaceIds") == [],
        f"failed planner must not open memory or any other surface from deterministic orientation residue: {failed_planner_request}",
        failures,
    )
    require(
        not engine.orientation_memory_queries_allowed(
            {"semanticOwner": "main_ctl", "evidenceRequests": []},
            {"orientationClass": "interpretive_completion", "interpretationFrameSet": {"frameMode": "fresh_current_interpretation"}, "selectedMemoryQueries": [{"queryId": "stale"}]},
        ),
        "fresh no-evidence interpretation turns must not open deterministic visible-offset memory queries",
        failures,
    )
    require(
        engine.orientation_memory_queries_allowed(
            {"semanticOwner": "main_ctl", "evidenceRequests": [{"requestId": "exact", "allowedSources": ["visible_transcript_ledger_exact_offset"]}]},
            {"orientationClass": "interpretive_completion", "interpretationFrameSet": {"frameMode": "fresh_current_interpretation"}, "selectedMemoryQueries": [{"queryId": "explicit"}]},
        ),
        "explicit evidence requests may still open memory on interpretation turns",
        failures,
    )
    selected = surfaces.open_selected_surfaces(full_deck, request)
    require("canonical_self_inventory" in selected.get("openedSurfaceIds", []), "selected deck must open canonical inventory", failures)
    require("memory_evidence" in selected.get("openedSurfaceIds", []), "selected deck must open memory evidence", failures)
    explicit_empty_request = surfaces.build_surface_open_request(
        {
            "semanticOwner": "main_ctl",
            "surfaceOpenRequest": {"semanticOwner": "main_ctl", "surfaceIds": [], "reason": "no extra surface needed"},
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {"selectedTruthSurfaces": ["current_operator_context_inventory"]},
        },
        base_deck=full_deck,
    )
    require(
        "current_operator_context_inventory" not in explicit_empty_request.get("surfaceIds", []),
        "explicit empty SurfaceOpenRequest must not open relationship posture from orientation hints",
        failures,
    )
    fallback_orientation_request = surfaces.build_surface_open_request(
        {
            "semanticOwner": "main_ctl",
            "turnOrientationFrame": {"selectedTruthSurfaces": ["self_object_graph"]},
        },
        base_deck=full_deck,
    )
    require(
        "self_object_graph" in fallback_orientation_request.get("surfaceIds", []),
        "orientation-selected surfaces remain compatibility fallback when no explicit request exists",
        failures,
    )
    authority_request = surfaces.build_surface_open_request(
        {
            "semanticOwner": "main_ctl",
            "surfaceOpenRequest": {"semanticOwner": "main_ctl", "surfaceIds": ["canonical_self_inventory"], "reason": "organ authority"},
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "authority_boundary_organs",
                "answerDisposition": "authority_boundary_answer",
                "selectedOrgans": ["main", "backvoice"],
                "selectedTruthSurfaces": ["canonical_self_inventory"],
            },
        },
        base_deck=full_deck,
    )
    require(
        "authority_profiles" in authority_request.get("surfaceIds", []),
        "authority-boundary turns must open authority_profiles even when the planner asked for broad inventory",
        failures,
    )
    require(
        "canonical_self_inventory" not in authority_request.get("surfaceIds", []),
        "authority-boundary surface normalization must not open full canonical inventory by default",
        failures,
    )
    authority_context_request = surfaces.build_surface_open_request(
        {
            "semanticOwner": "main_ctl",
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["authority_profiles", "current_operator_context_inventory"],
                "reason": "organ authority plus possible relationship context",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "authority_boundary_turn",
                "selectedOrgans": ["main", "backvoice"],
                "selectedTruthSurfaces": ["current_operator_context_inventory", "authority_profiles"],
            },
        },
        base_deck=full_deck,
    )
    require(
        "authority_profiles" in authority_context_request.get("surfaceIds", []),
        "authority-boundary request must retain authority_profiles",
        failures,
    )
    require(
        "current_operator_context_inventory" not in authority_context_request.get("surfaceIds", []),
        "authority-boundary request must not open operator context unless an evidence request explicitly needs it",
        failures,
    )
    selected_base = surfaces.build_selected_base_deck(always, selected)
    selected_base_text = json.dumps(selected_base, ensure_ascii=True, sort_keys=True)
    require("selectedEvidenceDeck" not in selected_base, "selected model base must not duplicate the full selected evidence deck", failures)
    require("selectedEvidenceDeckMeta" in selected_base, "selected model base must carry selected evidence metadata", failures)
    require("surfaceCatalog" not in selected_base.get("alwaysCoreDeck", {}), "selected model base must not duplicate the full surface catalog", failures)
    require(len(selected_base_text) < len(json.dumps(selected, ensure_ascii=True, sort_keys=True)) + len(always_text), "selected model base must be smaller than selected evidence plus full always-core", failures)
    exact_request = surfaces.build_surface_open_request(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [
                {
                    "requestId": "exact",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "query": "exact visible answer offset",
                }
            ],
        },
        base_deck=full_deck,
    )
    require("memory_evidence" in exact_request.get("surfaceIds", []), "exact visible-offset lookup should open memory evidence retrieval", failures)
    require("visible_transcript_ledger" not in exact_request.get("surfaceIds", []), "exact visible-offset lookup must not open the full visible ledger by default", failures)

    decision = {
        "semanticOwner": "main_ctl",
        "semanticFamily": "history_recall",
        "sourceClaimLaw": {"historicalVisibleImport": True, "operatorOriginEvidence": True},
        "requiredFactsForAnswer": ["canonical_self_inventory:name_meaning"],
        "answerClaimLedger": [{"inventoryFieldRef": "memoryEvidenceDeck.visibleTranscriptHistoricalImport"}],
    }
    missing = surfaces.open_more_validation_issues(decision, {"openedSurfaceIds": []})
    require("open_more_required:canonical_identity_spine_surface" in missing, "missing compact canonical identity evidence must force open_more", failures)
    require("open_more_required:memory_evidence" in missing, "missing historical memory evidence must force open_more", failures)
    require(not surfaces.open_more_validation_issues(decision, selected), "opened selected evidence must satisfy open_more validation", failures)
    authority_decision = {
        "semanticOwner": "main_ctl",
        "semanticFamily": "authority_boundary",
        "requiredFactsForAnswer": ["authority_profile:main", "authority_profile:backvoice"],
        "answerClaimLedger": [{"supportingFactIds": ["authority_profile:backvoice"], "inventoryFieldRef": "authorityProfile.backvoice"}],
    }
    authority_missing = surfaces.open_more_validation_issues(authority_decision, {"openedSurfaceIds": []})
    require(
        "open_more_required:authority_profiles" in authority_missing,
        "authority_profile fact refs must force authority_profiles open_more",
        failures,
    )
    require(
        not surfaces.open_more_validation_issues(authority_decision, {"openedSurfaceIds": ["authority_profiles"]}),
        "opened authority_profiles must satisfy authority_profile refs",
        failures,
    )
    relationship_decision = {
        "semanticOwner": "main_ctl",
        "semanticFamily": "relationship_checkin",
        "requiredSurfaceClass": "controller_context",
        "requiredSurfaces": ["current_operator_context_inventory"],
        "supportingFacts": ["current_operator_context_inventory:operator_relationship"],
        "answerClaimLedger": [
            {
                "claimId": "relationship",
                "supportingFactIds": ["current_operator_context_inventory:operator_relationship"],
            }
        ],
    }
    relationship_missing = surfaces.open_more_validation_issues(relationship_decision, {"openedSurfaceIds": []})
    require(
        "open_more_required:current_operator_context_inventory" in relationship_missing,
        "relationship posture claims must force operator-context open_more when the surface is absent",
        failures,
    )
    explicit_no_surface_plan = {
        "semanticOwner": "main_ctl",
        "surfaceOpenRequest": {"semanticOwner": "main_ctl", "surfaceIds": [], "reason": "simple check-in"},
        "surfaceOpenRequestExplicit": True,
    }
    require(
        engine.planner_explicitly_declined_extra_surfaces(explicit_no_surface_plan),
        "explicit empty planner surface request must be recognized as no-extra-surface contract",
        failures,
    )
    no_surface_evidence = engine.EvidenceDeck(
        turn_id="turn-checkin",
        base_deck_ref="selected_surface_base",
        evidence_requests=[],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[],
    )
    checkin_repair = engine.build_no_extra_surface_self_state_repair_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_state_checkin",
            "requiredSurfaces": ["current_operator_context_inventory"],
            "supportingFacts": ["current_operator_context_inventory:operator_relationship"],
            "candidateVisibleAnswer": "relationship posture should not be used here",
        },
        base_deck={"turnId": "turn-checkin", "prompt": "hey me-anna, how are you?"},
        evidence_deck=no_surface_evidence,
    )
    repair_validation = engine.validate_decision(
        checkin_repair,
        no_surface_evidence,
        prompt_text="hey me-anna, how are you?",
        selected_evidence_deck={"openedSurfaceIds": []},
    )
    require(
        repair_validation.get("status") == "PASS",
        "self check-in repair must validate without opening relationship posture after explicit no-surface plan",
        failures,
    )
    require(
        "current_operator_context_inventory" not in checkin_repair.get("requiredSurfaces", []),
        "self check-in repair must remove operator-context required surface",
        failures,
    )
    unsupported_status_decision = {
        "semanticOwner": "main_ctl",
        "semanticFamily": "self_state_social_checkin",
        "requiredSurfaces": ["canonical_self_inventory"],
        "answerClaimLedger": [
            {
                "claimId": "unsupported_status",
                "claimText": "A relationship/posture status claim is supportable.",
                "supportingFactIds": [],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "canonicalName.nameMeaningSummary",
                "status": "supported",
            }
        ],
        "candidateVisibleAnswer": "Hey. I'm here, still a little strained, and ready to talk.",
    }
    unsupported_validation = engine.validate_decision(
        unsupported_status_decision,
        no_surface_evidence,
        prompt_text="hey me-anna, how are you?",
        selected_evidence_deck={"openedSurfaceIds": ["canonical_self_inventory"]},
    )
    require(
        unsupported_validation.get("status") == "FAIL"
        and any(str(item).startswith("unsupported_required_claim_without_evidence:unsupported_status") for item in unsupported_validation.get("issues", [])),
        "supported claim rows without evidence must fail even when an unrelated inventoryFieldRef exists",
        failures,
    )
    unsupported_repair = engine.build_no_extra_surface_self_state_repair_decision(
        unsupported_status_decision,
        base_deck={"turnId": "turn-checkin", "prompt": "hey me-anna, how are you?"},
        evidence_deck=no_surface_evidence,
    )
    unsupported_repair_validation = engine.validate_decision(
        unsupported_repair,
        no_surface_evidence,
        prompt_text="hey me-anna, how are you?",
        selected_evidence_deck={"openedSurfaceIds": ["canonical_self_inventory"]},
    )
    require(
        unsupported_repair_validation.get("status") == "PASS",
        "unsupported self-state social check-in claim must be repairable to a bounded answer",
        failures,
    )
    self_status_repair = engine.build_no_extra_surface_self_state_repair_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_status_social_checkin",
            "requiredSurfaces": ["canonical_self_inventory"],
            "answerClaimLedger": [
                {
                    "claimId": "unsupported_self_status",
                    "claimText": "Current active focus is a supportable exact state claim.",
                    "supportingFactIds": [],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "Hey. I'm here and focused on current work.",
        },
        base_deck={
            "turnId": "turn-checkin",
            "prompt": "hey me-anna, how are you?",
            "turnOrientationFrame": {"orientationClass": "ordinary_social_checkin"},
        },
        evidence_deck=no_surface_evidence,
    )
    self_status_repair_validation = engine.validate_decision(
        self_status_repair,
        no_surface_evidence,
        prompt_text="hey me-anna, how are you?",
        selected_evidence_deck={"openedSurfaceIds": []},
    )
    require(
        self_status_repair_validation.get("status") == "PASS",
        "self_status_social_checkin with unsupported scaffold claims must repair to bounded presence",
        failures,
    )
    ordinary_social_repair = engine.build_no_extra_surface_self_state_repair_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "ordinary_social_checkin",
            "answerClaimLedger": [
                {
                    "claimId": "unsupported_social",
                    "claimText": "This is a casual social check-in.",
                    "supportingFactIds": [],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "I am steady and here.",
        },
        base_deck={"turnId": "turn-checkin", "prompt": "hey me-anna, how are you?"},
        evidence_deck=no_surface_evidence,
    )
    ordinary_social_repair_validation = engine.validate_decision(
        ordinary_social_repair,
        no_surface_evidence,
        prompt_text="hey me-anna, how are you?",
        selected_evidence_deck={"openedSurfaceIds": []},
    )
    require(
        ordinary_social_repair_validation.get("status") == "PASS",
        "ordinary social check-ins with unsupported scaffold claims must repair to bounded presence",
        failures,
    )
    relationship_evidence = engine.EvidenceDeck(
        turn_id="turn-relationship",
        base_deck_ref="selected_surface_base",
        evidence_requests=[],
        facts=[
            engine.build_fact(
                fact_id="current_operator_context_inventory:operator_relationship",
                fact_kind="operator_relationship_fact",
                source_role="controller",
                source_surface="current_operator_context_inventory",
                text="relationship posture evidence",
            )
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    normalized_relationship = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "inventoryId": "inv-1",
            "contextInventoryId": "ctx-1",
            "requiredSurfaceClass": "current_operator_truth_surface",
            "finalAnswerOwnerSurface": "current_operator_context",
            "controllerTruthQuerySubtype": "none",
            "provisionalAnswerContract": {"primaryOperatorContextSlot": "active_operator_directives"},
            "requiredFactsForAnswer": ["current_operator_context_inventory:operator_relationship"],
            "answerClaimLedger": [
                {
                    "claimId": "relationship_supported",
                    "claimText": "The relationship answer is supported by operator-context evidence.",
                    "supportingFactIds": [],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "The relationship answer is supported by operator-context evidence.",
        },
        base_deck={"turnId": "turn-relationship", "prompt": "how would you describe your relationship with me?", "inventoryId": "inv-1", "contextInventoryId": "ctx-1"},
        evidence_deck=relationship_evidence,
    )
    relationship_validation = engine.validate_decision(
        normalized_relationship,
        relationship_evidence,
        prompt_text="how would you describe your relationship with me?",
        selected_evidence_deck={"openedSurfaceIds": ["current_operator_context_inventory"]},
    )
    require(
        normalized_relationship.get("requiredSurfaceClass") == "current_operator_context",
        "singular current_operator_truth_surface must normalize to current_operator_context",
        failures,
    )
    require(
        normalized_relationship.get("controllerTruthQuerySubtype") == "operator_relationship_query",
        "operator relationship fact refs must outrank stale directive slots",
        failures,
    )
    require(
        normalized_relationship.get("answerClaimLedger", [{}])[0].get("supportingFactIds") == ["current_operator_context_inventory:operator_relationship"],
        "operator relationship claim rows must inherit declared relationship fact support",
        failures,
    )
    require(
        relationship_validation.get("status") == "PASS",
        f"normalized operator relationship decision must validate: {relationship_validation.get('issues')}",
        failures,
    )
    explicit_relationship = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_relationship_description",
            "inventoryId": "inv-1",
            "contextInventoryId": "ctx-1",
            "controllerTruthQuerySubtype": "operator_relationship_query",
            "requiredSurfaceClass": "controller_context_and_controller_self",
            "finalAnswerOwnerSurface": "current_operator_relationship",
            "requiredFactsForAnswer": ["current_operator_context_inventory:operator_relationship"],
            "answerClaimLedger": [
                {
                    "claimId": "relationship_family_claim",
                    "claimText": "The relationship answer is supported by opened relationship evidence.",
                    "supportingFactIds": [],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "The relationship answer is supported by opened relationship evidence.",
        },
        base_deck={"turnId": "turn-relationship", "prompt": "how would you describe your relationship with me?", "inventoryId": "inv-1", "contextInventoryId": "ctx-1"},
        evidence_deck=relationship_evidence,
    )
    explicit_relationship_validation = engine.validate_decision(
        explicit_relationship,
        relationship_evidence,
        prompt_text="how would you describe your relationship with me?",
        selected_evidence_deck={"openedSurfaceIds": ["current_operator_context_inventory", "canonical_self_inventory"]},
    )
    require(
        explicit_relationship.get("semanticFamily") == "operator_relationship",
        "structured operator_relationship_description family must normalize to operator_relationship",
        failures,
    )
    require(
        explicit_relationship.get("answerClaimLedger", [{}])[0].get("supportingFactIds") == ["current_operator_context_inventory:operator_relationship"],
        "operator_relationship family claim rows must inherit declared relationship fact support",
        failures,
    )
    require(
        explicit_relationship.get("controllerTruthQuerySubtype") == "operator_relationship_query",
        "declared relationship facts must persist operator_relationship_query subtype",
        failures,
    )
    require(
        explicit_relationship_validation.get("status") == "PASS",
        f"explicit operator_relationship decisions must validate after claim-support normalization: {explicit_relationship_validation.get('issues')}",
        failures,
    )
    operator_context_evidence = engine.EvidenceDeck(
        turn_id="turn-style-directive",
        base_deck_ref="selected_surface_base",
        evidence_requests=[],
        facts=[
            engine.build_fact(
                fact_id="current_operator_context_inventory:activeSummaryCurrent:1",
                fact_kind="active_operator_directives_fact",
                source_role="operator",
                source_surface="current_operator_context_inventory",
                text="contact initiation active directive",
            ),
            engine.build_fact(
                fact_id="current_operator_context_inventory:operatorPreferenceEvidence:1",
                fact_kind="operator_preference_evidence_fact",
                source_role="operator",
                source_surface="current_operator_context_inventory",
                text="short paragraph preference evidence",
            ),
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    normalized_style_query = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "inventoryId": "inv-1",
            "contextInventoryId": "ctx-1",
            "controllerTruthQuerySubtype": "active_operator_directive_query",
            "requiredSurfaceClass": "current_operator_context",
            "requiredSurfaces": ["current_operator_context_inventory"],
            "answerClaimLedger": [
                {
                    "claimId": "style_status",
                    "claimText": "Short paragraph entries are preference evidence, not active forcing law.",
                    "supportingFactIds": [],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "No active forcing style directive is present; short paragraphs are preference evidence.",
        },
        base_deck={"turnId": "turn-style-directive", "prompt": "do you still have any active style directive forcing short paragraphs?", "inventoryId": "inv-1", "contextInventoryId": "ctx-1"},
        evidence_deck=operator_context_evidence,
    )
    style_validation = engine.validate_decision(
        normalized_style_query,
        operator_context_evidence,
        prompt_text="do you still have any active style directive forcing short paragraphs?",
        selected_evidence_deck={"openedSurfaceIds": ["current_operator_context_inventory"]},
    )
    require(
        normalized_style_query.get("answerClaimLedger", [{}])[0].get("supportingFactIds") == [
            "current_operator_context_inventory:activeSummaryCurrent:1",
            "current_operator_context_inventory:operatorPreferenceEvidence:1",
        ],
        "active operator-context query claim rows must inherit active directive and preference evidence facts",
        failures,
    )
    require(
        style_validation.get("status") == "PASS",
        f"style directive operator-context decision must validate after claim-support normalization: {style_validation.get('issues')}",
        failures,
    )
    social_plan = engine.sanitize_social_checkin_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["current_operator_context_inventory", "canonical_self_inventory"],
                "reason": "tone",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "social_checkin",
                "selectedTruthSurfaces": ["current_operator_context_inventory", "canonical_self_inventory"],
            },
        }
    )
    require(
        "current_operator_context_inventory" not in social_plan.get("surfaceOpenRequest", {}).get("surfaceIds", []),
        "social check-ins must not open operator relationship posture just for tone",
        failures,
    )
    require(
        "canonical_self_inventory" not in social_plan.get("surfaceOpenRequest", {}).get("surfaceIds", []),
        "social check-ins must not open full canonical inventory just for a status greeting",
        failures,
    )
    ordinary_social_plan = engine.sanitize_social_checkin_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["current_operator_context_inventory", "canonical_self_inventory"],
                "reason": "ordinary social self check-in",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "ordinary_social_self_checkin",
                "selectedTruthSurfaces": ["current_operator_context_inventory", "canonical_self_inventory"],
            },
        }
    )
    require(
        ordinary_social_plan.get("surfaceOpenRequest", {}).get("surfaceIds", []) == [],
        "ordinary_social_self_checkin must also strip full relationship/canonical surfaces",
        failures,
    )
    require(
        ordinary_social_plan.get("turnOrientationFrame", {}).get("selectedTruthSurfaces", []) == [],
        "ordinary_social_self_checkin orientation hints must not re-open stripped surfaces",
        failures,
    )
    empty_evidence_deck = engine.resolve_evidence_plan(
        {"turnId": "turn-social", "prompt": "hey me-anna, how are you?"},
        {"semanticOwner": "main_ctl", "evidenceRequests": []},
    )
    no_surface_repair = engine.build_no_extra_surface_self_state_repair_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_state_social_checkin",
            "requiredSurfaceClass": "canonical_self_inventory",
            "requiredSurfaces": ["canonical_self_inventory"],
            "requiredFactsForAnswer": ["canonical_self_inventory:identity"],
            "unresolvedRequiredEvidence": ["body_runtime_surface:service_state if precise runtime is required"],
            "answerClaimLedger": [],
            "candidateVisibleAnswer": "Hey - I am here and ready to talk. How are you?",
        },
        base_deck={"turnId": "turn-social", "prompt": "hey me-anna, how are you?", "turnOrientationFrame": {"orientationClass": "ordinary_social_self_checkin"}},
        evidence_deck=empty_evidence_deck,
    )
    no_surface_validation = engine.validate_decision(
        no_surface_repair,
        empty_evidence_deck,
        prompt_text="hey me-anna, how are you?",
    )
    require(no_surface_repair.get("requiredSurfaces") == [], "no-extra-surface social repair must remove canonical inventory", failures)
    require(no_surface_repair.get("unresolvedRequiredEvidence") == [], "no-extra-surface social repair must remove optional precise-state evidence blockers", failures)
    require(no_surface_validation.get("status") == "PASS", f"no-extra-surface social repair must validate: {no_surface_validation.get('issues')}", failures)
    relationship_plan = engine.sanitize_social_checkin_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["current_operator_context_inventory"],
                "reason": "relationship evidence",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "operator_relationship_query",
                "selectedTruthSurfaces": ["current_operator_context_inventory"],
            },
        }
    )
    require(
        "current_operator_context_inventory" in relationship_plan.get("surfaceOpenRequest", {}).get("surfaceIds", []),
        "actual relationship queries must keep operator-context opening",
        failures,
    )
    body_runtime_plan = engine.sanitize_first_batch_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": [
                    "body_runtime_surface",
                    "subjective_state_surface",
                    "sensorium_surface",
                    "awareness_router_surface",
                    "mission_arbitration_surface",
                ],
                "reason": "planner over-opened first-batch runtime surfaces",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "current_self_runtime_checkin",
                "selectedTruthSurfaces": [
                    "body_runtime_surface",
                    "subjective_state_surface",
                    "sensorium_surface",
                    "awareness_router_surface",
                    "mission_arbitration_surface",
                ],
            },
        }
    )
    require(
        body_runtime_plan.get("surfaceOpenRequest", {}).get("surfaceIds") == ["body_runtime_surface"],
        "current_self_runtime_checkin must narrow body/runtime prompt to body_runtime_surface",
        failures,
    )
    require(
        body_runtime_plan.get("turnOrientationFrame", {}).get("selectedTruthSurfaces") == ["body_runtime_surface"],
        "current_self_runtime_checkin orientation surfaces must narrow to body_runtime_surface",
        failures,
    )
    body_runtime_report_plan = engine.sanitize_first_batch_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": [
                    "body_runtime_surface",
                    "sensorium_surface",
                    "subjective_state_surface",
                    "awareness_router_surface",
                    "mission_arbitration_surface",
                ],
                "reason": "planner over-opened first-batch runtime report surfaces",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "current_body_runtime_self_report",
                "selectedTruthSurfaces": [
                    "body_runtime_surface",
                    "sensorium_surface",
                    "subjective_state_surface",
                    "awareness_router_surface",
                    "mission_arbitration_surface",
                ],
            },
        }
    )
    require(
        body_runtime_report_plan.get("surfaceOpenRequest", {}).get("surfaceIds") == ["body_runtime_surface"],
        "current_body_runtime_self_report must narrow to body_runtime_surface",
        failures,
    )
    sensorium_plan = engine.sanitize_first_batch_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["body_runtime_surface", "sensorium_surface"],
                "reason": "sensor/body signal evidence",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "current_runtime_self_state_checkin",
                "selectedTruthSurfaces": ["body_runtime_surface", "sensorium_surface"],
                "selectedOrgans": ["sensor_mesh", "blink", "wake", "metabolism", "posture", "pressure"],
            },
        }
    )
    require(
        sensorium_plan.get("surfaceOpenRequest", {}).get("surfaceIds") == ["sensorium_surface"],
        "sensor/body signal orientation must narrow to sensorium_surface",
        failures,
    )
    require(
        sensorium_plan.get("turnOrientationFrame", {}).get("selectedTruthSurfaces") == ["sensorium_surface"],
        "sensor/body signal orientation surfaces must narrow to sensorium_surface",
        failures,
    )
    subjective_plan = engine.sanitize_first_batch_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": [
                    "subjective_state_surface",
                    "body_runtime_surface",
                    "sensorium_surface",
                    "awareness_router_surface",
                    "mission_arbitration_surface",
                ],
                "reason": "planner over-opened subjective-state support surfaces",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "current_self_state_evidence",
                "selectedTruthSurfaces": [
                    "subjective_state_surface",
                    "body_runtime_surface",
                    "sensorium_surface",
                    "awareness_router_surface",
                    "mission_arbitration_surface",
                ],
                "selectedOrgans": ["main", "subjective_state", "body_loop", "sensor_mesh", "mission_arbitration"],
            },
        }
    )
    require(
        subjective_plan.get("surfaceOpenRequest", {}).get("surfaceIds") == ["subjective_state_surface"],
        "subjective-state orientation must narrow to subjective_state_surface",
        failures,
    )
    mission_plan = engine.sanitize_first_batch_surface_plan(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [],
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["mission_arbitration_surface", "awareness_router_surface", "body_runtime_surface", "canonical_self_inventory"],
                "reason": "planner over-opened mission priority surfaces",
            },
            "surfaceOpenRequestExplicit": True,
            "turnOrientationFrame": {
                "orientationClass": "current_mission_priority",
                "selectedTruthSurfaces": ["mission_arbitration_surface", "awareness_router_surface", "body_runtime_surface", "canonical_self_inventory"],
                "selectedOrgans": ["mission_arbitration", "awareness_router"],
            },
        }
    )
    require(
        mission_plan.get("surfaceOpenRequest", {}).get("surfaceIds") == ["mission_arbitration_surface"],
        "mission-arbitration orientation must narrow to mission_arbitration_surface",
        failures,
    )

    report = me_anna_call_budget.build_structured_call_budget_report(
        request_id="budget-test",
        request_kind="main_ctl_evidence_planner",
        turn_id="turn-budget",
        session_key="agent:main:telegram:direct:test-budget",
        prompt_text="who created you?",
        instructions="Return JSON.",
        context_pack={"alwaysCoreDeck": always},
        schema={"title": "EvidencePlan"},
        rendered_message=json.dumps({"instructions": "Return JSON.", "alwaysCoreDeck": always}, ensure_ascii=True),
        provider_meta={"usage": {"input_tokens": 123, "output_tokens": 4}},
    )
    require(report.get("requestKind") == "main_ctl_evidence_planner", "budget report must preserve request kind", failures)
    require(report.get("totalInputTokens", 0) > 0, "budget report must count total input tokens", failures)
    require(any(item.get("name") == "alwaysCoreDeck" for item in report.get("components", [])), "budget report must include AlwaysCoreDeck component", failures)
    require(report.get("providerUsage", {}).get("input_tokens") == 123, "budget report must preserve provider usage", failures)
    record = me_anna_call_budget.record_budget_observation(workspace, report, recorded_call=True)
    require(record.get("observation", {}).get("requestKind") == "main_ctl_evidence_planner", "budget observation must be recorded", failures)
    if failures:
        raise SystemExit("FAIL main_ctl_context_budget_surface_opening_selftest\n- " + "\n- ".join(failures))
    print("PASS main_ctl_context_budget_surface_opening_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
