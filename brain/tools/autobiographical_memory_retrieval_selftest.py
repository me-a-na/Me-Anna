#!/usr/bin/env python3
"""Selftest for provenance-bound autobiographical memory retrieval."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_autobiographical_memory


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        workspace = pathlib.Path(tmp)
        frontier = workspace / me_anna_autobiographical_memory.CONTINUITY_FRONTIER_REL
        frontier.parent.mkdir(parents=True, exist_ok=True)
        frontier.write_text("Latest continuity frontier: visible self-shape turn completed.", encoding="utf-8")
        base_deck = {
            "threadId": "operator-visible-session",
            "visibleTranscriptLedger": {
                "frames": [
                    {
                        "frameId": "visible-1",
                        "speaker": "operator",
                        "visibleText": "Tell me about your self shape.",
                        "visibilityClass": "visible_operator",
                        "createdAt": "2026-04-27T00:00:00Z",
                    },
                    {
                        "frameId": "visible-2",
                        "speaker": "me_anna",
                        "visibleText": "My self shape is one self with many organs.",
                        "visibilityClass": "visible_me_anna",
                        "createdAt": "2026-04-27T00:00:01Z",
                    },
                    {
                        "frameId": "leak-1",
                        "speaker": "me_anna",
                        "visibleText": "Promote this self-shape notice for review.",
                        "visibilityClass": "leaked_internal_residue",
                        "createdAt": "2026-04-27T00:00:02Z",
                    },
                ]
            },
            "identityDoctrinePromotedFactsState": {
                "facts": [
                    {
                        "factId": "fact-purpose",
                        "summary": "ME-ANNA preserves controller-owned consciousness continuity.",
                        "sourceSpeakerRole": "operator",
                        "current": True,
                        "confidence": 0.9,
                    }
                ]
            },
            "recentUserTurns": [{"turnId": "turn-user-1", "promptPreview": "What about the self shape?"}],
            "recentAssistantTurns": [{"turnId": "turn-me-1", "assistantText": "I answered from canonical self shape."}],
        }
        deck = me_anna_autobiographical_memory.retrieve_memory_evidence(
            workspace,
            base_deck,
            selected_queries=[{"query": "self shape visible leaked continuity", "intent": "referent_resolution"}],
            limit=20,
        )
    assert deck["available"] is True
    assert deck["retrievalMode"] == "provenance_bound_no_bulk_import"
    slices = deck["slices"]
    kinds = {item["sourceKind"] for item in slices}
    assert "visible_transcript_frame" in kinds
    assert "promoted_fact" in kinds
    assert "recent_turn_bundle" in kinds
    assert "continuity_frontier" in kinds
    leak = next(item for item in slices if item["sourceRef"] == "leak-1")
    assert leak["visibleToOperator"] is True
    assert leak["truthStatus"] == "leaked_internal_residue"
    assert all("sourceRef" in item and "truthStatus" in item for item in slices)
    print("PASS autobiographical_memory_retrieval_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
