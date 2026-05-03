#!/usr/bin/env python3
"""Focused proof for P23 Dreamer-Lite rollout traces."""

from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_dreamer_lite_rollout as dreamer
import me_anna_organ_surface_catalog as catalog
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(root: pathlib.Path, rel: str, payload: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    temp_root = pathlib.Path(tempfile.mkdtemp(prefix="dreamer-lite-rollout-"))
    try:
        write_json(
            temp_root,
            r"brain\_state\lifecycle\temporal-priors-state.json",
            {
                "kind": "TemporalPriorCompilerState",
                "schemaVersion": "p21.temporal_prior_compiler.v1",
                "available": True,
                "latestPriorIds": ["temporal-prior-test"],
                "priorsByKey": {
                    "prior-key": {
                        "priorId": "temporal-prior-test",
                        "recurrenceKey": "hermes:donor:test",
                        "lastSeenAt": "2026-05-03T10:00:00Z",
                        "dtSeconds": 120,
                    }
                },
            },
        )
        write_json(
            temp_root,
            r"brain\_state\lifecycle\hermes-donor-registry-state.json",
            {
                "kind": "HermesDonorRegistryState",
                "schemaVersion": "p22.hermes_donor_registry.v1",
                "available": True,
                "lastUpdatedAt": "2026-05-03T10:01:00Z",
                "recentRecords": [
                    {
                        "dedupeKey": "hermes-key",
                        "recordId": "hermes-test",
                        "recordKind": "donor_skill_candidate",
                        "mechanismType": "trajectory_pattern",
                        "status": "candidate_only",
                        "lastObservedAt": "2026-05-03T10:01:00Z",
                    }
                ],
                "recordsByDedupeKey": {
                    "hermes-key": {
                        "recordId": "hermes-test",
                        "dedupeKey": "hermes-key",
                        "recordKind": "donor_skill_candidate",
                        "mechanismType": "trajectory_pattern",
                        "status": "candidate_only",
                        "riskTier": "medium",
                        "lastObservedAt": "2026-05-03T10:01:00Z",
                        "sourceRefs": ["donor_doc:test"],
                        "forbiddenScope": ["execute_donor_skill", "mutate_code"],
                        "downstreamHooks": {
                            "dreamerLite": {
                                "activatesWorldModel": False,
                                "candidateAction": {
                                    "action": "evaluate_donor_candidate",
                                    "recordKind": "donor_skill_candidate",
                                    "sourceRef": "hermes_donor:hermes-test",
                                },
                            }
                        },
                    }
                },
            },
        )
        write_json(
            temp_root,
            r"brain\_state\lifecycle\proposal-candidates-state.json",
            {
                "kind": "ProposalCompilerState",
                "schemaVersion": "p16.proposal_compiler.v1",
                "available": True,
                "candidatesByDedupeKey": {
                    "proposal-key": {
                        "proposalId": "prop-test",
                        "status": "needs_evaluation",
                        "candidateUpdateKind": "surface_requirement_reconciliation",
                        "targetModule": "surface_opening",
                        "targetSurface": "dreamer_lite_rollout_surface",
                        "failureClass": "missing_required_surface",
                        "riskTier": "medium",
                        "recurrenceKey": "proposal:surface:test",
                        "lastObservedAt": "2026-05-03T10:02:00Z",
                        "sourceTraceRefs": [{"traceId": "trace-test", "turnId": "turn-test"}],
                        "futureBacktraceSlots": {
                            "dreamerLite": {
                                "candidateAction": {
                                    "action": "evaluate_proposal",
                                    "candidateUpdateKind": "surface_requirement_reconciliation",
                                    "targetModule": "surface_opening",
                                },
                                "worldModelTupleRef": "WorldModelTuple",
                            },
                            "temporalPrior": {
                                "recurrenceKey": "proposal:surface:test",
                                "salience": 0.4,
                            },
                        },
                    }
                },
            },
        )
        write_json(
            temp_root,
            r"brain\_state\lifecycle\operator-evolution-contracts-state.json",
            {
                "kind": "OperatorEvolutionContractState",
                "available": True,
                "contractsByKey": {
                    "contract-key": {
                        "contractId": "opev-test",
                        "experimentKind": "sandbox_probe",
                        "status": "ready_for_evaluation",
                        "sourceRefs": ["turn:contract-test"],
                        "futureBacktraceSlots": {
                            "p23DreamerLite": {
                                "experimentKind": "sandbox_probe",
                                "stateActionOutcomeTupleRefs": [],
                            }
                        },
                    }
                },
            },
        )
        write_json(
            temp_root,
            r"brain\_state\lifecycle\outcome-awareness-state.json",
            {
                "kind": "OutcomeAwarenessState",
                "available": True,
                "recentOutcomes": [
                    {
                        "outcomeId": "outcome-test",
                        "sourceRefs": ["hermes_donor:hermes-test"],
                        "outcomeClass": "observed_no_execution",
                        "summary": "Hermes donor candidate was observed without execution.",
                    }
                ],
            },
        )
        write_json(
            temp_root,
            r"brain\_state\body\headvoice_dreamer_legacy.json",
            {
                "kind": "old_headvoice_dreamer",
                "shouldNotBecomeP23Owner": True,
            },
        )

        result = dreamer.compile_rollouts(temp_root, compiled_at="2026-05-03T10:03:00Z")
        require(result.get("status") == "PASS", f"compile must pass: {result}", failures)
        rollouts = result.get("rollouts") if isinstance(result.get("rollouts"), list) else []
        require(len(rollouts) >= 3, f"P16/P19/P22 sources should compile rollout traces: {rollouts}", failures)
        hermes_rollout = next((item for item in rollouts if "hermes_donor" in (item.get("sourceKinds") or [])), {})
        require(hermes_rollout, f"Hermes donor candidate should compile a rollout: {rollouts}", failures)
        require(hermes_rollout.get("activatesWorldModel") is False, f"rollout must not activate world model: {hermes_rollout}", failures)
        require(hermes_rollout.get("activatesDreamerV3") is False, f"rollout must not activate DreamerV3: {hermes_rollout}", failures)
        require(hermes_rollout.get("activatesNeuralCfC") is False, f"rollout must not activate neural CfC: {hermes_rollout}", failures)
        require(hermes_rollout.get("mayExecuteAction") is False, f"rollout must not execute actions: {hermes_rollout}", failures)
        require("temporal_prior:" in " ".join(hermes_rollout.get("temporalPriorRefs") or []), f"rollout must carry temporal prior refs: {hermes_rollout}", failures)
        require(hermes_rollout.get("expectedOutcome"), f"rollout must carry expected outcome: {hermes_rollout}", failures)
        require(hermes_rollout.get("uncertainty") is not None, f"rollout must carry uncertainty: {hermes_rollout}", failures)
        require(hermes_rollout.get("observedOutcomeRefs"), f"observed outcome refs should attach without mutating source candidate: {hermes_rollout}", failures)

        second = dreamer.compile_rollouts(temp_root, compiled_at="2026-05-03T10:04:00Z")
        first_keys = set((result.get("state") or {}).get("rolloutsByKey") or {})
        second_keys = set((second.get("state") or {}).get("rolloutsByKey") or {})
        require(first_keys == second_keys, f"repeated compile must dedupe by rollout key: {first_keys} vs {second_keys}", failures)

        surface = dreamer.surface_payload({"workspace": str(temp_root)})
        require(surface.get("surfaceId") == "dreamer_lite_rollout_surface", f"surface id mismatch: {surface}", failures)
        fact_ids = {fact.get("factId") for fact in surface.get("facts", []) if isinstance(fact, dict)}
        require("dreamer_lite:latest" in fact_ids, f"surface must expose latest fact: {fact_ids}", failures)
        require("dreamer_lite:authority_boundary" in fact_ids, f"surface must expose authority fact: {fact_ids}", failures)
        require("hermes_donor" in (surface.get("latestRollout") or {}).get("sourceKinds", []), f"candidate rollouts should outrank passive turn traces in compact readback: {surface.get('latestRollout')}", failures)
        surface_text = json.dumps(surface, ensure_ascii=True, sort_keys=True)
        require("headvoice_dreamer" not in surface_text, "old headvoice dreamer artifacts must not become P23 owner or surface payload", failures)
        require(any("raw_prompts" in str(item) for item in surface.get("omittedRefs", [])), f"surface must omit raw prompts/logs: {surface.get('omittedRefs')}", failures)

        opened = catalog.open_surface({"workspace": str(temp_root), "sourceCatalog": {"workspace": str(temp_root)}}, "dreamer_lite_rollout_surface") or {}
        wrapped = opened.get("dreamerLiteRolloutSurface") if isinstance(opened.get("dreamerLiteRolloutSurface"), dict) else {}
        require(wrapped.get("surfaceId") == "dreamer_lite_rollout_surface", f"catalog opener must wrap Dreamer-Lite surface: {opened}", failures)
        missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["dreamer_lite:latest"]}, {"openedSurfaceIds": []})
        require("open_more_required:dreamer_lite_rollout_surface" in missing, f"dreamer_lite facts must require surface: {missing}", failures)

        if failures:
            print("FAIL dreamer_lite_rollout_selftest")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS dreamer_lite_rollout_selftest")
        return 0
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
