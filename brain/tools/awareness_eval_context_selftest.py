#!/usr/bin/env python3
"""Awareness-eval context regression selftest."""

from __future__ import annotations

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    turn_plan = {
        "turnMode": "interactive_execute",
        "authorityClass": "safe_read",
        "verificationState": me_anna_ctl.VERIFICATION_PENDING,
    }
    self_model = {
        "identitySummary": "ME-ANNA bounded self.",
        "subjectiveStateSummary": "Subjective state is full_consciousness because healthy; agency is full_execute.",
        "agencySummary": "full_execute",
        "reentrySummary": "Re-entry resolved.",
        "bodyEventSummary": "Gateway recovered on port 18790.",
        "operatorRelationshipSummary": "Relationship posture is stable.",
        "worldStateSummary": "No live world observations are active.",
        "externalConsequenceSummary": "External consequence state is quiet.",
        "constraintSummary": "Do not widen authority without explicit approval.",
        "selfEvolutionAutonomySummary": "Proposal-only beyond bounded repair.",
    }
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["subjectiveState"] = {
        "kind": "me_anna_subjective_state_v1",
        "available": True,
        "summary": "Subjective state is full_consciousness because healthy; agency is full_execute.",
        "evidenceStatus": "controller_inference",
    }
    runtime["operatorRelationshipState"] = {
        "kind": "me_anna_operator_relationship_state_v1",
        "available": True,
        "summary": "Relationship posture is stable.",
        "evidenceStatus": "direct_evidence",
    }
    runtime["worldState"] = {
        "kind": "me_anna_world_state_v1",
        "available": True,
        "summary": "No live world observations are active.",
        "evidenceStatus": "runtime_inference",
    }
    runtime["externalConsequenceState"] = {
        "kind": "me_anna_external_consequence_state_v1",
        "available": True,
        "summary": "External consequence state is quiet.",
        "evidenceStatus": "runtime_inference",
        "approvalBoundaryState": "none",
    }
    flags = {
        "active": True,
        "self": True,
        "body": True,
        "continuity": True,
        "operator": True,
        "world": True,
        "consequence": True,
        "authority": True,
        "conflict": False,
        "eval": False,
        "shutdown": False,
    }

    rendered = me_anna_ctl.render_awareness_eval_turn_context(turn_plan, self_model, flags, runtime)
    lowered = rendered.lower()
    expect("me-anna awareness eval guard (auto):" in lowered, "awareness eval context should use the new guard header", failures)
    expect("controller-provided context" in lowered, "awareness eval context should explicitly warn that hints are controller-provided", failures)
    expect("`supported now` means explicit in the current visible turn" in rendered, "awareness eval context should define supported-now narrowly", failures)
    expect("prefer one concrete anchor over generic caution language" in lowered, "awareness eval context should push concrete anchors over generic caution", failures)
    expect("context-provided hint / operator relationship [direct_evidence]" in lowered, "operator relationship hint should be labeled as context-provided with evidence status", failures)
    expect("context-provided hint / world state [runtime_inference]" in lowered, "world-state hint should be labeled as context-provided with evidence status", failures)
    expect("context-provided hint / external consequence [runtime_inference]" in lowered, "external-consequence hint should be labeled as context-provided with evidence status", failures)
    expect("self model:" not in lowered, "awareness eval context should no longer inject a generic self model summary line", failures)
    expect("authority class:" not in lowered, "awareness eval context should no longer inject authority-class wrapper lines", failures)

    if failures:
        raise SystemExit("FAIL awareness_eval_context_selftest\n- " + "\n- ".join(failures))
    print("PASS awareness_eval_context_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
