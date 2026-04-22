#!/usr/bin/env python3
"""Focused selftest for scoped assistant answer-frame continuity."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-answer-frame-scope-")
    try:
        workspace = pathlib.Path(tmp)
        recent_turn_window = [
            {
                "turnId": "turn-live",
                "speaker": "assistant",
                "promptPreview": "what I think I’m missing about you",
                "assistantText": "\n".join(
                    [
                        "What I think I’m missing about you right now:",
                        "",
                        "• What’s underneath the question.",
                        "• What happened just before this.",
                        "• What kind of answer you need.",
                        "• How direct I should be.",
                    ]
                ),
                "ordinaryTurnConsultClass": "meaning_reflection",
                "ordinaryTurnConsultTarget": "controller_truth",
                "selfTurnFacet": "none",
                "selfAnswerSurfaceClass": "none",
                "updatedAt": core.now_iso(),
                "turnRecencyRank": 0,
            },
            {
                "turnId": "turn-older",
                "speaker": "assistant",
                "promptPreview": "older numbered answer",
                "assistantText": "\n".join(
                    [
                        "1. First old thing",
                        "2. Second old thing",
                        "3. Third old thing",
                    ]
                ),
                "ordinaryTurnConsultClass": "meaning_reflection",
                "ordinaryTurnConsultTarget": "controller_truth",
                "selfTurnFacet": "none",
                "selfAnswerSurfaceClass": "none",
                "updatedAt": core.now_iso(),
                "turnRecencyRank": 1,
            },
        ]
        prompt_with_quote = "\n".join(
            [
                'well it had something in context already, the old answer of his "',
                "Me-Anna, [15.04.2026 22:17]",
                "If you want, I can also:",
                "1. break down exactly how the second answer depends on the first",
                "2. tell you whether that answer was faithful to your wording or added extra interpretation",
                "3. rewrite the whole thing in plain English without the metaphysical inflation",
                '"',
            ]
        )
        frames = core.build_scoped_assistant_answer_frames(prompt_with_quote, recent_turn_window)
        live_frames = [item for item in frames if isinstance(item, dict) and core.coerce_text(item.get("frameScope")) == "live_immediate"]
        quoted_frames = [item for item in frames if isinstance(item, dict) and core.coerce_text(item.get("frameScope")) == "quoted_embedded"]
        older_frames = [item for item in frames if isinstance(item, dict) and core.coerce_text(item.get("frameScope")) == "older_carry"]
        expect(bool(live_frames), "scoped frame builder should produce live_immediate frames", failures)
        expect(bool(quoted_frames), "scoped frame builder should produce quoted_embedded frames from transcript-like prompt content", failures)
        expect(bool(older_frames), "scoped frame builder should preserve older_carry frames", failures)

        live_anchor = core.reply_choice_anchor_from_answer_frames(
            frames,
            session_key="agent:main:test-answer-frame-scope",
            source_prompt_preview="what I think I’m missing about you",
        )
        options = live_anchor.get("options") if isinstance(live_anchor.get("options"), list) else []
        expect(bool(live_anchor.get("available")), "reply-choice anchor should derive from the latest live_immediate enumerated frame", failures)
        expect([int((item or {}).get("optionNumber") or 0) for item in options] == [1, 2, 3, 4], "derived reply-choice anchor should preserve bullet ordinals as enumerated options", failures)

        bullet_resolution = core.apply_recent_context_referent_resolution_guardrail(
            "detail on third point you may be missing",
            core.normalize_recent_context_referent_resolution({}),
            core.extract_recent_context_candidate_anchors_from_answer_frames(frames),
            frames,
        )
        bullet_chosen = bullet_resolution.get("chosenReferent") if isinstance(bullet_resolution.get("chosenReferent"), dict) else {}
        expect(core.coerce_text(bullet_resolution.get("chosenFrameScope")) == "live_immediate", "bullet continuity should prefer the live_immediate frame", failures)
        expect(core.coerce_text(bullet_chosen.get("referentLabel")) == "What kind of answer you need.", "bullet continuity should bind to the third point in the immediate previous bullet frame", failures)

        quoted_resolution = core.apply_recent_context_referent_resolution_guardrail(
            "detail on point 3 from that old answer",
            core.normalize_recent_context_referent_resolution({}),
            core.extract_recent_context_candidate_anchors_from_answer_frames(frames),
            frames,
        )
        quoted_chosen = quoted_resolution.get("chosenReferent") if isinstance(quoted_resolution.get("chosenReferent"), dict) else {}
        expect(core.coerce_text(quoted_resolution.get("chosenFrameScope")) == "quoted_embedded", "explicit old-answer rebind should allow quoted_embedded scope to win", failures)
        expect("plain english without the metaphysical inflation" in core.coerce_text(quoted_chosen.get("referentLabel")).lower(), "explicit old-answer rebind should bind to the quoted embedded frame's third item", failures)

        cold_resolution = core.apply_recent_context_referent_resolution_guardrail(
            "yes, do point 3 for me",
            core.normalize_recent_context_referent_resolution({}),
            [],
            [],
        )
        cold_chosen = cold_resolution.get("chosenReferent") if isinstance(cold_resolution.get("chosenReferent"), dict) else {}
        expect(not core.coerce_text(cold_chosen.get("referentId")), "cold point 3 prompt should stay unresolved without a frame", failures)

        answer_object_window = [
            {
                "turnId": "turn-answer-object",
                "speaker": "assistant",
                "promptPreview": "what is the approval boundary for that proposal",
                "assistantText": "",
                "answerObjectItems": [
                    {"label": "Speaking and reflective lanes", "detail": "Main Lane / Codex Backvoice / OpenClaw Backvoice"},
                    {"label": "Thinking and continuity organs", "detail": "Continuity Spine / Self Model / Awareness Router"},
                ],
                "ordinaryTurnConsultClass": "none",
                "ordinaryTurnConsultTarget": "none",
                "selfTurnFacet": "proposal_continuation",
                "selfAnswerSurfaceClass": "current_proposal_object",
                "answerObjectClass": "organ_overview",
                "updatedAt": core.now_iso(),
                "turnRecencyRank": 0,
            }
        ]
        generic_frames = core.build_scoped_assistant_answer_frames("what about that one", answer_object_window)
        generic_answer_object_frames = [
            item
            for item in generic_frames
            if isinstance(item, dict) and core.coerce_text(item.get("frameKind")) == "answer_object"
        ]
        expect(
            not generic_answer_object_frames,
            "generic recent-context followups should not inherit organ_overview answer-object frames",
            failures,
        )

        demonstrative_frames = core.build_scoped_assistant_answer_frames("what are these", answer_object_window)
        demonstrative_answer_object_frames = [
            item
            for item in demonstrative_frames
            if isinstance(item, dict) and core.coerce_text(item.get("frameKind")) == "answer_object"
        ]
        expect(
            bool(demonstrative_answer_object_frames),
            "explicit answer-object demonstratives should still see answer-object frames",
            failures,
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL assistant_answer_frame_scope_selftest\n- " + "\n- ".join(failures))
    print("PASS assistant_answer_frame_scope_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
