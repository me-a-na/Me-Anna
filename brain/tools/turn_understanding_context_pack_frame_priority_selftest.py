#!/usr/bin/env python3
"""Focused selftest for turn-understanding context-pack frame precedence."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="tu-context-pack-frame-priority-") as tmp_dir_raw:
        workspace = pathlib.Path(tmp_dir_raw)
        runtime = core.ensure_runtime_defaults(
            {
                "assistantAnswerFrames": [
                    {
                        "frameId": "stale-answer-object",
                        "frameScope": "live_immediate",
                        "frameKind": "answer_object",
                        "sourceTurnId": "turn-stale",
                        "sourcePromptPreview": "older prompt",
                        "sourceSpeaker": "assistant",
                        "frameOrder": 2,
                        "sourceTurnRecencyRank": 0,
                        "items": [
                            {
                                "itemId": "stale-answer-object:item:1",
                                "ordinal": 1,
                                "itemKind": "answer_object",
                                "label": "Older object",
                                "text": "Older object",
                            }
                        ],
                        "summary": "Answer object frame: Older object",
                    }
                ]
            }
        )
        recent_turn_window = [
            {
                "turnId": "turn-fresh",
                "promptPreview": "what is your purpose? At the end of your answer, give exactly three numbered next-step options: 1. restate that more simply 2. explain what you think you may be missing about me right now 3. rewrite it in plain English",
                "assistantText": "Purpose.\n\n1. restate that more simply\n2. explain what you think you may be missing about me right now\n3. rewrite it in plain English",
                "assistantAnswerFrames": [
                    {
                        "frameId": "fresh-numbered",
                        "frameScope": "live_immediate",
                        "frameKind": "enumerated_items",
                        "sourceTurnId": "turn-fresh",
                        "sourcePromptPreview": "what is your purpose? At the end of your answer, give exactly three numbered next-step options: 1. restate that more simply 2. explain what you think you may be missing about me right now 3. rewrite it in plain English",
                        "sourceSpeaker": "assistant",
                        "frameOrder": 1,
                        "sourceTurnRecencyRank": 0,
                        "items": [
                            {"itemId": "fresh-numbered:item:1", "ordinal": 1, "itemKind": "numbered", "label": "restate that more simply", "text": "restate that more simply"},
                            {"itemId": "fresh-numbered:item:2", "ordinal": 2, "itemKind": "numbered", "label": "explain what you think you may be missing about me right now", "text": "explain what you think you may be missing about me right now"},
                            {"itemId": "fresh-numbered:item:3", "ordinal": 3, "itemKind": "numbered", "label": "rewrite it in plain English", "text": "rewrite it in plain English"},
                        ],
                        "summary": "Enumerated answer frame: restate / explain / rewrite",
                    },
                    {
                        "frameId": "fresh-answer-object",
                        "frameScope": "live_immediate",
                        "frameKind": "answer_object",
                        "sourceTurnId": "turn-fresh",
                        "sourcePromptPreview": "what is your purpose? At the end of your answer, give exactly three numbered next-step options: 1. restate that more simply 2. explain what you think you may be missing about me right now 3. rewrite it in plain English",
                        "sourceSpeaker": "assistant",
                        "frameOrder": 2,
                        "sourceTurnRecencyRank": 0,
                        "items": [
                            {"itemId": "fresh-answer-object:item:1", "ordinal": 1, "itemKind": "answer_object", "label": "Speaking and reflective lanes", "text": "Main / Backvoice"},
                        ],
                        "summary": "Answer object frame: Speaking and reflective lanes",
                    },
                ],
                "speaker": "assistant",
                "turnRecencyRank": 0,
            }
        ]
        context_pack = core.build_turn_understanding_context_pack(
            workspace,
            "wtf did you just answer to?",
            runtime,
            session_key="agent:main:test",
            turn_id="turn-audit",
            source_channel="telegram",
            recent_turn_window=recent_turn_window,
        )
        frames = core.normalize_assistant_answer_frames(context_pack.get("assistantAnswerFrames"))
        expect(bool(frames), "context pack should carry assistant answer frames", failures)
        expect(core.coerce_text((frames[0] if frames else {}).get("frameId")) == "fresh-numbered", "context pack should prefer recent-turn-window frames over stale runtime frames", failures)
        if failures:
            raise SystemExit("FAIL turn_understanding_context_pack_frame_priority_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_context_pack_frame_priority_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
