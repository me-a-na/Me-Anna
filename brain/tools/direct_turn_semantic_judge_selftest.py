from __future__ import annotations

import codex_direct_turn_semantic_judge


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    parse_input = {
        "raw_utterance": "do you know what temporal is currently doing for you?",
        "source_surface": "telegram",
        "timestamp": "2026-04-12T16:00:00Z",
        "session_key": "agent:main:telegram:direct:685428367",
        "message_id": "1",
        "reply_target": "",
    }
    fallback_runtime = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        parse_input["raw_utterance"],
        parse_input,
    )
    assert_true(
        fallback_runtime["interpretation_class"] == "safe_abstain",
        "raw-prompt temporal question should fail closed instead of semantic fallback binding",
    )
    assert_true(
        fallback_runtime["safe_abstain_reason"] == "model_unavailable",
        "raw-prompt temporal question should explain fail-closed reason",
    )

    typo_parse_input = {
        **parse_input,
        "raw_utterance": "tell me in detail about this temportal. also, why do you speak about me-anna as a 3-rd person?",
        "message_id": "2",
    }
    fallback_typo = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        typo_parse_input["raw_utterance"],
        typo_parse_input,
    )
    assert_true(
        fallback_typo["interpretation_class"] == "safe_abstain",
        "broad typoed temporal prompt should fail closed instead of forcing a guessed family",
    )
    assert_true(
        fallback_typo["safe_abstain_reason"] == "model_unavailable",
        "broad typoed temporal prompt should carry fail-closed reason",
    )

    durable_parse_input = {
        **parse_input,
        "raw_utterance": "do you remember what I told you your name means?",
        "message_id": "3",
        "recall_review": {
            "recallQueryClass": "durable_semantic",
        },
    }
    fallback_durable = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        durable_parse_input["raw_utterance"],
        durable_parse_input,
    )
    assert_true(
        fallback_durable["interpretation_class"] == "durable_semantic",
        "structured recall_review should resolve to durable_semantic fallback",
    )

    identity_parse_input = {
        **parse_input,
        "raw_utterance": "do you know what your name means? what me-anna means?",
        "message_id": "3b",
    }
    fallback_identity = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        identity_parse_input["raw_utterance"],
        identity_parse_input,
    )
    assert_true(
        fallback_identity["interpretation_class"] == "safe_abstain",
        "plain name-meaning prompt should no longer semantic-bind in deterministic fallback",
    )

    name_prompt_parse_input = {
        **parse_input,
        "raw_utterance": "what is your name? and how do i call you usually?",
        "message_id": "3c",
    }
    fallback_name_prompt = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        name_prompt_parse_input["raw_utterance"],
        name_prompt_parse_input,
    )
    assert_true(
        fallback_name_prompt["interpretation_class"] == "safe_abstain",
        "direct name/call-name prompt should fail closed instead of semantic fallback binding",
    )

    purpose_parse_input = {
        **parse_input,
        "raw_utterance": "what is your purpose?",
        "message_id": "3d",
    }
    fallback_purpose = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        purpose_parse_input["raw_utterance"],
        purpose_parse_input,
    )
    assert_true(
        fallback_purpose["interpretation_class"] == "safe_abstain",
        "purpose prompt should fail closed instead of semantic fallback binding",
    )

    architect_parse_input = {
        **parse_input,
        "raw_utterance": "what is architect mind?",
        "message_id": "3e",
    }
    fallback_architect = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        architect_parse_input["raw_utterance"],
        architect_parse_input,
    )
    assert_true(
        fallback_architect["interpretation_class"] == "safe_abstain",
        "architect-mind prompt should fail closed instead of semantic fallback binding",
    )

    organs_parse_input = {
        **parse_input,
        "raw_utterance": "give me a list with all the organs you currently have",
        "message_id": "3f",
    }
    fallback_organs = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        organs_parse_input["raw_utterance"],
        organs_parse_input,
    )
    assert_true(
        fallback_organs["interpretation_class"] == "safe_abstain",
        "organ-list prompt should fail closed instead of semantic fallback binding",
    )

    continuation_parse_input = {
        **parse_input,
        "raw_utterance": "what did you mean there?",
        "message_id": "4",
    }
    continuation_fallback = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        continuation_parse_input["raw_utterance"],
        continuation_parse_input,
    )
    assert_true(
        continuation_fallback["interpretation_class"] == "safe_abstain",
        "same-session continuation wording must not create a clarification/followup bind without structured recent-context evidence",
    )

    recent_context_parse_input = {
        **parse_input,
        "raw_utterance": "yes, do point 3 for me",
        "recent_context_referent_resolution": {
            "chosenReferent": {
                "referentClass": "assistant_list_item",
                "referentId": "turn-prev:bullet:3",
                "referentLabel": "check whether me-anna has any direct attested cuneiform parallel",
            },
            "confidence": 0.9,
            "ambiguityFlag": False,
        },
        "ingress_understanding": {
            "acts": [
                {
                    "actClass": "followup_reference",
                    "targetDomain": "recent_context",
                    "referentNeed": "recent_context",
                }
            ]
        },
    }
    fallback_recent_context = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        recent_context_parse_input["raw_utterance"],
        recent_context_parse_input,
    )
    assert_true(
        fallback_recent_context["interpretation_class"] == "safe_abstain",
        "recent-context callback should suppress a standalone direct-turn bind",
    )
    assert_true(
        fallback_recent_context["safe_abstain_reason"] == "recent_context_primary",
        "recent-context callback should explain the abstain reason",
    )

    doctrine_parse_input = {
        **parse_input,
        "raw_utterance": "remember this, this is who you are",
        "operator_sovereignty_decision": {
            "operatorOverrideContract": {
                "overrideType": "operator_sovereign_doctrine",
                "targetDomain": "self_identity",
            }
        },
    }
    fallback_doctrine = codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
        doctrine_parse_input["raw_utterance"],
        doctrine_parse_input,
    )
    assert_true(
        fallback_doctrine["interpretation_class"] == "self_identity",
        "operator sovereign doctrine assignment should keep direct-turn on self_identity rather than flattening to ordinary chat",
    )

    finalized = codex_direct_turn_semantic_judge.finalize_interpretation(
        {
            "interpretation_class": "self_runtime",
            "wants_depth": True,
            "confidence": 0.93,
            "winner_margin": 0.44,
            "needs_clarification": False,
            "clarification_question": "",
            "safe_abstain_reason": "",
            "quoted_support_spans": [
                {
                    "text": "temportal",
                    "start": 32,
                    "end": 41,
                }
            ],
            "rationale_short": "Likely typo for Temporal in a direct explanatory question.",
        },
        typo_parse_input,
    )
    assert_true(finalized["interpretation_class"] == "self_runtime", "validated model payload should survive as self_runtime")
    assert_true(finalized["wants_depth"] is True, "validated model payload should preserve wants_depth")
    assert_true(
        isinstance(finalized["quoted_support_spans"], list) and len(finalized["quoted_support_spans"]) == 1,
        "validated model payload should preserve exact support spans",
    )

    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
