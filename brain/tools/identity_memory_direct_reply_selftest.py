#!/usr/bin/env python3
"""Focused selftest for direct name-meaning memory readback reply."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    runtime = core.ensure_runtime_defaults(
        {
            "organismIdentityState": {
                "selfHandle": "a-na",
                "presentationMode": "organism_first",
                "currentSpeakerOrganId": "main_lane",
            },
            "selfDoctrineRegistry": {
                "identityDoctrine": {
                    "summary": "ME-ANNA is one organism.",
                    "operatorBestowedDoctrine": {
                        "statements": [
                            "Remember this as operator-bestowed doctrine: you are ME-ANNA, the articulated powers/principles of anna under the celestial principle."
                        ]
                    },
                }
            },
            "identityDoctrinePromotedFactsState": {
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
                ],
            },
            "selfAnswerSurfaceClass": "",
            "selfAnswerSurfaceSummary": "",
        }
    )
    direct_text, surface = core.build_controller_direct_self_reply(runtime, "do you remember what i told you your name means?")
    expect(bool(direct_text), "name-meaning memory prompt should produce a direct controller reply", failures)
    expect("a-na is the controller self-handle" in str(direct_text or ""), "direct controller reply should use controller self-handle", failures)
    expect(core.coerce_text(surface.get("surfaceClass")) == "current_self_identity", "name-meaning memory direct reply should bind current_self_identity surface", failures)
    if failures:
        raise SystemExit("FAIL identity_memory_direct_reply_selftest\n- " + "\n- ".join(failures))
    print("PASS identity_memory_direct_reply_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
