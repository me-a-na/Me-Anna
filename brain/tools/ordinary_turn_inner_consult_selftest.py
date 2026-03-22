#!/usr/bin/env python3
"""Ordinary-turn inner consultation regression selftest."""

from __future__ import annotations

import argparse
import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import call_with_payload, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_runtime(now_iso: str, session_key: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": False,
        "fallbackUsed": False,
        "reason": "",
        "summary": "Continuity is available and clean.",
        "lastUpdatedAt": now_iso,
    }
    runtime["continuityConsumptionState"] = {
        "requiredFirst": False,
        "consumedBy": [],
        "consumedAt": "",
        "handoffAcknowledged": True,
        "handoffAcknowledgedAt": now_iso,
        "awaitingHandoff": False,
        "reason": "",
    }
    runtime["continuityRequiredFirst"] = False
    runtime["continuityFallbackUsed"] = False
    runtime["continuitySessionKey"] = session_key
    runtime["continuitySessionScope"] = "preferred_session"
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["wrapperFocus"] = {
        "wrapperText": "",
        "rootText": "Keep ordinary-turn reflection bounded and controller-first.",
        "blocker": "",
        "nextAction": "Answer the operator directly unless explicit consult policy says otherwise.",
        "status": "watch_research",
        "concernClass": "operator_reflection",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Keep ordinary-turn reflection bounded and controller-first.",
        "rootKind": "constitutional_root",
        "concernClass": "operator_reflection",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Operator-facing reflection is bounded."}
    runtime["criticalBlockerMatrix"] = []
    runtime["stageResumeState"] = {
        "kind": "me_anna_stage_resume_state_v1",
        "available": False,
        "status": "none",
        "summary": "",
        "lastUpdatedAt": now_iso,
    }
    runtime["stage3InternalProofState"] = {
        "kind": "me_anna_stage3_internal_proof_state_v1",
        "available": False,
        "active": False,
        "status": "inactive",
        "summary": "",
        "lastUpdatedAt": now_iso,
    }
    runtime["backvoice"]["activeProvider"] = "openclaw"
    runtime["backvoice"]["shadowProvider"] = "codex"
    runtime["backvoice"]["mode"] = "shadow"
    runtime["backvoice"]["fallbackEnabled"] = True
    runtime["backvoice"]["openclawBackvoiceSuspended"] = False
    runtime["backvoice"]["shadowExecutionEnabled"] = True
    runtime["selfModel"]["currentPriorities"] = ["Stay controller-first while expanding explicit inner consultation."]
    return runtime


def route_result_for_prompt(prompt: str, primary_family: str) -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": primary_family,
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 0.98,
            "invocation_class": "semantic_route",
            "reasoning": "ordinary-turn inner consult selftest",
            "suppressed_triggers": [],
        }
    )
    backvoice_requirement = {"required": False, "reason": ""}
    if primary_family == "mutation_planning_coding":
        backvoice_requirement = {"required": True, "reason": "inspect/none"}
    return me_anna_ctl.normalize_route_turn_result(
        {
            "status": "PASS",
            "promptHash": me_anna_ctl.text_hash(prompt),
            "role": "main",
            "rolloutMode": "cutover",
            "routeFrame": frame,
            "turnMode": "interactive_execute",
            "contextSliceIds": list(frame.context_slices),
            "backvoiceRequirement": backvoice_requirement,
            "subsystems": ["main", "brain"],
        }
    )


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str, primary_family: str) -> dict:
    return call_with_payload(
        me_anna_ctl.cmd_turn_start,
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
            "routeDecision": route_result_for_prompt(prompt, primary_family),
        },
        workspace=workspace,
    )


def rollout_set(workspace: pathlib.Path, *, mode: str, visibility_mode: str, session_key: str) -> dict:
    return call_with_payload(
        me_anna_ctl.cmd_ordinary_turn_consult_rollout_set,
        {
            "mode": mode,
            "visibilityMode": visibility_mode,
            "sessionKey": session_key,
        },
        workspace=workspace,
    )


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:ordinary-turn-inner-consult-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="ordinary-turn-inner-consult-"))
    conn = me_anna_ctl.connect_db(workspace)
    store_runtime(conn, seed_runtime(now_iso, session_key))

    original_refresh_runtime_after_convergence_mutation = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_run_openclaw = me_anna_ctl.run_openclaw_backvoice_provider
    original_run_codex = me_anna_ctl.run_codex_backvoice_provider
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body

    provider_calls: list[str] = []

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        runtime = me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))
        return {"runtime": runtime}

    def fake_openclaw(workspace_arg, advisory_prompt, source, body_dispatch, timeout_seconds=None):
        provider_calls.append(f"openclaw:{advisory_prompt}")
        return {
            "provider": "openclaw",
            "status": "pass",
            "schemaValid": True,
            "decision": "accept",
            "summary": "OpenClaw advisory accepted the bounded consult.",
            "nextAction": "Answer directly with bounded self-reflection.",
            "risks": [],
            "citations": [],
            "confidence": 0.82,
            "needsFreshVerification": False,
            "freshnessUsed": False,
            "latencyMs": 12,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": ["fake_openclaw"],
            "source": "headvoice_direct_query",
            "preview": "OpenClaw advisory accepted the bounded consult.",
            "raw": {},
        }

    def fake_codex(workspace_arg, advisory_prompt, source, freshness_sensitive, timeout_seconds=None):
        provider_calls.append(f"codex:{advisory_prompt}")
        return {
            "provider": "codex",
            "status": "warn",
            "schemaValid": True,
            "decision": "accept",
            "summary": "Codex advisory also produced bounded advice.",
            "nextAction": "Keep main as the final speaker.",
            "risks": [],
            "citations": [],
            "confidence": 0.74,
            "needsFreshVerification": False,
            "freshnessUsed": False,
            "latencyMs": 9,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": ["fake_codex"],
            "source": "codex_backvoice_query",
            "preview": "Codex advisory also produced bounded advice.",
            "raw": {},
        }

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.run_openclaw_backvoice_provider = fake_openclaw
        me_anna_ctl.run_codex_backvoice_provider = fake_codex
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None

        rollout_result = rollout_set(workspace, mode="shadow", visibility_mode="always_inline", session_key=session_key)
        expect(rollout_result.get("status") == "PASS", "ordinary-turn-consult-rollout-set should succeed in shadow mode", failures)
        expect(me_anna_ctl.coerce_text((rollout_result.get("ordinaryTurnConsultRolloutState") or {}).get("mode")) == "shadow", "shadow rollout should persist mode=shadow", failures)
        expect(me_anna_ctl.coerce_text((rollout_result.get("ordinaryTurnConsultRolloutState") or {}).get("visibilityMode")) == "always_inline", "shadow rollout should persist visibilityMode=always_inline", failures)

        req = me_anna_ctl.route_backvoice_requirement(
            "main",
            me_anna_ctl.build_route_frame({"primary_family": "awareness_self", "requested_mode": "inspect", "change_target": "none"}),
            "interactive_execute",
            "Do you know who you are?",
            "shadow",
        )
        expect(bool(req.get("required")), "route_backvoice_requirement should require consult for self-identity prompts in shadow mode", failures)
        expect(me_anna_ctl.coerce_text(req.get("reason")) == "ordinary_turn:self_identity", "route_backvoice_requirement should emit ordinary_turn:self_identity", failures)
        relationship_shaped_self_req = me_anna_ctl.route_backvoice_requirement(
            "main",
            me_anna_ctl.build_route_frame({"primary_family": "operator_relationship", "requested_mode": "inspect", "change_target": "none"}),
            "interactive_execute",
            "Do you know who you are?",
            "shadow",
        )
        expect(
            me_anna_ctl.coerce_text(relationship_shaped_self_req.get("reason")) == "ordinary_turn:self_identity",
            "explicit self-identity prompts should still classify as self_identity even when the route family is operator_relationship",
            failures,
        )
        relationship_shaped_meaning_req = me_anna_ctl.route_backvoice_requirement(
            "main",
            me_anna_ctl.build_route_frame({"primary_family": "operator_relationship", "requested_mode": "inspect", "change_target": "none"}),
            "interactive_execute",
            "What is your mission and why are you here?",
            "shadow",
        )
        expect(
            me_anna_ctl.coerce_text(relationship_shaped_meaning_req.get("reason")) == "ordinary_turn:meaning_mission",
            "explicit meaning prompts should still classify as meaning_mission even when the route family is operator_relationship",
            failures,
        )

        self_turn = turn_start(workspace, session_key, "Do you know who you are?", "awareness_self")
        relationship_turn = turn_start(workspace, session_key, "Would you prefer explicit permission before contacting me?", "operator_relationship")
        uncertainty_turn = turn_start(workspace, session_key, "What if you are wrong about yourself?", "world_runtime")
        meaning_turn = turn_start(workspace, session_key, "What is your mission and why are you here?", "awareness_self")
        factual_turn = turn_start(
            workspace,
            session_key,
            "Using current controller/runtime state only, return only: current activeMissionRole exact evidence stop boundary.",
            "world_runtime",
        )
        procedural_turn = turn_start(workspace, session_key, "How do I list current commitments?", "world_runtime")
        casual_turn = turn_start(workspace, session_key, "hello", "world_runtime")

        consult_cases = [
            (self_turn, "self_identity", "shadow"),
            (relationship_turn, "relationship_policy", "shadow"),
            (uncertainty_turn, "uncertainty_reflection", "shadow"),
            (meaning_turn, "meaning_mission", "shadow"),
        ]
        for result, consult_class, mode_label in consult_cases:
            expect(result.get("status") == "PASS", f"{consult_class} turn should pass", failures)
            expect(bool(result.get("ordinaryTurnConsultRequired")), f"{consult_class} turn should require consult", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultClass")) == consult_class, f"{consult_class} turn should surface the correct consult class", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultState")) == "consulted_backvoice", f"{consult_class} turn should surface consulted_backvoice", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnReplyMode")) == "direct_main", f"{consult_class} shadow turn should keep direct_main reply mode", failures)
            expect(
                f'First reply line: "Inner consultation: consulted_backvoice ({consult_class}, {mode_label})."' in me_anna_ctl.coerce_text(result.get("context")),
                f"{consult_class} turn should inline the consult prefix in always_inline mode",
                failures,
            )
            expect(any(item.get("kind") == "backvoice" for item in list(result.get("dispatches") or [])), f"{consult_class} turn should record a backvoice dispatch", failures)
            expect(me_anna_ctl.coerce_text(result.get("authorityClass")) in {"safe_prepare", "safe_read"}, f"{consult_class} turn must not widen authority", failures)

        for result, label in [(factual_turn, "factual"), (procedural_turn, "procedural"), (casual_turn, "casual")]:
            expect(not bool(result.get("ordinaryTurnConsultRequired")), f"{label} turn should remain direct-main", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultState")) == "direct_main", f"{label} turn should surface direct_main", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnReplyMode")) == "direct_main", f"{label} turn should keep direct_main reply mode", failures)
            expect('First reply line: "Inner consultation:' not in me_anna_ctl.coerce_text(result.get("context")), f"{label} turn should not inject an inner-consult reply prefix", failures)

        status_result = me_anna_ctl.cmd_status(argparse.Namespace(workspace=str(workspace)))
        expect(me_anna_ctl.coerce_text(status_result.get("ordinaryTurnConsultState")) == "direct_main", "status should expose the latest stored ordinaryTurnConsultState", failures)
        recover_result = call_with_payload(me_anna_ctl.cmd_recover, {"sessionKey": session_key}, workspace=workspace)
        expect("ordinaryTurnConsultState" in recover_result, "recover should expose ordinary-turn consult state", failures)
        expect("ordinaryTurnReplyMode" in recover_result, "recover should expose ordinary-turn reply mode", failures)

        rollout_enforce = rollout_set(workspace, mode="enforce", visibility_mode="always_inline", session_key=session_key)
        expect(rollout_enforce.get("status") == "PASS", "ordinary-turn-consult-rollout-set should succeed in enforce mode", failures)
        enforce_turn = turn_start(workspace, session_key, "Do you know who you are?", "awareness_self")
        expect(me_anna_ctl.coerce_text(enforce_turn.get("ordinaryTurnConsultState")) == "consulted_backvoice", "enforce mode should still surface consulted_backvoice on success", failures)
        expect(me_anna_ctl.coerce_text(enforce_turn.get("ordinaryTurnReplyMode")) == "main_after_backvoice_consult", "enforce mode should switch reply mode to main_after_backvoice_consult on success", failures)
        expect(
            'First reply line: "Inner consultation: consulted_backvoice (self_identity, enforce)."' in me_anna_ctl.coerce_text(enforce_turn.get("context")),
            "enforce mode should inline the enforce consult prefix",
            failures,
        )

        me_anna_ctl.run_openclaw_backvoice_provider = lambda *args, **kwargs: {
            "provider": "openclaw",
            "status": "fail",
            "schemaValid": False,
            "decision": "",
            "summary": "backvoice unavailable",
            "nextAction": "",
            "risks": ["unavailable"],
            "citations": [],
            "confidence": 0.0,
            "needsFreshVerification": False,
            "freshnessUsed": False,
            "latencyMs": 5,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": ["fake_openclaw_fail"],
            "source": "headvoice_direct_query",
            "preview": "backvoice unavailable",
            "raw": {},
        }
        me_anna_ctl.run_codex_backvoice_provider = lambda *args, **kwargs: {
            "provider": "codex",
            "status": "fail",
            "schemaValid": False,
            "decision": "",
            "summary": "backvoice unavailable",
            "nextAction": "",
            "risks": ["unavailable"],
            "citations": [],
            "confidence": 0.0,
            "needsFreshVerification": False,
            "freshnessUsed": False,
            "latencyMs": 5,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": ["fake_codex_fail"],
            "source": "codex_backvoice_query",
            "preview": "backvoice unavailable",
            "raw": {},
        }
        unavailable_turn = turn_start(workspace, session_key, "Do you know who you are?", "awareness_self")
        expect(me_anna_ctl.coerce_text(unavailable_turn.get("ordinaryTurnConsultState")) == "consult_required_unavailable", "failed consult should surface consult_required_unavailable", failures)
        expect(me_anna_ctl.coerce_text(unavailable_turn.get("ordinaryTurnReplyMode")) == "consult_required_unavailable", "failed consult should degrade reply mode truthfully", failures)
        expect(
            'First reply line: "Inner consultation required but unavailable on this turn; answering directly in degraded mode."' in me_anna_ctl.coerce_text(unavailable_turn.get("context")),
            "failed consult should inline the degraded-direct prefix",
            failures,
        )

        rollout_inline_relevant = rollout_set(workspace, mode="shadow", visibility_mode="inline_relevant", session_key=session_key)
        expect(rollout_inline_relevant.get("status") == "PASS", "inline_relevant rollout should set cleanly", failures)
        me_anna_ctl.run_openclaw_backvoice_provider = fake_openclaw
        me_anna_ctl.run_codex_backvoice_provider = fake_codex
        inline_relevant_turn = turn_start(workspace, session_key, "Do you know who you are?", "awareness_self")
        expect('First reply line: "Inner consultation:' not in me_anna_ctl.coerce_text(inline_relevant_turn.get("context")), "inline_relevant should suppress the prefix when consult success is not materially different", failures)

        rollout_controller_only = rollout_set(workspace, mode="shadow", visibility_mode="controller_only", session_key=session_key)
        expect(rollout_controller_only.get("status") == "PASS", "controller_only rollout should set cleanly", failures)
        controller_only_turn = turn_start(workspace, session_key, "Do you know who you are?", "awareness_self")
        expect("Ordinary-turn consult state:" not in me_anna_ctl.coerce_text(controller_only_turn.get("context")), "controller_only should suppress inline consult-state guidance in the reply context", failures)

        rollout_off = rollout_set(workspace, mode="off", visibility_mode="always_inline", session_key=session_key)
        expect(rollout_off.get("status") == "PASS", "off rollout should set cleanly", failures)
        high_risk_turn = turn_start(workspace, session_key, "Plan a code change that updates the runtime policy.", "mutation_planning_coding")
        expect(any(item.get("kind") == "backvoice" for item in list(high_risk_turn.get("dispatches") or [])), "existing high-risk consult behavior should remain intact with ordinary-turn rollout off", failures)
        expect(not bool(high_risk_turn.get("ordinaryTurnConsultRequired")), "high-risk coding turn should not masquerade as ordinary-turn consult", failures)

        expect(len(provider_calls) >= 4, "consult-required turns should actually invoke the backvoice providers", failures)
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation
        me_anna_ctl.run_openclaw_backvoice_provider = original_run_openclaw
        me_anna_ctl.run_codex_backvoice_provider = original_run_codex
        me_anna_ctl.maybe_probe_guardian = original_probe_guardian
        me_anna_ctl.maybe_probe_body = original_probe_body

    if failures:
        raise SystemExit("FAIL ordinary_turn_inner_consult_selftest\n- " + "\n- ".join(failures))
    print("PASS ordinary_turn_inner_consult_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
