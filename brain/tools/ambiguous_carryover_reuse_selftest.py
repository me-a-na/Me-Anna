#!/usr/bin/env python3
"""Focused selftest for ambiguous carryover reuse discipline."""

from __future__ import annotations

import me_anna_self_unification


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def proposal_workspace() -> dict:
    return {
        "summary": "Top live proposal frontier: gateway handoff repair.",
        "proposalFrontier": [
            {
                "proposalId": "proposal-gateway-handoff",
                "proposalInstanceId": "proposal-gateway-handoff-instance",
                "gapId": "gateway-handoff",
                "title": "gateway handoff repair",
                "operatorVisibleSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                "boundedIntent": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                "sourceFindingIds": [],
            }
        ],
    }


def main() -> int:
    failures: list[str] = []

    runtime_followup = me_anna_self_unification.derive_active_referent(
        "which four?",
        {"interpretationFamily": "route_inherit", "followupCarryAllowed": True},
        {"summary": "11D runtime anchor."},
        {
            "activeReferentId": "11d_learning",
            "activeReferentLabel": "11D",
            "activeReferentClass": "self_runtime_introspection",
            "activeReferentKind": "organ",
            "activeReferentSource": "prompt_explicit",
        },
    )
    expect(str(runtime_followup.get("activeReferentId")) == "11d_learning", "11D drilldown follow-up should keep the 11D referent when carry is allowed", failures)

    proposal_followup = me_anna_self_unification.derive_active_referent(
        "the second one?",
        {"interpretationFamily": "route_inherit", "followupCarryAllowed": True},
        proposal_workspace(),
        {
            "activeReferentId": "proposal-gateway-handoff",
            "activeReferentLabel": "gateway handoff repair",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "activeReferentSource": "reply_choice_ephemeral",
            "linkedProposalIds": ["proposal-gateway-handoff"],
        },
    )
    expect(str(proposal_followup.get("activeReferentKind")) == "proposal", "proposal-thread indexed follow-up should keep the proposal referent", failures)

    invalid_followup = me_anna_self_unification.derive_active_referent(
        "which four?",
        {"interpretationFamily": "route_inherit", "followupCarryAllowed": False},
        proposal_workspace(),
        {
            "activeReferentId": "proposal-gateway-handoff",
            "activeReferentLabel": "gateway handoff repair",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "activeReferentSource": "followup_carryover",
            "linkedProposalIds": ["proposal-gateway-handoff"],
        },
    )
    expect(not invalid_followup, "ambiguous follow-up should not resurrect stale proposal focus when carry is not allowed", failures)

    if failures:
        raise SystemExit("FAIL ambiguous_carryover_reuse_selftest\n- " + "\n- ".join(failures))
    print("PASS ambiguous_carryover_reuse_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
