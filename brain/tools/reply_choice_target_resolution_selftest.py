#!/usr/bin/env python3
"""Focused selftests for judge-backed reply-choice target resolution and precedence."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core
import me_anna_self_unification


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def action_anchor() -> dict:
    return core.normalize_reply_choice_anchor(
        {
            "available": True,
            "sessionKey": "agent:main:test-reply-choice",
            "sourceTurnId": "turn-action-1",
            "sourcePromptPreview": "what should we do next?",
            "sourceConsultClass": "self_identity",
            "sourceConsultTarget": "backvoice",
            "sourceSelfTurnFacet": "organ_role_map",
            "sourceSelfAnswerSurfaceClass": "current_self_topology",
            "options": [
                {
                    "optionNumber": 2,
                    "label": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "summary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                }
            ],
            "summary": "Reply choice anchor holds option 2 for gateway handoff repair.",
        }
    )


def proposal_runtime() -> dict:
    runtime = core.ensure_runtime_defaults(
        {
            "replyChoiceAnchor": action_anchor(),
            "selfTopicAnchor": {
                "topicId": "backvoice",
                "topicClass": "reflective_lane",
                "topicLabel": "Backvoice",
                "facet": "organ_role_map",
                "surfaceClass": "current_self_topology",
                "sourceTurnId": "turn-old",
                "carryPolicy": "follow_until_explicit_shift",
                "truthRefs": [],
                "summary": "Backvoice topic anchor.",
            },
            "foregroundFocusState": {
                "activeReferentId": "temporal_orchestration",
                "activeReferentLabel": "Temporal",
                "activeReferentClass": "self_runtime_introspection",
                "activeReferentKind": "organ",
                "activeReferentOriginLane": "main",
                "summary": "Active referent: Temporal.",
            },
            "activeSelfWorkspace": {
                "proposalFrontier": [
                    {
                        "gapId": "gateway-handoff",
                        "title": "gateway handoff sparsity repair",
                        "summary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                        "approvalBoundary": "",
                        "proposalInstanceId": "proposal-gateway-handoff-instance",
                    }
                ],
                "proposalFrontierSummary": "gateway handoff sparsity repair",
            },
            "proposalCompilerState": {
                "proposals": [
                    {
                        "proposalId": "proposal-gateway-handoff",
                        "proposalInstanceId": "proposal-gateway-handoff-instance",
                        "gapId": "gateway-handoff",
                        "title": "gateway handoff sparsity repair",
                        "proposalClass": "runtime_floor_adjustment",
                        "operatorVisibleSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                        "boundedIntent": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                        "expectedBenefit": "Reduce visible-answer drift.",
                        "approvalBoundary": "",
                        "sourceFindingIds": [],
                    }
                ]
            },
        }
    )
    return runtime


def main() -> int:
    failures: list[str] = []
    selection = core.resolve_reply_choice_selection(
        proposal_runtime(),
        "2",
        session_key="agent:main:test-reply-choice",
    )
    expect(bool(selection.get("active")), "reply-choice selection should activate for bare 2", failures)

    original_reply_choice_judge = core.run_reply_choice_target_judge
    try:
        core.run_reply_choice_target_judge = lambda workspace, parse_input: (
            core.normalize_reply_choice_target_resolution(
                {
                    "available": True,
                    "resolutionClass": "proposal_target",
                    "matchedProposalId": "proposal-gateway-handoff",
                    "matchedProposalInstanceId": "proposal-gateway-handoff-instance",
                    "targetLabel": "gateway handoff sparsity repair",
                    "targetSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "confidence": 0.94,
                    "rationaleShort": "The selected option matches the current gateway handoff proposal object.",
                    "judgedAt": core.now_iso(),
                }
            ),
            "",
            0,
            False,
        )
        with tempfile.TemporaryDirectory(prefix="me-anna-reply-choice-target-") as tmp:
            resolved_selection, resolution = core.resolve_reply_choice_target_semantics(
                pathlib.Path(tmp),
                proposal_runtime(),
                selection,
                "2",
            )
        selected_target = resolved_selection.get("selectedTarget") if isinstance(resolved_selection.get("selectedTarget"), dict) else {}
        expect(core.coerce_text(resolution.get("resolutionClass")) == "proposal_target", "proposal target resolution should stay proposal_target", failures)
        expect(core.coerce_text(selected_target.get("targetSource")) == "compiled_proposal_match", "matched proposal target should use compiled_proposal_match source", failures)

        precedence_runtime = proposal_runtime()
        precedence_runtime["replyChoiceSelection"] = resolved_selection
        facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(precedence_runtime, consult_class_override="self_identity")
        expect(core.coerce_text(facet_resolution.get("facet")) == "proposal_continuation", "proposal target should outrank stale self topic anchor in facet resolution", failures)
        referent = me_anna_self_unification.derive_active_referent(
            "2",
            {"interpretationFamily": "self_proposal_continuation"},
            precedence_runtime.get("activeSelfWorkspace"),
            precedence_runtime.get("foregroundFocusState"),
            reply_choice_selection=resolved_selection,
        )
        expect(core.coerce_text(referent.get("activeReferentId")) == "proposal-gateway-handoff", "active referent should come from selected target rather than stale Temporal carryover", failures)

        ephemeral_runtime = proposal_runtime()
        ephemeral_runtime["proposalCompilerState"] = {"proposals": []}
        ephemeral_runtime["activeSelfWorkspace"]["proposalFrontier"] = []
        ephemeral_runtime["activeSelfWorkspace"]["proposalFrontierSummary"] = ""
        core.run_reply_choice_target_judge = lambda workspace, parse_input: (
            core.normalize_reply_choice_target_resolution(
                {
                    "available": True,
                    "resolutionClass": "proposal_target",
                    "matchedProposalId": "",
                    "matchedProposalInstanceId": "",
                    "targetLabel": "gateway handoff sparsity repair",
                    "targetSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "confidence": 0.86,
                    "rationaleShort": "The selected option is still a concrete next task even without a compiled proposal match.",
                    "judgedAt": core.now_iso(),
                }
            ),
            "",
            0,
            False,
        )
        with tempfile.TemporaryDirectory(prefix="me-anna-reply-choice-target-ephemeral-") as tmp:
            ephemeral_selection, ephemeral_resolution = core.resolve_reply_choice_target_semantics(
                pathlib.Path(tmp),
                ephemeral_runtime,
                selection,
                "let's do option 2 next",
            )
        ephemeral_target = ephemeral_selection.get("selectedTarget") if isinstance(ephemeral_selection.get("selectedTarget"), dict) else {}
        expect(core.coerce_text(ephemeral_resolution.get("resolutionClass")) == "proposal_target", "ephemeral action-like target should still be proposal_target", failures)
        expect(core.coerce_text(ephemeral_target.get("targetSource")) == "reply_choice_ephemeral", "unmatched proposal target should synthesize an ephemeral proposal-like target", failures)

        explicit_runtime = proposal_runtime()
        explicit_runtime["directTurnInterpretation"] = {
            "interpretationClass": "self_runtime",
            "mainDirectTurnClass": "self_truth_short",
            "controllerTruthFamilyClass": "self_runtime",
            "selfAnswerSurfaceClass": "current_self_runtime",
            "activeReferentId": "temporal_orchestration",
            "activeReferentKind": "organ",
            "confidence": 0.95,
            "winnerMargin": 0.44,
        }
        with tempfile.TemporaryDirectory(prefix="me-anna-reply-choice-target-explicit-") as tmp:
            explicit_selection, explicit_resolution = core.resolve_reply_choice_target_semantics(
                pathlib.Path(tmp),
                explicit_runtime,
                selection,
                "what is Temporal doing for you?",
            )
        expect(core.coerce_text(explicit_resolution.get("resolutionClass")) == "defer_to_explicit_prompt_target", "explicit self-runtime target should outrank reply-choice carry", failures)
        explicit_target = explicit_selection.get("selectedTarget") if isinstance(explicit_selection.get("selectedTarget"), dict) else {}
        expect(not core.coerce_text(explicit_target.get("targetId")), "explicit override should not synthesize a reply-choice selected target", failures)
    finally:
        core.run_reply_choice_target_judge = original_reply_choice_judge

    if failures:
        raise SystemExit("FAIL reply_choice_target_resolution_selftest\n- " + "\n- ".join(failures))
    print("PASS reply_choice_target_resolution_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
