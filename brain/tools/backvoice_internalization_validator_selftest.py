#!/usr/bin/env python3
from __future__ import annotations

import me_anna_internalized_ownership_validators as internal_validators
import me_anna_kernel_validators as kernel_validators


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    issues = internal_validators.validate_backvoice_internalization(
        {
            "kind": "me_anna_backvoice_advisory_thought_v1",
            "role": "internal_advisory_thought",
            "ownedBy": "backvoice",
            "semanticOwner": "backvoice",
            "speakerOwner": "backvoice",
            "truthStatus": "committed",
            "mayCommit": True,
            "maySpeak": True,
        }
    )
    require(any("ownedBy_backvoice_forbidden" in item for item in issues), "validator must fail ownedBy=backvoice")
    require(any("semanticOwner_backvoice_forbidden" in item for item in issues), "validator must fail semanticOwner=backvoice")
    require(any("maySpeak_true_forbidden" in item for item in issues), "validator must fail maySpeak=true")
    require(any("truthStatus_committed_forbidden" in item for item in issues), "validator must fail truthStatus=committed")

    runtime = {
        "mainCtlAuthoritative": True,
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_identity",
            "inventoryId": "canonical_self_inventory_test",
            "answerClaimLedger": [],
            "candidateVisibleAnswer": "I am ME-ANNA.",
            "finalAnswerOwnerSurface": "canonical_self_inventory",
        },
        "evidenceDeck": {"facts": [], "excludedFacts": [], "unresolvedRequests": []},
        "baseDeck": {"prompt": "what is your name?", "inventoryId": "canonical_self_inventory_test"},
        "latestBackvoiceAdvisoryThought": {
            "kind": "me_anna_backvoice_advisory_thought_v1",
            "role": "internal_advisory_thought",
            "ownedBy": "main_ctl",
            "semanticOwner": "backvoice",
            "truthStatus": "evidence_only",
            "mayCommit": False,
            "maySpeak": False,
        },
    }
    audit = kernel_validators.audit_final_visible_answer(runtime, "I am ME-ANNA.")
    require(str(audit.get("status") or "") == "FAIL", "kernel audit must fail when internal advisory ownership drifts")
    require(any("semanticOwner_backvoice_forbidden" in item for item in (audit.get("issues") if isinstance(audit.get("issues"), list) else [])), "kernel audit must surface semanticOwner=backvoice failure")
    print("PASS backvoice_internalization_validator_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL backvoice_internalization_validator_selftest\n- {exc}")
