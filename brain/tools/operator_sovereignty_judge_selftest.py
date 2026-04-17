#!/usr/bin/env python3
"""Focused selftest for the operator sovereignty judge contract."""

from __future__ import annotations

import codex_operator_sovereignty_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    sample = {
        "prompt_text": 'remember this, this is who you are: you are the me-an-na, the articulated powers/principles of anna',
        "acts": [
            {
                "act_id": "a1",
                "act_text": "remember this, this is who you are",
                "act_class": "doctrine_assignment",
                "target_domain": "doctrine",
                "referent_need": "none",
                "operator_override_requested": True,
            }
        ],
        "recent_turn_window": [],
        "current_surface": {"selfTurnFacet": "identity_doctrine", "selfAnswerSurfaceClass": "current_self_identity"},
        "recent_context_referent_resolution": {},
    }

    fallback = judge.derive_fallback_contract(sample)
    contract = fallback["operator_override_contract"]
    expect(contract["override_type"] == "operator_sovereign_doctrine", "fallback should recognize explicit doctrine assignment", failures)
    expect(contract["writer_key"] == "self_doctrine_identity", "fallback should route explicit doctrine assignment to the doctrine writer", failures)
    expect(contract["must_execute"], "explicit doctrine assignment should be marked must_execute", failures)

    finalized = judge.finalize_contract(
        {
            "operator_override_contract": {
                "override_type": "operator_sovereign_doctrine",
                "target_domain": "doctrine",
                "must_execute": True,
                "writer_key": "self_doctrine_identity",
                "normalized_statements": [
                    "ME-ANNA is the articulated powers/principles of anna under the celestial principle."
                ],
                "confidence": 0.98,
                "rationale_short": "The operator is explicitly assigning durable self/doctrine law.",
            },
            "summary": "Operator-bestowed doctrine assignment accepted.",
        },
        sample,
    )
    final_contract = finalized["operator_override_contract"]
    expect(final_contract["override_type"] == "operator_sovereign_doctrine", "finalized doctrine contract should preserve override type", failures)
    expect(final_contract["normalized_statements"], "finalized doctrine contract should preserve canonicalized statements", failures)

    memory_sample = {
        "prompt_text": "remember this memory exactly",
        "acts": [
            {
                "act_id": "a1",
                "act_text": "remember this memory exactly",
                "act_class": "memory_write_request",
                "target_domain": "memory",
                "referent_need": "none",
                "operator_override_requested": True,
                "required_writer": "memory_write",
            }
        ],
        "recent_turn_window": [],
        "current_surface": {"selfTurnFacet": "none", "selfAnswerSurfaceClass": "none"},
        "recent_context_referent_resolution": {},
    }
    memory_contract = judge.derive_fallback_contract(memory_sample)["operator_override_contract"]
    expect(memory_contract["writer_key"] == "memory_write", "fallback should recognize explicit memory writes", failures)

    runtime_sample = {
        "prompt_text": "from now on use xhigh as your thinking default",
        "acts": [
            {
                "act_id": "a1",
                "act_text": "from now on use xhigh as your thinking default",
                "act_class": "command",
                "target_domain": "runtime_policy",
                "referent_need": "none",
                "operator_override_requested": True,
                "required_writer": "runtime_policy",
            }
        ],
        "recent_turn_window": [],
        "current_surface": {"selfTurnFacet": "none", "selfAnswerSurfaceClass": "none"},
        "recent_context_referent_resolution": {},
    }
    runtime_contract = judge.derive_fallback_contract(runtime_sample)["operator_override_contract"]
    expect(runtime_contract["writer_key"] == "runtime_policy", "fallback should recognize explicit runtime policy commands", failures)

    if failures:
        raise SystemExit("FAIL operator_sovereignty_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_sovereignty_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
