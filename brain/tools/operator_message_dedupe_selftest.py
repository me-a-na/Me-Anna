"""Regression selftest for generic operator_message dedupe."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core


def main() -> int:
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-message-dedupe-"))
    (workspace / "brain" / "_state").mkdir(parents=True, exist_ok=True)
    conn = me_anna_ctl_core.connect_db(workspace)
    try:
        conn.execute("DELETE FROM operator_messages;")
        conn.commit()
        queue_item = {
            "queueId": "",
            "reflectionId": "",
            "sessionKey": "agent:main:test",
            "mode": "11d_notice",
            "title": "I noticed a recurring handling problem",
            "summary": "I noticed a recurring problem in how I handled one of your requests.",
            "packetId": "",
            "scratchPath": "",
            "detail": {},
            "originClass": "system",
            "visibilityClass": "internal_only",
            "originRef": "11d:test",
        }
        first = me_anna_ctl_core.create_operator_message(
            conn,
            workspace,
            queue_item,
            "important",
            "I noticed a recurring handling problem",
            "I noticed a recurring problem in how I handled one of your requests. I treated it like the wrong internal route instead of the cleaner action route.",
            "This matters because the same route mistake can keep distorting similar requests until the learning candidate is reviewed.",
            "I opened a bounded learning candidate for review so that route can be tightened without widening authority.",
            "telegram",
            "",
            "",
            [],
        )
        second = me_anna_ctl_core.create_operator_message(
            conn,
            workspace,
            queue_item,
            "important",
            "I noticed a recurring handling problem",
            "I noticed a recurring problem in how I handled one of your requests. I treated it like the wrong internal route instead of the cleaner action route.",
            "This matters because the same route mistake can keep distorting similar requests until the learning candidate is reviewed.",
            "I opened a bounded learning candidate for review so that route can be tightened without widening authority.",
            "telegram",
            "",
            "",
            [],
        )
        rows = conn.execute(
            """
            SELECT message_id, status
            FROM operator_messages
            WHERE dedupe_key = ?
            ORDER BY created_at ASC, rowid ASC;
            """
        , (str(first.get("dedupeKey") or ""),)).fetchall()
        if not first or not second:
            print("FAIL: operator message creation returned empty metadata")
            return 1
        if not bool(second.get("deduped")):
            print("FAIL: second generic operator message should dedupe")
            return 1
        if str(first.get("messageId") or "") != str(second.get("messageId") or ""):
            print("FAIL: deduped generic operator message should reuse the original message id")
            return 1
        if len(rows) != 1:
            print(f"FAIL: expected exactly one operator_messages row for the dedupe key after dedupe, got {len(rows)}")
            return 1
    finally:
        conn.close()
    print("PASS: operator_message_dedupe_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
