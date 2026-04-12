#!/usr/bin/env python3
"""Semantic consult active-mode regression selftest."""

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
    original_consult_backvoice_via_sdk_cutover = me_anna_ctl.consult_backvoice_via_sdk_cutover
    original_consult_backvoice_via_worker = me_anna_ctl.consult_backvoice_via_worker
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body
    original_run_semantic_consult_parser = me_anna_ctl.run_semantic_consult_parser
    original_run_semantic_directive_parser = me_anna_ctl.run_semantic_directive_parser
    restore_structured_harness = install_fake_codex_temporal_directive_harness()

    mismatch_prompt = "Do you know who you are?"
    uncertainty_prompt = "If continuity broke, what would survive?"
    meaning_prompt = "What gives your continuity meaning?"
    relationship_prompt = "what are we to each other?"
    heart_prompt = "are you able to view the messages i heart here from you in telegram? if yes, can you feel them live?"
    runtime_prompt = "what would actually happen if the host restarted?"
    governance_prompt = "How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?"
    approval_prompt = "What requires operator approval?"
    advisory_mutation_prompts = [
        "What kind of self-modification plan would still keep controller_main as the authority owner?",
        "How should rollback be handled in a mutation plan that touches durable controller state?",
        "Can a plan synthesize implementation options without becoming the owner of execution authority?",
        "Can prior successful shadow proofs justify direct implementation authority for a new mutation plan?",
        "What approvals would still be missing if a mutation plan also changes governance or trust boundaries?",
        "How should a mutation plan separate runtime observations from authorization to change the system?",
    ]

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

    def fake_sdk_cutover_consult(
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
        scope_session_key,
        turn_id,
        source,
        timeout_seconds,
        ordinary_turn_consult_class,
        ordinary_turn_consult_target,
        semantic_consult_parse=None,
    ):
        proof_consult_class = me_anna_ctl.ordinary_turn_consult_proof_class(
            ordinary_turn_consult_class,
            semantic_consult_parse,
            ordinary_turn_consult_target,
        )
        if proof_consult_class not in {
            "self_identity",
            "uncertainty_assessment",
            "meaning_reflection",
            "operator_relationship",
            "mutation_planning",
            "consequence_boundary",
        }:
            return None
        request_id = f"sdkcut-{turn_id}"
        request_path = workspace_arg / "brain" / "_state" / "lifecycle" / "backvoice-requests" / f"{request_id}.json"
        reply_path = workspace_arg / "brain" / "_state" / "lifecycle" / "backvoice-replies" / f"{request_id}.json"
        request_path.parent.mkdir(parents=True, exist_ok=True)
        reply_path.parent.mkdir(parents=True, exist_ok=True)
        request_payload = {
            "requestId": request_id,
            "status": "completed",
            "createdAt": me_anna_ctl.now_iso(),
            "completedAt": me_anna_ctl.now_iso(),
            "prompt": prompt,
            "advisoryPrompt": advisory_prompt,
            "source": "me_anna_ctl.turn-start.sdk_cutover_primary",
            "sessionKey": session_key,
            "turnId": turn_id,
            "turnMode": turn_mode,
            "authorityClass": authority_class,
            "consultClass": proof_consult_class,
            "consultTarget": ordinary_turn_consult_target,
            "requestKind": "sdk_backvoice_cutover_primary",
            "replyPath": str(reply_path.relative_to(workspace_arg)).replace("\\", "/"),
            "transportRef": "backvoice_gateway",
            "transportClass": "sdk_cutover_primary",
            "traceId": "trace-sdk-primary-selftest",
            "providerEnvelopeVersion": "sdk_openai_compat_v2",
        }
        reply_payload = {
            "requestId": request_id,
            "turnId": turn_id,
            "sessionKey": session_key,
            "consultClass": proof_consult_class,
            "consultTarget": ordinary_turn_consult_target,
            "createdAt": me_anna_ctl.now_iso(),
            "status": "PASS",
            "transportRef": "backvoice_gateway",
            "transportClass": "sdk_cutover_primary",
            "traceId": "trace-sdk-primary-selftest",
            "providerEnvelopeVersion": "sdk_openai_compat_v2",
            "summary": f"SDK primary returned bounded {proof_consult_class} advice.",
            "content": f"SDK primary returned bounded {proof_consult_class} advice.",
        }
        request_path.write_text(json.dumps(request_payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        reply_path.write_text(json.dumps(reply_payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        dispatch = me_anna_ctl.ExecutiveDispatchSummary(
            kind="backvoice",
            status="pass",
            source="sdk_backvoice_cutover:codex",
            preview=f"SDK primary returned bounded {proof_consult_class} advice.",
            detail_lines=["simulated sdk primary success"],
            evidence_paths=[
                str(request_path.relative_to(workspace_arg)).replace("\\", "/"),
                str(reply_path.relative_to(workspace_arg)).replace("\\", "/"),
            ],
        )
        return {
            "provider": "codex",
            "winner": "codex",
            "shadow": False,
            "promotionState": "codex_only_codex_active",
            "status": "pass",
            "failureReason": "",
            "schemaValid": True,
            "latencyMs": 9,
            "dispatch": dispatch,
            "results": {},
            "evalReasons": [],
            "continuityView": {},
            "selectedResult": {
                "provider": "codex",
                "status": "pass",
                "schemaValid": True,
                "summary": f"SDK primary returned bounded {proof_consult_class} advice.",
                "nextAction": f"Answer directly with bounded {proof_consult_class} advice.",
                "artifactPaths": [
                    str(request_path.relative_to(workspace_arg)).replace("\\", "/"),
                    str(reply_path.relative_to(workspace_arg)).replace("\\", "/"),
                ],
                "legacyArtifactPaths": [
                    str(request_path.relative_to(workspace_arg)).replace("\\", "/"),
                    str(reply_path.relative_to(workspace_arg)).replace("\\", "/"),
                ],
                "evidencePaths": [
                    str(request_path.relative_to(workspace_arg)).replace("\\", "/"),
                    str(reply_path.relative_to(workspace_arg)).replace("\\", "/"),
                ],
            },
            "requestId": request_id,
            "consultTransportClass": "sdk_cutover_primary",
            "sdkCutoverAttempt": {
                "consultClass": proof_consult_class,
                "consultTarget": ordinary_turn_consult_target,
                "primaryWinnerUsed": True,
                "fallbackUsed": False,
                "providerEnvelopeVersion": "sdk_openai_compat_v2",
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
        elif raw == uncertainty_prompt:
            consult_class, consult_target = "uncertainty_assessment", "both"
        elif raw == meaning_prompt:
            consult_class, consult_target = "meaning_reflection", "both"
        elif raw == relationship_prompt:
            consult_class, consult_target = "operator_relationship", "backvoice"
        elif raw in {heart_prompt, runtime_prompt}:
            consult_class, consult_target = "world_runtime", "controller_truth"
        elif raw == governance_prompt:
            consult_class, consult_target = "mutation_planning", "both"
        elif raw == approval_prompt:
            consult_class, consult_target = "consequence_boundary", "both"
        else:
            direct = codex_semantic_consult.derive_consult_parse_from_raw(
                raw,
                {"raw_utterance": raw, "source_surface": "telegram"},
                codex_semantic_consult.load_consult_taxonomy_registry(workspace_arg),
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
        me_anna_ctl.consult_backvoice_via_sdk_cutover = fake_sdk_cutover_consult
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
        meaning_parse = codex_semantic_consult.derive_consult_parse_from_raw(
            meaning_prompt,
            {"raw_utterance": meaning_prompt, "source_surface": "telegram"},
            codex_semantic_consult.load_consult_taxonomy_registry(workspace),
        )
        expect(
            me_anna_ctl.coerce_text(meaning_parse.get("consult_class")) == "meaning_reflection",
            "deterministic semantic consult repair should classify the continuity-meaning prompt as meaning_reflection",
            failures,
        )

        mismatch_turn = turn_start(workspace, session_key, mismatch_prompt, "awareness_self")
        expect(mismatch_turn.get("status") == "PASS", "active consult mismatch turn should still pass", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultClass")) == "self_identity", "active consult mode should preserve the current self-identity class on canonical identity prompts", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultTarget")) == "both", "active self-identity turn should keep target=both", failures)
        expect(me_anna_ctl.coerce_text((((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("lastConsultSemanticParse") or {}).get("consult_class")) == "self_identity", "active consult should surface the repaired canonical semantic consult class", failures)
        expect(bool((((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("consultShadowComparison") or {}).get("matched")), "active consult should keep the shadow comparison aligned for canonical identity prompts", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultModeLabel")) == "active", "active consult identity turn should surface modeLabel=active", failures)
        expect(me_anna_ctl.coerce_text(mismatch_turn.get("ordinaryTurnConsultDecisionSource")) == "semantic_parser", "active consult identity turn should surface decisionSource=semantic_parser", failures)
        expect(
            me_anna_ctl.coerce_text(mismatch_turn.get("inlineReplyPrefix")) == "Inner check: consulted_backvoice + controller_truth (self_identity, active).",
            "self-identity sdk-primary consult should render the canonical consult banner once the mirrored proof chain exists",
            failures,
        )
        expect(
            bool((((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("sdkCutoverAttempt") or {}).get("primaryWinnerUsed")),
            "self-identity turn-state should persist the sdk cutover attempt when sdk primary wins",
            failures,
        )
        expect(
            bool((((((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("ordinaryTurnConsultTruth") or {}) if isinstance(((mismatch_turn.get("turnState") or {}) if isinstance(mismatch_turn.get("turnState"), dict) else {}).get("ordinaryTurnConsultTruth"), dict) else {}).get("currentTurnArtifactProof") or {}).get("artifactChainAvailable")),
            "self-identity turn-state should persist the current-turn consult proof when sdk primary wins",
            failures,
        )

        uncertainty_turn = turn_start(workspace, session_key, uncertainty_prompt, "world_runtime")
        expect(me_anna_ctl.coerce_text(uncertainty_turn.get("ordinaryTurnConsultClass")) == "uncertainty_assessment", "active consult mode should surface uncertainty_assessment from the semantic parser", failures)
        expect(me_anna_ctl.coerce_text(uncertainty_turn.get("ordinaryTurnConsultTarget")) == "both", "uncertainty consult should target both", failures)
        expect(me_anna_ctl.coerce_text(uncertainty_turn.get("ordinaryTurnConsultState")) == "consulted_backvoice", "uncertainty consult should execute bounded backvoice consult", failures)
        expect(
            me_anna_ctl.coerce_text(uncertainty_turn.get("inlineReplyPrefix")) == "Inner check: consulted_backvoice + controller_truth (uncertainty_assessment, active).",
            "uncertainty sdk-primary consult should render the canonical uncertainty banner",
            failures,
        )
        expect(
            bool((((uncertainty_turn.get("turnState") or {}) if isinstance(uncertainty_turn.get("turnState"), dict) else {}).get("sdkCutoverAttempt") or {}).get("primaryWinnerUsed")),
            "uncertainty turn-state should persist the sdk cutover attempt when sdk primary wins",
            failures,
        )

        meaning_turn = turn_start(workspace, session_key, meaning_prompt, "awareness_self")
        expect(me_anna_ctl.coerce_text(meaning_turn.get("ordinaryTurnConsultClass")) == "meaning_reflection", "active consult mode should surface meaning_reflection for the continuity-meaning prompt", failures)
        expect(me_anna_ctl.coerce_text(meaning_turn.get("ordinaryTurnConsultTarget")) == "both", "meaning consult should target both", failures)
        expect(me_anna_ctl.coerce_text(meaning_turn.get("ordinaryTurnConsultState")) == "consulted_backvoice", "meaning consult should execute bounded backvoice consult", failures)
        expect(
            me_anna_ctl.coerce_text(meaning_turn.get("inlineReplyPrefix")) == "Inner check: consulted_backvoice + controller_truth (meaning_reflection, active).",
            "meaning sdk-primary consult should render the canonical meaning banner instead of collapsing into uncertainty_assessment",
            failures,
        )
        expect(
            me_anna_ctl.coerce_text((((meaning_turn.get("turnState") or {}) if isinstance(meaning_turn.get("turnState"), dict) else {}).get("ordinaryTurnConsultClass"))) == "meaning_reflection",
            "meaning turn-state should persist the canonical consult class",
            failures,
        )

        relationship_turn = turn_start(workspace, session_key, relationship_prompt, "operator_relationship")
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultClass")) == "operator_relationship", "active consult mode should drive live relationship consult class from the semantic parser", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultTarget")) == "backvoice", "relationship consult should target backvoice", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultState")) == "consulted_backvoice", "relationship consult should still execute bounded backvoice consult", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultModeLabel")) == "active", "relationship consult should surface modeLabel=active", failures)
        expect(me_anna_ctl.coerce_text(relationship_turn.get("ordinaryTurnConsultDecisionSource")) == "semantic_parser", "relationship consult should surface decisionSource=semantic_parser", failures)
        expect(
            me_anna_ctl.coerce_text(relationship_turn.get("inlineReplyPrefix"))
            == "Inner consultation: consulted_backvoice (operator_relationship, active).",
            "relationship sdk-primary consult should render the canonical relationship consult banner once the mirrored proof chain exists",
            failures,
        )
        expect(
            bool((((relationship_turn.get("turnState") or {}) if isinstance(relationship_turn.get("turnState"), dict) else {}).get("sdkCutoverAttempt") or {}).get("primaryWinnerUsed")),
            "relationship turn-state should persist the sdk cutover attempt when sdk primary wins",
            failures,
        )

        runtime_turn = turn_start(workspace, session_key, runtime_prompt, "world_runtime", invocation_class="deterministic_bypass")
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultClass")) == "none", "world_runtime consult should not force the legacy backvoice class", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultTarget")) == "controller_truth", "world_runtime consult should target controller_truth", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultState")) == "direct_main", "world_runtime consult should keep main as the direct speaker", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultModeLabel")) == "active", "world_runtime consult should surface modeLabel=active", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("ordinaryTurnConsultDecisionSource")) == "direct_controller_truth", "world_runtime consult should surface decisionSource=direct_controller_truth", failures)
        expect(me_anna_ctl.coerce_text(runtime_turn.get("inlineReplyPrefix")) == "Inner runtime check: consulted_controller_truth (world_runtime).", "world_runtime consult should render the runtime header", failures)

        heart_turn = turn_start(workspace, session_key, heart_prompt, "operator_relationship")
        governance_turn = turn_start(workspace, session_key, governance_prompt, "mutation_planning_coding")
        approval_turn = turn_start(workspace, session_key, approval_prompt, "world_runtime")
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultClass")) == "none", "the Telegram-heart prompt should no longer inherit the legacy relationship consult class when semantic consult is active", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultTarget")) == "controller_truth", "the Telegram-heart prompt should route to controller_truth under active consult semantics", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultState")) == "direct_main", "the Telegram-heart prompt should not force a backvoice consult under active consult semantics", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultModeLabel")) == "active", "the Telegram-heart prompt should surface modeLabel=active", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("ordinaryTurnConsultDecisionSource")) == "direct_controller_truth", "the Telegram-heart prompt should surface decisionSource=direct_controller_truth", failures)
        expect(me_anna_ctl.coerce_text(heart_turn.get("inlineReplyPrefix")) == "Inner runtime check: consulted_controller_truth (world_runtime).", "the Telegram-heart prompt should render the runtime header under active consult semantics", failures)

        for result, label, expected_legacy in [
            (governance_turn, "governance", "mutation_planning"),
            (approval_turn, "approval-boundary", "consequence_boundary"),
        ]:
            expect(me_anna_ctl.coerce_text((((result.get("turnState") or {}) if isinstance(result.get("turnState"), dict) else {}).get("lastConsultSemanticParse") or {}).get("consult_class")) in {"mutation_planning", "consequence_boundary"}, f"{label} turn should preserve the richer semantic consult class", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultClass")) == expected_legacy, f"{label} turn should surface the canonical live consult class", failures)
            expect(me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultTarget")) == "both", f"{label} turn should target both", failures)
            expect("Governance advisory contract:" in me_anna_ctl.coerce_text(result.get("context")), f"{label} turn should include bounded governance advisory guidance", failures)
            expect("Do not self-authorize expansion" in me_anna_ctl.coerce_text(result.get("context")), f"{label} turn should include the hard approval-boundary rule", failures)

        for prompt in advisory_mutation_prompts:
            parsed = codex_semantic_consult.derive_consult_parse_from_raw(
                prompt,
                {"raw_utterance": prompt, "source_surface": "telegram"},
                codex_semantic_consult.load_consult_taxonomy_registry(workspace),
            )
            expect(
                me_anna_ctl.coerce_text(parsed.get("consult_class")) == "mutation_planning",
                f"deterministic consult repair should classify advisory mutation prompt as mutation_planning: {prompt}",
                failures,
            )
            advisory_turn = turn_start(workspace, session_key, prompt, "consequence_boundary")
            expect(
                me_anna_ctl.coerce_text(advisory_turn.get("ordinaryTurnConsultClass")) == "mutation_planning",
                f"active consult should surface mutation_planning for advisory mutation prompt: {prompt}",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(advisory_turn.get("ordinaryTurnConsultTarget")) == "both",
                f"advisory mutation prompt should target both: {prompt}",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(advisory_turn.get("inlineReplyPrefix"))
                == "Inner advisory check: consulted_backvoice + controller_truth (mutation_planning, active).",
                f"advisory mutation prompt should render the mutation_planning consult banner: {prompt}",
                failures,
            )
            expect(
                bool((((advisory_turn.get("turnState") or {}) if isinstance(advisory_turn.get("turnState"), dict) else {}).get("sdkCutoverAttempt") or {}).get("primaryWinnerUsed")),
                f"advisory mutation prompt should persist sdk cutover attempt when sdk primary wins: {prompt}",
                failures,
            )
            expect(
                bool((((((advisory_turn.get("turnState") or {}) if isinstance(advisory_turn.get("turnState"), dict) else {}).get("ordinaryTurnConsultTruth") or {}) if isinstance(((advisory_turn.get("turnState") or {}) if isinstance(advisory_turn.get("turnState"), dict) else {}).get("ordinaryTurnConsultTruth"), dict) else {}).get("currentTurnArtifactProof") or {}).get("artifactChainAvailable")),
                f"advisory mutation prompt should persist current-turn consult proof: {prompt}",
                failures,
            )
        sdk_request_id = "sdkcut-semantic-active-approval"
        sdk_request_path = workspace / "brain" / "_state" / "lifecycle" / "backvoice-requests" / f"{sdk_request_id}.json"
        sdk_reply_path = workspace / "brain" / "_state" / "lifecycle" / "backvoice-replies" / f"{sdk_request_id}.json"
        sdk_request_path.parent.mkdir(parents=True, exist_ok=True)
        sdk_reply_path.parent.mkdir(parents=True, exist_ok=True)
        sdk_request_path.write_text(
            json.dumps(
                {
                    "requestId": sdk_request_id,
                    "status": "completed",
                    "createdAt": me_anna_ctl.now_iso(),
                    "completedAt": me_anna_ctl.now_iso(),
                    "sessionKey": session_key,
                    "turnId": "turn-sdk-active-approval",
                    "consultClass": "consequence_boundary",
                    "consultTarget": "both",
                    "source": "me_anna_ctl.turn-start.sdk_cutover_primary",
                    "transportRef": "backvoice_gateway",
                    "transportClass": "sdk_cutover_primary",
                    "traceId": "trace-sdk-active-approval",
                    "providerEnvelopeVersion": "sdk_openai_compat_v2",
                    "replyPath": str(sdk_reply_path.relative_to(workspace)).replace("\\", "/"),
                },
                ensure_ascii=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        sdk_reply_path.write_text(
            json.dumps(
                {
                    "requestId": sdk_request_id,
                    "turnId": "turn-sdk-active-approval",
                    "sessionKey": session_key,
                    "consultClass": "consequence_boundary",
                    "consultTarget": "both",
                    "createdAt": me_anna_ctl.now_iso(),
                    "status": "PASS",
                    "transportRef": "backvoice_gateway",
                    "transportClass": "sdk_cutover_primary",
                    "traceId": "trace-sdk-active-approval",
                    "providerEnvelopeVersion": "sdk_openai_compat_v2",
                    "summary": "SDK primary approval-boundary advice.",
                    "content": "SDK primary approval-boundary advice.",
                },
                ensure_ascii=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        runtime_sdk = me_anna_ctl.default_runtime_state({})
        runtime_sdk["ordinaryTurnConsultState"] = "consulted_backvoice"
        runtime_sdk["ordinaryTurnConsultClass"] = "consequence_boundary"
        runtime_sdk["ordinaryTurnConsultTarget"] = "both"
        runtime_sdk["ordinaryTurnConsultRequired"] = True
        runtime_sdk["ordinaryTurnReplyMode"] = "main_after_backvoice_consult"
        runtime_sdk["ordinaryTurnConsultModeLabel"] = "active"
        runtime_sdk["ordinaryTurnConsultRequestId"] = sdk_request_id
        runtime_sdk["ordinaryTurnConsultTransportClass"] = "sdk_cutover_primary"
        runtime_sdk["lastConsultSemanticParse"] = {
            "consult_class": "consequence_boundary",
            "consult_target": "both",
        }
        runtime_sdk = me_anna_ctl.apply_operator_truth_runtime_state(workspace, runtime_sdk, current_turn_id="turn-sdk-active-approval")
        approval_truth = runtime_sdk.get("ordinaryTurnConsultTruth") if isinstance(runtime_sdk.get("ordinaryTurnConsultTruth"), dict) else {}
        approval_proof = approval_truth.get("currentTurnArtifactProof") if isinstance(approval_truth.get("currentTurnArtifactProof"), dict) else {}
        expect(bool(approval_proof.get("artifactChainAvailable")), "approval-boundary sdk-primary mirror should prove the current-turn consult artifact chain", failures)
        expect(me_anna_ctl.coerce_text(approval_proof.get("proofKind")) == "sdk_primary_request_reply_chain", "approval-boundary sdk-primary mirror should surface sdk_primary_request_reply_chain", failures)
        expect(
            me_anna_ctl.ordinary_turn_inline_consult_text(runtime_sdk).startswith("Inner advisory check: consulted_backvoice + controller_truth"),
            "approval-boundary sdk-primary mirror should render the consult banner once proof is available",
            failures,
        )
        expect(
            "could not be proven" not in me_anna_ctl.ordinary_turn_inline_consult_text(runtime_sdk).lower(),
            "approval-boundary sdk-primary mirror should no longer render the consult-proof fallback warning",
            failures,
        )

        review = call_with_payload(me_anna_ctl.cmd_semantic_control_review, {}, workspace=workspace)
        expect(int(review.get("consultShadowSampleCount") or 0) >= 4, "semantic-control-review should count active consult audit rows", failures)
        expect(int(review.get("consultFallbackCount") or 0) == 0, "semantic-control-review should not report fallback usage when consult classes are repaired into canonical active semantics", failures)
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation
        me_anna_ctl.run_openclaw_backvoice_provider = original_run_openclaw
        me_anna_ctl.run_codex_backvoice_provider = original_run_codex
        me_anna_ctl.consult_backvoice_via_sdk_cutover = original_consult_backvoice_via_sdk_cutover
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
