#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_organ_surface_catalog as catalog
import me_anna_outcome_awareness as outcomes
import me_anna_surface_opening as surfaces
import me_anna_ctl_core as ctl


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def build_workspace() -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(prefix="outcome-awareness-", dir=str(tmp_root)))


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace()
    shadow = {
        "validation": {"status": "PASS"},
        "selectedEvidenceDeck": {
            "openedSurfaceIds": ["canonical_identity_spine_surface", "external_reference_surface"],
        },
        "mainCtlDecision": {
            "candidateVisibleAnswer": "Bounded answer.",
            "requiredFactsForAnswer": [
                "canonical_identity_spine:display_name",
                "external_reference:receipt:extref-test",
            ],
            "supportingFacts": ["external_reference:extref-test:content_excerpt"],
        },
    }
    contract = {
        "writerKey": "memory_write",
        "writeClass": "external_verification_outcome_memory",
        "outcomeAwarenessClass": "external_reference_verification",
        "normalizedStatements": [
            "External verification outcome for this turn was attempted, but the opened external receipts did not substantively verify the doctrine."
        ],
    }
    result = {
        "writerKey": "memory_write",
        "status": "PASS",
        "writeId": "write-outcome-test",
        "writeClass": "external_verification_outcome_memory",
        "outcomeAwarenessClass": "external_reference_verification",
        "targetPath": "brain/nodes/me-anna/memory/verification_outcome/test.md",
    }
    record = outcomes.build_outcome_awareness_record(
        turn_id="turn-outcome-test",
        session_key="agent:main:telegram:direct:test",
        source_ref="source-outcome-test",
        prompt_text="independently verify this",
        shadow_bundle=shadow,
        operator_write_contracts=[contract],
        operator_write_results=[result],
    )
    state = outcomes.record_outcome(workspace, record)
    require(state.get("available") is True, "outcome awareness state must be available after recording", failures)
    latest = state.get("latestOutcome") if isinstance(state.get("latestOutcome"), dict) else {}
    require(latest.get("outcomeClass") == "external_reference_verification", f"wrong outcomeClass: {latest}", failures)
    require(latest.get("externalVerificationStatus") == "not_substantively_verified", f"wrong external status: {latest}", failures)
    require(latest.get("resultStatus") == "write_committed", f"write result not reflected: {latest}", failures)
    require(latest.get("introspectionStatus") == "known_to_controller_and_openable_as_evidence", "introspection status missing", failures)
    ladder = latest.get("memoryDepthLadder") if isinstance(latest.get("memoryDepthLadder"), dict) else {}
    require(ladder.get("selectionOwner") == "main_ctl", f"memory depth ladder must be Main/CTL-owned: {ladder}", failures)
    require("layer0_summary" in ladder and "layer3_rawRetrievalPolicy" in ladder, f"memory depth ladder missing layers: {ladder}", failures)
    require((workspace / outcomes.OUTCOME_AWARENESS_STATE_REL).exists(), "outcome awareness state file missing", failures)
    require((workspace / outcomes.OUTCOME_AWARENESS_EVENTS_REL).exists(), "outcome awareness event log missing", failures)

    base = {"sourceCatalog": {"workspace": str(workspace)}, "workspaceRoot": str(workspace)}
    selected = surfaces.open_selected_surfaces(base, {"surfaceIds": ["outcome_awareness_surface"]})
    require(selected.get("openedSurfaceIds") == ["outcome_awareness_surface"], f"outcome awareness surface did not open: {selected}", failures)
    payload = (selected.get("openedSurfaces", {}).get("outcome_awareness_surface") or {}).get("outcomeAwarenessSurface", {})
    fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
    require("outcome_awareness:latest_outcome" in fact_ids, f"latest outcome fact missing: {fact_ids}", failures)
    require("outcome_awareness:external_verification_status" in fact_ids, f"external verification status fact missing: {fact_ids}", failures)
    require("outcome_awareness:write_results" in fact_ids, f"write results fact missing: {fact_ids}", failures)
    require("outcome_awareness:memory_depth_ladder" in fact_ids, f"memory depth ladder fact missing: {fact_ids}", failures)
    require(catalog.surface_required_for_fact_ref("outcome_awareness:latest_status") == "outcome_awareness_surface", "fact prefix must require outcome awareness surface", failures)
    always = surfaces.build_always_core_deck(base)
    always_text = json.dumps(always, ensure_ascii=True, sort_keys=True)
    require("outcomeAwarenessSurface" not in always_text, "AlwaysCore must not include outcome-awareness payload", failures)
    require(
        "outcome_awareness_surface" in {item.get("surfaceId") for item in always.get("surfaceCatalog", []) if isinstance(item, dict)},
        "AlwaysCore catalog must include outcome-awareness handle",
        failures,
    )
    external_payload = {
        "facts": [
            {
                "factId": "external_reference:receipt:irrelevant",
                "text": "web_fetch receipt irrelevant: an unrelated long page that is not an extracted source claim.",
            },
            {
                "factId": "external_reference:irrelevant:content_excerpt",
                "text": "This fetched page is long enough to be content, but it has no extractedClaims and Main/CTL made no external_reference_claim.",
            },
        ],
        "receipts": [{"receiptId": "irrelevant", "extractedClaims": []}],
    }
    status_shadow = {
        "validation": {"status": "PASS"},
        "selectedEvidenceDeck": {
            "openedSurfaceIds": ["external_reference_surface"],
            "openedSurfaces": {"external_reference_surface": {"externalReferenceSurface": external_payload}},
        },
        "mainCtlDecision": {
            "candidateVisibleAnswer": "The opened receipts do not substantively verify the doctrine.",
            "requiredFactsForAnswer": ["external_reference:receipt:irrelevant"],
            "answerClaimLedger": [
                {
                    "claimId": "negative_external",
                    "claimType": "other",
                    "status": "supported",
                    "supportingFactIds": ["external_reference:receipt:irrelevant"],
                }
            ],
        },
    }
    negative_contract = ctl.main_ctl_shadow_external_verification_memory_contract(
        status_shadow,
        prompt_text="verify externally",
        turn_id="turn-negative-external",
        session_key="agent:main:test",
    )
    require(
        negative_contract.get("externalVerificationStatus") == "not_substantively_verified",
        f"irrelevant receipts without supported external claim must not be marked externally_supported: {negative_contract}",
        failures,
    )
    positive_shadow = {
        **status_shadow,
        "mainCtlDecision": {
            **status_shadow["mainCtlDecision"],
            "answerClaimLedger": [
                {
                    "claimId": "positive_external",
                    "claimType": "external_reference_claim",
                    "status": "supported",
                    "supportingFactIds": ["external_reference:receipt:irrelevant"],
                }
            ],
        },
    }
    positive_contract = ctl.main_ctl_shadow_external_verification_memory_contract(
        positive_shadow,
        prompt_text="verify externally",
        turn_id="turn-positive-external",
        session_key="agent:main:test",
    )
    require(
        positive_contract.get("externalVerificationStatus") == "externally_supported",
        f"Main/CTL-supported external_reference_claim should be recordable as externally_supported: {positive_contract}",
        failures,
    )
    partial_shadow = {
        **positive_shadow,
        "mainCtlDecision": {
            **positive_shadow["mainCtlDecision"],
            "unresolvedRequiredEvidence": ["external_reference_surface still lacks direct support for one requested doctrine element"],
        },
    }
    partial_contract = ctl.main_ctl_shadow_external_verification_memory_contract(
        partial_shadow,
        prompt_text="verify externally",
        turn_id="turn-partial-external",
        session_key="agent:main:test",
    )
    require(
        partial_contract.get("externalVerificationStatus") == "partially_externally_supported",
        f"supported external claim plus unresolved doctrine should be partial, not collapsed: {partial_contract}",
        failures,
    )

    if failures:
        raise SystemExit("FAIL outcome_awareness_selftest\n- " + "\n- ".join(failures))
    print("PASS outcome_awareness_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
