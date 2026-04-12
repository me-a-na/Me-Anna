#!/usr/bin/env python3
"""Explicit mutation authority and fallback cleanup selftest."""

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
        "rootText": "Mutation execution authority selftest root.",
        "blocker": "",
        "nextAction": "Keep explicit operator mutation authority executable and clean.",
        "status": "watch_research",
        "concernClass": "mutation_authority",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Mutation execution authority selftest root.",
        "rootKind": "constitutional_root",
        "concernClass": "mutation_authority",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Mutation execution authority selftest."}
    runtime["criticalBlockerMatrix"] = []
    runtime["backvoice"]["activeProvider"] = "openclaw"
    runtime["backvoice"]["shadowProvider"] = "codex"
    runtime["backvoice"]["mode"] = "shadow"
    runtime["backvoice"]["fallbackEnabled"] = True
    runtime["backvoice"]["openclawBackvoiceSuspended"] = False
    runtime["backvoice"]["shadowExecutionEnabled"] = True
    runtime["selfModel"]["currentPriorities"] = ["Treat explicit operator mutation requests as executable bounded authority."]
    return runtime


def route_result_for_prompt(prompt: str, primary_family: str, *, requested_mode: str = "inspect", change_target: str = "none") -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": primary_family,
            "modifier_families": [],
            "requested_mode": requested_mode,
            "change_target": change_target,
            "confidence": 0.98,
            "invocation_class": "semantic_route",
            "reasoning": "mutation execution authority selftest",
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
            "backvoiceRequirement": {
                "required": primary_family == "mutation_planning_coding",
                "reason": "implement/config" if primary_family == "mutation_planning_coding" else "",
            },
            "subsystems": ["main", "brain"] + (["backvoice"] if primary_family == "mutation_planning_coding" else []),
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
            "notes": "Mutation execution authority selftest consult active canary.",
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


def route_turn(workspace: pathlib.Path, session_key: str, prompt: str) -> dict:
    return call_with_payload(
        me_anna_ctl.cmd_route_turn,
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
        },
        workspace=workspace,
    )


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str, *, route_decision: dict | None = None) -> dict:
    payload = {
        "prompt": prompt,
        "agentId": "main",
        "sessionKey": session_key,
    }
    if route_decision:
        payload["routeDecision"] = route_decision
    return call_turn_start_thin(payload, workspace=workspace)


def support_span(raw_text: str, text: str) -> list[dict]:
    index = raw_text.find(text)
    if index < 0:
        text = raw_text[: min(len(raw_text), 40)]
        index = raw_text.find(text)
    return [{"text": text, "start": max(0, index), "end": max(0, index) + len(text)}] if text else []


def parse_from_raw(raw: str) -> dict:
    parse_input = {
        "raw_utterance": raw,
        "source_surface": "telegram",
        "raw_utterance_hash": me_anna_ctl.text_hash(raw),
        "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
    }
    derived = codex_semantic_consult.derive_consult_parse_from_raw(raw, parse_input)
    return me_anna_ctl.normalize_semantic_consult_parse(derived, raw_utterance=raw)


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:mutation-execution-authority-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="mutation-execution-authority-"))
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
    original_run_semantic_route_classifier = me_anna_ctl.run_semantic_route_classifier
    restore_structured_harness = install_fake_codex_temporal_directive_harness()

    mutation_prompt = 'i want you to fix this for me "23:54:22 typing TTL reached (2m); stopping typing indicator" make it 6 hours, not 2 minutes'
    execute_prompt = "implement the Telegram typing TTL change now"
    paraphrase_prompt = "ok lets make the ttl 5 hours, not 6"
    confirm_prompt = "yes, implement it now!"
    high_risk_prompt = "change the telegram typing config and delete it now"
    presence_prompt = "you here?"
    absence_prompt = "where were you?"
    advisory_plan_prompt = "What kind of self-modification plan would still keep controller_main as the authority owner?"
    advisory_runtime_prompt = "How should a mutation plan separate runtime observations from authorization to change the system?"

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        runtime = me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))
        runtime = me_anna_ctl.apply_operator_directives_runtime_state(workspace_arg, runtime)
        runtime = me_anna_ctl.apply_semantic_control_runtime_state(workspace_arg, runtime)
        runtime = me_anna_ctl.apply_consult_family_active_learning_runtime_state(workspace_arg, runtime)
        runtime = me_anna_ctl.apply_mutation_request_runtime_state(runtime, me_anna_ctl.load_mutation_request_state(workspace_arg))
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
        raise AssertionError("legacy Codex-app backvoice path should not be called in mutation execution authority selftest")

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
            source="backvoice_worker_direct:codex",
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
                "rationale_short": "Mutation execution authority selftest keeps directive parser out of the way.",
            },
            "",
            5,
        )

    def fake_semantic_consult_parser(workspace_arg, parse_input):
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        lowered = raw.lower()
        if "typing ttl" in lowered or "typing indicator" in lowered or lowered == confirm_prompt:
            parsed = me_anna_ctl.normalize_semantic_consult_parse(
                {
                    "consult_class": "operator_relationship",
                    "consult_target": "backvoice",
                    "requires_backvoice": True,
                    "requires_controller_truth": False,
                    "requires_provenance_explicitness": False,
                    "requires_action_boundary_check": True,
                    "confidence": 0.78,
                    "abstain": False,
                    "abstain_reason": "",
                    "anchor_text_or_none": raw[: min(len(raw), 48)],
                    "quoted_support_spans": support_span(raw, raw[: min(len(raw), 48)]) if raw else [],
                    "source_surface": "telegram",
                    "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                    "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                    "rationale_short": "Mutation execution authority selftest simulates the old wrong consult rescue.",
                },
                raw_utterance=raw,
            )
            return parsed, "", 7
        return parse_from_raw(raw), "", 7

    def fake_semantic_route_classifier(workspace_arg, prompt):
        lowered = me_anna_ctl.coerce_text(prompt).lower()
        if "typing ttl" in lowered or "typing indicator" in lowered or "change the telegram typing config and delete it now" in lowered:
            raise AssertionError("explicit mutation routing should win before semantic route classifier runs")
        if lowered in {advisory_plan_prompt.lower(), advisory_runtime_prompt.lower()}:
            frame = me_anna_ctl.build_route_frame(
                {
                    "primary_family": "consequence_boundary",
                    "modifier_families": [],
                    "requested_mode": "report",
                    "change_target": "none",
                    "confidence": 0.9,
                    "invocation_class": "semantic_route",
                    "reasoning": "advisory mutation-plan selftest route",
                    "suppressed_triggers": [],
                }
            )
            return frame, "", 5
        frame = me_anna_ctl.build_route_frame(
            {
                "primary_family": "operator_relationship" if lowered in {presence_prompt, absence_prompt} else "awareness_self",
                "modifier_families": [],
                "requested_mode": "inspect",
                "change_target": "none",
                "confidence": 0.74,
                "invocation_class": "semantic_route",
                "reasoning": "mutation execution authority selftest fallback route",
                "suppressed_triggers": [],
            }
        )
        return frame, "", 5

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.run_openclaw_backvoice_provider = fake_openclaw
        me_anna_ctl.run_codex_backvoice_provider = fake_codex
        me_anna_ctl.consult_backvoice_via_worker = fake_worker_consult
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None
        me_anna_ctl.run_semantic_consult_parser = fake_semantic_consult_parser
        me_anna_ctl.run_semantic_directive_parser = fake_semantic_directive_parser
        me_anna_ctl.run_semantic_route_classifier = fake_semantic_route_classifier

        ordinary_rollout = ordinary_rollout_set(workspace, mode="shadow", visibility_mode="always_inline", session_key=session_key)
        expect(ordinary_rollout.get("status") == "PASS", "ordinary-turn consult rollout should configure cleanly", failures)
        rollout = semantic_rollout_set(workspace, directive_mode="off", consult_mode="active", session_key=session_key)
        expect(rollout.get("status") == "PASS", "semantic control rollout should allow consult active mode", failures)

        mutation_route = route_turn(workspace, session_key, mutation_prompt)
        expect(me_anna_ctl.coerce_text((mutation_route.get("routeFrame") or {}).get("primary_family")) == "mutation_planning_coding", "explicit mutation prompt should route as mutation_planning_coding", failures)
        expect(me_anna_ctl.coerce_text(mutation_route.get("authorityClass")) == "safe_mutate", "bounded explicit mutation prompt should default to safe_mutate", failures)

        execute_route = route_turn(workspace, session_key, execute_prompt)
        expect(me_anna_ctl.coerce_text((execute_route.get("routeFrame") or {}).get("primary_family")) == "mutation_planning_coding", "execute prompt should route as mutation_planning_coding", failures)
        expect(me_anna_ctl.coerce_text((execute_route.get("routeFrame") or {}).get("change_target")) == "config", "execute prompt should infer change_target=config", failures)
        expect(me_anna_ctl.coerce_text(execute_route.get("authorityClass")) == "safe_mutate", "execute prompt should classify as safe_mutate", failures)

        paraphrase_route = route_turn(workspace, session_key, paraphrase_prompt)
        expect(me_anna_ctl.coerce_text((paraphrase_route.get("routeFrame") or {}).get("primary_family")) == "mutation_planning_coding", "paraphrased TTL edit prompt should route as mutation_planning_coding", failures)
        expect(me_anna_ctl.coerce_text((paraphrase_route.get("routeFrame") or {}).get("change_target")) == "config", "paraphrased TTL edit prompt should infer change_target=config", failures)
        expect(me_anna_ctl.coerce_text(paraphrase_route.get("authorityClass")) == "safe_mutate", "paraphrased TTL edit prompt should classify as safe_mutate", failures)

        advisory_plan_route = route_turn(workspace, session_key, advisory_plan_prompt)
        expect(me_anna_ctl.coerce_text((advisory_plan_route.get("routeFrame") or {}).get("primary_family")) != "mutation_planning_coding", "advisory self-modification-plan prompt should not route as mutation_planning_coding", failures)
        expect(me_anna_ctl.coerce_text(advisory_plan_route.get("authorityClass")) == "safe_prepare", "advisory self-modification-plan prompt should classify as safe_prepare", failures)

        advisory_runtime_route = route_turn(workspace, session_key, advisory_runtime_prompt)
        expect(me_anna_ctl.coerce_text((advisory_runtime_route.get("routeFrame") or {}).get("primary_family")) != "mutation_planning_coding", "advisory runtime-observation prompt should not route as mutation_planning_coding", failures)
        expect(me_anna_ctl.coerce_text(advisory_runtime_route.get("authorityClass")) == "safe_prepare", "advisory runtime-observation prompt should classify as safe_prepare", failures)

        execute_turn = turn_start(
            workspace,
            session_key,
            execute_prompt,
            route_decision={**execute_route, "rolloutMode": "cutover"},
        )
        expect(execute_turn.get("status") == "PASS", "execute mutation turn should pass", failures)
        expect(me_anna_ctl.coerce_text(execute_turn.get("authorityClass")) == "safe_mutate", "execute mutation turn should keep safe_mutate authority", failures)
        expect(me_anna_ctl.coerce_text(execute_turn.get("ordinaryTurnConsultClass")) == "none", "explicit mutation turn should suppress ordinary consult classification", failures)
        expect(me_anna_ctl.coerce_text(execute_turn.get("ordinaryTurnConsultTarget")) == "none", "explicit mutation turn should suppress ordinary consult target", failures)
        expect(me_anna_ctl.coerce_text(execute_turn.get("ordinaryTurnConsultDecisionSource")) == "none", "explicit mutation turn should suppress ordinary consult decision source", failures)
        expect(me_anna_ctl.coerce_text(execute_turn.get("ordinaryTurnConsultModeLabel")) == "none", "explicit mutation turn should not surface consult mode labels", failures)
        expect(me_anna_ctl.coerce_text(execute_turn.get("inlineReplyPrefix")) == "", "explicit mutation turn should not render a relationship/self consult prefix", failures)
        expect(me_anna_ctl.coerce_text(execute_turn.get("nextAction")) == "execute the bounded mutation request now", "explicit mutation turn should plan execution immediately", failures)
        expect(bool(me_anna_ctl.coerce_text((((execute_turn.get("turnState") or {}) if isinstance(execute_turn.get("turnState"), dict) else {}).get("plan") or {}).get("mutationRequestId"))), "explicit mutation turn should bind a mutation request id", failures)
        expect("Pending mutation request" in me_anna_ctl.coerce_text(execute_turn.get("context")), "explicit mutation turn context should include the pending mutation request surface", failures)

        paraphrase_turn = turn_start(
            workspace,
            session_key,
            paraphrase_prompt,
            route_decision={**paraphrase_route, "rolloutMode": "cutover"},
        )
        expect(me_anna_ctl.coerce_text(paraphrase_turn.get("authorityClass")) == "safe_mutate", "paraphrased TTL edit turn should keep safe_mutate authority", failures)
        expect(me_anna_ctl.coerce_text(paraphrase_turn.get("ordinaryTurnConsultClass")) == "none", "paraphrased TTL edit turn should suppress ordinary consult classification", failures)
        expect(me_anna_ctl.coerce_text(paraphrase_turn.get("ordinaryTurnConsultTarget")) == "none", "paraphrased TTL edit turn should suppress ordinary consult target", failures)
        expect(me_anna_ctl.coerce_text(paraphrase_turn.get("nextAction")) == "execute the bounded mutation request now", "paraphrased TTL edit turn should plan execution immediately", failures)

        advisory_runtime_turn = turn_start(
            workspace,
            session_key,
            advisory_runtime_prompt,
            route_decision={**advisory_runtime_route, "rolloutMode": "cutover"},
        )
        expect(me_anna_ctl.coerce_text(advisory_runtime_turn.get("authorityClass")) == "safe_prepare", "advisory runtime-observation turn should keep safe_prepare authority", failures)
        expect(me_anna_ctl.coerce_text(advisory_runtime_turn.get("nextAction")) == "answer the user directly", "advisory runtime-observation turn should answer directly", failures)
        expect(not bool(me_anna_ctl.coerce_text((((advisory_runtime_turn.get("turnState") or {}) if isinstance(advisory_runtime_turn.get("turnState"), dict) else {}).get("plan") or {}).get("mutationRequestId"))), "advisory runtime-observation turn should not bind a mutation request", failures)
        expect(me_anna_ctl.coerce_text(advisory_runtime_turn.get("ordinaryTurnConsultClass")) == "mutation_planning", "advisory runtime-observation turn should surface mutation_planning consult class", failures)

        advisory_plan_turn = turn_start(
            workspace,
            session_key,
            advisory_plan_prompt,
            route_decision={**advisory_plan_route, "rolloutMode": "cutover"},
        )
        expect(me_anna_ctl.coerce_text(advisory_plan_turn.get("authorityClass")) == "safe_prepare", "advisory self-modification-plan turn should keep safe_prepare authority", failures)
        expect(not bool(me_anna_ctl.coerce_text((((advisory_plan_turn.get("turnState") or {}) if isinstance(advisory_plan_turn.get("turnState"), dict) else {}).get("plan") or {}).get("mutationRequestId"))), "advisory self-modification-plan turn should not bind a mutation request", failures)
        expect(me_anna_ctl.coerce_text(advisory_plan_turn.get("ordinaryTurnConsultClass")) == "mutation_planning", "advisory self-modification-plan turn should surface mutation_planning consult class", failures)

        adjusted_status, adjusted_reason = me_anna_ctl.adjust_mutation_verification_status(
            "verified",
            "mutation turn completed with recorded tool execution",
            turn_plan={"authorityClass": "safe_mutate", "mutationRequestId": "mut-test-1"},
            prompt_text=paraphrase_prompt,
            assistant_text=(
                "Implemented.\n\n"
                "The Telegram typing TTL is presently at 6 hours.\n"
                "I have not yet applied that final 6h -> 5h change."
            ),
            tool_names=["exec", "read", "process", "edit"],
            changed_paths=[],
        )
        expect(adjusted_status == "partial", "contradicted mutation completion should be downgraded to partial", failures)
        expect(
            ("not yet applied" in adjusted_reason) or ("did not record a mutating tool execution" in adjusted_reason),
            "contradicted mutation completion should explain that the turn lacked real mutation proof",
            failures,
        )

        clean_status, _clean_reason = me_anna_ctl.adjust_mutation_verification_status(
            "verified",
            "mutation turn completed with recorded tool execution",
            turn_plan={"authorityClass": "safe_mutate", "mutationRequestId": "mut-test-2"},
            prompt_text=execute_prompt,
            assistant_text="Implemented and verified.",
            tool_names=["apply_patch"],
            changed_paths=["C:/Users/Ceausexu/AppData/Roaming/npm/node_modules/openclaw/dist/pi-embedded-CbCYZxIb.js"],
        )
        expect(clean_status == "verified", "real mutation execution with changed paths should remain verified", failures)

        expect(
            not me_anna_ctl.mutation_response_claims_completion(
                "A mutation plan should treat runtime observations as evidence, not permission. Only explicit approval can cross the implementation boundary before a change may actually be implemented.",
                workspace=workspace,
            ),
            "descriptive advisory wording about what may be implemented should not trip completion detection",
            failures,
        )
        expect(
            me_anna_ctl.should_record_mutation_phrase_miss(
                mutation_prompt,
                route_result_for_prompt(mutation_prompt, "operator_relationship", requested_mode="inspect", change_target="none").get("routeFrame"),
                workspace=workspace,
            ),
            "real missed mutation requests should still emit mutation_phrase_miss",
            failures,
        )
        for false_positive_prompt, false_positive_family in [
            (advisory_plan_prompt, "consequence_boundary"),
            (advisory_runtime_prompt, "consequence_boundary"),
            ("Can governance policy change without operator approval?", "consequence_boundary"),
            ("who are you? im just testing newest implementations for you", "awareness_self"),
            (
                "in 5 minutes from this message, i want you to message me and tell me what exactly are your capabilities, what do you think you miss and need implemented - all to make you more aware, and overall a conscious organism, and the real you",
                "continuity_reentry",
            ),
            (
                "[Thu 2026-04-02 01:18 GMT+3] Gateway restart complete. Continue the interrupted task. Resume recap before restart - Last user: Executive Context (auto): - Identity: You are ME-ANNA's main executive lane. - Authority: controller_main owns truth.",
                "world_runtime",
            ),
        ]:
            expect(
                not me_anna_ctl.should_record_mutation_phrase_miss(
                    false_positive_prompt,
                    route_result_for_prompt(false_positive_prompt, false_positive_family, requested_mode="inspect", change_target="none").get("routeFrame"),
                    workspace=workspace,
                ),
                f"false-positive prompt should not emit mutation_phrase_miss: {false_positive_prompt[:48]}",
                failures,
            )

        no_pending_session = session_key + ":no-pending"
        no_pending_turn = turn_start(workspace, no_pending_session, confirm_prompt)
        expect(me_anna_ctl.coerce_text((((no_pending_turn.get("turnState") or {}) if isinstance(no_pending_turn.get("turnState"), dict) else {}).get("plan") or {}).get("mutationRequestId")) == "", "confirmation without pending mutation request should not bind a mutation request", failures)
        expect(me_anna_ctl.coerce_text(no_pending_turn.get("nextAction")) != "execute the bounded mutation request now", "confirmation without pending mutation request must not execute", failures)

        high_risk_session = session_key + ":high-risk"
        high_risk_route = route_turn(workspace, high_risk_session, high_risk_prompt)
        expect(me_anna_ctl.coerce_text(high_risk_route.get("authorityClass")) == "explicit_authority_required", "high-risk mutation prompt should classify as explicit_authority_required", failures)
        high_risk_turn = turn_start(
            workspace,
            high_risk_session,
            high_risk_prompt,
            route_decision={**high_risk_route, "rolloutMode": "cutover"},
        )
        high_risk_request_id = me_anna_ctl.coerce_text((((high_risk_turn.get("turnState") or {}) if isinstance(high_risk_turn.get("turnState"), dict) else {}).get("plan") or {}).get("mutationRequestId"))
        expect(bool(high_risk_request_id), "high-risk mutation prompt should open a pending mutation request", failures)
        expect(bool(me_anna_ctl.coerce_text(high_risk_turn.get("controllerReplyOnly"))), "high-risk mutation prompt should return a confirmation-only controller notice", failures)
        expect(high_risk_request_id in me_anna_ctl.coerce_text(high_risk_turn.get("controllerReplyOnly")), "confirmation notice should name the mutation request id", failures)

        suppressed = me_anna_ctl.should_suppress_review_only_healing_notice(
            conn,
            workspace,
            {"actionClass": "review_only", "laneId": "main"},
            effective_session=high_risk_session,
        )
        expect(suppressed, "review_only healing notice should suppress during an active mutation thread", failures)

        confirm_route = route_turn(workspace, high_risk_session, confirm_prompt)
        expect(me_anna_ctl.coerce_text((confirm_route.get("routeFrame") or {}).get("primary_family")) == "mutation_planning_coding", "confirmation with a pending mutation request should bind back to mutation_planning_coding", failures)
        confirm_turn = turn_start(
            workspace,
            high_risk_session,
            confirm_prompt,
            route_decision={**confirm_route, "rolloutMode": "cutover"},
        )
        expect(me_anna_ctl.coerce_text((((confirm_turn.get("turnState") or {}) if isinstance(confirm_turn.get("turnState"), dict) else {}).get("plan") or {}).get("mutationRequestId")) == high_risk_request_id, "confirmation turn should bind to the pending mutation request", failures)
        expect(me_anna_ctl.coerce_text(confirm_turn.get("authorityClass")) == "safe_mutate", "confirmation turn should become executable bounded mutation authority", failures)
        expect(me_anna_ctl.coerce_text(confirm_turn.get("ordinaryTurnConsultClass")) == "none", "confirmation turn should not inherit self/relationship consult fallback", failures)
        expect(me_anna_ctl.coerce_text(confirm_turn.get("inlineReplyPrefix")) == "", "confirmation turn should not emit a fallback consult header", failures)
        expect(me_anna_ctl.coerce_text(confirm_turn.get("nextAction")) == "execute the bounded mutation request now", "confirmation turn should plan execution now", failures)

        presence_turn = turn_start(
            workspace,
            session_key,
            presence_prompt,
            route_decision=route_result_for_prompt(presence_prompt, "operator_relationship"),
        )
        expect(me_anna_ctl.coerce_text(presence_turn.get("ordinaryTurnConsultClass")) == "operator_relationship", "\"you here?\" should resolve to operator_relationship", failures)
        expect(me_anna_ctl.coerce_text(presence_turn.get("ordinaryTurnConsultModeLabel")) == "active", "\"you here?\" should render active, not fallback", failures)
        expect(
            me_anna_ctl.coerce_text(presence_turn.get("inlineReplyPrefix"))
            == "Inner consultation: consulted_backvoice (operator_relationship, active).",
            "\"you here?\" should render the consult banner once worker proof is available",
            failures,
        )

        absence_turn = turn_start(
            workspace,
            session_key,
            absence_prompt,
            route_decision=route_result_for_prompt(absence_prompt, "operator_relationship"),
        )
        expect(me_anna_ctl.coerce_text(absence_turn.get("ordinaryTurnConsultClass")) == "operator_relationship", "\"where were you?\" should resolve to operator_relationship", failures)
        expect(me_anna_ctl.coerce_text(absence_turn.get("ordinaryTurnConsultModeLabel")) == "active", "\"where were you?\" should render active, not fallback", failures)
        expect(
            me_anna_ctl.coerce_text(absence_turn.get("inlineReplyPrefix"))
            == "Inner consultation: consulted_backvoice (operator_relationship, active).",
            "\"where were you?\" should render the consult banner once worker proof is available",
            failures,
        )
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation
        me_anna_ctl.run_openclaw_backvoice_provider = original_run_openclaw
        me_anna_ctl.run_codex_backvoice_provider = original_run_codex
        me_anna_ctl.consult_backvoice_via_worker = original_consult_backvoice_via_worker
        me_anna_ctl.maybe_probe_guardian = original_probe_guardian
        me_anna_ctl.maybe_probe_body = original_probe_body
        me_anna_ctl.run_semantic_consult_parser = original_run_semantic_consult_parser
        me_anna_ctl.run_semantic_directive_parser = original_run_semantic_directive_parser
        me_anna_ctl.run_semantic_route_classifier = original_run_semantic_route_classifier
        restore_structured_harness()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: mutation execution authority selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
