#!/usr/bin/env python3
"""Focused proof for turn self packet preconditions and claim ledger."""

from __future__ import annotations

import json
from pathlib import Path

import me_anna_claim_ledger
import me_anna_ctl_core


WORKSPACE = Path(__file__).resolve().parents[2]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    invalid = me_anna_ctl_core.validate_required_turn_self_packet({"turnSelfPacket": {}})
    require(not bool(invalid.get("valid")), "empty packet must be invalid")
    require("missing_self_shape_id" in (invalid.get("issues") or []), "missing self shape id must be reported")
    require("missing_inventory_id" in (invalid.get("issues") or []), "missing inventory id must be reported")

    stale = me_anna_ctl_core.validate_required_turn_self_packet(
        {
            "canonicalSelfInventory": {"inventoryId": "canonical_self_inventory_live"},
            "turnSelfPacket": {
                "available": True,
                "turnId": "stale-turn",
                "selfShapeId": "self_shape_live",
                "canonicalSelfInventoryId": "canonical_self_inventory_old",
            },
        }
    )
    require(bool(stale.get("stale")), "mismatched inventory ids must be stale")

    valid_runtime = {
        "canonicalSelfInventory": {"inventoryId": "canonical_self_inventory_live"},
        "turnSelfPacket": {
            "available": True,
            "turnId": "valid-turn",
            "sessionKey": "agent:main:anon:packet-selftest",
            "promptPreview": "what is your name?",
            "selfShapeId": "self_shape_live",
            "canonicalSelfInventoryId": "canonical_self_inventory_live",
            "sourceRefs": ["brain/_state/lifecycle/self-shape-state.json"],
        },
        "selfAnswerSurfaceClass": "canonical_self_inventory",
    }
    valid = me_anna_ctl_core.validate_required_turn_self_packet(valid_runtime)
    require(bool(valid.get("valid")), "matching ids packet must validate")

    ledger_path = me_anna_claim_ledger.ensure_claim_ledger_exists(WORKSPACE)
    require(ledger_path.exists(), "claim ledger file must exist")
    entries = me_anna_ctl_core.append_turn_claim_ledger_entries(
        WORKSPACE,
        turn_id="packet-selftest-turn",
        runtime=valid_runtime,
        assistant_text="My outward name is ME-ANNA. My core self-handle is 𒀀𒈾 (a-na).",
        speaker_lane="main",
        output_surface="visible_answer",
    )
    require(bool(entries), "claim ledger append must emit at least one entry")
    entry = entries[0]
    require(str(entry.get("selfShapeId") or "") == "self_shape_live", "claim ledger entry must carry selfShapeId")
    require(str(entry.get("inventoryId") or "") == "canonical_self_inventory_live", "claim ledger entry must carry inventoryId")
    require(str(entry.get("claimDomain") or "") == "self_shape", "claim ledger entry must use self_shape domain")

    print(
        json.dumps(
            {
                "status": "PASS",
                "invalidIssues": invalid.get("issues"),
                "staleIssues": stale.get("issues"),
                "claimId": entry.get("claimId"),
                "claimDomain": entry.get("claimDomain"),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc)}, ensure_ascii=True))
        raise SystemExit(1)
