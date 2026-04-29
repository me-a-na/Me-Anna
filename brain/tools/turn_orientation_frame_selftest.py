#!/usr/bin/env python3
"""Selftest for Main/CTL TurnOrientationFrame helpers."""

from __future__ import annotations

import me_anna_turn_orientation


def sample_base_deck() -> dict:
    return {
        "turnId": "turn-orientation-selftest",
        "inventoryId": "inv-selftest",
        "contextInventoryId": "ctx-selftest",
        "visibleTranscriptLedger": {
            "frames": [
                {
                    "frameId": "frame-op-1",
                    "speaker": "operator",
                    "visibleText": "What about the self shape?",
                    "visibilityClass": "visible_operator",
                    "createdAt": "2026-04-27T00:00:00Z",
                },
                {
                    "frameId": "frame-me-1",
                    "speaker": "me_anna",
                    "visibleText": "My self shape is one self with many organs.",
                    "visibilityClass": "visible_me_anna",
                    "createdAt": "2026-04-27T00:00:01Z",
                },
                {
                    "frameId": "frame-leak-1",
                    "speaker": "me_anna",
                    "visibleText": "Promote this as a bounded self-shape review candidate.",
                    "visibilityClass": "leaked_internal_residue",
                    "createdAt": "2026-04-27T00:00:02Z",
                },
            ],
            "deicticAnchor": {
                "previousOperatorFrameId": "frame-op-1",
                "previousMeAnnaFrameId": "frame-me-1",
                "previousVisibleFrameId": "frame-leak-1",
            },
        },
        "selfIntrospectionSelection": {
            "relevantOrgans": ["main"],
            "selectedGraphNodeIds": ["organ:11d_learning"],
        },
        "selfObjectGraph": {
            "graphId": "graph-selftest",
            "nodes": [{"nodeId": "organ:11d_learning", "nodeClass": "organ"}],
        },
    }


def main() -> int:
    base = sample_base_deck()
    evidence_plan = {
        "semanticOwner": "main_ctl",
        "initialUnderstanding": {"likelyFamilies": ["self_runtime_introspection"]},
        "evidenceRequests": [
            {
                "requestId": "visible-memory",
                "allowedSources": ["visible_transcript_ledger", "memory_evidence"],
                "query": "previous visible self-shape answer",
            }
        ],
    }
    frame = me_anna_turn_orientation.build_turn_orientation_frame(
        turn_id="turn-orientation-selftest",
        user_prompt="No. You said this. What about it",
        base_deck=base,
        evidence_plan=evidence_plan,
    )
    assert frame["semanticOwner"] == "main_ctl"
    assert frame["speaker"] == "operator"
    assert frame["addressee"] == "me_anna"
    assert "provenance_memory_retrieval" in frame["selectedTools"]
    assert any(item["anchorKind"] == "previous_me_anna_frame" and item["anchorRef"] == "frame-me-1" for item in frame["deicticResolutions"])
    validation = me_anna_turn_orientation.validate_turn_orientation_frame(frame, base)
    assert validation["status"] == "PASS", validation

    decision = {
        "semanticFamily": "same_self_followup",
        "candidateVisibleAnswer": "Controller truth supports same-self continuity; visible-memory comparison to three turns ago is not fully proven from this ledger.",
        "unresolvedRequiredEvidence": ["visible frame exactly three turns back"],
    }
    limitation_frame = me_anna_turn_orientation.build_turn_orientation_frame(
        turn_id="turn-orientation-selftest",
        user_prompt="Are you the same ME-ANNA as three turns ago?",
        base_deck=base,
        evidence_plan=evidence_plan,
        decision=decision,
        previous_orientation=frame,
    )
    assert limitation_frame["answerDisposition"] == "answer_with_limitation"
    assert me_anna_turn_orientation.validate_turn_orientation_frame(limitation_frame, base)["status"] == "PASS"

    timestamped_greeting = "[Wed 2026-04-29 02:05 GMT+3] hey me-anna, how are you?"
    assert me_anna_turn_orientation.strip_protocol_timestamp_prefix(timestamped_greeting) == "hey me-anna, how are you?"
    assert me_anna_turn_orientation.numeric_offsets_from_text(timestamped_greeting) == []
    greeting_frame = me_anna_turn_orientation.build_turn_orientation_frame(
        turn_id="turn-orientation-timestamped-greeting",
        user_prompt=timestamped_greeting,
        base_deck=base,
        evidence_plan={"semanticOwner": "main_ctl", "evidenceRequests": []},
    )
    assert greeting_frame["selectedMemoryQueries"] == []

    timestamped_exact_recall = "[Wed 2026-04-29 02:05 GMT+3] what exactly did you say 100 turns ago?"
    assert me_anna_turn_orientation.numeric_offsets_from_text(timestamped_exact_recall) == [100]
    exact_queries = me_anna_turn_orientation.numeric_offset_memory_queries_from_prompt(timestamped_exact_recall)
    assert any(query.get("targetOffset") == 100 and query.get("offsetKind") == "me_anna_answer" for query in exact_queries)
    assert all(query.get("targetOffset") != 2026 for query in exact_queries)
    print("PASS turn_orientation_frame_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
