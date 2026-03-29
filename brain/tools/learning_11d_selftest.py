#!/usr/bin/env python3
"""11D learning scaffold regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_11d
import me_anna_ctl
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-"))

    route_opportunity = me_anna_11d.record_opportunity(
        workspace,
        {
            "sourceLane": "main",
            "sessionKey": "agent:main:test",
            "turnId": "turn-route-001",
            "opportunityClass": "mutation_phrase_miss",
            "targetSubsystem": "mutation_classifier",
            "candidateClass": "mutation_phrase_overlay",
            "rawPromptPreview": "lets make the ttl 5 hours, not 6",
            "expectedBehavior": {"primaryFamily": "mutation_planning_coding", "requestedMode": "implement", "changeTarget": "config"},
            "actualBehavior": {"primaryFamily": "operator_relationship"},
            "evidenceRefs": ["brain/_state/router/turn-route-audits.jsonl"],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": True,
            "sameSessionRetryClass": "ephemeral_overlay_retry",
        },
    )
    expect(bool((route_opportunity.get("record") or {}).get("opportunityId")), "11D should record mutation phrase opportunities", failures)

    synth_result = call_with_payload(me_anna_ctl.cmd_11d_synthesize, {}, workspace=workspace)
    synthesized = synth_result.get("candidates") if isinstance(synth_result.get("candidates"), list) else []
    expect(bool(synthesized), "11D synthesize should create at least one candidate from an open opportunity", failures)
    expect((workspace / me_anna_11d.EXPERIMENT_QUEUE_REL).exists(), "11D synthesize should materialize experiment-queue.json", failures)
    expect((workspace / me_anna_11d.EXPERIMENT_EVENTS_REL).exists(), "11D synthesize should append experiment-events.jsonl", failures)

    mutation_candidate = next((item for item in synthesized if me_anna_ctl.coerce_text(item.get("candidateClass")) == "mutation_phrase_overlay"), {})
    mutation_candidate_id = me_anna_ctl.coerce_text(mutation_candidate.get("candidateId"))
    expect(bool(mutation_candidate_id), "11D synthesize should emit a mutation_phrase_overlay candidate", failures)
    expect((workspace / me_anna_11d.CANDIDATE_PATCHES_DIR_REL / f"{mutation_candidate_id}.json").exists(), "11D synthesize should write candidate-patches artifact", failures)

    eval_result = call_with_payload(me_anna_ctl.cmd_11d_eval, {"candidateId": mutation_candidate_id}, workspace=workspace)
    expect(eval_result.get("status") == "PASS", "11D eval should run for synthesized candidates", failures)
    expect(me_anna_ctl.coerce_text((eval_result.get("report") or {}).get("status")) == "PASS", "mutation phrase overlay should pass deterministic eval", failures)
    expect((workspace / me_anna_11d.DECISION_LEDGER_REL).exists(), "11D eval should append decision-ledger.jsonl", failures)
    expect((workspace / me_anna_11d.REPLAY_SLICES_REL).exists(), "11D eval should write replay-slices.json", failures)

    canary_result = call_with_payload(me_anna_ctl.cmd_11d_canary_apply, {"candidateId": mutation_candidate_id, "sessionKey": "agent:main:test"}, workspace=workspace)
    expect(canary_result.get("status") == "PASS", "safe overlay candidate should canary-apply", failures)
    overlays = me_anna_11d.load_active_overlays(workspace)
    expect(r"\blets make\b" in me_anna_ctl.coerce_string_list(((overlays.get("mutationPhrasing") or {}) if isinstance(overlays.get("mutationPhrasing"), dict) else {}).get("imperativePatterns"), max_items=24), "canary-applied overlay should update active mutation imperative patterns", failures)
    expect((workspace / me_anna_11d.APPLY_ATTEMPTS_REL).exists(), "11D canary apply should append apply-attempts.jsonl", failures)
    expect((workspace / me_anna_11d.LEARNING_ROLLBACK_MANIFESTS_REL / f'{mutation_candidate_id}.json').exists(), "11D canary apply should write rollback manifest", failures)
    expect((workspace / me_anna_11d.BACKUP_RECORDS_DIR_REL / f'{mutation_candidate_id}.json').exists(), "11D canary apply should write backup record", failures)

    review_result = call_with_payload(me_anna_ctl.cmd_11d_review, {}, workspace=workspace)
    expect(review_result.get("status") == "PASS", "11D review should return current learning state", failures)
    expect(int(review_result.get("learningOpportunityCount") or 0) >= 1, "11D review should expose learningOpportunityCount", failures)
    expect(bool(review_result.get("activeLearningCandidate")), "11D review should expose activeLearningCandidate after canary apply", failures)
    expect(not bool(review_result.get("latestPromotion")), "latestPromotion should stay empty before any candidate is promoted", failures)

    retry_review = call_with_payload(me_anna_ctl.cmd_11d_retry_review, {}, workspace=workspace)
    expect(retry_review.get("status") == "PASS", "11D retry review should return the retry surface", failures)
    expect(me_anna_ctl.coerce_text((canary_result.get("postCheckResult") or {}).get("status")) == "PASS", "11D canary apply should run and pass post-apply verification", failures)
    expect(bool(me_anna_ctl.coerce_text(canary_result.get("backupRecordPath"))), "11D canary apply should expose backupRecordPath", failures)
    expect(bool(me_anna_ctl.coerce_text(canary_result.get("rollbackManifestPath"))), "11D canary apply should expose rollbackManifestPath", failures)
    backup_payload = me_anna_11d.read_json(workspace / me_anna_ctl.coerce_text(canary_result.get("backupRecordPath")), {})
    rollback_payload = me_anna_11d.read_json(workspace / me_anna_ctl.coerce_text(canary_result.get("rollbackManifestPath")), {})
    expect(bool(backup_payload.get("experimentId")), "backup record should capture experimentId", failures)
    expect(bool((backup_payload.get("previousHashes") if isinstance(backup_payload.get("previousHashes"), dict) else {})), "backup record should capture previousHashes", failures)
    expect(bool((rollback_payload.get("postApplyVerificationPlan") if isinstance(rollback_payload.get("postApplyVerificationPlan"), dict) else {})), "rollback manifest should carry postApplyVerificationPlan", failures)

    promoted_candidate = {}
    for _ in range(8):
        observation = me_anna_11d.increment_canary_observation(
            workspace,
            candidate_class="mutation_phrase_overlay",
            prompt_preview="lets make the ttl 5 hours, not 6",
            passed=True,
            source_ref="selftest-threshold",
        )
        maybe_promoted = observation.get("promotedCandidate") if isinstance(observation.get("promotedCandidate"), dict) else {}
        if maybe_promoted:
            promoted_candidate = maybe_promoted
            break
    expect(me_anna_ctl.coerce_text(promoted_candidate.get("candidateId")) == mutation_candidate_id, "11D canary observations should auto-promote once the threshold is met", failures)
    promoted_review = call_with_payload(me_anna_ctl.cmd_11d_review, {}, workspace=workspace)
    expect(me_anna_ctl.coerce_text((promoted_review.get("latestPromotion") or {}).get("candidateId")) == mutation_candidate_id, "11D review should expose latestPromotion after thresholded auto-promotion", failures)

    runtime_recipe_candidate = me_anna_11d.write_candidate(
        workspace,
        {
            "candidateId": "runtime-recipe-001",
            "candidateClass": "runtime_recipe_patch",
            "targetSubsystem": "reply_surface",
            "sourceOpportunityIds": ["manual-runtime-recipe"],
            "summary": "Runtime recipe patch candidate for typing TTL.",
            "replayCases": [{"promptPreview": "lets make the ttl 5 hours, not 6", "expectedBehavior": {"changeTarget": "config"}, "actualBehavior": {"verificationStatus": "partial"}}],
            "postChecks": ["runtime replacement present", "no silent legacy fallback"],
            "runtimeRecipe": {
                "targetPaths": [r"C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\pi-embedded-CbCYZxIb.js"],
                "filePatches": [
                    {
                        "path": r"C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\pi-embedded-CbCYZxIb.js",
                        "expectedOld": "typingTtlMs = 5 * 36e5",
                        "replacement": "typingTtlMs = 5 * 36e5",
                    }
                ],
            },
            "rollbackHandle": {"kind": "11d_candidate_rollback", "candidateId": "runtime-recipe-001"},
            "allowlistedWriteTargets": [r"C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\pi-embedded-CbCYZxIb.js"],
        },
    )
    expect(me_anna_ctl.coerce_text(runtime_recipe_candidate.get("authorityClass")) == "supervisor_apply_required", "runtime recipe candidates should default to supervisor_apply_required", failures)
    runtime_eval = call_with_payload(me_anna_ctl.cmd_11d_eval, {"candidateId": "runtime-recipe-001"}, workspace=workspace)
    expect(runtime_eval.get("status") == "PASS", "11D should evaluate supervisor-gated runtime recipe candidates", failures)
    expect(bool(runtime_eval.get("promotionReviewItem")), "supervisor-gated runtime recipe eval should materialize a promotion review item", failures)
    runtime_apply = call_with_payload(me_anna_ctl.cmd_11d_canary_apply, {"candidateId": "runtime-recipe-001"}, workspace=workspace)
    expect(runtime_apply.get("status") == "FAIL", "runtime recipe patch should remain supervisor-gated in first-stage canary", failures)
    expect((workspace / me_anna_11d.PROMOTION_REVIEW_QUEUE_REL).exists(), "supervisor-gated candidates should materialize promotion-review-queue.json", failures)
    expect((workspace / me_anna_11d.PROMOTION_DECISIONS_REL).exists(), "supervisor-gated candidates should append promotion-decisions.jsonl", failures)
    runtime_supervisor_apply = call_with_payload(me_anna_ctl.cmd_11d_supervisor_apply, {"candidateId": "runtime-recipe-001"}, workspace=workspace)
    expect(runtime_supervisor_apply.get("status") == "PASS", "explicit supervisor apply should execute supervisor-gated runtime recipe candidates", failures)
    expect(me_anna_ctl.coerce_text((runtime_supervisor_apply.get("postCheckResult") or {}).get("status")) == "PASS", "supervisor apply should run post-apply verification", failures)

    proposal_workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-proposal-"))
    proposal_opp = me_anna_11d.record_opportunity(
        proposal_workspace,
        {
            "sourceLane": "backvoice",
            "sessionKey": "agent:main:test",
            "turnId": "turn-proposal-001",
            "opportunityClass": "candidate_transport_residue",
            "targetSubsystem": "backvoice_transport",
            "candidateClass": "reply_surface_overlay",
            "rawPromptPreview": "backvoice drain lock already held by pid 26176",
            "expectedBehavior": {"transportClass": "backvoice_worker_direct"},
            "actualBehavior": {"transportClass": "backvoice_worker_direct", "causeHint": "unknown"},
            "evidenceRefs": ["brain/_state/lifecycle/backvoice-lifecycle-state.json"],
            "trustTier": "tier2_internal_advisory",
            "severity": "medium",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
        },
    )
    expect(bool((proposal_opp.get("record") or {}).get("opportunityId")), "11D should record tier2 backvoice transport opportunities", failures)
    proposal_synth = call_with_payload(me_anna_ctl.cmd_11d_synthesize, {}, workspace=proposal_workspace)
    proposal_candidates = proposal_synth.get("candidates") if isinstance(proposal_synth.get("candidates"), list) else []
    proposal_candidate = next((item for item in proposal_candidates if me_anna_ctl.coerce_text(item.get("candidateClass")) == "reply_surface_overlay"), {})
    proposal_candidate_id = me_anna_ctl.coerce_text(proposal_candidate.get("candidateId"))
    expect(me_anna_ctl.coerce_text(proposal_candidate.get("authorityClass")) == "proposal_only", "tier2-only main-facing candidates should default to proposal_only", failures)
    proposal_eval = call_with_payload(me_anna_ctl.cmd_11d_eval, {"candidateId": proposal_candidate_id}, workspace=proposal_workspace)
    expect(proposal_eval.get("status") == "PASS", "proposal-only candidates should still evaluate", failures)
    proposal_apply = call_with_payload(me_anna_ctl.cmd_11d_canary_apply, {"candidateId": proposal_candidate_id}, workspace=proposal_workspace)
    expect(proposal_apply.get("status") == "FAIL", "proposal-only candidates must not live-apply", failures)

    consult_mining_workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-consult-"))
    me_anna_11d.append_jsonl(
        consult_mining_workspace / me_anna_11d.CONSULT_CLASS_SHADOW_AUDITS_REL,
        {
            "timestamp": "2026-03-25T21:09:01Z",
            "rawUtteranceHash": "outbound-typo-hash",
            "promptPreview": "Contact me twice, seperate turns, winthin the next 10 minutes from this message",
            "fallbackUsed": True,
            "matched": False,
            "parserOutput": {"consult_class": "self_identity", "consult_target": "both"},
            "reducerOutcome": {"currentClass": "self_identity", "currentTarget": "both", "requiresActionBoundaryCheck": False},
        },
    )
    mined_outbound = me_anna_11d.mine_consult_shadow_opportunities(consult_mining_workspace)
    mined_outbound_record = mined_outbound[0] if mined_outbound else {}
    expect(me_anna_ctl.coerce_text(mined_outbound_record.get("opportunityClass")) == "outbound_action_miss", "outbound-contact consult misses should mine as outbound_action_miss", failures)
    expect(me_anna_ctl.coerce_text(mined_outbound_record.get("targetSubsystem")) == "operator_action_bridge", "outbound-contact consult misses should target operator_action_bridge", failures)
    outbound_candidate = me_anna_11d.build_candidate_from_opportunity(mined_outbound_record if isinstance(mined_outbound_record, dict) else {})
    expect(me_anna_ctl.coerce_text(outbound_candidate.get("proofBarrierClass")) == "live_branch_send_required", "outbound-action candidates should carry a live branch send proof barrier", failures)
    expect(me_anna_ctl.coerce_text(outbound_candidate.get("claimClosureCap")) == "implemented_but_unproven", "outbound-action candidates should cap canonical closure below implemented_and_proven", failures)

    rejected_candidate = me_anna_11d.write_candidate(
        workspace,
        {
            "candidateId": "reject-me-001",
            "candidateClass": "mutation_phrase_overlay",
            "targetSubsystem": "mutation_classifier",
            "sourceOpportunityIds": ["reject-opportunity"],
            "summary": "Intentionally invalid mutation overlay candidate.",
            "overlaySpec": {},
            "rollbackHandle": {"kind": "11d_candidate_rollback", "candidateId": "reject-me-001"},
            "allowlistedWriteTargets": ["brain/_state/learning/active-overlays.json"],
            "postChecks": ["overlay remains bounded"],
            "replayCases": [{"promptPreview": "change it", "expectedBehavior": {"primaryFamily": "mutation_planning_coding"}, "actualBehavior": {"primaryFamily": "routine"}}],
        },
    )
    expect(me_anna_ctl.coerce_text(rejected_candidate.get("authorityClass")) == "scoped_apply_canary", "invalid overlay candidate should still be scoped_apply_canary before eval", failures)
    rejected_eval = call_with_payload(me_anna_ctl.cmd_11d_eval, {"candidateId": "reject-me-001"}, workspace=workspace)
    expect(me_anna_ctl.coerce_text((rejected_eval.get("report") or {}).get("status")) == "FAIL", "invalid overlay candidate should be rejected by eval", failures)

    rollback_result = call_with_payload(me_anna_ctl.cmd_11d_rollback, {"candidateId": mutation_candidate_id}, workspace=workspace)
    expect(rollback_result.get("status") == "PASS", "11D rollback should restore overlay candidates", failures)
    overlays_after = me_anna_11d.load_active_overlays(workspace)
    expect(
        r"\blets make\b" not in me_anna_ctl.coerce_string_list(((overlays_after.get("mutationPhrasing") or {}) if isinstance(overlays_after.get("mutationPhrasing"), dict) else {}).get("imperativePatterns"), max_items=24),
        "rollback should remove the canary-applied mutation phrase overlay",
        failures,
    )

    reconcile_result = call_with_payload(me_anna_ctl.cmd_11d_reconcile, {"sessionKey": "agent:main:test", "sourceRef": "learning-selftest"}, workspace=workspace)
    expect(reconcile_result.get("status") == "PASS", "11D reconcile should run end-to-end", failures)
    expect("learningSummary" in reconcile_result, "11D reconcile should expose learningSummary through lifecycle payload", failures)
    expect("evaluatedCandidates" in reconcile_result, "11D reconcile should expose evaluatedCandidates", failures)

    if failures:
        raise SystemExit("FAIL learning_11d_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
