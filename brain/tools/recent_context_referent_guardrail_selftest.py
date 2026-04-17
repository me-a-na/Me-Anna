#!/usr/bin/env python3
"""Focused selftest for recent-context immediate-list guardrails."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-recent-context-guardrail-")
    try:
        workspace = pathlib.Path(tmp)
        recent_turn_window = [
            {
                "turnId": "turn-latest",
                "speaker": "assistant",
                "promptPreview": "transcript explanation",
                "assistantText": "\n".join(
                    [
                        "Old answer carried this numbered frame:",
                        "1. Constitution",
                        "2. Presentation",
                        "3. Binding identity",
                        "4. Ordered plurality within one self",
                        "",
                        "If you want, I can also:",
                        "1. break down exactly how the second answer depends on the first",
                        "2. tell you whether that answer was faithful to your wording or added extra interpretation",
                        "3. rewrite the whole thing in plain English without the metaphysical inflation",
                    ]
                ),
                "ordinaryTurnConsultClass": "meaning_reflection",
                "ordinaryTurnConsultTarget": "controller_truth",
                "selfTurnFacet": "none",
                "selfAnswerSurfaceClass": "none",
                "updatedAt": core.now_iso(),
            }
        ]
        anchors = core.extract_recent_context_candidate_anchors_v2(recent_turn_window)
        ordinal_three = [item for item in anchors if isinstance(item, dict) and int(item.get("ordinal") or 0) == 3]
        latest_group = sorted(ordinal_three, key=lambda item: (max(0, int(item.get("sourceTurnRecencyRank") or 999)), -max(0, int(item.get("anchorGroupIndex") or 0)), -max(0, int(item.get("anchorLineIndex") or 0))))[0]
        expect(len(ordinal_three) >= 2, "v2 anchor extraction should preserve competing point-3 anchors from different list blocks in the same turn", failures)

        wrong_resolution = core.normalize_recent_context_referent_resolution(
            {
                "available": True,
                "chosenReferent": {
                    "referentClass": "assistant_list_item",
                    "referentId": "turn-latest:number:group:1:item:3",
                    "referentLabel": "Binding identity",
                    "sourceTurnId": "turn-latest",
                    "matchedText": "point 3",
                    "confidence": 0.82,
                },
                "candidateReferents": [],
                "confidence": 0.82,
                "ambiguityFlag": False,
                "rationaleShort": "Model picked the older in-turn list block.",
            }
        )
        guarded = core.apply_recent_context_referent_resolution_guardrail(
            "yes, do point 3 for me",
            wrong_resolution,
            anchors,
        )
        chosen = guarded.get("chosenReferent") if isinstance(guarded.get("chosenReferent"), dict) else {}
        expect(core.coerce_text(chosen.get("referentId")) == core.coerce_text(latest_group.get("anchorId")), "guardrail should prefer the latest matching list block from the immediately previous assistant turn", failures)
        expect(not bool(guarded.get("ambiguityFlag")), "guardrail should keep this case non-ambiguous", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL recent_context_referent_guardrail_selftest\n- " + "\n- ".join(failures))
    print("PASS recent_context_referent_guardrail_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
