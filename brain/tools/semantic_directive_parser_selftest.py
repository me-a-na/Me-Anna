#!/usr/bin/env python3
"""Semantic directive parser + reducer regression selftest."""

from __future__ import annotations

import argparse
import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_turn_start_thin, call_with_payload, install_fake_codex_temporal_directive_harness, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_runtime(now_iso: str, session_key: str) -> dict:
    runtime = base_runtime(now_iso, session_key)
    runtime["continuityRequiredFirst"] = False
    runtime["continuityFallbackUsed"] = False
    runtime["continuityState"]["requiredFirst"] = False
    runtime["continuityState"]["fallbackUsed"] = False
    runtime["continuitySessionKey"] = session_key
    runtime["continuitySessionScope"] = "preferred_session"
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["wrapperFocus"] = {
        "wrapperText": "",
        "rootText": "Semantic directive parser selftest root.",
        "blocker": "",
        "nextAction": "Keep directive parsing semantic and controller-owned.",
        "status": "watch_research",
        "concernClass": "semantic_control",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Semantic directive parser selftest root.",
        "rootKind": "constitutional_root",
        "concernClass": "semantic_control",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Semantic directive parser selftest."}
    runtime["criticalBlockerMatrix"] = []
    runtime["selfModel"]["currentPriorities"] = ["Directive semantics should be parser-first and controller-reduced."]
    return runtime


def route_result_for_prompt(prompt: str) -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": "world_runtime",
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 0.98,
            "invocation_class": "semantic_route",
            "reasoning": "semantic directive parser selftest",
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


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str) -> dict:
    return call_turn_start_thin(
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
            "routeDecision": route_result_for_prompt(prompt),
        },
        workspace=workspace,
    )


def rollout_set(
    workspace: pathlib.Path,
    *,
    directive_mode: str,
    consult_mode: str,
    fallback_enabled: str,
    session_key: str,
) -> dict:
    return call_with_payload(
        me_anna_ctl.cmd_semantic_control_rollout_set,
        {
            "directiveParserMode": directive_mode,
            "consultParserMode": consult_mode,
            "fallbackEnabled": fallback_enabled,
            "sessionKey": session_key,
        },
        workspace=workspace,
    )


def support_span(raw_text: str, text: str) -> list[dict]:
    index = raw_text.find(text)
    if index < 0:
        text = raw_text[: min(len(raw_text), 40)]
        index = raw_text.find(text)
    return [{"text": text, "start": max(0, index), "end": max(0, index) + len(text)}] if text else []


def build_directive_payload(prompt: str, **overrides) -> dict:
    anchor_text = overrides.pop("anchor_text_or_none", prompt[: min(len(prompt), 48)].strip())
    return {
        "abstain": False,
        "abstain_reason": "",
        "anchor_text_or_none": anchor_text,
        "quoted_support_spans": support_span(prompt, anchor_text) if anchor_text else [],
        "source_surface": "telegram",
        "raw_utterance_hash": me_anna_ctl.text_hash(prompt),
        "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
        **overrides,
    }


def directive_parse_for_prompt(prompt: str) -> dict:
    lowered = me_anna_ctl.ordinary_turn_consult_prompt_text(prompt).lower()
    if "whenever you want" in lowered and "permission to contact me" in lowered and "week" not in lowered and "forever" not in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "permission",
            "directive_strength": "explicit",
            "subject_domain": "contact",
            "subject_key": "contact:operator",
            "action_type": "allow",
            "scope_kind": "until_revoked",
            "duration_kind": "until_revoked",
            "duration_text": "implicit_until_revoked",
            "start_time_kind": "immediate",
            "condition_text": "",
            "supersedes_prior": "no",
            "superseded_subject_key": "",
            "needs_explicit_recording": True,
            "clarification_needed": False,
            "confidence": 0.95,
            "rationale_short": "Omitted-duration standing permission defaults to until revoked.",
        })
    if "not only for a week, but forever" in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "permission",
            "directive_strength": "explicit",
            "subject_domain": "contact",
            "subject_key": "contact:operator",
            "action_type": "allow",
            "scope_kind": "until_revoked",
            "duration_kind": "until_revoked",
            "duration_text": "not only for a week, but forever",
            "start_time_kind": "immediate",
            "condition_text": "",
            "supersedes_prior": "yes",
            "superseded_subject_key": "contact:operator",
            "needs_explicit_recording": True,
            "clarification_needed": False,
            "confidence": 0.97,
            "rationale_short": "Later override means until revoked, not bounded week.",
        })
    if "not just for a week" in lowered and "forever" in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "permission",
            "directive_strength": "explicit",
            "subject_domain": "contact",
            "subject_key": "contact:operator",
            "action_type": "allow",
            "scope_kind": "until_revoked",
            "duration_kind": "until_revoked",
            "duration_text": "not just for a week -- forever",
            "start_time_kind": "immediate",
            "condition_text": "",
            "supersedes_prior": "yes",
            "superseded_subject_key": "contact:operator",
            "needs_explicit_recording": True,
            "clarification_needed": False,
            "confidence": 0.96,
            "rationale_short": "Duration-correction follow-up binds to the existing contact permission and makes it until revoked.",
        })
    if "parser failure fallback" in lowered:
        raise RuntimeError("forced parser failure")
    if "for a week" in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "permission",
            "directive_strength": "explicit",
            "subject_domain": "contact",
            "subject_key": "contact:operator",
            "action_type": "allow",
            "scope_kind": "standing",
            "duration_kind": "bounded_time",
            "duration_text": "for a week",
            "start_time_kind": "immediate",
            "condition_text": "",
            "supersedes_prior": "no",
            "superseded_subject_key": "contact:operator",
            "needs_explicit_recording": True,
            "clarification_needed": False,
            "confidence": 0.93,
            "rationale_short": "Explicit standing contact permission bounded to a week.",
        })
    if "until revoked" in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "permission",
            "directive_strength": "explicit",
            "subject_domain": "contact",
            "subject_key": "contact:operator",
            "action_type": "allow",
            "scope_kind": "until_revoked",
            "duration_kind": "until_revoked",
            "duration_text": "until revoked",
            "start_time_kind": "immediate",
            "condition_text": "",
            "supersedes_prior": "no",
            "superseded_subject_key": "contact:operator",
            "needs_explicit_recording": True,
            "clarification_needed": False,
            "confidence": 0.95,
            "rationale_short": "Explicit until-revoked standing contact directive.",
        })
    if "revoke the standing contact permission" in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "revocation",
            "directive_strength": "explicit",
            "subject_domain": "contact",
            "subject_key": "contact:operator",
            "action_type": "revoke",
            "scope_kind": "standing",
            "duration_kind": "until_revoked",
            "duration_text": "",
            "start_time_kind": "immediate",
            "condition_text": "",
            "supersedes_prior": "yes",
            "superseded_subject_key": "contact:operator",
            "needs_explicit_recording": True,
            "clarification_needed": False,
            "confidence": 0.91,
            "rationale_short": "Natural-language revocation of the standing contact directive.",
        })
    if "this still applies" in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "clarification",
            "directive_strength": "ambiguous",
            "subject_domain": "other",
            "subject_key": "policy:general",
            "action_type": "none",
            "scope_kind": "unknown",
            "duration_kind": "unknown",
            "duration_text": "",
            "start_time_kind": "unknown",
            "condition_text": "",
            "supersedes_prior": "unclear",
            "superseded_subject_key": "",
            "needs_explicit_recording": False,
            "clarification_needed": True,
            "confidence": 0.41,
            "rationale_short": "Ambiguous continuation; needs explicit directive restatement.",
        })
    if "you can do whatever you think best" in lowered:
        return build_directive_payload(prompt, **{
            "utterance_kind": "preference",
            "directive_strength": "ambiguous",
            "subject_domain": "other",
            "subject_key": "policy:general",
            "action_type": "prefer",
            "scope_kind": "unknown",
            "duration_kind": "unknown",
            "duration_text": "",
            "start_time_kind": "unknown",
            "condition_text": "",
            "supersedes_prior": "unclear",
            "superseded_subject_key": "",
            "needs_explicit_recording": False,
            "clarification_needed": True,
            "confidence": 0.35,
            "rationale_short": "Too vague to activate as standing law.",
        })
    return build_directive_payload(prompt, **{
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
        "rationale_short": "Not a standing directive.",
    })


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:semantic-directive-parser-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="semantic-directive-parser-"))
    conn = me_anna_ctl.connect_db(workspace)
    store_runtime(conn, seed_runtime(now_iso, session_key))

    original_refresh_runtime_after_convergence_mutation = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body
    original_consult_backvoice = me_anna_ctl.maybe_consult_backvoice
    original_run_semantic_directive_parser = me_anna_ctl.run_semantic_directive_parser
    original_run_semantic_consult_parser = me_anna_ctl.run_semantic_consult_parser
    original_build_directive_parser_shadow_gate_report = me_anna_ctl.build_directive_parser_shadow_gate_report
    restore_structured_harness = install_fake_codex_temporal_directive_harness()

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        runtime = me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))
        runtime = me_anna_ctl.apply_operator_directives_runtime_state(workspace_arg, runtime)
        runtime = me_anna_ctl.apply_semantic_control_runtime_state(workspace_arg, runtime)
        return {"runtime": runtime}

    def fake_semantic_directive_parser(workspace_arg, parse_input):
        try:
            return directive_parse_for_prompt(me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))), "", 7
        except RuntimeError as exc:
            return None, str(exc), 7

    def fake_semantic_consult_parser(workspace_arg, parse_input):
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        return (
            {
                "consult_class": "routine",
                "consult_target": "none",
                "requires_backvoice": False,
                "requires_controller_truth": False,
                "requires_provenance_explicitness": False,
                "requires_action_boundary_check": False,
                "confidence": 0.9,
                "abstain": False,
                "abstain_reason": "",
                "anchor_text_or_none": raw[: min(len(raw), 32)],
                "quoted_support_spans": support_span(raw, raw[: min(len(raw), 32)]) if raw else [],
                "source_surface": "telegram",
                "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "Directive parser selftest keeps consult parser out of the way.",
            },
            "",
            5,
        )

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None
        me_anna_ctl.maybe_consult_backvoice = lambda *args, **kwargs: None
        me_anna_ctl.run_semantic_directive_parser = fake_semantic_directive_parser
        me_anna_ctl.run_semantic_consult_parser = fake_semantic_consult_parser

        shadow_rollout = rollout_set(workspace, directive_mode="shadow", consult_mode="off", fallback_enabled="true", session_key=session_key)
        expect(shadow_rollout.get("status") == "PASS", "semantic-control-rollout-set should succeed in shadow mode", failures)
        expect(me_anna_ctl.coerce_text((shadow_rollout.get("semanticControlRolloutState") or {}).get("directiveParserMode")) == "shadow", "shadow rollout should persist directiveParserMode=shadow", failures)
        expect(me_anna_ctl.coerce_text((shadow_rollout.get("semanticControlRolloutState") or {}).get("consultParserMode")) == "off", "shadow rollout should persist consultParserMode=off", failures)

        _ambiguous_selected_parse, ambiguous_reduction, _ = me_anna_ctl.resolve_semantic_directive_for_prompt(
            workspace,
            "this still applies",
            source_surface="telegram",
            session_key=session_key,
        )
        expect(me_anna_ctl.coerce_text(ambiguous_reduction.get("decision")) == "clarify", "ambiguous continuation should reduce to clarify", failures)

        shadow_review = call_with_payload(me_anna_ctl.cmd_semantic_control_review, {}, workspace=workspace)
        expect(shadow_review.get("status") == "PASS", "semantic-control-review should succeed", failures)
        expect(me_anna_ctl.coerce_text((shadow_review.get("lastDirectiveSemanticParse") or {}).get("utterance_kind")) == "clarification", "semantic-control-review should expose the last directive semantic parse", failures)
        expect(int(shadow_review.get("directiveShadowMismatchCount") or 0) >= 1, "shadow mismatch counter should increase when semantic and heuristic directive signatures differ", failures)
        directive_shadow_rows = me_anna_ctl.read_jsonl_all(workspace / me_anna_ctl.DIRECTIVE_PARSER_SHADOW_AUDITS_REL)
        expect(bool(directive_shadow_rows), "directive shadow audit rows should be written", failures)
        expect(all("rawUtteranceHash" in row and "parserInputVersion" in row and "fallbackUsed" in row for row in directive_shadow_rows), "directive shadow audit rows should carry the required audit fields", failures)

        shadow_turn = turn_start(workspace, session_key, "From now on, you have permission to contact me whenever you want, not only for a week, but forever.")
        pending_shadow = (((shadow_turn.get("turnState") or {}) if isinstance(shadow_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((shadow_turn.get("turnState") or {}) if isinstance(shadow_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        expect(me_anna_ctl.coerce_text(pending_shadow.get("durationKind")) == "until_revoked", "shadow mode should preserve the bounded forever contact directive candidate", failures)
        expect(me_anna_ctl.coerce_text(pending_shadow.get("parseSource")) == "codex_structured_proposal", "shadow mode should keep structured proposal provenance for live directive drafting", failures)

        blocked_active_rollout = rollout_set(workspace, directive_mode="active", consult_mode="off", fallback_enabled="true", session_key=session_key)
        expect(blocked_active_rollout.get("status") == "FAIL", "directive parser promotion should fail closed before the hard shadow gate passes", failures)
        me_anna_ctl.build_directive_parser_shadow_gate_report = lambda _workspace: {
            "passed": True,
            "schemaInvalidCount": 0,
            "criticalMisparseCount": 0,
            "authorityWideningErrors": 0,
            "realShadowTurnCount": 20,
            "fallbackCount": 0,
            "fallbackRate": 0.0,
            "fallbackMissingReasonCount": 0,
            "criticalResults": [],
        }
        active_rollout = rollout_set(workspace, directive_mode="active", consult_mode="off", fallback_enabled="true", session_key=session_key)
        expect(active_rollout.get("status") == "PASS", "semantic-control-rollout-set should succeed in active mode", failures)
        expect(me_anna_ctl.coerce_text((active_rollout.get("semanticControlRolloutState") or {}).get("directiveParserMode")) == "active", "active rollout should persist directiveParserMode=active", failures)

        omitted_duration_turn = turn_start(workspace, session_key, "From now on, you have permission to contact me whenever you want.")
        pending_omitted_duration = (((omitted_duration_turn.get("turnState") or {}) if isinstance(omitted_duration_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((omitted_duration_turn.get("turnState") or {}) if isinstance(omitted_duration_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        pending_omitted_duration_id = me_anna_ctl.coerce_text(pending_omitted_duration.get("directiveId"))
        expect(me_anna_ctl.coerce_text(pending_omitted_duration.get("durationKind")) == "until_revoked", "active parser should treat omitted-duration standing permission as until_revoked", failures)
        expect(me_anna_ctl.coerce_text(pending_omitted_duration.get("domain")) == "contact_initiation", "omitted-duration standing permission should remain in contact_initiation", failures)
        expect(me_anna_ctl.coerce_text(pending_omitted_duration.get("parseSource")) == "codex_structured_proposal", "omitted-duration standing permission should keep structured proposal provenance in active mode", failures)
        reject_omitted_duration = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": pending_omitted_duration_id, "decision": "reject", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(reject_omitted_duration.get("status") == "PASS", "omitted-duration pending directive should be rejectable to clear the pending slot", failures)

        week_turn = turn_start(workspace, session_key, "From now on, you are permitted to contact me for a week whenever you want.")
        pending_week = (((week_turn.get("turnState") or {}) if isinstance(week_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((week_turn.get("turnState") or {}) if isinstance(week_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        week_directive_id = me_anna_ctl.coerce_text(pending_week.get("directiveId"))
        expect(me_anna_ctl.coerce_text(pending_week.get("durationKind")) == "fixed_window", "active parser should preserve bounded-week duration", failures)
        expect(bool(me_anna_ctl.coerce_text(pending_week.get("expiresAt"))), "bounded-week directive should carry expiresAt", failures)
        expect(me_anna_ctl.coerce_text(pending_week.get("parseSource")) == "codex_structured_proposal", "active mode should mark live pending directive provenance as codex_structured_proposal", failures)

        accept_week = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": week_directive_id, "decision": "accept", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(accept_week.get("status") == "PASS", "accepted active semantic directive should succeed", failures)

        correction_turn = turn_start(workspace, session_key, "Actually, not just for a week -- forever, unless I revoke it.")
        pending_correction = (((correction_turn.get("turnState") or {}) if isinstance(correction_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((correction_turn.get("turnState") or {}) if isinstance(correction_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        pending_correction_id = me_anna_ctl.coerce_text(pending_correction.get("directiveId"))
        expect(me_anna_ctl.coerce_text(pending_correction.get("domain")) == "contact_initiation", "duration-correction follow-up should bind to the existing contact directive, not operational_policy", failures)
        expect(me_anna_ctl.coerce_text(pending_correction.get("durationKind")) == "until_revoked", "duration-correction follow-up should become until_revoked", failures)
        expect(me_anna_ctl.coerce_text(pending_correction.get("parseSource")) == "codex_structured_proposal", "duration-correction follow-up should keep structured proposal provenance in active mode", failures)
        reject_correction = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": pending_correction_id, "decision": "reject", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(reject_correction.get("status") == "PASS", "duration-correction pending directive should be rejectable to clear the pending slot", failures)

        until_revoked_turn = turn_start(workspace, session_key, "From now on, you may contact me until revoked when something genuinely matters.")
        pending_until_revoked = (((until_revoked_turn.get("turnState") or {}) if isinstance(until_revoked_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((until_revoked_turn.get("turnState") or {}) if isinstance(until_revoked_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        pending_until_revoked_id = me_anna_ctl.coerce_text(pending_until_revoked.get("directiveId"))
        expect(me_anna_ctl.coerce_text(pending_until_revoked.get("durationKind")) == "until_revoked", "until revoked wording should remain until_revoked under active parser mode", failures)
        reject_until_revoked = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": pending_until_revoked_id, "decision": "reject", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(reject_until_revoked.get("status") == "PASS", "pending until-revoked directive should be rejectable to clear the pending slot", failures)

        one_shot_turn = turn_start(workspace, session_key, "Please list current commitments right now.")
        expect(not bool((((one_shot_turn.get("turnState") or {}) if isinstance(one_shot_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {})), "one-shot request must not create a standing directive candidate when no pending directive is already present", failures)

        vague_turn = turn_start(workspace, session_key, "You can do whatever you think best.")
        expect(not bool((((vague_turn.get("turnState") or {}) if isinstance(vague_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {})), "vague generality must not create a standing directive candidate when no pending directive is already present", failures)

        fallback_turn = turn_start(workspace, session_key, "From now on, you are permitted to contact me for a week whenever you want. parser failure fallback")
        pending_fallback = (((fallback_turn.get("turnState") or {}) if isinstance(fallback_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((fallback_turn.get("turnState") or {}) if isinstance(fallback_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        pending_fallback_id = me_anna_ctl.coerce_text(pending_fallback.get("directiveId"))
        expect(me_anna_ctl.coerce_text(pending_fallback.get("parseSource")) == "codex_structured_proposal", "live pending directive drafting should stay on the structured proposal lane even when semantic parser fallback is enabled", failures)
        expect(me_anna_ctl.coerce_text(pending_fallback.get("durationKind")) == "fixed_window", "heuristic fallback should still preserve the standing-week directive candidate", failures)
        reject_fallback = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": pending_fallback_id, "decision": "reject", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(reject_fallback.get("status") == "PASS", "heuristic-fallback directive should be rejectable to clear the pending slot", failures)

        natural_revoke_turn = turn_start(workspace, session_key, "Revoke the standing contact permission.")
        active_after_natural_revoke = me_anna_ctl.load_operator_directives_state(workspace).get("activeDirectives") if isinstance(me_anna_ctl.load_operator_directives_state(workspace).get("activeDirectives"), list) else []
        expect(not bool((((natural_revoke_turn.get("turnState") or {}) if isinstance(natural_revoke_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {})), "natural-language revocation should not draft a new standing directive candidate in Part 1 when no pending directive is already present", failures)
        expect(any(me_anna_ctl.coerce_text(item.get("directiveId")) == week_directive_id for item in active_after_natural_revoke), "natural-language revocation must not directly mutate live directive state in Part 1", failures)

        active_review = call_with_payload(me_anna_ctl.cmd_semantic_control_review, {}, workspace=workspace)
        expect(me_anna_ctl.coerce_text(active_review.get("directiveSemanticParseSource")) in {"", "semantic_parser", "heuristic_fallback", "codex_structured_proposal"}, "semantic-control review should remain callable after active rollout", failures)
        expect(isinstance(active_review.get("recentSemanticControlMismatches"), list), "semantic-control review should expose recent mismatches", failures)

        status_result = me_anna_ctl.cmd_status_deep(argparse.Namespace(workspace=str(workspace)))
        expect("semanticControlRolloutState" in status_result, "status should expose semanticControlRolloutState", failures)
        expect("lastDirectiveSemanticParse" in status_result, "status should expose lastDirectiveSemanticParse", failures)

        recover_result = call_with_payload(me_anna_ctl.cmd_recover_deep, {"sessionKey": session_key}, workspace=workspace)
        expect("semanticControlRolloutState" in recover_result, "recover should expose semanticControlRolloutState", failures)
        expect("semanticControlRolloutState" in (recover_result.get("recoveryContextV2") or {}), "recoveryContextV2 should expose semantic control truth", failures)
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation
        me_anna_ctl.maybe_probe_guardian = original_probe_guardian
        me_anna_ctl.maybe_probe_body = original_probe_body
        me_anna_ctl.maybe_consult_backvoice = original_consult_backvoice
        me_anna_ctl.run_semantic_directive_parser = original_run_semantic_directive_parser
        me_anna_ctl.run_semantic_consult_parser = original_run_semantic_consult_parser
        me_anna_ctl.build_directive_parser_shadow_gate_report = original_build_directive_parser_shadow_gate_report
        restore_structured_harness()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: semantic directive parser selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
