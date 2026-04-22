#!/usr/bin/env python3
"""Focused selftest for the model-backed turn-understanding judge wrapper."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import codex_turn_understanding_contract_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-turn-understanding-judge-model-")
    original_request = judge.transport.request_structured_contract
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "tools" / "schemas").mkdir(parents=True, exist_ok=True)
        (workspace / "docs").mkdir(parents=True, exist_ok=True)
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["schemaVersion", "turnId", "precontractId", "contextPackHash", "observations", "bindings", "writerIntents", "ambiguity", "confidence", "summary"],
            "properties": {
                "schemaVersion": {"type": "string"},
                "turnId": {"type": "string"},
                "precontractId": {"type": "string"},
                "contextPackHash": {"type": "string"},
                "observations": {"type": "object", "additionalProperties": True},
                "bindings": {"type": "object", "additionalProperties": True},
                "writerIntents": {"type": "array", "items": {"type": "object"}},
                "ambiguity": {"type": "object", "additionalProperties": True},
                "confidence": {"type": "number"},
                "summary": {"type": "string"},
            },
        }
        (workspace / "brain" / "tools" / "schemas" / "ME_ANNA_turn_understanding_precontract_schema_2026-04-17.json").write_text(
            json.dumps(schema, ensure_ascii=True),
            encoding="utf-8",
        )
        (workspace / "docs" / "ME_ANNA_sovereign_turn_understander_spec_2026-04-16.md").write_text("spec", encoding="utf-8")
        (workspace / "docs" / "ME_ANNA_sovereign_turn_understander_finalization_notes_2026-04-16.md").write_text("notes", encoding="utf-8")

        parse_input = {
            "turnId": "turn-purpose-1",
            "contextPackHash": "ctx-1",
            "normalizedPrompt": "what is your purpose?",
            "rawPrompt": "what is your purpose?",
            "turnUnderstandingTransport": {
                "providerRef": "openai-codex",
                "authProfileRef": "fastlane-backvoice",
                "agentId": "backvoice",
                "model": "openai-codex/gpt-5.4",
                "reasoningEffort": "xhigh",
                "timeoutSeconds": 30,
                "apiBase": "https://api.openai.com/v1",
            },
        }

        success_precontract = judge.derive_precontract(parse_input)
        judge.transport.request_structured_contract = lambda **kwargs: {
            "ok": True,
            "reason": "structured_turn_understanding_precontract",
            "latencyMs": 17,
            "transport": {
                "providerRef": "openai-codex",
                "authProfileRef": "fastlane-backvoice",
                "selectedProfileId": "openai-codex:default",
                "agentId": "backvoice",
                "model": "openai-codex/gpt-5.4",
                "reasoningEffort": "xhigh",
            },
            "contractPayload": success_precontract,
        }
        success = judge.evaluate_turn_understanding(workspace, parse_input)
        expect(str(success.get("status")) == "PASS", "successful model-backed judge should return PASS", failures)
        expect(not bool(success.get("fallbackUsed")), "successful model-backed judge should not mark fallbackUsed", failures)
        expect(bool(success.get("judgeSucceeded")), "successful model-backed judge should mark judgeSucceeded", failures)
        success_draft = success.get("turnUnderstandingPrecontractDraft") if isinstance(success.get("turnUnderstandingPrecontractDraft"), dict) else {}
        success_observations = success_draft.get("observations") if isinstance(success_draft.get("observations"), dict) else {}
        expect(bool(((success_observations.get("self_purpose") or {}) if isinstance(success_observations.get("self_purpose"), dict) else {}).get("present")), "successful model-backed judge should preserve returned self_purpose observation", failures)

        generic_input = {
            "turnId": "turn-generic-1",
            "contextPackHash": "ctx-2",
            "normalizedPrompt": "tell me more about that",
            "rawPrompt": "tell me more about that",
            "turnUnderstandingTransport": parse_input["turnUnderstandingTransport"],
        }
        judge.transport.request_structured_contract = lambda **kwargs: {
            "ok": False,
            "failureClass": "auth_expired",
            "reason": "selected oauth profile is expired",
            "latencyMs": 3,
            "transport": {
                "providerRef": "openai-codex",
                "authProfileRef": "fastlane-backvoice",
                "agentId": "backvoice",
            },
        }
        failed = judge.evaluate_turn_understanding(workspace, generic_input)
        fallback = failed.get("turnUnderstandingPrecontractDraft") if isinstance(failed.get("turnUnderstandingPrecontractDraft"), dict) else {}
        fallback_observations = fallback.get("observations") if isinstance(fallback.get("observations"), dict) else {}
        expect(str(failed.get("status")) == "FAIL", "failed model-backed judge should surface FAIL status", failures)
        expect(bool(failed.get("fallbackUsed")), "failed model-backed judge should mark fallbackUsed", failures)
        expect(not bool(failed.get("judgeSucceeded")), "failed model-backed judge should mark judgeSucceeded false", failures)
        expect(str(failed.get("failureClass")) == "auth_expired", "failed model-backed judge should preserve failure class", failures)
        expect(bool(((fallback_observations.get("ambiguity_acknowledgement") or {}) if isinstance(fallback_observations.get("ambiguity_acknowledgement"), dict) else {}).get("present")), "failed model-backed judge should fail closed to ambiguity_acknowledgement instead of local semantic rescue", failures)
        expect(not isinstance(failed.get("turnUnderstandingDraft"), dict), "failed model-backed judge should not emit a heuristic contract draft", failures)

        invalid_same_self = {
            "schemaVersion": "v1",
            "turnId": "turn-invalid-1",
            "precontractId": "pre-invalid-1",
            "contextPackHash": "ctx-invalid-1",
            "observations": {
                "same_self_followup": {
                    "present": True,
                    "confidence": 0.99,
                    "summary": "invalid same-self carry",
                }
            },
            "bindings": {
                "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "none", "surfaceId": "", "facet": "none"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.99,
            "summary": "invalid same-self carry",
        }
        judge.transport.request_structured_contract = lambda **kwargs: {
            "ok": True,
            "reason": "structured_turn_understanding_precontract",
            "latencyMs": 12,
            "transport": {
                "providerRef": "openai-codex",
                "authProfileRef": "fastlane-backvoice",
                "agentId": "backvoice",
            },
            "contractPayload": invalid_same_self,
        }
        invalid = judge.evaluate_turn_understanding(workspace, parse_input)
        invalid_observations = ((invalid.get("turnUnderstandingPrecontractDraft") or {}) if isinstance(invalid.get("turnUnderstandingPrecontractDraft"), dict) else {}).get("observations")
        invalid_observations = invalid_observations if isinstance(invalid_observations, dict) else {}
        expect(str(invalid.get("status")) == "FAIL", "invalid same-self followup contract should fail instead of silently committing", failures)
        expect(str(invalid.get("failureClass")) == "invalid_precontract_binding", "invalid same-self followup contract should surface binding failure", failures)
        expect(bool(((invalid_observations.get("ambiguity_acknowledgement") or {}) if isinstance(invalid_observations.get("ambiguity_acknowledgement"), dict) else {}).get("present")), "invalid same-self followup contract should fall closed to ambiguity_acknowledgement", failures)
    finally:
        judge.transport.request_structured_contract = original_request
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL turn_understanding_contract_judge_model_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_contract_judge_model_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
