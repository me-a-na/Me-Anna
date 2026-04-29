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

    normal = "Hey. I am here, present, and able to answer."
    issues = core.final_visible_answer_issues(normal, source_kind="main_ctl_candidate_visible_answer", source_path="turnUnderstandingContract.candidateVisibleAnswer")
    assert_false(bool(issues), f"normal visible candidate should pass, got {issues}")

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
