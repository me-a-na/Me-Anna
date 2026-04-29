#!/usr/bin/env python3
from __future__ import annotations

import argparse
import pathlib
import shutil
import sqlite3
import tempfile

import me_anna_notify
import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def create_message_db(workspace: pathlib.Path, message_id: str) -> None:
    db_path = workspace / me_anna_notify.DB_REL
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            """
            CREATE TABLE operator_messages (
              message_id TEXT PRIMARY KEY,
              session_key TEXT NOT NULL,
              source_mode TEXT NOT NULL DEFAULT '',
              severity TEXT NOT NULL DEFAULT 'important',
              title TEXT NOT NULL DEFAULT '',
              message TEXT NOT NULL DEFAULT '',
              packet_id TEXT NOT NULL DEFAULT '',
              scratch_path TEXT NOT NULL DEFAULT '',
              channel TEXT NOT NULL DEFAULT 'telegram',
              dedupe_key TEXT NOT NULL DEFAULT '',
              status TEXT NOT NULL DEFAULT 'pending',
              created_at TEXT NOT NULL,
              sent_at TEXT NOT NULL DEFAULT '',
              origin_class TEXT NOT NULL DEFAULT 'main',
              visibility_class TEXT NOT NULL DEFAULT 'operator_visible',
              origin_ref TEXT NOT NULL DEFAULT '',
              context_json TEXT NOT NULL DEFAULT '{}'
            );
            """
        )
        conn.execute(
            """
            INSERT INTO operator_messages (
              message_id, session_key, source_mode, title, message, channel,
              status, created_at, origin_class, visibility_class, context_json
            ) VALUES (?, ?, ?, ?, ?, 'telegram', 'pending', '2026-04-27T00:00:00Z', 'main', 'operator_visible', '{}');
            """,
            (
                message_id,
                "agent:main:telegram:direct:test-delivery",
                "main_visible",
                "ME-ANNA answer",
                "Telegram delivery receipt test answer",
            ),
        )
        conn.commit()
    finally:
        conn.close()


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="telegram-delivery-receipt-"))
    original_parse_args = me_anna_notify.parse_args
    original_load_target = me_anna_notify.load_telegram_target
    original_send = me_anna_notify.send_telegram_message
    try:
        message_id = "internal-controller-message-1"
        create_message_db(workspace, message_id)
        me_anna_notify.parse_args = lambda: argparse.Namespace(
            workspace=str(workspace),
            alert_id="",
            message_id=message_id,
            dry_run=False,
        )
        me_anna_notify.load_telegram_target = lambda: ("fake-token", "fake-chat", "fake-config")
        me_anna_notify.send_telegram_message = lambda token, chat_id, message: {
            "ok": True,
            "result": {"message_id": 424242},
        }
        code = me_anna_notify.main()
        require(code == 0, f"notify main should pass, got {code}", failures)
        frames = ledger.read_jsonl(workspace / ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
        answers = [item for item in frames if item.get("speaker") == "me_anna"]
        require(len(answers) == 1, f"expected one ME-ANNA visible answer frame, got {len(answers)}", failures)
        answer = answers[0] if answers else {}
        require(answer.get("channel") == "telegram", "answer frame must preserve telegram channel", failures)
        require(answer.get("messageId") == "424242", "messageId must be Telegram delivery receipt id", failures)
        require(answer.get("deliveryMessageId") == "424242", "deliveryMessageId must be persisted", failures)
        require(answer.get("sourceMessageId") == message_id, "internal source message id must be preserved separately", failures)
        require(answer.get("sourceRole") == "main_visible", "answer source role must remain main_visible", failures)

        late_turn_id = "turn-with-late-openclaw-delivery-receipt"
        late_text = "Late OpenClaw delivery receipt answer"
        ledger.record_me_anna_frame(
            workspace,
            turn_id=late_turn_id,
            session_key="agent:main:main",
            text=late_text,
            channel="other",
            message_id="internal-turn-end-source-id",
        )
        attach = ledger.attach_me_anna_delivery_receipt(
            workspace,
            turn_id=late_turn_id,
            session_key="agent:main:main",
            text=late_text,
            delivery_message_id="777888",
            channel="telegram",
            delivered_at="2026-04-29T00:00:00Z",
        )
        require(attach.get("status") == "PASS", f"late attach should pass, got {attach}", failures)
        late_frame = attach.get("frame") if isinstance(attach.get("frame"), dict) else {}
        require(late_frame.get("channel") == "telegram", "late attach must normalize channel to telegram", failures)
        require(late_frame.get("messageId") == "777888", "late attach messageId must be delivery id", failures)
        require(late_frame.get("deliveryMessageId") == "777888", "late attach deliveryMessageId must be persisted", failures)
        require(
            late_frame.get("sourceMessageId") == "internal-turn-end-source-id",
            "late attach must preserve prior internal message id as sourceMessageId",
            failures,
        )
        require(late_frame.get("deliveryReceiptAt") == "2026-04-29T00:00:00Z", "late attach must persist receipt timestamp", failures)
        created_turn_id = "turn-with-created-openclaw-delivery-receipt"
        created = ledger.attach_me_anna_delivery_receipt(
            workspace,
            turn_id=created_turn_id,
            session_key="agent:main:main",
            text="Created receipt answer",
            delivery_message_id="777999",
            channel="telegram",
            delivered_at="2026-04-29T00:00:02Z",
        )
        created_frame = created.get("frame") if isinstance(created.get("frame"), dict) else {}
        require(created.get("status") == "PASS", f"fallback creation should pass, got {created}", failures)
        require(created_frame.get("deliveryReceiptAt") == "2026-04-29T00:00:02Z", "created frame must persist receipt timestamp", failures)
    finally:
        me_anna_notify.parse_args = original_parse_args
        me_anna_notify.load_telegram_target = original_load_target
        me_anna_notify.send_telegram_message = original_send
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL telegram_delivery_receipt_persistence_selftest\n- " + "\n- ".join(failures))
    print("PASS telegram_delivery_receipt_persistence_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
