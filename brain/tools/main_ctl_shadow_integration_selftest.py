#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import types

import me_anna_main_ctl_semantic_engine as engine


def _assert(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def test_run_shadow_turn_skips_synth_when_planner_fails(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    original_build = engine.build_base_deck
    original_plan = engine.call_main_ctl_evidence_planner
    original_synth = engine.call_main_ctl_semantic_synthesizer
    try:
        engine.build_base_deck = lambda *args, **kwargs: {  # type: ignore[assignment]
            "turnId": "t1",
            "prompt": "what is your purpose?",
            "rootIdentitySummary": {"summary": "identity"},
            "rootDoctrineSummary": {"identityDoctrine": "doc", "missionPurpose": "purpose", "source": "controller_truth"},
            "currentRuntimeSummary": {},
            "activeReferent": {},
            "turnSelfPacket": {},
            "authoritySeal": {},
            "recentVisibleFrames": [],
            "recentUserTurns": [],
            "recentAssistantTurns": [],
            "availableEvidenceSources": [],
            "sourceRoleLaw": engine.DEFAULT_SOURCE_ROLE_LAW,
            "rolloutPolicy": {},
            "contextPackHash": "hash",
        }
        engine.call_main_ctl_evidence_planner = lambda workspace, base_deck: {  # type: ignore[assignment]
            "status": "FAIL",
            "reason": "main_hidden_structured_timeout",
            "failureClass": "main_hidden_structured_timeout",
            "latencyMs": 100,
            "pathUsed": "main_gateway_openresponses_http",
            "transport": {"agentId": "main", "clientProfile": "fastlane", "sdkModelAlias": "me-anna-main"},
            "evidencePlan": {},
            "raw": {},
        }
        engine.call_main_ctl_semantic_synthesizer = lambda workspace, base_deck, evidence_deck: {  # type: ignore[assignment]
            "status": "PASS",
            "reason": "should_not_run",
            "latencyMs": 0,
            "pathUsed": "",
            "transport": {},
            "semanticDraft": {"semanticOwner": "main_ctl", "candidateVisibleAnswer": "bad"},
            "raw": {},
        }
        result = engine.run_shadow_turn(
            workspace,
            turn_id="t1",
            prompt="what is your purpose?",
            runtime={},
            context_pack={},
            rollout_policy={"semanticOwnerMode": "main_ctl_shadow"},
            recent_turn_window=[],
        )
    finally:
        engine.build_base_deck = original_build  # type: ignore[assignment]
        engine.call_main_ctl_evidence_planner = original_plan  # type: ignore[assignment]
        engine.call_main_ctl_semantic_synthesizer = original_synth  # type: ignore[assignment]

    _assert(result.get("available") is True, "shadow bundle must stay available even on planner failure", failures)
    _assert(((result.get("plannerMeta") or {}) if isinstance(result.get("plannerMeta"), dict) else {}).get("status") == "FAIL", "planner failure must persist", failures)
    _assert(((result.get("plannerMeta") or {}) if isinstance(result.get("plannerMeta"), dict) else {}).get("failureClass") == "main_hidden_structured_timeout", "planner failure class missing", failures)
    _assert(((result.get("synthMeta") or {}) if isinstance(result.get("synthMeta"), dict) else {}).get("status") == "SKIP", "synth must skip when planner fails", failures)
    _assert(((result.get("validation") or {}) if isinstance(result.get("validation"), dict) else {}).get("status") == "SKIP", "validation must skip when planner fails", failures)


def test_run_shadow_turn_persists_happy_path(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    original_build = engine.build_base_deck
    original_plan = engine.call_main_ctl_evidence_planner
    original_synth = engine.call_main_ctl_semantic_synthesizer
    original_validate = engine.validate_decision
    try:
        engine.build_base_deck = lambda *args, **kwargs: {  # type: ignore[assignment]
            "turnId": "t2",
            "prompt": "what is your purpose?",
            "rootIdentitySummary": {"summary": "identity"},
            "rootDoctrineSummary": {"identityDoctrine": "doc", "missionPurpose": "purpose", "source": "controller_truth"},
            "currentRuntimeSummary": {},
            "activeReferent": {},
            "turnSelfPacket": {},
            "authoritySeal": {},
            "recentVisibleFrames": [],
            "recentUserTurns": [],
            "recentAssistantTurns": [],
            "availableEvidenceSources": [],
            "sourceRoleLaw": engine.DEFAULT_SOURCE_ROLE_LAW,
            "rolloutPolicy": {},
            "contextPackHash": "hash2",
        }
        engine.call_main_ctl_evidence_planner = lambda workspace, base_deck: {  # type: ignore[assignment]
            "status": "PASS",
            "reason": "",
            "failureClass": "",
            "latencyMs": 42,
            "pathUsed": "main_gateway_openresponses_http",
            "transport": {"agentId": "main", "clientProfile": "fastlane", "sdkModelAlias": "me-anna-main"},
            "evidencePlan": {
                "semanticOwner": "main_ctl",
                "initialUnderstanding": {"primaryQuestion": "what is your purpose?", "secondaryQuestionParts": [], "likelyFamilies": ["self_purpose"], "uncertainty": 0.0},
                "evidenceRequests": [],
                "visibleAnswerScopeHint": "answer from mission purpose",
                "backvoiceMayBeUseful": False,
                "backvoiceReasonIfUseful": "",
            },
            "raw": {"evidencePlan": {"semanticOwner": "main_ctl"}},
        }
        engine.call_main_ctl_semantic_synthesizer = lambda workspace, base_deck, evidence_deck: {  # type: ignore[assignment]
            "status": "PASS",
            "reason": "",
            "failureClass": "",
            "latencyMs": 55,
            "pathUsed": "main_gateway_openresponses_http",
            "transport": {"agentId": "main", "clientProfile": "fastlane", "sdkModelAlias": "me-anna-main"},
            "semanticDraft": {
                "semanticOwner": "main_ctl",
                "semanticFamily": "self_purpose",
                "primaryQuestion": "what is your purpose?",
                "requiredSurfaces": [],
                "requiredFactsForAnswer": [],
                "supportingFacts": [],
                "relatedButOptionalFacts": [],
                "excludedFacts": [],
                "ambiguities": [],
                "unresolvedRequiredEvidence": [],
                "answerScope": "mission purpose",
                "forbiddenDrift": [],
                "styleObligations": [],
                "frameBinding": {},
                "sourceClaimLaw": {},
                "consultDecision": {"consultDecision": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
                "provisionalAnswerContract": {},
                "candidateVisibleAnswer": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
            },
            "raw": {"semanticDraft": {"semanticOwner": "main_ctl"}},
        }
        engine.validate_decision = lambda *args, **kwargs: {"status": "PASS", "issues": []}  # type: ignore[assignment]
        result = engine.run_shadow_turn(
            workspace,
            turn_id="t2",
            prompt="what is your purpose?",
            runtime={},
            context_pack={},
            rollout_policy={"semanticOwnerMode": "main_ctl_shadow"},
            recent_turn_window=[],
        )
    finally:
        engine.build_base_deck = original_build  # type: ignore[assignment]
        engine.call_main_ctl_evidence_planner = original_plan  # type: ignore[assignment]
        engine.call_main_ctl_semantic_synthesizer = original_synth  # type: ignore[assignment]
        engine.validate_decision = original_validate  # type: ignore[assignment]

    _assert(((result.get("plannerMeta") or {}) if isinstance(result.get("plannerMeta"), dict) else {}).get("status") == "PASS", "planner must persist PASS on happy path", failures)
    _assert(((result.get("synthMeta") or {}) if isinstance(result.get("synthMeta"), dict) else {}).get("status") == "PASS", "synth must persist PASS on happy path", failures)
    _assert(((result.get("validation") or {}) if isinstance(result.get("validation"), dict) else {}).get("status") == "PASS", "validation must persist PASS on happy path", failures)
    _assert(((result.get("semanticDraft") or {}) if isinstance(result.get("semanticDraft"), dict) else {}).get("semanticOwner") == "main_ctl", "semanticDraft must persist semanticOwner=main_ctl", failures)


def main() -> int:
    failures: list[str] = []
    test_run_shadow_turn_skips_synth_when_planner_fails(failures)
    test_run_shadow_turn_persists_happy_path(failures)
    if failures:
        for item in failures:
            print(f"FAIL: {item}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
