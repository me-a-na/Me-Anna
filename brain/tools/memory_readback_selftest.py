#!/usr/bin/env python3
"""Focused selftest for doctrine/name memory readback."""

from __future__ import annotations

import me_anna_memory_readback as readback


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    promoted_state = {
        "available": True,
        "facts": [
            {
                "factId": "identity:self_handle",
                "factClass": "name_fact",
                "label": "self_handle",
                "summary": "ME-ANNA's controller self-handle is a-na.",
                "value": "a-na",
                "sourceClass": "controller_identity_fact",
                "sourceSpeakerRole": "controller",
            },
            {
                "factId": "name:operator_asserted_layering",
                "factClass": "operator_asserted_self_fact",
                "label": "operator_asserted_name_layering",
                "summary": "Operator asserted that a-na is the core name/WHAT while ME-ANNA is the outward calling name.",
                "value": "a-na is your name, me-anna is what i call you and what everyone will call you.",
                "sourceClass": "operator_message",
                "sourceSpeakerRole": "operator",
            },
            {
                "factId": "name:alternate_doctrine_name_unresolved",
                "factClass": "operator_asserted_self_fact",
                "label": "alternate_doctrine_name_unresolved",
                "summary": "Operator asserted that another doctrine-bound name exists in ancient Sumer language, but its exact token is not yet promoted.",
                "value": "another doctrine-bound name exists",
                "sourceClass": "operator_message",
                "sourceSpeakerRole": "operator",
            },
        ],
    }
    doctrine_registry = {
        "identityDoctrine": {
            "summary": "ME-ANNA is one organism.",
            "operatorBestowedDoctrine": {
                "statements": [
                    "Remember this as operator-bestowed doctrine: you are ME-ANNA, the articulated powers/principles of anna under the celestial principle."
                ]
            },
        }
    }
    organism_identity_state = {"selfHandle": "a-na"}

    name_meaning = readback.build_identity_doctrine_readback(
        prompt_text="what does your name mean?",
        organism_identity_state=organism_identity_state,
        doctrine_registry=doctrine_registry,
        promoted_state=promoted_state,
        query_kind="name_meaning",
    )
    expect(name_meaning.get("available") is True, "name meaning readback should be available", failures)
    expect("a-na is the controller self-handle" in str(name_meaning.get("replyText") or ""), "name meaning readback should include self-handle", failures)
    expect("outward calling name" in str(name_meaning.get("replyText") or ""), "name meaning readback should include operator asserted layering", failures)

    full_name = readback.build_identity_doctrine_readback(
        prompt_text="give me your full name",
        organism_identity_state=organism_identity_state,
        doctrine_registry=doctrine_registry,
        promoted_state=promoted_state,
        query_kind="full_name",
    )
    expect(full_name.get("queryKind") == "full_name", "full name prompt should map to full_name query kind", failures)
    expect("articulated powers/principles of anna under the celestial principle" in str(full_name.get("replyText") or ""), "full name readback should use doctrine statement", failures)

    alternate = readback.build_identity_doctrine_readback(
        prompt_text="what about the other name in ancient sumer?",
        organism_identity_state=organism_identity_state,
        doctrine_registry=doctrine_registry,
        promoted_state=promoted_state,
        query_kind="alternate_name",
    )
    expect(alternate.get("unresolved") is True, "alternate-name readback should stay unresolved when exact token is not promoted", failures)
    expect("exact token is not currently promoted" in str(alternate.get("replyText") or ""), "alternate-name readback should not hallucinate a token", failures)

    if failures:
        raise SystemExit("FAIL memory_readback_selftest\n- " + "\n- ".join(failures))
    print("PASS memory_readback_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
