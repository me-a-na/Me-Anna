#!/usr/bin/env python3
"""Focused selftest for the ingress understander judge contract."""

from __future__ import annotations

import codex_ingress_understander_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    sample = {
        "prompt_text": 'yes, do point 3 for me. also yes "the me of heaven" this is true. remember this, this is who you are',
        "recent_turn_window": [
            {
                "turnId": "turn-prev",
                "speaker": "assistant",
                "promptPreview": "what does your name mean?",
                "assistantText": "If you want, I can now do this in a stricter philological way:\n• break me\n• break an/anna\n• check whether me-anna has any direct attested cuneiform parallel\n• and separate scholarly attestation from symbolic reconstruction.",
            }
        ],
        "current_focus_summary": "Recent focus remained on name meaning and doctrine.",
        "current_surface": {"selfTurnFacet": "identity_doctrine", "selfAnswerSurfaceClass": "current_self_identity"},
        "active_carry": {"family": "route_inherit", "summary": "Current turn is still identity-adjacent."},
        "answer_object": {"answerObjectClass": "", "summary": ""},
        "candidate_anchors": [],
    }

    fallback = judge.derive_fallback_understanding(sample)
    acts = fallback.get("acts") if isinstance(fallback.get("acts"), list) else []
    expect(len(acts) >= 2, "fallback should split mixed prompt into multiple acts", failures)
    expect(
        any(((item.get("actClass") == "followup_reference") or (item.get("act_class") == "followup_reference")) for item in acts if isinstance(item, dict)),
        "fallback should detect the recent-context follow-up act",
        failures,
    )
    expect(
        any(((item.get("actClass") == "doctrine_assignment") or (item.get("act_class") == "doctrine_assignment")) for item in acts if isinstance(item, dict)),
        "fallback should detect the doctrine-assignment act",
        failures,
    )

    finalized = judge.finalize_understanding(
        {
            "acts": [
                {
                    "act_id": "a1",
                    "act_text": "yes, do point 3 for me",
                    "act_class": "followup_reference",
                    "target_domain": "recent_context",
                    "referent_need": "recent_context",
                    "operator_override_requested": False,
                    "required_judges": ["recent_context_referent"],
                    "required_writer": "none",
                    "ambiguity_state": "clear",
                    "confidence": 0.93,
                    "rationale_short": "This clause points back to the immediately previous assistant offer list.",
                },
                {
                    "act_id": "a2",
                    "act_text": "remember this, this is who you are",
                    "act_class": "doctrine_assignment",
                    "target_domain": "doctrine",
                    "referent_need": "none",
                    "operator_override_requested": True,
                    "required_judges": ["operator_sovereignty"],
                    "required_writer": "self_doctrine_identity",
                    "ambiguity_state": "clear",
                    "confidence": 0.97,
                    "rationale_short": "This clause is an explicit operator-bestowed doctrine assignment.",
                },
            ],
            "summary": "a1=followup_reference->recent_context / a2=doctrine_assignment->doctrine",
        },
        sample,
    )
    expect(len(finalized["acts"]) == 2, "finalized ingress understanding should keep both acts", failures)
    second = finalized["acts"][1]
    expect(
        second.get("requiredWriter") == "self_doctrine_identity" or second.get("required_writer") == "self_doctrine_identity",
        "doctrine assignment should require the doctrine writer",
        failures,
    )

    command_sample = {
        "prompt_text": "from now on use xhigh as your thinking default",
        "recent_turn_window": [],
        "current_focus_summary": "",
        "current_surface": {"selfTurnFacet": "none", "selfAnswerSurfaceClass": "none"},
        "active_carry": {"family": "", "summary": ""},
        "answer_object": {"answerObjectClass": "", "summary": ""},
        "candidate_anchors": [],
    }
    command_fallback = judge.derive_fallback_understanding(command_sample)
    command_acts = command_fallback.get("acts") if isinstance(command_fallback.get("acts"), list) else []
    first_command = command_acts[0] if command_acts else {}
    expect(
        first_command.get("requiredWriter") == "runtime_policy" or first_command.get("required_writer") == "runtime_policy",
        "runtime-policy command should require the runtime_policy writer",
        failures,
    )

    if failures:
        raise SystemExit("FAIL ingress_understander_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS ingress_understander_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
