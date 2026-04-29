#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_turn_orientation as orientation
import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="visible-ledger-ordinal-"))
    try:
        ledger.record_operator_frame(workspace, turn_id="turn-1", session_key="session-ordinal", text="first operator message")
        first_answer = ledger.record_me_anna_frame(workspace, turn_id="turn-1", session_key="session-ordinal", text="first ME-ANNA answer")
        second_operator = ledger.record_operator_frame(workspace, turn_id="turn-2", session_key="session-ordinal", text="second operator message")
        second_answer = ledger.record_me_anna_frame(workspace, turn_id="turn-2", session_key="session-ordinal", text="second ME-ANNA answer")
        current_operator = ledger.record_operator_frame(workspace, turn_id="turn-3", session_key="session-ordinal", text="what did you mean two turns ago?")

        deck = ledger.visible_transcript_deck(workspace, session_key="session-ordinal", limit=12)
        anchor = deck.get("deicticAnchor") if isinstance(deck.get("deicticAnchor"), dict) else {}
        ordinal = deck.get("ordinalAnchors") if isinstance(deck.get("ordinalAnchors"), dict) else {}
        me_anna_offsets = ordinal.get("meAnnaFrameByOffset") if isinstance(ordinal.get("meAnnaFrameByOffset"), list) else []
        operator_offsets = ordinal.get("operatorFrameByOffset") if isinstance(ordinal.get("operatorFrameByOffset"), list) else []
        visible_offsets = ordinal.get("visibleFrameByOffset") if isinstance(ordinal.get("visibleFrameByOffset"), list) else []

        require(anchor.get("currentOperatorFrameId") == current_operator.get("frameId"), "current operator frame must anchor deictic center", failures)
        require(anchor.get("previousMeAnnaFrameId") == second_answer.get("frameId"), "previous ME-ANNA answer anchor must be latest answer", failures)
        require(anchor.get("secondPreviousMeAnnaFrameId") == first_answer.get("frameId"), "second previous ME-ANNA answer anchor must be exposed", failures)
        require(anchor.get("previousOperatorFrameId") == second_operator.get("frameId"), "previous operator message anchor must be latest prior operator message", failures)
        require(any(item.get("frameId") == first_answer.get("frameId") and item.get("offsetValue") == 2 for item in me_anna_offsets), "ME-ANNA ordinal offset 2 must be available", failures)
        require(any(item.get("frameId") == second_operator.get("frameId") and item.get("offsetValue") == 2 for item in operator_offsets), "operator ordinal offset 2 must be available", failures)
        require(any(item.get("frameId") == second_operator.get("frameId") and item.get("offsetValue") == 2 for item in visible_offsets), "visible frame offset 2 must be available", failures)

        frame = orientation.build_turn_orientation_frame(
            turn_id="turn-3",
            user_prompt="what did you mean two turns ago?",
            base_deck={"visibleTranscriptLedger": deck},
            evidence_plan={"semanticOwner": "main_ctl"},
        )
        refs = {
            item.get("expression"): item.get("anchorRef")
            for item in frame.get("deicticResolutions", [])
            if isinstance(item, dict)
        }
        require(refs.get("meAnnaAnswerOffset:2") == first_answer.get("frameId"), "orientation must carry ME-ANNA offset 2 anchor", failures)
        require(refs.get("visibleFrameOffset:2") == second_operator.get("frameId"), "orientation must carry visible offset 2 anchor", failures)
        query_keys = {
            (item.get("offsetKind"), item.get("targetOffset"), item.get("targetSpeaker"))
            for item in frame.get("selectedMemoryQueries", [])
            if isinstance(item, dict)
        }
        require(("conversation_turn", 2, "") in query_keys, "numeric prompt offset should create conversation-turn retrieval candidate", failures)
        require(("me_anna_answer", 2, "me_anna") in query_keys, "numeric prompt offset should create ME-ANNA answer retrieval candidate", failures)
        require(orientation.validate_turn_orientation_frame(frame, {"visibleTranscriptLedger": deck}).get("status") == "PASS", "ordinal orientation frame must validate", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL visible_transcript_ordinal_anchor_selftest\n- " + "\n- ".join(failures))
    print("PASS visible_transcript_ordinal_anchor_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
