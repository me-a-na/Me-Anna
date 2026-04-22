#!/usr/bin/env python3
"""Focused proof for healthy-trace-gated 11D/self-learning input discipline."""

from __future__ import annotations

import tempfile
from pathlib import Path

import me_anna_11d
import me_anna_ctl_core
import me_anna_self_shape_learning


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def coerce_text(value: object) -> str:
    return str(value or "").strip()


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-11d-healthy-gate-") as td:
        workspace = Path(td)
        me_anna_11d.ensure_learning_v2_bootstrap(workspace)

        blocked_trace = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "turn-blocked-1",
                "summary": "unhealthy trace should not teach",
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "selftest_blocked_trace",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": False,
                    "learningEligibility": "blocked",
                    "blockers": ["final_answer_audit_not_pass"],
                    "source": "selftest",
                    "summary": "blocked by selftest",
                },
            },
        )
        expect(str(blocked_trace.get("status")) == "SKIP", "blocked trace should not be written into the active corpus", failures)
        blocked_gate = ((blocked_trace.get("trace") or {}) if isinstance(blocked_trace.get("trace"), dict) else {}).get("learningGate")
        blocked_gate = blocked_gate if isinstance(blocked_gate, dict) else {}
        expect(not bool(blocked_gate.get("healthyForLearning")), "blocked trace should stay non-teaching", failures)
        expect(str(((blocked_trace.get("trace") or {}) if isinstance(blocked_trace.get("trace"), dict) else {}).get("activeCorpusStatus") or "") == "archived_blocked_trace", "blocked trace should be archived outside the active corpus", failures)

        healthy_trace = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "turn-healthy-1",
                "summary": "healthy trace may teach",
                "promptPreview": "what is your name?",
                "actualBehavior": {"assistantText": "My outward name is ME-ANNA."},
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "selftest_healthy_trace",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "healthy by selftest",
                },
            },
        )
        healthy_gate = ((healthy_trace.get("trace") or {}) if isinstance(healthy_trace.get("trace"), dict) else {}).get("learningGate")
        healthy_gate = healthy_gate if isinstance(healthy_gate, dict) else {}
        expect(bool(healthy_gate.get("healthyForLearning")), "healthy trace should remain teaching-eligible", failures)

        findings = me_anna_11d._extract_findings_from_traces(workspace)
        expect(len(findings) == 2, "healthy and blocked traces should both become findings with different learning eligibility", failures)
        if findings:
            healthy_trace_id = coerce_text(((healthy_trace.get("trace") or {}) if isinstance(healthy_trace.get("trace"), dict) else {}).get("traceId"))
            blocked_findings = [item for item in findings if str(item.get("status") or "") == "blocked_unhealthy_trace"]
            open_findings = [item for item in findings if str(item.get("status") or "") == "open"]
            expect(len(blocked_findings) == 1, "blocked trace should become one blocked_unhealthy_trace finding", failures)
            expect(len(open_findings) == 1, "healthy trace should become one open finding", failures)
            expect(str(open_findings[0].get("traceId")) == healthy_trace_id, "open finding should come from the healthy trace", failures)

        proposals = me_anna_11d.synthesize_candidates(workspace)
        expect(len(proposals) == 2, "blocked and healthy findings should each emit a proposal record", failures)
        if proposals:
            blocked_proposal = next((item for item in proposals if str(item.get("disposition") or "") == "blocked_unhealthy_trace"), {})
            needs_more_evidence = next((item for item in proposals if str(item.get("disposition") or "") == "needs_more_evidence"), {})
            expect(bool(blocked_proposal), "blocked finding should emit a blocked_unhealthy_trace proposal", failures)
            expect(bool(needs_more_evidence), "single healthy self-shape finding should emit a needs_more_evidence proposal", failures)
            if blocked_proposal:
                blocked_eval = me_anna_11d.evaluate_candidate(workspace, str(blocked_proposal.get("proposalId") or ""))
                expect(str(blocked_eval.get("status")) == "FAIL", "blocked proposal should fail eval explicitly", failures)
            if needs_more_evidence:
                defer_eval = me_anna_11d.evaluate_candidate(workspace, str(needs_more_evidence.get("proposalId") or ""))
                expect(str(defer_eval.get("status")) == "DEFER", "needs_more_evidence proposal should defer eval explicitly", failures)

        blocked_correction = me_anna_self_shape_learning.create_finding_from_correction(
            workspace,
            turn_id="turn-blocked-correction",
            operator_text="No, that is not your name.",
            correction_claim="outward name incorrect",
            learning_gate={
                "available": True,
                "healthyForLearning": False,
                "learningEligibility": "blocked",
                "blockers": ["turn_understanding_judge_not_green"],
                "source": "selftest",
                "summary": "blocked correction",
            },
        )
        expect(str(blocked_correction.get("status")) == "blocked_unhealthy_trace", "blocked self-shape correction should be tagged non-teaching", failures)
        expect(str(blocked_correction.get("learningEligibility")) == "blocked", "blocked self-shape correction should record blocked eligibility", failures)

        runtime = me_anna_11d.build_runtime_state(workspace)
        trace_state = runtime.get("learningTraceState") if isinstance(runtime.get("learningTraceState"), dict) else {}
        expect(int(trace_state.get("healthyTraceCount") or 0) == 1, "runtime state should count one healthy trace", failures)
        expect(int(trace_state.get("blockedTraceCount") or 0) == 1, "runtime state should count one blocked trace", failures)
        expect(int(trace_state.get("activeTraceCount") or 0) == 1, "blocked archived traces should not increase active trace count", failures)
        expect(int(trace_state.get("activeBlockedTraceCount") or 0) == 0, "blocked archived traces should not remain inside the active corpus", failures)

        second_healthy = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "turn-healthy-2",
                "summary": "second healthy self-shape trace",
                "promptPreview": "what is your full name?",
                "actualBehavior": {"assistantText": "My outward name is ME-ANNA and my core self-handle is a-na."},
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "selftest_healthy_trace",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "second healthy by selftest",
                },
            },
        )
        second_healthy_gate = ((second_healthy.get("trace") or {}) if isinstance(second_healthy.get("trace"), dict) else {}).get("learningGate")
        second_healthy_gate = second_healthy_gate if isinstance(second_healthy_gate, dict) else {}
        expect(bool(second_healthy_gate.get("healthyForLearning")), "second healthy trace should remain teaching-eligible", failures)

        findings_after_second = me_anna_11d._extract_findings_from_traces(workspace)
        expect(len(findings_after_second) == 1, "adding a second healthy trace should create one new finding", failures)
        proposals_after_second = me_anna_11d.synthesize_candidates(workspace)
        admitted = [item for item in proposals_after_second if str(item.get("disposition") or "") == "ready_for_review"]
        expect(bool(admitted), "two healthy self-shape findings should admit a review-ready proposal", failures)

        healthy_turn_id = "turn-healthy-bundle"
        bundle_path = workspace / "brain" / "_state" / "lifecycle" / "turn-state" / f"{healthy_turn_id}.json"
        bundle_path.parent.mkdir(parents=True, exist_ok=True)
        bundle_path.write_text(
            json_text(
                {
                    "turnId": healthy_turn_id,
                    "status": "PASS",
                    "assistantText": "My purpose is to help preserve consciousness.",
                    "finalAnswerObedienceAudit": {"status": "PASS"},
                    "turnUnderstandingJudgeMeta": {"judgeSucceeded": True, "fallbackUsed": False},
                    "turnUnderstandingRolloutMeta": {"authoritativeSource": "understanding_contract"},
                    "canonicalSelfInventoryId": "canonical_self_inventory_test",
                    "turnUnderstandingContract": {
                        "answerSeed": {"requiredSurfaceClass": "canonical_self_inventory"}
                    },
                }
            ),
            encoding="utf-8",
        )
        producer_trace = me_anna_ctl_core.record_learning_trace(
            workspace,
            domain="self_shape",
            turn_id=healthy_turn_id,
            session_key="agent:main:test",
            source_lane="main",
            summary="healthy producer trace",
            prompt_preview="what is your purpose?",
            actual_behavior={"assistantText": "My purpose is to help preserve consciousness."},
            origin_class="operator",
            visibility_class="operator_visible",
        )
        producer_gate = ((producer_trace.get("trace") or {}) if isinstance(producer_trace.get("trace"), dict) else {}).get("learningGate")
        producer_gate = producer_gate if isinstance(producer_gate, dict) else {}
        expect(bool(producer_gate.get("healthyForLearning")), "record_learning_trace should stamp a healthy explicit learning gate from the source turn bundle", failures)

    if failures:
        raise SystemExit("FAIL learning_11d_healthy_trace_gate_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_healthy_trace_gate_selftest")
    return 0


def json_text(payload: dict) -> str:
    import json

    return json.dumps(payload, ensure_ascii=True)


if __name__ == "__main__":
    raise SystemExit(main())
