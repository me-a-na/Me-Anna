#!/usr/bin/env python3
"""Controller-owned organ/function surface catalog for ME-ANNA.

The catalog is evidence routing metadata. It does not own semantic meaning,
speech, or write authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json

import me_anna_external_reference
import me_anna_browser_surface
import me_anna_commit_decision
import me_anna_context_attention
import me_anna_direct_deliver_reconcile
import me_anna_evaluation_plan
import me_anna_external_action_contract
import me_anna_hermes_donor_registry
import me_anna_imaginarium_mode
import me_anna_dreamer_lite_rollout
import me_anna_dreamerv3_candidate
import me_anna_operator_evolution_contract
import me_anna_outcome_awareness
import me_anna_openclaw_workbench_task_env
import me_anna_proposal_compiler
import me_anna_source_catalog
import me_anna_temporal_prior_compiler
import me_anna_turn_experience_trace
import me_anna_workbench_trajectory


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]

VALID_STATUSES = {
    "catalogued_only",
    "openable_compact",
    "blocked_missing_adapter",
    "future_requires_approval",
}

FIRST_BATCH_SURFACES = {
    "body_runtime_surface",
    "sensorium_surface",
    "subjective_state_surface",
    "awareness_router_surface",
    "architect_mind_surface",
    "mission_arbitration_surface",
    "continuity_spine_surface",
}

READ_ONLY_MASTER_SURFACES = {
    "external_reference_surface",
}

TRACE_SURFACES = {
    "prediction_trace_surface",
    "attention_trace_surface",
    "turn_experience_trace_surface",
}

PROPOSAL_SURFACES = {
    "proposal_candidates_surface",
}

WORKBENCH_SURFACES = {
    "openclaw_workbench_task_surface",
    "workbench_trajectory_surface",
}

EVALUATION_SURFACES = {
    "evaluation_plan_surface",
}

COMMIT_DECISION_SURFACES = {
    "commit_decision_surface",
}

OPERATOR_EVOLUTION_SURFACES = {
    "operator_evolution_contract_surface",
}

CONTEXT_ATTENTION_SURFACES = {
    "context_attention_surface",
}

IMAGINARIUM_SURFACES = {
    "imaginarium_trace_surface",
}

TEMPORAL_PRIOR_SURFACES = {
    "temporal_prior_surface",
}
# Compatibility alias for pre-rename selftests/callers.
CFC_TEMPORAL_SURFACES = TEMPORAL_PRIOR_SURFACES

HERMES_DONOR_SURFACES = {
    "hermes_donor_surface",
}

DREAMER_LITE_SURFACES = {
    "dreamer_lite_rollout_surface",
}

DREAMERV3_CANDIDATE_SURFACES = {
    "dreamerv3_candidate_surface",
}

BROWSER_SURFACES = {
    "browser_surface",
}

EXTERNAL_ACTION_SURFACES = {
    "external_action_surface",
}

DELIVERY_RECEIPT_SURFACES = {
    "delivery_receipt_surface",
}

SOURCE_CATALOG_SURFACES = {
    "source_catalog_surface",
}

COMPACT_IDENTITY_SURFACES = {
    "canonical_identity_spine_surface",
}

OUTCOME_AWARENESS_SURFACES = {
    "outcome_awareness_surface",
}

SURFACE_WRAPPER_KEYS = {
    "canonical_identity_spine_surface": "canonicalIdentitySpineSurface",
    "external_reference_surface": "externalReferenceSurface",
    "outcome_awareness_surface": "outcomeAwarenessSurface",
    "prediction_trace_surface": "predictionTraceSurface",
    "attention_trace_surface": "attentionTraceSurface",
    "turn_experience_trace_surface": "turnExperienceTraceSurface",
    "proposal_candidates_surface": "proposalCandidatesSurface",
    "openclaw_workbench_task_surface": "openclawWorkbenchTaskSurface",
    "workbench_trajectory_surface": "workbenchTrajectorySurface",
    "evaluation_plan_surface": "evaluationPlanSurface",
    "commit_decision_surface": "commitDecisionSurface",
    "operator_evolution_contract_surface": "operatorEvolutionContractSurface",
    "context_attention_surface": "contextAttentionSurface",
    "imaginarium_trace_surface": "imaginariumTraceSurface",
    "temporal_prior_surface": "temporalPriorSurface",
    "hermes_donor_surface": "hermesDonorSurface",
    "dreamer_lite_rollout_surface": "dreamerLiteRolloutSurface",
    "dreamerv3_candidate_surface": "dreamerv3CandidateSurface",
    "browser_surface": "browserSurface",
    "external_action_surface": "externalActionSurface",
    "delivery_receipt_surface": "deliveryReceiptSurface",
    "source_catalog_surface": "sourceCatalogSurface",
    "body_runtime_surface": "bodyRuntimeSurface",
    "sensorium_surface": "sensoriumSurface",
    "subjective_state_surface": "subjectiveStateSurface",
    "awareness_router_surface": "awarenessRouterSurface",
    "architect_mind_surface": "architectMindSurface",
    "mission_arbitration_surface": "missionArbitrationSurface",
    "continuity_spine_surface": "continuitySpineSurface",
}

FACT_PREFIX_TO_SURFACE = {
    "canonical_identity_spine": "canonical_identity_spine_surface",
    "external_reference": "external_reference_surface",
    "outcome_awareness": "outcome_awareness_surface",
    "prediction_trace": "prediction_trace_surface",
    "attention_trace": "attention_trace_surface",
    "turn_experience_trace": "turn_experience_trace_surface",
    "proposal_candidates": "proposal_candidates_surface",
    "openclaw_workbench_task": "openclaw_workbench_task_surface",
    "workbench_task": "openclaw_workbench_task_surface",
    "workbench_trajectory": "workbench_trajectory_surface",
    "evaluation_plan": "evaluation_plan_surface",
    "commit_decision": "commit_decision_surface",
    "operator_evolution_contract": "operator_evolution_contract_surface",
    "context_attention": "context_attention_surface",
    "imaginarium_trace": "imaginarium_trace_surface",
    "temporal_prior": "temporal_prior_surface",
    "cfc_temporal": "temporal_prior_surface",
    "hermes_donor": "hermes_donor_surface",
    "dreamer_lite": "dreamer_lite_rollout_surface",
    "world_model_rollout": "dreamer_lite_rollout_surface",
    "dreamerv3_candidate": "dreamerv3_candidate_surface",
    "world_model_candidate": "dreamerv3_candidate_surface",
    "browser": "browser_surface",
    "external_action": "external_action_surface",
    "delivery_receipt": "delivery_receipt_surface",
    "source_catalog": "source_catalog_surface",
    "body_runtime": "body_runtime_surface",
    "sensorium": "sensorium_surface",
    "subjective_state": "subjective_state_surface",
    "awareness_router": "awareness_router_surface",
    "architect_mind": "architect_mind_surface",
    "mission_arbitration": "mission_arbitration_surface",
    "continuity_spine": "continuity_spine_surface",
}


@dataclass(frozen=True)
class OrganSurfaceSpec:
    surface_id: str
    title: str
    organ_ids: tuple[str, ...]
    kind: str
    authority: str
    status: str
    batch: str
    source_state_refs: tuple[str, ...]
    truth_owner: str
    default_open_policy: str
    token_cap: int
    freshness_policy: str
    claim_boundary: str
    summary: str


def rel(*parts: str) -> str:
    return str(Path(*parts))


SURFACE_SPECS: tuple[OrganSurfaceSpec, ...] = (
    OrganSurfaceSpec(
        "canonical_identity_spine_surface",
        "Canonical Identity Spine",
        ("main_ctl", "canonical_self_inventory"),
        "truth_surface_compact",
        "controller_self_evidence_only",
        "openable_compact",
        "phase15_identity_diet",
        (
            rel("brain", "_state", "lifecycle", "canonical-self-inventory.json"),
            rel("brain", "config", "me_anna_self_doctrine_registry.json"),
        ),
        "canonical_self_inventory",
        "open_only_on_main_ctl_request",
        1800,
        "current_inventory",
        "Canonical identity spine supports compact name/self-presentation/name-doctrine claims; broad selfhood/organs/topology still require full canonical inventory.",
        "Compact display name, self-handle, name doctrine, creator-origin doctrine, and external-verification boundary evidence.",
    ),
    OrganSurfaceSpec(
        "external_reference_surface",
        "External Reference Verification",
        ("external_reference",),
        "external_reference",
        "read_only_evidence_only",
        "openable_compact",
        "phase14_external_reference",
        (
            rel("brain", "_state", "lifecycle", "external-reference-receipts.jsonl"),
            rel("brain", "_state", "lifecycle", "external-reference-state.json"),
        ),
        "external_reference_receipts",
        "open_only_on_main_ctl_request",
        8000,
        "per_source",
        "External references are read-only source receipts; they do not authorize external writes/actions.",
        "Read-only external-source/internet verification receipts.",
    ),
    OrganSurfaceSpec(
        "outcome_awareness_surface",
        "Outcome Awareness",
        ("main_ctl", "outcome_awareness_compiler"),
        "metacognitive_trace_surface",
        "controller_evidence_only",
        "openable_compact",
        "phase15_outcome_awareness",
        (
            rel("brain", "_state", "lifecycle", "outcome-awareness-state.json"),
            rel("brain", "_state", "lifecycle", "outcome-awareness-events.jsonl"),
        ),
        "outcome_awareness_compiler",
        "open_only_on_main_ctl_request",
        2400,
        "latest_outcome",
        "Outcome awareness records what the controller knows happened after a turn/action; it cannot own speech, semantic meaning, memory, doctrine, or action authority.",
        "Compact latest outcome status, validation/write/delivery refs, external-verification status, and metacognitive boundary evidence.",
    ),
    OrganSurfaceSpec(
        "prediction_trace_surface",
        "Prediction Trace",
        ("main_ctl", "trace_compiler"),
        "trace_surface",
        "evidence_only",
        "openable_compact",
        "phase15_trace_foundation",
        (
            rel("brain", "_state", "lifecycle", "turn-experience-trace-state.json"),
            rel("brain", "_state", "lifecycle", "turn-experience-traces.jsonl"),
        ),
        "turn_experience_trace_compiler",
        "open_only_on_main_ctl_request",
        2200,
        "latest_trace",
        "Prediction traces explain controller expectations and validation errors; they do not own semantics or mutate behavior.",
        "Compact record of predicted intent, referents, surfaces, answer source, validation outcome, and repair/update candidates.",
    ),
    OrganSurfaceSpec(
        "attention_trace_surface",
        "Attention Trace",
        ("main_ctl", "trace_compiler"),
        "trace_surface",
        "evidence_only",
        "openable_compact",
        "phase15_trace_foundation",
        (
            rel("brain", "_state", "lifecycle", "turn-experience-trace-state.json"),
            rel("brain", "_state", "lifecycle", "turn-experience-traces.jsonl"),
        ),
        "turn_experience_trace_compiler",
        "open_only_on_main_ctl_request",
        2200,
        "latest_trace",
        "Attention traces explain selected organs/surfaces/depth; they do not decide final speech or widen organ authority.",
        "Compact record of selected self domains, organs, WHAT tags, graph nodes, opened surfaces, skipped surfaces, and attention outcome.",
    ),
    OrganSurfaceSpec(
        "turn_experience_trace_surface",
        "Turn Experience Trace",
        ("main_ctl", "trace_compiler"),
        "trace_surface",
        "evidence_only",
        "openable_compact",
        "phase15_trace_foundation",
        (
            rel("brain", "_state", "lifecycle", "turn-experience-trace-state.json"),
            rel("brain", "_state", "lifecycle", "turn-experience-traces.jsonl"),
        ),
        "turn_experience_trace_compiler",
        "open_only_on_main_ctl_request",
        3200,
        "latest_trace",
        "Turn experience traces are evidence-only; future slots are inert and cannot activate learning, commits, rollback, CFC, Imaginarium, or world-model behavior.",
        "Compact state/action/outcome envelope for future ProposalCompiler, EvaluationPlan, CommitDecision, CFC, Imaginarium, Dreamer-lite, and DreamerV3-style learning.",
    ),
    OrganSurfaceSpec("backvoice_advisory_surface", "Backvoice Advisory", ("backvoice",), "organ_advisory", "advisory_evidence_only", "catalogued_only", "future_reflection", (rel("brain", "_state", "lifecycle", "backvoice-consult-state.json"),), "backvoice_advisory_state", "open_only_when_adapter_proven", 5000, "latest_consult", "Backvoice may advise only; Main/CTL remains speaker and executor.", "Backvoice consult request/reply/advisory status."),
    OrganSurfaceSpec("dream_trace_surface", "Dream Trace", ("idle", "dream"), "reflection_trace", "evidence_only", "catalogued_only", "future_reflection", (rel("brain", "_state", "lifecycle", "dream-state.json"),), "dream_trace_state", "open_only_when_adapter_proven", 5000, "latest_trace", "Dream traces are imaginative/reflection evidence, not committed truth.", "Dream cognition traces."),
    OrganSurfaceSpec("imaginative_reflection_surface", "Imaginative Reflection", ("idle", "curiosity"), "reflection_trace", "evidence_only", "catalogued_only", "future_reflection", (rel("brain", "_state", "lifecycle", "idle-cognition-state.json"),), "idle_reflection_state", "open_only_when_adapter_proven", 5000, "latest_trace", "Imaginative reflection is bounded advisory material, not foreground speech.", "Imaginative/idle reflection output."),
    OrganSurfaceSpec("reflection_memory_surface", "Reflection Memory", ("reflection", "memory"), "memory_review", "evidence_only", "catalogued_only", "future_reflection", (rel("brain", "_state", "lifecycle", "reflection-memory-state.json"),), "reflection_memory_state", "open_only_when_adapter_proven", 6000, "latest_review", "Reflection memory can support review, not override current controller truth.", "Overnight/reflection memory and review."),
    OrganSurfaceSpec("learning_findings_surface", "11D Learning Findings", ("11d",), "learning_surface", "proposal_evidence_only", "catalogued_only", "future_learning", (rel("brain", "_state", "lifecycle", "learning-findings-state.json"),), "11d_learning_state", "open_only_when_adapter_proven", 6000, "latest_findings", "11D may notice and propose; it cannot mutate turn truth mid-turn.", "11D healthy findings."),
    OrganSurfaceSpec(
        "proposal_candidates_surface",
        "Proposal Candidates",
        ("11d", "proposal_compiler"),
        "proposal_surface",
        "proposal_evidence_only",
        "openable_compact",
        "phase16_proposal_compiler",
        (
            rel("brain", "_state", "lifecycle", "proposal-candidates-state.json"),
            rel("brain", "_state", "lifecycle", "proposal-candidates-events.jsonl"),
        ),
        "proposal_compiler_state",
        "open_only_on_main_ctl_request",
        3200,
        "latest_candidates",
        "Proposal candidates are evidence-only and require EvaluationPlan plus CommitDecision before any mutation.",
        "Compact typed P16 proposal candidates compiled from repeated trace failures.",
    ),
    OrganSurfaceSpec(
        "openclaw_workbench_task_surface",
        "OpenClaw Workbench Task Environment",
        ("main_ctl", "openclaw_workbench_task_env", "proposal_compiler", "operator_evolution_contract"),
        "workbench_task_surface",
        "workbench_evidence_only",
        "openable_compact",
        "wb002_openclaw_workbench_task_env",
        (
            rel("brain", "_state", "lifecycle", "openclaw-workbench-task-state.json"),
            rel("brain", "_state", "lifecycle", "openclaw-workbench-task-events.jsonl"),
        ),
        "openclaw_workbench_task_state",
        "open_only_when_requested_or_required",
        5200,
        "latest_openclaw_workbench_task_state",
        "OpenClaw workbench task envelopes are evidence only; they cannot speak, commit truth, execute tools, mutate live behavior, schedule operator-facing due content, bypass P24-005, train DreamerV3, or activate P25.",
        "Compact WB-002 task objective, law, scope, rollback, verifier, disabled execution, and downstream hook evidence.",
    ),
    OrganSurfaceSpec(
        "workbench_trajectory_surface",
        "Workbench Trajectory",
        ("main_ctl", "openclaw_workbench_task_env", "workbench_trajectory", "temporal_prior_compiler", "dreamer_lite_rollout", "dreamerv3_candidate"),
        "workbench_trajectory_surface",
        "workbench_evidence_only",
        "openable_compact",
        "wb002_workbench_trajectory",
        (
            rel("brain", "_state", "lifecycle", "workbench-trajectory-state.json"),
            rel("brain", "_state", "lifecycle", "workbench-trajectory-events.jsonl"),
            rel("brain", "_state", "lifecycle", "openclaw-workbench-task-state.json"),
        ),
        "workbench_trajectory_state",
        "open_only_when_requested_or_required",
        6200,
        "latest_workbench_trajectory_state",
        "Workbench trajectories are evidence only; they cannot execute tools, patch, commit truth, speak, schedule operator-facing due content, train DreamerV3, or activate P25.",
        "Compact WB-002 task/action/observation/diff/test/verifier/reward/outcome tuple evidence for P15-P24 consumers.",
    ),
    OrganSurfaceSpec(
        "evaluation_plan_surface",
        "Evaluation Plan",
        ("main_ctl", "evaluation_plan"),
        "evaluation_surface",
        "evaluation_evidence_only",
        "openable_compact",
        "phase17_evaluation_plan",
        (
            rel("brain", "_state", "lifecycle", "evaluation-plans-state.json"),
            rel("brain", "_state", "lifecycle", "evaluation-plans-events.jsonl"),
        ),
        "evaluation_plan_state",
        "open_only_when_requested_or_required",
        7000,
        "latest_plan",
        "Evaluation plans and proof receipts are evidence only; P18 CommitDecision owns any later mutation.",
        "Compact P17 proof plans and proof-run receipts compiled from proposal candidates.",
    ),
    OrganSurfaceSpec(
        "commit_decision_surface",
        "Commit Decision",
        ("main_ctl", "commit_decision"),
        "commit_decision_surface",
        "commit_decision_evidence_only",
        "openable_compact",
        "phase18_commit_decision",
        (
            rel("brain", "_state", "lifecycle", "commit-decisions-state.json"),
            rel("brain", "_state", "lifecycle", "commit-decisions-events.jsonl"),
        ),
        "commit_decision_state",
        "open_only_when_requested_or_required",
        7000,
        "latest_decision",
        "Commit decisions record disposition, approval, preflight, and rollback gates; they cannot execute mutations or speak.",
        "Compact P18 candidate disposition, approval, blocker, and rollback/preflight evidence.",
    ),
    OrganSurfaceSpec(
        "operator_evolution_contract_surface",
        "Operator Evolution Contract",
        ("main_ctl", "operator_evolution_contract", "commit_decision"),
        "operator_evolution_surface",
        "operator_evolution_evidence_only",
        "openable_compact",
        "phase19_operator_evolution_contract",
        (
            rel("brain", "_state", "lifecycle", "operator-evolution-contracts-state.json"),
            rel("brain", "_state", "lifecycle", "operator-evolution-contracts-events.jsonl"),
            rel("brain", "_state", "lifecycle", "external-actions-state.json"),
        ),
        "operator_evolution_contract_state",
        "open_only_when_requested_or_required",
        7000,
        "latest_contract",
        "OperatorEvolutionContract records bounded experiment/evolution contracts; it cannot execute mutation or speak.",
        "Compact P19 experiment contracts, authority boundary, approval state, P18/P18-002 handoff refs, and outcome refs.",
    ),
    OrganSurfaceSpec(
        "context_attention_surface",
        "Context Attention",
        ("main_ctl", "context_attention", "memory_sparse_indexer"),
        "context_attention_surface",
        "context_attention_evidence_only",
        "openable_compact",
        "phase20_imaginarium_context_attention",
        (
            rel("brain", "_state", "lifecycle", "context-attention-state.json"),
            rel("brain", "_state", "lifecycle", "context-attention-events.jsonl"),
        ),
        "context_attention_state",
        "open_only_when_requested_or_required",
        3600,
        "latest_decision",
        "Context attention records evidence-depth selection only; it cannot own semantic meaning or final speech.",
        "Compact P20 local/compressed/sparse/deferred context lane decisions and omitted refs.",
    ),
    OrganSurfaceSpec(
        "imaginarium_trace_surface",
        "Imaginarium Trace",
        ("main_ctl", "imaginarium_mode", "backvoice", "dream", "reflection", "11d"),
        "imaginarium_surface",
        "imaginarium_evidence_only",
        "openable_compact",
        "phase20_imaginarium_context_attention",
        (
            rel("brain", "_state", "lifecycle", "imaginarium-mode-state.json"),
            rel("brain", "_state", "lifecycle", "imaginarium-mode-events.jsonl"),
            rel("brain", "_state", "lifecycle", "context-attention-state.json"),
            rel("brain", "_state", "lifecycle", "operator-evolution-contracts-state.json"),
        ),
        "imaginarium_mode_state",
        "open_only_when_requested_or_required",
        5000,
        "latest_trace",
        "Imaginarium is a Main/CTL-owned internal mode; traces cannot speak, commit, schedule, or execute.",
        "Compact P20 seed, scene, critique, finding, proposal, context-attention, and P19 handoff evidence.",
    ),
    OrganSurfaceSpec(
        "temporal_prior_surface",
        "Temporal Prior Compiler",
        ("main_ctl", "temporal_prior_compiler", "temporal", "context_attention"),
        "temporal_prior_surface",
        "temporal_prior_evidence_only",
        "openable_compact",
        "phase21_temporal_prior_compiler",
        (
            rel("brain", "_state", "lifecycle", "temporal-priors-state.json"),
            rel("brain", "_state", "lifecycle", "temporal-priors-events.jsonl"),
            rel("brain", "_state", "lifecycle", "cfc-temporal-priors-state.json"),
            rel("brain", "_state", "lifecycle", "turn-experience-trace-state.json"),
            rel("brain", "_state", "lifecycle", "outcome-awareness-state.json"),
            rel("brain", "_state", "lifecycle", "imaginarium-mode-state.json"),
        ),
        "temporal_prior_compiler_state",
        "open_only_when_requested_or_required",
        4200,
        "latest_prior",
        "Temporal priors are advisory evidence only; they cannot route meaning, speak, mutate, schedule, activate a learned world model, or claim to be a neural CfC model.",
        "Compact P21 recurrence, timing, salience, freshness, failure-pressure, instability, confidence-drift, and outcome-trend priors.",
    ),
    OrganSurfaceSpec(
        "hermes_donor_surface",
        "Hermes Donor Registry",
        ("main_ctl", "hermes_donor_registry", "proposal_compiler", "operator_evolution_contract"),
        "donor_evidence_surface",
        "hermes_donor_evidence_only",
        "openable_compact",
        "phase22_hermes_donor_registry",
        (
            rel("brain", "_state", "lifecycle", "hermes-donor-registry-state.json"),
            rel("brain", "_state", "lifecycle", "hermes-donor-registry-events.jsonl"),
        ),
        "hermes_donor_registry_state",
        "open_only_when_requested_or_required",
        5200,
        "latest_donor_candidate",
        "Hermes donor records are evidence only; they cannot execute skills, train RL, route meaning, speak, mutate, schedule, or widen authority.",
        "Compact P22 donor mechanism, skill-pattern, trajectory, RL-signal, proof-hint, and downstream-hook evidence.",
    ),
    OrganSurfaceSpec(
        "dreamer_lite_rollout_surface",
        "Dreamer-Lite Rollout Trace",
        (
            "main_ctl",
            "dreamer_lite_rollout",
            "proposal_compiler",
            "evaluation_plan",
            "commit_decision",
            "operator_evolution_contract",
            "imaginarium_mode",
            "temporal_prior_compiler",
            "hermes_donor_registry",
        ),
        "world_model_rollout_surface",
        "dreamer_lite_evidence_only",
        "openable_compact",
        "phase23_dreamer_lite_rollout_trace",
        (
            rel("brain", "_state", "lifecycle", "dreamer-lite-rollouts-state.json"),
            rel("brain", "_state", "lifecycle", "dreamer-lite-rollouts-events.jsonl"),
            rel("brain", "_state", "lifecycle", "turn-experience-trace-state.json"),
            rel("brain", "_state", "lifecycle", "proposal-candidates-state.json"),
            rel("brain", "_state", "lifecycle", "evaluation-plans-state.json"),
            rel("brain", "_state", "lifecycle", "commit-decisions-state.json"),
            rel("brain", "_state", "lifecycle", "operator-evolution-contracts-state.json"),
            rel("brain", "_state", "lifecycle", "imaginarium-mode-state.json"),
            rel("brain", "_state", "lifecycle", "temporal-priors-state.json"),
            rel("brain", "_state", "lifecycle", "hermes-donor-registry-state.json"),
        ),
        "dreamer_lite_rollout_state",
        "open_only_when_requested_or_required",
        5600,
        "latest_rollout_trace",
        "Dreamer-Lite rollout traces are evidence only; they cannot speak, mutate, schedule, execute, train, activate DreamerV3, or replace Main/CTL.",
        "Compact P23 state/action/outcome rollout hypotheses with expected-vs-observed refs and authority boundary.",
    ),
    OrganSurfaceSpec(
        "dreamerv3_candidate_surface",
        "DreamerV3-Style Candidate",
        (
            "main_ctl",
            "dreamerv3_candidate",
            "dreamer_lite_rollout",
            "turn_experience_trace",
            "temporal_prior_compiler",
            "evaluation_plan",
            "commit_decision",
        ),
        "world_model_candidate_surface",
        "dreamerv3_candidate_evidence_only",
        "openable_compact",
        "phase24_dreamerv3_candidate_dataset",
        (
            rel("brain", "_state", "lifecycle", "dreamerv3-candidate-state.json"),
            rel("brain", "_state", "lifecycle", "dreamerv3-candidate-events.jsonl"),
            rel("brain", "_state", "lifecycle", "turn-experience-trace-state.json"),
            rel("brain", "_state", "lifecycle", "dreamer-lite-rollouts-state.json"),
            rel("brain", "_state", "lifecycle", "temporal-priors-state.json"),
            rel("brain", "_state", "lifecycle", "outcome-awareness-state.json"),
            rel("brain", "_state", "lifecycle", "evaluation-plans-state.json"),
            rel("brain", "_state", "lifecycle", "commit-decisions-state.json"),
        ),
        "dreamerv3_candidate_state",
        "open_only_when_requested_or_required",
        5600,
        "latest_candidate_dataset",
        "DreamerV3-style candidate records are evidence only; they cannot train, activate a learned model, speak, mutate, schedule, execute, or replace Main/CTL.",
        "Compact P24 world-model candidate dataset, deterministic readiness/baseline metrics, blocked reasons, and authority boundary.",
    ),
    OrganSurfaceSpec(
        "browser_surface",
        "Browser Surface",
        ("openclaw_browser", "browser_profile", "main_ctl"),
        "browser_surface",
        "browser_evidence_only",
        "openable_compact",
        "phase18_browser_action",
        (
            rel("brain", "_state", "lifecycle", "browser-surface-state.json"),
            rel("brain", "_state", "lifecycle", "browser-surface-events.jsonl"),
            rel("brain", "_state", "lifecycle", "browser-artifacts"),
        ),
        "browser_surface_controller_state",
        "open_only_when_requested_or_required",
        5000,
        "fresh_within_minutes:30",
        "Browser state is evidence only; clicks/types/submits/account changes require external_action_surface and explicit approval.",
        "OpenClaw-managed me-anna browser profile status, active page, tabs, snapshot refs, screenshot refs, and command receipts.",
    ),
    OrganSurfaceSpec(
        "external_action_surface",
        "External Action Contract",
        ("external_action", "github_sandbox", "commit_decision"),
        "action_surface",
        "approval_gated_evidence_only",
        "openable_compact",
        "phase18_browser_action",
        (
            rel("brain", "_state", "lifecycle", "external-actions-state.json"),
            rel("brain", "_state", "lifecycle", "external-actions-events.jsonl"),
            rel("brain", "_state", "lifecycle", "outcome-awareness-state.json"),
        ),
        "external_action_contract_state",
        "approval_required",
        6000,
        "latest_contract",
        "External action contracts are approval-gated evidence; they cannot approve themselves, speak, or widen account authority.",
        "Sandbox-only GitHub action contracts, approval state, execution receipts, outcome status, and rollback/compensation boundary.",
    ),
    OrganSurfaceSpec("self_graph_surface", "Self Graph Surface", ("self_graph",), "self_map", "selection_evidence_only", "catalogued_only", "future_self_graph", (rel("brain", "_state", "lifecycle", "self-object-graph.json"),), "self_object_graph", "use_existing_self_object_graph_surface", 6000, "current_graph", "Self graph selects/narrows; it does not answer directly.", "Selected self graph nodes/edges/traversal reasons."),
    OrganSurfaceSpec(
        "body_runtime_surface",
        "Body Runtime",
        ("body_loop", "controller_daemon"),
        "runtime_surface",
        "runtime_evidence_only",
        "openable_compact",
        "phase14i_self_awareness",
        (
            rel("brain", "_state", "lifecycle", "body-loop-service-state.json"),
            rel("brain", "_state", "body", "body-loop-state.json"),
            rel("brain", "_state", "body", "body-loop-latest-sample.json"),
            rel("brain", "_state", "body", "runtime-freshness-sample.json"),
        ),
        "body_runtime_controller_state",
        "open_only_on_main_ctl_request",
        1800,
        "fresh_within_minutes:30",
        "Body/runtime state is runtime evidence; it is not a selfhood authority widening.",
        "Body Loop service/lock/process/sample freshness.",
    ),
    OrganSurfaceSpec(
        "sensorium_surface",
        "Sensorium",
        ("sensor_mesh", "blink", "wake", "metabolism", "posture", "pressure"),
        "runtime_surface",
        "runtime_evidence_only",
        "openable_compact",
        "phase14i_self_awareness",
        (
            rel("brain", "_state", "lifecycle", "sensor-mesh-state.json"),
            rel("brain", "_state", "lifecycle", "blink-state.json"),
            rel("brain", "_state", "lifecycle", "wake-state.json"),
            rel("brain", "_state", "lifecycle", "metabolism-state.json"),
            rel("brain", "_state", "lifecycle", "posture-state.json"),
            rel("brain", "_state", "lifecycle", "pressure-state.json"),
        ),
        "sensorium_controller_state",
        "open_only_on_main_ctl_request",
        2600,
        "fresh_within_minutes:60",
        "Sensor/body signals are bounded runtime evidence, not exhaustive subjective truth.",
        "Sensor mesh, blink, wake, metabolism, posture, and pressure.",
    ),
    OrganSurfaceSpec(
        "subjective_state_surface",
        "Subjective State",
        ("subjective_state", "main", "backvoice"),
        "self_awareness_surface",
        "controller_inference_evidence_only",
        "openable_compact",
        "phase14i_self_awareness",
        (rel("brain", "_state", "lifecycle", "subjective-state.json"),),
        "subjective_state_controller",
        "open_only_on_main_ctl_request",
        2200,
        "fresh_within_minutes:240",
        "Subjective state is bounded controller-owned lived-meaning evidence, not exhaustive phenomenology.",
        "Bounded lived-meaning/self-state model.",
    ),
    OrganSurfaceSpec(
        "awareness_router_surface",
        "Awareness Router",
        ("active_self_workspace", "organ_attention_profile", "sensor_mesh"),
        "selection_surface",
        "selection_evidence_only",
        "openable_compact",
        "phase14i_self_awareness",
        (
            rel("brain", "_state", "lifecycle", "active-self-workspace.json"),
            rel("brain", "_state", "lifecycle", "organ-attention-profile.json"),
            rel("brain", "_state", "lifecycle", "sensor-mesh-state.json"),
            rel("brain", "_state", "lifecycle", "mission-arbitration-state.json"),
        ),
        "awareness_router_controller_state",
        "open_only_on_main_ctl_request",
        2000,
        "fresh_within_minutes:120",
        "Awareness routing selects salience/depth; it does not own final meaning.",
        "Current salience/compressed runtime/body/operator focus.",
    ),
    OrganSurfaceSpec(
        "architect_mind_surface",
        "Architect Mind",
        ("architect_mind",),
        "supervisory_surface",
        "audit_evidence_only",
        "openable_compact",
        "phase14i_self_awareness",
        (rel("brain", "_state", "lifecycle", "architect-mind-state.json"),),
        "architect_mind_controller_state",
        "open_only_on_main_ctl_request",
        2600,
        "fresh_within_minutes:240",
        "Architect mind audits/proposes closure and risk; it does not execute or speak.",
        "Proof posture, invariant risk, and smallest closure action.",
    ),
    OrganSurfaceSpec(
        "mission_arbitration_surface",
        "Mission Arbitration",
        ("mission_arbitration",),
        "mission_surface",
        "controller_evidence_only",
        "openable_compact",
        "phase14i_self_awareness",
        (rel("brain", "_state", "lifecycle", "mission-arbitration-state.json"),),
        "mission_arbitration_controller_state",
        "open_only_on_main_ctl_request",
        2600,
        "fresh_within_minutes:240",
        "Mission arbitration is evidence for priority and bounded next action; Main/CTL commits speech.",
        "Mission role, salience stack, bounded next action.",
    ),
    OrganSurfaceSpec(
        "continuity_spine_surface",
        "Continuity Spine",
        ("continuity_spine", "decision_continuity", "decision_sameness"),
        "continuity_surface",
        "controller_evidence_only",
        "openable_compact",
        "phase14i_self_awareness",
        (
            rel("brain", "_state", "lifecycle", "continuity-state.json"),
            rel("brain", "_state", "lifecycle", "decision-continuity-state.json"),
            rel("brain", "_state", "lifecycle", "decision-sameness-state.json"),
        ),
        "continuity_controller_state",
        "open_only_on_main_ctl_request",
        2600,
        "fresh_within_minutes:240",
        "Continuity evidence supports stability/instability claims; it does not replace current turn truth.",
        "Continuity, decision-continuity, and decision-sameness.",
    ),
    OrganSurfaceSpec("commitment_graph_surface", "Commitment Graph", ("commitment_graph",), "commitment_surface", "evidence_only", "catalogued_only", "future_commitment", (rel("brain", "_state", "lifecycle", "commitment-graph-state.json"),), "commitment_graph_state", "open_only_when_adapter_proven", 6000, "current_graph", "Commitment graph is planning evidence, not speech authority.", "Active commitments, blockers, proposal frontier."),
    OrganSurfaceSpec("memory_spine_surface", "Memory Spine", ("memory_spine",), "memory_surface", "evidence_only", "catalogued_only", "future_memory", (rel("brain", "_state", "lifecycle", "memory-spine-state.json"),), "memory_spine_state", "open_only_when_adapter_proven", 6000, "current_index", "Memory spine indexes evidence; exact claims still require opened evidence.", "Memory index, compression pressure, episodic summaries."),
    OrganSurfaceSpec("operator_reciprocity_surface", "Operator Reciprocity", ("operator_reciprocity",), "relationship_surface", "evidence_only", "catalogued_only", "future_relationship", (rel("brain", "_state", "lifecycle", "operator-reciprocity-state.json"),), "operator_reciprocity_state", "open_only_when_adapter_proven", 5000, "fresh_within_minutes:1440", "Reciprocity is bounded relationship evidence, not permanent weather.", "Reciprocity, repair posture, unresolved waits."),
    OrganSurfaceSpec("runtime_policy_surface", "Runtime Policy", ("runtime_policy",), "policy_surface", "controller_law_evidence", "catalogued_only", "future_policy", (rel("brain", "_state", "lifecycle", "runtime-policy-overrides-state.json"),), "runtime_policy_state", "open_only_when_adapter_proven", 5000, "current_policy", "Runtime policy can constrain behavior only through controller law.", "Runtime-policy overrides, reasoning defaults, directive authority."),
    OrganSurfaceSpec("doctrine_write_surface", "Doctrine Write", ("doctrine_writer",), "write_surface", "write_result_evidence_only", "catalogued_only", "future_write_audit", (rel("brain", "_state", "lifecycle", "self-doctrine-write-events.jsonl"),), "doctrine_writer_state", "open_only_when_adapter_proven", 5000, "latest_events", "Doctrine writes require writer contracts and durable results.", "Doctrine write contracts/results/events."),
    OrganSurfaceSpec("interpretation_frame_surface", "Interpretation Frames", ("main_ctl",), "interpretation_surface", "evidence_only", "catalogued_only", "future_interpretation", (rel("brain", "_state", "lifecycle", "interpretation-frame-traces.jsonl"),), "interpretation_frame_state", "open_only_when_adapter_proven", 5000, "latest_trace", "Interpretation frames support creative/ambiguous choices but do not prove external facts.", "Interpretation frame set and selected/rejected frames."),
    OrganSurfaceSpec("creative_basis_trace_surface", "Creative Basis Trace", ("main_ctl",), "interpretation_surface", "evidence_only", "catalogued_only", "future_interpretation", (rel("brain", "_state", "lifecycle", "creative-basis-traces.jsonl"),), "creative_basis_trace_state", "open_only_when_adapter_proven", 5000, "latest_trace", "Creative basis traces explain choices; absent traces must be marked reconstructive.", "Creative basis trace and associations."),
    OrganSurfaceSpec("implementation_awareness_surface", "Implementation Awareness", ("implementation_awareness",), "builder_surface", "builder_evidence_only", "catalogued_only", "future_builder", (rel("brain", "_state", "lifecycle", "implementation-awareness-state.json"),), "implementation_awareness_state", "open_only_when_adapter_proven", 5000, "fresh_within_minutes:240", "Implementation awareness is builder/runtime evidence, not operator-facing truth by itself.", "Implementation deltas and review queue."),
    OrganSurfaceSpec("capability_gap_surface", "Capability Gap", ("capability_gap",), "growth_surface", "proposal_evidence_only", "catalogued_only", "future_growth", (rel("brain", "_state", "lifecycle", "capability-gap-state.json"),), "capability_gap_state", "open_only_when_adapter_proven", 5000, "current_queue", "Capability gaps need proposal/evaluation before activation.", "Capability gaps, proving target, approval boundary."),
    OrganSurfaceSpec("procedural_routine_surface", "Procedural Routine", ("procedural_memory",), "procedure_surface", "future_requires_approval", "catalogued_only", "future_procedure", (rel("brain", "_state", "lifecycle", "procedural-routine-state.json"),), "procedural_routine_state", "open_only_when_adapter_proven", 5000, "current_schema", "Procedural routines require allowlists and replay proof.", "Procedural schemas, arbitration, allowlist, replay."),
    OrganSurfaceSpec("outbound_action_surface", "Outbound Action", ("outbound_action",), "action_surface", "approval_gated_evidence_only", "catalogued_only", "future_action", (rel("brain", "_state", "lifecycle", "outbound-action-state.json"),), "outbound_action_state", "approval_required", 5000, "current_queue", "Outbound actions require permission state and cannot be implied by speech.", "Queued proactive actions and permission state."),
    OrganSurfaceSpec("delivery_receipt_surface", "Delivery Receipt", ("operator_message_delivery", "telegram", "direct_deliver_reconcile"), "delivery_surface", "evidence_only", "openable_compact", "phase18_direct_deliver_reconcile", (rel("brain", "_state", "lifecycle", "direct-deliver-reconcile-state.json"), rel("brain", "_state", "lifecycle", "direct-deliver-reconcile-events.jsonl"), rel("brain", "_state", "lifecycle", "visible-transcript-ledger.jsonl"), rel("brain", "_state", "lifecycle", "turn-state")), "delivery_receipt_state", "open_only_when_requested_or_required", 3600, "latest_receipt", "Delivery receipts prove transport identity only, not semantic correctness.", "Telegram/OpenClaw delivery receipt identity, late direct-deliver reconciliation, and mismatch proof."),
    OrganSurfaceSpec("transport_shell_surface", "Transport Shell", ("sdk", "gateway", "openclaw"), "transport_surface", "transport_evidence_only", "catalogued_only", "future_transport", (rel("brain", "_state", "lifecycle", "sdk-runtime-state.json"),), "transport_shell_state", "open_only_when_adapter_proven", 5000, "fresh_within_minutes:240", "Transport shell is not self or speech owner.", "SDK/gateway/OpenClaw shell, hook/clamp/finalization state."),
    OrganSurfaceSpec("model_provider_surface", "Model Provider", ("model_provider",), "provider_surface", "provider_evidence_only", "catalogued_only", "future_provider", (rel("brain", "_state", "lifecycle", "auth-lock-state.json"),), "model_provider_state", "open_only_when_adapter_proven", 5000, "fresh_within_minutes:240", "Provider/auth status is runtime evidence, not selfhood truth.", "Model provider/auth/profile/rate-limit/reasoning status."),
    OrganSurfaceSpec("budget_surface", "Budget", ("budget_accounting",), "budget_surface", "policy_evidence_only", "catalogued_only", "future_budget", (rel("brain", "_state", "lifecycle", "budget-observations.jsonl"),), "budget_accounting_state", "open_only_when_adapter_proven", 5000, "latest_observation", "Budget explains context cost; it must not suppress legitimate thinking below hard policy.", "Hidden Main/CTL and outer OpenClaw budget records."),
    OrganSurfaceSpec("recovery_healing_surface", "Recovery Healing", ("recovery", "healing"), "recovery_surface", "evidence_only", "catalogued_only", "future_recovery", (rel("brain", "_state", "lifecycle", "healing-state.json"),), "recovery_healing_state", "open_only_when_adapter_proven", 5000, "current_state", "Recovery state can recommend bounded repair, not widen authority.", "Failover, healing, backup, recovery snapshot state."),
    OrganSurfaceSpec("source_catalog_surface", "Source Catalog", ("source_catalog",), "source_catalog_surface", "catalog_evidence_only", "openable_compact", "phase21_local_roadmap_source_truth", (rel("PLANS.md"), rel("AGENTS.md"), rel("docs", "ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md")), "source_catalog_state", "open_only_on_main_ctl_request", 3600, "current_catalog", "Source catalog supports local project/controller truth from repo docs and state refs; it does not verify public web facts.", "Local truth source catalog, project roadmap/ledger refs, digests, and missing required sources."),
    OrganSurfaceSpec("approval_boundary_surface", "Approval Boundary", ("approval_boundary",), "approval_surface", "controller_law_evidence", "catalogued_only", "future_approval", (rel("brain", "_state", "lifecycle", "approval-boundary-state.json"),), "approval_boundary_state", "approval_required", 5000, "current_boundary", "Approval boundaries are controller law; destructive/external actions remain gated.", "External source approval, mutation authority, destructive confirmation gates."),
)

SURFACE_SPEC_BY_ID = {item.surface_id: item for item in SURFACE_SPECS}


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def compact_text(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 12)].rstrip() + " [omitted]"


def payload_size(value: Any) -> dict[str, int]:
    try:
        text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    except Exception:
        text = coerce_text(value)
    return {"chars": len(text), "approxTokens": max(1, len(text) // 4) if text else 0}


def read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            value = json.loads(path.read_text(encoding="utf-8-sig"))
            return value if isinstance(value, dict) else {}
    except Exception:
        return {}
    return {}


def resolve_workspace(base_deck: dict[str, Any] | None = None) -> Path:
    base = base_deck if isinstance(base_deck, dict) else {}
    catalog = base.get("sourceCatalog") if isinstance(base.get("sourceCatalog"), dict) else {}
    workspace = coerce_text(catalog.get("workspace")) or coerce_text(base.get("workspace"))
    if workspace:
        return Path(workspace)
    return WORKSPACE_ROOT


def resolve_path(workspace: Path, ref: str) -> Path:
    path = Path(ref)
    return path if path.is_absolute() else workspace / path


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text).astimezone(timezone.utc)
    except Exception:
        return None


def state_updated_at(value: dict[str, Any]) -> str:
    if not isinstance(value, dict):
        return ""
    for key in ("lastUpdatedAt", "updatedAt", "finishedAt", "at", "detectedAt", "createdAt"):
        text = coerce_text(value.get(key))
        if text:
            return text
    freshness = value.get("freshness") if isinstance(value.get("freshness"), dict) else {}
    return coerce_text(freshness.get("evaluatedAt"))


def freshness_from_state(value: dict[str, Any], *, ttl_minutes: int = 240) -> str:
    if not isinstance(value, dict) or not value:
        return "missing"
    if value.get("available") is False:
        return "unavailable"
    explicit = coerce_text(value.get("freshnessClass") or value.get("freshness"))
    if explicit and explicit not in {"True", "False"}:
        return explicit
    freshness = value.get("freshness") if isinstance(value.get("freshness"), dict) else {}
    if freshness.get("expired") is True:
        return "stale"
    if freshness.get("fresh") is True or value.get("fresh") is True or value.get("lastLoopSampleFresh") is True:
        return "fresh"
    stamp = parse_iso(state_updated_at(value))
    if stamp:
        age_minutes = (datetime.now(timezone.utc) - stamp).total_seconds() / 60
        return "fresh" if age_minutes <= ttl_minutes else "stale"
    return "unknown"


def source_records_for_spec(base_deck: dict[str, Any], spec: OrganSurfaceSpec) -> dict[str, dict[str, Any]]:
    workspace = resolve_workspace(base_deck)
    records: dict[str, dict[str, Any]] = {}
    for ref in spec.source_state_refs:
        path = resolve_path(workspace, ref)
        records[ref] = {
            "present": path.exists(),
            "path": str(path),
            "data": read_json(path) if path.exists() and path.suffix.lower() == ".json" else {},
        }
    return records


def all_freshness(records: dict[str, dict[str, Any]]) -> str:
    if not records:
        return "not_applicable"
    values = [freshness_from_state(record.get("data") if isinstance(record.get("data"), dict) else {}) for record in records.values()]
    if all(value == "missing" for value in values):
        return "missing"
    if any(value in {"stale", "unavailable", "missing"} for value in values):
        return "mixed"
    if all(value == "fresh" for value in values):
        return "fresh"
    return "mixed" if len(set(values)) > 1 else values[0]


def make_fact(
    fact_id: str,
    fact_kind: str,
    text: Any,
    *,
    source_ref: str,
    freshness_class: str = "",
    confidence: float = 0.8,
    answer_allowed: bool = True,
    max_chars: int = 360,
) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "factKind": fact_kind,
        "sourceRole": "controller",
        "sourceSurface": surface_for_fact_id(fact_id),
        "sourceRef": source_ref,
        "text": compact_text(text, max_chars),
        "freshnessClass": freshness_class,
        "confidence": max(0.0, min(1.0, confidence)),
        "answerAllowed": answer_allowed,
    }


def surface_for_fact_id(fact_id: str) -> str:
    prefix = coerce_text(fact_id).split(":", 1)[0]
    return FACT_PREFIX_TO_SURFACE.get(prefix, "")


def limitation_fact(surface_id: str, source_ref: str, reason: str) -> dict[str, Any]:
    prefix = next((item for item, sid in FACT_PREFIX_TO_SURFACE.items() if sid == surface_id), surface_id)
    return make_fact(
        f"{prefix}:limitation",
        "surface_limitation",
        f"{surface_id} cannot provide complete current evidence: {reason}",
        source_ref=source_ref,
        freshness_class="missing",
        confidence=1.0,
        answer_allowed=True,
    )


def surface_definition(spec: OrganSurfaceSpec) -> dict[str, Any]:
    return {
        "surfaceId": spec.surface_id,
        "kind": spec.kind,
        "title": spec.title,
        "whatItIs": spec.summary,
        "whatItDoes": spec.claim_boundary,
        "organIds": list(spec.organ_ids),
        "authority": spec.authority,
        "status": spec.status,
        "batch": spec.batch,
        "sourceStateRefs": list(spec.source_state_refs),
        "truthOwner": spec.truth_owner,
        "defaultOpenPolicy": spec.default_open_policy,
        "tokenCap": spec.token_cap,
        "freshnessPolicy": spec.freshness_policy,
        "claimBoundary": spec.claim_boundary,
    }


def surface_definitions() -> dict[str, dict[str, Any]]:
    return {spec.surface_id: surface_definition(spec) for spec in SURFACE_SPECS}


def token_caps() -> dict[str, int]:
    return {spec.surface_id: spec.token_cap for spec in SURFACE_SPECS}


def source_aliases() -> dict[str, str]:
    aliases: dict[str, str] = {}
    for spec in SURFACE_SPECS:
        aliases[spec.surface_id] = spec.surface_id
        aliases[spec.surface_id.replace("_surface", "")] = spec.surface_id
    aliases.update(
        {
            "body_runtime": "body_runtime_surface",
            "runtime_body": "body_runtime_surface",
            "sensorium": "sensorium_surface",
            "sensor_body": "sensorium_surface",
            "subjective_state": "subjective_state_surface",
            "awareness_router": "awareness_router_surface",
            "architect_mind_runtime": "architect_mind_surface",
            "mission_arbitration": "mission_arbitration_surface",
            "continuity_spine": "continuity_spine_surface",
            "canonical_identity_spine": "canonical_identity_spine_surface",
            "canonical_name": "canonical_identity_spine_surface",
            "canonical_name_surface": "canonical_identity_spine_surface",
            "identity_spine": "canonical_identity_spine_surface",
            "identity_spine_surface": "canonical_identity_spine_surface",
            "outcome_awareness": "outcome_awareness_surface",
            "outcome_awareness_state": "outcome_awareness_surface",
            "outcome_awareness_status": "outcome_awareness_surface",
            "outcome_awareness_surface": "outcome_awareness_surface",
            "browser": "browser_surface",
            "browser_state": "browser_surface",
            "browser_profile": "browser_surface",
            "browser_surface": "browser_surface",
            "external_action": "external_action_surface",
            "external_action_contract": "external_action_surface",
            "external_action_receipt": "external_action_surface",
            "github_sandbox_action": "external_action_surface",
            "external_action_surface": "external_action_surface",
            "operator_evolution": "operator_evolution_contract_surface",
            "operator_evolution_contract": "operator_evolution_contract_surface",
            "operator_evolution_contract_state": "operator_evolution_contract_surface",
            "operator_evolution_contract_surface": "operator_evolution_contract_surface",
            "experiment_contract": "operator_evolution_contract_surface",
            "operator_experiment": "operator_evolution_contract_surface",
            "context_attention": "context_attention_surface",
            "context_attention_decision": "context_attention_surface",
            "context_attention_surface": "context_attention_surface",
            "memory_sparse_indexer": "context_attention_surface",
            "memory_depth_selection": "context_attention_surface",
            "imaginarium": "imaginarium_trace_surface",
            "imaginarium_mode": "imaginarium_trace_surface",
            "imaginarium_trace": "imaginarium_trace_surface",
            "imaginarium_trace_surface": "imaginarium_trace_surface",
            "cfc": "temporal_prior_surface",
            "cfc_temporal": "temporal_prior_surface",
            "cfc_temporal_prior": "temporal_prior_surface",
            "cfc_temporal_priors": "temporal_prior_surface",
            "cfc_temporal_prior_surface": "temporal_prior_surface",
            "temporal_prior": "temporal_prior_surface",
            "temporal_priors": "temporal_prior_surface",
            "temporal_prior_compiler": "temporal_prior_surface",
            "temporal_prior_surface": "temporal_prior_surface",
            "hermes_donor": "hermes_donor_surface",
            "hermes_donor_registry": "hermes_donor_surface",
            "hermes_donor_surface": "hermes_donor_surface",
            "donor_registry": "hermes_donor_surface",
            "donor_mechanism": "hermes_donor_surface",
            "donor_skill": "hermes_donor_surface",
            "trajectory_import": "hermes_donor_surface",
            "rl_evidence": "hermes_donor_surface",
            "dreamer_lite": "dreamer_lite_rollout_surface",
            "dreamer_lite_rollout": "dreamer_lite_rollout_surface",
            "dreamer_lite_rollout_surface": "dreamer_lite_rollout_surface",
            "world_model_rollout": "dreamer_lite_rollout_surface",
            "world_model_rollout_trace": "dreamer_lite_rollout_surface",
            "world_model_tuple": "dreamer_lite_rollout_surface",
            "dreamerv3": "dreamerv3_candidate_surface",
            "dreamerv3_candidate": "dreamerv3_candidate_surface",
            "dreamerv3_candidate_surface": "dreamerv3_candidate_surface",
            "world_model_candidate": "dreamerv3_candidate_surface",
            "world_model_candidate_dataset": "dreamerv3_candidate_surface",
            "world_model_evaluation": "dreamerv3_candidate_surface",
            "delivery_receipt": "delivery_receipt_surface",
            "delivery_receipt_state": "delivery_receipt_surface",
            "delivery_receipt_surface": "delivery_receipt_surface",
            "telegram_delivery_receipt": "delivery_receipt_surface",
            "direct_deliver_reconcile": "delivery_receipt_surface",
            "source_catalog": "source_catalog_surface",
            "source_catalog_state": "source_catalog_surface",
            "source_catalog_surface": "source_catalog_surface",
            "project_roadmap": "source_catalog_surface",
            "project_plan": "source_catalog_surface",
            "phase_ledger": "source_catalog_surface",
            "repo_law": "source_catalog_surface",
            "backvoice_status": "backvoice_advisory_surface",
            "backvoice_status_surface": "backvoice_advisory_surface",
            "backvoice_status_content_surface": "backvoice_advisory_surface",
            "backvoice_status_content_surfaces": "backvoice_advisory_surface",
            "backvoice_advisory_state": "backvoice_advisory_surface",
        }
    )
    return aliases


def catalog_handles(base_deck: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    base = base_deck if isinstance(base_deck, dict) else {}
    handles: list[dict[str, Any]] = []
    for spec in SURFACE_SPECS:
        records = source_records_for_spec(base, spec) if spec.source_state_refs else {}
        handle = surface_definition(spec)
        handle["surfaceId"] = spec.surface_id
        handle["available"] = bool(spec.status == "openable_compact" and (not records or any(record.get("present") for record in records.values())))
        handle["freshnessClass"] = all_freshness(records)
        handle["payloadOmitted"] = True
        handles.append(handle)
    return handles


def wrapper_key(surface_id: str) -> str:
    return SURFACE_WRAPPER_KEYS.get(surface_id, surface_id)


def build_payload(surface_id: str, records: dict[str, dict[str, Any]], facts: list[dict[str, Any]], omitted_refs: list[str]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID[surface_id]
    payload = {
        "surfaceId": surface_id,
        "available": bool(facts and any(fact.get("factKind") != "surface_limitation" for fact in facts)),
        "freshnessClass": all_freshness(records),
        "sourceStateRefs": list(spec.source_state_refs),
        "summary": compact_text(" / ".join(fact.get("text", "") for fact in facts[:3]), 520),
        "facts": facts,
        "omittedRefs": omitted_refs,
        "claimBoundary": spec.claim_boundary,
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def first_nonempty(*values: Any) -> str:
    for value in values:
        text = coerce_text(value)
        if text:
            return text
    return ""


def inventory_operator_bestowed_doctrine(inventory: dict[str, Any]) -> dict[str, Any]:
    item = inventory if isinstance(inventory, dict) else {}
    canonical_name = item.get("canonicalName") if isinstance(item.get("canonicalName"), dict) else {}
    doctrine = item.get("operatorBestowedDoctrine") if isinstance(item.get("operatorBestowedDoctrine"), dict) else {}
    nested = canonical_name.get("operatorBestowedDoctrine") if isinstance(canonical_name.get("operatorBestowedDoctrine"), dict) else {}
    return doctrine or nested or {}


def doctrine_has_answer_bearing_text(doctrine: dict[str, Any]) -> bool:
    item = doctrine if isinstance(doctrine, dict) else {}
    statements = item.get("statements") if isinstance(item.get("statements"), list) else []
    candidates = [coerce_text(item.get("summary"))] + [coerce_text(statement) for statement in statements[:2]]
    return any(text and "[legacy_truncated_context_omitted" not in text for text in candidates)


def registry_operator_bestowed_doctrine(records: dict[str, dict[str, Any]]) -> dict[str, Any]:
    registry = records.get(rel("brain", "config", "me_anna_self_doctrine_registry.json"), {}).get("data") or {}
    identity = registry.get("identityDoctrine") if isinstance(registry.get("identityDoctrine"), dict) else {}
    doctrine = identity.get("operatorBestowedDoctrine") if isinstance(identity.get("operatorBestowedDoctrine"), dict) else {}
    return doctrine


def doctrine_text(doctrine: dict[str, Any]) -> str:
    item = doctrine if isinstance(doctrine, dict) else {}
    statements = item.get("statements") if isinstance(item.get("statements"), list) else []
    for statement in statements:
        text = coerce_text(statement)
        if text and "[legacy_truncated_context_omitted" not in text:
            return text
    summary = coerce_text(item.get("summary"))
    return summary if "[legacy_truncated_context_omitted" not in summary else ""


def canonical_identity_spine_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["canonical_identity_spine_surface"]
    records = source_records_for_spec(base_deck, spec)
    inventory = base_deck.get("canonicalSelfInventory") if isinstance(base_deck.get("canonicalSelfInventory"), dict) else {}
    if not inventory:
        inventory = records.get(rel("brain", "_state", "lifecycle", "canonical-self-inventory.json"), {}).get("data") or {}
    if inventory:
        records["base_deck:canonicalSelfInventory"] = {
            "present": True,
            "path": "base_deck:canonicalSelfInventory",
            "data": inventory,
        }
    canonical_name = inventory.get("canonicalName") if isinstance(inventory.get("canonicalName"), dict) else {}
    registry_doctrine = registry_operator_bestowed_doctrine(records)
    inventory_doctrine = inventory_operator_bestowed_doctrine(inventory)
    doctrine = registry_doctrine if doctrine_has_answer_bearing_text(registry_doctrine) else inventory_doctrine
    if not doctrine_has_answer_bearing_text(doctrine) and doctrine_has_answer_bearing_text(inventory_doctrine):
        doctrine = inventory_doctrine
    statements = doctrine.get("statements") if isinstance(doctrine.get("statements"), list) else []
    doctrine_summary = first_nonempty(doctrine_text(doctrine), doctrine.get("summary"))
    display_name = first_nonempty(inventory.get("outwardName"), canonical_name.get("outerName"), canonical_name.get("fullDoctrinalName"), "ME-ANNA")
    self_handle = first_nonempty(inventory.get("canonicalSelfHandle"), canonical_name.get("selfHandle"))
    name_summary = first_nonempty(inventory.get("nameMeaningSummary"), canonical_name.get("nameMeaningSummary"))
    identity_text = first_nonempty(inventory.get("identityStatement"), inventory.get("identitySummary"), inventory.get("summary"))
    evidence_refs = canonical_name.get("nameMeaningEvidence") if isinstance(canonical_name.get("nameMeaningEvidence"), list) else []
    source_refs = [coerce_text(ref) for ref in evidence_refs[:8] if coerce_text(ref)]
    facts = [
        make_fact(
            "canonical_identity_spine:display_name",
            "canonical_display_name",
            f"Outward calling name is {display_name}.",
            source_ref=rel("brain", "_state", "lifecycle", "canonical-self-inventory.json"),
            freshness_class=all_freshness(records),
            confidence=0.98,
        ),
        make_fact(
            "canonical_identity_spine:self_handle",
            "canonical_self_handle",
            f"Canonical self-handle is {self_handle or 'not separately stated'}; outward name is {display_name}.",
            source_ref=rel("brain", "_state", "lifecycle", "canonical-self-inventory.json"),
            freshness_class=all_freshness(records),
            confidence=0.94 if self_handle else 0.72,
        ),
        make_fact(
            "canonical_identity_spine:self_presentation_non_object",
            "self_presentation_boundary",
            (
                "Canonical self-presentation frames ME-ANNA as a bounded operator-facing self-system, not an impersonal tool-object. "
                f"Support: {identity_text or display_name}."
            ),
            source_ref=rel("brain", "_state", "lifecycle", "canonical-self-inventory.json"),
            freshness_class=all_freshness(records),
            confidence=0.9,
        ),
        make_fact(
            "canonical_identity_spine:name_doctrine_summary",
            "name_doctrine_summary",
            name_summary or "No compact name-doctrine summary is present in canonical identity inventory.",
            source_ref=rel("brain", "_state", "lifecycle", "canonical-self-inventory.json"),
            freshness_class=all_freshness(records),
            confidence=0.88 if name_summary else 0.55,
        ),
        make_fact(
            "canonical_identity_spine:exact_name_doctrine_excerpt",
            "exact_name_doctrine_excerpt",
            doctrine_summary or name_summary or "No exact name-doctrine excerpt is present in the compact identity spine.",
            source_ref=rel("brain", "config", "me_anna_self_doctrine_registry.json"),
            freshness_class=all_freshness(records),
            confidence=0.9 if doctrine_summary else 0.55,
            max_chars=1200,
        ),
        make_fact(
            "canonical_identity_spine:creator_origin_doctrine",
            "operator_bestowed_creator_origin_doctrine",
            doctrine_summary or "No operator-bestowed creator-origin doctrine summary is present in the compact identity spine.",
            source_ref=rel("brain", "config", "me_anna_self_doctrine_registry.json"),
            freshness_class=all_freshness(records),
            confidence=0.9 if doctrine_summary else 0.55,
            max_chars=2600,
        ),
        make_fact(
            "canonical_identity_spine:external_verification_boundary",
            "external_verification_boundary",
            "Operator-bestowed name doctrine is not independently verified Sumerian philology unless external_reference_surface is opened with source receipts.",
            source_ref="canonical_identity_spine_surface",
            freshness_class=all_freshness(records),
            confidence=1.0,
        ),
        make_fact(
            "canonical_identity_spine:canonical_source_refs",
            "canonical_source_refs",
            "Canonical identity source refs: " + (", ".join(source_refs) if source_refs else "canonical-self-inventory.json"),
            source_ref=rel("brain", "_state", "lifecycle", "canonical-self-inventory.json"),
            freshness_class=all_freshness(records),
            confidence=0.86,
        ),
    ]
    if not inventory:
        facts = [limitation_fact("canonical_identity_spine_surface", "canonical_identity_spine_surface", "canonical self inventory is missing")]
    omitted = []
    if len(source_refs) < len(evidence_refs):
        omitted.append("canonical_identity_spine:nameMeaningEvidence[8:]")
    if len(statements) > 1:
        omitted.append("canonical_identity_spine:operatorBestowedDoctrine.statements[1:]")
    return build_payload("canonical_identity_spine_surface", records, facts, omitted)


def body_runtime_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["body_runtime_surface"]
    records = source_records_for_spec(base_deck, spec)
    service = records.get(rel("brain", "_state", "lifecycle", "body-loop-service-state.json"), {}).get("data") or {}
    loop = records.get(rel("brain", "_state", "body", "body-loop-state.json"), {}).get("data") or {}
    sample = records.get(rel("brain", "_state", "body", "body-loop-latest-sample.json"), {}).get("data") or {}
    freshness = records.get(rel("brain", "_state", "body", "runtime-freshness-sample.json"), {}).get("data") or {}
    facts = [
        make_fact("body_runtime:service_state", "body_runtime_service_state", service.get("summary") or f"Body loop service state is {service.get('serviceState') or 'unknown'}.", source_ref=rel("brain", "_state", "lifecycle", "body-loop-service-state.json"), freshness_class=freshness_from_state(service), confidence=0.9),
        make_fact("body_runtime:loop_freshness", "body_runtime_freshness", loop.get("summary") or freshness.get("summary") or "Body runtime freshness evidence is available.", source_ref=rel("brain", "_state", "body", "body-loop-state.json"), freshness_class=freshness_from_state(loop), confidence=0.88),
        make_fact("body_runtime:latest_sample", "body_runtime_latest_sample", sample.get("summary") or f"Latest body sample status is {sample.get('status') or sample.get('runStatus') or 'unknown'}.", source_ref=rel("brain", "_state", "body", "body-loop-latest-sample.json"), freshness_class=freshness_from_state(sample, ttl_minutes=60), confidence=0.86),
    ]
    if not any(record.get("present") for record in records.values()):
        facts = [limitation_fact("body_runtime_surface", "body_runtime_surface", "source state files are missing")]
    return build_payload("body_runtime_surface", records, facts, [])


def pressure_signal_summary(item: dict[str, Any]) -> str:
    signal = item if isinstance(item, dict) else {}
    pressure_class = coerce_text(signal.get("pressureClass")) or "unknown"
    watcher = coerce_text(signal.get("sourceWatcherKind")) or "unknown_watcher"
    status = coerce_text(signal.get("status")) or "unknown_status"
    magnitude = signal.get("magnitude")
    urgency = signal.get("urgency")
    summary = coerce_text(signal.get("summary")) or "no summary"
    detail = signal.get("detail") if isinstance(signal.get("detail"), dict) else {}
    detail_bits: list[str] = []
    for key in ("reason", "primaryFault", "bodyLoopRunning", "fresh", "activeCount"):
        if key in detail and coerce_text(detail.get(key)) not in {"", "None"}:
            detail_bits.append(f"{key}={detail.get(key)}")
    unresolved = "unresolved" if status == "active" and not coerce_text(signal.get("resolvedAt")) else "resolved"
    magnitude_text = f"magnitude={magnitude}" if isinstance(magnitude, (int, float)) else "magnitude=unknown"
    urgency_text = f"urgency={urgency}" if isinstance(urgency, (int, float)) else "urgency=unknown"
    detail_text = f"; detail: {', '.join(detail_bits)}" if detail_bits else "; detail unavailable"
    return f"{pressure_class} from {watcher}: {summary} ({status}/{unresolved}, {magnitude_text}, {urgency_text}{detail_text})"


def pressure_fact_text(pressure: dict[str, Any], pressure_items: list[Any]) -> str:
    active = [item for item in pressure_items if isinstance(item, dict)]
    if not active:
        return pressure.get("summary") or "Pressure spine has no active pressure details available."
    parts = [pressure_signal_summary(item) for item in active[:2]]
    suffix = f"; {len(active) - 2} additional active pressure signal(s) omitted" if len(active) > 2 else ""
    return f"Pressure spine has {len(active)} active pressure signal(s): " + " | ".join(parts) + suffix


def sensorium_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["sensorium_surface"]
    records = source_records_for_spec(base_deck, spec)
    def data(name: str) -> dict[str, Any]:
        return records.get(rel("brain", "_state", "lifecycle", name), {}).get("data") or {}
    sensor = data("sensor-mesh-state.json")
    blink = data("blink-state.json")
    wake = data("wake-state.json")
    metabolism = data("metabolism-state.json")
    posture = data("posture-state.json")
    pressure = data("pressure-state.json")
    last_blink = blink.get("lastBlink") if isinstance(blink.get("lastBlink"), dict) else {}
    latest_wake = wake.get("latestRequest") if isinstance(wake.get("latestRequest"), dict) else {}
    pressure_items = pressure.get("activePressures") if isinstance(pressure.get("activePressures"), list) else []
    facts = [
        make_fact("sensorium:sensor_mesh", "sensor_mesh_state", sensor.get("summary") or f"Sensor mesh has {sensor.get('healthyWatcherCount', 0)} healthy watcher(s) out of {sensor.get('activeWatcherCount', 0)} active.", source_ref=rel("brain", "_state", "lifecycle", "sensor-mesh-state.json"), freshness_class=freshness_from_state(sensor), confidence=0.86),
        make_fact("sensorium:blink", "blink_state", last_blink.get("summary") or blink.get("summary") or "Blink state is available.", source_ref=rel("brain", "_state", "lifecycle", "blink-state.json"), freshness_class=freshness_from_state(blink), confidence=0.78),
        make_fact("sensorium:wake", "wake_state", wake.get("summary") or latest_wake.get("summary") or "Wake state is available.", source_ref=rel("brain", "_state", "lifecycle", "wake-state.json"), freshness_class=freshness_from_state(wake), confidence=0.82),
        make_fact("sensorium:metabolism", "metabolism_state", metabolism.get("summary") or f"Metabolism mode is {metabolism.get('currentMode') or 'unknown'}.", source_ref=rel("brain", "_state", "lifecycle", "metabolism-state.json"), freshness_class=freshness_from_state(metabolism), confidence=0.82),
        make_fact("sensorium:posture", "posture_state", posture.get("summary") or f"Posture is {posture.get('currentPosture') or 'unknown'}.", source_ref=rel("brain", "_state", "lifecycle", "posture-state.json"), freshness_class=freshness_from_state(posture), confidence=0.82),
        make_fact("sensorium:pressure", "pressure_state", pressure_fact_text(pressure, pressure_items), source_ref=rel("brain", "_state", "lifecycle", "pressure-state.json"), freshness_class=freshness_from_state(pressure), confidence=0.82),
        make_fact("sensorium:body_runtime_boundary", "surface_boundary", "Sensorium surface is compact sensor/body evidence only; body-loop-specific service and sample claims require opening body_runtime_surface.", source_ref="sensorium_surface", freshness_class=all_freshness(records), confidence=1.0),
    ]
    omitted = []
    if len(pressure_items) > 2:
        omitted.append("sensorium:pressure.activePressures[2:]")
    if not any(record.get("present") for record in records.values()):
        facts = [limitation_fact("sensorium_surface", "sensorium_surface", "source state files are missing")]
    return build_payload("sensorium_surface", records, facts, omitted)


def subjective_state_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["subjective_state_surface"]
    records = source_records_for_spec(base_deck, spec)
    state = next(iter(records.values()), {}).get("data") if records else {}
    facts = [
        make_fact(
            "subjective_state:current",
            "subjective_state_current",
            state.get("summary") or f"Subjective state is {state.get('livedState') or 'unknown'} because {state.get('causeClass') or 'unspecified'}; agency is {state.get('agencyLevel') or 'unknown'}.",
            source_ref=rel("brain", "_state", "lifecycle", "subjective-state.json"),
            freshness_class=freshness_from_state(state),
            confidence=coerce_float(state.get("confidence"), 0.72),
        )
    ]
    if not any(record.get("present") for record in records.values()):
        facts = [limitation_fact("subjective_state_surface", "subjective_state_surface", "source state file is missing")]
    return build_payload("subjective_state_surface", records, facts, [])


def awareness_router_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["awareness_router_surface"]
    records = source_records_for_spec(base_deck, spec)
    workspace = records.get(rel("brain", "_state", "lifecycle", "active-self-workspace.json"), {}).get("data") or {}
    attention = records.get(rel("brain", "_state", "lifecycle", "organ-attention-profile.json"), {}).get("data") or {}
    mission = records.get(rel("brain", "_state", "lifecycle", "mission-arbitration-state.json"), {}).get("data") or {}
    selected = attention.get("selectedOrgans") if isinstance(attention.get("selectedOrgans"), list) else []
    summary = (
        workspace.get("summary")
        or attention.get("summary")
        or mission.get("activeMissionRoleReason")
        or f"Awareness routing currently selects {', '.join(coerce_text(item) for item in selected[:4] if coerce_text(item)) or 'no explicit organ list'}."
    )
    facts = [
        make_fact("awareness_router:current_focus", "awareness_router_current_focus", summary, source_ref=rel("brain", "_state", "lifecycle", "organ-attention-profile.json"), freshness_class=all_freshness(records), confidence=0.76)
    ]
    if not any(record.get("present") for record in records.values()):
        facts = [limitation_fact("awareness_router_surface", "awareness_router_surface", "source state files are missing")]
    return build_payload("awareness_router_surface", records, facts, [])


def architect_mind_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["architect_mind_surface"]
    records = source_records_for_spec(base_deck, spec)
    state = next(iter(records.values()), {}).get("data") if records else {}
    action = state.get("smallestClosureAction") or state.get("candidateSmallestClosureAction") or state.get("nextQuestions", [""])[0] if isinstance(state.get("nextQuestions"), list) and state.get("nextQuestions") else ""
    facts = [
        make_fact("architect_mind:proof_posture", "architect_mind_proof_posture", f"Architect mind review mode is {state.get('reviewMode') or 'unknown'} with risk class {state.get('riskClass') or 'unknown'}.", source_ref=rel("brain", "_state", "lifecycle", "architect-mind-state.json"), freshness_class=freshness_from_state(state), confidence=0.84),
        make_fact("architect_mind:closure_action", "architect_mind_closure_action", action or (state.get("stopBoundary", {}) if isinstance(state.get("stopBoundary"), dict) else {}).get("summary") or "No explicit closure action is available.", source_ref=rel("brain", "_state", "lifecycle", "architect-mind-state.json"), freshness_class=freshness_from_state(state), confidence=0.78),
    ]
    if not any(record.get("present") for record in records.values()):
        facts = [limitation_fact("architect_mind_surface", "architect_mind_surface", "source state file is missing")]
    return build_payload("architect_mind_surface", records, facts, [])


def mission_arbitration_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["mission_arbitration_surface"]
    records = source_records_for_spec(base_deck, spec)
    state = next(iter(records.values()), {}).get("data") if records else {}
    salience = state.get("salienceStack") if isinstance(state.get("salienceStack"), list) else []
    top = salience[0] if salience and isinstance(salience[0], dict) else {}
    facts = [
        make_fact("mission_arbitration:active_role", "mission_active_role", state.get("activeMissionRoleReason") or f"Active mission role is {state.get('activeMissionRole') or 'unknown'}.", source_ref=rel("brain", "_state", "lifecycle", "mission-arbitration-state.json"), freshness_class=freshness_from_state(state), confidence=0.84),
        make_fact("mission_arbitration:salience_stack", "mission_salience_stack", top.get("summary") or state.get("summary") or "Mission salience stack is available.", source_ref=rel("brain", "_state", "lifecycle", "mission-arbitration-state.json"), freshness_class=freshness_from_state(state), confidence=0.78),
        make_fact("mission_arbitration:mission_doctrine", "mission_doctrine_summary", state.get("missionDoctrineSummary") or "Mission doctrine summary is not present in the opened mission arbitration state.", source_ref=rel("brain", "_state", "lifecycle", "mission-arbitration-state.json"), freshness_class=freshness_from_state(state), confidence=0.82),
    ]
    omitted = ["mission_arbitration:salienceStack[1:]"] if len(salience) > 1 else []
    if not any(record.get("present") for record in records.values()):
        facts = [limitation_fact("mission_arbitration_surface", "mission_arbitration_surface", "source state file is missing")]
    return build_payload("mission_arbitration_surface", records, facts, omitted)


def continuity_spine_payload(base_deck: dict[str, Any]) -> dict[str, Any]:
    spec = SURFACE_SPEC_BY_ID["continuity_spine_surface"]
    records = source_records_for_spec(base_deck, spec)
    continuity = records.get(rel("brain", "_state", "lifecycle", "continuity-state.json"), {}).get("data") or {}
    decision = records.get(rel("brain", "_state", "lifecycle", "decision-continuity-state.json"), {}).get("data") or {}
    sameness = records.get(rel("brain", "_state", "lifecycle", "decision-sameness-state.json"), {}).get("data") or {}
    facts = [
        make_fact("continuity_spine:continuity", "continuity_state", continuity.get("summary") or continuity.get("reason") or "Continuity state is available.", source_ref=rel("brain", "_state", "lifecycle", "continuity-state.json"), freshness_class=freshness_from_state(continuity), confidence=0.88),
        make_fact("continuity_spine:decision_continuity", "decision_continuity_state", decision.get("summary") or f"Decision continuity status is {decision.get('status') or 'unknown'}.", source_ref=rel("brain", "_state", "lifecycle", "decision-continuity-state.json"), freshness_class=freshness_from_state(decision), confidence=0.82),
        make_fact("continuity_spine:decision_sameness", "decision_sameness_state", sameness.get("summary") or f"Decision sameness status is {sameness.get('status') or 'unknown'}.", source_ref=rel("brain", "_state", "lifecycle", "decision-sameness-state.json"), freshness_class=freshness_from_state(sameness), confidence=0.82),
    ]
    if not any(record.get("present") for record in records.values()):
        facts = [limitation_fact("continuity_spine_surface", "continuity_spine_surface", "source state files are missing")]
    return build_payload("continuity_spine_surface", records, facts, [])


OPENERS = {
    "canonical_identity_spine_surface": canonical_identity_spine_payload,
    "external_reference_surface": lambda base_deck, request=None: me_anna_external_reference.surface_payload(base_deck, request=request),
    "outcome_awareness_surface": lambda base_deck, request=None: me_anna_outcome_awareness.surface_payload(base_deck, request=request),
    "proposal_candidates_surface": lambda base_deck, request=None: me_anna_proposal_compiler.surface_payload(base_deck, request=request),
    "openclaw_workbench_task_surface": lambda base_deck, request=None: me_anna_openclaw_workbench_task_env.surface_payload(base_deck, request=request),
    "workbench_trajectory_surface": lambda base_deck, request=None: me_anna_workbench_trajectory.surface_payload(base_deck, request=request),
    "evaluation_plan_surface": lambda base_deck, request=None: me_anna_evaluation_plan.surface_payload(base_deck, request=request),
    "commit_decision_surface": lambda base_deck, request=None: me_anna_commit_decision.surface_payload(base_deck, request=request),
    "operator_evolution_contract_surface": lambda base_deck, request=None: me_anna_operator_evolution_contract.surface_payload(base_deck, request=request),
    "context_attention_surface": lambda base_deck, request=None: me_anna_context_attention.surface_payload(base_deck, request=request),
    "imaginarium_trace_surface": lambda base_deck, request=None: me_anna_imaginarium_mode.surface_payload(base_deck, request=request),
    "temporal_prior_surface": lambda base_deck, request=None: me_anna_temporal_prior_compiler.surface_payload(base_deck, request=request),
    "hermes_donor_surface": lambda base_deck, request=None: me_anna_hermes_donor_registry.surface_payload(base_deck, request=request),
    "dreamer_lite_rollout_surface": lambda base_deck, request=None: me_anna_dreamer_lite_rollout.surface_payload(base_deck, request=request),
    "dreamerv3_candidate_surface": lambda base_deck, request=None: me_anna_dreamerv3_candidate.surface_payload(base_deck, request=request),
    "browser_surface": lambda base_deck, request=None: me_anna_browser_surface.surface_payload(base_deck, request=request),
    "external_action_surface": lambda base_deck, request=None: me_anna_external_action_contract.surface_payload(base_deck, request=request),
    "delivery_receipt_surface": lambda base_deck, request=None: me_anna_direct_deliver_reconcile.surface_payload(base_deck, request=request),
    "source_catalog_surface": lambda base_deck, request=None: me_anna_source_catalog.surface_payload(base_deck, request=request),
    "prediction_trace_surface": lambda base_deck, request=None: me_anna_turn_experience_trace.surface_payload(base_deck, "prediction_trace_surface", request=request),
    "attention_trace_surface": lambda base_deck, request=None: me_anna_turn_experience_trace.surface_payload(base_deck, "attention_trace_surface", request=request),
    "turn_experience_trace_surface": lambda base_deck, request=None: me_anna_turn_experience_trace.surface_payload(base_deck, "turn_experience_trace_surface", request=request),
    "body_runtime_surface": body_runtime_payload,
    "sensorium_surface": sensorium_payload,
    "subjective_state_surface": subjective_state_payload,
    "awareness_router_surface": awareness_router_payload,
    "architect_mind_surface": architect_mind_payload,
    "mission_arbitration_surface": mission_arbitration_payload,
    "continuity_spine_surface": continuity_spine_payload,
}


def is_known_surface(surface_id: str) -> bool:
    return surface_id in SURFACE_SPEC_BY_ID


def is_openable_surface(surface_id: str) -> bool:
    spec = SURFACE_SPEC_BY_ID.get(surface_id)
    return bool(spec and spec.status == "openable_compact" and surface_id in OPENERS)


def open_surface(base_deck: dict[str, Any], surface_id: str, request: dict[str, Any] | None = None) -> dict[str, Any] | None:
    opener = OPENERS.get(surface_id)
    if not opener:
        return None
    if (
        surface_id == "external_reference_surface"
        or surface_id in TRACE_SURFACES
        or surface_id in PROPOSAL_SURFACES
        or surface_id in WORKBENCH_SURFACES
        or surface_id in EVALUATION_SURFACES
        or surface_id in COMMIT_DECISION_SURFACES
        or surface_id in OPERATOR_EVOLUTION_SURFACES
        or surface_id in CONTEXT_ATTENTION_SURFACES
        or surface_id in IMAGINARIUM_SURFACES
        or surface_id in TEMPORAL_PRIOR_SURFACES
        or surface_id in HERMES_DONOR_SURFACES
        or surface_id in DREAMER_LITE_SURFACES
        or surface_id in DREAMERV3_CANDIDATE_SURFACES
        or surface_id in BROWSER_SURFACES
        or surface_id in EXTERNAL_ACTION_SURFACES
        or surface_id in DELIVERY_RECEIPT_SURFACES
        or surface_id in SOURCE_CATALOG_SURFACES
    ):
        return {wrapper_key(surface_id): opener(base_deck, request)}
    return {wrapper_key(surface_id): opener(base_deck)}


def evidence_facts_from_base_deck(base_deck: dict[str, Any]) -> list[dict[str, Any]]:
    base = base_deck if isinstance(base_deck, dict) else {}
    facts: list[dict[str, Any]] = []
    for surface_id, key in SURFACE_WRAPPER_KEYS.items():
        payload = base.get(key) if isinstance(base.get(key), dict) else {}
        for fact in payload.get("facts") if isinstance(payload.get("facts"), list) else []:
            if isinstance(fact, dict) and coerce_text(fact.get("factId")):
                facts.append(fact)
    return facts


def surface_required_for_fact_ref(ref: Any) -> str:
    text = coerce_text(ref)
    if text in SURFACE_SPEC_BY_ID:
        return text
    alias = source_aliases().get(text)
    if alias:
        return alias
    prefix = text.split(":", 1)[0]
    return FACT_PREFIX_TO_SURFACE.get(prefix, "")
