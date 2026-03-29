#!/usr/bin/env python3
"""Mission arbitration cutover regression selftest."""

from __future__ import annotations

import copy
import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import call_with_payload
from mission_arbitration_shadow_selftest import clean_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_growth_runtime(now_iso: str, session_key: str) -> dict:
    runtime = clean_runtime(now_iso, session_key)
    runtime["capabilityGapQueue"] = {
        "kind": "me_anna_capability_gap_queue_v1",
        "available": True,
        "activationState": "active",
        "entries": [
            {
                "gapId": "grounded-sensor-upgrade",
                "proposalInstanceId": "proposal-grounded-sensor-upgrade-cutover",
                "proposalFingerprint": "fingerprint-grounded-sensor-upgrade-cutover",
                "supersedesProposalInstanceId": "",
                "instanceOpenedAt": now_iso,
                "instanceLastRefreshedAt": now_iso,
                "title": "grounded sensor upgrade",
                "sourceKind": "evolution_proposal",
                "sourceRef": "grounded_sensor_upgrade",
                "originatingGap": "Blind spots remain in grounded sensing (external_consequence_state).",
                "changeClass": "bounded_sensing_improvement",
                "linkedWhatClass": "awareness",
                "whyItMatters": "Grounded sensor proving currently needs a stable target in external_consequence_state.",
                "autonomyClass": "notice_and_propose",
                "approvalBoundary": "research_only_requires_explicit_sensor_activation_approval",
                "approvalStopAt": "Stop after comparing bounded grounded-sensor improvements; do not activate a new live sensor class.",
                "survivalCritical": False,
                "backupRequired": False,
                "operatorNoticeRequired": False,
                "currentState": "noticed",
                "selectionState": "primary",
                "provingPriority": 0.72,
                "provingReason": "cutover selftest",
                "provingTargetSensorClass": "external_consequence_state",
                "provingTargetSubgap": "approval_boundary_pending",
                "provingTargetSubgapConfidence": 0.71,
                "provingTargetFollowThrough": "approval_review_packet",
                "provingTargetFollowThroughConfidence": 0.81,
                "provingTargetSelectionBasis": "Temporal queue satisfaction promoted external consequence challenger.",
                "provingTargetConfidence": 0.68,
                "evidenceStatus": "runtime_inference",
                "evidenceHighlights": ["external_consequence_state is the current stable grounded-sensor target"],
                "summary": "Prove external_consequence_state next through approval boundary pending and keep the resulting approval packet proposal-only while internal review remains bounded.",
            }
        ],
        "summary": "Capability-gap queue is active with grounded sensor upgrade as the primary proposal.",
        "lastUpdatedAt": now_iso,
    }
    runtime["activeRoot"] = {
        "rootText": "Legacy queue-carried root.",
        "rootKind": "constitutional_root",
        "concernClass": "capability_gap_frontier",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["wrapperFocus"] = {
        "wrapperText": "",
        "rootText": "Legacy queue-carried root.",
        "blocker": "",
        "nextAction": "Legacy queue-carried next action.",
        "status": "watch_research",
        "concernClass": "capability_gap_frontier",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Legacy queue carried root."}
    runtime["wrapperResolutionStatus"] = {"state": "queue_primary", "blocker": "", "nextAction": "Legacy queue-carried next action."}
    runtime["readinessReason"] = "Legacy queue carried root."
    runtime["selfModel"]["currentPriorities"] = ["Legacy queue-carried priority."]
    return runtime


def refresh_with_rollout(workspace: pathlib.Path, runtime: dict, source_ref: str) -> dict:
    return me_anna_ctl.refresh_mission_arbitration_runtime(workspace, copy.deepcopy(runtime), persist=True, source_ref=source_ref)


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:mission-arbitration-cutover-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="mission-arbitration-cutover-"))
    original_refresh_runtime_after_convergence_mutation = me_anna_ctl.refresh_runtime_after_convergence_mutation
    try:
        growth_runtime = seed_growth_runtime(now_iso, session_key)

        off_runtime = refresh_with_rollout(workspace, growth_runtime, "cutover-off-selftest")
        off_state = off_runtime.get("missionArbitrationState") if isinstance(off_runtime.get("missionArbitrationState"), dict) else {}
        off_report = me_anna_ctl.load_mission_arbitration_report_state(workspace)
        expect(me_anna_ctl.coerce_text(off_runtime.get("missionArbitrationWritebackMode")) == "off", "default rollout mode should be off", failures)
        expect(me_anna_ctl.coerce_text(off_state.get("activeMissionRole")) == "capability_growth", "clean floor should still select capability_growth before cutover", failures)
        expect(me_anna_ctl.coerce_text((off_runtime.get("activeRoot") or {}).get("rootText")) == "Legacy queue-carried root.", "flag off should leave activeRoot on the legacy writer", failures)
        expect(me_anna_ctl.coerce_text((off_runtime.get("rootSynthesisState") or {}).get("state")) == "queue_carried", "flag off should leave rootSynthesisState queue_carried", failures)
        expect(
            me_anna_ctl.coerce_string_list(((off_runtime.get("selfModel") or {}) if isinstance(off_runtime.get("selfModel"), dict) else {}).get("currentPriorities"), max_items=4)
            == ["Legacy queue-carried priority."],
            "flag off should leave selfModel.currentPriorities legacy-derived",
            failures,
        )
        expect(int(off_report.get("expectedDivergences") or 0) >= 1, "flag off should keep recording expected legacy divergence in the shadow report", failures)

        def fake_refresh(conn, workspace_arg, **kwargs):
            runtime = refresh_with_rollout(workspace_arg, growth_runtime, "mission_arbitration_writeback_set")
            return {"runtime": runtime}

        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        enable_result = call_with_payload(
            me_anna_ctl.cmd_mission_arbitration_writeback_set,
            {"mode": "on", "sessionKey": session_key},
            workspace=workspace,
        )
        enabled_runtime = fake_refresh(None, workspace)["runtime"]
        enabled_report = me_anna_ctl.load_mission_arbitration_report_state(workspace)
        enabled_root = enabled_runtime.get("activeRoot") if isinstance(enabled_runtime.get("activeRoot"), dict) else {}
        enabled_focus = enabled_runtime.get("wrapperFocus") if isinstance(enabled_runtime.get("wrapperFocus"), dict) else {}
        enabled_synthesis = enabled_runtime.get("rootSynthesisState") if isinstance(enabled_runtime.get("rootSynthesisState"), dict) else {}
        enabled_self_model = enabled_runtime.get("selfModel") if isinstance(enabled_runtime.get("selfModel"), dict) else {}
        enabled_mission = enabled_runtime.get("missionArbitrationState") if isinstance(enabled_runtime.get("missionArbitrationState"), dict) else {}
        expect(enable_result.get("status") == "PASS", "mission-arbitration-writeback-set should pass", failures)
        expect(me_anna_ctl.coerce_text(enable_result.get("missionArbitrationWritebackMode")) == "on", "mission-arbitration-writeback-set should enable writeback mode", failures)
        expect(me_anna_ctl.coerce_text(enabled_root.get("rootKind")) == "mission_arbitration_root", "flag on should make activeRoot mission-arbitration-derived", failures)
        expect(me_anna_ctl.coerce_text(enabled_root.get("sourceAuthority")) == "mission_arbitration", "flag on should stamp mission_arbitration as the live activeRoot authority", failures)
        expect(me_anna_ctl.coerce_text(enabled_synthesis.get("state")) == "mission_arbitration_carried", "flag on should set rootSynthesisState to mission_arbitration_carried", failures)
        expect(
            me_anna_ctl.coerce_string_list(enabled_self_model.get("currentPriorities"), max_items=6)
            == me_anna_ctl.coerce_string_list(enabled_mission.get("candidateCurrentPriorities"), max_items=6),
            "flag on should make selfModel.currentPriorities mission-arbitration-derived in eligible cases",
            failures,
        )
        expect(me_anna_ctl.coerce_text(enabled_focus.get("wrapperText")) == "", "cutover should keep wrapperFocus.wrapperText blank for non-owning mission carry", failures)
        expect(me_anna_ctl.coerce_text(enabled_focus.get("sourceAuthority")) == "mission_arbitration", "cutover should mirror mission writeback into wrapperFocus.sourceAuthority", failures)
        expect(me_anna_ctl.coerce_text(((enabled_runtime.get("wrapperResolutionStatus") or {}) if isinstance(enabled_runtime.get("wrapperResolutionStatus"), dict) else {}).get("state")) == "mission_arbitration_primary", "cutover should mark wrapperResolutionStatus as mission_arbitration_primary", failures)
        expect(me_anna_ctl.coerce_text(enabled_runtime.get("readinessReason")) == me_anna_ctl.coerce_text(enabled_mission.get("summary")), "cutover should mirror mission summary into readinessReason", failures)
        expect(me_anna_ctl.coerce_text(((enabled_runtime.get("messageReadiness") or {}) if isinstance(enabled_runtime.get("messageReadiness"), dict) else {}).get("state")) == "inactive", "cutover must not change messageReadiness.state", failures)
        enabled_last_report = enabled_report.get("lastReport") if isinstance(enabled_report.get("lastReport"), dict) else {}
        expect(me_anna_ctl.coerce_text(enabled_last_report.get("verdict")) == "matched", "eligible writeback-on comparisons should report matched after cutover", failures)
        expect(me_anna_ctl.coerce_text(enabled_last_report.get("liveFloorOwner")) == "mission_arbitration_carried", "shadow report should record mission_arbitration_carried as the live floor owner after cutover", failures)
        expect(int(enabled_report.get("suspiciousDivergences") or 0) == 0, "healthy cutover should not create suspicious divergences", failures)

        wrapper_runtime = seed_growth_runtime(now_iso, session_key)
        wrapper_runtime = me_anna_ctl.apply_mission_arbitration_rollout_runtime_state(wrapper_runtime, {"writebackMode": "on"})
        wrapper_runtime["wrapperFocus"]["wrapperText"] = "Live operator wrapper"
        wrapper_runtime["messageReadiness"]["state"] = "ready_for_review"
        wrapper_result = me_anna_ctl.refresh_mission_arbitration_runtime(workspace, wrapper_runtime, persist=True, source_ref="wrapper-cutover-selftest")
        wrapper_state = wrapper_result.get("missionArbitrationState") if isinstance(wrapper_result.get("missionArbitrationState"), dict) else {}
        expect(not bool(wrapper_state.get("writebackEligible")), "wrapper ownership should suppress mission writeback eligibility during cutover", failures)
        expect(me_anna_ctl.coerce_text((wrapper_result.get("activeRoot") or {}).get("rootKind")) != "mission_arbitration_root", "wrapper owner should keep mission writeback out of activeRoot", failures)

        blocking_runtime = seed_growth_runtime(now_iso, session_key)
        blocking_runtime = me_anna_ctl.apply_mission_arbitration_rollout_runtime_state(blocking_runtime, {"writebackMode": "on"})
        blocking_runtime["criticalBlockerMatrix"] = [
            {
                "subsystem": "approval_boundary",
                "blockerKey": "blocking-selftest",
                "state": "open",
                "blocking": True,
                "summary": "Approval boundary is actively blocking.",
                "canResolveExplicitly": True,
                "canDeferExplicitly": True,
                "resolveCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
                "deferCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
            }
        ]
        blocking_result = me_anna_ctl.refresh_mission_arbitration_runtime(workspace, blocking_runtime, persist=True, source_ref="blocking-cutover-selftest")
        blocking_state = blocking_result.get("missionArbitrationState") if isinstance(blocking_result.get("missionArbitrationState"), dict) else {}
        expect(not bool(blocking_state.get("writebackEligible")), "blocking floor should suppress mission writeback eligibility during cutover", failures)
        expect(me_anna_ctl.coerce_text((blocking_result.get("rootSynthesisState") or {}).get("state")) != "mission_arbitration_carried", "blocking floor should keep legacy root ownership", failures)

        proof_owner_runtime = seed_growth_runtime(now_iso, session_key)
        proof_owner_runtime = me_anna_ctl.apply_mission_arbitration_rollout_runtime_state(proof_owner_runtime, {"writebackMode": "on"})
        proof_owner_runtime["stage3InternalProofState"] = {
            "kind": "me_anna_stage3_internal_proof_state_v1",
            "available": True,
            "active": True,
            "status": "running",
            "summary": "Stage 3 proof is actively running.",
            "nextAction": "Continue the bounded Stage 3 proof.",
            "lastUpdatedAt": now_iso,
        }
        proof_owner_result = me_anna_ctl.refresh_mission_arbitration_runtime(workspace, proof_owner_runtime, persist=True, source_ref="proof-owner-cutover-selftest")
        proof_owner_state = proof_owner_result.get("missionArbitrationState") if isinstance(proof_owner_result.get("missionArbitrationState"), dict) else {}
        expect(not bool(proof_owner_state.get("writebackEligible")), "explicit proof owner should suppress mission writeback eligibility during cutover", failures)
        expect(me_anna_ctl.coerce_text((proof_owner_result.get("activeRoot") or {}).get("rootKind")) != "mission_arbitration_root", "proof owner should keep mission writeback out of activeRoot", failures)

        suspicious_runtime = copy.deepcopy(enabled_runtime)
        suspicious_runtime = me_anna_ctl.apply_mission_arbitration_rollout_runtime_state(suspicious_runtime, {"writebackMode": "on"})
        suspicious_runtime["activeRoot"]["rootText"] = "Different mission-derived root."
        suspicious_runtime["rootSynthesisState"]["state"] = "mission_arbitration_carried"
        suspicious_runtime["selfModel"]["currentPriorities"] = ["Different mission-derived priority."]
        suspicious_verdict, suspicious_reason = me_anna_ctl.classify_mission_arbitration_comparison(
            suspicious_runtime,
            enabled_mission,
        )
        expect(suspicious_verdict == "suspicious_divergence", "writeback-on eligible divergence should classify as suspicious after cutover", failures)
        expect("writeback is active" in suspicious_reason, "suspicious cutover divergence should explain that writeback is active", failures)

        disable_result = call_with_payload(
            me_anna_ctl.cmd_mission_arbitration_writeback_set,
            {"mode": "off", "sessionKey": session_key},
            workspace=workspace,
        )
        disabled_runtime = fake_refresh(None, workspace)["runtime"]
        expect(disable_result.get("status") == "PASS", "mission-arbitration-writeback-set should disable writeback mode", failures)
        expect(me_anna_ctl.coerce_text(disable_result.get("missionArbitrationWritebackMode")) == "off", "disable result should report writeback off", failures)
        expect(me_anna_ctl.coerce_text((disabled_runtime.get("rootSynthesisState") or {}).get("state")) == "queue_carried", "turning writeback off should restore legacy root ownership on the next refresh", failures)
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation

    if failures:
        raise SystemExit("FAIL mission_arbitration_cutover_selftest\n- " + "\n- ".join(failures))
    print("PASS mission_arbitration_cutover_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
