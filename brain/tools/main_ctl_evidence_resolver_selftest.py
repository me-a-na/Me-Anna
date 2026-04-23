#!/usr/bin/env python3
from __future__ import annotations

import pathlib

import me_anna_main_ctl_semantic_engine as engine
import turn_understanding_openai_transport as transport


def _assert(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def test_normalize_evidence_plan_supports_direct_and_wrapped_shapes(failures: list[str]) -> None:
    direct = {
        "semanticOwner": "main_ctl",
        "initialUnderstanding": {
            "primaryQuestion": "what is architect mind?",
            "secondaryQuestionParts": [],
            "likelyFamilies": ["architect_mind"],
            "uncertainty": 0.1,
        },
        "evidenceRequests": [
            {
                "requestId": "req-1",
                "intent": "architect mind",
                "whyNeeded": "need controller self source",
                "query": "architect mind organ",
                "semanticQuery": "architect mind role",
                "allowedSources": ["canonicalSelfInventory", "promoted_fact_state"],
                "requiredSourceRoles": ["controller"],
                "excludedSourceRoles": ["assistant"],
                "requiredForCommit": True,
                "optionalForVisibleAnswer": False,
                "maxResults": 6,
            }
        ],
        "visibleAnswerScopeHint": "answer from controller self source",
        "backvoiceMayBeUseful": False,
        "backvoiceReasonIfUseful": "",
    }
    wrapped = {"evidencePlan": direct}
    normalized_direct = engine.normalize_evidence_plan(direct)
    normalized_wrapped = engine.normalize_evidence_plan(wrapped)
    schema = engine.load_schema(engine.EVIDENCE_PLAN_SCHEMA_PATH)
    ok_direct, err_direct = transport.validate_contract_payload(normalized_direct, schema)
    ok_wrapped, err_wrapped = transport.validate_contract_payload(normalized_wrapped, schema)

    _assert(ok_direct, f"direct evidence plan should validate: {err_direct}", failures)
    _assert(ok_wrapped, f"wrapped evidence plan should validate: {err_wrapped}", failures)
    allowed_sources = normalized_wrapped["evidenceRequests"][0]["allowedSources"]
    _assert("canonical_self_inventory" in allowed_sources, "source aliases should normalize to canonical_self_inventory", failures)
    _assert("promoted_memory_facts" in allowed_sources, "source aliases should normalize to promoted_memory_facts", failures)


def test_resolve_evidence_plan_from_live_sources(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    base_deck = engine.build_base_deck(
        workspace,
        turn_id="resolver-proof",
        prompt="what is architect mind and what should i remember?",
        runtime={},
        context_pack={
            "assistantAnswerFrames": [{"frameId": "f1", "summary": "Previous answer about controller truth."}],
            "contextPackHash": "resolver-proof-hash",
        },
        rollout_policy={"semanticOwnerMode": "main_ctl_shadow"},
        recent_turn_window=[
            {"turnId": "u1", "promptPreview": "what is architect mind?"},
            {"turnId": "a1", "assistantText": "Architect mind is bounded supervisory structure."},
        ],
    )
    evidence_plan = {
        "semanticOwner": "main_ctl",
        "initialUnderstanding": {
            "primaryQuestion": "what is architect mind and what should i remember?",
            "secondaryQuestionParts": [],
            "likelyFamilies": ["architect_mind", "memory_readback"],
            "uncertainty": 0.1,
        },
        "evidenceRequests": [
            {
                "requestId": "req-self",
                "intent": "architect mind self source",
                "whyNeeded": "need canonical self facts for architect mind",
                "query": "architect mind organs name",
                "semanticQuery": "controller self architecture",
                "allowedSources": ["canonical_self_inventory", "active_self_workspace", "promoted_memory_facts"],
                "requiredSourceRoles": ["controller_truth", "controller_self", "runtime"],
                "excludedSourceRoles": ["assistant"],
                "requiredForCommit": True,
                "optionalForVisibleAnswer": False,
                "maxResults": 8,
            },
            {
                "requestId": "req-operator",
                "intent": "operator memory proof",
                "whyNeeded": "need operator-origin remembered fact",
                "query": "verification token remember",
                "semanticQuery": "operator memory write",
                "allowedSources": ["operator_sovereign_memory_write_state", "promoted_memory_facts"],
                "requiredSourceRoles": ["operator"],
                "excludedSourceRoles": ["assistant", "controller"],
                "requiredForCommit": True,
                "optionalForVisibleAnswer": False,
                "maxResults": 6,
            },
            {
                "requestId": "req-relationship",
                "intent": "operator relationship current truth",
                "whyNeeded": "need current operator relationship context",
                "query": "current operator relationship",
                "semanticQuery": "current operator relationship truth",
                "allowedSources": ["current_operator_context_inventory", "compact_self_map"],
                "requiredSourceRoles": ["controller_truth", "controller", "controller_self"],
                "excludedSourceRoles": ["assistant"],
                "requiredForCommit": False,
                "optionalForVisibleAnswer": True,
                "maxResults": 4,
            },
        ],
        "visibleAnswerScopeHint": "answer from canonical inventory and operator memory write",
        "backvoiceMayBeUseful": False,
        "backvoiceReasonIfUseful": "",
    }
    deck = engine.resolve_evidence_plan(base_deck, evidence_plan)
    fact_payloads = [engine.fact_payload(item) for item in deck.facts]
    schema = engine.load_schema(engine.EVIDENCE_DECK_SCHEMA_PATH)
    ok_deck, err_deck = transport.validate_contract_payload(
        {
            "turnId": deck.turn_id,
            "baseDeckRef": deck.base_deck_ref,
            "evidenceRequests": [engine.request_payload(item) for item in deck.evidence_requests],
            "facts": fact_payloads,
            "excludedFacts": [engine.fact_payload(item) for item in deck.excluded_facts],
            "unresolvedRequests": [engine.request_payload(item) for item in deck.unresolved_requests],
        },
        schema,
    )

    _assert(ok_deck, f"resolved evidence deck should validate: {err_deck}", failures)
    _assert(any(item.source_surface == "canonical_self_inventory" for item in deck.facts), "resolver should return canonical self inventory facts", failures)
    _assert(any(item.source_surface == "operator_sovereign_memory_write_state" for item in deck.facts), "resolver should return operator memory write facts", failures)
    _assert(any(item.source_surface == "current_operator_context_inventory" for item in deck.facts), "resolver should return current operator context inventory facts", failures)
    _assert(any(item.source_role == "operator" for item in deck.facts), "resolver should preserve operator source role facts", failures)
    _assert(not deck.unresolved_requests, "live resolver proof should not leave required requests unresolved", failures)


def main() -> int:
    failures: list[str] = []
    test_normalize_evidence_plan_supports_direct_and_wrapped_shapes(failures)
    test_resolve_evidence_plan_from_live_sources(failures)
    if failures:
        for item in failures:
            print(f"FAIL: {item}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
