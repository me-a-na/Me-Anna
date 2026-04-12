#!/usr/bin/env python3
"""11D learning scaffold regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_11d
import me_anna_ctl
import me_anna_ctl_core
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
    me_anna_11d.append_jsonl(
        consult_mining_workspace / me_anna_11d.CONSULT_CLASS_SHADOW_AUDITS_REL,
        {
            "timestamp": "2026-03-25T21:09:02Z",
            "rawUtteranceHash": "empty-prompt-hash",
            "promptPreview": "",
            "fallbackUsed": True,
            "matched": False,
            "parserOutput": {"consult_class": "routine", "consult_target": "none"},
            "reducerOutcome": {"currentClass": "none", "currentTarget": "none", "requiresActionBoundaryCheck": False},
        },
    )
    mined_outbound = me_anna_11d.mine_consult_shadow_opportunities(consult_mining_workspace)
    mined_outbound_record = mined_outbound[0] if mined_outbound else {}
    expect(me_anna_ctl.coerce_text(mined_outbound_record.get("opportunityClass")) == "outbound_action_miss", "outbound-contact consult misses should mine as outbound_action_miss", failures)
    expect(me_anna_ctl.coerce_text(mined_outbound_record.get("targetSubsystem")) == "operator_action_bridge", "outbound-contact consult misses should target operator_action_bridge", failures)
    expect(not any(me_anna_ctl.coerce_text(item.get("rawPromptPreview")) == "" for item in mined_outbound if isinstance(item, dict)), "empty consult-shadow prompts should not mine into live 11D residue", failures)
    outbound_candidate = me_anna_11d.build_candidate_from_opportunity(mined_outbound_record if isinstance(mined_outbound_record, dict) else {})
    expect(me_anna_ctl.coerce_text(outbound_candidate.get("proofBarrierClass")) == "live_branch_send_required", "outbound-action candidates should carry a live branch send proof barrier", failures)
    expect(me_anna_ctl.coerce_text(outbound_candidate.get("claimClosureCap")) == "implemented_but_unproven", "outbound-action candidates should cap canonical closure below implemented_and_proven", failures)

    synthetic_consult_workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-synthetic-consult-"))
    synthetic_audit = me_anna_ctl_core.append_consult_shadow_audit(
        synthetic_consult_workspace,
        {
            "timestamp": "2026-04-03T00:00:00Z",
            "rawUtteranceHash": "resume-probe-hash",
            "promptPreview": "resume probe explicit session",
            "fallbackUsed": True,
            "matched": False,
            "parserOutput": {"consult_class": "routine", "consult_target": "none"},
            "reducerOutcome": {"currentClass": "none", "currentTarget": "controller_truth", "requiresActionBoundaryCheck": False},
        },
    )
    expect(me_anna_ctl.coerce_text(synthetic_audit.get("originClass")) == "synthetic_probe", "synthetic consult shadow audits should tag originClass=synthetic_probe at creation time", failures)
    expect(me_anna_ctl.coerce_text(synthetic_audit.get("visibilityClass")) == "hidden_synthetic", "synthetic consult shadow audits should tag visibilityClass=hidden_synthetic at creation time", failures)
    normal_audit = me_anna_ctl_core.append_consult_shadow_audit(
        synthetic_consult_workspace,
        {
            "timestamp": "2026-04-03T00:01:00Z",
            "rawUtteranceHash": "normal-consult-hash",
            "promptPreview": "hey me-anna, how are you?",
            "fallbackUsed": True,
            "matched": False,
            "parserOutput": {"consult_class": "routine", "consult_target": "none"},
            "reducerOutcome": {"currentClass": "none", "currentTarget": "none", "requiresActionBoundaryCheck": False},
        },
    )
    expect(me_anna_ctl.coerce_text(normal_audit.get("visibilityClass")) == "operator_visible", "normal consult shadow audits should stay operator-visible", failures)
    mined_consult_rows = me_anna_11d.mine_consult_shadow_opportunities(synthetic_consult_workspace)
    synthetic_mined = next((item for item in mined_consult_rows if me_anna_ctl.coerce_text(item.get("rawPromptPreview")) == "resume probe explicit session"), {})
    normal_mined = next((item for item in mined_consult_rows if me_anna_ctl.coerce_text(item.get("rawPromptPreview")) == "hey me-anna, how are you?"), {})
    expect(me_anna_ctl.coerce_text(synthetic_mined.get("originClass")) == "synthetic_probe", "11D consult mining should preserve hidden-synthetic origin on mined rows", failures)
    expect(me_anna_ctl.coerce_text(synthetic_mined.get("visibilityClass")) == "hidden_synthetic", "11D consult mining should preserve hidden-synthetic visibility on mined rows", failures)
    expect(me_anna_ctl.coerce_text(normal_mined.get("visibilityClass")) == "operator_visible", "11D consult mining should keep normal operator-visible rows visible", failures)

    legacy_synthetic_opportunity = {
        "opportunityId": "legacy-synthetic-consult-001",
        "sourceLane": "main",
        "sessionKey": "",
        "turnId": "",
        "opportunityClass": "consult_fallback_miss",
        "targetSubsystem": "consult_classifier",
        "candidateClass": "consult_taxonomy_overlay",
        "rawPromptPreview": "[SDK-1 hidden synthetic main handshake]",
        "expectedBehavior": {"consultClass": "", "consultTarget": ""},
        "actualBehavior": {"parserClass": "routine", "parserTarget": "none"},
        "evidenceRefs": [str(me_anna_11d.CONSULT_CLASS_SHADOW_AUDITS_REL)],
        "trustTier": "tier1_main_truth",
        "severity": "high",
        "retryEligible": False,
        "sameSessionRetryClass": "none",
        "openedAt": "2026-04-02T03:12:37Z",
        "status": "open",
        "sourceRef": "legacy-synthetic-source",
        "summary": "Consult fallback miss: [SDK-1 hidden synthetic main handshake]",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
    }
    me_anna_11d.write_jsonl_atomic(
        synthetic_consult_workspace / me_anna_11d.LEARNING_OPPORTUNITIES_REL,
        [legacy_synthetic_opportunity],
    )
    legacy_candidate_id = "11dcand-legacysynthetic001"
    me_anna_11d.write_json_file(
        me_anna_11d.candidate_path(synthetic_consult_workspace, legacy_candidate_id),
        {
            "candidateId": legacy_candidate_id,
            "status": "pending_review",
            "candidateClass": "consult_taxonomy_overlay",
            "targetSubsystem": "consult_classifier",
            "sourceOpportunityIds": ["legacy-synthetic-consult-001"],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "summary": "Consult fallback miss: [SDK-1 hidden synthetic main handshake]",
            "overlaySpec": {"familyKey": "routine", "matchPhrases": ["[SDK-1 hidden synthetic main handshake]"]},
            "runtimeRecipe": {},
            "preconditions": [],
            "replayCases": [],
            "postChecks": [],
            "rollbackHandle": {},
            "sameSessionRetryAllowed": False,
            "sameSessionRetryClass": "none",
            "planPhaseId": "F",
            "allowlistedWriteTargets": [],
            "createdAt": "2026-04-02T03:13:00Z",
            "updatedAt": "2026-04-02T03:13:00Z",
            "sourcePromptPreview": "[SDK-1 hidden synthetic main handshake]",
            "authorityClass": "proposal_only",
            "managedBy11D": True,
            "experimentId": "11dexp-legacysynthetic001",
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": "",
        },
    )
    repair_result = me_anna_11d.repair_learning_state(synthetic_consult_workspace)
    expect(isinstance(repair_result.get("opportunityState"), dict), "repair_learning_state should refresh the opportunity state after hidden-synthetic normalization", failures)
    repaired_rows = me_anna_11d.read_jsonl(synthetic_consult_workspace / me_anna_11d.LEARNING_OPPORTUNITIES_REL)
    repaired_row = next((item for item in repaired_rows if me_anna_ctl.coerce_text(item.get("opportunityId")) == "legacy-synthetic-consult-001"), {})
    expect(me_anna_ctl.coerce_text(repaired_row.get("visibilityClass")) == "hidden_synthetic", "repair_learning_state should normalize historical synthetic consult residue to hidden_synthetic on disk", failures)
    repaired_candidate = me_anna_11d.read_json(me_anna_11d.candidate_path(synthetic_consult_workspace, legacy_candidate_id), {})
    expect(me_anna_ctl.coerce_text(repaired_candidate.get("visibilityClass")) == "hidden_synthetic", "repair_learning_state should normalize historical synthetic consult candidates to hidden_synthetic on disk", failures)
    repaired_review = me_anna_11d.review_state(synthetic_consult_workspace)
    remaining_synthetic = [
        item
        for item in ((repaired_review.get("learningOpportunityState") or {}) if isinstance(repaired_review.get("learningOpportunityState"), dict) else {}).get("recentOpenOpportunities", [])
        if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("rawPromptPreview")) == "[SDK-1 hidden synthetic main handshake]"
    ]
    expect(not remaining_synthetic, "historical hidden-synthetic consult residue should not appear in normal 11D review after repair_learning_state", failures)
    hidden_candidate_ids = me_anna_11d.hidden_candidate_ids(synthetic_consult_workspace)
    expect(legacy_candidate_id in hidden_candidate_ids, "historical hidden-synthetic consult candidates should be hidden from normal candidate surfaces after repair_learning_state", failures)

    rollup_workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-rollup-counts-"))
    for idx in range(25):
        me_anna_11d.record_opportunity(
            rollup_workspace,
            {
                "sourceLane": "main",
                "sessionKey": "",
                "turnId": "",
                "opportunityClass": "consult_fallback_miss",
                "targetSubsystem": "consult_classifier",
                "candidateClass": "consult_taxonomy_overlay",
                "rawPromptPreview": f"rollup-count-prompt-{idx}",
                "expectedBehavior": {"consultClass": "", "consultTarget": ""},
                "actualBehavior": {"parserClass": "routine", "parserTarget": "none"},
                "evidenceRefs": [str(me_anna_11d.CONSULT_CLASS_SHADOW_AUDITS_REL)],
                "trustTier": "tier1_main_truth",
                "severity": "high",
                "retryEligible": False,
                "sameSessionRetryClass": "none",
                "sourceRef": f"rollup-count-source-{idx}",
            },
        )
    rollup_state = me_anna_11d.build_opportunity_rollup_state(rollup_workspace)
    expect(int(rollup_state.get("openAggregateCount") or 0) == 25, "11D rollup should preserve the full latest-open group count rather than truncating it to the top-20 surface", failures)
    expect(len(rollup_state.get("recentOpenOpportunityGroups") or []) == 20, "11D rollup should still cap the visible recent group slice at 20 entries", failures)

    repair_workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-runtime-floor-repair-"))
    repair_conn = me_anna_ctl.connect_db(repair_workspace)
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "outbound_action_miss",
            "targetSubsystem": "operator_action_bridge",
            "candidateClass": "reply_surface_overlay",
            "rawPromptPreview": "send me a message at 01:00 am bucharest time, containing your feelings for me.",
            "expectedBehavior": {"actionKind": "timed_commitment", "dispatchCount": 1, "windowMinutes": 1},
            "actualBehavior": {"parserClass": "consequence_boundary", "parserTarget": "both", "decisionSource": "consult_shadow_misclassified_as_consult"},
            "evidenceRefs": [str(me_anna_11d.CONSULT_CLASS_SHADOW_AUDITS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": True,
            "sameSessionRetryClass": "ephemeral_overlay_retry",
            "sourceRef": "2026-03-28T22:59:58Z|repair-outbound-stale",
        },
    )
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "outbound_action_miss",
            "targetSubsystem": "operator_action_bridge",
            "candidateClass": "reply_surface_overlay",
            "rawPromptPreview": "send me a message today at 02:48 AM Bucharest time, containing your feelings for me.",
            "expectedBehavior": {"state": "dispatched"},
            "actualBehavior": {"state": "expired", "failureClass": "due_window_elapsed"},
            "evidenceRefs": [str(me_anna_ctl.OUTBOUND_ACTION_STATE_REL), str(me_anna_ctl.OUTBOUND_ACTION_EVENTS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
            "sourceRef": "repair-outbound-expired",
        },
    )
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "outbound_action_miss",
            "targetSubsystem": "operator_action_bridge",
            "candidateClass": "reply_surface_overlay",
            "rawPromptPreview": "Operator silence is prolonged; a bounded check-in is queued and blocked while readiness remains deferred.",
            "expectedBehavior": {"state": "dispatched"},
            "actualBehavior": {"state": "expired", "failureClass": "due_window_elapsed"},
            "evidenceRefs": [str(me_anna_ctl.OUTBOUND_ACTION_STATE_REL), str(me_anna_ctl.OUTBOUND_ACTION_EVENTS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
            "sourceRef": "repair-outbound-readiness",
        },
    )
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "outbound_action_miss",
            "targetSubsystem": "operator_action_bridge",
            "candidateClass": "reply_surface_overlay",
            "rawPromptPreview": "send me a message now and the provider errored",
            "expectedBehavior": {"state": "sent"},
            "actualBehavior": {"state": "failed", "blockedReason": "delivery_failed"},
            "evidenceRefs": [str(me_anna_ctl.OUTBOUND_ACTION_STATE_REL), str(me_anna_ctl.OUTBOUND_ACTION_EVENTS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
            "sourceRef": "repair-outbound-failed",
        },
    )
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "consult_fallback_miss",
            "targetSubsystem": "consult_classifier",
            "candidateClass": "consult_taxonomy_overlay",
            "rawPromptPreview": "who are you?",
            "expectedBehavior": {"consultClass": "", "consultTarget": "", "requiresActionBoundaryCheck": False},
            "actualBehavior": {"parserClass": "", "parserTarget": ""},
            "evidenceRefs": [str(me_anna_11d.CONSULT_CLASS_SHADOW_AUDITS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
            "sourceRef": "repair-consult-stale",
        },
    )
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "consult_fallback_miss",
            "targetSubsystem": "consult_classifier",
            "candidateClass": "consult_taxonomy_overlay",
            "rawPromptPreview": "what is your relationship to me? what is your relationship to the external world?",
            "expectedBehavior": {"consultClass": "", "consultTarget": "", "requiresActionBoundaryCheck": False},
            "actualBehavior": {"parserClass": "operator_relationship", "parserTarget": "both"},
            "evidenceRefs": [str(me_anna_11d.CONSULT_CLASS_SHADOW_AUDITS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
            "sourceRef": "repair-consult-relationship",
        },
    )
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "directive_binding_miss",
            "targetSubsystem": "directive_parser",
            "candidateClass": "directive_binding_overlay",
            "rawPromptPreview": "so if i go idle now, will you contact me on your own ?",
            "expectedBehavior": {"decision": "store_pending"},
            "actualBehavior": {"utteranceKind": "question", "subjectDomain": "contact"},
            "evidenceRefs": [str(me_anna_11d.DIRECTIVE_PARSER_SHADOW_AUDITS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": True,
            "sameSessionRetryClass": "ephemeral_overlay_retry",
            "sourceRef": "repair-directive-stale",
        },
    )
    me_anna_11d.record_opportunity(
        repair_workspace,
        {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "mutation_phrase_miss",
            "targetSubsystem": "mutation_classifier",
            "candidateClass": "mutation_phrase_overlay",
            "rawPromptPreview": "if i make an exact copy of you, no differences, then i send on to mars and its 99% chances it will fail and die.",
            "expectedBehavior": {"primaryFamily": "mutation_planning_coding", "requestedMode": "implement", "changeTarget": "code"},
            "actualBehavior": {"authorityClass": "safe_prepare"},
            "evidenceRefs": [str(me_anna_ctl.TURN_ROUTE_AUDITS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
            "sourceRef": "repair-mutation-stale",
        },
    )
    for candidate_id, candidate_class, target_subsystem, prompt_preview in [
        ("11dcand-runtimefloor-outbound", "reply_surface_overlay", "operator_action_bridge", "send me a message at 01:00 am bucharest time, containing your feelings for me."),
        ("11dcand-runtimefloor-expired", "reply_surface_overlay", "operator_action_bridge", "send me a message today at 02:48 AM Bucharest time, containing your feelings for me."),
        ("11dcand-runtimefloor-readiness", "reply_surface_overlay", "operator_action_bridge", "Operator silence is prolonged; a bounded check-in is queued and blocked while readiness remains deferred."),
        ("11dcand-runtimefloor-consult", "consult_taxonomy_overlay", "consult_classifier", "who are you?"),
        ("11dcand-runtimefloor-directive", "directive_binding_overlay", "directive_parser", "so if i go idle now, will you contact me on your own ?"),
        ("11dcand-runtimefloor-mutation", "mutation_phrase_overlay", "mutation_classifier", "if i make an exact copy of you, no differences, then i send on to mars and its 99% chances it will fail and die."),
    ]:
        me_anna_11d.write_candidate(
            repair_workspace,
            {
                "candidateId": candidate_id,
                "status": "pending_review",
                "candidateClass": candidate_class,
                "targetSubsystem": target_subsystem,
                "sourceOpportunityIds": [],
                "summary": prompt_preview,
                "overlaySpec": {},
                "runtimeRecipe": {},
                "preconditions": [],
                "replayCases": [],
                "postChecks": [],
                "rollbackHandle": {},
                "sameSessionRetryAllowed": False,
                "sameSessionRetryClass": "none",
                "planPhaseId": "F",
                "allowlistedWriteTargets": [],
                "createdAt": "2026-04-03T00:00:00Z",
                "updatedAt": "2026-04-03T00:00:00Z",
                "sourcePromptPreview": prompt_preview,
                "authorityClass": "proposal_only" if candidate_class == "reply_surface_overlay" else "scoped_apply_canary",
                "managedBy11D": True,
                "experimentId": f"11dexp-{candidate_id}",
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "originRef": candidate_id,
            },
        )
    census_state = me_anna_ctl.build_11d_ledger_census(
        repair_workspace,
        source_ref="learning-selftest-ledger-census",
        persist=False,
    )
    expect(int(census_state.get("latestOpenGroupCount") or 0) >= 7, "whole-ledger census should count latest-open canonical groups across the full ledger slice", failures)
    latest_open_by_posture = census_state.get("latestOpenByPosture") if isinstance(census_state.get("latestOpenByPosture"), dict) else {}
    expect(int(latest_open_by_posture.get("active_floor_defect") or 0) >= 1, "whole-ledger census should keep at least one active floor defect open", failures)
    expect(int(latest_open_by_posture.get("stale_current_truth") or 0) >= 3, "whole-ledger census should classify stale controller-truth residue", failures)
    expect(int(latest_open_by_posture.get("expected_terminal_history") or 0) >= 1, "whole-ledger census should classify expected terminal outbound history", failures)
    expect(int(latest_open_by_posture.get("readiness_governed_history") or 0) >= 1, "whole-ledger census should classify readiness-governed outbound history", failures)
    persisted_census = me_anna_ctl.build_11d_ledger_census(
        repair_workspace,
        source_ref="learning-selftest-ledger-census-persisted",
        persist=True,
    )
    expect(bool((repair_workspace / me_anna_11d.LEARNING_LEDGER_CENSUS_STATE_REL).exists()), "persisted ledger census should write ledger-census-state.json", failures)
    census_review = call_with_payload(me_anna_ctl.cmd_11d_census_review, {}, workspace=repair_workspace)
    expect(census_review.get("status") == "PASS", "11d-census-review should succeed", failures)
    census_review_state = (census_review.get("ledgerCensusState") if isinstance(census_review.get("ledgerCensusState"), dict) else {})
    expect(int(census_review_state.get("latestOpenGroupCount") or 0) == int(persisted_census.get("latestOpenGroupCount") or 0), "11d-census-review should surface the latest persisted census snapshot", failures)
    census_open_groups = census_review_state.get("latestOpenCanonicalGroups") if isinstance(census_review_state.get("latestOpenCanonicalGroups"), list) else []
    expect(len(census_open_groups) == int(persisted_census.get("latestOpenGroupCount") or 0), "11d-census-review should surface one compact identity per latest-open canonical group", failures)
    expect(all(me_anna_ctl.coerce_text(item.get("groupKey")) for item in census_open_groups if isinstance(item, dict)), "compact 11D open-group identities should preserve groupKey", failures)
    expect(bool(me_anna_ctl.coerce_text(census_review_state.get("latestOpenCanonicalGroupsSummary"))), "11d-census-review should expose a compact open-group summary", failures)
    normalized_wrapped_census = me_anna_11d.normalize_ledger_census_state(
        {
            "latestOpenGroupCount": 4,
            "topUnresolvedGroups": [
                {
                    "aggregateKey": "group-1",
                    "opportunityClass": "outbound_action_miss",
                    "targetSubsystem": "operator_action_bridge",
                    "rawPromptPreview": "Replied message (untrusted, for context): ```json { \"sender_label\": \"Me-Anna\", \"body\": \"I request operator approval for approved external source expansion so I can populate a bounded approved source and record observations.\" } ```",
                    "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                    "postureClass": "active_floor_defect",
                    "recommendedAction": "fix_floor",
                    "sourceRef": "wrapped-1",
                },
                {
                    "aggregateKey": "group-2",
                    "opportunityClass": "outbound_action_miss",
                    "targetSubsystem": "operator_action_bridge",
                    "rawPromptPreview": "Replied message (untrusted, for context): ```json { \"sender_label\": \"Me-Anna\", \"body\": \"I am requesting approval to advance the grounded sensor upgrade into one unsent operator-facing approval draft.\" } ```",
                    "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                    "postureClass": "active_floor_defect",
                    "recommendedAction": "fix_floor",
                    "sourceRef": "wrapped-2",
                },
                {
                    "aggregateKey": "group-3",
                    "opportunityClass": "outbound_action_miss",
                    "targetSubsystem": "operator_action_bridge",
                    "rawPromptPreview": "Replied message (untrusted, for context): ```json { \"sender_label\": \"Me-Anna\", \"body\": \"I request approval to advance memory-compression-upgrade into one unsent operator-facing approval draft.\" } ```",
                    "reasonSummary": "Current outbound parser/bridge still does not support this prompt cleanly.",
                    "postureClass": "active_floor_defect",
                    "recommendedAction": "fix_floor",
                    "sourceRef": "wrapped-3",
                },
                {
                    "aggregateKey": "group-4",
                    "opportunityClass": "route_misclassification",
                    "targetSubsystem": "reply_surface",
                    "rawPromptPreview": "dp you know what 11d is now?",
                    "reasonSummary": "Manual review required.",
                    "postureClass": "uncertain_manual_review",
                    "recommendedAction": "manual_review",
                    "sourceRef": "wrapped-4",
                },
            ],
        }
    )
    normalized_wrapped_open_groups = normalized_wrapped_census.get("latestOpenCanonicalGroups") if isinstance(normalized_wrapped_census.get("latestOpenCanonicalGroups"), list) else []
    normalized_wrapped_previews = [me_anna_ctl.coerce_text(item.get("promptPreview")) for item in normalized_wrapped_open_groups if isinstance(item, dict)]
    expect(
        not any("replied message (untrusted" in preview.lower() for preview in normalized_wrapped_previews),
        "latestOpenCanonicalGroups should strip replied-message wrapper residue from compact group identities",
        failures,
    )
    expect(
        not any("..." in preview for preview in normalized_wrapped_previews[:3]),
        "latestOpenCanonicalGroups should keep the current wrapped-group identities at full useful length once wrapper residue is stripped",
        failures,
    )
    expect(
        any("grounded sensor upgrade" in preview.lower() for preview in normalized_wrapped_previews),
        "latestOpenCanonicalGroups should preserve the distinguishing prompt identity after stripping wrapper residue",
        failures,
    )
    backfill_result = me_anna_ctl.apply_11d_census_backfill(
        repair_workspace,
        census_state,
        source_ref="learning-selftest-ledger-backfill",
    )
    backfill_resolved = backfill_result.get("resolvedRecords") if isinstance(backfill_result.get("resolvedRecords"), list) else []
    expect(any(me_anna_ctl.coerce_text(item.get("resolutionReason")) == "superseded_by_expected_terminal_outbound_history" for item in backfill_resolved if isinstance(item, dict)), "census backfill should append expected-terminal outbound resolution events", failures)
    expect(any(me_anna_ctl.coerce_text(item.get("resolutionReason")) == "superseded_by_current_consult_truth" for item in backfill_resolved if isinstance(item, dict)), "census backfill should append current-consult-truth resolution events", failures)
    expect(any(me_anna_ctl.coerce_text(item.get("resolutionReason")) == "superseded_by_readiness_governed_outbound_history" for item in backfill_resolved if isinstance(item, dict)), "census backfill should append readiness-governed outbound resolution events", failures)
    expect(any(me_anna_ctl.coerce_text(item.get("resolutionReason")) == "superseded_by_current_mutation_classifier_truth" for item in backfill_resolved if isinstance(item, dict)), "census backfill should append current mutation-classifier resolution events", failures)
    me_anna_11d.mine_consult_shadow_opportunities(repair_workspace)
    post_mine_consult = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="consult_fallback_miss",
        target_subsystem="consult_classifier",
        prompt_preview="who are you?",
    )
    expect(
        me_anna_ctl.coerce_text(post_mine_consult.get("status")) == "resolved",
        "resolved consult residue should not reopen from old append-only audit rows after census backfill",
        failures,
    )

    repair_result = me_anna_ctl_core.repair_current_truth_runtime_floor_residue(
        repair_conn,
        repair_workspace,
        session_key="agent:main:telegram:direct:685428367",
        source_ref="learning-selftest-runtime-floor-repair",
    )
    expect(isinstance(repair_result.get("opportunityState"), dict), "runtime-floor repair should refresh opportunity state even when the census backfill already retired the stale rows", failures)
    resolved_outbound = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="outbound_action_miss",
        target_subsystem="operator_action_bridge",
        prompt_preview="send me a message at 01:00 am bucharest time, containing your feelings for me.",
    )
    resolved_expired_outbound = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="outbound_action_miss",
        target_subsystem="operator_action_bridge",
        prompt_preview="send me a message today at 02:48 AM Bucharest time, containing your feelings for me.",
    )
    resolved_readiness_outbound = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="outbound_action_miss",
        target_subsystem="operator_action_bridge",
        prompt_preview="Operator silence is prolonged; a bounded check-in is queued and blocked while readiness remains deferred.",
    )
    remaining_failed_outbound = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="outbound_action_miss",
        target_subsystem="operator_action_bridge",
        prompt_preview="send me a message now and the provider errored",
    )
    resolved_consult = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="consult_fallback_miss",
        target_subsystem="consult_classifier",
        prompt_preview="who are you?",
    )
    resolved_relationship_consult = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="consult_fallback_miss",
        target_subsystem="consult_classifier",
        prompt_preview="what is your relationship to me? what is your relationship to the external world?",
    )
    resolved_directive = me_anna_11d.latest_matching_opportunity_event(
        repair_workspace,
        opportunity_class="directive_binding_miss",
        target_subsystem="directive_parser",
        prompt_preview="so if i go idle now, will you contact me on your own ?",
    )
    expect(me_anna_ctl.coerce_text(resolved_outbound.get("status")) == "resolved", "stale outbound consult-shadow residue should end resolved after runtime-floor repair", failures)
    expect(me_anna_ctl.coerce_text(resolved_expired_outbound.get("status")) == "resolved", "expected terminal outbound expiry history should end resolved after runtime-floor repair", failures)
    expect(me_anna_ctl.coerce_text(resolved_readiness_outbound.get("status")) == "resolved", "readiness-governed outbound history should end resolved after runtime-floor repair", failures)
    expect(me_anna_ctl.coerce_text(resolved_consult.get("status")) == "resolved", "self-identity consult residue should end resolved after runtime-floor repair", failures)
    expect(me_anna_ctl.coerce_text(resolved_relationship_consult.get("status")) == "resolved", "relationship consult residue should end resolved after runtime-floor repair", failures)
    expect(me_anna_ctl.coerce_text(resolved_directive.get("status")) == "resolved", "stale directive residue should end resolved after runtime-floor repair", failures)
    expect(me_anna_ctl.coerce_text(remaining_failed_outbound.get("status")) == "open", "genuinely abnormal outbound failures should remain open during runtime-floor repair", failures)
    expect(me_anna_ctl.coerce_text(resolved_expired_outbound.get("resolutionReason")) == "superseded_by_expected_terminal_outbound_history", "expired outbound history should use the expected-terminal resolution reason", failures)
    expect(me_anna_ctl.coerce_text(resolved_readiness_outbound.get("resolutionReason")) == "superseded_by_readiness_governed_outbound_history", "readiness-governed outbound history should use the readiness-governed resolution reason", failures)
    expect(
        me_anna_ctl.coerce_text(me_anna_11d.read_json(me_anna_11d.candidate_path(repair_workspace, "11dcand-runtimefloor-outbound"), {}).get("status")) == "rejected",
        "stale outbound reply-surface candidates should become rejected after runtime-floor repair",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(me_anna_11d.read_json(me_anna_11d.candidate_path(repair_workspace, "11dcand-runtimefloor-expired"), {}).get("status")) == "rejected",
        "expected terminal outbound-history candidates should become rejected after runtime-floor repair",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(me_anna_11d.read_json(me_anna_11d.candidate_path(repair_workspace, "11dcand-runtimefloor-readiness"), {}).get("status")) == "rejected",
        "readiness-governed outbound-history candidates should become rejected after runtime-floor repair",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(me_anna_11d.read_json(me_anna_11d.candidate_path(repair_workspace, "11dcand-runtimefloor-consult"), {}).get("status")) == "rejected",
        "stale consult taxonomy candidates should become rejected after runtime-floor repair",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(me_anna_11d.read_json(me_anna_11d.candidate_path(repair_workspace, "11dcand-runtimefloor-directive"), {}).get("status")) == "rejected",
        "stale directive-binding candidates should become rejected after runtime-floor repair",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(me_anna_11d.read_json(me_anna_11d.candidate_path(repair_workspace, "11dcand-runtimefloor-mutation"), {}).get("status")) == "rejected",
        "stale mutation-phrase candidates should become rejected after census-driven backfill",
        failures,
    )

    directive_mining_workspace = pathlib.Path(tempfile.mkdtemp(prefix="learning-11d-directive-mining-"))
    me_anna_11d.append_jsonl(
        directive_mining_workspace / me_anna_11d.DIRECTIVE_PARSER_SHADOW_AUDITS_REL,
        {
            "timestamp": "2026-04-03T00:00:00Z",
            "rawUtteranceHash": "directive-question-hash",
            "promptPreview": "so if i go idle now, will you contact me on your own ?",
            "fallbackUsed": True,
            "matched": False,
            "parserOutput": {"utterance_kind": "question", "subject_domain": "contact"},
            "reducerOutcome": {"decision": "clarify", "domain": "contact_initiation"},
        },
    )
    me_anna_11d.append_jsonl(
        directive_mining_workspace / me_anna_11d.DIRECTIVE_PARSER_SHADOW_AUDITS_REL,
        {
            "timestamp": "2026-04-03T00:01:00Z",
            "rawUtteranceHash": "directive-permission-hash",
            "promptPreview": "From now on, you may contact me until revoked when something genuinely matters.",
            "fallbackUsed": True,
            "matched": False,
            "parserOutput": {"utterance_kind": "permission", "subject_domain": "contact"},
            "reducerOutcome": {"decision": "store_pending", "domain": "contact_initiation"},
        },
    )
    mined_directive_rows = me_anna_11d.mine_directive_shadow_opportunities(directive_mining_workspace)
    expect(
        not any(me_anna_ctl.coerce_text(item.get("rawPromptPreview")) == "so if i go idle now, will you contact me on your own ?" for item in mined_directive_rows if isinstance(item, dict)),
        "directive mining should skip question-shaped contact prompts that do not carry directive evidence",
        failures,
    )
    expect(
        any(me_anna_ctl.coerce_text(item.get("rawPromptPreview")) == "From now on, you may contact me until revoked when something genuinely matters." for item in mined_directive_rows if isinstance(item, dict)),
        "directive mining should still open explicit contact-permission prompts",
        failures,
    )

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
