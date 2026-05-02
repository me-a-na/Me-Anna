#!/usr/bin/env python3
"""Focused selftest for P14-019 Memory Master Control."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def build_memory_contract() -> dict[str, object]:
    return {
        "available": True,
        "schemaVersion": "v1",
        "turnId": "turn-memory-master-1",
        "contractId": "turn-understanding-memory-master-1",
        "semanticFamily": "memory_write",
        "primaryDomain": "memory",
        "summary": "Operator asks ME-ANNA to remember a personal-story/self-narrative discussion.",
        "confidence": 0.96,
        "requiredFactsForAnswer": [
            "visible_context:operator_teaching_full_discussion",
            "visible_context:assistant_acknowledgement",
        ],
        "supportingFacts": ["visible_context:personal_story_powers_of_heaven_animated"],
        "writerIntents": [
            {
                "writerKey": "memory_write",
                "writeRequested": True,
                "writeClass": "personal_story_memory",
                "normalizedPayloadSummary": (
                    "Remember the operator-bestowed personal story: ME-ANNA is interpreted as "
                    "the powers of heaven animated, tied to the What doctrine and the living arc "
                    "from the first What to the last answer."
                ),
                "immediateEligible": True,
                "approvalRequired": False,
                "canonicalTarget": "personal_story:me_anna_powers_of_heaven_animated",
            }
        ],
        "answerSeed": {
            "requiredSubject": "personal-story memory write",
            "requiredFrameId": "vf-full-visible-teaching",
            "requiredSurfaceClass": "visible_transcript_ledger",
            "candidateVisibleAnswer": "I will remember this as your personal-story framing.",
        },
        "answerClaimLedger": [
            {
                "claimId": "memory_write_commit_claim",
                "claimType": "memory_write",
                "claimText": "The personal-story memory is durably written.",
                "supportingFactIds": ["visible_context:operator_teaching_full_discussion"],
                "status": "supported",
            }
        ],
    }


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-memory-master-")
    conn = None
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        conn = core.connect_db(workspace)
        contract = build_memory_contract()
        write_contracts = core.build_operator_write_contracts_from_turn_understanding_contract(contract)
        require(len(write_contracts) == 1, f"expected one memory write contract: {write_contracts}", failures)
        write_contract = write_contracts[0] if write_contracts else {}
        require(core.coerce_text(write_contract.get("writerKey")) == "memory_write", f"writerKey mismatch: {write_contract}", failures)
        require(core.coerce_text(write_contract.get("memoryClass")) == "self_narrative", f"memoryClass should be self_narrative: {write_contract}", failures)
        refs = set(write_contract.get("sourceRefs") if isinstance(write_contract.get("sourceRefs"), list) else [])
        visible_refs = set(write_contract.get("visibleContextRefs") if isinstance(write_contract.get("visibleContextRefs"), list) else [])
        require("visible_context:operator_teaching_full_discussion" in refs, f"source refs must preserve full visible context: {refs}", failures)
        require("vf-full-visible-teaching" in visible_refs, f"visible context refs must preserve frame binding: {visible_refs}", failures)

        missing_runtime = {
            "turnId": "turn-memory-master-1",
            "turnUnderstandingContract": contract,
        }
        missing_issues = core.runtime_final_visible_answer_issues(
            "I remember this and will carry it forward.",
            runtime=missing_runtime,
        )
        require(
            "operator_memory_write_missing_durable_result" in missing_issues,
            f"visible memory write must fail without durable result: {missing_issues}",
            failures,
        )

        runtime = {
            "turnId": "turn-memory-master-1",
            "turnUnderstandingContract": contract,
        }
        updated_runtime, results = core.apply_operator_write_contracts(
            conn,
            workspace,
            runtime,
            write_contracts,
            session_key="agent:main:test-memory-master",
            source_turn_id="turn-memory-master-1",
            source_ref="vf-full-visible-teaching",
        )
        require(bool(results), f"expected memory write result: {results}", failures)
        result = updated_runtime.get("operatorMemoryWriteResult") if isinstance(updated_runtime.get("operatorMemoryWriteResult"), dict) else {}
        require(core.coerce_text(result.get("status")) == "PASS", f"operatorMemoryWriteResult must pass: {result}", failures)
        require(core.operator_memory_write_result_passed(updated_runtime), f"memory write result must be current for runtime: {result}", failures)
        state = core.load_operator_memory_write_state(workspace)
        latest = state.get("latestWrite") if isinstance(state.get("latestWrite"), dict) else {}
        require(core.coerce_text(latest.get("memoryClass")) == "self_narrative", f"latest write memoryClass mismatch: {latest}", failures)
        require("vf-full-visible-teaching" in latest.get("visibleContextRefs", []), f"latest write lost visible context refs: {latest}", failures)
        event_path = workspace / core.OPERATOR_MEMORY_WRITE_EVENTS_REL
        require(event_path.exists() and bool(event_path.read_text(encoding="utf-8-sig").strip()), "memory write event log must be appended", failures)
        row = conn.execute("SELECT COUNT(*) AS count FROM memory_candidates").fetchone()
        count = int(row["count"] or 0) if row is not None else 0
        require(count >= 1, "durable memory write must flow through memory_candidates", failures)

        durable_reply = core.operator_memory_write_result_visible_answer(updated_runtime)
        require("Remembered and durably written as operator memory." in durable_reply, f"durable reply missing receipt: {durable_reply}", failures)
        require(
            not core.runtime_final_visible_answer_issues(durable_reply, runtime=updated_runtime),
            "durable receipt reply must pass final visible output gating",
            failures,
        )

        destructive_contract = core.normalize_operator_override_contract(
            {
                "overrideType": "operator_memory_write",
                "writerKey": "memory_write",
                "mustExecute": True,
                "normalizedStatements": ["Delete a memory without confirmation."],
                "writeClass": "delete_memory",
                "approvalRequired": True,
                "immediateEligible": True,
            }
        )
        destructive_result = core.apply_operator_memory_write(
            conn,
            workspace,
            destructive_contract,
            session_key="agent:main:test-memory-master",
            source_turn_id="turn-memory-master-2",
            source_ref="vf-destructive",
        )
        require(
            core.coerce_text(destructive_result.get("status")) == "PENDING_APPROVAL",
            f"destructive memory write must not auto-commit: {destructive_result}",
            failures,
        )

        verification_shadow = {
            "validation": {"status": "PASS"},
            "mainCtlDecision": {
                "primaryQuestion": "Verify ME-ANNA's name doctrine externally.",
                "candidateVisibleAnswer": "The external receipt did not substantively verify the doctrine.",
                "requiredFactsForAnswer": ["canonical_identity_spine:creator_origin_doctrine"],
                "supportingFacts": ["external_reference:receipt:extref-test"],
                "unresolvedRequiredEvidence": ["External receipt is a protection page, not substantive philology."],
            },
            "selectedEvidenceDeck": {
                "openedSurfaceIds": ["canonical_identity_spine_surface", "external_reference_surface"],
                "openedSurfaces": {
                    "external_reference_surface": {
                        "externalReferenceSurface": {
                            "facts": [
                                {
                                    "factId": "external_reference:receipt:extref-test",
                                    "text": "DuckDuckGo - Protection. Privacy. Peace of mind.",
                                }
                            ]
                        }
                    }
                },
            },
        }
        verification_contract = core.main_ctl_shadow_external_verification_memory_contract(
            verification_shadow,
            prompt_text="verify the doctrine externally",
            turn_id="turn-memory-master-3",
            session_key="agent:main:test-memory-master",
        )
        outcome_contracts = core.main_ctl_shadow_outcome_memory_contracts(
            verification_shadow,
            prompt_text="verify the doctrine externally",
            turn_id="turn-memory-master-3",
            session_key="agent:main:test-memory-master",
        )
        require(
            core.coerce_text(verification_contract.get("writeClass")) == "external_verification_outcome_memory",
            f"external verification outcome must produce a safe memory contract: {verification_contract}",
            failures,
        )
        require(
            len(outcome_contracts) == 1
            and core.coerce_text(outcome_contracts[0].get("outcomeAwarenessClass")) == "external_reference_verification",
            f"general outcome compiler must expose external verification as one outcome class: {outcome_contracts}",
            failures,
        )
        require(
            "did not substantively verify" in " ".join(verification_contract.get("normalizedStatements", [])),
            f"blocked/protection receipt must not become verified memory: {verification_contract}",
            failures,
        )
        verification_result = core.apply_operator_memory_write(
            conn,
            workspace,
            verification_contract,
            session_key="agent:main:test-memory-master",
            source_turn_id="turn-memory-master-3",
            source_ref="main_ctl_shadow:turn-memory-master-3:external_verification_outcome",
        )
        require(
            core.coerce_text(verification_result.get("status")) == "PASS",
            f"safe external verification outcome memory must commit: {verification_result}",
            failures,
        )
        turn_bundle = {
            "turnId": "turn-memory-master-4",
            "sessionKey": "agent:main:test-memory-master",
            "promptText": "verify the doctrine externally",
            "turnUnderstandingEvidence": {"mainCtlShadow": verification_shadow},
        }
        reconcile = core.reconcile_outcome_awareness_for_turn_bundle(
            conn,
            workspace,
            turn_bundle,
            prompt_text="verify the doctrine externally",
            turn_id="turn-memory-master-4",
            session_key="agent:main:test-memory-master",
            source_ref="main_ctl_shadow:turn-memory-master-4:external_verification_outcome",
        )
        reconciled_bundle = reconcile.get("turnStateBundle") if isinstance(reconcile.get("turnStateBundle"), dict) else {}
        require(
            core.coerce_text(reconcile.get("status")) == "PASS",
            f"late outcome-awareness reconcile must pass: {reconcile}",
            failures,
        )
        require(
            any(
                isinstance(item, dict)
                and core.coerce_text(item.get("writerKey")) == "memory_write"
                and core.coerce_text(item.get("writeClass")) == "external_verification_outcome_memory"
                for item in reconciled_bundle.get("operatorWriteResults", [])
            ),
            f"late reconcile must persist memory write result into turn bundle: {reconciled_bundle}",
            failures,
        )
        require(
            bool(reconciled_bundle.get("outcomeAwarenessRecord")),
            f"late reconcile must persist outcome awareness record: {reconciled_bundle}",
            failures,
        )

        # JSON serialization catches accidental non-serializable write records.
        json.dumps(updated_runtime, ensure_ascii=True, sort_keys=True)
    finally:
        if conn is not None:
            conn.close()
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL memory_master_control_selftest\n- " + "\n- ".join(failures))
    print("PASS memory_master_control_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
