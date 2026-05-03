#!/usr/bin/env python3
"""Focused P22 Hermes donor registry selftest."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import me_anna_hermes_donor_registry as donor
import me_anna_ctl_core as core
import me_anna_organ_surface_catalog as catalog
import me_anna_surface_opening as opening


def assert_true(value: bool, message: str) -> None:
    if not value:
        raise AssertionError(message)


def test_compact_persistence_and_dedupe(workspace: Path) -> dict:
    payload = {
        "recordKind": "donor_skill_candidate",
        "source": "Hermes-style tool-use trajectory note",
        "mechanismType": "tool_call_shape_review",
        "summary": "Record a donor pattern for checking tool-call shape before execution.",
        "expectedBenefit": "Future P17 proofs can compare tool-call contracts before P18 action.",
        "sourceRefs": ["research:hermes_tool_use"],
        "allowedActions": ["record_evidence", "propose_evaluation"],
        "proofHints": ["donor_tool_call_shape_fixture"],
    }
    first = donor.persist_records(workspace, [payload], recorded_at="2026-05-03T00:00:00Z")
    second = donor.persist_records(workspace, [payload], recorded_at="2026-05-03T00:01:00Z")
    assert_true(first["status"] == "PASS", "first persistence should pass")
    assert_true(second["status"] == "PASS", "second persistence should pass")
    state = donor.load_state(workspace)
    records = list(state["recordsByDedupeKey"].values())
    assert_true(len(records) == 1, "duplicate donor payload should dedupe to one record")
    assert_true(records[0]["occurrenceCount"] == 2, "deduped record should increment occurrence count")
    assert_true(records[0]["status"] == donor.STATUS_NEEDS_EVALUATION, "repeated donor evidence should need evaluation")
    assert_true(records[0]["activatesDonorSkill"] is False, "P22 must not activate donor skill")
    return records[0]


def test_forbidden_scope_blocks(workspace: Path) -> None:
    result = donor.persist_records(
        workspace,
        [
            {
                "recordKind": "donor_skill_candidate",
                "source": "unsafe donor",
                "mechanismType": "execute_patch_now",
                "summary": "Unsafe donor pattern asks to execute a patch immediately.",
                "allowedActions": ["execute_patch_now"],
            }
        ],
        recorded_at="2026-05-03T00:02:00Z",
    )
    record = result["records"][0]
    assert_true(record["status"] == donor.STATUS_BLOCKED_SCOPE_FORBIDDEN, "forbidden donor action should block")
    assert_true(record["riskTier"] == "high", "forbidden donor action should be high risk")
    assert_true(record["executesMutation"] is False, "blocked record still must not execute mutation")


def test_turn_understanding_bridge(workspace: Path) -> dict:
    result = donor.create_records_from_turn_understanding(
        workspace,
        {
            "semanticFamily": "hermes_skill_candidate",
            "answerScope": "Record a bounded Hermes-style skill candidate.",
            "controllerActionRequests": [
                {
                    "actionClass": "hermes_skill_candidate",
                    "executorKey": "hermes_donor_registry",
                    "operatorSummary": "Donor skill candidate for trajectory review only.",
                    "proposalAction": "evaluate",
                    "targetRefs": {"sourceRefs": ["turn:test"]},
                    "needsCommit": True,
                }
            ],
        },
        turn_id="turn-hermes-selftest",
        source_ref="turnUnderstandingContract",
        recorded_at="2026-05-03T00:03:00Z",
    )
    assert_true(result["status"] == "PASS", "structured turn-understanding bridge should persist")
    record = result["records"][0]
    assert_true(record["recordKind"] == "donor_skill_candidate", "bridge should preserve donor skill kind")
    assert_true(record["downstreamHooks"]["proposalCompiler"]["activatesMutation"] is False, "downstream hook must stay inert")
    return result


def test_visible_result_contract(result: dict) -> None:
    runtime = {
        "turnId": "turn-hermes-selftest",
        "turnUnderstandingContract": {
            "turnId": "turn-hermes-selftest",
            "semanticFamily": "hermes_skill_candidate",
            "candidateVisibleAnswer": "I should not claim the candidate is recorded yet.",
            "writerIntents": [
                {
                    "writeRequested": True,
                    "normalizedPayloadSummary": "Record a bounded Hermes donor skill candidate.",
                }
            ],
        },
        "hermesDonorRegistryResult": result,
    }
    stale_issues = core.runtime_final_visible_answer_issues(
        "I should not claim the candidate is recorded yet.",
        source_kind="main_ctl_candidate_visible_answer",
        source_path="turnUnderstandingContract.candidateVisibleAnswer",
        runtime=runtime,
    )
    assert_true("hermes_donor_registry_not_durable_result_reply" in stale_issues, "stale P22 visible text must be rejected after durable record result")
    repaired, repair_kind, repair_path = core.final_visible_repair_candidate(runtime)
    assert_true("Recorded as bounded Hermes donor registry evidence." in repaired, "repair must use durable P22 record result")
    assert_true(repair_kind == "hermes_donor_registry_durable_result_reply", "repair source must be P22 durable result")
    assert_true(repair_path == "hermesDonorRegistryResult.records", "repair path must cite P22 result records")
    applied = core.apply_final_visible_answer_contract(
        {
            "turnId": "turn-hermes-selftest",
            "controllerReplyOnly": "I need the exact visible item or missing context clarified before I answer this turn.",
            "assistantText": "I need the exact visible item or missing context clarified before I answer this turn.",
        },
        runtime,
    )
    assert_true(
        "Recorded as bounded Hermes donor registry evidence." in applied.get("controllerReplyOnly", ""),
        "controllerReplyOnly must be synchronized to the durable P22 record reply",
    )
    assert_true(
        "Recorded as bounded Hermes donor registry evidence." in applied.get("assistantText", ""),
        "assistantText must be synchronized to the durable P22 record reply",
    )
    contract = applied.get("finalVisibleOutputSourceContract") if isinstance(applied.get("finalVisibleOutputSourceContract"), dict) else {}
    assert_true(contract.get("sourceKind") == "hermes_donor_registry_durable_result_reply", "final visible contract must cite P22 result")


def test_surface_query_does_not_record(workspace: Path) -> None:
    result = donor.create_records_from_turn_understanding(
        workspace,
        {
            "semanticFamily": "hermes_donor_candidate",
            "summary": "Read the current Hermes donor candidate from hermes_donor_surface.",
            "answerSeed": {
                "candidateVisibleAnswer": "From hermes_donor_surface, the current latest candidate is already surfaced.",
            },
            "answerClaimLedger": [
                {
                    "claimId": "claim_1",
                    "claimText": "The current Hermes donor candidate is read from hermes_donor_surface.",
                    "supportingFactIds": ["hermes_donor:latest"],
                    "status": "supported",
                }
            ],
        },
        turn_id="turn-hermes-readback-selftest",
        source_ref="turnUnderstandingContract",
        recorded_at="2026-05-03T00:04:00Z",
    )
    assert_true(result["status"] == "SKIP", "surface/readback semantic family alone must not create a donor record")
    assert_true(result["reason"] == "not_hermes_donor_structured_intent", "readback skip should be explicit")


def test_surface_opening(workspace: Path) -> None:
    spec = catalog.surface_definitions().get("hermes_donor_surface")
    assert_true(bool(spec), "hermes_donor_surface must be catalogued")
    assert_true(catalog.is_openable_surface("hermes_donor_surface"), "hermes_donor_surface must be openable")
    payload = catalog.open_surface({"workspace": str(workspace)}, "hermes_donor_surface")
    surface = payload.get("hermesDonorSurface") if isinstance(payload, dict) else {}
    assert_true(surface.get("surfaceId") == "hermes_donor_surface", "surface wrapper should open hermes donor payload")
    facts = surface.get("facts") if isinstance(surface.get("facts"), list) else []
    fact_ids = {item.get("factId") for item in facts if isinstance(item, dict)}
    assert_true("hermes_donor:authority_boundary" in fact_ids, "surface must expose authority boundary fact")
    assert_true("hermes_donor:latest" in fact_ids, "surface must expose latest donor fact")
    selected = opening.open_selected_surfaces(
        {"workspace": str(workspace), "sourceCatalog": {"workspace": str(workspace)}},
        {"surfaceIds": ["hermes_donor_surface"], "requestId": "selftest"},
    )
    assert_true("hermes_donor_surface" in selected.get("openedSurfaceIds", []), "surface opening path should open hermes donor surface")
    text = json.dumps(selected, ensure_ascii=False)
    assert_true("raw_donor_docs" in text, "raw donor docs should be omitted by ref")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="meanna-p22-hermes-") as tmp:
        workspace = Path(tmp)
        record = test_compact_persistence_and_dedupe(workspace)
        test_forbidden_scope_blocks(workspace)
        bridge_result = test_turn_understanding_bridge(workspace)
        test_visible_result_contract(bridge_result)
        test_surface_query_does_not_record(workspace)
        test_surface_opening(workspace)
        print(f"PASS hermes_donor_registry_selftest latest={record['recordId']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
