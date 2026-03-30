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

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: learning_11d_progression_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
