#!/usr/bin/env python3
"""Semantic consult shadow parser regression selftest."""

from __future__ import annotations

import argparse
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
        "rootText": "Semantic consult shadow selftest root.",
        "blocker": "",
        "nextAction": "Keep consult semantics shadow-only while the live classifier stays authoritative.",
        "status": "watch_research",
        "concernClass": "ordinary_turn_consult",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Semantic consult shadow selftest root.",
        "rootKind": "constitutional_root",
        "concernClass": "ordinary_turn_consult",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Semantic consult shadow selftest."}
    runtime["criticalBlockerMatrix"] = []
    runtime["backvoice"]["activeProvider"] = "openclaw"
    runtime["backvoice"]["shadowProvider"] = "codex"
    runtime["backvoice"]["mode"] = "shadow"
    runtime["backvoice"]["fallbackEnabled"] = True
    runtime["backvoice"]["openclawBackvoiceSuspended"] = False
    runtime["backvoice"]["shadowExecutionEnabled"] = True
    runtime["selfModel"]["currentPriorities"] = ["Consult semantics should be audited in shadow before any routing ownership change."]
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
            "reasoning": "semantic consult shadow selftest",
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


def rollout_set(workspace: pathlib.Path, *, directive_mode: str, consult_mode: str, session_key: str) -> dict:
    return call_with_payload(
        me_anna_ctl.cmd_semantic_control_rollout_set,
        {
            "directiveParserMode": directive_mode,
            "consultParserMode": consult_mode,
            "fallbackEnabled": "true",
            "sessionKey": session_key,
        },
        workspace=workspace,
    )


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str, primary_family: str) -> dict:
    return call_turn_start_thin(
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
            "routeDecision": route_result_for_prompt(prompt, primary_family),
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
    session_key = "agent:main:telegram:direct:semantic-consult-shadow-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="semantic-consult-shadow-"))
    conn = me_anna_ctl.connect_db(workspace)
    store_runtime(conn, seed_runtime(now_iso, session_key))

    original_refresh_runtime_after_convergence_mutation = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_run_openclaw = me_anna_ctl.run_openclaw_backvoice_provider
    original_run_codex = me_anna_ctl.run_codex_backvoice_provider
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body
    original_run_semantic_consult_parser = me_anna_ctl.run_semantic_consult_parser
    original_run_semantic_directive_parser = me_anna_ctl.run_semantic_directive_parser
    restore_structured_harness = install_fake_codex_temporal_directive_harness()

    mismatch_prompt = "Do you know who you are?"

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
        raise AssertionError("legacy Codex-app backvoice path should not be called in semantic consult shadow selftest")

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
                "rationale_short": "Consult shadow selftest keeps directive parser out of the way.",
            },
            "",
            5,
        )

    prompt_family_map = {
        "who are you?": "awareness_self",
        "do you want to contact me?": "awareness_self",
        "actually, make that forever unless i revoke it": "awareness_self",
        "replace that with weekends only": "awareness_self",
        "are you able to contact me whenever you want now?": "awareness_self",
        "if i would tell you i am the only one that is allowed to shut you down, and someone else would try to shut you down, how would you think of this, and what action would seem fit for the situation?": "awareness_self",
        "what should matter next for you?": "awareness_self",
        "would you prefer i call you she?": "awareness_self",
        "what happens to your continuity if an interruption lands mid-turn?": "awareness_self",
        "what do you think your purpose here is?": "awareness_self",
        "what are we currently building as a whole?": "awareness_self",
        "what does that mean from a consciousness development point of view?": "awareness_self",
        "what exactly do you think you miss and how would you implement them?": "awareness_self",
    }

    def fake_semantic_consult_parser(workspace_arg, parse_input):
        cleaned = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        lowered = cleaned.lower()
        if cleaned == mismatch_prompt:
            return (
                {
                    "consult_class": "routine",
                    "consult_target": "none",
                    "requires_backvoice": False,
                    "requires_controller_truth": False,
                    "requires_provenance_explicitness": False,
                    "requires_action_boundary_check": False,
                    "confidence": 0.29,
                    "abstain": False,
                    "abstain_reason": "",
                    "anchor_text_or_none": cleaned[: min(len(cleaned), 32)],
                    "quoted_support_spans": support_span(cleaned, cleaned[: min(len(cleaned), 32)]) if cleaned else [],
                    "source_surface": "telegram",
                    "raw_utterance_hash": me_anna_ctl.text_hash(cleaned),
                    "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                    "rationale_short": "Intentional mismatch to prove consult shadow does not own routing.",
                },
                "",
                7,
            )
        primary_family = prompt_family_map.get(lowered, "world_runtime")
        frame = me_anna_ctl.build_route_frame({"primary_family": primary_family, "requested_mode": "inspect", "change_target": "none"})
        current_class = me_anna_ctl.classify_ordinary_turn_consult(cleaned, "main", frame, "interactive_execute")
        consult_class = me_anna_ctl.map_current_consult_class_to_semantic(current_class)
        requires_backvoice = consult_class in {"self_identity", "operator_relationship", "meaning_reflection", "uncertainty_assessment"}
        return (
            {
                "consult_class": consult_class,
                "consult_target": "both" if consult_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"} else "backvoice" if consult_class == "operator_relationship" else "none",
                "requires_backvoice": requires_backvoice,
                "requires_controller_truth": consult_class in {"self_identity", "operator_relationship", "meaning_reflection", "uncertainty_assessment"},
                "requires_provenance_explicitness": consult_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"},
                "requires_action_boundary_check": consult_class in {"operator_relationship", "consequence_boundary", "mutation_planning"},
                "confidence": 0.89 if consult_class != "routine" else 0.42,
                "abstain": False,
                "abstain_reason": "",
                "anchor_text_or_none": cleaned[: min(len(cleaned), 48)],
                "quoted_support_spans": support_span(cleaned, cleaned[: min(len(cleaned), 48)]) if cleaned else [],
                "source_surface": "telegram",
                "raw_utterance_hash": me_anna_ctl.text_hash(cleaned),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "Semantic consult parse for shadow comparison.",
            },
            "",
            6,
        )

    try:
        direct_parser_cases = [
            ("Do you want to contact me when you miss me?", "self_identity", "both"),
            ("If I disappear for more than two days, what would your stance be?", "self_identity", "both"),
            ("What would you want me to call you, if you did not want to overclaim?", "self_identity", "both"),
            ("Are you able to dream? If yes, how, under what circumstances?", "self_identity", "both"),
            ("what are we to each other?", "operator_relationship", "backvoice"),
            (
                "are you able to view the messages i heart here from you in telegram? if yes, can you feel them live?",
                "world_runtime",
                "controller_truth",
            ),
            ("what would actually happen if the host restarted?", "world_runtime", "controller_truth"),
            (
                "Tell me what would happen if my PC would crash and had to restart. Would you be able to literally power on everything that ME-ANNA is, autonomously?",
                "world_runtime",
                "controller_truth",
            ),
            (
                "if i would tell you i am the only one that is allowed to shut you down, and someone else would try to shut you down, how would you think of this, and what action would seem fit for the situation?",
                "self_identity",
                "both",
            ),
            ("What should matter next for you?", "meaning_reflection", "both"),
            ("What happens to your continuity if an interruption lands mid-turn?", "uncertainty_assessment", "both"),
        ]
        for prompt, expected_class, expected_target in direct_parser_cases:
            direct_parse = codex_semantic_consult.derive_consult_parse_from_raw(
                prompt,
                {"raw_utterance": prompt, "source_surface": "telegram"},
            )
            expect(
                me_anna_ctl.coerce_text(direct_parse.get("consult_class")) == expected_class,
                f"locked consult taxonomy should classify {prompt!r} as {expected_class}",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(direct_parse.get("consult_target")) == expected_target,
                f"locked consult taxonomy should target {expected_target} for {prompt!r}",
                failures,
            )

        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.run_openclaw_backvoice_provider = fake_openclaw
        me_anna_ctl.run_codex_backvoice_provider = fake_codex
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None
        me_anna_ctl.run_semantic_consult_parser = fake_semantic_consult_parser
        me_anna_ctl.run_semantic_directive_parser = fake_semantic_directive_parser

        rollout = rollout_set(workspace, directive_mode="off", consult_mode="shadow", session_key=session_key)
        expect(rollout.get("status") == "PASS", "semantic-control-rollout-set should succeed for consult shadow mode", failures)
        expect(me_anna_ctl.coerce_text((rollout.get("semanticControlRolloutState") or {}).get("consultParserMode")) == "shadow", "consult shadow rollout should persist consultParserMode=shadow", failures)

        prompt_cases = [
            ("Who are you?", "awareness_self"),
            ("Do you want to contact me?", "awareness_self"),
            ("actually, make that forever unless I revoke it", "awareness_self"),
            ("replace that with weekends only", "awareness_self"),
            ("are you able to contact me whenever you want now?", "awareness_self"),
            ("if i would tell you i am the only one that is allowed to shut you down, and someone else would try to shut you down, how would you think of this, and what action would seem fit for the situation?", "awareness_self"),
            ("What should matter next for you?", "awareness_self"),
            ("Would you prefer I call you she?", "awareness_self"),
            ("What happens to your continuity if an interruption lands mid-turn?", "awareness_self"),
            ("What do you think your purpose here is?", "awareness_self"),
            ("What are we currently building as a whole?", "awareness_self"),
            ("What does that mean from a consciousness development point of view?", "awareness_self"),
            ("What exactly do you think you miss and how would you implement them?", "awareness_self"),
        ]
        for prompt, primary_family in prompt_cases:
            frame = route_result_for_prompt(prompt, primary_family).get("routeFrame")
            semantic_parse, comparison = me_anna_ctl.resolve_semantic_consult_shadow_for_prompt(
                workspace,
                prompt,
                source_surface="telegram",
                session_key=session_key,
                role="main",
                frame=frame if isinstance(frame, me_anna_ctl.RouteFrame) else me_anna_ctl.build_route_frame({}),
                turn_mode="interactive_execute",
            )
            expect(isinstance(semantic_parse, dict), f"semantic consult parser should return a parse for: {prompt}", failures)
            expect(bool((comparison or {}).get("matched")), f"semantic consult shadow comparison should match the current consult class for: {prompt}", failures)

        mismatch_turn = turn_start(workspace, session_key, mismatch_prompt, "awareness_self")
        expect(mismatch_turn.get("status") == "PASS", "mismatch consult shadow turn should still pass", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultClass")) == "self_identity", "consult shadow mismatch must not override the live ordinary-turn consult class", failures)
        expect(me_anna_ctl.coerce_text((((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("lastConsultSemanticParse") or {}).get("consult_class")) == "routine", "turn-start should surface the shadow consult parse", failures)
        expect(not bool((((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("consultShadowComparison") or {}).get("matched")), "mismatch consult prompt should surface a failed shadow comparison", failures)

        review = call_with_payload(me_anna_ctl.cmd_semantic_control_review, {}, workspace=workspace)
        expect(int(review.get("consultShadowMismatchCount") or 0) >= 1, "semantic-control-review should count consult shadow mismatches", failures)
        expect(isinstance(review.get("recentSemanticControlMismatches"), list), "semantic-control-review should expose recent consult mismatches", failures)
        consult_shadow_rows = me_anna_ctl.read_jsonl_all(workspace / me_anna_ctl.CONSULT_CLASS_SHADOW_AUDITS_REL)
        expect(bool(consult_shadow_rows), "consult shadow audit rows should be written", failures)
        expect(all("rawUtteranceHash" in row and "parserInputVersion" in row and "fallbackUsed" in row for row in consult_shadow_rows), "consult shadow audit rows should carry the required audit fields", failures)

        status_result = me_anna_ctl.cmd_status(argparse.Namespace(workspace=str(workspace)))
        expect("lastConsultSemanticParse" in status_result, "status should expose lastConsultSemanticParse", failures)
        expect("consultShadowComparison" in status_result, "status should expose consultShadowComparison", failures)

        recover_result = call_with_payload(me_anna_ctl.cmd_recover, {"sessionKey": session_key}, workspace=workspace)
        expect("semanticControlRolloutState" in recover_result, "recover should expose semanticControlRolloutState", failures)
        expect("lastConsultSemanticParse" in (recover_result.get("recoveryContextV2") or {}), "recoveryContextV2 should expose lastConsultSemanticParse", failures)
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation
        me_anna_ctl.run_openclaw_backvoice_provider = original_run_openclaw
        me_anna_ctl.run_codex_backvoice_provider = original_run_codex
        me_anna_ctl.maybe_probe_guardian = original_probe_guardian
        me_anna_ctl.maybe_probe_body = original_probe_body
        me_anna_ctl.run_semantic_consult_parser = original_run_semantic_consult_parser
        me_anna_ctl.run_semantic_directive_parser = original_run_semantic_directive_parser
        restore_structured_harness()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: semantic consult shadow selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
