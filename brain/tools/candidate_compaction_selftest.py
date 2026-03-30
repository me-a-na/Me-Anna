#!/usr/bin/env python3
"""11D candidate compaction selftest."""

from __future__ import annotations

import argparse
import pathlib
import tempfile

import me_anna_11d


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    parser = argparse.ArgumentParser(description="11D candidate compaction selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="candidate-compaction-") as temp_dir:
        workspace = pathlib.Path(temp_dir)

        record = me_anna_11d.record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": "agent:main:test",
                "turnId": "turn-candidate-compact-001",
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
                "sourceRef": "turn-candidate-compact-001",
                "summary": "Mutation phrase miss: lets make the ttl 5 hours, not 6",
            },
        )
        kept_candidate = me_anna_11d.synthesize_candidates(workspace)[0]

        stale_candidate = me_anna_11d.write_candidate(
            workspace,
            {
                "candidateId": "stale-candidate-001",
                "status": "pending_review",
                "candidateClass": "consult_taxonomy_overlay",
                "targetSubsystem": "consult_classifier",
                "sourceOpportunityIds": ["stale-opportunity-001"],
                "trustTier": "tier1_main_truth",
                "severity": "medium",
                "summary": "Old stale candidate",
                "overlaySpec": {"familyKey": "old-stale-family", "classKey": "routine"},
                "rollbackHandle": {"kind": "11d_candidate_rollback", "candidateId": "stale-candidate-001"},
                "allowlistedWriteTargets": ["brain/config/me_anna_consult_taxonomy_registry.json"],
                "postChecks": ["bounded"],
                "replayCases": [{"promptPreview": "old stale", "expectedBehavior": {}, "actualBehavior": {}}],
                "sourcePromptPreview": "old stale",
                "authorityClass": "scoped_apply_canary",
                "experimentId": "11dexp-stale-candidate-001",
            },
        )
        me_anna_11d.write_experiment_queue(
            workspace,
            {
                "items": [
                    {
                        "experimentId": "11dexp-stale-candidate-001",
                        "candidateId": "stale-candidate-001",
                        "status": "pending_review",
                        "authorityClass": "scoped_apply_canary",
                        "candidateClass": "consult_taxonomy_overlay",
                        "summary": "Old stale candidate",
                        "createdAt": me_anna_11d.now_iso(),
                        "updatedAt": me_anna_11d.now_iso(),
                        "reportPath": "",
                    }
                ]
            },
        )

        compacted = me_anna_11d.compact_candidate_history(workspace)
        kept_ids = {str(item.get("candidateId") or "") for item in me_anna_11d.load_candidates(workspace)}
        expect(str(kept_candidate.get("candidateId") or "") in kept_ids, "candidate linked to a current live group should be kept", failures)
        expect("stale-candidate-001" not in kept_ids, "stale unlinked candidate should be archived out of active candidate state", failures)
        expect(int(compacted.get("archivedCandidateCount") or 0) == 1, "candidate compaction should archive one stale candidate", failures)
        expect(int(compacted.get("archivedExperimentCount") or 0) == 1, "candidate compaction should archive one stale experiment row", failures)
        expect(bool(compacted.get("archivePath")), "candidate compaction should write an archive file", failures)
        expect((workspace / pathlib.Path(str(compacted.get("archivePath")))).exists(), "candidate compaction archive should exist", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: candidate_compaction_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
