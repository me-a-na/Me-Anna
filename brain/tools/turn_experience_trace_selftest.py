#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_surface_opening as surfaces
import me_anna_turn_experience_trace as traces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def build_workspace() -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(prefix="p15-traces-", dir=str(tmp_root)))


def build_bundle(turn_id: str = "turn-p15") -> dict:
    return {
        "turnId": turn_id,
        "sessionKey": "agent:main:telegram:direct:p15",
        "sourceChannel": "telegram",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "promptText": "what is stable or unstable in your continuity right now?",
        "createdAt": "2026-05-01T08:00:00Z",
        "inventoryId": "inventory-current",
        "contextInventoryId": "context-current",
        "selfObjectGraphId": "graph-current",
        "compactSelfMapId": "map-current",
        "currentMeAnnaVisibleFrame": {
            "frameId": "vf-p15",
            "text": "Continuity is stable in decision sameness but the runtime trace remains bounded.",
            "messageId": "3281",
            "deliveryMessageId": "3281",
            "channel": "telegram",
        },
        "assistantText": "Continuity is stable in decision sameness but the runtime trace remains bounded.",
        "finalVisibleOutputSourceContract": {
            "status": "PASS",
            "sourceKind": "main_ctl_candidate_visible_answer",
            "sourcePath": "turnUnderstandingEvidence.mainCtlShadow.mainCtlDecision.candidateVisibleAnswer",
            "immutableForTurnEnd": True,
            "textSha256": "sha-final",
        },
        "visibleAnswerValidation": {"status": "PASS", "issues": []},
        "telegramDeliveryReceipt": {
            "status": "delivered",
            "channel": "telegram",
            "deliveryMessageId": "3281",
            "deliveredAt": "2026-05-01T08:00:07Z",
            "textSha256": "sha-final",
        },
        "deliveryReceiptStatus": "delivered",
        "operatorMemoryWriteResult": {
            "status": "PASS",
            "writeId": "memory-write-p15",
        },
        "mainCtlTemporalOutboundBridge": {
            "accepted": True,
            "dueAt": "2026-05-01T08:02:00Z",
        },
        "turnUnderstandingEvidence": {
            "mainCtlShadow": {
                "plannerMeta": {"status": "PASS", "usage": {"input": 3100}},
                "synthMeta": {"status": "PASS", "usage": {"input": 2900}},
                "turnOrientationFrame": {
                    "orientationClass": "continuity_state_report",
                    "selectedSelfDomains": ["continuity"],
                    "selectedOrgans": ["main", "temporal"],
                    "selectedWhatTags": ["continuity", "decision_sameness"],
                    "selectedGraphNodeIds": ["organ:continuity_spine"],
                    "selectedTruthSurfaces": ["continuity_spine_surface"],
                    "answerDisposition": "bounded continuity report",
                },
                "universalTurnContract": {
                    "primaryIntent": "continuity_state_report",
                    "selectedTruthSurfaces": ["continuity_spine_surface"],
                    "selectedOrgans": ["main", "temporal"],
                    "selectedWhatTags": ["continuity"],
                    "selectedGraphNodeIds": ["organ:continuity_spine"],
                    "referentBinding": {"status": "direct_current_state"},
                    "visibleHistoryFrameIds": ["vf-prev"],
                },
                "universalTurnContractValidation": {"status": "PASS", "issues": []},
                "evidencePlan": {
                    "requestId": "surface-open-p15",
                    "visibleAnswerScopeHint": "use continuity spine only",
                    "surfaceOpenRequest": {
                        "surfaceIds": ["continuity_spine_surface"],
                    },
                },
                "selectedEvidenceDeck": {
                    "openedSurfaceIds": ["continuity_spine_surface"],
                    "notOpenableSurfaceIds": [],
                    "surfaceOpenFailures": [],
                    "selectedGraphNodeIds": ["organ:continuity_spine"],
                },
                "mainCtlDecision": {
                    "family": "continuity_state_report",
                    "candidateVisibleAnswer": "Continuity is stable in decision sameness but the runtime trace remains bounded.",
                },
                "validation": {"status": "PASS", "issues": []},
            }
        },
    }


def event_count(path: pathlib.Path) -> int:
    if not path.exists():
        return 0
    return len([line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()])


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace()
    bundle = build_bundle()

    trace = traces.compile_turn_experience_trace(bundle, compiled_at="2026-05-01T08:00:10Z")
    require(trace.get("kind") == "TurnExperienceTrace", "trace kind mismatch", failures)
    require(trace.get("schemaVersion") == traces.TRACE_SCHEMA_VERSION, "schema version mismatch", failures)
    require(trace.get("prompt", {}).get("rawStored") is False, "raw prompt must not be stored", failures)
    require(trace.get("prompt", {}).get("sha256"), "prompt hash missing", failures)
    for slot in (
        "predictionTrace",
        "attentionTrace",
        "actionTrace",
        "validationTrace",
        "outcomeTrace",
        "creditAssignment",
        "proposalHooks",
        "temporalPriorFeatureVector",
        "cfcFeatureVector",
        "imaginariumRefs",
        "worldModelTuple",
    ):
        require(isinstance(trace.get(slot), dict), f"{slot} missing", failures)
    require(trace["predictionTrace"].get("predictedIntent") == "continuity_state_report", "predicted intent not compiled", failures)
    require(trace["attentionTrace"].get("openedSurfaces") == ["continuity_spine_surface"], "opened surface not recorded", failures)
    action_names = {item.get("action") for item in trace["actionTrace"].get("actions", []) if isinstance(item, dict)}
    require({"open_surface", "write_memory", "schedule", "answer"}.issubset(action_names), f"action trace missing actions: {action_names}", failures)
    require(trace["proposalHooks"].get("activatesProposalCompiler") is False, "proposal hook must be inert", failures)
    require(trace["temporalPriorFeatureVector"].get("activatesNeuralCfC") is False, "temporal-prior slot must not activate neural CfC", failures)
    require(trace["cfcFeatureVector"].get("activatesCfc") is False, "legacy CFC slot must be inert", failures)
    require(trace["worldModelTuple"].get("activatesWorldModel") is False, "world model slot must be inert", failures)
    require(trace["outcomeTrace"].get("outcomeClass") == "passed_and_delivered", "delivered pass outcome not recognized", failures)

    persisted = traces.persist_turn_experience_trace(workspace, bundle)
    state_path = workspace / traces.TRACE_STATE_REL
    events_path = workspace / traces.TRACE_EVENTS_REL
    state = json.loads(state_path.read_text(encoding="utf-8"))
    require(state.get("latestTrace", {}).get("traceId") == persisted.get("traceId"), "state latest trace not persisted", failures)
    require(event_count(events_path) == 1, "first persist must append one event", failures)
    traces.persist_turn_experience_trace(workspace, bundle)
    require(event_count(events_path) == 1, "duplicate persist must not append unchanged trace", failures)
    changed = build_bundle()
    changed["telegramDeliveryReceipt"]["deliveryMessageId"] = "3282"
    changed["currentMeAnnaVisibleFrame"]["deliveryMessageId"] = "3282"
    changed["currentMeAnnaVisibleFrame"]["messageId"] = "3282"
    traces.persist_turn_experience_trace(workspace, changed)
    require(event_count(events_path) == 2, "changed delivery receipt should append revised trace", failures)

    base = {
        "turnId": "turn-p15",
        "threadId": "agent:main:telegram:direct:p15",
        "sourceCatalog": {"workspace": str(workspace)},
    }
    for surface_id, wrapper_key, required_fact in (
        ("prediction_trace_surface", "predictionTraceSurface", "prediction_trace:current"),
        ("attention_trace_surface", "attentionTraceSurface", "attention_trace:current"),
        ("turn_experience_trace_surface", "turnExperienceTraceSurface", "turn_experience_trace:current"),
    ):
        selected = surfaces.open_selected_surfaces(base, {"surfaceIds": [surface_id], "turnId": "turn-p15"})
        payload = (selected.get("openedSurfaces", {}).get(surface_id) or {}).get(wrapper_key, {})
        require(payload.get("surfaceId") == surface_id, f"{surface_id} payload missing", failures)
        require(required_fact in {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}, f"{surface_id} required fact missing", failures)
        text = json.dumps(payload, ensure_ascii=True, sort_keys=True)
        require("full_model_context" in text and "raw_lifecycle_dump" in text, f"{surface_id} must explicitly omit raw internals", failures)
        require(bundle["promptText"] not in text, f"{surface_id} leaked raw prompt", failures)

    missing_base = {"turnId": "missing", "sourceCatalog": {"workspace": str(workspace / "missing")}}
    missing = surfaces.open_selected_surfaces(missing_base, {"surfaceIds": ["prediction_trace_surface"]})
    missing_payload = (missing.get("openedSurfaces", {}).get("prediction_trace_surface") or {}).get("predictionTraceSurface", {})
    require(missing_payload.get("available") is False, "missing trace surface must produce limitation payload", failures)

    failed = build_bundle("turn-p15-failed")
    failed["visibleAnswerValidation"] = {"status": "FAIL", "issues": ["open_more_required:subjective_state_surface"]}
    failed["turnUnderstandingEvidence"]["mainCtlShadow"]["validation"] = {"status": "FAIL", "issues": ["unsupported_claim"]}
    failed["turnUnderstandingEvidence"]["mainCtlShadow"]["selectedEvidenceDeck"]["surfaceOpenFailures"] = ["surface_not_openable_yet:external_reference_surface"]
    failed_trace = traces.compile_turn_experience_trace(failed, compiled_at="2026-05-01T08:03:00Z")
    require(failed_trace["outcomeTrace"].get("outcomeClass") in {"failed_validation_or_execution", "delivered_with_validation_failure"}, "planner/validator failure not represented", failures)
    require(failed_trace["creditAssignment"].get("suspectedOwner") != "none_observed", "failure owner hint missing", failures)
    require(failed_trace["proposalHooks"].get("available") is True and failed_trace["proposalHooks"].get("active") is False, "failure proposal hook must be available but inert", failures)

    required = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["prediction_trace:current"]}, {"openedSurfaceIds": []})
    require("open_more_required:prediction_trace_surface" in required, "prediction trace fact must require prediction_trace_surface", failures)
    satisfied = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["prediction_trace:current"]}, {"openedSurfaceIds": ["prediction_trace_surface"]})
    require(not satisfied, "opened prediction_trace_surface must satisfy prediction trace fact", failures)

    if failures:
        raise SystemExit("FAIL turn_experience_trace_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_experience_trace_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
