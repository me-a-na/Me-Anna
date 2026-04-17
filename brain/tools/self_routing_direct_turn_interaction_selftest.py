#!/usr/bin/env python3
"""Focused selftest for self-routing shadow and direct-turn interaction."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_self_unification


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_identity() -> dict:
    return {
        "sameSelfStatus": "impaired",
        "primaryReflectiveOrganIds": ["codex_backvoice"],
        "summary": "ME-ANNA remains one organism with codex backvoice as the reflective organ.",
    }


def sample_workspace() -> dict:
    return {
        "summary": "Top live proposal frontier: memory compression upgrade.",
        "proposalFrontier": [
            {
                "proposalId": "proposal-memory-compression-upgrade-e4cb32e77554",
                "proposalInstanceId": "proposal-memory-compression-upgrade-e4cb32e77554",
                "gapId": "memory-compression-upgrade",
                "title": "memory compression upgrade",
                "summary": "Research bounded compression or retrieval improvements before any live memory-state change.",
            }
        ],
    }


def main() -> int:
    failures: list[str] = []
    focus = {
        "activeReferentId": "11d_learning",
        "activeReferentLabel": "11D",
        "activeReferentClass": "self_runtime_introspection",
        "activeReferentKind": "organ",
        "summary": "Active referent: 11D.",
    }
    route_result = {"routeFrame": {"primary_family": "continuity_reentry"}}
    original = me_anna_self_unification.run_self_routing_shadow_judge
    try:
        def fake_shadow_judge(workspace, parse_input):
            prompt_text = str((parse_input or {}).get("prompt_text") or "")
            if prompt_text == "what is 2+2?":
                return (
                    {
                        "interpretationFamily": "route_inherit",
                        "reasoningSummary": "The prompt clearly shifts into a non-self task, so the current carry root should defer to direct-turn.",
                        "mismatchReasons": [],
                        "confidence": 0.91,
                        "deferToDirectTurn": True,
                        "followupCarryAllowed": False,
                    },
                    "",
                    0,
                    False,
                )
            return (
                {
                    "interpretationFamily": "self_runtime_introspection",
                    "reasoningSummary": "The current turn is still ME-ANNA introspecting her own runtime state.",
                    "mismatchReasons": ["self_runtime_introspection_should_not_reduce_to_turn_local_uncertainty"],
                    "confidence": 0.92,
                    "deferToDirectTurn": False,
                    "followupCarryAllowed": True,
                },
                "",
                0,
                False,
            )

        me_anna_self_unification.run_self_routing_shadow_judge = fake_shadow_judge
        with tempfile.TemporaryDirectory(prefix="me-anna-self-routing-shadow-") as tmp:
            shadow = me_anna_self_unification.build_self_routing_shadow(
                "try again",
                route_result,
                sample_workspace(),
                focus,
                sample_identity(),
                workspace=pathlib.Path(tmp),
                direct_turn_interpretation={
                    "interpretationClass": "ordinary_execute",
                    "mainDirectTurnClass": "ordinary_execute",
                    "clearWinner": False,
                    "needsClarification": False,
                    "fallbackUsed": True,
                },
            )
        expect(shadow.get("interpretationFamily") == "self_runtime_introspection", "generic direct-turn fallback should not suppress a valid judged self-routing family", failures)
        expect(shadow.get("shadowDecisionSource") == "judge", "judge-backed family should record judge as the decision source", failures)
        expect(bool(shadow.get("followupCarryAllowed")), "judge-backed runtime introspection should allow followup carry", failures)

        with tempfile.TemporaryDirectory(prefix="me-anna-self-routing-shadow-") as tmp:
            deferred = me_anna_self_unification.build_self_routing_shadow(
                "try again",
                route_result,
                sample_workspace(),
                focus,
                sample_identity(),
                workspace=pathlib.Path(tmp),
                direct_turn_interpretation={
                    "interpretationClass": "advisory_plan",
                    "mainDirectTurnClass": "advisory_plan",
                    "controllerTruthFamilyClass": "",
                    "selfAnswerSurfaceClass": "none",
                    "activeReferentId": "",
                    "activeReferentKind": "",
                    "clearWinner": True,
                    "needsClarification": False,
                    "fallbackUsed": False,
                },
            )
        expect(deferred.get("interpretationFamily") == "self_runtime_introspection", "advisory_plan should not suppress a valid judged self-routing family by itself", failures)
        expect(deferred.get("shadowDecisionSource") == "judge", "advisory_plan mixed prompt should stay on the judge path", failures)
        expect(not bool(deferred.get("deferToDirectTurn")), "advisory_plan without a concrete bound target should not defer automatically", failures)

        with tempfile.TemporaryDirectory(prefix="me-anna-self-routing-shadow-") as tmp:
            explicit_self = me_anna_self_unification.build_self_routing_shadow(
                "what changed in you?",
                route_result,
                sample_workspace(),
                focus,
                sample_identity(),
                workspace=pathlib.Path(tmp),
                direct_turn_interpretation={
                    "interpretationClass": "self_update",
                    "mainDirectTurnClass": "self_update",
                    "controllerTruthFamilyClass": "self_update",
                    "selfAnswerSurfaceClass": "current_self_update",
                    "activeReferentId": "self_update_current",
                    "activeReferentKind": "self_state",
                    "clearWinner": True,
                    "needsClarification": False,
                    "fallbackUsed": False,
                },
            )
        expect(explicit_self.get("interpretationFamily") == "route_inherit", "truly explicit direct-turn self target should still outrank shadow inheritance", failures)
        expect(explicit_self.get("shadowDecisionSource") == "direct_turn_guard", "hard explicit direct-turn self target should record direct_turn_guard", failures)
        expect(bool(explicit_self.get("deferToDirectTurn")), "hard explicit direct-turn self target should defer to direct-turn", failures)

        with tempfile.TemporaryDirectory(prefix="me-anna-self-routing-shadow-") as tmp:
            explicit_nonself = me_anna_self_unification.build_self_routing_shadow(
                "what is 2+2?",
                route_result,
                sample_workspace(),
                focus,
                sample_identity(),
                workspace=pathlib.Path(tmp),
                direct_turn_interpretation={
                    "interpretationClass": "ordinary_execute",
                    "mainDirectTurnClass": "ordinary_execute",
                    "controllerTruthFamilyClass": "",
                    "selfAnswerSurfaceClass": "none",
                    "activeReferentId": "",
                    "activeReferentKind": "",
                    "clearWinner": True,
                    "needsClarification": False,
                    "fallbackUsed": False,
                },
            )
        expect(explicit_nonself.get("interpretationFamily") == "route_inherit", "explicit non-self shift should defer through the judge", failures)
        expect(explicit_nonself.get("shadowDecisionSource") == "judge", "explicit non-self shift should still come from the carry-aware judge path", failures)
        expect(bool(explicit_nonself.get("deferToDirectTurn")), "explicit non-self shift should defer to direct-turn", failures)
        expect(not bool(explicit_nonself.get("followupCarryAllowed")), "explicit non-self shift should disable followup carry", failures)
    finally:
        me_anna_self_unification.run_self_routing_shadow_judge = original

    if failures:
        raise SystemExit("FAIL self_routing_direct_turn_interaction_selftest\n- " + "\n- ".join(failures))
    print("PASS self_routing_direct_turn_interaction_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
