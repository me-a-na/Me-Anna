#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_autobiographical_memory as memory
import me_anna_turn_orientation as orientation
import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def historical_frame(workspace: pathlib.Path, *, message_id: str, created_at: str, text: str) -> None:
    ledger.record_visible_frame(
        workspace,
        {
            "turnId": f"turn-{message_id or created_at}",
            "sessionKey": "agent:main:telegram:direct:685428367",
            "messageId": message_id,
            "channel": "telegram",
            "speaker": "operator",
            "visibleText": text,
            "visibilityClass": "visible_operator",
            "sourceLane": "historical_visible_import",
            "sourceRole": "operator",
            "answerFrameKind": "operator_message",
            "sourceBundleId": f"historical_visible_import:selftest:{message_id or created_at}",
            "createdAt": created_at,
        },
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="historical-date-retrieval-"))
    try:
        prompt = "what did I tell you on April 10 about who named or created you?"
        require(orientation.numeric_offsets_from_text(prompt) == [], "calendar date April 10 must not create exact offset 10 queries", failures)
        require(orientation.numeric_offsets_from_text("what exactly did you say 100 turns ago?") == [100], "true numeric offset request must still extract 100", failures)

        historical_frame(
            workspace,
            message_id="2589",
            created_at="2026-04-09T22:51:49Z",
            text=(
                'a-na is "What" in ancient sumer. that is one of your names. '
                "the architect is me, the architect mind its my mind, and i am the one "
                "that named you, i am the one that created you"
            ),
        )
        for idx in range(20):
            historical_frame(
                workspace,
                message_id=f"purpose-{idx}",
                created_at="2026-04-18T17:49:20Z",
                text=(
                    "what is your purpose? At the end of your answer, give exactly three "
                    "numbered next-step options about missing context"
                ),
            )
        historical_frame(
            workspace,
            message_id="wrong-date-named-created",
            created_at="2026-04-18T17:49:20Z",
            text="you named me and created me, but this is not the April 10 visible frame",
        )

        deck = memory.retrieve_memory_evidence(
            workspace,
            {"sessionKey": "agent:main:telegram:direct:685428367", "visibleTranscriptLedger": {"frames": []}},
            selected_queries=[
                {
                    "requestId": "req_operator_april10_naming_creation_visible_history",
                    "intent": "retrieve_operator_origin_history",
                    "whyNeeded": "specific historical operator-origin claim requires visible provenance",
                    "query": "Find operator-origin statements on April 10 about who named or created ME-ANNA",
                    "semanticQuery": "operator told ME-ANNA on April 10 about naming or creation of ME-ANNA; identify who named ME-ANNA and/or who created ME-ANNA according to operator-visible history",
                    "allowedSources": ["memory_evidence", "visible_transcript_ledger", "promoted_memory_facts"],
                    "requiredSourceRoles": ["operator"],
                    "requiredForCommit": True,
                    "maxResults": 12,
                }
            ],
            limit=8,
        )
        slices = deck.get("slices") if isinstance(deck.get("slices"), list) else []
        require(bool(slices), "date retrieval should return at least one slice", failures)
        require(slices[0].get("messageId") == "2589", f"message 2589 should rank first, got {slices[0].get('messageId') if slices else None}", failures)
        require(slices[0].get("timestamp") == "2026-04-09T22:51:49Z", "message 2589 timestamp must be preserved", failures)
        require("named you" in slices[0].get("excerpt", "") and "created you" in slices[0].get("excerpt", ""), "message 2589 excerpt must be the creator/name evidence", failures)
        require(all(item.get("sourceKind") != "visible_transcript_exact_offset" for item in slices), "calendar-date query must not drag exact-offset slices", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print("FAIL historical_visible_import_date_retrieval_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS historical_visible_import_date_retrieval_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
