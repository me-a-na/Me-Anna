#!/usr/bin/env python3
"""Send controller-owned ME-ANNA operator messages through the configured Telegram channel."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import me_anna_internal_notice_ledger
import me_anna_visible_transcript_ledger


DB_REL = pathlib.Path("brain") / "_state" / "brain.db"
OPENCLAW_CONFIG_PATH = pathlib.Path.home() / ".openclaw-fastlane" / "openclaw.json"
SQLITE_CONNECT_TIMEOUT_SECONDS = 90
SQLITE_BUSY_TIMEOUT_MS = 90000
SQLITE_WRITE_RETRIES = 6
SQLITE_WRITE_RETRY_SLEEP_SECONDS = 1.0


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default
    return data


def connect_db(workspace: pathlib.Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(workspace / DB_REL), timeout=SQLITE_CONNECT_TIMEOUT_SECONDS)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute(f"PRAGMA busy_timeout = {SQLITE_BUSY_TIMEOUT_MS};")
    return conn


def execute_write_with_retry(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...]) -> None:
    last_error: Exception | None = None
    for attempt in range(SQLITE_WRITE_RETRIES):
        try:
            conn.execute(sql, params)
            return
        except sqlite3.OperationalError as exc:
            last_error = exc
            if "locked" not in str(exc).lower() or attempt >= SQLITE_WRITE_RETRIES - 1:
                raise
            time.sleep(SQLITE_WRITE_RETRY_SLEEP_SECONDS)
    if last_error:
        raise last_error


def commit_with_retry(conn: sqlite3.Connection) -> None:
    last_error: Exception | None = None
    for attempt in range(SQLITE_WRITE_RETRIES):
        try:
            conn.commit()
            return
        except sqlite3.OperationalError as exc:
            last_error = exc
            if "locked" not in str(exc).lower() or attempt >= SQLITE_WRITE_RETRIES - 1:
                raise
            time.sleep(SQLITE_WRITE_RETRY_SLEEP_SECONDS)
    if last_error:
        raise last_error


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send one queued ME-ANNA operator alert or finalized operator message")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--alert-id", default="")
    parser.add_argument("--message-id", default="")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def load_alert(conn: sqlite3.Connection, alert_id: str) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT alert_id, session_key, source_mode, severity, title, message, packet_id, scratch_path, channel, dedupe_key, status, created_at, sent_at
        FROM operator_alerts
        WHERE alert_id = ?;
        """,
        (alert_id,),
    ).fetchone()


def load_message(conn: sqlite3.Connection, message_id: str) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT message_id, session_key, source_mode, severity, title, message, packet_id, scratch_path, channel, dedupe_key, status, created_at, sent_at, origin_class, visibility_class, origin_ref, context_json
        FROM operator_messages
        WHERE message_id = ?;
        """,
        (message_id,),
    ).fetchone()


def load_telegram_target() -> tuple[str, str, str]:
    cfg = read_json(OPENCLAW_CONFIG_PATH, {})
    telegram_cfg = cfg.get("channels", {}).get("telegram", {}) if isinstance(cfg, dict) else {}
    plugin_cfg = cfg.get("plugins", {}).get("entries", {}).get("brain-autorecall", {}).get("config", {}) if isinstance(cfg, dict) else {}
    enabled = bool(telegram_cfg.get("enabled"))
    token = coerce_text(telegram_cfg.get("botToken"))
    chat_id = coerce_text(plugin_cfg.get("telegramMirrorTo"))
    if not enabled:
        raise RuntimeError("telegram channel is disabled in openclaw.json")
    if not token:
        raise RuntimeError("telegram bot token missing in openclaw.json")
    if not chat_id:
        raise RuntimeError("telegramMirrorTo missing in brain-autorecall plugin config")
    return token, chat_id, str(OPENCLAW_CONFIG_PATH)


def send_telegram_message(token: str, chat_id: str, message: str) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode(
        {
            "chat_id": chat_id,
            "text": message,
            "disable_web_page_preview": "true",
        }
    ).encode("utf-8")
    request = urllib.request.Request(url, data=payload, method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read().decode("utf-8", errors="replace")
    parsed = json.loads(raw)
    if not isinstance(parsed, dict) or not bool(parsed.get("ok")):
        raise RuntimeError(normalize_preview(parsed, 240) or "telegram send failed")
    return parsed


def visible_turn_id_from_message_context(context: Any) -> str:
    payload = context if isinstance(context, dict) else {}
    realization = payload.get("deferredTaskRealization") if isinstance(payload.get("deferredTaskRealization"), dict) else {}
    return (
        coerce_text(payload.get("generatedTurnId"))
        or coerce_text(realization.get("turnId"))
        or coerce_text(realization.get("mainCtlTurnId"))
        or coerce_text(payload.get("sourceTurnId"))
    )


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    alert_id = coerce_text(args.alert_id)
    message_id = coerce_text(args.message_id)
    if not alert_id and not message_id:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "reason": "either --alert-id or --message-id is required",
                    "evidencePaths": [],
                },
                ensure_ascii=True,
            )
        )
        return 1
    record_kind = "message" if message_id else "alert"
    record = load_message(conn, message_id) if message_id else load_alert(conn, alert_id)
    record_id = message_id or alert_id
    if not record:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "reason": f"unknown {record_kind}_id: {record_id}",
                    "alertId": alert_id,
                    "messageId": message_id,
                    "evidencePaths": [],
                },
                ensure_ascii=True,
            )
        )
        return 1
    channel = coerce_text(record["channel"]) or "telegram"
    if channel != "telegram":
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "reason": f"unsupported alert channel: {channel}",
                    "alertId": alert_id,
                    "messageId": message_id,
                    "channel": channel,
                    "evidencePaths": [str(OPENCLAW_CONFIG_PATH)],
                },
                ensure_ascii=True,
            )
        )
        return 1
    if record_kind == "alert" and coerce_text(record["status"]) == "suppressed":
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "reason": "alert is suppressed by dedupe policy",
                    "alertId": str(record["alert_id"]),
                    "messageId": "",
                    "deliveryStatus": "suppressed",
                    "channel": channel,
                    "messagePreview": normalize_preview(record["message"], 240),
                    "evidencePaths": [],
                },
                ensure_ascii=True,
            )
        )
        return 0
    if record_kind == "message":
        try:
            context_payload = json.loads(str(record["context_json"] or "{}"))
        except Exception:
            context_payload = {}
        block_reason = me_anna_internal_notice_ledger.delivery_block_reason(
            visibility_class=record["visibility_class"],
            origin_class=record["origin_class"],
            source_mode=record["source_mode"],
            title=record["title"],
            message=record["message"],
            context=context_payload if isinstance(context_payload, dict) else {},
        )
        if block_reason:
            now = now_iso()
            execute_write_with_retry(
                conn,
                "UPDATE operator_messages SET status = 'suppressed', sent_at = ? WHERE message_id = ?;",
                (now, message_id),
            )
            commit_with_retry(conn)
            me_anna_internal_notice_ledger.record_blocked_delivery(
                workspace,
                message_id=message_id,
                reason=block_reason,
                title=coerce_text(record["title"]),
                message=coerce_text(record["message"]),
                session_key=coerce_text(record["session_key"]),
                source_mode=coerce_text(record["source_mode"]),
            )
            print(
                json.dumps(
                    {
                        "status": "PASS",
                        "reason": block_reason,
                        "alertId": "",
                        "messageId": message_id,
                        "deliveryStatus": "suppressed",
                        "channel": channel,
                        "sentAt": now,
                        "messagePreview": normalize_preview(record["message"], 240),
                        "evidencePaths": [str(me_anna_internal_notice_ledger.INTERNAL_NOTICE_STATE_REL)],
                    },
                    ensure_ascii=True,
                )
            )
            return 0
    if coerce_text(record["status"]) == "sent" and not args.dry_run:
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "reason": f"{record_kind} already sent",
                    "alertId": alert_id,
                    "messageId": message_id,
                    "deliveryStatus": "already_sent",
                    "channel": channel,
                    "sentAt": coerce_text(record["sent_at"]),
                    "messagePreview": normalize_preview(record["message"], 240),
                    "evidencePaths": [],
                },
                ensure_ascii=True,
            )
        )
        return 0
    try:
        token, chat_id, config_path = load_telegram_target()
    except Exception as err:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "reason": str(err),
                    "alertId": alert_id,
                    "messageId": message_id,
                    "channel": channel,
                    "messagePreview": normalize_preview(record["message"], 240),
                    "evidencePaths": [str(OPENCLAW_CONFIG_PATH)],
                },
                ensure_ascii=True,
            )
        )
        return 1
    if args.dry_run:
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "reason": "dry-run only",
                    "alertId": alert_id,
                    "messageId": message_id,
                    "deliveryStatus": "dry_run",
                    "channel": channel,
                    "chatId": chat_id,
                    "messagePreview": normalize_preview(record["message"], 240),
                    "evidencePaths": [config_path],
                },
                ensure_ascii=True,
            )
        )
        return 0
    try:
        response = send_telegram_message(token, chat_id, coerce_text(record["message"]))
    except Exception as err:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "reason": f"telegram send failed: {err}",
                    "alertId": alert_id,
                    "messageId": message_id,
                    "deliveryStatus": "failed",
                    "channel": channel,
                    "chatId": chat_id,
                    "messagePreview": normalize_preview(record["message"], 240),
                    "evidencePaths": [config_path],
                },
                ensure_ascii=True,
            )
        )
        return 1
    sent_at = now_iso()
    response_result = response.get("result") if isinstance(response.get("result"), dict) else {}
    telegram_delivery_message_id = coerce_text(response_result.get("message_id"))
    visible_turn_id = ""
    if message_id:
        try:
            context_payload = json.loads(str(record["context_json"] or "{}"))
        except Exception:
            context_payload = {}
        if not isinstance(context_payload, dict):
            context_payload = {}
        context_payload["telegramDelivery"] = {
            "status": "sent",
            "telegramMessageId": telegram_delivery_message_id,
            "deliveryMessageId": telegram_delivery_message_id,
            "sentAt": sent_at,
            "deliveryReceiptAt": sent_at,
            "channel": channel,
        }
        visible_turn_id = visible_turn_id_from_message_context(context_payload)
        if visible_turn_id:
            context_payload["visibleTranscriptTurnId"] = visible_turn_id
        execute_write_with_retry(
            conn,
            "UPDATE operator_messages SET status = 'sent', sent_at = ?, context_json = ? WHERE message_id = ?;",
            (sent_at, json.dumps(context_payload, ensure_ascii=True), message_id),
        )
        me_anna_visible_transcript_ledger.record_me_anna_frame(
            workspace,
            turn_id=visible_turn_id,
            session_key=coerce_text(record["session_key"]),
            text=coerce_text(record["message"]),
            channel=channel,
            message_id=message_id,
            delivery_message_id=telegram_delivery_message_id,
            source_message_id=message_id,
            source_lane=coerce_text(record["source_mode"]) or "main",
            source_role="main_visible",
            delivery_receipt_at=sent_at,
            created_at=sent_at,
        )
    else:
        execute_write_with_retry(
            conn,
            "UPDATE operator_alerts SET status = 'sent', sent_at = ? WHERE alert_id = ?;",
            (sent_at, alert_id),
        )
    commit_with_retry(conn)
    print(
        json.dumps(
            {
                "status": "PASS",
                "reason": f"telegram {record_kind} sent",
                "alertId": alert_id,
                "messageId": message_id,
                "deliveryStatus": "sent",
                "channel": channel,
                "chatId": chat_id,
                "sentAt": sent_at,
                "turnId": visible_turn_id,
                "messagePreview": normalize_preview(record["message"], 240),
                "telegramMessageId": telegram_delivery_message_id,
                "deliveryMessageId": telegram_delivery_message_id,
                "deliveryReceiptAt": sent_at,
                "evidencePaths": [config_path],
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
