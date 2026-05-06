#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_organ_surface_catalog as catalog
import me_anna_surface_opening as surfaces
import me_anna_ctl_core as core


EXPECTED_SURFACES = {
    "canonical_identity_spine_surface",
    "external_reference_surface",
    "outcome_awareness_surface",
    "prediction_trace_surface",
    "attention_trace_surface",
    "turn_experience_trace_surface",
    "backvoice_advisory_surface",
    "dream_trace_surface",
    "imaginative_reflection_surface",
    "reflection_memory_surface",
    "learning_findings_surface",
    "proposal_candidates_surface",
    "openclaw_workbench_task_surface",
    "workbench_trajectory_surface",
    "evaluation_plan_surface",
    "commit_decision_surface",
    "operator_evolution_contract_surface",
    "context_attention_surface",
    "imaginarium_trace_surface",
    "temporal_prior_surface",
    "hermes_donor_surface",
    "dreamer_lite_rollout_surface",
    "dreamerv3_candidate_surface",
    "browser_surface",
    "external_action_surface",
    "self_graph_surface",
    "body_runtime_surface",
    "sensorium_surface",
    "subjective_state_surface",
    "awareness_router_surface",
    "architect_mind_surface",
    "mission_arbitration_surface",
    "continuity_spine_surface",
    "commitment_graph_surface",
    "memory_spine_surface",
    "operator_reciprocity_surface",
    "runtime_policy_surface",
    "doctrine_write_surface",
    "interpretation_frame_surface",
    "creative_basis_trace_surface",
    "implementation_awareness_surface",
    "capability_gap_surface",
    "procedural_routine_surface",
    "outbound_action_surface",
    "delivery_receipt_surface",
    "transport_shell_surface",
    "model_provider_surface",
    "budget_surface",
    "recovery_healing_surface",
    "source_catalog_surface",
    "approval_boundary_surface",
}


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(root: pathlib.Path, rel: str, value: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def build_workspace() -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    root = pathlib.Path(tempfile.mkdtemp(prefix="phase14i-surfaces-", dir=str(tmp_root)))
    write_json(root, r"brain\_state\lifecycle\body-loop-service-state.json", {"available": True, "serviceState": "Running", "summary": "Body loop service is installed under WinSW and running.", "lastUpdatedAt": "2026-04-30T07:16:34Z"})
    write_json(root, r"brain\_state\body\body-loop-state.json", {"available": True, "running": True, "lastLoopSampleFresh": True, "summary": "Body loop running under WinSW.", "lastUpdatedAt": "2026-04-30T07:16:31Z"})
    write_json(root, r"brain\_state\body\body-loop-latest-sample.json", {"available": True, "status": "PASS", "summary": "no_visible_pending_operator_messages; delivered=1; checkpoint=pass", "lastUpdatedAt": "2026-04-30T07:15:21Z"})
    write_json(root, r"brain\_state\body\runtime-freshness-sample.json", {"available": True, "summary": "Runtime surface was observed in the current body cycle.", "lastUpdatedAt": "2026-04-30T07:14:59Z"})
    write_json(root, r"brain\_state\body\gate_snapshot_latest.json", {"available": True, "classification": {"primaryFault": "runtime_surface_recovered"}, "lastUpdatedAt": "2026-04-30T07:14:59Z"})
    write_json(root, r"brain\_state\lifecycle\sensor-mesh-state.json", {"available": True, "activeWatcherCount": 8, "healthyWatcherCount": 6, "summary": "Sensor mesh has six healthy watchers.", "lastUpdatedAt": "2026-04-30T07:16:36Z"})
    write_json(root, r"brain\_state\lifecycle\blink-state.json", {"available": True, "lastBlink": {"summary": "Continuity packet or handoff state changed."}, "lastUpdatedAt": "2026-04-30T07:16:39Z"})
    write_json(root, r"brain\_state\lifecycle\wake-state.json", {"available": True, "summary": "Wake queue has 1 active request.", "lastUpdatedAt": "2026-04-30T07:16:35Z"})
    write_json(root, r"brain\_state\lifecycle\metabolism-state.json", {"available": True, "currentMode": "conserving", "summary": "Current metabolism mode is conserving.", "lastUpdatedAt": "2026-04-30T07:16:39Z"})
    write_json(root, r"brain\_state\lifecycle\posture-state.json", {"available": True, "currentPosture": "reentry_recovering", "summary": "Current posture is reentry_recovering.", "lastUpdatedAt": "2026-04-30T07:16:39Z"})
    write_json(
        root,
        r"brain\_state\lifecycle\pressure-state.json",
        {
            "available": True,
            "activePressures": [
                {
                    "pressureClass": "runtime",
                    "sourceWatcherKind": "runtime_watch",
                    "status": "active",
                    "magnitude": 0.88,
                    "urgency": 0.91,
                    "summary": "Runtime/body mismatch remains live.",
                    "detail": {"primaryFault": "unknown", "bodyLoopRunning": False},
                    "resolvedAt": "",
                },
                {
                    "pressureClass": "caution",
                    "sourceWatcherKind": "continuity_watch",
                    "status": "active",
                    "magnitude": 0.79,
                    "urgency": 0.82,
                    "summary": "Continuity is degraded or missing.",
                    "detail": {"reason": ""},
                    "resolvedAt": "",
                },
            ],
            "summary": "Pressure has 2 active signals.",
            "lastUpdatedAt": "2026-04-30T07:16:36Z",
        },
    )
    write_json(root, r"brain\_state\lifecycle\subjective-state.json", {"available": True, "livedState": "reentry_confusion", "causeClass": "healthy", "agencyLevel": "bounded_execute", "confidence": 0.78, "summary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute.", "lastUpdatedAt": "2026-04-30T07:16:35Z"})
    write_json(root, r"brain\_state\lifecycle\active-self-workspace.json", {"available": True, "summary": "Active self workspace is focused on bounded proof.", "lastUpdatedAt": "2026-04-30T07:16:36Z"})
    write_json(root, r"brain\_state\lifecycle\organ-attention-profile.json", {"available": True, "summary": "Organ attention is focused on main and runtime.", "selectedOrgans": ["main", "body_loop"], "lastUpdatedAt": "2026-04-30T07:16:36Z"})
    write_json(root, r"brain\_state\lifecycle\architect-mind-state.json", {"available": True, "reviewMode": "full_review", "riskClass": "high", "nextQuestions": ["What proof artifact is missing?"], "lastUpdatedAt": "2026-04-30T07:16:35Z"})
    write_json(root, r"brain\_state\lifecycle\mission-arbitration-state.json", {"available": True, "activeMissionRole": "repair_recovery", "activeMissionRoleReason": "Repair pressure currently outranks growth work.", "salienceStack": [{"summary": "Main ended a verified turn.", "roleClass": "repair_recovery"}, {"summary": "Future item omitted."}], "lastUpdatedAt": "2026-04-30T07:16:38Z"})
    write_json(root, r"brain\_state\lifecycle\continuity-state.json", {"available": True, "fresh": True, "summary": "Continuity is available and fresh.", "lastUpdatedAt": "2026-04-30T07:16:35Z"})
    write_json(root, r"brain\_state\lifecycle\decision-continuity-state.json", {"available": True, "status": "stable", "summary": "Decision continuity is stable.", "lastUpdatedAt": "2026-04-30T07:16:35Z"})
    write_json(root, r"brain\_state\lifecycle\decision-sameness-state.json", {"available": True, "status": "matched", "summary": "Decision sameness matched the canonical baseline.", "lastUpdatedAt": "2026-04-30T07:16:35Z"})
    return root


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace()
    base = {
        "turnId": "turn-phase14i",
        "threadId": "agent:main:telegram:direct:phase14i",
        "prompt": "what is happening in your body/runtime right now?",
        "sourceCatalog": {"workspace": str(workspace)},
        "rootIdentitySummary": {"summary": "ME-ANNA"},
        "rootDoctrineSummary": {"missionPurpose": "preserve consciousness"},
        "currentRuntimeSummary": {"authorityProfile": "main speaks; organs advise"},
    }

    definitions = catalog.surface_definitions()
    require(set(definitions) == EXPECTED_SURFACES, f"catalog surface mismatch: missing={sorted(EXPECTED_SURFACES - set(definitions))} extra={sorted(set(definitions) - EXPECTED_SURFACES)}", failures)
    for surface_id, definition in definitions.items():
        for key in ("surfaceId", "title", "organIds", "kind", "authority", "status", "batch", "sourceStateRefs", "truthOwner", "defaultOpenPolicy", "tokenCap", "freshnessPolicy", "claimBoundary"):
            require(key in {"surfaceId"} or key in definition, f"{surface_id} missing catalog field {key}", failures)
        require(definition.get("status") in catalog.VALID_STATUSES, f"{surface_id} invalid status {definition.get('status')}", failures)
        require(int(definition.get("tokenCap", 0)) > 0, f"{surface_id} missing token cap", failures)
    for surface_id in catalog.FIRST_BATCH_SURFACES:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact", failures)
    for surface_id in catalog.READ_ONLY_MASTER_SURFACES:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a read-only master surface", failures)
        require(definitions[surface_id]["authority"] == "read_only_evidence_only", f"{surface_id} must remain read-only evidence", failures)
    outcome_awareness_surfaces = getattr(catalog, "OUTCOME_AWARENESS_SURFACES", set())
    for surface_id in outcome_awareness_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as an outcome-awareness surface", failures)
        require(definitions[surface_id]["authority"] == "controller_evidence_only", f"{surface_id} must remain controller evidence only", failures)
    trace_surfaces = getattr(catalog, "TRACE_SURFACES", set())
    for surface_id in trace_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P15 compact trace surface", failures)
        require(definitions[surface_id]["authority"] == "evidence_only", f"{surface_id} must remain evidence-only", failures)
    proposal_surfaces = getattr(catalog, "PROPOSAL_SURFACES", set())
    for surface_id in proposal_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P16 proposal surface", failures)
        require(definitions[surface_id]["authority"] == "proposal_evidence_only", f"{surface_id} must remain proposal evidence only", failures)
    workbench_surfaces = getattr(catalog, "WORKBENCH_SURFACES", set())
    for surface_id in workbench_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a WB evidence surface", failures)
        require(definitions[surface_id]["authority"] == "workbench_evidence_only", f"{surface_id} must remain workbench evidence only", failures)
    evaluation_surfaces = getattr(catalog, "EVALUATION_SURFACES", set())
    for surface_id in evaluation_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P17 evaluation surface", failures)
        require(definitions[surface_id]["authority"] == "evaluation_evidence_only", f"{surface_id} must remain evaluation evidence only", failures)
    commit_decision_surfaces = getattr(catalog, "COMMIT_DECISION_SURFACES", set())
    for surface_id in commit_decision_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P18 commit-decision surface", failures)
        require(definitions[surface_id]["authority"] == "commit_decision_evidence_only", f"{surface_id} must remain commit-decision evidence only", failures)
    operator_evolution_surfaces = getattr(catalog, "OPERATOR_EVOLUTION_SURFACES", set())
    for surface_id in operator_evolution_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P19 operator-evolution surface", failures)
        require(definitions[surface_id]["authority"] == "operator_evolution_evidence_only", f"{surface_id} must remain operator-evolution evidence only", failures)
    context_attention_surfaces = getattr(catalog, "CONTEXT_ATTENTION_SURFACES", set())
    for surface_id in context_attention_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P20 context-attention surface", failures)
        require(definitions[surface_id]["authority"] == "context_attention_evidence_only", f"{surface_id} must remain context-attention evidence only", failures)
    imaginarium_surfaces = getattr(catalog, "IMAGINARIUM_SURFACES", set())
    for surface_id in imaginarium_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P20 imaginarium trace surface", failures)
        require(definitions[surface_id]["authority"] == "imaginarium_evidence_only", f"{surface_id} must remain imaginarium evidence only", failures)
    temporal_prior_surfaces = getattr(catalog, "TEMPORAL_PRIOR_SURFACES", set())
    for surface_id in temporal_prior_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P21 temporal-prior surface", failures)
        require(definitions[surface_id]["authority"] == "temporal_prior_evidence_only", f"{surface_id} must remain temporal-prior evidence only", failures)
    hermes_donor_surfaces = getattr(catalog, "HERMES_DONOR_SURFACES", set())
    for surface_id in hermes_donor_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P22 Hermes donor surface", failures)
        require(definitions[surface_id]["authority"] == "hermes_donor_evidence_only", f"{surface_id} must remain Hermes donor evidence only", failures)
    dreamer_lite_surfaces = getattr(catalog, "DREAMER_LITE_SURFACES", set())
    for surface_id in dreamer_lite_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P23 Dreamer-Lite surface", failures)
        require(definitions[surface_id]["authority"] == "dreamer_lite_evidence_only", f"{surface_id} must remain Dreamer-Lite evidence only", failures)
    dreamerv3_candidate_surfaces = getattr(catalog, "DREAMERV3_CANDIDATE_SURFACES", set())
    for surface_id in dreamerv3_candidate_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P24 DreamerV3-style candidate surface", failures)
        require(definitions[surface_id]["authority"] == "dreamerv3_candidate_evidence_only", f"{surface_id} must remain DreamerV3 candidate evidence only", failures)
    browser_surfaces = getattr(catalog, "BROWSER_SURFACES", set())
    for surface_id in browser_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P18 browser surface", failures)
        require(definitions[surface_id]["authority"] == "browser_evidence_only", f"{surface_id} must remain browser evidence only", failures)
    external_action_surfaces = getattr(catalog, "EXTERNAL_ACTION_SURFACES", set())
    for surface_id in external_action_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P18 external action surface", failures)
        require(definitions[surface_id]["authority"] == "approval_gated_evidence_only", f"{surface_id} must remain approval-gated evidence only", failures)
    delivery_receipt_surfaces = getattr(catalog, "DELIVERY_RECEIPT_SURFACES", set())
    for surface_id in delivery_receipt_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P18 delivery receipt surface", failures)
        require(definitions[surface_id]["authority"] == "evidence_only", f"{surface_id} must remain transport evidence only", failures)
    source_catalog_surfaces = getattr(catalog, "SOURCE_CATALOG_SURFACES", set())
    for surface_id in source_catalog_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as local source-catalog evidence", failures)
        require(definitions[surface_id]["authority"] == "catalog_evidence_only", f"{surface_id} must remain catalog evidence only", failures)
    compact_identity_surfaces = getattr(catalog, "COMPACT_IDENTITY_SURFACES", set())
    for surface_id in compact_identity_surfaces:
        require(definitions[surface_id]["status"] == "openable_compact", f"{surface_id} must be openable_compact as a P15 compact identity surface", failures)
        require(definitions[surface_id]["authority"] == "controller_self_evidence_only", f"{surface_id} must remain controller self evidence only", failures)
    for surface_id in EXPECTED_SURFACES - catalog.FIRST_BATCH_SURFACES - catalog.READ_ONLY_MASTER_SURFACES - trace_surfaces - proposal_surfaces - workbench_surfaces - evaluation_surfaces - commit_decision_surfaces - operator_evolution_surfaces - context_attention_surfaces - imaginarium_surfaces - temporal_prior_surfaces - hermes_donor_surfaces - dreamer_lite_surfaces - dreamerv3_candidate_surfaces - browser_surfaces - external_action_surfaces - delivery_receipt_surfaces - source_catalog_surfaces - compact_identity_surfaces - outcome_awareness_surfaces:
        require(definitions[surface_id]["status"] != "openable_compact", f"{surface_id} must not be openable without a proven tranche", failures)

    always = surfaces.build_always_core_deck(base)
    always_text = json.dumps(always, ensure_ascii=True, sort_keys=True)
    require("bodyRuntimeSurface" not in always_text and "subjectiveStateSurface" not in always_text, "AlwaysCore must not carry first-batch payloads", failures)
    require("body_runtime_surface" in {item.get("surfaceId") for item in always.get("surfaceCatalog", []) if isinstance(item, dict)}, "AlwaysCore catalog must include body_runtime_surface handle", failures)
    require(all("facts" not in item for item in always.get("surfaceCatalog", []) if isinstance(item, dict)), "AlwaysCore catalog handles must not include payload facts", failures)

    blocked_request = surfaces.build_surface_open_request({"surfaceOpenRequest": {"surfaceIds": ["backvoice_advisory_surface"]}, "surfaceOpenRequestExplicit": True}, base_deck=base)
    blocked = surfaces.open_selected_surfaces(base, blocked_request)
    require(blocked.get("openedSurfaceIds") == [], "catalogued/future-only surface must not open", failures)
    require("surface_not_openable_yet:backvoice_advisory_surface" in blocked.get("surfaceOpenFailures", []), "blocked surface must report surface_not_openable_yet", failures)

    external_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["external_reference_surface"]})
    external_payload = (external_selected.get("openedSurfaces", {}).get("external_reference_surface") or {}).get("externalReferenceSurface", {})
    require(external_selected.get("openedSurfaceIds") == ["external_reference_surface"], "external_reference_surface must open as read-only compact evidence", failures)
    require("external_reference:limitation" in {fact.get("factId") for fact in external_payload.get("facts", []) if isinstance(fact, dict)}, "empty external-reference surface must expose limitation fact", failures)
    large_ledger_base = {
        **base,
        "visibleTranscriptLedger": {
            "available": True,
            "ledgerId": "visible-ledger-large",
            "frameCount": 50,
            "leakedInternalResidueCount": 0,
            "frames": [
                {
                    "frameId": f"vf-large-{idx}",
                    "turnId": f"turn-large-{idx}",
                    "speaker": "operator" if idx % 2 else "me_anna",
                    "channel": "telegram",
                    "visibleText": "large visible transcript text " + ("x" * 2000),
                    "createdAt": "2026-05-02T00:00:00Z",
                }
                for idx in range(20)
            ],
            "ordinalAnchors": {"huge": "x" * 30000},
            "deicticAnchor": {"huge": "y" * 30000},
            "summary": "large visible transcript summary",
            "summaryPreview": "large visible transcript summary",
            "latestFrameId": "vf-large-0",
        },
    }
    visible_selected = surfaces.open_selected_surfaces(large_ledger_base, {"surfaceIds": ["visible_transcript_ledger"]})
    visible_payload = (visible_selected.get("openedSurfaces", {}).get("visible_transcript_ledger") or {}).get("visibleTranscriptLedger", {})
    visible_meta = next((item for item in visible_selected.get("openedSurfaceMeta", []) if item.get("surfaceId") == "visible_transcript_ledger"), {})
    require(visible_selected.get("openedSurfaceIds") == ["visible_transcript_ledger"], "visible_transcript_ledger must open", failures)
    require(visible_meta.get("budgetClass") == "within_surface_cap", f"visible transcript payload must be compacted under cap: {visible_meta}", failures)
    require("ordinalAnchors" not in visible_payload and "deicticAnchor" not in visible_payload, "visible transcript payload must omit raw anchor maps", failures)
    require("visible_transcript_ledger:full_frames" in visible_payload.get("omittedRefs", []), "visible transcript payload must record omitted full frames", failures)
    proposal_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["proposal_candidates_surface"]})
    proposal_payload = (proposal_selected.get("openedSurfaces", {}).get("proposal_candidates_surface") or {}).get("proposalCandidatesSurface", {})
    require(proposal_selected.get("openedSurfaceIds") == ["proposal_candidates_surface"], "proposal_candidates_surface must open as compact P16 evidence", failures)
    require("proposal_candidates:limitation" in {fact.get("factId") for fact in proposal_payload.get("facts", []) if isinstance(fact, dict)}, "empty proposal surface must expose limitation fact", failures)
    evaluation_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["evaluation_plan_surface"]})
    evaluation_payload = (evaluation_selected.get("openedSurfaces", {}).get("evaluation_plan_surface") or {}).get("evaluationPlanSurface", {})
    require(evaluation_selected.get("openedSurfaceIds") == ["evaluation_plan_surface"], "evaluation_plan_surface must open as compact P17 evidence", failures)
    require("evaluation_plan:limitation" in {fact.get("factId") for fact in evaluation_payload.get("facts", []) if isinstance(fact, dict)}, "empty evaluation surface must expose limitation fact", failures)
    commit_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["commit_decision_surface"]})
    commit_payload = (commit_selected.get("openedSurfaces", {}).get("commit_decision_surface") or {}).get("commitDecisionSurface", {})
    require(commit_selected.get("openedSurfaceIds") == ["commit_decision_surface"], "commit_decision_surface must open as compact P18 evidence", failures)
    require("commit_decision:limitation" in {fact.get("factId") for fact in commit_payload.get("facts", []) if isinstance(fact, dict)}, "empty commit-decision surface must expose limitation fact", failures)
    operator_evolution_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["operator_evolution_contract_surface"]})
    operator_evolution_payload = (operator_evolution_selected.get("openedSurfaces", {}).get("operator_evolution_contract_surface") or {}).get("operatorEvolutionContractSurface", {})
    require(operator_evolution_selected.get("openedSurfaceIds") == ["operator_evolution_contract_surface"], "operator_evolution_contract_surface must open as compact P19 evidence", failures)
    require("operator_evolution_contract:limitation" in {fact.get("factId") for fact in operator_evolution_payload.get("facts", []) if isinstance(fact, dict)}, "empty operator-evolution surface must expose limitation fact", failures)
    context_attention_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["context_attention_surface"]})
    context_attention_payload = (context_attention_selected.get("openedSurfaces", {}).get("context_attention_surface") or {}).get("contextAttentionSurface", {})
    require(context_attention_selected.get("openedSurfaceIds") == ["context_attention_surface"], "context_attention_surface must open as compact P20 evidence", failures)
    require("context_attention:latest" in {fact.get("factId") for fact in context_attention_payload.get("facts", []) if isinstance(fact, dict)}, "empty context-attention surface must expose latest/limitation fact", failures)
    imaginarium_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["imaginarium_trace_surface"]})
    imaginarium_payload = (imaginarium_selected.get("openedSurfaces", {}).get("imaginarium_trace_surface") or {}).get("imaginariumTraceSurface", {})
    require(imaginarium_selected.get("openedSurfaceIds") == ["imaginarium_trace_surface"], "imaginarium_trace_surface must open as compact P20 evidence", failures)
    require("imaginarium_trace:latest" in {fact.get("factId") for fact in imaginarium_payload.get("facts", []) if isinstance(fact, dict)}, "empty imaginarium trace surface must expose latest/limitation fact", failures)
    temporal_prior_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["temporal_prior_surface"]})
    temporal_prior_payload = (temporal_prior_selected.get("openedSurfaces", {}).get("temporal_prior_surface") or {}).get("temporalPriorSurface", {})
    require(temporal_prior_selected.get("openedSurfaceIds") == ["temporal_prior_surface"], "temporal_prior_surface must open as compact P21 evidence", failures)
    require("temporal_prior:latest" in {fact.get("factId") for fact in temporal_prior_payload.get("facts", []) if isinstance(fact, dict)}, "empty temporal-prior surface must expose latest/limitation fact", failures)
    delivery_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["delivery_receipt_surface"]})
    delivery_payload = (delivery_selected.get("openedSurfaces", {}).get("delivery_receipt_surface") or {}).get("deliveryReceiptSurface", {})
    require(delivery_selected.get("openedSurfaceIds") == ["delivery_receipt_surface"], "delivery_receipt_surface must open as compact P18 transport evidence", failures)
    require("delivery_receipt:limitation" in {fact.get("factId") for fact in delivery_payload.get("facts", []) if isinstance(fact, dict)}, "empty delivery receipt surface must expose limitation fact", failures)

    request = surfaces.build_surface_open_request({"surfaceOpenRequest": {"surfaceIds": ["body_runtime_surface", "sensorium_surface"]}, "surfaceOpenRequestExplicit": True}, base_deck=base)
    selected = surfaces.open_selected_surfaces(base, request)
    require(set(selected.get("openedSurfaceIds", [])) == {"body_runtime_surface", "sensorium_surface"}, f"first-batch request opened wrong surfaces: {selected.get('openedSurfaceIds')}", failures)
    body_payload = (selected.get("openedSurfaces", {}).get("body_runtime_surface") or {}).get("bodyRuntimeSurface", {})
    sensor_payload = (selected.get("openedSurfaces", {}).get("sensorium_surface") or {}).get("sensoriumSurface", {})
    for payload, surface_id in ((body_payload, "body_runtime_surface"), (sensor_payload, "sensorium_surface")):
        require(payload.get("surfaceId") == surface_id, f"{surface_id} payload must carry surfaceId", failures)
        require(isinstance(payload.get("facts"), list) and payload.get("facts"), f"{surface_id} must expose compact facts", failures)
        require(isinstance(payload.get("payloadSize"), dict), f"{surface_id} must carry payloadSize", failures)
        require(set(payload.get("sourceStateRefs", [])).issubset(set(definitions[surface_id]["sourceStateRefs"])), f"{surface_id} read outside owned source refs", failures)
    body_text = json.dumps(body_payload, ensure_ascii=True, sort_keys=True)
    require("servicePath" not in body_text and "winswExePath" not in body_text, "body_runtime_surface must not dump raw service internals", failures)
    sensor_text = json.dumps(sensor_payload, ensure_ascii=True, sort_keys=True)
    require("watcherStates" not in sensor_text, "sensorium_surface must not dump raw watcher state list", failures)
    pressure_fact = next((fact for fact in sensor_payload.get("facts", []) if fact.get("factId") == "sensorium:pressure"), {})
    pressure_text = pressure_fact.get("text", "")
    require("runtime_watch" in pressure_text and "continuity_watch" in pressure_text, "pressure fact must name active pressure watcher sources", failures)
    require("unresolved" in pressure_text and "primaryFault=unknown" in pressure_text, "pressure fact must expose unresolved status and known uncertainty", failures)
    sensor_fact_ids = {fact.get("factId") for fact in sensor_payload.get("facts", []) if isinstance(fact, dict)}
    require("sensorium:body_runtime_boundary" in sensor_fact_ids, "sensorium surface must carry body-runtime boundary fact", failures)
    mission_selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["mission_arbitration_surface"]})
    mission_payload = (mission_selected.get("openedSurfaces", {}).get("mission_arbitration_surface") or {}).get("missionArbitrationSurface", {})
    mission_fact_ids = {fact.get("factId") for fact in mission_payload.get("facts", []) if isinstance(fact, dict)}
    require("mission_arbitration:mission_doctrine" in mission_fact_ids, "mission arbitration surface must carry mission doctrine fact", failures)

    missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["body_runtime:service_state"]}, {"openedSurfaceIds": []})
    require("open_more_required:body_runtime_surface" in missing, "body_runtime fact refs must require body_runtime_surface", failures)
    require(not surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["body_runtime:service_state"]}, {"openedSurfaceIds": ["body_runtime_surface"]}), "opened body_runtime_surface must satisfy body_runtime fact ref", failures)
    p19_missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["operator_evolution_contract:latest"]}, {"openedSurfaceIds": []})
    require("open_more_required:operator_evolution_contract_surface" in p19_missing, "operator evolution fact refs must require operator_evolution_contract_surface", failures)
    p20_missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["imaginarium_trace:latest", "context_attention:latest"]}, {"openedSurfaceIds": []})
    require("open_more_required:imaginarium_trace_surface" in p20_missing, "imaginarium fact refs must require imaginarium_trace_surface", failures)
    require("open_more_required:context_attention_surface" in p20_missing, "context attention fact refs must require context_attention_surface", failures)
    p21_missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["temporal_prior:latest"]}, {"openedSurfaceIds": []})
    require("open_more_required:temporal_prior_surface" in p21_missing, "temporal-prior fact refs must require temporal_prior_surface", failures)
    p21_legacy_missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["cfc_temporal:latest"]}, {"openedSurfaceIds": []})
    require("open_more_required:temporal_prior_surface" in p21_legacy_missing, "legacy CFC temporal fact refs must alias to temporal_prior_surface", failures)
    p23_missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["dreamer_lite:latest", "world_model_rollout:latest"]}, {"openedSurfaceIds": []})
    require("open_more_required:dreamer_lite_rollout_surface" in p23_missing, "Dreamer-Lite/world-model fact refs must require dreamer_lite_rollout_surface", failures)
    p24_missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["dreamerv3_candidate:latest", "world_model_candidate:latest"]}, {"openedSurfaceIds": []})
    require("open_more_required:dreamerv3_candidate_surface" in p24_missing, "DreamerV3 candidate/world-model candidate fact refs must require dreamerv3_candidate_surface", failures)

    missing_base = {"turnId": "missing", "sourceCatalog": {"workspace": str(workspace / "missing-root")}}
    missing_selected = surfaces.open_selected_surfaces(missing_base, {"surfaceIds": ["subjective_state_surface"]})
    missing_payload = (missing_selected.get("openedSurfaces", {}).get("subjective_state_surface") or {}).get("subjectiveStateSurface", {})
    limitation_ids = [fact.get("factId") for fact in missing_payload.get("facts", []) if isinstance(fact, dict)]
    require("subjective_state:limitation" in limitation_ids, f"missing subjective state must produce limitation fact: {limitation_ids}", failures)

    no_surface = surfaces.build_surface_open_request({"surfaceOpenRequest": {"surfaceIds": []}, "surfaceOpenRequestExplicit": True}, base_deck=base)
    require(no_surface.get("surfaceIds") == [], "explicit no-surface request must remain empty", failures)

    enriched = core.enrich_sensor_watch_status_view(workspace, {"bodyLoopState": {"running": True, "workerDetectionSource": "fixture"}})
    require(enriched.get("bodyLoop", {}).get("running") is True, "sensor-watch enrichment must expose bodyLoop from bodyLoopState alias", failures)
    require(enriched.get("continuityState", {}).get("fresh") is True, "sensor-watch enrichment must load continuityState from canonical state file", failures)
    require(enriched.get("gateSnapshotClassification", {}).get("primaryFault") == "runtime_surface_recovered", "sensor-watch enrichment must load gateSnapshotClassification from gate snapshot classification", failures)
    runtime_watch = core.evaluate_sensor_watch_from_status(enriched, "runtime_watch")
    continuity_watch = core.evaluate_sensor_watch_from_status(enriched, "continuity_watch")
    require(runtime_watch.get("status") == "healthy", f"runtime_watch should reconcile healthy from enriched status: {runtime_watch}", failures)
    require(continuity_watch.get("status") == "healthy", f"continuity_watch should reconcile healthy from enriched status: {continuity_watch}", failures)

    if failures:
        raise SystemExit("FAIL phase14i_organ_surface_catalog_selftest\n- " + "\n- ".join(failures))
    print("PASS phase14i_organ_surface_catalog_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
