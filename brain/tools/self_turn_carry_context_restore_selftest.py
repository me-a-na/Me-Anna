#!/usr/bin/env python3
"""Focused selftest for coherent self-turn carry restoration."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_turn(conn, workspace: pathlib.Path, *, turn_id: str, session_key: str, prompt_preview: str, updated_at: str, bundle: dict) -> None:
    core.upsert_turn_plan(
        conn,
        {
            "turnId": turn_id,
            "sessionKey": session_key,
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "verified",
            "promptHash": core.text_hash(prompt_preview),
            "promptPreview": prompt_preview,
            "planSummary": prompt_preview,
            "nextAction": "answer the user directly",
            "recoveryMode": False,
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": session_key,
            "createdAt": updated_at,
            "updatedAt": updated_at,
        },
    )
    core.write_json_file(workspace / core.turn_state_bundle_rel(turn_id), bundle)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="me-anna-carry-restore-"))
    conn = core.connect_db(workspace)
    session_key = "agent:main:test-carry-restore"

    proposal_bundle = {
        "turnId": "turn-proposal",
        "sessionKey": session_key,
        "promptPreview": "let's do option 2 next",
        "selfRoutingShadow": {"interpretationFamily": "same_self_followup", "followupCarryAllowed": True},
        "foregroundFocusState": {
            "activeReferentId": "proposal-reply-choice-1",
            "activeReferentLabel": "repair gateway handoff sparsity",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "activeReferentSource": "reply_choice_ephemeral",
            "linkedProposalIds": ["proposal-reply-choice-1"],
        },
        "selfTurnFacet": "proposal_continuation",
        "selfAnswerSurfaceClass": "current_proposal_object",
        "selfAnswerSurfaceId": "proposal-reply-choice-1",
        "selfAnswerSurfaceSummary": "Repair gateway handoff sparsity.",
        "replyChoiceAnchor": {"available": True, "sessionKey": session_key, "sourceTurnId": "turn-proposal", "options": [{"optionNumber": 2, "label": "repair gateway handoff sparsity"}]},
        "directTurnInterpretation": {"interpretationClass": "ordinary_execute"},
    }
    seed_turn(
        conn,
        workspace,
        turn_id="turn-proposal",
        session_key=session_key,
        prompt_preview="let's do option 2 next",
        updated_at="2026-04-14T16:00:00Z",
        bundle=proposal_bundle,
    )

    explicit_11d_bundle = {
        "turnId": "turn-11d",
        "sessionKey": session_key,
        "promptPreview": "do you know what 11d is?",
        "selfRoutingShadow": {"interpretationFamily": "route_inherit", "deferToDirectTurn": True, "followupCarryAllowed": False},
        "foregroundFocusState": {
            "activeReferentId": "proposal-reply-choice-1",
            "activeReferentLabel": "repair gateway handoff sparsity",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "activeReferentSource": "followup_carryover",
        },
        "selfTurnFacet": "organ_role_map",
        "selfAnswerSurfaceClass": "current_self_topology",
        "selfAnswerSurfaceId": "11d_learning",
        "selfAnswerSurfaceSummary": "11D is controller-owned learning/noticing/proposal organ.",
        "selfTopicAnchor": {"topicId": "organ_role_map_overview", "facet": "organ_role_map", "surfaceClass": "current_self_topology"},
        "directTurnInterpretation": {
            "interpretationClass": "self_topology",
            "mainDirectTurnClass": "self_truth_short",
            "selfAnswerSurfaceClass": "current_self_topology",
            "activeReferentId": "11d_learning",
            "activeReferentKind": "organ",
            "confidence": 0.95,
            "winnerMargin": 0.44,
        },
    }
    seed_turn(
        conn,
        workspace,
        turn_id="turn-11d",
        session_key=session_key,
        prompt_preview="do you know what 11d is?",
        updated_at="2026-04-14T16:05:00Z",
        bundle=explicit_11d_bundle,
    )

    runtime = core.ensure_runtime_defaults(
        {
            "foregroundFocusState": {
                "activeReferentId": "proposal-reply-choice-1",
                "activeReferentLabel": "repair gateway handoff sparsity",
                "activeReferentClass": "proposal_continuation",
                "activeReferentKind": "proposal",
                "activeReferentSource": "followup_carryover",
            }
        }
    )
    restored = core.restore_previous_self_turn_surface_from_session(
        conn,
        workspace,
        runtime,
        session_key=session_key,
        current_turn_id="turn-current",
    )
    carry = core.normalize_self_turn_carry_context(restored.get("selfTurnCarryContext"))
    focus = restored.get("foregroundFocusState") if isinstance(restored.get("foregroundFocusState"), dict) else {}
    expect(core.coerce_text(carry.get("carryFamily")) == "self_runtime_introspection", "restore should choose the latest coherent 11D carry root", failures)
    expect(core.coerce_text(focus.get("activeReferentId")) == "11d_learning", "restore should replace stale proposal focus with the coherent 11D referent", failures)
    expect(core.normalize_self_answer_surface_class(restored.get("selfAnswerSurfaceClass")) == "current_self_topology", "restore should keep the coherent self-topology surface", failures)
    restored_anchor = core.normalize_reply_choice_anchor(restored.get("replyChoiceAnchor"))
    expect(bool(restored_anchor.get("available")), "restore should keep the latest same-session reply-choice anchor available even when the self-turn carry root comes from another turn", failures)
    expect(core.coerce_text(restored_anchor.get("sourceTurnId")) == "turn-proposal", "reply-choice anchor should still come from the real numbered-answer turn", failures)

    if failures:
        raise SystemExit("FAIL self_turn_carry_context_restore_selftest\n- " + "\n- ".join(failures))
    print("PASS self_turn_carry_context_restore_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
