#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sqlite3
import tempfile

import me_anna_notify
import me_anna_ctl_core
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
    original_ctl_parse_json_stdin = me_anna_ctl_core.parse_json_stdin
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
        require(bool(answer.get("deliveryReceiptAt")), "deliveryReceiptAt must be persisted on notified visible frame", failures)
        require(answer.get("sourceMessageId") == message_id, "internal source message id must be preserved separately", failures)
        require(answer.get("sourceRole") == "main_visible", "answer source role must remain main_visible", failures)
        conn = sqlite3.connect(str(workspace / me_anna_notify.DB_REL))
        try:
            row = conn.execute("SELECT context_json FROM operator_messages WHERE message_id = ? LIMIT 1;", (message_id,)).fetchone()
        finally:
            conn.close()
        context = json.loads(str(row[0] or "{}")) if row else {}
        delivery = context.get("telegramDelivery") if isinstance(context, dict) and isinstance(context.get("telegramDelivery"), dict) else {}
        require(delivery.get("deliveryMessageId") == "424242", "operator_messages context must keep deliveryMessageId", failures)
        require(bool(delivery.get("deliveryReceiptAt")), "operator_messages context must keep deliveryReceiptAt", failures)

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
        mismatch = ledger.attach_me_anna_delivery_receipt(
            workspace,
            turn_id=late_turn_id,
            session_key="agent:main:main",
            text="Wrong visible text",
            delivery_message_id="777889",
            channel="telegram",
            delivered_at="2026-04-29T00:00:01Z",
            allow_create_if_missing=False,
        )
        require(mismatch.get("status") == "FAIL", f"mismatch attach should fail, got {mismatch}", failures)
        require(
            mismatch.get("reason") == "delivery_receipt_text_mismatch",
            "mismatch attach must report delivery_receipt_text_mismatch",
            failures,
        )
        frames_after_mismatch = [
            item
            for item in ledger.read_jsonl(workspace / ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
            if item.get("turnId") == late_turn_id and item.get("speaker") == "me_anna"
        ]
        require(len(frames_after_mismatch) == 1, "mismatch attach must not create a second same-turn ME-ANNA frame", failures)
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

        command_turn_id = "turn-state-command-openclaw-delivery-receipt"
        ledger.record_me_anna_frame(
            workspace,
            turn_id=command_turn_id,
            session_key="agent:main:main",
            text="Command receipt answer",
            channel="other",
            message_id="internal-command-source-id",
        )
        turn_state_path = workspace / me_anna_ctl_core.turn_state_bundle_rel(command_turn_id)
        turn_state_path.parent.mkdir(parents=True, exist_ok=True)
        turn_state_path.write_text(
            json.dumps(
                {
                    "turnId": command_turn_id,
                    "sessionKey": "agent:main:main",
                    "finalVisibleOutputSourceContract": {
                        "text": "Command receipt answer",
                        "immutableForTurnEnd": True,
                    },
                },
                ensure_ascii=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        me_anna_ctl_core.parse_json_stdin = lambda: {
            "turnId": command_turn_id,
            "sessionKey": "agent:main:main",
            "content": "Command receipt answer",
            "deliveryMessageId": "888000",
            "target": "fake-chat",
            "deliveredAt": "2026-04-29T00:00:03Z",
        }
        command_attach = me_anna_ctl_core.cmd_record_telegram_delivery_receipt(
            argparse.Namespace(workspace=str(workspace))
        )
        require(command_attach.get("status") == "PASS", f"controller command attach should pass, got {command_attach}", failures)
        command_bundle = json.loads(turn_state_path.read_text(encoding="utf-8"))
        require(command_bundle.get("deliveryMessageId") == "888000", "turn state must persist deliveryMessageId", failures)
        require(command_bundle.get("deliveryReceiptStatus") == "delivered", "turn state must persist delivered receipt status", failures)
        receipt = command_bundle.get("telegramDeliveryReceipt") if isinstance(command_bundle.get("telegramDeliveryReceipt"), dict) else {}
        require(receipt.get("messageId") == "888000", "turn state receipt must persist Telegram messageId", failures)
        command_frame = command_attach.get("frame") if isinstance(command_attach.get("frame"), dict) else {}
        require(
            command_frame.get("sourceMessageId") == "internal-command-source-id",
            "controller command attach must preserve sourceMessageId",
            failures,
        )
        duplicate_turn_end_frame = ledger.record_me_anna_frame(
            workspace,
            turn_id=command_turn_id,
            session_key="agent:main:main",
            text="Command receipt answer",
            channel="other",
            message_id="",
        )
        require(
            duplicate_turn_end_frame.get("deliveryMessageId") == "888000",
            "later blank turn-end frame must reuse the delivered frame instead of appending an unreceipted duplicate",
            failures,
        )
        command_frames_after_duplicate = [
            item
            for item in ledger.read_jsonl(workspace / ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
            if item.get("turnId") == command_turn_id and item.get("speaker") == "me_anna"
        ]
        require(
            len(command_frames_after_duplicate) == 1,
            f"receipt upsert must leave one same-turn ME-ANNA frame, got {len(command_frames_after_duplicate)}",
            failures,
        )
        command_deck = ledger.visible_transcript_deck(workspace, session_key="agent:main:main", limit=4)
        command_current = next(
            (
                item
                for item in command_deck.get("frames", [])
                if item.get("turnId") == command_turn_id and item.get("speaker") == "me_anna"
            ),
            {},
        )
        require(
            command_current.get("deliveryMessageId") == "888000",
            "visible transcript deck must surface the delivered frame after a later blank turn-end write",
            failures,
        )

        missing_turn_id = "turn-state-missing-openclaw-delivery-id"
        missing_turn_state_path = workspace / me_anna_ctl_core.turn_state_bundle_rel(missing_turn_id)
        missing_turn_state_path.parent.mkdir(parents=True, exist_ok=True)
        missing_turn_state_path.write_text(
            json.dumps({"turnId": missing_turn_id, "sessionKey": "agent:main:main"}, ensure_ascii=True, indent=2) + "\n",
            encoding="utf-8",
        )
        me_anna_ctl_core.parse_json_stdin = lambda: {
            "turnId": missing_turn_id,
            "sessionKey": "agent:main:main",
            "content": "Missing delivery id answer",
            "target": "fake-chat",
            "deliveredAt": "2026-04-29T00:00:04Z",
        }
        missing = me_anna_ctl_core.cmd_record_telegram_delivery_receipt(argparse.Namespace(workspace=str(workspace)))
        require(missing.get("status") == "WARN", f"missing delivery id should warn, got {missing}", failures)
        require(
            missing.get("deliveryReceiptStatus") == "missing_message_id",
            "missing delivery id must record missing_message_id status",
            failures,
        )
        missing_bundle = json.loads(missing_turn_state_path.read_text(encoding="utf-8"))
        require(
            missing_bundle.get("deliveryReceiptStatus") == "missing_message_id",
            "turn state must persist missing_message_id delivery status",
            failures,
        )
    finally:
        me_anna_notify.parse_args = original_parse_args
        me_anna_notify.load_telegram_target = original_load_target
        me_anna_notify.send_telegram_message = original_send
        me_anna_ctl_core.parse_json_stdin = original_ctl_parse_json_stdin
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL telegram_delivery_receipt_persistence_selftest\n- " + "\n- ".join(failures))
    print("PASS telegram_delivery_receipt_persistence_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
