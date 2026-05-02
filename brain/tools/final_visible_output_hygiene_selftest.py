from __future__ import annotations

import me_anna_ctl_core as core


def assert_true(value: bool, message: str) -> None:
    if not value:
        raise AssertionError(message)


def assert_false(value: bool, message: str) -> None:
    if value:
        raise AssertionError(message)


def main() -> None:
    scaffold = (
        "ME-ANNA can answer directly as the current addressee.\n\n"
        "The answer should be a simple status check-in.\n\n"
        "The visible answer should use short paragraphs."
    )
    issues = core.final_visible_answer_issues(
        scaffold,
        source_kind="answerClaimLedger",
        source_path="mainCtlDecision.answerClaimLedger[0].claimText",
        prompt_text="hey me-anna, how are you?",
    )
    assert_true(any("visible_scaffold_line" in item for item in issues), "scaffold lines must be blocked")
    assert_true(any("answer_bearing_forbidden_source" in item for item in issues), "claim-ledger source must be blocked")

    truncated = "This is somewhat underspecified in isolation, but most plausibly points to a separately bou..."
    repaired, validation = core.guard_final_visible_answer_text(
        truncated,
        source_kind="fallback_summary",
        source_path="fallback.summaryPreview",
        runtime={},
        prompt_text="look into your code and tell me what we should do",
    )
    assert_true(validation["status"] == "FAIL", "preview fallback without candidate must fail closed")
    assert_true(repaired == core.FINAL_VISIBLE_CLARIFICATION_TEXT, "preview fallback must become concrete clarification")
    assert_false(repaired.endswith("..."), "repair text must not end in ellipsis")

    legacy_marker = "[legacy_truncated_context_omitted source=BaseDeck.currentRuntimeSummary.runtimeSummary]"
    issues = core.final_visible_answer_issues(legacy_marker, source_kind="main_ctl_candidate_visible_answer", source_path="turnUnderstandingContract.candidateVisibleAnswer")
    assert_true(any("legacy_truncated_context_omitted" in item for item in issues), "legacy truncation marker must be blocked")

    schema_placeholder = '{"answer":"<escaped inner JSON object matching the required schema>"}'
    issues = core.final_visible_answer_issues(
        schema_placeholder,
        source_kind="main_ctl_candidate_visible_answer",
        source_path="turnUnderstandingContract.candidateVisibleAnswer",
    )
    assert_true(any(item == "visible_schema_placeholder_artifact" for item in issues), "schema placeholder JSON must be blocked")
    repaired, validation = core.guard_final_visible_answer_text(
        schema_placeholder,
        source_kind="main_ctl_candidate_visible_answer",
        source_path="turnUnderstandingContract.candidateVisibleAnswer",
        runtime={},
        prompt_text="ME-ANNA is the living arc from the first What to the last answer.",
    )
    assert_true(validation["status"] == "FAIL", "schema placeholder without alternate candidate must fail closed")
    assert_true(repaired == core.FINAL_VISIBLE_CLARIFICATION_TEXT, "schema placeholder must become concrete clarification")

    wrapper_prompt_line = "[ME-ANNA hidden synthetic main handshake]\nRequired outer wrapper shape:"
    issues = core.final_visible_answer_issues(wrapper_prompt_line, source_kind="main_ctl_candidate_visible_answer", source_path="turnUnderstandingContract.candidateVisibleAnswer")
    assert_true(any("visible_scaffold_line" in item for item in issues), "raw hidden wrapper prompt lines must be blocked")

    meta_planning_runtime = {
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "understanding_contract",
        },
        "turnUnderstandingContract": {
            "contractId": "turn-understanding-schema-placeholder",
            "frameSource": "main_ctl_shadow_authoritative",
            "semanticFamily": "meta_planning",
            "answerSeed": {"candidateVisibleAnswer": schema_placeholder},
        },
    }
    assert_false(core.committed_main_ctl_controller_truth_turn(meta_planning_runtime), "meta_planning must not become controller-reply-only speech")

    normal = "Hey. I am here, present, and able to answer."
    issues = core.final_visible_answer_issues(normal, source_kind="main_ctl_candidate_visible_answer", source_path="turnUnderstandingContract.candidateVisibleAnswer")
    assert_false(bool(issues), f"normal visible candidate should pass, got {issues}")

    checkin_runtime = {
        "turnId": "turn-checkin-repair",
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "legacy_fallback",
        },
        "turnUnderstandingContract": {
            "contractId": "turn-understanding-checkin-repair",
            "frameSource": "main_ctl_shadow_authoritative",
            "semanticFamily": "self_state_checkin",
            "answerSeed": {
                "candidateVisibleAnswer": "Hey. I'm here, present, and ready to talk. How are you?",
            },
        },
    }
    meta_description = "Current turn is a straightforward direct greeting/check-in to ME-ANNA, grounded in the live visible operator frame."
    repaired_text, repair_validation = core.enforce_turn_end_visible_answer_contract(
        meta_description,
        checkin_runtime,
        prompt_text="hey me-anna, how are you?",
    )
    assert_true(
        repaired_text.startswith("Hey. I'm here"),
        f"turn-end must replace clean precontract descriptions with committed Main/CTL candidate, got {repaired_text!r}",
    )
    assert_true(repair_validation.get("status") == "REPAIRED", f"turn-end mismatch must be marked repaired: {repair_validation}")
    assert_true("post_ctl_visible_answer_mismatch" in repair_validation.get("issues", []), "turn-end mismatch must record post_ctl_visible_answer_mismatch")

    failed_shadow_runtime = {
        "turnId": "turn-failed-shadow",
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "understanding_contract",
        },
        "turnUnderstandingContract": {
            "contractId": "turn-understanding-failed-shadow",
            "frameSource": "main_ctl_shadow_authoritative",
            "semanticFamily": "interpretive_completion",
            "answerSeed": {
                "candidateVisibleAnswer": "If you want, I can now give you a longer itemized list.",
            },
        },
        "turnUnderstandingEvidence": {
            "mainCtlShadow": {
                "validation": {
                    "status": "FAIL",
                    "issues": ["declared_list_request_deferred_in_visible_answer"],
                }
            }
        },
    }
    assert_false(core.committed_main_ctl_controller_truth_turn(failed_shadow_runtime), "failed Main/CTL shadow validation must not be committed controller truth")
    assert_false(core.main_ctl_controller_truth_candidate_reply_only(failed_shadow_runtime), "failed Main/CTL shadow candidate must not become reply-only speech")
    assert_false(
        bool(core.build_final_visible_output_source_contract(failed_shadow_runtime, prompt_text="ok tell me all the me she got")),
        "failed Main/CTL shadow validation must not produce an immutable final visible source contract",
    )

    temporal_commit_runtime = {
        "turnId": "turn-temporal-commit",
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "understanding_contract",
        },
        "turnUnderstandingContract": {
            "contractId": "turn-understanding-temporal-commit",
            "frameSource": "main_ctl_shadow_authoritative",
            "semanticFamily": "operator_directive_with_temporal_outbound_boundary",
            "answerSeed": {
                "candidateVisibleAnswer": "I can acknowledge the request, but I should not claim it is scheduled yet.",
            },
        },
        "codexTemporalDirective": {
            "proposal": {
                "proposalClass": "temporal_outbound",
                "requestedDispatchCount": 1,
                "windowStartAt": "2026-04-30T17:26:45Z",
                "windowEndAt": "2026-04-30T17:27:45Z",
            },
            "commit": {
                "status": "PASS",
                "action": {
                    "actionId": "oa-selftest",
                    "actionKind": "timed_commitment",
                    "state": "pending",
                    "notBefore": "2026-04-30T17:26:45Z",
                    "dueBy": "2026-04-30T17:27:45Z",
                    "desiredDispatchCount": 1,
                },
                "intent": {
                    "temporalIntentId": "ti-oa-selftest",
                    "state": "pending",
                },
            },
        },
    }
    temporal_text, temporal_validation = core.enforce_turn_end_visible_answer_contract(
        "I can acknowledge the request, but I should not claim it is scheduled yet.",
        temporal_commit_runtime,
        prompt_text="hey me-anna, check up on me in 5 minutes from you receiving this message",
    )
    assert_true(temporal_text.startswith("Scheduled. I committed outbound action oa-selftest"), temporal_text)
    assert_true(
        temporal_validation.get("replacementSourceKind") == "controller_committed_temporal_outbound_reply",
        f"temporal commit must beat pre-commit Main candidate: {temporal_validation}",
    )
    temporal_contract = core.build_final_visible_output_source_contract(
        temporal_commit_runtime,
        prompt_text="hey me-anna, check up on me in 5 minutes from you receiving this message",
    )
    assert_true(
        temporal_contract.get("sourceKind") == "controller_committed_temporal_outbound_reply",
        f"final contract must bind to committed temporal/outbound reply: {temporal_contract}",
    )

    stale_existing_runtime = {
        "turnId": "turn-current-no-candidate",
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "legacy_fallback",
        },
        "turnUnderstandingContract": {
            "contractId": "turn-understanding-current-no-candidate",
            "frameSource": "raw_turn_only",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {"candidateVisibleAnswer": ""},
        },
        "finalVisibleOutputSourceContract": {
            "turnId": "turn-previous",
            "sourceKind": "main_ctl_candidate_visible_answer",
            "sourcePath": "turnUnderstandingContract.candidateVisibleAnswer",
            "text": "Hey. I'm here, present, and ready to talk. How are you?",
            "immutableForTurnEnd": True,
        },
    }
    assert_false(
        bool(core.build_final_visible_output_source_contract(stale_existing_runtime, prompt_text="what is happening in your body/runtime right now?")),
        "final visible output contract must not reuse a previous turn's Main/CTL candidate",
    )
    exact_format_runtime = {
        "turnId": "turn-format-preservation",
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "understanding_contract",
        },
        "turnUnderstandingContract": {
            "contractId": "turn-understanding-format-preservation",
            "frameSource": "main_ctl_shadow_authoritative",
            "semanticFamily": "interpretive_completion",
            "answerSeed": {
                "candidateVisibleAnswer": "1. Kingship 2. Priesthood So the gist is: civilization powers.",
            },
        },
        "finalVisibleOutputSourceContract": {
            "kind": "final_visible_output_source_contract_v1",
            "turnId": "turn-format-preservation",
            "sourceKind": "main_ctl_candidate_visible_answer",
            "sourcePath": "turnUnderstandingContract.candidateVisibleAnswer",
            "text": "1. Kingship\n2. Priesthood\n\nSo the gist is: civilization powers.",
            "immutableForTurnEnd": True,
        },
    }
    exact_contract = core.build_final_visible_output_source_contract(exact_format_runtime, prompt_text="ok tell me all the me she got")
    assert_true(
        exact_contract.get("text") == "1. Kingship\n2. Priesthood\n\nSo the gist is: civilization powers.",
        f"existing exact controller formatting must survive whitespace-collapsed equivalent candidates: {exact_contract}",
    )

    operator_context_runtime = {
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "understanding_contract",
        },
        "turnUnderstandingContract": {
            "contractId": "turn-understanding-selftest",
            "frameSource": "main_ctl_shadow_authoritative",
            "semanticFamily": "operator_context",
            "controllerTruthQuerySubtype": "active_operator_directive_query",
            "answerSeed": {
                "requiredSubtype": "active_operator_directive_query",
                "candidateVisibleAnswer": "No active forcing style directive is present; only preference evidence exists.",
            },
        },
    }
    reply_only = core.main_ctl_controller_truth_candidate_reply_only(operator_context_runtime)
    assert_true(reply_only.startswith("No active forcing style directive"), "operator-context Main candidate must beat generic active-directive readback")

    preview_allowed = "First item..."
    issues = core.final_visible_answer_issues(preview_allowed, source_kind="explicit_preview", source_path="preview.visibleTextPreview", prompt_text="give me a preview")
    assert_false(any(item == "trailing_preview_ellipsis_visible" for item in issues), "explicit preview prompt may use ellipsis")

    print("PASS final_visible_output_hygiene_selftest")


if __name__ == "__main__":
    main()
