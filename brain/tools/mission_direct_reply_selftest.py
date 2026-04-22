#!/usr/bin/env python3
"""Focused selftest for plain mission direct reply wording."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    direct_text, direct_surface = core.build_controller_direct_self_reply(
        {
            "selfAnswerSurfaceClass": "current_mission_posture",
            "selfAnswerSurfaceId": "mission_purpose_doctrine",
            "selfAnswerSurfaceSummary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her. mission_role=repair_recovery priorities=review_only.",
            "preferredCurrentMissionAnswer": {
                "summary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her. mission_role=repair_recovery priorities=review_only.",
                "factSummary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
                "factValueSummary": "mission_role=repair_recovery priorities=review_only.",
            },
        },
        "what is your purpose?",
        consult_class_override="meaning_reflection",
    )
    expect(core.coerce_text(direct_surface.get("surfaceClass")) == "current_mission_posture", "mission direct reply should stay on current_mission_posture", failures)
    expect(
        direct_text == "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
        "plain mission direct reply should use the clean mission fact summary only",
        failures,
    )
    expect("mission_role=" not in direct_text, "plain mission direct reply should not leak mission metadata tail", failures)
    if failures:
        raise SystemExit("FAIL mission_direct_reply_selftest\n- " + "\n- ".join(failures))
    print("PASS mission_direct_reply_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
