#!/usr/bin/env python3
from __future__ import annotations

import me_anna_ctl_core as core


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    candidate = (
        "Main/CTL candidate answer for the current name-doctrine turn. "
        "This answer is intentionally long enough to prove controller-visible candidates are not preview-truncated, "
        "compressed, or rewritten before they become the committed reply. "
        "It carries the full bounded answer text through the contract and into controllerReplyOnly, "
        "because the hot-path renderer is no longer allowed to shorten or replace controller-truth speech. "
        "The final sentence must remain visible at the end of the candidate answer."
    )
    shadow = {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS"},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": "name_doctrine",
            "primaryQuestion": "Name doctrine",
            "requiredSurfaceClass": "current_self_identity",
            "candidateVisibleAnswer": candidate,
            "answerScope": "Bounded name doctrine.",
        },
    }
    override = core.build_main_ctl_authoritative_contract_override(
        {
            "turnId": "turn-hot-path-authority-deletion",
            "contractId": "turn-understanding-draft-hot-path-authority-deletion",
            "semanticFamily": "ambiguity_acknowledgement",
            "answerSeed": {
                "mustPreserveFrameBinding": True,
                "requiredFrameId": "stale-frame",
                "requiredItemOrdinal": 0,
            },
        },
        shadow,
        prompt_text="operator follow-up",
    )
    require(core.coerce_text(override.get("semanticFamily")) == "name_doctrine", "Main/CTL family must own the override")
    answer_seed = override.get("answerSeed") if isinstance(override.get("answerSeed"), dict) else {}
    require(not bool(answer_seed.get("mustPreserveFrameBinding")), "controller-truth override must drop stale frame binding")
    require(answer_seed.get("candidateVisibleAnswer") == candidate, "Main/CTL candidate answer must not be preview-truncated")
    require(
        answer_seed.get("failClosedNotice") == candidate,
        "Main/CTL fail-closed notice must use the full committed candidate when one exists",
    )
    require(
        ("Main/CTL family authority" + " is incomplete") not in core.coerce_text(answer_seed.get("failClosedNotice")),
        "old generic family-authority fallback must not remain in controller-truth contracts",
    )
    require(core.validate_turn_understanding_contract(override).get("valid"), "override contract must validate")

    runtime = core.ensure_runtime_defaults(
        {
            "turnUnderstandingContract": override,
            "turnUnderstandingRolloutMeta": {
                "available": True,
                "rolloutMode": "authoritative",
                "familyAllowlistMatch": True,
                "authoritativeSource": "understanding_contract",
            },
            "selfAnswerSurfaceClass": "current_self_identity",
            "selfAnswerSurfaceId": "me_anna_identity_current",
            "selfAnswerSurfaceSummary": "Compressed identity summary that must not replace Main/CTL.",
        }
    )
    text, surface = core.build_controller_direct_self_reply(runtime, "operator follow-up")
    require(text == "", "direct self renderer must not run for Main/CTL-owned controller-truth turns")
    require(surface == {}, "direct self renderer must not emit a surface for Main/CTL-owned controller-truth turns")
    require(
        not core.controller_direct_self_fastpath_allowed(runtime),
        "committed Main/CTL name-doctrine contracts must not use the direct-render hot path as final speaker",
    )
    require(
        core.committed_main_ctl_controller_truth_turn(runtime),
        "Main/CTL-owned controller-truth turns must be detected before the direct-render path",
    )
    require(
        core.main_ctl_controller_truth_candidate_reply_only(runtime) == candidate,
        "validated Main/CTL controller-truth candidates must become the committed reply instead of being rewritten",
    )
    runtime_with_recall = {
        **runtime,
        "recallQueryClass": "durable_semantic",
        "durableSemanticRecallContext": "Durable Semantic Recall (auto): archived name-doctrine evidence exists.",
    }
    require(
        not core.controller_direct_self_fastpath_allowed(runtime_with_recall),
        "name-doctrine turns with durable recall evidence must pass through Main instead of direct-render hot path",
    )
    source_text = core.__loader__.get_source(core.__name__) or ""
    require(
        "direct_controller_truth_turn = bool(" not in source_text,
        "legacy direct controller-truth hot path must not have an executable eligibility expression",
    )
    print("PASS hot_path_authority_deletion_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
