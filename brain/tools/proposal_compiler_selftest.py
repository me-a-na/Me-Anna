#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_proposal_compiler as compiler
import me_anna_surface_opening as surfaces
import me_anna_turn_experience_trace as traces
from turn_experience_trace_selftest import build_bundle


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def build_workspace() -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(prefix="p16-proposals-", dir=str(tmp_root)))


def make_failed_trace(turn_id: str) -> dict:
    bundle = build_bundle(turn_id)
    bundle["visibleAnswerValidation"] = {"status": "FAIL", "issues": ["open_more_required:subjective_state_surface"]}
    shadow = bundle["turnUnderstandingEvidence"]["mainCtlShadow"]
    shadow["validation"] = {"status": "FAIL", "issues": ["unsupported_claim"]}
    shadow["selectedEvidenceDeck"]["surfaceOpenFailures"] = ["surface_not_openable_yet:external_reference_surface"]
    shadow["surfaceRequirementReconciliation"] = {
        "kind": "surface_requirement_reconciliation_v1",
        "conflictClasses": ["explicit_no_extra_vs_required_surface"],
        "missingRequiredSurfaceIds": ["subjective_state_surface"],
        "acceptedSurfaceIds": ["subjective_state_surface"],
        "outcome": "retry_with_required_surfaces",
    }
    return traces.compile_turn_experience_trace(bundle, compiled_at=f"2026-05-02T10:{turn_id[-2:]}:00Z")


def event_count(path: pathlib.Path) -> int:
    if not path.exists():
        return 0
    return len([line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()])


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace()

    first = make_failed_trace("turn-p16-01")
    result1 = compiler.persist_proposal_candidates_from_trace(workspace, first, compiled_at="2026-05-02T10:01:05Z")
    require(result1.get("status") == "PASS", f"first compile failed: {result1}", failures)
    candidates1 = result1.get("candidates") if isinstance(result1.get("candidates"), list) else []
    require(candidates1, "first compile produced no candidates", failures)
    surface_candidate = next((item for item in candidates1 if item.get("candidateUpdateKind") == "surface_requirement_reconciliation"), {})
    require(surface_candidate.get("status") == "candidate_only", f"first surface candidate should be candidate_only: {surface_candidate}", failures)
    require(surface_candidate.get("authority", {}).get("mayMutate") is False, "candidate must not mutate", failures)
    require("no_prompt_word_semantic_ownership" in surface_candidate.get("forbiddenRegressionHints", []), "lexical ownership guard missing", failures)

    second = make_failed_trace("turn-p16-02")
    result2 = compiler.persist_proposal_candidates_from_trace(workspace, second, compiled_at="2026-05-02T10:02:05Z")
    candidates2 = result2.get("candidates") if isinstance(result2.get("candidates"), list) else []
    surface_candidate2 = next((item for item in candidates2 if item.get("candidateUpdateKind") == "surface_requirement_reconciliation"), {})
    require(surface_candidate2.get("status") == "needs_evaluation", f"repeated candidate should need evaluation: {surface_candidate2}", failures)
    require(int(surface_candidate2.get("occurrenceCount") or 0) >= 2, "repeated candidate occurrence count missing", failures)
    require(surface_candidate2.get("futureBacktraceSlots", {}).get("evaluationPlan"), "P17 backtrace slot missing", failures)
    require(surface_candidate2.get("futureBacktraceSlots", {}).get("commitDecision"), "P18 backtrace slot missing", failures)
    require(surface_candidate2.get("futureBacktraceSlots", {}).get("cfc", {}).get("recurrenceKey"), "P21 recurrence slot missing", failures)
    require(surface_candidate2.get("futureBacktraceSlots", {}).get("dreamerLite", {}).get("candidateAction"), "P23 candidate action slot missing", failures)
    require(surface_candidate2.get("futureBacktraceSlots", {}).get("dreamerV3", {}).get("activatesLearnedWorldModel") is False, "P24 must stay inactive", failures)

    severe = traces.compile_turn_experience_trace(build_bundle("turn-p16-severe"), compiled_at="2026-05-02T10:03:00Z")
    severe["deliveryRefs"]["status"] = "missing_message_id"
    severe["deliveryRefs"]["deliveryMessageId"] = ""
    severe["outcomeTrace"]["delivered"] = False
    severe_result = compiler.persist_proposal_candidates_from_trace(workspace, severe, compiled_at="2026-05-02T10:03:05Z")
    severe_candidate = next((item for item in severe_result.get("candidates", []) if item.get("candidateUpdateKind") == "delivery_receipt_persistence"), {})
    require(severe_candidate.get("status") == "needs_evaluation", f"single severe receipt failure should need evaluation: {severe_candidate}", failures)
    require(severe_candidate.get("riskTier") == "high", "receipt failure risk must be high", failures)

    budget = traces.compile_turn_experience_trace(build_bundle("turn-p16-budget"), compiled_at="2026-05-02T10:04:00Z")
    budget["budget"]["budgetClass"] = "soft_over_target"
    budget_result = compiler.persist_proposal_candidates_from_trace(workspace, budget, compiled_at="2026-05-02T10:04:05Z")
    budget_candidate = next((item for item in budget_result.get("candidates", []) if item.get("candidateUpdateKind") == "budget_context_diet_advisory"), {})
    require(budget_candidate.get("riskTier") == "low", f"budget candidate should be low-risk advisory: {budget_candidate}", failures)
    require(budget_candidate.get("status") == "candidate_only", "first budget advisory must not become a refusal/eval", failures)

    external = traces.compile_turn_experience_trace(build_bundle("turn-p16-external"), compiled_at="2026-05-02T10:05:00Z")
    external["surfaceRefs"]["openedSurfaceIds"] = ["external_reference_surface"]
    external["actionTrace"]["actions"].append({"action": "search_fetch", "refs": ["external_reference_surface"], "status": "observed_read_only"})
    external_result = compiler.persist_proposal_candidates_from_trace(
        workspace,
        external,
        outcome_record={"externalVerificationStatus": "not_substantively_verified"},
        compiled_at="2026-05-02T10:05:05Z",
    )
    external_candidate = next((item for item in external_result.get("candidates", []) if item.get("candidateUpdateKind") == "external_reference_backend_or_query"), {})
    require(external_candidate.get("targetSurface") == "external_reference_surface", "external-reference candidate must target external surface", failures)

    write_gap = traces.compile_turn_experience_trace(build_bundle("turn-p16-write"), compiled_at="2026-05-02T10:06:00Z")
    write_result = compiler.persist_proposal_candidates_from_trace(
        workspace,
        write_gap,
        outcome_record={"writeResults": [{"writerKey": "memory_write", "status": "failed", "writeId": "write-fail"}]},
        compiled_at="2026-05-02T10:06:05Z",
    )
    write_candidate = next((item for item in write_result.get("candidates", []) if item.get("candidateUpdateKind") == "write_contract_or_outcome_awareness"), {})
    require(write_candidate.get("approvalRequired") is True, "write candidate must require approval/evaluation later", failures)

    state_path = workspace / compiler.PROPOSAL_STATE_REL
    events_path = workspace / compiler.PROPOSAL_EVENTS_REL
    state = json.loads(state_path.read_text(encoding="utf-8"))
    require(state.get("available") is True, "proposal compiler state not available", failures)
    require(event_count(events_path) >= 5, "proposal events were not appended", failures)

    selected = surfaces.open_selected_surfaces(
        {
            "turnId": "turn-p16-02",
            "threadId": "agent:main:telegram:direct:p16",
            "sourceCatalog": {"workspace": str(workspace)},
        },
        {"surfaceIds": ["proposal_candidates_surface"], "turnId": "turn-p16-02"},
    )
    payload = (selected.get("openedSurfaces", {}).get("proposal_candidates_surface") or {}).get("proposalCandidatesSurface", {})
    require(payload.get("surfaceId") == "proposal_candidates_surface", "proposal surface payload missing", failures)
    fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
    require("proposal_candidates:latest" in fact_ids, "proposal surface latest fact missing", failures)
    payload_text = json.dumps(payload, ensure_ascii=True, sort_keys=True)
    require("full_prompts" in payload_text and "raw_traces" in payload_text, "proposal surface must explicitly omit raw internals", failures)
    require("what is stable or unstable in your continuity right now?" not in payload_text, "proposal surface leaked raw prompt", failures)

    missing = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["proposal_candidates:latest"]}, {"openedSurfaceIds": []})
    require("open_more_required:proposal_candidates_surface" in missing, "proposal facts must require proposal surface", failures)
    satisfied = surfaces.open_more_validation_issues({"requiredFactsForAnswer": ["proposal_candidates:latest"]}, {"openedSurfaceIds": ["proposal_candidates_surface"]})
    require(not satisfied, "opened proposal surface must satisfy proposal fact refs", failures)

    if failures:
        raise SystemExit("FAIL proposal_compiler_selftest\n- " + "\n- ".join(failures))
    print("PASS proposal_compiler_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
