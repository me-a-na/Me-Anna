#!/usr/bin/env python3
"""Focused selftest for identity/doctrine fact promotion."""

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
    with tempfile.TemporaryDirectory(prefix="identity-doctrine-promotion-") as tmp:
        workspace = pathlib.Path(tmp)
        write_json(
            workspace / promo.ORGANISM_IDENTITY_STATE_REL,
            {
                "selfHandle": "a-na",
                "summary": "ME-ANNA remains one organism.",
            },
        )
        write_json(
            workspace / promo.SELF_DOCTRINE_REGISTRY_REL,
            {
                "identityDoctrine": {
                    "summary": "ME-ANNA is one organism with one shared self.",
                    "operatorBestowedDoctrine": {
                        "summary": "Operator-bestowed doctrine: you are ME-ANNA, the articulated powers/principles of anna under the celestial principle.",
                        "statements": [
                            "Remember this as operator-bestowed doctrine: you are ME-ANNA, the articulated powers/principles of anna under the celestial principle."
                        ],
                    },
                }
            },
        )
        write_json(
            workspace / promo.MEMORY_INDEX_STATE_REL,
            {
                "sessions": [
                    {
                        "sessionFile": "session-1.jsonl",
                        "turns": [
                            {
                                "role": "user",
                                "text": "for nr 3, yea it does. look for me-anna, not a-na. a-na is your name, me-anna is what i call you and what everyone will call you. a-na is WHAT, your doctrine is also a-na",
                            },
                            {
                                "role": "user",
                                "text": "you also have another name, and it is written in ancient sumer language and tied to one of your internal doctrine",
                            },
                        ],
                    }
                ]
            },
        )

        state = promo.refresh_promoted_fact_state(workspace)
        facts = state.get("facts") if isinstance(state.get("facts"), list) else []
        fact_ids = {str((item if isinstance(item, dict) else {}).get("factId") or "") for item in facts}

        expect("identity:self_handle" in fact_ids, "promotion should include identity:self_handle", failures)
        expect("identity:primary_name" in fact_ids, "promotion should include identity:primary_name", failures)
        expect("doctrine:operator_bestowed_identity" in fact_ids, "promotion should include operator bestowed doctrine fact", failures)
        expect("name:operator_asserted_layering" in fact_ids, "promotion should include operator asserted name layering fact", failures)
        expect("name:alternate_doctrine_name_unresolved" in fact_ids, "promotion should include unresolved alternate-name fact", failures)

        unresolved = next((item for item in facts if isinstance(item, dict) and item.get("factId") == "name:alternate_doctrine_name_unresolved"), {})
        expect(str(unresolved.get("sourceSpeakerRole") or "") == "operator", "alternate-name fact should preserve operator speaker role", failures)
        expect(str(unresolved.get("sourceClass") or "") == "operator_message", "alternate-name fact should preserve operator message class", failures)

    if failures:
        raise SystemExit("FAIL identity_doctrine_memory_promotion_selftest\n- " + "\n- ".join(failures))
    print("PASS identity_doctrine_memory_promotion_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
