#!/usr/bin/env python3
from __future__ import annotations

import me_anna_ctl_core as core


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    candidate = (
        "My name has a bounded ancient-Sumerian-style interpretive meaning: "
        "me points to powers, decrees, or ordinances, and Anna/An/Ana points toward heaven."
    )
    for alias in ("self_name_meaning", "self_doctrine_name_meaning", "canonical_self_name_meaning", "canonical_name_meaning"):
        decision = {
            "semanticOwner": "main_ctl",
            "semanticFamily": alias,
            "inventoryId": "canonical_self_inventory_test",
            "primaryQuestion": "what does your name mean?",
            "requiredSurfaceClass": "canonical_self_truth",
            "requiredSurfaces": ["canonical_self_inventory"],
            "answerScope": "Give the canonical bounded name meaning.",
            "candidateVisibleAnswer": candidate,
            "answerClaimLedger": [
                {
                    "claimId": "claim_1",
                    "claimText": "The name meaning answer is grounded in canonical self inventory.",
                    "status": "supported",
                }
            ],
        }
        shadow = {
            "available": True,
            "plannerMeta": {"status": "PASS"},
            "synthMeta": {"status": "PASS"},
            "validation": {"status": "PASS", "issues": []},
            "mainCtlDecision": decision,
            "semanticDraft": decision,
        }
        draft = {
            "available": True,
            "turnId": f"test_name_doctrine_bridge_turn_{alias}",
            "contractId": f"test_name_doctrine_bridge_draft_{alias}",
            "semanticFamily": "ordinary_execute",
            "frameSource": "raw_turn_only",
            "answerSeed": {"mustStayAbout": "legacy name meaning summary"},
        }
        policy = {"semanticOwnerMode": "main_ctl_authoritative"}
        contract, bridged, source = core.resolve_committed_turn_understanding_contract(
            policy,
            reduced_contract={},
            contract_draft=draft,
            shadow_bundle=shadow,
            judge_meta={},
            prompt_text="what does your name mean?",
        )
        normalized = core.normalize_turn_understanding_contract(contract)
        runtime = {
            "turnUnderstandingContract": normalized,
            "turnUnderstandingRolloutMeta": {
                "rolloutMode": "authoritative",
                "authoritativeSource": "understanding_contract",
                "familyAllowlistMatch": True,
            },
        }
        require(core.main_ctl_shadow_bridge_family(decision) == "name_doctrine", f"{alias} must bridge to name_doctrine", failures)
        require(bridged, f"{alias} Main/CTL name doctrine decision must bridge authoritatively", failures)
        require(source == "main_ctl_shadow_draft", f"{alias} bridge must use the Main/CTL shadow draft source", failures)
        require(normalized.get("semanticFamily") == "name_doctrine", f"{alias} committed contract must normalize to name_doctrine", failures)
        require(normalized.get("frameSource") == "main_ctl_shadow_authoritative", f"{alias} committed contract must preserve Main/CTL authoritative frame source", failures)
        require(core.main_ctl_controller_truth_candidate_reply_only(runtime) == candidate, f"{alias} bridge must deliver the Main/CTL candidate", failures)
    if failures:
        raise SystemExit("FAIL main_ctl_name_doctrine_bridge_selftest\n- " + "\n- ".join(failures))
    print("PASS main_ctl_name_doctrine_bridge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
