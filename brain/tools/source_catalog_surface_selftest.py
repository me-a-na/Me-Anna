#!/usr/bin/env python3
"""Focused proof for the local source-catalog/roadmap surface.

This test guards the P21 rename class without adding prompt-word semantic
ownership. Main/CTL must have an openable local source surface for repo roadmap
truth; external_reference remains only for public web facts.
"""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_organ_surface_catalog as catalog
import me_anna_main_ctl_semantic_engine as main_ctl
import me_anna_source_catalog
import me_anna_surface_opening


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def fact_by_id(payload: dict, fact_id: str) -> dict:
    for fact in payload.get("facts") if isinstance(payload.get("facts"), list) else []:
        if isinstance(fact, dict) and fact.get("factId") == fact_id:
            return fact
    return {}


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(__file__).resolve().parents[2]
    source_catalog = me_anna_source_catalog.resolve_source_catalog(workspace, include_payload=False)
    require(
        "project_plans" in (source_catalog.get("sources") or {}),
        "source catalog must expose PLANS.md as project_plans",
        failures,
    )
    require(
        "project_phase_ledger" in (source_catalog.get("sources") or {}),
        "source catalog must expose the phase ledger",
        failures,
    )
    require(
        not source_catalog.get("missingRequired"),
        f"required local project truth sources must be present: {source_catalog.get('missingRequired')}",
        failures,
    )

    definitions = catalog.surface_definitions()
    source_def = definitions.get("source_catalog_surface") or {}
    require(source_def.get("status") == "openable_compact", f"source_catalog_surface must be openable: {source_def}", failures)
    require(catalog.is_openable_surface("source_catalog_surface"), "source_catalog_surface must have an opener", failures)

    base_deck = {"workspace": str(workspace), "sourceCatalog": source_catalog, "turnId": "source-catalog-selftest"}
    always = me_anna_surface_opening.build_always_core_deck(base_deck)
    handle = next(
        (item for item in (always.get("surfaceCatalog") if isinstance(always.get("surfaceCatalog"), list) else []) if item.get("surfaceId") == "source_catalog_surface"),
        {},
    )
    require(
        "source_catalog:p21_current_label" in (handle.get("factHandles") if isinstance(handle.get("factHandles"), list) else []),
        f"AlwaysCore handle must advertise source-catalog roadmap fact handles without fact text: {handle}",
        failures,
    )
    require(
        "source_catalog:p23_current_label" in (handle.get("factHandles") if isinstance(handle.get("factHandles"), list) else []),
        f"AlwaysCore handle must advertise P23 local roadmap fact handle without fact text: {handle}",
        failures,
    )
    require(
        "source_catalog:p24_dreamerv3_candidate" in (handle.get("factHandles") if isinstance(handle.get("factHandles"), list) else []),
        f"AlwaysCore handle must advertise P24 local roadmap fact handle without fact text: {handle}",
        failures,
    )
    require(
        "source_catalog:p24_current_label" in (handle.get("factHandles") if isinstance(handle.get("factHandles"), list) else []),
        f"AlwaysCore handle must advertise P24 current local roadmap fact handle without fact text: {handle}",
        failures,
    )
    opened = catalog.open_surface(base_deck, "source_catalog_surface") or {}
    payload = opened.get("sourceCatalogSurface") if isinstance(opened.get("sourceCatalogSurface"), dict) else {}
    require(payload.get("available") is True, f"source_catalog_surface payload must be available: {payload}", failures)

    p21 = fact_by_id(payload, "source_catalog:p21_current_label")
    p23 = fact_by_id(payload, "source_catalog:p23_current_label")
    p24_current = fact_by_id(payload, "source_catalog:p24_current_label")
    p24 = fact_by_id(payload, "source_catalog:p24_dreamerv3_candidate")
    p25 = fact_by_id(payload, "source_catalog:p25_neural_cfc_candidate")
    require("Temporal Prior Compiler" in str(p21.get("text") or ""), f"P21 fact must carry canonical rename: {p21}", failures)
    require("Dreamer-Lite" in str(p23.get("text") or ""), f"P23 fact must carry Dreamer-Lite label: {p23}", failures)
    require("P24-001" in str(p24_current.get("text") or "") or "DreamerV3" in str(p24_current.get("text") or ""), f"P24 current fact must carry P24/DreamerV3 label: {p24_current}", failures)
    require("DreamerV3" in str(p24.get("text") or ""), f"P24 fact must carry DreamerV3 future placement: {p24}", failures)
    require("Neural CfC" in str(p25.get("text") or ""), f"P25 fact must carry real neural CfC future placement: {p25}", failures)
    require(
        all((fact.get("sourceSurface") == "source_catalog_surface") for fact in (p21, p23, p24_current, p24, p25) if fact),
        "roadmap facts must cite source_catalog_surface",
        failures,
    )

    evidence_plan = {
        "semanticOwner": "main_ctl",
        "evidenceRequests": [
            {
                "requestId": "req-local-roadmap",
                "intent": "establish_local_project_truth",
                "allowedSources": ["source_catalog_surface"],
                "requiredForCommit": True,
            }
        ],
        "visibleAnswerScopeHint": "Answer from local project roadmap truth.",
    }
    request = me_anna_surface_opening.build_surface_open_request(evidence_plan, base_deck=base_deck)
    require(
        request.get("surfaceIds") == ["source_catalog_surface"],
        f"local roadmap evidence request must open source_catalog_surface only: {request}",
        failures,
    )

    required = me_anna_surface_opening.required_surface_ids_for_decision(
        {
            "semanticOwner": "main_ctl",
            "requiredSurfaceClass": "project_roadmap",
            "requiredFactsForAnswer": ["source_catalog:p21_current_label"],
        }
    )
    require(
        required == {"source_catalog_surface"},
        f"project roadmap/fact refs must require source_catalog_surface only: {required}",
        failures,
    )

    evidence_deck = main_ctl.EvidenceDeck(
        turn_id="source-catalog-selftest",
        base_deck_ref="source-catalog-selftest",
        evidence_requests=[],
        facts=[
            main_ctl.EvidenceFact(
                fact_id="source_catalog:p21_current_label",
                fact_kind="project_roadmap",
                source_role="controller_local_project_truth",
                source_surface="source_catalog_surface",
                source_turn_id="source-catalog-selftest",
                source_timestamp="",
                text="P21 is Temporal Prior Compiler.",
                confidence=1.0,
                durability_rank=10,
                recency_rank=10,
                answer_allowed=True,
                can_support_operator_said_claim=False,
            ),
            main_ctl.EvidenceFact(
                fact_id="source_catalog:p25_neural_cfc_candidate",
                fact_kind="project_roadmap",
                source_role="controller_local_project_truth",
                source_surface="source_catalog_surface",
                source_turn_id="source-catalog-selftest",
                source_timestamp="",
                text="Real neural CfC is future P25, not P21.",
                confidence=1.0,
                durability_rank=10,
                recency_rank=10,
                answer_allowed=True,
                can_support_operator_said_claim=False,
            ),
            main_ctl.EvidenceFact(
                fact_id="external_reference:receipt:unneeded",
                fact_kind="receipt",
                source_role="external_source",
                source_surface="external_reference_surface",
                source_turn_id="source-catalog-selftest",
                source_timestamp="",
                text="External residue should not be required for local controller truth.",
                confidence=0.5,
                durability_rank=1,
                recency_rank=1,
                answer_allowed=True,
                can_support_operator_said_claim=False,
            ),
            main_ctl.EvidenceFact(
                fact_id="external_reference:receipt:also_unneeded",
                fact_kind="receipt",
                source_role="external_source",
                source_surface="external_reference_surface",
                source_turn_id="source-catalog-selftest",
                source_timestamp="",
                text="Second external residue should be optional.",
                confidence=0.5,
                durability_rank=1,
                recency_rank=1,
                answer_allowed=True,
                can_support_operator_said_claim=False,
            ),
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    normalized_decision = main_ctl.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "external_fact_check_with_local_controller_truth_anchor",
            "requiredSurfaceClass": "mixed_local_and_external_truth",
            "requiredSurfaces": ["source_catalog_surface", "external_reference_surface", "visible_transcript_ledger"],
            "requiredFactsForAnswer": [
                "source_catalog:p21_current_label",
                "source_catalog:p25_neural_cfc_candidate",
                "external_reference:receipt:unneeded",
            ],
            "supportingFacts": [
                "source_catalog:p21_current_label",
                "external_reference:receipt:also_unneeded",
            ],
            "sourceClaimLaw": {
                "localProjectClaimsMustUse": "source_catalog_surface",
                "externalEquivalenceClaimsMustUse": "external_reference_surface",
            },
            "candidateVisibleAnswer": "From current controller truth, P21 is Temporal Prior Compiler and not neural CfC.",
            "answerClaimLedger": [],
        },
        base_deck=base_deck,
        evidence_deck=evidence_deck,
    )
    require(
        "external_reference_surface" not in (normalized_decision.get("requiredSurfaces") or []),
        f"local source-catalog roadmap decision must not require external_reference_surface: {normalized_decision}",
        failures,
    )
    require(
        not any(str(ref).startswith("external_reference:") for ref in (normalized_decision.get("requiredFactsForAnswer") or [])),
        f"external refs must be demoted from required facts for local controller truth: {normalized_decision.get('requiredFactsForAnswer')}",
        failures,
    )
    require(
        any(str(ref).startswith("external_reference:") for ref in (normalized_decision.get("relatedButOptionalFacts") or [])),
        f"demoted external refs should remain optional/auditable: {normalized_decision.get('relatedButOptionalFacts')}",
        failures,
    )
    require(
        any(
            ref.startswith("source_catalog:")
            for row in (normalized_decision.get("answerClaimLedger") or [])
            for ref in (row.get("supportingFactIds") if isinstance(row, dict) and isinstance(row.get("supportingFactIds"), list) else [])
        ),
        f"local source-catalog answer must receive source-catalog claim support: {normalized_decision.get('answerClaimLedger')}",
        failures,
    )
    mixed_plan_request = me_anna_surface_opening.build_surface_open_request(
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [
                {
                    "requestId": "req-local",
                    "allowedSources": ["source_catalog_surface"],
                    "requiredForCommit": True,
                },
                {
                    "requestId": "req-external",
                    "allowedSources": ["external_reference_surface"],
                    "requiredForCommit": True,
                },
            ],
            "surfaceOpenRequest": {
                "surfaceIds": ["source_catalog_surface", "external_reference_surface"],
            },
            "surfaceOpenRequestExplicit": True,
            "visibleAnswerScopeHint": "Answer from local controller truth first.",
        },
        base_deck=base_deck,
    )
    require(
        mixed_plan_request.get("surfaceIds") == ["source_catalog_surface"],
        f"source-catalog roadmap handle should defer external opening until claim validation requires it: {mixed_plan_request}",
        failures,
    )
    require(
        mixed_plan_request.get("deferredSurfaceIds") == ["external_reference_surface"],
        f"deferred external surface should be recorded for audit: {mixed_plan_request}",
        failures,
    )

    if failures:
        print("FAIL source_catalog_surface_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS source_catalog_surface_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
