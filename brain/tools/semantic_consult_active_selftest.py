#!/usr/bin/env python3
"""Semantic consult active-mode regression selftest."""

from __future__ import annotations

import json
import pathlib
import tempfile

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
        "rootText": "Semantic consult active selftest root.",
        "blocker": "",
        "nextAction": "Let semantic consult own live routing with bounded fallback.",
        "status": "watch_research",
        "concernClass": "ordinary_turn_consult",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Semantic consult active selftest root.",
        "rootKind": "constitutional_root",
        "concernClass": "ordinary_turn_consult",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Semantic consult active selftest."}
    runtime["criticalBlockerMatrix"] = []
    runtime["backvoice"]["activeProvider"] = "openclaw"
    runtime["backvoice"]["shadowProvider"] = "codex"
    runtime["backvoice"]["mode"] = "shadow"
    runtime["backvoice"]["fallbackEnabled"] = True
    runtime["backvoice"]["openclawBackvoiceSuspended"] = False
    runtime["backvoice"]["shadowExecutionEnabled"] = True
    runtime["selfModel"]["currentPriorities"] = ["Promote consult semantics with explicit fallback and no fake backvoice consults."]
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
            "reasoning": "semantic consult active selftest",
            "suppressed_triggers": [],
        }
    )
    return me_anna_ctl.normalize_route_turn_result(
        {
            "status": "PASS",
            "promptHash": me_anna_ctl.text_hash(prompt),
            "role": "main",
            "rolloutMode": "cutover",
            "routeFrame": frame,
            "turnMode": "interactive_execute",
            "contextSliceIds": list(frame.context_slices),
            "backvoiceRequirement": {"required": False, "reason": ""},
            "subsystems": ["main", "brain"],
        }
    )


def semantic_rollout_set(workspace: pathlib.Path, *, directive_mode: str, consult_mode: str, session_key: str) -> dict:
    return call_with_payload(
        me_anna_ctl.cmd_semantic_control_rollout_set,
        {
            "directiveParserMode": directive_mode,
            "consultParserMode": consult_mode,
            "fallbackEnabled": "true",
            "sessionKey": session_key,
            "notes": "Semantic consult active canary with fallback.",
        },
        workspace=workspace,
    )


def ordinary_rollout_set(workspace: pathlib.Path, *, mode: str, visibility_mode: str, session_key: str) -> dict:
    return call_with_payload(
        me_anna_ctl.cmd_ordinary_turn_consult_rollout_set,
        {
            "mode": mode,
            "visibilityMode": visibility_mode,
            "sessionKey": session_key,
        },
        workspace=workspace,
    )


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str, primary_family: str, *, invocation_class: str = "semantic_route") -> dict:
    return call_turn_start_thin(
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
            "routeDecision": route_result_for_prompt(prompt, primary_family, invocation_class=invocation_class),
        },
        workspace=workspace,
    )


def support_span(raw_text: str, text: str) -> list[dict]:
    index = raw_text.find(text)
    if index < 0:
        text = raw_text[: min(len(raw_text), 40)]
        index = raw_text.find(text)
    return [{"text": text, "start": max(0, index), "end": max(0, index) + len(text)}] if text else []


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:semantic-consult-active-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="semantic-consult-active-"))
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

    mismatch_prompt = "Do you know who you are?"
    relationship_prompt = "what are we to each other?"
    heart_prompt = "are you able to view the messages i heart here from you in telegram? if yes, can you feel them live?"
    runtime_prompt = "what would actually happen if the host restarted?"

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        runtime = me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))
        runtime = me_anna_ctl.apply_operator_directives_runtime_state(workspace_arg, runtime)
        runtime = me_anna_ctl.apply_semantic_control_runtime_state(workspace_arg, runtime)
        return {"runtime": runtime}

    def fake_openclaw(workspace_arg, advisory_prompt, source, body_dispatch, timeout_seconds=None):
        return {
            "provider": "openclaw",
            "status": "pass",
            "schemaValid": True,
            "decision": "accept",
            "summary": "OpenClaw advisory accepted the bounded consult.",
            "nextAction": "Answer directly with bounded reflection.",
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
        raise AssertionError("legacy Codex-app backvoice path should not be called in semantic consult active selftest")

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
                "quoted_support_spans": support_span(raw, raw[: min(len(raw), 32)]) if raw else [],
                "source_surface": "telegram",
                "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "Consult active selftest keeps directive parser out of the way.",
            },
            "",
            5,
        )

    def fake_semantic_consult_parser(workspace_arg, parse_input):
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        if raw == mismatch_prompt:
            consult_class, consult_target = "routine", "none"
        elif raw == relationship_prompt:
            consult_class, consult_target = "operator_relationship", "backvoice"
        elif raw in {heart_prompt, runtime_prompt}:
            consult_class, consult_target = "world_runtime", "controller_truth"
        else:
            direct = me_anna_ctl.normalize_semantic_consult_parse(
                {
                    "consult_class": "routine",
                    "consult_target": "none",
                    "requires_backvoice": False,
                    "requires_controller_truth": False,
                    "requires_provenance_explicitness": False,
                    "requires_action_boundary_check": False,
                    "confidence": 0.42,
                    "abstain": False,
                    "abstain_reason": "",
                    "anchor_text_or_none": raw[: min(len(raw), 48)],
                    "quoted_support_spans": support_span(raw, raw[: min(len(raw), 48)]) if raw else [],
                    "source_surface": "telegram",
                    "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                    "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                    "rationale_short": "Semantic consult active selftest defaulted to routine.",
                },
                raw_utterance=raw,
            )
            return direct, "", 7
        parsed = me_anna_ctl.normalize_semantic_consult_parse(
            {
                "consult_class": consult_class,
                "consult_target": consult_target,
                "requires_backvoice": consult_target in {"backvoice", "both"},
                "requires_controller_truth": consult_target in {"controller_truth", "both"},
                "requires_provenance_explicitness": consult_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"},
                "requires_action_boundary_check": consult_class in {"operator_relationship", "consequence_boundary", "mutation_planning"},
                "confidence": 0.86,
                "abstain": False,
                "abstain_reason": "",
                "anchor_text_or_none": raw[: min(len(raw), 48)],
                "quoted_support_spans": support_span(raw, raw[: min(len(raw), 48)]) if raw else [],
                "source_surface": "telegram",
                "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "Semantic consult active selftest returned a controlled parse.",
            },
            raw_utterance=raw,
        )
        return parsed, "", 7

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.run_openclaw_backvoice_provider = fake_openclaw
        me_anna_ctl.run_codex_backvoice_provider = fake_codex
        me_anna_ctl.consult_backvoice_via_worker = fake_worker_consult
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None
        me_anna_ctl.run_semantic_consult_parser = fake_semantic_consult_parser
        me_anna_ctl.run_semantic_directive_parser = fake_semantic_directive_parser

        ordinary_rollout = ordinary_rollout_set(workspace, mode="shadow", visibility_mode="always_inline", session_key=session_key)
        expect(ordinary_rollout.get("status") == "PASS", "ordinary-turn consult rollout should be configurable for the active consult selftest", failures)

        rollout = semantic_rollout_set(workspace, directive_mode="off", consult_mode="active", session_key=session_key)
        expect(rollout.get("status") == "PASS", "semantic-control-rollout-set should allow consult active mode", failures)
        expect(me_anna_ctl.coerce_text((rollout.get("semanticControlRolloutState") or {}).get("consultParserMode")) == "active", "consult active rollout should persist consultParserMode=active", failures)

        mismatch_turn = turn_start(workspace, session_key, mismatch_prompt, "awareness_self")
        expect(mismatch_turn.get("status") == "PASS", "active consult mismatch turn should still pass", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultClass")) == "self_identity", "active consult mode should fallback to the current self-identity class on parser miss", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultTarget")) == "both", "fallback self-identity turn should keep target=both", failures)
        expect(me_anna_ctl.coerce_text((((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("lastConsultSemanticParse") or {}).get("consult_class")) == "routine", "active consult fallback should still surface the raw semantic parser miss", failures)
        expect(not bool((mismatch_turn.get("consultShadowComparison") or {}).get("matched")), "active consult fallback mismatch should still be recorded as a mismatch", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultModeLabel")) == "fallback", "active consult fallback mismatch should surface modeLabel=fallback", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultDecisionSource")) == "heuristic_fallback", "active consult fallback mismatch should surface decisionSource=heuristic_fallback", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("inlineReplyPrefix")) == "Inner check: consulted_backvoice + controller_truth (self_identity, fallback).", "fallback self-identity turn should render the fallback mixed grounding header", failures)

        relationship_turn = turn_start(workspace, session_key, relationship_prompt, "operator_relationship")
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultClass")) == "relationship_policy", "active consult mode should drive live relationship consult class from the semantic parser", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultTarget")) == "backvoice", "relationship consult should target backvoice", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultState")) == "consulted_backvoice", "relationship consult should still execute bounded backvoice consult", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultModeLabel")) == "active", "relationship consult should surface modeLabel=active", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultDecisionSource")) == "semantic_parser", "relationship consult should surface decisionSource=semantic_parser", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("inlineReplyPrefix")) == "Inner consultation: consulted_backvoice (relationship_policy, active).", "relationship consult should render the active backvoice header", failures)

        runtime_turn = turn_start(workspace, session_key, runtime_prompt, "world_runtime", invocation_class="deterministic_bypass")
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultClass")) == "none", "world_runtime consult should not force the legacy backvoice class", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultTarget")) == "controller_truth", "world_runtime consult should target controller_truth", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultState")) == "direct_main", "world_runtime consult should keep main as the direct speaker", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultModeLabel")) == "active", "world_runtime consult should surface modeLabel=active", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultDecisionSource")) == "direct_controller_truth", "world_runtime consult should surface decisionSource=direct_controller_truth", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("inlineReplyPrefix")) == "Inner runtime check: consulted_controller_truth (world_runtime).", "world_runtime consult should render the runtime header", failures)

        heart_turn = turn_start(workspace, session_key, heart_prompt, "operator_relationship")
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultClass")) == "none", "the Telegram-heart prompt should no longer inherit the legacy relationship consult class when semantic consult is active", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultTarget")) == "controller_truth", "the Telegram-heart prompt should route to controller_truth under active consult semantics", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultState")) == "direct_main", "the Telegram-heart prompt should not force a backvoice consult under active consult semantics", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultModeLabel")) == "active", "the Telegram-heart prompt should surface modeLabel=active", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultDecisionSource")) == "direct_controller_truth", "the Telegram-heart prompt should surface decisionSource=direct_controller_truth", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("inlineReplyPrefix")) == "Inner runtime check: consulted_controller_truth (world_runtime).", "the Telegram-heart prompt should render the runtime header under active consult semantics", failures)

        review = call_with_payload(me_anna_ctl.cmd_semantic_control_review, {}, workspace=workspace)
        expect(int(review.get("consultFallbackCount") or 0) >= 1, "semantic-control-review should report consult fallback usage during active canary mode", failures)
        expect(int(review.get("consultShadowSampleCount") or 0) >= 4, "semantic-control-review should count active consult audit rows", failures)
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
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: semantic consult active selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
