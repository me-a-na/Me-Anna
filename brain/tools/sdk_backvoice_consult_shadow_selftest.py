#!/usr/bin/env python3
"""SDK backvoice ordinary-turn consult shadow selftest."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_ctl_core
import me_anna_sdk_backvoice_shadow
import me_anna_sdk_gateway
import me_anna_sdk_registry
from compaction_truth_selftest import call_with_payload


PRIMARY_OPERATOR_SESSION = "agent:main:telegram:direct:685428367"


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def active_consult_payload() -> dict[str, object]:
    return {
        "status": "pass",
        "provider": "codex",
        "latencyMs": 11,
        "dispatch": me_anna_ctl_core.ExecutiveDispatchSummary(
            kind="backvoice",
            status="pass",
            source="backvoice_worker:codex",
            preview="active backvoice preview",
            detail_lines=["simulated active worker result"],
            evidence_paths=[],
        ),
        "selectedResult": {
            "providerRef": "openai-codex",
            "status": "pass",
            "summary": "active summary",
            "latencyMs": 11,
        },
    }


def reset_shadow_workspace(workspace: pathlib.Path) -> None:
    me_anna_sdk_registry.write_sdk_runtime_state(workspace, me_anna_sdk_registry.default_sdk_runtime_state())
    events_path = workspace / me_anna_sdk_registry.SDK_RUNTIME_EVENTS_REL
    if events_path.exists():
        events_path.unlink()


def configure_shadow(
    workspace: pathlib.Path,
    *,
    enabled: bool,
    timeout_seconds: int = 12,
    sample_goal: int = 10,
    sample_cooldown_minutes: int = 5,
    notes: str = "",
) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_sdk_backvoice_shadow_set,
        {
            "enabled": enabled,
            "timeoutSeconds": timeout_seconds,
            "sessionScopeMode": "preferred_operator_surface",
            "consultClasses": ["self_identity"],
            "sampleGoal": sample_goal,
            "sampleCooldownMinutes": sample_cooldown_minutes,
            "notes": notes or ("Enable live shadow." if enabled else "Disable live shadow."),
        },
        workspace=workspace,
    )


def review_shadow(workspace: pathlib.Path) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_sdk_backvoice_shadow_review,
        {},
        workspace=workspace,
    )


def run_compare(
    workspace: pathlib.Path,
    *,
    turn_id: str,
    session_key: str,
    comparison_class: str,
    sample_cooldown_minutes: int,
    gate_state_at_record: str,
    sample_goal_eligible: bool,
) -> dict[str, object] | None:
    return me_anna_sdk_backvoice_shadow.run_ordinary_turn_shadow_compare(
        workspace,
        prompt="Do you know who you are?",
        advisory_prompt="bounded advisory prompt for ordinary-turn consult shadow proof",
        turn_mode="interactive_execute",
        session_key=session_key,
        turn_id=turn_id,
        consult_class="self_identity",
        consult_target="both",
        active_consult=active_consult_payload(),
        comparison_class=comparison_class,
        scope_session_key=PRIMARY_OPERATOR_SESSION if comparison_class == me_anna_sdk_backvoice_shadow.COMPARISON_CLASS_LIVE_SHADOW else "",
        sample_goal_eligible=sample_goal_eligible,
        sample_cooldown_minutes=sample_cooldown_minutes,
        gate_state_at_record=gate_state_at_record,
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="sdk-backvoice-shadow-"))

    original_call_backvoice_lane = me_anna_sdk_gateway.call_backvoice_lane
    fake_mode = {"value": "pass"}
    shadow_calls: list[dict[str, str]] = []

    def fake_call_backvoice_lane(
        workspace_arg: pathlib.Path,
        config: dict[str, object],
        message: str,
        request_id: str,
        trace_id: str,
        *,
        synthetic_marker: str = "",
    ) -> tuple[bool, dict[str, object]]:
        shadow_calls.append(
            {
                "workspace": str(workspace_arg),
                "message": message,
                "requestId": request_id,
                "traceId": trace_id,
                "syntheticMarker": synthetic_marker,
                "mode": str(fake_mode["value"]),
            }
        )
        mode = str(fake_mode["value"])
        if mode == "fail":
            return False, {
                "lane": "backvoice",
                "status": "FAIL",
                "summary": "sdk shadow failure",
                "content": "",
                "latencyMs": 7,
                "providerRef": "openai-codex",
                "providerKind": "gateway_call",
                "providerEnvelopeVersion": "sdk_openai_compat_v2",
                "cleanupObserved": True,
                "sessionResidueObserved": False,
            }
        return True, {
            "lane": "backvoice",
            "status": "PASS",
            "summary": "sdk shadow summary",
            "content": "sdk shadow content",
            "latencyMs": 7,
            "providerRef": "openai-codex",
            "providerKind": "gateway_call",
            "providerEnvelopeVersion": "sdk_openai_compat_v2",
            "cleanupObserved": True,
            "sessionResidueObserved": mode == "residue",
        }

    me_anna_sdk_gateway.call_backvoice_lane = fake_call_backvoice_lane

    try:
        reset_shadow_workspace(workspace)
        set_result = configure_shadow(
            workspace,
            enabled=True,
            timeout_seconds=12,
            sample_goal=10,
            sample_cooldown_minutes=1,
            notes="Enable local shadow proof.",
        )
        expect(set_result.get("status") == "PASS", "shadow set command should pass", failures)
        shadow_state = set_result.get("backvoiceConsultShadowState") if isinstance(set_result.get("backvoiceConsultShadowState"), dict) else {}
        expect(bool(shadow_state.get("enabled")), "shadow state should be enabled", failures)
        expect(int(shadow_state.get("timeoutSeconds") or 0) == 12, "shadow timeout should persist", failures)
        expect(shadow_state.get("sessionScopeMode") == "preferred_operator_surface", "shadow scope mode should persist", failures)
        expect(shadow_state.get("consultClassAllowlist") == ["self_identity"], "shadow consult allowlist should persist", failures)
        expect(int(shadow_state.get("sampleGoal") or 0) == 10, "shadow sample goal should persist", failures)
        expect(int(shadow_state.get("sampleCooldownMinutes") or -1) == 1, "shadow sample cooldown should persist", failures)
        expect(shadow_state.get("gateState") == "collecting", "shadow gate state should begin collecting", failures)

        active_before = json.dumps(active_consult_payload(), default=lambda x: x.as_dict() if hasattr(x, "as_dict") else str(x), ensure_ascii=True, sort_keys=True)

        allowed, gate_state, gate_reason = me_anna_sdk_backvoice_shadow.live_shadow_sampling_gate(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY_OPERATOR_SESSION,
            consult_class="self_identity",
            consult_target="both",
            active_consult=active_consult_payload(),
            scope_session_key=PRIMARY_OPERATOR_SESSION,
        )
        expect(allowed, "preferred operator surface should be eligible for live shadow", failures)
        expect(gate_reason == "", "preferred operator surface should not produce a rejection reason", failures)
        expect(gate_state.get("gateState") == "collecting", "eligible live shadow should see collecting gate state", failures)

        mismatch_allowed, _, mismatch_reason = me_anna_sdk_backvoice_shadow.live_shadow_sampling_gate(
            workspace,
            turn_mode="interactive_execute",
            session_key="agent:main:telegram:direct:other",
            consult_class="self_identity",
            consult_target="both",
            active_consult=active_consult_payload(),
            scope_session_key=PRIMARY_OPERATOR_SESSION,
        )
        expect(not mismatch_allowed and mismatch_reason == "session_scope_mismatch", "non-preferred sessions should be skipped", failures)

        class_allowed, _, class_reason = me_anna_sdk_backvoice_shadow.live_shadow_sampling_gate(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY_OPERATOR_SESSION,
            consult_class="meaning_mission",
            consult_target="both",
            active_consult=active_consult_payload(),
            scope_session_key=PRIMARY_OPERATOR_SESSION,
        )
        expect(not class_allowed and class_reason == "consult_class_not_allowed", "consult classes outside the allowlist should be skipped", failures)

        local_compare = run_compare(
            workspace,
            turn_id="turn-shadow-proof-1",
            session_key="agent:main:shadow-proof-local",
            comparison_class=me_anna_sdk_backvoice_shadow.COMPARISON_CLASS_LOCAL_PROOF,
            sample_cooldown_minutes=1,
            gate_state_at_record=me_anna_sdk_backvoice_shadow.GATE_STATE_COLLECTING,
            sample_goal_eligible=False,
        )
        expect(isinstance(local_compare, dict), "local proof shadow compare should return a payload", failures)
        local_comparison = local_compare.get("comparison") if isinstance(local_compare.get("comparison"), dict) else {}
        expect(local_comparison.get("comparisonClass") == "local_proof", "local proof comparisons should be classified separately", failures)
        expect(local_comparison.get("sampleGoalEligible") is False, "local proof comparisons should not be sample-goal eligible", failures)
        expect(local_comparison.get("visibleLeak") is False, "local proof comparisons should not leak visibly", failures)
        expect(local_comparison.get("artifactLeak") is False, "local proof comparisons should not leak artifacts", failures)
        expect(local_comparison.get("cleanupObserved") is True, "local proof comparisons should observe cleanup", failures)
        expect(local_comparison.get("sessionResidueObserved") is False, "local proof comparisons should not leave session residue", failures)

        review_after_local = review_shadow(workspace)
        expect(int(review_after_local.get("comparisonCount") or 0) == 1, "local proof should increment total comparison count", failures)
        expect(int(review_after_local.get("localProofComparisonCount") or 0) == 1, "local proof should increment local proof count", failures)
        expect(int(review_after_local.get("liveComparisonCount") or 0) == 0, "local proof should not increment live comparison count", failures)
        expect(int(review_after_local.get("liveCleanComparisonCount") or 0) == 0, "local proof should not increment live clean count", failures)

        live_compare = run_compare(
            workspace,
            turn_id="turn-live-proof-1",
            session_key=PRIMARY_OPERATOR_SESSION,
            comparison_class=me_anna_sdk_backvoice_shadow.COMPARISON_CLASS_LIVE_SHADOW,
            sample_cooldown_minutes=1,
            gate_state_at_record=me_anna_sdk_backvoice_shadow.GATE_STATE_COLLECTING,
            sample_goal_eligible=True,
        )
        expect(isinstance(live_compare, dict), "live shadow compare should return a payload", failures)
        live_comparison = live_compare.get("comparison") if isinstance(live_compare.get("comparison"), dict) else {}
        expect(live_comparison.get("comparisonClass") == "live_shadow", "live shadow comparisons should be classified separately", failures)
        expect(live_comparison.get("scopeSessionKey") == PRIMARY_OPERATOR_SESSION, "live shadow comparisons should store the scope session key", failures)
        expect(live_comparison.get("sampleGoalEligible") is True, "live shadow comparisons should be sample-goal eligible", failures)
        expect(live_comparison.get("sampleCooldownMinutes") == 1, "live shadow comparisons should persist the sample cooldown", failures)

        review_after_live = review_shadow(workspace)
        expect(int(review_after_live.get("comparisonCount") or 0) == 2, "live shadow should increment total comparison count", failures)
        expect(int(review_after_live.get("liveComparisonCount") or 0) == 1, "live shadow should increment live comparison count", failures)
        expect(int(review_after_live.get("liveCleanComparisonCount") or 0) == 1, "clean live shadow should increment clean live count", failures)
        expect(int(review_after_live.get("remainingSamples") or 0) == 9, "remaining samples should decrease after a clean live sample", failures)
        expect(review_after_live.get("gateState") == "collecting", "gate state should remain collecting after one clean live sample", failures)

        cooldown_allowed, _, cooldown_reason = me_anna_sdk_backvoice_shadow.live_shadow_sampling_gate(
            workspace,
            turn_mode="interactive_execute",
            session_key=PRIMARY_OPERATOR_SESSION,
            consult_class="self_identity",
            consult_target="both",
            active_consult=active_consult_payload(),
            scope_session_key=PRIMARY_OPERATOR_SESSION,
        )
        expect(not cooldown_allowed and cooldown_reason == "cooldown_active", "cooldown should block a second live sample inside five minutes", failures)

        active_after = json.dumps(active_consult_payload(), default=lambda x: x.as_dict() if hasattr(x, "as_dict") else str(x), ensure_ascii=True, sort_keys=True)
        expect(active_before == active_after, "shadow compare helpers must not mutate the active consult payload", failures)

        reset_shadow_workspace(workspace)
        configure_shadow(
            workspace,
            enabled=True,
            timeout_seconds=12,
            sample_goal=10,
            sample_cooldown_minutes=0,
            notes="Enable residue auto-disable proof.",
        )
        fake_mode["value"] = "residue"
        run_compare(
            workspace,
            turn_id="turn-live-residue-1",
            session_key=PRIMARY_OPERATOR_SESSION,
            comparison_class=me_anna_sdk_backvoice_shadow.COMPARISON_CLASS_LIVE_SHADOW,
            sample_cooldown_minutes=0,
            gate_state_at_record=me_anna_sdk_backvoice_shadow.GATE_STATE_COLLECTING,
            sample_goal_eligible=True,
        )
        residue_review = review_shadow(workspace)
        expect(bool(residue_review.get("autoDisabled")), "session residue should auto-disable live shadow sampling", failures)
        expect(residue_review.get("gateState") == "auto_disabled", "session residue should move the gate to auto_disabled", failures)
        expect(residue_review.get("autoDisableReason") == "session_residue", "session residue should record the auto-disable reason", failures)
        expect(not bool((residue_review.get("backvoiceConsultShadowState") or {}).get("enabled")), "session residue should disable further live sampling", failures)

        reset_shadow_workspace(workspace)
        configure_shadow(
            workspace,
            enabled=True,
            timeout_seconds=12,
            sample_goal=10,
            sample_cooldown_minutes=0,
            notes="Enable consecutive failure proof.",
        )
        fake_mode["value"] = "fail"
        for index in range(3):
            run_compare(
                workspace,
                turn_id=f"turn-live-fail-{index}",
                session_key=PRIMARY_OPERATOR_SESSION,
                comparison_class=me_anna_sdk_backvoice_shadow.COMPARISON_CLASS_LIVE_SHADOW,
                sample_cooldown_minutes=0,
                gate_state_at_record=me_anna_sdk_backvoice_shadow.GATE_STATE_COLLECTING,
                sample_goal_eligible=True,
            )
        fail_review = review_shadow(workspace)
        expect(int(fail_review.get("liveComparisonCount") or 0) == 3, "three live failures should increment live comparison count three times", failures)
        expect(int(fail_review.get("consecutiveLiveFailureCount") or 0) == 3, "three live failures should increment the consecutive live failure count", failures)
        expect(bool(fail_review.get("autoDisabled")), "three consecutive live failures should auto-disable sampling", failures)
        expect(fail_review.get("autoDisableReason") == "consecutive_live_failures", "three consecutive live failures should record the auto-disable reason", failures)
        expect(fail_review.get("gateState") == "auto_disabled", "three consecutive live failures should move the gate to auto_disabled", failures)

        reset_shadow_workspace(workspace)
        configure_shadow(
            workspace,
            enabled=True,
            timeout_seconds=12,
            sample_goal=10,
            sample_cooldown_minutes=0,
            notes="Enable sample goal proof.",
        )
        fake_mode["value"] = "pass"
        for index in range(10):
            run_compare(
                workspace,
                turn_id=f"turn-live-pass-{index}",
                session_key=PRIMARY_OPERATOR_SESSION,
                comparison_class=me_anna_sdk_backvoice_shadow.COMPARISON_CLASS_LIVE_SHADOW,
                sample_cooldown_minutes=0,
                gate_state_at_record=me_anna_sdk_backvoice_shadow.GATE_STATE_COLLECTING,
                sample_goal_eligible=True,
            )
        sample_review = review_shadow(workspace)
        expect(int(sample_review.get("liveCleanComparisonCount") or 0) == 10, "ten clean live samples should increment the clean live count", failures)
        expect(sample_review.get("gateState") == "ready_for_sdk_2c", "ten clean live samples should move the gate to ready_for_sdk_2c", failures)
        expect(not bool((sample_review.get("backvoiceConsultShadowState") or {}).get("enabled")), "reaching the live sample goal should stop further sampling", failures)
        expect(
            int(sample_review.get("remainingSamples") if sample_review.get("remainingSamples") is not None else -1) == 0,
            "reaching the sample goal should leave zero remaining samples",
            failures,
        )
        expect(not bool(sample_review.get("autoDisabled")), "reaching the live sample goal should not mark the shadow as auto-disabled", failures)

        disable_result = configure_shadow(
            workspace,
            enabled=False,
            timeout_seconds=12,
            sample_goal=10,
            sample_cooldown_minutes=0,
            notes="Disable local shadow proof.",
        )
        final_state = disable_result.get("backvoiceConsultShadowState") if isinstance(disable_result.get("backvoiceConsultShadowState"), dict) else {}
        expect(not bool(final_state.get("enabled")), "shadow state should disable cleanly", failures)
    finally:
        me_anna_sdk_gateway.call_backvoice_lane = original_call_backvoice_lane

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: sdk backvoice consult shadow selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
