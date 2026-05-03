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
        delayed_one = ledger.record_me_anna_frame(
            workspace,
            turn_id="",
            session_key="session-1",
            text="I am following through on the check-in you asked me to send.",
            channel="telegram",
            message_id="operator-message-1",
            delivery_message_id="7001",
            source_message_id="operator-message-1",
            source_lane="operator_reciprocity",
        )
        delayed_two = ledger.record_me_anna_frame(
            workspace,
            turn_id="",
            session_key="session-1",
            text="I am following through on the check-in you asked me to send.",
            channel="telegram",
            message_id="operator-message-2",
            delivery_message_id="7002",
            source_message_id="operator-message-2",
            source_lane="operator_reciprocity",
        )
        retracted = ledger.record_visible_frame(
            workspace,
            {
                "turnId": "turn-retracted",
                "sessionKey": "session-1",
                "speaker": "me_anna",
                "text": "Wrong proof artifact answer.",
                "channel": "telegram",
                "messageId": "me-retracted",
                "truthStatus": "proof_artifact_retracted",
                "provenanceClass": "failed_live_proof_artifact",
                "retractionReason": "Focused proof rejected this answer as source-contaminated.",
            },
        )
        deck = ledger.visible_transcript_deck(workspace, session_key="session-1", limit=8)
        frames = deck.get("frames") if isinstance(deck.get("frames"), list) else []
        anchor = deck.get("deicticAnchor") if isinstance(deck.get("deicticAnchor"), dict) else {}
        require(operator.get("visibilityClass") == "visible_operator", "operator frame must be visible_operator", failures)
        require(answer.get("visibilityClass") == "visible_me_anna", "normal answer must be visible_me_anna", failures)
        require(leaked.get("visibilityClass") == "leaked_internal_residue", "internal residue leak must be labeled", failures)
        require(delayed_one.get("deliveryMessageId") == "7001", "first delayed frame should retain its delivery receipt", failures)
        require(delayed_two.get("deliveryMessageId") == "7002", "second delayed frame should not dedupe against the first receipt", failures)
        require(delayed_one.get("frameId") != delayed_two.get("frameId"), "same delayed text with different receipts must be separate frames", failures)
        require(retracted.get("truthStatus") == "proof_artifact_retracted", "retracted frame must retain truth status", failures)
        require(deck.get("frameCount") == 6, "deck should expose all six session frames", failures)
        require(deck.get("leakedInternalResidueCount") == 1, "deck should count leaked internal residue", failures)
        require(any(item.get("frameId") == operator.get("frameId") for item in frames), "operator frame must be in deck", failures)
        require(anchor.get("previousMeAnnaFrameId") == delayed_two.get("frameId"), "deictic anchor should identify latest ME-ANNA frame", failures)
        require(retracted.get("frameId") in anchor.get("retractedFrameIds", []), "retracted frame must be visible as retracted, not a live anchor", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL visible_transcript_ledger_selftest\n- " + "\n- ".join(failures))
    print("PASS visible_transcript_ledger_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
