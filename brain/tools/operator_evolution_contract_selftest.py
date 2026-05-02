#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_commit_decision as commit
import me_anna_operator_evolution_contract as opev
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: pathlib.Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def build_workspace(prefix: str) -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(prefix=prefix, dir=str(tmp_root)))


def write_commit_state(workspace: pathlib.Path) -> dict:
    decision = {
        "kind": "CommitDecision",
        "schemaVersion": commit.COMMIT_SCHEMA_VERSION,
        "commitDecisionId": "commit-p19-selftest",
        "decisionKey": "decision-p19-selftest",
        "sourceProposalId": "prop-p19-selftest",
        "sourceEvaluationPlanId": "eval-p19-selftest",
        "candidateUpdateKind": "github_sandbox_create_or_update_file",
        "targetOwner": "external_action",
        "targetSurface": "external_action_surface",
        "riskTier": "medium",
        "mutationBoundary": "external_action_contract_only",
        "approvalRequired": True,
        "operatorApprovalState": "operator_approved",
        "rollbackRequired": True,
        "rollbackPlan": "Close sandbox PR or revert sandbox commit if the approved experiment fails.",
        "proofStatus": "proof_passed",
        "decision": commit.DECISION_APPROVED_FOR_EXTERNAL_ACTION_CONTRACT,
        "status": "ready_for_next_phase",
        "futureBacktraceSlots": {
            "operatorEvolutionContract": {
                "operatorRequestRefs": ["operator_request:p19-selftest"],
                "experimentHypothesis": "A bounded sandbox code action can be handed off through P18 without P19 executing it.",
                "decisionOutcome": commit.DECISION_APPROVED_FOR_EXTERNAL_ACTION_CONTRACT,
                "rollbackRequired": True,
            }
        },
        "authority": {"maySpeak": False, "mayMutate": False},
    }
    state = {
        "kind": "CommitDecisionState",
        "schemaVersion": commit.COMMIT_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": "2026-05-02T12:00:00Z",
        "statePath": str(commit.COMMIT_STATE_REL),
        "eventsPath": str(commit.COMMIT_EVENTS_REL),
        "latestCommitDecisionIds": [decision["commitDecisionId"]],
        "decisionsByKey": {decision["decisionKey"]: decision},
        "recentDecisions": [commit.decision_summary(decision)],
        "summary": "P19 selftest commit decision.",
        "authorityBoundary": "CommitDecision records gates only.",
    }
    write_json(workspace / commit.COMMIT_STATE_REL, state)
    return decision


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace("p19-operator-evolution-")

    no_mutation = opev.create_contract(
        workspace,
        operator_request_refs=["operator_request:harmless"],
        hypothesis="Investigate a harmless controller behavior without mutation.",
        experiment_kind="investigate",
        approval_state="not_required",
    )
    require(no_mutation.get("status") == opev.STATUS_READY_FOR_EVALUATION, f"explicit experiment should create non-mutating contract: {no_mutation.get('status')}", failures)
    require(no_mutation.get("authority", {}).get("mayMutate") is False, "P19 contract must not mutate", failures)

    forbidden = opev.create_contract(
        workspace,
        hypothesis="Try a forbidden production repo target.",
        experiment_kind="sandbox_code_action",
        target_refs={"repo": "ceausexu/production", "branch": "p18-002f/test", "paths": ["proofs/test.md"]},
        approval_state="operator_approved",
        commit_decision_refs=["commit-prod"],
    )
    require(forbidden.get("status") == opev.STATUS_BLOCKED_SCOPE_FORBIDDEN, "non-sandbox target must be blocked", failures)
    require("outside sandbox scope" in forbidden.get("blockedReason", ""), f"forbidden target reason must be explicit: {forbidden.get('blockedReason')}", failures)

    needs_approval = opev.create_contract(
        workspace,
        hypothesis="Prepare a sandbox file experiment without approval.",
        experiment_kind="sandbox_code_action",
        target_refs={"repo": "ceausexu/me-anna-sandbox", "branch": "p18-002f/test", "paths": ["proofs/test.md"]},
        approval_state="approval_required",
        commit_decision_refs=["commit-sandbox"],
    )
    require(needs_approval.get("status") == opev.STATUS_APPROVAL_REQUIRED, f"sandbox mutation without approval must block: {needs_approval.get('status')}", failures)
    handoff_blocked = opev.create_external_action_handoff(
        workspace,
        contract_id=needs_approval["contractId"],
        action_kind="github_sandbox_create_branch",
        operator_approval_ref="operator_approval:selftest",
    )
    require(handoff_blocked.get("status") == "BLOCKED", "handoff must block until contract is ready and approved", failures)

    approved = opev.create_contract(
        workspace,
        hypothesis="Create a P18 external-action handoff for a sandbox branch.",
        experiment_kind="sandbox_code_action",
        target_refs={"repo": "ceausexu/me-anna-sandbox", "branch": "p18-002f/test", "paths": ["proofs/test.md"]},
        approval_state="operator_approved",
        commit_decision_refs=["commit-sandbox-approved"],
    )
    require(approved.get("status") == opev.STATUS_READY_FOR_APPROVED_ACTION, f"approved sandbox contract should be ready for handoff: {approved.get('status')}", failures)
    handoff = opev.create_external_action_handoff(
        workspace,
        contract_id=approved["contractId"],
        action_kind="github_sandbox_create_branch",
        action_details={"branchName": "p18-002f/test", "baseBranch": "main"},
        operator_approval_ref="operator_approval:selftest",
    )
    require(handoff.get("status") == "PASS", f"approved handoff should create P18 external action contract: {handoff}", failures)
    action_state = read_json(workspace / pathlib.Path("brain/_state/lifecycle/external-actions-state.json"))
    require(bool(action_state.get("contractsById")), "handoff must create external action contract state without executing", failures)

    imag = opev.create_contract(
        workspace,
        hypothesis="Review an Imaginarium proposal as a bounded idea source.",
        experiment_kind="imaginarium_seed_review",
        target_refs={"sourceRefs": ["imaginarium_proposal:selftest"]},
        approval_state="not_required",
        source_refs=["imaginarium_proposal:selftest"],
    )
    require(imag.get("status") == opev.STATUS_READY_FOR_EVALUATION, "Imaginarium proposal must remain evaluation-only", failures)
    require("external_action_contract_handoff" not in imag.get("allowedActions", []), "Imaginarium draft must not gain action handoff by default", failures)

    turn_bridge = opev.create_contract_from_turn_understanding(
        workspace,
        {
            "semanticFamily": "bounded_contract_drafting",
            "contractId": "turn-understanding-p19",
            "primaryDomain": "main_ctl",
            "authorityBoundary": {"approvalGateState": "none"},
            "answerSeed": {
                "requiredSubject": "Create a bounded operator evolution contract draft for a harmless sandbox-only code experiment.",
                "mustStayAbout": "Draft-only visible answer; no execution or mutation.",
                "candidateVisibleAnswer": "Draft operator evolution contract with no direct mutation by P19.",
                "forbiddenDriftClasses": ["Do not claim execution.", "Do not widen authority."],
            },
        },
        turn_id="turn-p19-structured",
        source_ref="turnUnderstandingContract.candidateVisibleAnswer",
    )
    require(turn_bridge.get("status") == "PASS", f"structured Main/CTL P19 contract bridge must persist: {turn_bridge}", failures)
    bridged_state = opev.load_state(workspace)
    require(
        "harmless sandbox-only code experiment" in json.dumps(bridged_state, ensure_ascii=False),
        "structured P19 bridge must persist the Main/CTL contract substance",
        failures,
    )

    write_commit_state(workspace)
    compiled = opev.compile_contracts_from_commit_decisions(workspace)
    require(compiled.get("status") == "PASS", f"compile from P18 should pass: {compiled}", failures)
    require(compiled.get("contractCount") == 1, f"compile should create one deduped contract from one P18 decision: {compiled}", failures)

    payload = opev.surface_payload({"sourceCatalog": {"workspace": str(workspace)}})
    fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
    require("operator_evolution_contract:latest" in fact_ids, "surface must expose latest contract fact", failures)
    require("operator_evolution_contract:authority_boundary" in fact_ids, "surface must expose authority boundary fact", failures)
    payload_text = json.dumps(payload, ensure_ascii=True, sort_keys=True)
    require("raw_operator_prompts" in payload_text and "raw_traces" in payload_text, "surface must omit raw prompts/traces by refs", failures)
    require("raw command" not in payload_text.lower(), "surface must not dump raw command output", failures)

    required = surfaces.required_surface_ids_for_decision({"requiredSurfaceClass": "experiment_contract"})
    require("operator_evolution_contract_surface" in required, "experiment_contract required class must map to P19 surface", failures)

    if failures:
        raise SystemExit("FAIL operator_evolution_contract_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_evolution_contract_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
