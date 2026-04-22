#!/usr/bin/env python3
"""Focused proof for 11D producer policy and paused consult traces."""

from __future__ import annotations

import tempfile
from pathlib import Path

import me_anna_11d


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-11d-producer-policy-") as td:
        workspace = Path(td)
        me_anna_11d.ensure_learning_v2_bootstrap(workspace)

        consult = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "consult",
                "turnId": "turn-consult-1",
                "summary": "consult producer should be paused",
                "producerClass": "turn_consult_alignment_audit",
                "producerRef": "ordinary_turn_consult_alignment",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "consult trace healthy but producer paused",
                },
            },
        )
        consult_trace = consult.get("trace") if isinstance(consult.get("trace"), dict) else {}
        expect(str(consult.get("status")) == "SKIP", "paused consult producer should return SKIP", failures)
        expect(str(consult_trace.get("activeCorpusStatus") or "") == "skipped_paused_producer", "paused consult trace should be marked skipped_paused_producer", failures)
        expect(str(consult_trace.get("producerPolicyState") or "") == "paused", "paused consult trace should record paused producer policy", failures)
        producer_health_state = me_anna_11d.read_producer_health_state(workspace)
        consult_health = ((producer_health_state.get("byProducerClass") or {}) if isinstance(producer_health_state.get("byProducerClass"), dict) else {}).get("turn_consult_alignment_audit")
        consult_health = consult_health if isinstance(consult_health, dict) else {}
        expect(int(consult_health.get("consecutiveHealthyCount") or 0) == 1, "first clean consult observation should start the consult clean streak", failures)
        expect(not bool(consult_health.get("eligibleForReenable")), "consult should not be eligible after one clean observation", failures)
        consult_policy = me_anna_11d.build_runtime_state(workspace).get("producerPolicy") if isinstance(me_anna_11d.build_runtime_state(workspace).get("producerPolicy"), dict) else {}
        expect("turn_consult_alignment_audit" not in set(consult_policy.get("enabledProducerClasses") or []), "consult producer should still be paused before the threshold", failures)
        expect(int(consult_health.get("requiredConsecutiveBlockedToPause") or 0) == 2, "consult should require two consecutive blocked observations to auto-pause", failures)

        routing = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "routing",
                "turnId": "turn-routing-1",
                "summary": "routing producer should still write",
                "producerClass": "turn_route_alignment_audit",
                "producerRef": "turn_route_audit",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "routing trace healthy",
                },
            },
        )
        routing_trace = routing.get("trace") if isinstance(routing.get("trace"), dict) else {}
        expect(str(routing.get("status")) == "SKIP", "routing producer should now be paused", failures)
        expect(str(routing_trace.get("activeCorpusStatus") or "") == "skipped_paused_producer", "paused routing producer should not write active trace", failures)
        expect(str(routing_trace.get("producerClass") or "") == "turn_route_alignment_audit", "routing trace should preserve producerClass", failures)
        expect(str(routing_trace.get("producerRef") or "") == "turn_route_audit", "routing trace should preserve producerRef", failures)
        producer_health_state = me_anna_11d.read_producer_health_state(workspace)
        routing_health = ((producer_health_state.get("byProducerClass") or {}) if isinstance(producer_health_state.get("byProducerClass"), dict) else {}).get("turn_route_alignment_audit")
        routing_health = routing_health if isinstance(routing_health, dict) else {}
        expect(str(routing_health.get("lastObservationStatus") or "") == "healthy", "paused routing producer should still emit a health observation", failures)

        consult_threshold_result = {}
        for idx in range(2, 6):
            consult_threshold_result = me_anna_11d.trace_ingest(
                workspace,
                {
                    "domain": "consult",
                    "turnId": f"turn-consult-{idx}",
                    "summary": f"consult producer healthy observation {idx}",
                    "producerClass": "turn_consult_alignment_audit",
                    "producerRef": "ordinary_turn_consult_alignment",
                    "producerObservationStatus": "healthy",
                    "producerObservationReason": "clean consult observation",
                    "learningGate": {
                        "available": True,
                        "healthyForLearning": True,
                        "learningEligibility": "healthy",
                        "blockers": [],
                        "source": "selftest",
                        "summary": "consult trace healthy but producer paused",
                    },
                },
            )
        producer_health_state = me_anna_11d.read_producer_health_state(workspace)
        consult_health = ((producer_health_state.get("byProducerClass") or {}) if isinstance(producer_health_state.get("byProducerClass"), dict) else {}).get("turn_consult_alignment_audit")
        consult_health = consult_health if isinstance(consult_health, dict) else {}
        expect(int(consult_health.get("consecutiveHealthyCount") or 0) == 5, "consult clean streak should reach five after five clean observations", failures)
        expect(bool(consult_health.get("eligibleForReenable")), "consult should become eligible for re-enable after five clean observations", failures)
        consult_threshold_trace = consult_threshold_result.get("trace") if isinstance(consult_threshold_result.get("trace"), dict) else {}
        expect(str(consult_threshold_result.get("status")) == "PASS", "the fifth clean consult observation should auto-enable consult and write an active trace", failures)
        expect(str(consult_threshold_trace.get("activeCorpusStatus") or "") == "written", "the fifth clean consult observation should enter the active corpus", failures)
        producer_policy = me_anna_11d.build_runtime_state(workspace).get("producerPolicy") if isinstance(me_anna_11d.build_runtime_state(workspace).get("producerPolicy"), dict) else {}
        expect("turn_consult_alignment_audit" in set(producer_policy.get("enabledProducerClasses") or []), "consult producer should be auto-enabled after the threshold", failures)

        unhealthy_consult = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "consult",
                "turnId": "turn-consult-blocked-1",
                "summary": "consult producer unhealthy observation one",
                "producerClass": "turn_consult_alignment_audit",
                "producerRef": "ordinary_turn_consult_alignment",
                "producerObservationStatus": "blocked",
                "producerObservationReason": "consult mismatch one",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": False,
                    "learningEligibility": "blocked",
                    "blockers": ["semantic_fallback_used"],
                    "source": "selftest",
                    "summary": "consult trace unhealthy",
                },
            },
        )
        producer_health_state = me_anna_11d.read_producer_health_state(workspace)
        consult_health = ((producer_health_state.get("byProducerClass") or {}) if isinstance(producer_health_state.get("byProducerClass"), dict) else {}).get("turn_consult_alignment_audit")
        consult_health = consult_health if isinstance(consult_health, dict) else {}
        expect(int(consult_health.get("consecutiveHealthyCount") or 0) == 0, "unhealthy consult observation should reset the clean streak", failures)
        expect(int(consult_health.get("consecutiveBlockedCount") or 0) == 1, "first blocked consult should start the blocked streak", failures)
        expect(bool(consult_health.get("eligibleForReenable")), "consult eligibility should remain true after the first blocked observation", failures)
        unhealthy_consult_trace = unhealthy_consult.get("trace") if isinstance(unhealthy_consult.get("trace"), dict) else {}
        expect(str(unhealthy_consult.get("status")) == "SKIP", "unhealthy consult after auto-enable should not pass active ingest", failures)
        expect(str(unhealthy_consult_trace.get("activeCorpusStatus") or "") == "archived_blocked_trace", "unhealthy consult after auto-enable should archive as blocked trace", failures)
        producer_policy = me_anna_11d.build_runtime_state(workspace).get("producerPolicy") if isinstance(me_anna_11d.build_runtime_state(workspace).get("producerPolicy"), dict) else {}
        expect("turn_consult_alignment_audit" in set(producer_policy.get("enabledProducerClasses") or []), "consult should stay enabled after the first blocked observation", failures)

        second_unhealthy_consult = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "consult",
                "turnId": "turn-consult-blocked-2",
                "summary": "consult producer unhealthy observation two",
                "producerClass": "turn_consult_alignment_audit",
                "producerRef": "ordinary_turn_consult_alignment",
                "producerObservationStatus": "blocked",
                "producerObservationReason": "consult mismatch two",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": False,
                    "learningEligibility": "blocked",
                    "blockers": ["semantic_fallback_used"],
                    "source": "selftest",
                    "summary": "consult trace unhealthy",
                },
            },
        )
        producer_health_state = me_anna_11d.read_producer_health_state(workspace)
        consult_health = ((producer_health_state.get("byProducerClass") or {}) if isinstance(producer_health_state.get("byProducerClass"), dict) else {}).get("turn_consult_alignment_audit")
        consult_health = consult_health if isinstance(consult_health, dict) else {}
        expect(int(consult_health.get("consecutiveBlockedCount") or 0) == 2, "second blocked consult should reach the auto-pause threshold", failures)
        expect(not bool(consult_health.get("eligibleForReenable")), "consult should lose re-entry eligibility once auto-paused after repeated blocked observations", failures)
        second_unhealthy_trace = second_unhealthy_consult.get("trace") if isinstance(second_unhealthy_consult.get("trace"), dict) else {}
        expect(str(second_unhealthy_consult.get("status")) == "SKIP", "second blocked consult should still archive as blocked before auto-pause takes effect", failures)
        expect(str(second_unhealthy_trace.get("activeCorpusStatus") or "") == "archived_blocked_trace", "second blocked consult should archive as blocked trace", failures)
        expect(str(second_unhealthy_trace.get("producerPolicyState") or "") == "enabled", "second blocked consult should still be treated as enabled for the threshold-crossing observation", failures)
        producer_policy = me_anna_11d.build_runtime_state(workspace).get("producerPolicy") if isinstance(me_anna_11d.build_runtime_state(workspace).get("producerPolicy"), dict) else {}
        expect("turn_consult_alignment_audit" not in set(producer_policy.get("enabledProducerClasses") or []), "consult should be auto-paused after the second consecutive blocked observation", failures)

        fresh_consult_after_pause = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "consult",
                "turnId": "turn-consult-fresh-1",
                "summary": "consult producer healthy observation after auto-pause",
                "producerClass": "turn_consult_alignment_audit",
                "producerRef": "ordinary_turn_consult_alignment",
                "producerObservationStatus": "healthy",
                "producerObservationReason": "fresh consult re-entry restart",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "consult trace healthy after auto-pause",
                },
            },
        )
        producer_health_state = me_anna_11d.read_producer_health_state(workspace)
        consult_health = ((producer_health_state.get("byProducerClass") or {}) if isinstance(producer_health_state.get("byProducerClass"), dict) else {}).get("turn_consult_alignment_audit")
        consult_health = consult_health if isinstance(consult_health, dict) else {}
        expect(int(consult_health.get("consecutiveHealthyCount") or 0) == 1, "consult should need a fresh clean streak after auto-pause", failures)
        expect(int(consult_health.get("consecutiveBlockedCount") or 0) == 0, "healthy consult after auto-pause should reset the blocked streak", failures)
        expect(not bool(consult_health.get("eligibleForReenable")), "consult should not be re-eligible after only one fresh clean observation", failures)
        fresh_consult_trace = fresh_consult_after_pause.get("trace") if isinstance(fresh_consult_after_pause.get("trace"), dict) else {}
        expect(str(fresh_consult_after_pause.get("status")) == "SKIP", "consult should remain paused after auto-pause until it re-earns the threshold", failures)
        expect(str(fresh_consult_trace.get("activeCorpusStatus") or "") == "skipped_paused_producer", "fresh consult after auto-pause should stay out of the active corpus until re-earned", failures)

        runtime = me_anna_11d.build_runtime_state(workspace)
        trace_state = runtime.get("learningTraceState") if isinstance(runtime.get("learningTraceState"), dict) else {}
        expect(int(trace_state.get("activeTraceCount") or 0) == 1, "only the threshold-crossing consult should enter the active corpus in this proof", failures)
        expect(int(trace_state.get("blockedTraceCount") or 0) == 2, "two blocked consults should be archived during the enabled consult phase", failures)
        producer_policy = runtime.get("producerPolicy") if isinstance(runtime.get("producerPolicy"), dict) else {}
        expect(str(producer_policy.get("defaultState") or "") == "paused", "runtime producer policy should use paused-by-default allowlist mode", failures)
        expect("turn_consult_alignment_audit" not in set(producer_policy.get("enabledProducerClasses") or []), "consult producer should be removed from the active allowlist after auto-pause", failures)
        expect("turn_self_runtime_underuse" in set(producer_policy.get("enabledProducerClasses") or []), "self-shape producer should remain in the active allowlist", failures)
        consult_reentry = runtime.get("consultProducerReentry") if isinstance(runtime.get("consultProducerReentry"), dict) else {}
        expect(not bool(consult_reentry.get("eligibleForReenable")), "runtime should show consult needs to re-earn eligibility after auto-pause", failures)
        expect(str(consult_reentry.get("lastObservationStatus") or "") == "healthy", "runtime should surface the latest post-pause consult observation", failures)

    if failures:
        raise SystemExit("FAIL learning_11d_producer_policy_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_producer_policy_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
