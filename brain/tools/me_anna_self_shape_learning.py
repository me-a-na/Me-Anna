#!/usr/bin/env python3
"""Controller-owned helpers for self-shape findings and proposal emission into learning-v2."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import hashlib
import json
import time

import me_anna_11d


LEARNING_V2_REL = Path("brain") / "_state" / "learning_v2"
FINDINGS_REL = LEARNING_V2_REL / "findings.jsonl"
PROPOSALS_REL = LEARNING_V2_REL / "proposals"


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def stable_id(prefix: str, payload: Any) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return f"{prefix}{hashlib.sha1(encoded.encode('utf-8')).hexdigest()[:16]}"


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def create_finding_from_correction(
    workspace: Path,
    *,
    turn_id: str,
    operator_text: str,
    correction_claim: str,
    learning_gate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    gate = me_anna_11d.normalize_learning_gate(learning_gate)
    if not bool(gate.get("available")):
        gate = me_anna_11d.resolve_learning_gate(
            workspace,
            {
                "turnId": turn_id,
                "originClass": "operator",
                "visibilityClass": "operator_visible",
            },
        )
    finding = {
        "findingId": stable_id(
            "ssf_",
            {"turnId": turn_id, "operatorText": operator_text, "claim": correction_claim},
        ),
        "findingType": "operator_correction",
        "domain": "self_shape",
        "claim": str(correction_claim or "").strip(),
        "sourceRole": "operator",
        "sourceSurface": "operator_message",
        "sourceTurnId": turn_id,
        "evidenceText": str(operator_text or "").strip(),
        "confidence": 0.95,
        "salience": 1.0,
        "conflictsWith": [],
        "learningEligibility": "healthy" if gate.get("healthyForLearning") else "blocked",
        "learningBlockers": list(gate.get("blockers") or []),
        "learningGate": gate,
        "status": "open" if gate.get("healthyForLearning") else "blocked_unhealthy_trace",
        "createdAt": now_iso(),
    }
    append_jsonl(workspace / FINDINGS_REL, finding)
    return finding


def propose_from_finding(
    workspace: Path,
    finding: dict[str, Any],
    *,
    target_field: str,
    proposed_value: Any,
    approval_required: bool = True,
) -> dict[str, Any]:
    proposal = {
        "proposalId": stable_id(
            "proposal-",
            {
                "findingId": finding.get("findingId"),
                "targetField": target_field,
                "proposedValue": proposed_value,
            },
        ),
        "domain": "self_shape",
        "proposalClass": "self_shape_state_update",
        "proposalType": "revise",
        "targetInventoryField": str(target_field or "").strip(),
        "proposedValue": proposed_value,
        "sourceFindingIds": [str(finding.get("findingId") or "").strip()],
        "conflicts": [],
        "operatorApprovalRequired": bool(approval_required),
        "status": "pending",
        "createdAt": now_iso(),
    }
    write_json(workspace / PROPOSALS_REL / f"{proposal['proposalId']}.json", proposal)
    return proposal
