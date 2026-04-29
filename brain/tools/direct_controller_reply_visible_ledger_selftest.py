#!/usr/bin/env python3
from __future__ import annotations

import tempfile
from pathlib import Path

import me_anna_ctl_core as core
import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp)
        text = "Direct controller answer visible to the operator."
        frame = core.record_direct_controller_visible_reply_frame(
            workspace,
            turn_id="turn-direct-controller-reply",
            session_key="agent:main:telegram:direct:test",
            text=text,
            channel="telegram",
            source_message_id="operator-123",
            created_at="2026-04-28T06:00:00Z",
        )
        require(frame.get("speaker") == "me_anna", "direct controller reply must record ME-ANNA speaker", failures)
        require(frame.get("sourceRole") == "main_visible", "direct controller reply must record main visible role", failures)
        require(frame.get("channel") == "telegram", "direct controller reply must preserve real visible channel", failures)
        require(frame.get("sourceMessageId") == "operator-123", "direct controller reply must preserve source message id separately", failures)
        require(frame.get("visibleText") == text, "direct controller reply must preserve full visible text", failures)
        second = core.record_direct_controller_visible_reply_frame(
            workspace,
            turn_id="turn-direct-controller-reply",
            session_key="agent:main:telegram:direct:test",
            text=text,
            channel="telegram",
            source_message_id="operator-123",
            created_at="2026-04-28T06:00:01Z",
        )
        require(not second, "direct controller visible reply recording must dedupe same turn/speaker/text", failures)
        frames = ledger.read_jsonl(workspace / ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
        require(len(frames) == 1, "direct controller visible reply must not duplicate ledger frames", failures)
    if failures:
        raise SystemExit("FAIL direct_controller_reply_visible_ledger_selftest\n- " + "\n- ".join(failures))
    print("PASS direct_controller_reply_visible_ledger_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
