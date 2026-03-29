#!/usr/bin/env python3
"""Reply-surface regression matrix selftest."""

from __future__ import annotations

import argparse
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
        "rootText": "Reply-surface regression selftest root.",
        "blocker": "",
        "nextAction": "Keep reply-surface seams deterministic and remembered.",
        "status": "watch_research",
        "concernClass": "ordinary_turn_consult",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Reply-surface regression selftest root.",
        "rootKind": "constitutional_root",
        "concernClass": "ordinary_turn_consult",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Reply-surface regression selftest."}
    runtime["criticalBlockerMatrix"] = []
    runtime["backvoice"]["activeProvider"] = "openclaw"
    runtime["backvoice"]["shadowProvider"] = "codex"
    runtime["backvoice"]["mode"] = "shadow"
    runtime["backvoice"]["fallbackEnabled"] = True
    runtime["backvoice"]["openclawBackvoiceSuspended"] = False
    runtime["backvoice"]["shadowExecutionEnabled"] = True
    runtime["selfModel"]["currentPriorities"] = ["Keep reply-surface regressions locked and deterministic."]
    return runtime


def route_result_for_case(prompt: str, primary_family: str, invocation_class: str) -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": primary_family,
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 0.98,
            "invocation_class": invocation_class,
            "reasoning": "reply-surface regression selftest",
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
            "notes": "Reply-surface regression selftest consult active canary.",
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


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str, primary_family: str, invocation_class: str) -> dict:
    return call_turn_start_thin(
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
            "routeDecision": route_result_for_case(prompt, primary_family, invocation_class),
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
    session_key = "agent:main:telegram:direct:reply-surface-regression-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="reply-surface-regression-"))
    conn = me_anna_ctl.connect_db(workspace)
    store_runtime(conn, seed_runtime(now_iso, session_key))

    matrix = me_anna_ctl.read_json(
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\config\me_anna_reply_surface_regression_matrix.json"),
        {},
    )
    cases = matrix.get("cases") if isinstance(matrix.get("cases"), list) else []
    case_by_id = {
        me_anna_ctl.coerce_text(case.get("caseId")): case
        for case in cases
        if isinstance(case, dict) and me_anna_ctl.coerce_text(case.get("caseId"))
    }

    original_refresh_runtime_after_convergence_mutation = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_run_openclaw = me_anna_ctl.run_openclaw_backvoice_provider
    original_run_codex = me_anna_ctl.run_codex_backvoice_provider
    original_consult_backvoice_via_worker = me_anna_ctl.consult_backvoice_via_worker
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body
    original_run_semantic_consult_parser = me_anna_ctl.run_semantic_consult_parser
    original_run_semantic_directive_parser = me_anna_ctl.run_semantic_directive_parser
    restore_structured_harness = install_fake_codex_temporal_directive_harness()

    degraded_attempt_counts: dict[str, int] = {}

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        runtime = me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))
        runtime = me_anna_ctl.apply_operator_directives_runtime_state(workspace_arg, runtime)
        runtime = me_anna_ctl.apply_semantic_control_runtime_state(workspace_arg, runtime)
        return {"runtime": runtime}

    def fake_openclaw(workspace_arg, advisory_prompt, source, body_dispatch, timeout_seconds=None):
        key = "degraded_only_on_real_backvoice_failure" if "degraded probe" in advisory_prompt.lower() else "default"
        if key == "degraded_only_on_real_backvoice_failure":
            degraded_attempt_counts[key] = degraded_attempt_counts.get(key, 0) + 1
            return {
                "provider": "openclaw",
                "status": "fail",
                "schemaValid": False,
                "decision": "hold",
                "summary": "backvoice unavailable",
                "reason": "simulated_backvoice_timeout",
                "nextAction": "retry once",
                "risks": [],
                "citations": [],
                "confidence": 0.0,
                "needsFreshVerification": False,
                "freshnessUsed": False,
                "latencyMs": 12,
                "mutationAttempts": 0,
                "artifactPaths": [],
                "legacyArtifactPaths": [],
                "evidencePaths": [],
                "detailLines": ["simulated failure"],
                "source": "headvoice_direct_query",
                "preview": "backvoice unavailable",
                "raw": {},
            }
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
        raise AssertionError("legacy Codex-app backvoice path should not be called in reply-surface regression selftest")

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
        lowered = me_anna_ctl.coerce_text(prompt).lower()
        if "degraded probe" in lowered:
            degraded_attempt_counts["degraded_only_on_real_backvoice_failure"] = degraded_attempt_counts.get("degraded_only_on_real_backvoice_failure", 0) + 1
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
                "latencyMs": 9,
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
                "rationale_short": "Reply-surface regression selftest keeps directive parser out of the way.",
            },
            "",
            5,
        )

    prompt_map = {
        me_anna_ctl.coerce_text(case.get("prompt")).lower(): case
        for case in cases
        if isinstance(case, dict) and me_anna_ctl.coerce_text(case.get("prompt"))
    }

    def fake_semantic_consult_parser(workspace_arg, parse_input):
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        lowered = raw.lower()
        case = prompt_map.get(lowered)
        if case:
            consult_class = me_anna_ctl.coerce_text(case.get("expectedConsultClass")) or "routine"
            consult_target = me_anna_ctl.coerce_text(case.get("expectedConsultTarget")) or "none"
        else:
            consult_class = "routine"
            consult_target = "none"
        parsed = me_anna_ctl.normalize_semantic_consult_parse(
            {
                "consult_class": consult_class,
                "consult_target": consult_target,
                "requires_backvoice": consult_target in {"backvoice", "both"},
                "requires_controller_truth": consult_target in {"controller_truth", "both"},
                "requires_provenance_explicitness": consult_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"},
                "requires_action_boundary_check": consult_class in {"operator_relationship", "consequence_boundary", "mutation_planning"},
                "confidence": 0.86 if consult_class != "routine" else 0.42,
                "abstain": False,
                "abstain_reason": "",
                "anchor_text_or_none": raw[: min(len(raw), 48)],
                "quoted_support_spans": support_span(raw, raw[: min(len(raw), 48)]) if raw else [],
                "source_surface": "telegram",
                "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "Reply-surface regression selftest returned a controlled parse.",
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
        expect(ordinary_rollout.get("status") == "PASS", "ordinary-turn consult rollout should set cleanly for reply-surface regression selftest", failures)
        rollout = semantic_rollout_set(workspace, directive_mode="off", consult_mode="active", session_key=session_key)
        expect(rollout.get("status") == "PASS", "semantic-control-rollout-set should allow consult active mode for reply-surface regression selftest", failures)

        for case_id in [
            "host_restart_runtime_header",
            "telegram_reaction_runtime_header",
            "relationship_backvoice_header",
            "self_identity_active_mode_label",
        ]:
            case = case_by_id.get(case_id) or {}
            prompt = me_anna_ctl.coerce_text(case.get("prompt"))
            result = turn_start(
                workspace,
                session_key,
                prompt,
                me_anna_ctl.coerce_text(case.get("routeFamily")) or "awareness_self",
                me_anna_ctl.coerce_text(case.get("invocationClass")) or "semantic_route",
            )
            expect(result.get("status") == "PASS", f"{case_id} turn should pass", failures)
            expect(
                me_anna_ctl.coerce_text((((result.get("turnState") or {}) if isinstance(result.get("turnState"), dict) else {}).get("lastConsultSemanticParse") or {}).get("consult_class"))
                == me_anna_ctl.coerce_text(case.get("expectedConsultClass")),
                f"{case_id} should keep the expected semantic consult class",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultTarget"))
                == me_anna_ctl.coerce_text(case.get("expectedConsultTarget")),
                f"{case_id} should keep the expected consult target",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultClass"))
                == me_anna_ctl.coerce_text(case.get("expectedLiveConsultClass")),
                f"{case_id} should keep the expected live consult class",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(result.get("ordinaryTurnConsultModeLabel"))
                == me_anna_ctl.coerce_text(case.get("expectedModeLabel")),
                f"{case_id} should keep the expected consult mode label",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(result.get("inlineReplyPrefix"))
                == me_anna_ctl.coerce_text(case.get("expectedFirstLine")),
                f"{case_id} should keep the expected inline reply prefix",
                failures,
            )

        degraded_case = case_by_id.get("degraded_only_on_real_backvoice_failure") or {}
        prompt = me_anna_ctl.coerce_text(degraded_case.get("prompt"))
        degraded_result = turn_start(
            workspace,
            session_key,
            prompt,
            me_anna_ctl.coerce_text(degraded_case.get("routeFamily")) or "awareness_self",
            me_anna_ctl.coerce_text(degraded_case.get("invocationClass")) or "semantic_route",
        )
        expect(degraded_result.get("status") == "PASS", "degraded reply-surface case should still return a turn-start result", failures)
        expect(me_anna_ctl.coerce_text(degraded_result.get("ordinaryTurnConsultState")) == "consult_required_unavailable", "degraded case should surface consult_required_unavailable", failures)
        expect(me_anna_ctl.coerce_text(degraded_result.get("ordinaryTurnConsultModeLabel")) == "degraded", "degraded case should mark mode label degraded", failures)
        expect(int(degraded_result.get("ordinaryTurnConsultRetryCount") or 0) == 1, "degraded case should perform one bounded retry", failures)
        expect(
            me_anna_ctl.coerce_text(degraded_result.get("controllerReplyOnly")).startswith(
                me_anna_ctl.coerce_text(degraded_case.get("expectedFirstLine"))
            ),
            "degraded case should block the turn with the explicit unavailable notice only after real consult failure",
            failures,
        )
        expect(me_anna_ctl.coerce_text(degraded_result.get("inlineReplyPrefix")) == "", "degraded blocked case should not emit an inline provenance prefix", failures)
        expect(bool(me_anna_ctl.coerce_text(degraded_result.get("ordinaryTurnConsultDegradedReason"))), "degraded case should surface a non-empty degraded reason", failures)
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
    print("PASS: reply_surface_regression_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
