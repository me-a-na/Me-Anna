#!/usr/bin/env python3
"""11D progression selftest for existing live candidates."""

from __future__ import annotations

import argparse
import pathlib
import tempfile

import me_anna_11d


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    parser = argparse.ArgumentParser(description="11D progression selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="learning-11d-progress-") as temp_dir:
        workspace = pathlib.Path(temp_dir)
        record = me_anna_11d.record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": "agent:main:test",
                "turnId": "turn-progress-001",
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
                "sourceRef": "turn-progress-001",
                "summary": "Mutation phrase miss: lets make the ttl 5 hours, not 6",
            },
        )
        synthesized = me_anna_11d.synthesize_candidates(workspace)
        expect(bool(synthesized), "synthesize should create a candidate for the live opportunity", failures)
        candidate = synthesized[0]
        expect(str(candidate.get("status") or "") == "pending_review", "newly synthesized candidate should begin as pending_review", failures)

        progressed = me_anna_11d.advance_candidate_pipeline(
            workspace,
            source_ref="learning_11d_progression_selftest",
            session_key="agent:main:test",
        )
        expect(len(progressed.get("evaluated") or []) == 1, "advance_candidate_pipeline should evaluate existing pending_review candidate", failures)
        expect(len(progressed.get("applied") or []) == 1, "advance_candidate_pipeline should auto-apply one bounded canary candidate", failures)

        candidate_after = next((item for item in me_anna_11d.load_candidates(workspace) if str(item.get("candidateId") or "") == str(candidate.get("candidateId") or "")), {})
        expect(str(candidate_after.get("status") or "") == "canary_active", "advanced candidate should reach canary_active", failures)

        rollup = me_anna_11d.build_opportunity_rollup_state(workspace)
        groups = rollup.get("recentOpenOpportunityGroups") if isinstance(rollup.get("recentOpenOpportunityGroups"), list) else []
        linked = groups[0] if groups else {}
        expect(str(linked.get("linkedCandidateId") or "") == str(candidate.get("candidateId") or ""), "live opportunity group should expose linked candidate id", failures)
        expect(str(linked.get("linkedCandidateStatus") or "") == "canary_active", "live opportunity group should expose linked candidate status", failures)
        expect(str(linked.get("progressState") or "") == "candidate_canary_active", "live opportunity group should expose progress state", failures)

        resolve_result = me_anna_11d.resolve_matching_opportunities(
            workspace,
            opportunity_class="mutation_phrase_miss",
            target_subsystem="mutation_classifier",
            prompt_preview="lets make the ttl 5 hours, not 6",
            session_key="agent:main:test",
            resolution_reason="superseded_by_repaired_turn",
            resolved_by_turn_id="turn-repaired-001",
            resolved_by_prompt_preview="lets make the ttl 5 hours, not 6",
            resolution_summary="Repaired controller truth superseded the prior mutation phrase miss.",
        )
        expect(len(resolve_result.get("resolvedRecords") or []) >= 1, "resolve_matching_opportunities should append resolved events for matching open rows", failures)

        rollup_after_resolution = me_anna_11d.build_opportunity_rollup_state(workspace)
        expect(int(rollup_after_resolution.get("openAggregateCount") or 0) == 0, "resolved opportunity groups should disappear from live open rollups", failures)
        expect(int(rollup_after_resolution.get("resolvedSuppressedCount") or 0) >= 1, "resolved opportunity groups should count as resolved-suppressed residue", failures)

        stale_reopen = me_anna_11d.record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": "agent:main:test",
                "turnId": "turn-progress-001",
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
                "sourceRef": "turn-progress-001",
                "summary": "Mutation phrase miss: lets make the ttl 5 hours, not 6",
                "openedAt": "2026-03-01T00:00:00Z",
            },
        )
        expect(bool(stale_reopen.get("suppressedResolved")), "historical evidence older than a repaired resolution should not reopen the group", failures)

        fresh_reopen = me_anna_11d.record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": "agent:main:test",
                "turnId": "turn-progress-002",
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
                "sourceRef": "turn-progress-002",
                "summary": "Mutation phrase miss: lets make the ttl 5 hours, not 6",
                "openedAt": "2100-01-01T00:00:00Z",
            },
        )
        expect(not bool(fresh_reopen.get("suppressedResolved")), "fresh contradictory evidence after a resolution should reopen the group", failures)

        never_applied = me_anna_11d.write_candidate(
            workspace,
            {
                "candidateId": "never-applied-001",
                "candidateClass": "mutation_phrase_overlay",
                "targetSubsystem": "mutation_classifier",
                "sourceOpportunityIds": ["never-applied-source"],
                "summary": "Never-applied false-positive candidate.",
                "overlaySpec": {"imperativePatterns": [r"\\blets make\\b"]},
                "rollbackHandle": {"kind": "11d_candidate_rollback", "candidateId": "never-applied-001"},
                "allowlistedWriteTargets": ["brain/_state/learning/active-overlays.json"],
                "postChecks": ["overlay remains bounded"],
                "replayCases": [{"promptPreview": "lets make the ttl 5 hours, not 6", "expectedBehavior": {"primaryFamily": "mutation_planning_coding"}, "actualBehavior": {"primaryFamily": "routine"}}],
            },
        )
        never_applied_rollback = me_anna_11d.rollback_candidate(workspace, str(never_applied.get("candidateId") or ""), source_ref="learning_11d_progression_selftest")
        never_applied_after = never_applied_rollback.get("candidate") if isinstance(never_applied_rollback.get("candidate"), dict) else {}
        expect(str(never_applied_after.get("status") or "") == "rejected", "rollback_candidate should reject never-applied candidates instead of marking them rolled_back", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: learning_11d_progression_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
