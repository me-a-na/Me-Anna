#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="visible-ledger-"))
    try:
        operator = ledger.record_operator_frame(
            workspace,
            turn_id="turn-1",
            session_key="session-1",
            text="What about this?",
            channel="telegram",
            message_id="op-1",
        )
        answer = ledger.record_me_anna_frame(
            workspace,
            turn_id="turn-1",
            session_key="session-1",
            text="This is a visible answer.",
            channel="telegram",
            message_id="me-1",
        )
        leaked = ledger.record_me_anna_frame(
            workspace,
            turn_id="turn-2",
            session_key="session-1",
            text="Bounded review candidate should not have been visible.",
            channel="telegram",
            message_id="me-2",
            source_lane="11d",
            source_role="internal_residue",
        )
        deck = ledger.visible_transcript_deck(workspace, session_key="session-1", limit=8)
        frames = deck.get("frames") if isinstance(deck.get("frames"), list) else []
        anchor = deck.get("deicticAnchor") if isinstance(deck.get("deicticAnchor"), dict) else {}
        require(operator.get("visibilityClass") == "visible_operator", "operator frame must be visible_operator", failures)
        require(answer.get("visibilityClass") == "visible_me_anna", "normal answer must be visible_me_anna", failures)
        require(leaked.get("visibilityClass") == "leaked_internal_residue", "internal residue leak must be labeled", failures)
        require(deck.get("frameCount") == 3, "deck should expose all three session frames", failures)
        require(deck.get("leakedInternalResidueCount") == 1, "deck should count leaked internal residue", failures)
        require(any(item.get("frameId") == operator.get("frameId") for item in frames), "operator frame must be in deck", failures)
        require(anchor.get("previousMeAnnaFrameId") == leaked.get("frameId"), "deictic anchor should identify previous ME-ANNA frame", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL visible_transcript_ledger_selftest\n- " + "\n- ".join(failures))
    print("PASS visible_transcript_ledger_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
