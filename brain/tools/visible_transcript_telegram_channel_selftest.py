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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="visible-ledger-telegram-"))
    try:
        session_key = "agent:main:telegram:direct:test-session"
        operator = ledger.record_operator_frame(
            workspace,
            turn_id="turn-telegram-1",
            session_key=session_key,
            text="telegram operator prompt",
            channel="operator_visible",
            message_id="op-telegram-1",
        )
        answer = ledger.record_me_anna_frame(
            workspace,
            turn_id="turn-telegram-1",
            session_key=session_key,
            text="telegram ME-ANNA answer",
            channel="operator",
            message_id="internal-message-1",
            delivery_message_id="telegram-delivery-42",
            source_message_id="internal-message-1",
            source_lane="main",
            source_role="main_visible",
        )
        internal = ledger.record_me_anna_frame(
            workspace,
            turn_id="turn-telegram-2",
            session_key=session_key,
            text="Promote this self_shape learning notice for bounded controller review.",
            channel="operator",
            source_lane="11d",
            source_role="internal_residue",
        )
        deck = ledger.visible_transcript_deck(workspace, session_key=session_key, limit=8)
        coverage = ledger.visible_transcript_coverage_report(workspace)
        frames = deck.get("frames") if isinstance(deck.get("frames"), list) else []
        require(operator.get("channel") == "telegram", "operator frame must resolve to Telegram channel from session", failures)
        require(answer.get("channel") == "telegram", "ME-ANNA frame must not use originClass/operator as channel", failures)
        require(answer.get("messageId") == "telegram-delivery-42", "ME-ANNA frame messageId must use Telegram delivery receipt when available", failures)
        require(answer.get("deliveryMessageId") == "telegram-delivery-42", "ME-ANNA frame must preserve deliveryMessageId", failures)
        require(answer.get("sourceMessageId") == "internal-message-1", "ME-ANNA frame must preserve internal sourceMessageId separately", failures)
        require(answer.get("sourceRole") == "main_visible", "ME-ANNA answer source role must remain main_visible", failures)
        require(internal.get("visibilityClass") == "leaked_internal_residue", "internal residue must not become a normal visible answer", failures)
        require(all(item.get("channel") == "telegram" for item in frames), "session deck frames must all preserve Telegram channel", failures)
        require(coverage.get("telegramOperatorFrameCount") == 1, "coverage must count one Telegram operator frame", failures)
        require(coverage.get("telegramMeAnnaFrameCount") == 2, "coverage must count Telegram ME-ANNA frames, including leak-labeled residue", failures)
        require(coverage.get("telegramMeAnnaDeliveryReceiptCount") >= 1, "coverage must count Telegram ME-ANNA delivery receipts", failures)
        require(coverage.get("telegramMismatchedChannelCount") == 0, "coverage must report no mismatched Telegram-session channels", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL visible_transcript_telegram_channel_selftest\n- " + "\n- ".join(failures))
    print("PASS visible_transcript_telegram_channel_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
