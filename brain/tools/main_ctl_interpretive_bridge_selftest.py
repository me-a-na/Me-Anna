#!/usr/bin/env python3
from __future__ import annotations

import me_anna_ctl_core as core


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def make_context_contract(family: str) -> dict:
    return core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-phase14h-bridge",
            "contractId": "contract-phase14h-bridge",
            "semanticFamily": family,
            "summary": "stale precontract family",
            "answerSeed": {
                "requiredSurfaceClass": "recent_answer_frame",
                "requiredFrameId": "vf-stale",
                "mustStayAbout": "stale previous answer audit",
                "mustUseCurrentTruth": True,
            },
        }
    )


def make_shadow(family: str, candidate: str, *, disposition: str = "direct_answer") -> dict:
    return {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS", "issues": []},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": family,
            "primaryQuestion": "fresh current interpretive answer",
            "answerScope": "Use the committed interpretation frame, not stale previous-answer audit.",
            "candidateVisibleAnswer": candidate,
            "answerDisposition": disposition,
            "unresolvedRequiredEvidence": ["external reference surface not opened for exact quote verification"],
            "answerClaimLedger": [
                {
                    "claimId": "selected_interpretive_frame",
                    "claimText": "The answer is a bounded interpretive choice, not verified lyric recovery.",
                    "status": "supported",
                    "supportingFactIds": ["interpretation_frame_set:ifs-test"],
                }
            ],
        },
    }


def main() -> int:
    failures: list[str] = []
    policy = {"semanticOwnerMode": "main_ctl_authoritative"}
    interpretive_candidate = 'Fresh current answer: "i am a dream in space."'
    shadow = make_shadow("interpretive_completion", interpretive_candidate, disposition="answer_with_limitation")
    require(
        core.main_ctl_shadow_authoritative_candidate_family(policy, shadow) == "interpretive_completion",
        "bounded interpretive_completion must be eligible for Main/CTL authoritative bridge",
        failures,
    )
    override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("previous_answer_audit"),
        shadow,
        prompt_text="rethink this fresh from your current state",
    )
    require(override.get("semanticFamily") == "interpretive_completion", "interpretive bridge must replace stale previous_answer_audit", failures)
    require(override.get("frameSource") == "main_ctl_shadow_authoritative", "interpretive bridge must mark Main/CTL as source", failures)
    require(((override.get("answerSeed") or {}).get("scopeClass")) == "interpretive_completion", "interpretive bridge must bind interpretive scope", failures)
    runtime = {
        "turnUnderstandingContract": override,
        "turnUnderstandingRolloutMeta": {"rolloutMode": "authoritative", "authoritativeSource": "main_ctl_shadow"},
    }
    require(core.committed_main_ctl_controller_truth_turn(runtime), "interpretive contract must be controller-truth reply-only", failures)
    require(core.main_ctl_controller_truth_candidate_reply_only(runtime) == interpretive_candidate, "interpretive contract must deliver candidateVisibleAnswer directly", failures)
    direct, surface = core.build_controller_direct_self_reply(runtime, "rethink this fresh")
    require(not direct and not surface, "interpretive contract must not fall through to direct self rendering", failures)

    basis_candidate = "The basis came from the persisted creative-basis trace."
    basis_shadow = make_shadow("creative_basis_explanation", basis_candidate)
    basis_shadow["mainCtlDecision"]["unresolvedRequiredEvidence"] = []
    basis_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("previous_answer_audit"),
        basis_shadow,
        prompt_text="where did that choice come from exactly?",
    )
    require(basis_override.get("semanticFamily") == "creative_basis_explanation", "creative basis family must bridge as its own family", failures)
    require(((basis_override.get("answerSeed") or {}).get("scopeClass")) == "creative_basis_explanation", "basis bridge must bind creative-basis scope", failures)

    if failures:
        raise SystemExit("FAIL main_ctl_interpretive_bridge_selftest\n- " + "\n- ".join(failures))
    print("PASS main_ctl_interpretive_bridge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
