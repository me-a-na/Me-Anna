#!/usr/bin/env python3
"""Focused selftest for turn-understanding telemetry persistence."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []

    precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-telemetry-1",
            "precontractId": "pre-telemetry-1",
            "contextPackHash": "ctx-telemetry-1",
            "observations": {
                "self_purpose": {
                    "present": True,
                    "confidence": 0.92,
                    "summary": "Direct self-purpose prompt should bind mission truth.",
                    "primaryDomain": "mission",
                    "scopeFrame": "current_mission_purpose",
                    "timeFrame": "current",
                    "frameSource": "controller_doctrine",
                    "consultClass": "none",
                    "consultTarget": "none",
                    "requiredSubject": "ME-ANNA current purpose",
                    "requiredSurfaceClass": "current_mission_posture",
                    "requiredSurfaceId": "mission_purpose_doctrine",
                    "scopeClass": "mission_posture_report",
                    "mustStayAbout": "Answer from controller-owned mission truth.",
                    "requiredSections": [],
                    "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
                }
            },
            "bindings": {
                "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "current_mission_posture", "surfaceId": "mission_purpose_doctrine", "facet": "mission_posture"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.92,
            "summary": "self-purpose",
        }
    )
    contract_draft = core.contract_seed_from_precontract(
        precontract,
        primary_family="self_purpose",
        prompt_text="what is your purpose?",
    )
    reduced_contract = core.reduce_turn_understanding_precontract(
        precontract,
        {},
        {"normalizedPrompt": "what is your purpose?", "contextPackHash": "ctx-telemetry-1"},
    )
    judge_meta = core.normalize_turn_understanding_judge_meta(
        {
            "judgeAttempted": True,
            "judgeSkipped": False,
            "judgeSucceeded": False,
            "fallbackUsed": True,
            "failureClass": "model_failure",
            "primaryFailureClass": "sdk_http_error",
            "reason": "structured turn understanding precontract failed",
            "pathUsed": "sdk_http",
            "transport": {"pathUsed": "sdk_http", "primaryFailureClass": "sdk_http_error"},
        }
    )
    rollout_meta = core.build_turn_understanding_rollout_meta(
        reduced_contract,
        {
            "available": True,
            "rolloutMode": "authoritative",
            "authoritativeFamilies": ["self_purpose"],
            "failClosedFamilies": ["self_purpose"],
        },
        judge_meta=judge_meta,
        fallback_used=True,
        fallback_reason="structured turn understanding precontract failed",
        authoritative_source="shadow_contract_only",
        audit_severity="high",
    )
    validation = core.validate_turn_understanding_contract(reduced_contract)
    reduction_review = core.build_turn_understanding_reduction_review(
        precontract,
        contract_draft,
        reduced_contract,
        {"summary": "controller mission truth"},
        validation,
    )
    runtime = core.commit_turn_understanding_contract(
        core.ensure_runtime_defaults({}),
        reduced_contract,
        rollout_meta,
        precontract=precontract,
        evidence_bundle={"summary": "controller mission truth"},
        judge_meta=judge_meta,
        contract_draft=contract_draft,
        reduction_review=reduction_review,
    )
    bundle = core.build_turn_state_bundle(
        {
            "turnId": "turn-telemetry-1",
            "sessionKey": "session-telemetry-1",
            "status": "PASS",
            "reason": "telemetry",
            "promptText": "what is your purpose?",
        },
        {
            "turnId": "turn-telemetry-1",
            "sessionKey": "session-telemetry-1",
            "promptPreview": "what is your purpose?",
            "planSummary": "what is your purpose?",
        },
        runtime,
    )

    expect(bool((runtime.get("turnUnderstandingJudgeMeta") or {}).get("judgeAttempted")), "runtime should persist turnUnderstandingJudgeMeta", failures)
    expect(str(((runtime.get("turnUnderstandingJudgeMeta") or {}) if isinstance(runtime.get("turnUnderstandingJudgeMeta"), dict) else {}).get("pathUsed")) == "sdk_http", "runtime judge meta should retain pathUsed", failures)
    expect(str(((runtime.get("turnUnderstandingRolloutMeta") or {}) if isinstance(runtime.get("turnUnderstandingRolloutMeta"), dict) else {}).get("failureClass")) == "model_failure", "rollout meta should persist failureClass", failures)
    expect(str(((runtime.get("turnUnderstandingAudit") or {}) if isinstance(runtime.get("turnUnderstandingAudit"), dict) else {}).get("primaryFailureClass")) == "sdk_http_error", "runtime audit should retain primaryFailureClass", failures)
    expect(bool(bundle.get("turnUnderstandingJudgeMeta")), "turn bundle should include turnUnderstandingJudgeMeta", failures)
    expect(bool(bundle.get("turnUnderstandingEvidence")), "turn bundle should include turnUnderstandingEvidence", failures)
    expect(bool(bundle.get("turnUnderstandingContractDraft")), "turn bundle should include turnUnderstandingContractDraft", failures)
    expect(bool(bundle.get("turnUnderstandingReductionReview")), "turn bundle should include turnUnderstandingReductionReview", failures)
    expect(str(bundle.get("promptText")) == "what is your purpose?", "turn bundle should persist promptText", failures)

    if failures:
        raise SystemExit("FAIL turn_understanding_telemetry_integrity_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_telemetry_integrity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
