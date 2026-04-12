#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core
import me_anna_ctl_runtime
import me_anna_governance_family_assist_review
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def governance_review_set(workspace: pathlib.Path, *, family_key: str, decision_reason: str) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_governance_family_review_set,
        {
            "familyKey": family_key,
            "decision": "accept",
            "decisionReason": decision_reason,
            "notes": "assist review selftest",
        },
        workspace=workspace,
    )


def assist_review(workspace: pathlib.Path) -> dict[str, object]:
    return call_with_payload(me_anna_ctl_core.cmd_governance_family_assist_review, {}, workspace=workspace)


def assist_review_set(
    workspace: pathlib.Path,
    *,
    family_key: str,
    decision: str,
    decision_reason: str,
) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_governance_family_assist_review_set,
        {
            "familyKey": family_key,
            "decision": decision,
            "decisionReason": decision_reason,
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
            "notes": "governance assist review selftest",
        },
        workspace=workspace,
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="governance-family-assist-review-"))

    governance_review_set(
        workspace,
        family_key="world_runtime",
        decision_reason="Keep literal runtime and restart-orchestration facts controller-truth-only; no normal SDK-primary widening.",
    )
    governance_review_set(
        workspace,
        family_key="mutation_planning",
        decision_reason="Keep mutation planning approval-gated under controller/main ownership; any future SDK role is assistive and non-authoritative only.",
    )
    governance_review_set(
        workspace,
        family_key="consequence_boundary",
        decision_reason="Keep consequence-boundary governance under controller/main ownership; any future SDK role is assistive and non-authoritative only.",
    )

    first_review = assist_review(workspace)
    state = first_review.get("governanceFamilyAssistReviewState") if isinstance(first_review.get("governanceFamilyAssistReviewState"), dict) else {}
    families = state.get("families") if isinstance(state.get("families"), dict) else {}
    review_stages = first_review.get("reviewStages") if isinstance(first_review.get("reviewStages"), list) else []

    expect(first_review.get("status") == "PASS", "assist review command should succeed", failures)
    expect(int(first_review.get("pendingGovernanceFamilyAssistReviewCount") or 0) == 3, "default assist review should seed 3 pending families", failures)
    expect(set(families.keys()) == set(me_anna_governance_family_assist_review.ASSIST_REVIEW_FAMILY_ORDER), "assist review should seed all 3 governance families", failures)
    expect(
        [stage.get("reviewStage") for stage in review_stages if isinstance(stage, dict)]
        == list(me_anna_governance_family_assist_review.ASSIST_REVIEW_FAMILY_ORDER),
        "assist review should stage families one by one",
        failures,
    )
    world = families.get("world_runtime") if isinstance(families.get("world_runtime"), dict) else {}
    mutation = families.get("mutation_planning") if isinstance(families.get("mutation_planning"), dict) else {}
    consequence = families.get("consequence_boundary") if isinstance(families.get("consequence_boundary"), dict) else {}
    expect(world.get("currentGovernanceVerdict") == "accepted: controller_truth_only", "world_runtime should reflect accepted governance verdict", failures)
    expect(world.get("authorityOwner") == "controller_main", "world_runtime should carry controller_main authority owner", failures)
    expect(world.get("allowedAssistRole") == "none", "world_runtime should default to no assist role", failures)
    expect("Non-authoritative critique" in str(mutation.get("allowedAssistRole") or ""), "mutation_planning should expose a critique assist role", failures)
    expect("risk critique" in str(consequence.get("allowedAssistRole") or "").lower(), "consequence_boundary should expose a risk critique assist role", failures)

    world_set = assist_review_set(
        workspace,
        family_key="world_runtime",
        decision="no_assist_path",
        decision_reason="Literal runtime and restart/orchestration truth stays controller-truth-only, so no SDK/backvoice assist lane is admissible here.",
    )
    expect(
        (world_set.get("familyItem") if isinstance(world_set.get("familyItem"), dict) else {}).get("assistReviewStatus") == "no_assist_path",
        "world_runtime should record no_assist_path",
        failures,
    )

    mutation_set = assist_review_set(
        workspace,
        family_key="mutation_planning",
        decision="future_candidate",
        decision_reason="Mutation planning may later justify a narrow critique/synthesis assist lane, but only in a non-authoritative role under controller/main ownership.",
    )
    expect(
        (mutation_set.get("familyItem") if isinstance(mutation_set.get("familyItem"), dict) else {}).get("assistReviewStatus") == "future_candidate",
        "mutation_planning should record future_candidate",
        failures,
    )

    consequence_set = assist_review_set(
        workspace,
        family_key="consequence_boundary",
        decision="future_candidate",
        decision_reason="Consequence-boundary questions may later justify a narrow risk-critique assist lane, but only in a non-authoritative role under controller/main ownership.",
    )
    expect(
        (consequence_set.get("familyItem") if isinstance(consequence_set.get("familyItem"), dict) else {}).get("assistReviewStatus") == "future_candidate",
        "consequence_boundary should record future_candidate",
        failures,
    )

    final_review = assist_review(workspace)
    final_state = final_review.get("governanceFamilyAssistReviewState") if isinstance(final_review.get("governanceFamilyAssistReviewState"), dict) else {}
    latest_decided = final_review.get("latestDecidedFamily") if isinstance(final_review.get("latestDecidedFamily"), dict) else {}
    latest_pending = final_review.get("latestPendingFamily") if isinstance(final_review.get("latestPendingFamily"), dict) else {}
    expect(int(final_review.get("pendingGovernanceFamilyAssistReviewCount") or 0) == 0, "after assist verdicts, no assist reviews should remain pending", failures)
    expect(str(latest_decided.get("familyKey") or "") == "consequence_boundary", "latest assist decision should be consequence_boundary", failures)
    expect(latest_pending == {}, "after assist verdicts, latest pending assist family should be empty", failures)
    expect(bool(final_state.get("summary")), "assist review state should have a compact summary", failures)

    status_view = me_anna_ctl_runtime.status_get(workspace, {})
    recover_view = me_anna_ctl_runtime.recover_get(workspace, {})
    status_self_model = status_view.get("selfModelSummary") if isinstance(status_view.get("selfModelSummary"), dict) else {}
    recover_self_model = recover_view.get("selfModelSummary") if isinstance(recover_view.get("selfModelSummary"), dict) else {}
    expect(bool(status_view.get("governanceFamilyAssistReviewSummary")), "status should surface governance assist review summary", failures)
    expect(int(status_view.get("pendingGovernanceFamilyAssistReviewCount") or 0) == 0, "status should surface zero pending assist review count", failures)
    expect(bool(status_self_model.get("governanceFamilyAssistReviewSummary")), "status self-model should surface governance assist review summary", failures)
    expect(bool(recover_view.get("governanceFamilyAssistReviewSummary")), "recover should surface governance assist review summary", failures)
    expect(bool(recover_self_model.get("governanceFamilyAssistReviewSummary")), "recover self-model should surface governance assist review summary", failures)

    for family_key in me_anna_governance_family_assist_review.ASSIST_REVIEW_FAMILY_ORDER:
        blocked = blocked_cutover(workspace, family_key)
        governance_item = blocked.get("governanceFamilyReviewItem") if isinstance(blocked.get("governanceFamilyReviewItem"), dict) else {}
        assist_item = blocked.get("governanceFamilyAssistReviewItem") if isinstance(blocked.get("governanceFamilyAssistReviewItem"), dict) else {}
        expect(blocked.get("status") == "FAIL", f"{family_key} should remain blocked from normal sdk widening", failures)
        expect(governance_item.get("familyKey") == family_key, f"{family_key} block should surface governance verdict item", failures)
        expect(assist_item.get("familyKey") == family_key, f"{family_key} block should surface assist review item", failures)
        expect(bool(blocked.get("governanceFamilyAssistReviewSummary")), f"{family_key} block should include assist review summary", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS governance_family_assist_review_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
