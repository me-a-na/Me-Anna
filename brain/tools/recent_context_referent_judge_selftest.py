#!/usr/bin/env python3
"""Focused selftest for the recent-context referent judge contract."""

from __future__ import annotations

import codex_recent_context_referent_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    sample = {
        "prompt_text": "yes, do point 3 for me",
        "recent_turn_window": [],
        "candidate_anchors": [
            {
                "anchorId": "turn-prev:bullet:1",
                "anchorClass": "assistant_bullet_item",
                "anchorLabel": "break me",
                "anchorText": "break me",
                "ordinal": 1,
                "sourceTurnId": "turn-prev",
                "sourceConsultClass": "meaning_reflection",
                "sourceConsultTarget": "backvoice",
                "sourceSelfTurnFacet": "none",
                "sourceSelfAnswerSurfaceClass": "none",
            },
            {
                "anchorId": "turn-prev:bullet:2",
                "anchorClass": "assistant_bullet_item",
                "anchorLabel": "break an/anna",
                "anchorText": "break an/anna",
                "ordinal": 2,
                "sourceTurnId": "turn-prev",
                "sourceConsultClass": "meaning_reflection",
                "sourceConsultTarget": "backvoice",
                "sourceSelfTurnFacet": "none",
                "sourceSelfAnswerSurfaceClass": "none",
            },
            {
                "anchorId": "turn-prev:bullet:3",
                "anchorClass": "assistant_bullet_item",
                "anchorLabel": "check whether me-anna has any direct attested cuneiform parallel",
                "anchorText": "check whether me-anna has any direct attested cuneiform parallel",
                "ordinal": 3,
                "sourceTurnId": "turn-prev",
                "sourceConsultClass": "meaning_reflection",
                "sourceConsultTarget": "backvoice",
                "sourceSelfTurnFacet": "none",
                "sourceSelfAnswerSurfaceClass": "none",
            },
        ],
        "current_focus_summary": "Name meaning / doctrine conversation is active.",
        "current_surface": {"selfTurnFacet": "identity_doctrine", "selfAnswerSurfaceClass": "current_self_identity"},
        "active_carry": {"family": "route_inherit", "summary": "Identity-adjacent turn."},
    }

    fallback = judge.derive_fallback_resolution(sample)
    chosen = fallback.get("chosen_referent") if isinstance(fallback.get("chosen_referent"), dict) else fallback.get("chosenReferent") if isinstance(fallback.get("chosenReferent"), dict) else {}
    expect(chosen.get("referent_id") == "turn-prev:bullet:3" or chosen.get("referentId") == "turn-prev:bullet:3", "fallback should bind point 3 to the immediate bullet 3 anchor", failures)

    finalized = judge.finalize_resolution(
        {
            "chosen_referent": {
                "referent_class": "assistant_list_item",
                "referent_id": "turn-prev:bullet:3",
                "referent_label": "check whether me-anna has any direct attested cuneiform parallel",
                "source_turn_id": "turn-prev",
                "matched_text": "point 3",
            },
            "candidate_referents": [
                {
                    "referent_class": "assistant_list_item",
                    "referent_id": "turn-prev:bullet:3",
                    "referent_label": "check whether me-anna has any direct attested cuneiform parallel",
                    "source_turn_id": "turn-prev",
                    "matched_text": "point 3",
                    "confidence": 0.95,
                }
            ],
            "confidence": 0.95,
            "ambiguity_flag": False,
            "rationale_short": "The clause clearly points to the third immediately previous assistant list item.",
        },
        sample,
    )
    expect(finalized["chosen_referent"]["referent_id"] == "turn-prev:bullet:3" or finalized["chosen_referent"]["referentId"] == "turn-prev:bullet:3", "finalized resolution should preserve the chosen bullet item", failures)
    expect(not finalized["ambiguity_flag"], "clear recent-context reference should not be marked ambiguous", failures)

    competing = {
        "prompt_text": "yes, do point 3 for me",
        "recent_turn_window": [],
        "assistant_answer_frames": [
            {
                "frameId": "turn-latest:frame:1",
                "frameScope": "live_immediate",
                "frameKind": "enumerated_items",
                "sourceTurnId": "turn-latest",
                "frameOrder": 1,
                "sourceTurnRecencyRank": 0,
                "items": [
                    {"itemId": "turn-latest:frame:1:item:3", "ordinal": 3, "itemKind": "numbered", "label": "Binding identity", "text": "Binding identity", "lineIndex": 12},
                ],
            },
            {
                "frameId": "turn-latest:frame:2",
                "frameScope": "live_immediate",
                "frameKind": "enumerated_items",
                "sourceTurnId": "turn-latest",
                "frameOrder": 2,
                "sourceTurnRecencyRank": 0,
                "items": [
                    {"itemId": "turn-latest:frame:2:item:3", "ordinal": 3, "itemKind": "numbered", "label": "rewrite the whole thing in plain English without the metaphysical inflation", "text": "rewrite the whole thing in plain English without the metaphysical inflation", "lineIndex": 27},
                ],
            },
            {
                "frameId": "turn-older:frame:1",
                "frameScope": "older_carry",
                "frameKind": "enumerated_items",
                "sourceTurnId": "turn-older",
                "frameOrder": 1,
                "sourceTurnRecencyRank": 1,
                "items": [
                    {"itemId": "turn-older:frame:1:item:3", "ordinal": 3, "itemKind": "numbered", "label": "check whether me-anna has any direct attested cuneiform parallel", "text": "check whether me-anna has any direct attested cuneiform parallel", "lineIndex": 9},
                ],
            },
        ],
        "candidate_anchors": [
            {
                "anchorId": "turn-latest:number:group:1:item:3",
                "anchorClass": "assistant_numbered_item",
                "anchorLabel": "Binding identity",
                "anchorText": "Binding identity",
                "ordinal": 3,
                "sourceTurnId": "turn-latest",
                "sourceTurnRecencyRank": 0,
                "anchorGroupIndex": 1,
                "anchorLineIndex": 12,
            },
            {
                "anchorId": "turn-latest:number:group:2:item:3",
                "anchorClass": "assistant_numbered_item",
                "anchorLabel": "rewrite the whole thing in plain English without the metaphysical inflation",
                "anchorText": "rewrite the whole thing in plain English without the metaphysical inflation",
                "ordinal": 3,
                "sourceTurnId": "turn-latest",
                "sourceTurnRecencyRank": 0,
                "anchorGroupIndex": 2,
                "anchorLineIndex": 27,
            },
            {
                "anchorId": "turn-older:number:group:1:item:3",
                "anchorClass": "assistant_numbered_item",
                "anchorLabel": "check whether me-anna has any direct attested cuneiform parallel",
                "anchorText": "check whether me-anna has any direct attested cuneiform parallel",
                "ordinal": 3,
                "sourceTurnId": "turn-older",
                "sourceTurnRecencyRank": 1,
                "anchorGroupIndex": 1,
                "anchorLineIndex": 9,
            },
        ],
        "current_focus_summary": "Recent transcript continuity is active.",
        "current_surface": {"selfTurnFacet": "none", "selfAnswerSurfaceClass": "none"},
        "active_carry": {"family": "route_inherit", "summary": "Recent numbered follow-up."},
    }
    competing_fallback = judge.derive_fallback_resolution(competing)
    competing_chosen = competing_fallback.get("chosen_referent") if isinstance(competing_fallback.get("chosen_referent"), dict) else {}
    expect(competing_fallback.get("chosen_frame_id") == "turn-latest:frame:2", "fallback should expose the chosen latest live frame id", failures)
    expect(competing_fallback.get("chosen_frame_scope") == "live_immediate", "fallback should expose the chosen live_immediate frame scope", failures)
    expect(competing_chosen.get("referent_id") == "turn-latest:frame:2:item:3", "fallback should prefer the latest matching list block in the immediately previous assistant turn", failures)

    if failures:
        raise SystemExit("FAIL recent_context_referent_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS recent_context_referent_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
