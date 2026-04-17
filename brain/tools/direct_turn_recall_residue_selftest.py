#!/usr/bin/env python3
"""Focused selftest for resolving stale recall/direct-turn 11D residue."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_11d
import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    prompt = "do you know what your name means? what me-anna means?"
    with tempfile.TemporaryDirectory(prefix="me-anna-recall-residue-") as tmp:
        workspace = pathlib.Path(tmp)
        me_anna_11d.record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": "agent:main:telegram:direct:test",
                "turnId": "turn-old-1",
                "opportunityClass": "route_misclassification",
                "targetSubsystem": "reply_surface",
                "candidateClass": "reply_surface_overlay",
                "rawPromptPreview": prompt,
                "expectedBehavior": {
                    "requiredScopeClass": "unbound_fail_closed",
                    "subjectId": "operator_relationship_current",
                    "answerBindingMode": "self_turn_unbound",
                },
                "actualBehavior": {
                    "assistantText": "No registered bound answer surface exists for this controller-owned turn. Fail closed.",
                    "reason": "forbidden drift observed: freeform_self_answer",
                },
                "trustTier": "tier1_main_truth",
                "severity": "medium",
                "retryEligible": True,
                "sameSessionRetryClass": "ephemeral_overlay_retry",
                "sourceRef": "turn-old-1",
            },
        )
        me_anna_11d.record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": "agent:main:telegram:direct:test",
                "turnId": "turn-old-2",
                "opportunityClass": "consult_fallback_miss",
                "targetSubsystem": "consult_classifier",
                "candidateClass": "consult_taxonomy_overlay",
                "rawPromptPreview": prompt,
                "expectedBehavior": {"consultClass": "none", "consultTarget": "none"},
                "actualBehavior": {"parserClass": "durable_semantic", "parserTarget": "none"},
                "trustTier": "tier1_main_truth",
                "severity": "medium",
                "retryEligible": True,
                "sameSessionRetryClass": "ephemeral_overlay_retry",
                "sourceRef": "turn-old-2",
            },
        )
        result = core.resolve_repaired_recall_direct_turn_11d_residue(
            workspace,
            session_key="agent:main:telegram:direct:test",
            turn_id="turn-new",
            prompt_text=prompt,
            turn_plan={"promptPreview": prompt},
            turn_state_bundle={
                "finalAnswerObedienceContract": {
                    "available": True,
                    "requiredScopeClass": "self_identity_report",
                }
            },
            final_answer_obedience_audit={"status": "PASS"},
        )
        resolved = result.get("resolvedRecords") if isinstance(result.get("resolvedRecords"), list) else []
        expect(len(resolved) >= 2, "fresh judged self-identity truth should resolve stale reply-surface and consult residue for the same prompt", failures)
        state = me_anna_11d.load_opportunity_state(workspace)
        recent_groups = state.get("recentOpenOpportunityGroups") if isinstance(state.get("recentOpenOpportunityGroups"), list) else []
        matching_open = [
            item for item in recent_groups
            if isinstance(item, dict)
            and core.coerce_text(item.get("latestRawPromptPreview")) == prompt
            and core.coerce_text(item.get("status")) == "open"
        ]
        expect(not matching_open, "resolved recall/direct-turn residue should not remain as open opportunity groups for the same prompt", failures)

    if failures:
        raise SystemExit("FAIL direct_turn_recall_residue_selftest\n- " + "\n- ".join(failures))
    print("PASS direct_turn_recall_residue_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
