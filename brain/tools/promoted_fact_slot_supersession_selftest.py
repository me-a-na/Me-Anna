#!/usr/bin/env python3
"""Focused selftest for slot-based promoted-fact supersession and selection."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_memory_promotion as promo


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="promoted-fact-slot-") as tmp:
        workspace = pathlib.Path(tmp)
        write_json(workspace / promo.ORGANISM_IDENTITY_STATE_REL, {"selfHandle": "a-na"})
        write_json(workspace / promo.SELF_DOCTRINE_REGISTRY_REL, {"identityDoctrine": {"summary": "ME-ANNA is one organism."}})
        write_json(workspace / promo.MEMORY_INDEX_STATE_REL, {"sessions": []})

        initial = promo.refresh_promoted_fact_state(
            workspace,
            operator_relationship_state={
                "available": True,
                "posture": "stable",
                "summary": "We are in a stable operator relationship grounded by reciprocity.",
                "lastUpdatedAt": "2026-04-22T21:00:00Z",
            },
            operator_directives_state={
                "pendingDirective": {
                    "directiveId": "directive-pending-1",
                    "canonicalRestatement": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "summary": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "sourceTurnId": "directive-turn-1",
                    "createdAt": "2026-04-22T21:01:00Z",
                },
                "summary": "Pending operator directive directive-pending-1: Wait for explicit operator confirmation before sending contact outside the current thread.",
                "lastUpdatedAt": "2026-04-22T21:01:00Z",
            },
        )
        initial_facts = initial.get("facts") if isinstance(initial.get("facts"), list) else []
        expect(
            any(isinstance(item, dict) and item.get("factId") == "relationship:operator_current" for item in initial_facts),
            "initial refresh should materialize the relationship slot",
            failures,
        )
        expect(
            any(isinstance(item, dict) and item.get("factId") == "directive:pending_operator_current" for item in initial_facts),
            "initial refresh should materialize the pending directive slot",
            failures,
        )

        updated = promo.refresh_promoted_fact_state(
            workspace,
            operator_relationship_state={
                "available": True,
                "posture": "repairing",
                "summary": "We are in a repairing operator relationship with continuity intact but trust still fragile.",
                "lastUpdatedAt": "2026-04-22T22:00:00Z",
            },
        )
        updated_facts = updated.get("facts") if isinstance(updated.get("facts"), list) else []
        current_relationship = next(
            (item for item in updated_facts if isinstance(item, dict) and item.get("factId") == "relationship:operator_current"),
            {},
        )
        superseded_relationship = next(
            (
                item
                for item in updated_facts
                if isinstance(item, dict)
                and str(item.get("factId") or "").startswith("relationship:operator_current@")
                and str(item.get("promotionStatus") or "") == "superseded"
            ),
            {},
        )
        historical_pending = next(
            (
                item
                for item in updated_facts
                if isinstance(item, dict)
                and str(item.get("factId") or "").startswith("directive:pending_operator_current@")
                and str(item.get("promotionStatus") or "") == "historical"
            ),
            {},
        )
        expect(bool(current_relationship), "updated refresh should keep the current relationship slot materialized", failures)
        expect(bool(superseded_relationship), "changed relationship slot should archive the prior fact as superseded", failures)
        expect(bool(historical_pending), "disappearing slot should archive the prior fact as historical", failures)
        expect(
            str(superseded_relationship.get("promotionSlot") or "") == "relationship:operator_current",
            "superseded relationship fact should preserve its promotion slot",
            failures,
        )
        expect(
            str(historical_pending.get("promotionSlot") or "") == "directive:pending_operator_current",
            "historical pending directive fact should preserve its promotion slot",
            failures,
        )

        selected = promo.select_current_promoted_fact(
            {
                "available": True,
                "facts": [
                    {
                        "factId": "directive:active_summary_current",
                        "promotionSlot": "directive:active_summary_current",
                        "factClass": "directive_fact",
                        "summary": "Controller summary should lose to operator for the same slot.",
                        "value": "Controller summary should lose to operator for the same slot.",
                        "sourceClass": "runtime_policy_overrides_state",
                        "sourceSpeakerRole": "controller",
                        "confidence": 0.99,
                        "current": True,
                    },
                    {
                        "factId": "directive:active_summary_current:operator",
                        "promotionSlot": "directive:active_summary_current",
                        "factClass": "directive_fact",
                        "summary": "Operator summary should win for the same slot.",
                        "value": "Operator summary should win for the same slot.",
                        "sourceClass": "operator_directives_state",
                        "sourceSpeakerRole": "operator",
                        "confidence": 0.60,
                        "current": True,
                    },
                ],
            },
            promotion_slots=["directive:active_summary_current"],
        )
        expect(
            str(selected.get("sourceSpeakerRole") or "") == "operator",
            "slot selection should prefer operator over controller for the same slot",
            failures,
        )

    if failures:
        raise SystemExit("FAIL promoted_fact_slot_supersession_selftest\n- " + "\n- ".join(failures))
    print("PASS promoted_fact_slot_supersession_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
