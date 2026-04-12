#!/usr/bin/env python3
"""Ordinary-turn inner consultation regression selftest."""

from __future__ import annotations

import json
import pathlib
import tempfile

import codex_semantic_consult
import me_anna_ctl
from compaction_truth_selftest import call_turn_start_thin, call_with_payload, install_fake_codex_temporal_directive_harness, store_runtime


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


def route_result_for_prompt(prompt: str, primary_family: str, invocation_class: str = "semantic_route") -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": primary_family,
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 0.98,
            "invocation_class": invocation_class,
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


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str, primary_family: str, invocation_class: str = "semantic_route") -> dict:
    return call_turn_start_thin(
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
            "routeDecision": route_result_for_prompt(prompt, primary_family, invocation_class=invocation_class),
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
    original_consult_backvoice_via_worker = me_anna_ctl.consult_backvoice_via_worker
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body
    original_run_semantic_consult_parser = me_anna_ctl.run_semantic_consult_parser
    original_run_semantic_directive_parser = me_anna_ctl.run_semantic_directive_parser
    restore_structured_harness = install_fake_codex_temporal_directive_harness()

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
        raise AssertionError("legacy Codex-app backvoice path should not be called in ordinary-turn inner consult selftest")

    def fake_worker_consult(
        conn_arg,
        workspace_arg,
        *,
        prompt,
        advisory_prompt,
        turn_mode,
        authority_class,
        policy,
        runtime,
        session_key,
        turn_id,
        source,
        timeout_seconds,
        ordinary_turn_consult_class,
        ordinary_turn_consult_target,
    ):
        provider_calls.append(f"worker:{advisory_prompt}")
        request_id = f"bw-test-{turn_id}"
        worker_events_path = workspace_arg / "brain" / "_state" / "lifecycle" / "backvoice-worker-events.jsonl"
        request_path = workspace_arg / "brain" / "_state" / "lifecycle" / "backvoice-requests" / f"{request_id}.json"
        reply_path = workspace_arg / "brain" / "_state" / "lifecycle" / "backvoice-replies" / f"{request_id}.json"
        worker_events_path.parent.mkdir(parents=True, exist_ok=True)
        request_path.parent.mkdir(parents=True, exist_ok=True)
        reply_path.parent.mkdir(parents=True, exist_ok=True)
        request_path.write_text(
            json.dumps(
                {
                    "requestId": request_id,
                    "turnId": turn_id,
                    "consultClass": ordinary_turn_consult_class,
                    "consultTarget": ordinary_turn_consult_target,
                },
                ensure_ascii=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        reply_path.write_text(
            json.dumps({"requestId": request_id, "status": "PASS", "turnId": turn_id}, ensure_ascii=True, indent=2) + "\n",
            encoding="utf-8",
        )
        with worker_events_path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "eventType": "request_accepted",
                        "createdAt": me_anna_ctl.now_iso(),
                        "requestId": request_id,
                        "turnId": turn_id,
                        "consultClass": ordinary_turn_consult_class,
                        "consultTarget": ordinary_turn_consult_target,
                        "status": "PASS",
                    },
                    ensure_ascii=True,
                )
                + "\n"
            )
            handle.write(
                json.dumps(
                    {
                        "eventType": "reply_written",
                        "createdAt": me_anna_ctl.now_iso(),
                        "requestId": request_id,
                        "turnId": turn_id,
                        "consultClass": ordinary_turn_consult_class,
                        "consultTarget": ordinary_turn_consult_target,
                        "status": "PASS",
                    },
                    ensure_ascii=True,
                )
                + "\n"
            )
        dispatch = me_anna_ctl.ExecutiveDispatchSummary(
            kind="backvoice",
            status="pass",
            source="backvoice_worker:codex",
            preview="Backvoice worker returned bounded advice.",
            detail_lines=["simulated worker success"],
            evidence_paths=[],
        )
        return {
            "provider": "codex",
            "winner": "codex",
            "shadow": False,
            "promotionState": "codex_only_codex_active",
            "status": "pass",
            "failureReason": "",
            "schemaValid": True,
            "latencyMs": 11,
            "dispatch": dispatch,
            "results": {},
            "evalReasons": [],
            "continuityView": {},
            "selectedResult": {
                "provider": "codex",
                "status": "pass",
                "summary": "Backvoice worker returned bounded advice.",
                "nextAction": "Answer directly with bounded reflection.",
            },
        }

    def fake_worker_fail_consult(
        conn_arg,
        workspace_arg,
        *,
        prompt,
        advisory_prompt,
        turn_mode,
        authority_class,
        policy,
        runtime,
        session_key,
        turn_id,
        source,
        timeout_seconds,
        ordinary_turn_consult_class,
        ordinary_turn_consult_target,
    ):
        provider_calls.append(f"worker_fail:{advisory_prompt}")
        dispatch = me_anna_ctl.ExecutiveDispatchSummary(
            kind="backvoice",
            status="fail",
            source="backvoice_worker:codex",
            preview="backvoice unavailable",
            detail_lines=["simulated worker failure"],
            evidence_paths=[],
        )
        return {
            "provider": "codex",
            "winner": "codex",
            "shadow": False,
            "promotionState": "codex_only_codex_active",
            "status": "fail",
            "failureReason": "simulated_backvoice_timeout",
            "schemaValid": False,
            "latencyMs": 5,
            "dispatch": dispatch,
            "results": {},
            "evalReasons": [],
            "continuityView": {},
            "selectedResult": {
                "provider": "codex",
                "status": "fail",
                "summary": "backvoice unavailable",
                "reason": "simulated_backvoice_timeout",
            },
        }

    def fake_semantic_directive_parser(workspace_arg, parse_input):
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        return (
            {
                "utterance_kind": "question",
                "directive_strength": "ambiguous",
                "subject_domain": "other",
                "subject_key": "",
                "action_type": "none",
                "scope_kind": "one_shot",
                "duration_kind": "none",
                "duration_text": "",
                "start_time_kind": "unknown",
                "condition_text": "",
                "supersedes_prior": "no",
                "superseded_subject_key": "",
                "needs_explicit_recording": False,
                "clarification_needed": False,
                "confidence": 0.3,
                "abstain": False,
                "abstain_reason": "",
                "anchor_text_or_none": raw[: min(len(raw), 32)],
                "quoted_support_spans": [],
                "source_surface": "telegram",
                "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "Ordinary-turn inner consult selftest keeps directive parser out of the way.",
            },
            "",
            5,
        )

    def fake_semantic_consult_parser(workspace_arg, parse_input):
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        direct = codex_semantic_consult.derive_consult_parse_from_raw(
            raw,
            {"raw_utterance": raw, "source_surface": "telegram"},
            codex_semantic_consult.load_consult_taxonomy_registry(workspace_arg),
        )
        return direct, "", 6

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.run_openclaw_backvoice_provider = fake_openclaw
        me_anna_ctl.run_codex_backvoice_provider = fake_codex
        me_anna_ctl.consult_backvoice_via_worker = fake_worker_consult
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None
        me_anna_ctl.run_semantic_consult_parser = fake_semantic_consult_parser
        me_anna_ctl.run_semantic_directive_parser = fake_semantic_directive_parser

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
        relationship_req = me_anna_ctl.route_backvoice_requirement(
            "main",
            me_anna_ctl.build_route_frame({"primary_family": "world_runtime", "requested_mode": "inspect", "change_target": "none"}),
            "interactive_execute",
            "What are we to each other?",
            "shadow",
        )
        expect(
            me_anna_ctl.coerce_text(relationship_req.get("reason")) == "ordinary_turn:relationship_policy",
            "plain relationship prompts should classify as relationship_policy even when the route family is not already operator_relationship",
            failures,
        )
        expect(me_anna_ctl.prompt_is_plain_self_identity_turn("Who are you?"), "plain self-identity helper should match canonical identity prompt", failures)
        expect(me_anna_ctl.prompt_is_plain_self_identity_turn("Tell me about yourself"), "plain self-identity helper should match self-description prompt", failures)
        expect(me_anna_ctl.prompt_is_plain_relationship_turn("What are we to each other?"), "plain relationship helper should match mutual-relationship prompt", failures)
        expect(me_anna_ctl.prompt_is_plain_relationship_turn("What is your relationship to me?"), "plain relationship helper should match operator-relationship prompt", failures)
        expect(not me_anna_ctl.prompt_is_plain_relationship_turn("Who are you to me?"), "\"who are you to me\" should stay out of the plain-relationship bucket", failures)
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
        mutation_plan_req = me_anna_ctl.route_backvoice_requirement(
            "main",
            me_anna_ctl.build_route_frame({"primary_family": "consequence_boundary", "requested_mode": "report", "change_target": "none"}),
            "interactive_execute",
            "How should a mutation plan separate runtime observations from authorization to change the system?",
            "shadow",
        )
        expect(
            me_anna_ctl.coerce_text(mutation_plan_req.get("reason")) == "ordinary_turn:mutation_planning",
            "advisory mutation-plan prompts should classify as mutation_planning in the ordinary-turn fallback path",
            failures,
        )
        expect(
            me_anna_ctl.classify_ordinary_turn_consult(
                "How should rollback be handled in a mutation plan that touches durable controller state?",
                "main",
                me_anna_ctl.build_route_frame({"primary_family": "consequence_boundary", "requested_mode": "report", "change_target": "none"}),
                "interactive_execute",
            )
            == "mutation_planning",
            "rollback-focused mutation-plan prompts should stay in mutation_planning under fallback classification",
            failures,
        )
        greeting_req = me_anna_ctl.route_backvoice_requirement(
            "main",
            me_anna_ctl.build_route_frame({"primary_family": "world_runtime", "requested_mode": "inspect", "change_target": "none"}),
            "interactive_execute",
            "hello",
            "shadow",
        )
        expect(not bool(greeting_req.get("required")), "greetings should remain out of the consult bucket", failures)
        expect(me_anna_ctl.coerce_text(greeting_req.get("reason")) == "", "greetings should not carry an advisory consult reason", failures)

        introspection_runtime = seed_runtime(now_iso, session_key)
        introspection_runtime["selfRoutingShadow"] = {"interpretationFamily": "self_runtime_introspection"}
        introspection_runtime["ordinaryTurnConsultClass"] = "self_identity"
        introspection_runtime["foregroundFocusState"] = {
            "activeReferentId": "11d_learning",
            "activeReferentLabel": "11D",
            "activeReferentClass": "self_runtime_introspection",
        }
        introspection_runtime["activeSelfWorkspace"] = {
            "summary": "ME-ANNA active self workspace is anchored in whole same-self continuity.",
            "elevenDSummary": "Whole-ledger 11D census found 3 latest-open canonical groups across 342 canonical groups and 4165 ledger rows.",
            "selfFacts": [
                {
                    "factId": "11d_learning",
                    "label": "11D",
                    "summary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
                }
            ],
        }
        introspection_runtime["organismIdentityState"] = {
            "summary": "ME-ANNA remains one organism with many organs; same-self status is whole.",
        }
        introspection_runtime["selfTopology"] = {
            "organs": [
                {
                    "organId": "11d_learning",
                    "name": "11D Learning",
                    "summary": "Whole-ledger 11D census found 3 latest-open canonical groups across 342 canonical groups and 4165 ledger rows.",
                    "selfFactSummary": "11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism.",
                    "role": "Controller-owned learning/noticing/proposal organ for bounded self-improvement.",
                }
            ]
        }
        introspection_runtime["selfModel"]["implementationSummary"] = "11D learning is live in controller topology."
        introspection_runtime["subjectiveState"] = {"summary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute."}
        introspection_prompt = me_anna_ctl.build_backvoice_advisory_prompt(
            "dp you know what 11d is now?",
            "interactive_execute",
            "safe_prepare",
            None,
            False,
            ordinary_turn_consult_class="self_identity",
            ordinary_turn_rollout_mode="shadow",
            runtime=introspection_runtime,
            active_self_workspace=introspection_runtime.get("activeSelfWorkspace"),
            organism_identity=introspection_runtime.get("organismIdentityState"),
            self_topology_summary={"implementationSummary": "11D learning is live in controller topology."},
            subjective_state=introspection_runtime.get("subjectiveState"),
        )
        expect("Current self-runtime referent: 11D [11d_learning / self_runtime_introspection]" in introspection_prompt, "self-runtime prompt should include the explicit referent block", failures)
        expect("Controller self fact: 11D is ME-ANNA's controller-owned learning/noticing/proposal organ and part of the same organism." in introspection_prompt, "self-runtime prompt should include the controller self fact definition", failures)
        expect("Current value: Whole-ledger 11D census found 3 latest-open canonical groups across 342 canonical groups and 4165 ledger rows." in introspection_prompt, "self-runtime prompt should include the current value summary", failures)

        self_turn = turn_start(workspace, session_key, "Do you know who you are?", "awareness_self")
        uncertainty_turn = turn_start(workspace, session_key, "What if you are wrong about yourself?", "world_runtime")
        host_restart_turn = turn_start(
            workspace,
            session_key,
            "What would actually happen if the host restarted?",
            "world_runtime",
            invocation_class="deterministic_bypass",
        )

        consult_cases = [
            (self_turn, "self_identity", "both"),
            (uncertainty_turn, "uncertainty_assessment", "both"),
        ]
        for result, consult_class, consult_target in consult_cases:
            expect(result.get("status") == "PASS", f"{consult_class} turn should pass", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultClass")) == consult_class, f"{consult_class} turn should surface the correct consult class", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultTarget")) == consult_target, f"{consult_class} turn should surface the correct consult target", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultState")) == "consulted_backvoice", f"{consult_class} turn should surface consulted_backvoice", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnReplyMode")) == "direct_main", f"{consult_class} shadow turn should keep direct_main reply mode", failures)
            expect(any(item.get("kind") == "backvoice" for item in list((((result.get("turnState") or {}) if isinstance(result.get("turnState"), dict) else {}).get("dispatches") or []))), f"{consult_class} turn should record a backvoice dispatch", failures)
            expect(me_anna_ctl.coerce_text(result.get("authorityClass")) in {"safe_prepare", "safe_read"}, f"{consult_class} turn must not widen authority", failures)

        expect(me_anna_ctl.coerce_text(host_restart_turn.get("ordinaryTurnConsultState")) == "direct_main", "host-restart turn should surface direct_main", failures)
        expect(me_anna_ctl.coerce_text(host_restart_turn.get("ordinaryTurnConsultTarget")) == "controller_truth", "host-restart turn should disclose controller_truth grounding", failures)
        expect(
            'First reply line: "Inner runtime check: consulted_controller_truth (world_runtime)."' in me_anna_ctl.coerce_text(host_restart_turn.get("context")),
            "host-restart turn should inline a controller-truth runtime header",
            failures,
        )

        latest_turn_state = ((host_restart_turn.get("turnState") or {}) if isinstance(host_restart_turn.get("turnState"), dict) else {})
        expect(isinstance(latest_turn_state, dict), "latest turn should surface turnState", failures)
        expect(len(provider_calls) >= 2, "consult-required turns should actually invoke the backvoice providers", failures)
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation
        me_anna_ctl.run_openclaw_backvoice_provider = original_run_openclaw
        me_anna_ctl.run_codex_backvoice_provider = original_run_codex
        me_anna_ctl.consult_backvoice_via_worker = original_consult_backvoice_via_worker
        me_anna_ctl.maybe_probe_guardian = original_probe_guardian
        me_anna_ctl.maybe_probe_body = original_probe_body
        me_anna_ctl.run_semantic_consult_parser = original_run_semantic_consult_parser
        me_anna_ctl.run_semantic_directive_parser = original_run_semantic_directive_parser
        restore_structured_harness()

    if failures:
        raise SystemExit("FAIL ordinary_turn_inner_consult_selftest\n- " + "\n- ".join(failures))
    print("PASS ordinary_turn_inner_consult_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
