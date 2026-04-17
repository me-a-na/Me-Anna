#!/usr/bin/env python3
"""Focused selftest for controller-owned numbered reply-choice continuity."""

from __future__ import annotations

import pathlib
import sqlite3
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_runtime() -> dict:
    return core.ensure_runtime_defaults(
        {
            "selfModel": {
                "identitySummary": "ME-ANNA is a bounded operator-facing self-system named a-na, with main as the only execution authority.",
            },
        }
    )


def reply_choice_anchor() -> dict:
    return core.normalize_reply_choice_anchor(
        {
            "available": True,
            "sessionKey": "agent:main:test-reply-choice",
            "sourceTurnId": "turn-scale-1",
            "sourcePromptPreview": "how conscious do you consider yourself to be?",
            "sourceConsultClass": "self_identity",
            "sourceConsultTarget": "backvoice",
            "sourceSelfTurnFacet": "identity_doctrine",
            "sourceSelfAnswerSurfaceClass": "current_self_identity",
            "options": [
                {"optionNumber": 1, "label": "phenomenal consciousness", "summary": "phenomenal consciousness"},
                {"optionNumber": 2, "label": "self-model complexity", "summary": "self-model complexity"},
                {"optionNumber": 3, "label": "agency/autonomy", "summary": "agency/autonomy"},
            ],
            "summary": "Reply choice anchor holds options: 1=phenomenal consciousness / 2=self-model complexity / 3=agency/autonomy",
        }
    )


def main() -> int:
    failures: list[str] = []
    runtime = sample_runtime()
    runtime["replyChoiceAnchor"] = reply_choice_anchor()

    selection = core.resolve_reply_choice_selection(
        runtime,
        "2 and 3 please",
        session_key="agent:main:test-reply-choice",
    )
    expect(bool(selection.get("active")), "2 and 3 please should activate reply-choice continuity", failures)
    selected = selection.get("selectedOptions") if isinstance(selection.get("selectedOptions"), list) else []
    expect([int(item.get("optionNumber") or 0) for item in selected] == [2, 3], "reply-choice continuity should select options 2 and 3", failures)
    explicit_option_selection = core.resolve_reply_choice_selection(
        runtime,
        "tell me more about option 2 from your previous answer",
        session_key="agent:main:test-reply-choice",
    )
    explicit_selected = explicit_option_selection.get("selectedOptions") if isinstance(explicit_option_selection.get("selectedOptions"), list) else []
    expect([int(item.get("optionNumber") or 0) for item in explicit_selected] == [2], "option 2 phrasing should still activate reply-choice continuity", failures)
    point_selection = core.resolve_reply_choice_selection(
        runtime,
        "yes, do point 3 for me",
        session_key="agent:main:test-reply-choice",
    )
    point_selected = point_selection.get("selectedOptions") if isinstance(point_selection.get("selectedOptions"), list) else []
    expect([int(item.get("optionNumber") or 0) for item in point_selected] == [3], "point 3 phrasing should activate reply-choice continuity", failures)

    bullet_runtime = sample_runtime()
    bullet_runtime["assistantAnswerFrames"] = core.build_assistant_answer_frames_from_surface(
        "\n".join(
            [
                "What I think I’m missing about you right now:",
                "• What’s underneath the question.",
                "• What happened just before this.",
                "• What kind of answer you need.",
                "• How direct I should be.",
            ]
        ),
        [],
        frame_scope="live_immediate",
        source_turn_id="turn-bullets-1",
        source_prompt_preview="what I think I’m missing about you right now",
        source_turn_recency_rank=0,
    )
    bullet_selection = core.resolve_reply_choice_selection(
        bullet_runtime,
        "detail on third point you may be missing",
        session_key="agent:main:test-reply-choice",
    )
    bullet_selected = bullet_selection.get("selectedOptions") if isinstance(bullet_selection.get("selectedOptions"), list) else []
    expect([int(item.get("optionNumber") or 0) for item in bullet_selected] == [3], "bullet-based answer frames should activate continuity for third point followups", failures)

    runtime["replyChoiceSelection"] = selection
    facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(runtime, consult_class_override="self_identity")
    expect(core.coerce_text(facet_resolution.get("facet")) == "identity_doctrine", "reply-choice follow-up should inherit the source self facet", failures)

    answer_surface = core.resolve_controller_owned_self_answer_surface(runtime, consult_class_override="self_identity")
    expect(core.coerce_text(answer_surface.get("surfaceClass")) == "current_self_identity", "reply-choice follow-up should inherit the source self answer surface", failures)

    original_reply_choice_judge = core.run_reply_choice_target_judge
    try:
        core.run_reply_choice_target_judge = lambda workspace, parse_input: (
            core.normalize_reply_choice_target_resolution(
                {
                    "available": True,
                    "resolutionClass": "preserve_source_surface",
                    "targetLabel": "identity scales",
                    "targetSummary": "identity scales",
                    "confidence": 0.88,
                    "rationaleShort": "Descriptive identity-scale choices should preserve the source self surface.",
                    "judgedAt": core.now_iso(),
                }
            ),
            "",
            0,
            False,
        )
        with tempfile.TemporaryDirectory(prefix="me-anna-reply-choice-judge-") as tmp:
            resolved_selection, target_resolution = core.resolve_reply_choice_target_semantics(
                pathlib.Path(tmp),
                runtime,
                selection,
                "2 and 3 please",
            )
        resolved_target = resolved_selection.get("selectedTarget") if isinstance(resolved_selection.get("selectedTarget"), dict) else {}
        expect(core.coerce_text(target_resolution.get("resolutionClass")) == "preserve_source_surface", "descriptive identity-scale choices should preserve source-surface continuity", failures)
        expect(not core.coerce_text(resolved_target.get("targetId")), "descriptive identity-scale choices should not synthesize a proposal target", failures)
    finally:
        core.run_reply_choice_target_judge = original_reply_choice_judge

    lines = core.render_reply_choice_selection_context_lines(runtime)
    joined = "\n".join(lines)
    expect("Selected reply choice 2: self-model complexity" in joined, "context lines should expose selected option 2", failures)
    expect("Selected reply choice 3: agency/autonomy" in joined, "context lines should expose selected option 3", failures)

    scrubbed_same_runtime = core.scrub_reply_choice_runtime_state(
        {
            "replyChoiceAnchor": reply_choice_anchor(),
            "replyChoiceSelection": selection,
        },
        session_key="agent:main:test-reply-choice",
    )
    expect(bool(((scrubbed_same_runtime.get("replyChoiceAnchor") or {}) if isinstance(scrubbed_same_runtime.get("replyChoiceAnchor"), dict) else {}).get("available")), "same-session scrub should preserve the reply-choice anchor", failures)
    expect(bool(((scrubbed_same_runtime.get("replyChoiceSelection") or {}) if isinstance(scrubbed_same_runtime.get("replyChoiceSelection"), dict) else {}).get("active")), "same-session scrub should preserve the reply-choice selection", failures)

    scrubbed_other_runtime = core.scrub_reply_choice_runtime_state(
        {
            "replyChoiceAnchor": reply_choice_anchor(),
            "replyChoiceSelection": selection,
        },
        session_key="agent:main:other-session",
    )
    expect(not bool(((scrubbed_other_runtime.get("replyChoiceAnchor") or {}) if isinstance(scrubbed_other_runtime.get("replyChoiceAnchor"), dict) else {}).get("available")), "cross-session scrub should clear the reply-choice anchor", failures)
    expect(not bool(((scrubbed_other_runtime.get("replyChoiceSelection") or {}) if isinstance(scrubbed_other_runtime.get("replyChoiceSelection"), dict) else {}).get("active")), "cross-session scrub should clear the reply-choice selection", failures)

    globally_scrubbed_runtime = core.scrub_reply_choice_runtime_state(
        {
            "replyChoiceAnchor": reply_choice_anchor(),
            "replyChoiceSelection": selection,
        },
        clear_globally=True,
    )
    expect(not bool(((globally_scrubbed_runtime.get("replyChoiceAnchor") or {}) if isinstance(globally_scrubbed_runtime.get("replyChoiceAnchor"), dict) else {}).get("available")), "global scrub should clear the reply-choice anchor", failures)
    expect(not bool(((globally_scrubbed_runtime.get("replyChoiceSelection") or {}) if isinstance(globally_scrubbed_runtime.get("replyChoiceSelection"), dict) else {}).get("active")), "global scrub should clear the reply-choice selection", failures)

    with tempfile.TemporaryDirectory(prefix="me-anna-reply-choice-") as tmp:
        workspace = pathlib.Path(tmp)
        conn = core.connect_db(workspace)
        try:
            plan_a = {
                "turnId": "turn-scale-1",
                "sessionKey": "agent:main:test-reply-choice",
                "agentId": "main",
                "turnMode": "interactive_execute",
                "authorityClass": "safe_prepare",
                "verificationState": "verified",
                "promptHash": "hash-a",
                "promptPreview": "how conscious do you consider yourself to be?",
                "planSummary": "how conscious do you consider yourself to be?",
                "nextAction": "answer the user directly",
                "recoveryMode": False,
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "originRef": "",
                "createdAt": core.now_iso(),
                "updatedAt": core.now_iso(),
            }
            core.upsert_turn_plan(conn, plan_a)
            core.write_json_file(
                workspace / core.turn_state_bundle_rel("turn-scale-1"),
                {
                    "turnId": "turn-scale-1",
                    "sessionKey": "agent:main:test-reply-choice",
                    "replyChoiceAnchor": reply_choice_anchor(),
                    "selfTurnFacet": "identity_doctrine",
                    "selfAnswerSurfaceClass": "current_self_identity",
                    "selfAnswerSurfaceId": "me_anna_identity_current",
                    "selfAnswerSurfaceSummary": "ME-ANNA identity is active.",
                },
            )
            persisted_bundle = core.persist_turn_end_reply_choice_surface(
                workspace,
                "turn-scale-1",
                core.read_turn_state_bundle(workspace, "turn-scale-1"),
                reply_choice_anchor(),
            )
            persisted_anchor = persisted_bundle.get("replyChoiceAnchor") if isinstance(persisted_bundle.get("replyChoiceAnchor"), dict) else {}
            expect(bool(persisted_anchor.get("available")), "turn-end reply-choice persistence should write the anchor into the turn-state bundle", failures)
            restored = core.restore_previous_self_turn_surface_from_session(
                conn,
                workspace,
                {},
                session_key="agent:main:test-reply-choice",
                current_turn_id="turn-followup-2",
            )
            restored_anchor = restored.get("replyChoiceAnchor") if isinstance(restored.get("replyChoiceAnchor"), dict) else {}
            expect(bool(restored_anchor.get("available")), "session restore should recover the previous reply-choice anchor", failures)
            expect(core.coerce_text(restored.get("selfTurnFacet")) == "identity_doctrine", "session restore should recover the prior self facet", failures)

            cross_session_restored = core.restore_previous_self_turn_surface_from_session(
                conn,
                workspace,
                {
                    "replyChoiceAnchor": reply_choice_anchor(),
                    "replyChoiceSelection": selection,
                },
                session_key="agent:main:other-session",
                current_turn_id="turn-followup-3",
            )
            cross_session_anchor = cross_session_restored.get("replyChoiceAnchor") if isinstance(cross_session_restored.get("replyChoiceAnchor"), dict) else {}
            cross_session_selection = cross_session_restored.get("replyChoiceSelection") if isinstance(cross_session_restored.get("replyChoiceSelection"), dict) else {}
            expect(not bool(cross_session_anchor.get("available")), "session restore should not carry a reply-choice anchor across sessions", failures)
            expect(not bool(cross_session_selection.get("active")), "session restore should not carry a reply-choice selection across sessions", failures)
        finally:
            conn.close()

    if failures:
        raise SystemExit("FAIL reply_choice_continuity_selftest\n- " + "\n- ".join(failures))
    print("PASS reply_choice_continuity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
