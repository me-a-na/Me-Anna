#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_notify
import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-message-provenance-"))
    try:
        require(
            me_anna_notify.visible_turn_id_from_message_context(
                {
                    "generatedTurnId": "turn-generated",
                    "deferredTaskRealization": {"turnId": "turn-realized"},
                    "sourceTurnId": "turn-source",
                },
            )
            == "turn-generated",
            "generated due turn id should own queued delivery provenance",
            failures,
        )
        require(
            me_anna_notify.visible_turn_id_from_message_context(
                {
                    "deferredTaskRealization": {"turnId": "turn-realized"},
                    "sourceTurnId": "turn-source",
                },
            )
            == "turn-realized",
            "deferred realization turn id should be the fallback visible turn id",
            failures,
        )
        require(
            me_anna_notify.visible_turn_id_from_message_context({"sourceTurnId": "turn-source"}) == "turn-source",
            "source turn id should be the final non-empty queued delivery fallback",
            failures,
        )
        frame = ledger.record_me_anna_frame(
            workspace,
            turn_id=me_anna_notify.visible_turn_id_from_message_context(
                {
                    "generatedTurnId": "turn-generated",
                    "deferredTaskRealization": {"turnId": "turn-realized"},
                    "sourceTurnId": "turn-source",
                },
            ),
            session_key="agent:main:telegram:direct:selftest",
            text="I feel present and okay with you right now.",
            channel="telegram",
            message_id="operator-message-selftest",
            delivery_message_id="9001",
            source_message_id="operator-message-selftest",
            source_lane="operator_reciprocity",
        )
        require(frame.get("turnId") == "turn-generated", f"visible ledger frame must carry generated due turn id: {frame}", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL operator_message_delivery_provenance_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_message_delivery_provenance_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
