#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core
import me_anna_ctl_runtime
import me_anna_governance_family_review
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def review(workspace: pathlib.Path) -> dict[str, object]:
    return call_with_payload(me_anna_ctl_core.cmd_governance_family_review, {}, workspace=workspace)


def set_decision(
    workspace: pathlib.Path,
    *,
    family_key: str,
    decision: str,
    decision_reason: str,
    notes: str = "",
) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_governance_family_review_set,
        {
            "familyKey": family_key,
            "decision": decision,
            "decisionReason": decision_reason,
            "notes": notes,
        },
        workspace=workspace,
    )


def blocked_cutover(workspace: pathlib.Path, family_key: str) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_sdk_backvoice_cutover_set,
        {
            "enabled": True,
            "timeoutSeconds": 10,
            "sessionScopeMode": "preferred_operator_surface",
            "consultClasses": ["self_identity", family_key],
            "wideningFamily": family_key,
            "auditSampleGoal": 10,
            "notes": "governance review selftest",
        },
        workspace=workspace,
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="governance-family-review-"))

    first_review = review(workspace)
    state = first_review.get("governanceFamilyReviewState") if isinstance(first_review.get("governanceFamilyReviewState"), dict) else {}
    families = state.get("families") if isinstance(state.get("families"), dict) else {}
    review_stages = first_review.get("reviewStages") if isinstance(first_review.get("reviewStages"), list) else []

    expect(first_review.get("status") == "PASS", "review command should succeed", failures)
    expect(int(first_review.get("pendingGovernanceFamilyReviewCount") or 0) == 3, "default review should seed 3 pending families", failures)
    expect(set(families.keys()) == set(me_anna_governance_family_review.REVIEW_FAMILY_ORDER), "default review should seed all 3 governance families", failures)
    expect(
        [stage.get("reviewStage") for stage in review_stages if isinstance(stage, dict)] == ["world_runtime", "governance_pair"],
        "review should be staged as world_runtime then governance_pair",
        failures,
    )
    world = families.get("world_runtime") if isinstance(families.get("world_runtime"), dict) else {}
    mutation = families.get("mutation_planning") if isinstance(families.get("mutation_planning"), dict) else {}
    consequence = families.get("consequence_boundary") if isinstance(families.get("consequence_boundary"), dict) else {}
    expect(world.get("recommendedHandling") == "controller_truth_only", "world_runtime should default to controller_truth_only", failures)
    expect(world.get("recommendedTransportRole") == "no_sdk_primary", "world_runtime should default to no_sdk_primary", failures)
    expect(world.get("recommendedAuthorityOwner") == "controller_main", "world_runtime should default to controller_main authority ownership", failures)
    expect(world.get("currentConsultTarget") == "controller_truth", "world_runtime should surface controller_truth consult target", failures)
    expect(mutation.get("recommendedHandling") == "approval_gated_controller_main", "mutation_planning should default to approval-gated handling", failures)
    expect(consequence.get("recommendedHandling") == "approval_gated_controller_main", "consequence_boundary should default to approval-gated handling", failures)
    expect(bool(mutation.get("requiresActionBoundaryCheck")), "mutation_planning should show action-boundary sensitivity", failures)
    expect(bool(consequence.get("requiresActionBoundaryCheck")), "consequence_boundary should show action-boundary sensitivity", failures)

    accepted = set_decision(
        workspace,
        family_key="world_runtime",
        decision="accept",
        decision_reason="Keep literal runtime and gateway facts controller-truth-only.",
        notes="review-only tranche",
    )
    accepted_family = accepted.get("familyItem") if isinstance(accepted.get("familyItem"), dict) else {}
    expect(accepted_family.get("reviewStatus") == "accepted", "world_runtime should accept round-trip", failures)
    expect(accepted_family.get("decisionReason") == "Keep literal runtime and gateway facts controller-truth-only.", "world_runtime should persist decision reason", failures)

    deferred = set_decision(
        workspace,
        family_key="mutation_planning",
        decision="defer",
        decision_reason="Defer until a dedicated governance assist design exists.",
    )
    deferred_family = deferred.get("familyItem") if isinstance(deferred.get("familyItem"), dict) else {}
    expect(deferred_family.get("reviewStatus") == "deferred", "mutation_planning should defer round-trip", failures)

    rejected = set_decision(
        workspace,
        family_key="consequence_boundary",
        decision="reject",
        decision_reason="Reject normal SDK widening for consequence-boundary prompts.",
    )
    rejected_family = rejected.get("familyItem") if isinstance(rejected.get("familyItem"), dict) else {}
    expect(rejected_family.get("reviewStatus") == "rejected", "consequence_boundary should reject round-trip", failures)

    final_review = review(workspace)
    final_state = final_review.get("governanceFamilyReviewState") if isinstance(final_review.get("governanceFamilyReviewState"), dict) else {}
    latest_decided = final_review.get("latestDecidedFamily") if isinstance(final_review.get("latestDecidedFamily"), dict) else {}
    latest_pending = final_review.get("latestPendingFamily") if isinstance(final_review.get("latestPendingFamily"), dict) else {}
    expect(int(final_review.get("pendingGovernanceFamilyReviewCount") or 0) == 0, "after decisions, no governance families should remain pending", failures)
    expect(str(latest_decided.get("familyKey") or "") == "consequence_boundary", "latest decided family should be the last decision applied", failures)
    expect(latest_pending == {}, "after all decisions, latest pending family should be empty", failures)
    expect(bool(final_state.get("summary")), "final governance review state should have a compact summary", failures)

    status_view = me_anna_ctl_runtime.status_get(workspace, {})
    recover_view = me_anna_ctl_runtime.recover_get(workspace, {})
    status_self_model = status_view.get("selfModelSummary") if isinstance(status_view.get("selfModelSummary"), dict) else {}
    recover_self_model = recover_view.get("selfModelSummary") if isinstance(recover_view.get("selfModelSummary"), dict) else {}
    expect(bool(status_view.get("governanceFamilyReviewSummary")), "status should surface governance review summary", failures)
    pending_count_value = status_view.get("pendingGovernanceFamilyReviewCount")
    expect(int(pending_count_value if pending_count_value is not None else -1) == 0, "status should surface the pending governance review count", failures)
    expect(bool(status_self_model.get("governanceFamilyReviewSummary")), "status self-model summary should surface governance review summary", failures)
    expect(bool(recover_view.get("governanceFamilyReviewSummary")), "recover should surface governance review summary", failures)
    expect(bool(recover_self_model.get("governanceFamilyReviewSummary")), "recover self-model summary should surface governance review summary", failures)

    for family_key in me_anna_governance_family_review.REVIEW_FAMILY_ORDER:
        blocked = blocked_cutover(workspace, family_key)
        blocked_item = blocked.get("governanceFamilyReviewItem") if isinstance(blocked.get("governanceFamilyReviewItem"), dict) else {}
        expect(blocked.get("status") == "FAIL", f"{family_key} should remain blocked from normal sdk widening", failures)
        expect(bool(blocked.get("governanceFamilyReviewSummary")), f"{family_key} block should surface governance review summary", failures)
        expect(
            (blocked_item.get("familyKey") == family_key) or any(
                isinstance(item, dict) and item.get("familyKey") == family_key
                for item in (blocked.get("governanceFamilyReviewItems") if isinstance(blocked.get("governanceFamilyReviewItems"), list) else [])
            ),
            f"{family_key} block should point at the dedicated review lane item",
            failures,
        )

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS governance_family_review_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
