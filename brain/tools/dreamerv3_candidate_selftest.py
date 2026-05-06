#!/usr/bin/env python3
"""Focused proof for P24 DreamerV3-style candidate evidence."""

from __future__ import annotations

import copy
import json
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_dreamerv3_candidate as candidate
import me_anna_organ_surface_catalog as catalog
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(root: pathlib.Path, rel: str, payload: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def fixture_root() -> pathlib.Path:
    root = pathlib.Path(tempfile.mkdtemp(prefix="dreamerv3-candidate-"))
    traces = {}
    for idx in range(14):
        trace_id = f"trace-{idx}"
        traces[f"turn-{idx}"] = {
            "traceId": trace_id,
            "createdAt": f"2026-05-03T10:{idx:02d}:00Z",
            "surfaceRefs": [f"surface:{idx}"],
            "actionTrace": {
                "actions": [
                    {
                        "action": "answer" if idx % 2 else "open_surface",
                        "actionKind": "answer" if idx % 2 else "open_surface",
                        "surfaceIds": ["dreamer_lite_rollout_surface"] if idx % 2 == 0 else [],
                    }
                ]
            },
            "validationTrace": {
                "visibleValidation": "PASS",
                "shadowValidation": "PASS",
                "universalValidation": "PASS",
                "receiptRefs": [f"delivery:{idx}"],
            },
            "outcomeTrace": {
                "outcomeClass": "delivered" if idx % 3 else "validated_pass",
                "outcomeRefs": [f"outcome:{idx}"],
            },
            "temporalPriorFeatureVector": {
                "recurrenceKey": f"recurrence:{idx % 4}",
                "dtSeconds": 60 + idx,
            },
            "worldModelTuple": {
                "stateRefs": [f"state:{idx}"],
                "expectedOutcomeClass": "answer_delivery",
                "expectedOutcome": "Answer should validate and deliver.",
            },
        }
    write_json(
        root,
        r"brain\_state\lifecycle\turn-experience-trace-state.json",
        {
            "kind": "TurnExperienceTraceState",
            "available": True,
            "latestTrace": traces["turn-13"],
            "byTurnId": traces,
            "recentTraces": list(traces.values())[-8:],
        },
    )
    rollout = {
        "kind": "WorldModelRolloutTrace",
        "rolloutId": "dreamer-lite-test",
        "sourceRefs": ["hermes_donor:hermes-test"],
        "sourceKinds": ["hermes_donor"],
        "candidateAction": {"action": "evaluate_donor_candidate", "sourceRef": "hermes_donor:hermes-test"},
        "candidateDisposition": "evaluate",
        "stateRefs": ["state:hermes-test"],
        "temporalPriorRefs": ["temporal_prior:prior-test"],
        "expectedOutcomeClass": "donor_candidate_evaluation",
        "expectedOutcome": "Evaluate donor candidate without executing it.",
        "observedOutcomeRefs": ["outcome:hermes-test"],
        "observedOutcomeStatus": "observed_evidence_attached",
        "uncertainty": 0.42,
        "lastUpdatedAt": "2026-05-03T10:20:00Z",
        "activatesDreamerV3": False,
    }
    write_json(
        root,
        r"brain\_state\lifecycle\dreamer-lite-rollouts-state.json",
        {
            "kind": "DreamerLiteRolloutState",
            "available": True,
            "rolloutsByKey": {"rollout-key": rollout},
            "recentRollouts": [{"dedupeKey": "rollout-key", "rolloutId": "dreamer-lite-test"}],
        },
    )
    write_json(
        root,
        r"brain\_state\lifecycle\temporal-priors-state.json",
        {
            "kind": "TemporalPriorCompilerState",
            "available": True,
            "priorsByKey": {
                "prior-key": {
                    "priorId": "prior-test",
                    "recurrenceKey": "recurrence:hermes",
                    "dtSeconds": 120,
                    "lastSeenAt": "2026-05-03T10:20:00Z",
                }
            },
        },
    )
    write_json(
        root,
        r"brain\_state\lifecycle\outcome-awareness-state.json",
        {
            "kind": "OutcomeAwarenessState",
            "available": True,
            "recentOutcomes": [
                {
                    "outcomeId": "hermes-test",
                    "sourceRefs": ["hermes_donor:hermes-test"],
                    "outcomeClass": "observed_no_execution",
                    "summary": "Hermes candidate remained evidence-only.",
                }
            ],
        },
    )
    write_json(
        root,
        r"brain\_state\lifecycle\proposal-candidates-state.json",
        {
            "kind": "ProposalCompilerState",
            "available": True,
            "candidatesByDedupeKey": {
                "proposal-key": {
                    "proposalId": "prop-test",
                    "status": "needs_evaluation",
                    "candidateUpdateKind": "surface_repair",
                    "sourceTraceRefs": [{"traceId": "trace-1"}],
                }
            },
        },
    )
    write_json(
        root,
        r"brain\_state\lifecycle\evaluation-plans-state.json",
        {
            "kind": "EvaluationPlanState",
            "available": True,
            "plansByKey": {
                "eval-key": {
                    "evaluationPlanId": "eval-test",
                    "status": "proof_passed",
                    "sourceRefs": ["proposal_candidate:prop-test"],
                }
            },
        },
    )
    write_json(
        root,
        r"brain\_state\lifecycle\commit-decisions-state.json",
        {
            "kind": "CommitDecisionState",
            "available": True,
            "decisionsByKey": {
                "commit-key": {
                    "commitDecisionId": "commit-test",
                    "decision": "deferred_needs_more_proof",
                    "status": "deferred",
                    "sourceRefs": ["evaluation_plan:eval-test"],
                }
            },
        },
    )
    write_json(
        root,
        r"brain\_state\lifecycle\operator-evolution-contracts-state.json",
        {
            "kind": "OperatorEvolutionContractState",
            "available": True,
            "contractsByKey": {
                "contract-key": {
                    "contractId": "opev-test",
                    "status": "ready_for_evaluation",
                    "experimentKind": "sandbox_probe",
                    "sourceRefs": ["commit_decision:commit-test"],
                }
            },
        },
    )
    write_json(
        root,
        r"brain\_state\lifecycle\hermes-donor-registry-state.json",
        {
            "kind": "HermesDonorRegistryState",
            "available": True,
            "recordsByDedupeKey": {
                "hermes-key": {
                    "recordId": "hermes-test",
                    "recordKind": "donor_skill_candidate",
                    "status": "candidate_only",
                    "sourceRefs": ["donor_doc:test"],
                }
            },
        },
    )
    return root


def main() -> int:
    failures: list[str] = []
    root = fixture_root()
    insufficient_root = pathlib.Path(tempfile.mkdtemp(prefix="dreamerv3-insufficient-"))
    dirty_root = pathlib.Path(tempfile.mkdtemp(prefix="dreamerv3-dirty-"))
    try:
        original_rollout_state = json.loads((root / r"brain\_state\lifecycle\dreamer-lite-rollouts-state.json").read_text(encoding="utf-8"))
        result = candidate.compile_candidate_dataset(root, compiled_at="2026-05-03T10:30:00Z")
        require(result.get("status") == "PASS", f"compile must pass: {result}", failures)
        require(result.get("activatesDreamerV3") is False, f"P24 must not activate DreamerV3: {result}", failures)
        require(result.get("activatesLearnedWorldModel") is False, f"P24 must not activate learned world model: {result}", failures)
        require(result.get("activatesNeuralCfC") is False, f"P24 must not activate neural CfC: {result}", failures)
        dataset = result.get("dataset") if isinstance(result.get("dataset"), dict) else {}
        evaluation = result.get("evaluation") if isinstance(result.get("evaluation"), dict) else {}
        examples = dataset.get("examplesByKey") if isinstance(dataset.get("examplesByKey"), dict) else {}
        require(len(examples) >= 12, f"dataset should compile P15-P23 examples: {len(examples)}", failures)
        require(dataset.get("datasetVersion") == candidate.DREAMERV3_CANDIDATE_SCHEMA_VERSION, f"dataset version mismatch: {dataset}", failures)
        quality_counts = dataset.get("qualityCounts") if isinstance(dataset.get("qualityCounts"), dict) else {}
        require(quality_counts.get(candidate.QUALITY_OBSERVED_TRANSITION, 0) >= 12, f"turn traces should become observed transitions: {quality_counts}", failures)
        require(quality_counts.get(candidate.QUALITY_EXPECTED_VS_OBSERVED_ROLLOUT, 0) >= 1, f"P23 rollout should become expected-vs-observed rollout: {quality_counts}", failures)
        require(quality_counts.get(candidate.QUALITY_CONTEXT_SNAPSHOT, 0) >= 1, f"lifecycle context should become context snapshots, not dirty labels: {quality_counts}", failures)
        require(evaluation.get("readinessStatus") in {candidate.STATUS_BASELINE_EVALUATED, candidate.STATUS_READY_FOR_OFFLINE_EVAL}, f"fixture should be ready for baseline/offline eval: {evaluation}", failures)
        require(evaluation.get("modelTrainingStatus") == candidate.STATUS_NOT_READY_FOR_TRAINING, f"P24 must not be training-ready: {evaluation}", failures)
        require((evaluation.get("metrics") or {}).get("baselineComparableCount", 0) >= 1, f"P23 expected-vs-observed rollout should be baseline-comparable: {evaluation}", failures)
        p25_readiness = evaluation.get("p25NeuralCfCReadiness") if isinstance(evaluation.get("p25NeuralCfCReadiness"), dict) else {}
        require(p25_readiness.get("status") == candidate.STATUS_BLOCKED_INSUFFICIENT_DATA, f"P25 must remain blocked until enough clean tuples exist: {p25_readiness}", failures)
        rollout_after = json.loads((root / r"brain\_state\lifecycle\dreamer-lite-rollouts-state.json").read_text(encoding="utf-8"))
        require(rollout_after == original_rollout_state, "P24 compile must not mutate P23 rollout state", failures)

        surface = candidate.surface_payload({"workspace": str(root)})
        require(surface.get("surfaceId") == "dreamerv3_candidate_surface", f"surface id mismatch: {surface}", failures)
        fact_ids = {fact.get("factId") for fact in surface.get("facts", []) if isinstance(fact, dict)}
        require("dreamerv3_candidate:latest" in fact_ids, f"surface must expose latest fact: {fact_ids}", failures)
        require("dreamerv3_candidate:authority_boundary" in fact_ids, f"surface must expose authority boundary: {fact_ids}", failures)
        require("dreamerv3_candidate:p25_neural_cfc_readiness" in fact_ids, f"surface must expose P25 readiness fact: {fact_ids}", failures)
        surface_text = json.dumps(surface, ensure_ascii=True, sort_keys=True)
        require("raw_prompts" in surface_text and "full_examples_by_key" in surface_text, f"surface must omit raw/heavy payload refs: {surface.get('omittedRefs')}", failures)
        require("trace-0" not in surface_text or "recentExamples" in surface_text, "surface must expose compact summaries only", failures)

        opened = catalog.open_surface({"workspace": str(root), "sourceCatalog": {"workspace": str(root)}}, "dreamerv3_candidate_surface") or {}
        wrapped = opened.get("dreamerv3CandidateSurface") if isinstance(opened.get("dreamerv3CandidateSurface"), dict) else {}
        require(wrapped.get("surfaceId") == "dreamerv3_candidate_surface", f"catalog opener must wrap P24 surface: {opened}", failures)
        missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["dreamerv3_candidate:readiness_status"]}, {"openedSurfaceIds": []})
        require("open_more_required:dreamerv3_candidate_surface" in missing, f"P24 fact refs must require P24 surface: {missing}", failures)
        p24_request = surfaces.build_surface_open_request(
            {
                "semanticOwner": "main_ctl",
                "surfaceOpenRequestExplicit": True,
                "surfaceOpenRequest": {"surfaceIds": ["source_catalog_surface", "dreamerv3_candidate_surface"]},
                "evidenceRequests": [
                    {"allowedSources": ["source_catalog_surface"], "requiredForCommit": True},
                    {"allowedSources": ["dreamerv3_candidate_surface"], "requiredForCommit": True},
                    {
                        "allowedSources": ["dreamer_lite_rollout_surface", "temporal_prior_surface"],
                        "requiredForCommit": False,
                        "optionalForVisibleAnswer": True,
                    },
                ],
            },
            base_deck={"workspace": str(root), "sourceCatalog": {"workspace": str(root)}},
        )
        require(
            p24_request.get("surfaceIds") == ["source_catalog_surface", "dreamerv3_candidate_surface"],
            f"explicit P24 surface request must not open optional rollout/prior context by default: {p24_request}",
            failures,
        )

        write_json(
            insufficient_root,
            r"brain\_state\lifecycle\turn-experience-trace-state.json",
            {
                "latestTrace": {
                    "traceId": "single",
                    "actionTrace": {"actions": [{"action": "answer"}]},
                    "outcomeTrace": {"outcomeClass": "delivered", "outcomeRefs": ["delivery:single"]},
                }
            },
        )
        insufficient = candidate.compile_candidate_dataset(insufficient_root, compiled_at="2026-05-03T11:00:00Z")
        require(insufficient.get("readinessStatus") == candidate.STATUS_BLOCKED_INSUFFICIENT_DATA, f"insufficient data must block: {insufficient}", failures)

        dirty_examples = {
            f"turn-{idx}": {
                "traceId": f"dirty-{idx}",
                "outcomeTrace": {"outcomeClass": "delivered_without_action_descriptor"},
            }
            for idx in range(16)
        }
        write_json(dirty_root, r"brain\_state\lifecycle\turn-experience-trace-state.json", {"byTurnId": dirty_examples})
        dirty = candidate.compile_candidate_dataset(dirty_root, compiled_at="2026-05-03T11:05:00Z")
        require(dirty.get("readinessStatus") == candidate.STATUS_BLOCKED_DIRTY_LABELS, f"dirty labels must block: {dirty}", failures)
        dirty_dataset = dirty.get("dataset") if isinstance(dirty.get("dataset"), dict) else {}
        dirty_quality = dirty_dataset.get("qualityCounts") if isinstance(dirty_dataset.get("qualityCounts"), dict) else {}
        require(dirty_quality.get(candidate.QUALITY_DIRTY_MISSING_REQUIRED_ACTION, 0) >= 12, f"missing required actions must be dirty: {dirty_quality}", failures)

        context_root = pathlib.Path(tempfile.mkdtemp(prefix="dreamerv3-context-"))
        try:
            write_json(
                context_root,
                r"brain\_state\lifecycle\context-attention-state.json",
                {
                    "latestDecision": {
                        "decisionId": "ctx-only",
                        "status": "recorded",
                        "sourceRefs": ["turn:ctx-only"],
                        "evidenceRefs": ["surface:ctx"],
                    }
                },
            )
            context = candidate.compile_candidate_dataset(context_root, compiled_at="2026-05-03T11:10:00Z")
            context_dataset = context.get("dataset") if isinstance(context.get("dataset"), dict) else {}
            context_quality = context_dataset.get("qualityCounts") if isinstance(context_dataset.get("qualityCounts"), dict) else {}
            require(context_quality.get(candidate.QUALITY_CONTEXT_SNAPSHOT, 0) >= 1, f"context-only records must be context snapshots: {context_quality}", failures)
            require(not any(str(key).startswith("dirty_") for key in context_quality), f"context-only records must not become dirty training labels: {context_quality}", failures)
        finally:
            shutil.rmtree(context_root, ignore_errors=True)

        if failures:
            print("FAIL dreamerv3_candidate_selftest")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS dreamerv3_candidate_selftest")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(insufficient_root, ignore_errors=True)
        shutil.rmtree(dirty_root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
