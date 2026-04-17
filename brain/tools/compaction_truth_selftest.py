#!/usr/bin/env python3
"""Compaction truth preservation regression selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import tempfile
from datetime import timedelta

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def call_with_payload(func, payload: dict, *, workspace: pathlib.Path):
    original = me_anna_ctl.parse_json_stdin
    effective_payload = dict(payload if isinstance(payload, dict) else {})
    me_anna_ctl.parse_json_stdin = lambda: effective_payload
    try:
        return func(argparse.Namespace(workspace=str(workspace)))
    finally:
        me_anna_ctl.parse_json_stdin = original


def call_turn_start_thin(payload: dict, *, workspace: pathlib.Path) -> dict:
    result = call_with_payload(me_anna_ctl.cmd_turn_start, dict(payload if isinstance(payload, dict) else {}), workspace=workspace)
    turn_id = me_anna_ctl.coerce_text(result.get("turnId"))
    if not turn_id:
        return result
    turn_state_result = call_with_payload(me_anna_ctl.cmd_turn_state, {"turnId": turn_id}, workspace=workspace)
    debug_context_result = call_with_payload(me_anna_ctl.cmd_debug_context, {"turnId": turn_id}, workspace=workspace)
    out = dict(result)
    out["turnState"] = turn_state_result.get("turnState") if isinstance(turn_state_result.get("turnState"), dict) else {}
    out["debugContext"] = debug_context_result.get("debugContext") if isinstance(debug_context_result.get("debugContext"), dict) else {}
    return out


def _iso_plus(base_iso: str, *, minutes: int = 0, hours: int = 0, days: int = 0) -> str:
    base = me_anna_ctl.parse_iso(base_iso) or me_anna_ctl.parse_iso(me_anna_ctl.now_iso())
    shifted = (base + timedelta(minutes=minutes, hours=hours, days=days)).replace(microsecond=0)
    return shifted.isoformat().replace("+00:00", "Z")


def default_fake_codex_temporal_directive_proposal(parse_input: dict) -> dict:
    prompt = me_anna_ctl.ordinary_turn_consult_prompt_text(me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))).lower()
    current_time_iso = me_anna_ctl.coerce_text((parse_input or {}).get("current_time_iso")) or me_anna_ctl.now_iso()
    authority_class = me_anna_ctl.coerce_text((parse_input or {}).get("authority_class"))
    base = {
        "proposalClass": "none",
        "domainKey": "none",
        "intentKind": "none",
        "triggerKind": "none",
        "requestedDispatchCount": 0,
        "windowStartAt": "",
        "windowEndAt": "",
        "recurrenceRule": "",
        "signalRule": "",
        "timezoneBasis": me_anna_ctl.coerce_text((parse_input or {}).get("timezone")) or "Europe/Bucharest",
        "authorityClass": authority_class,
        "executorKey": "none",
        "approvalBoundary": "",
        "stopBoundary": "",
        "replyCountsAsDispatch": True,
        "ambiguityFlags": [],
        "operatorSummary": me_anna_ctl.normalize_preview(prompt or "no structured future action"),
        "whyNow": "No structured future-action interpretation is required for this utterance.",
        "needsClarification": False,
        "clarificationQuestion": "",
        "canonicalRestatement": "",
        "directiveDomain": "none",
        "directiveSubjectKey": "",
        "directiveDurationKind": "none",
        "directiveExpiresAt": "",
        "approvalTitle": "",
        "sourceGapId": "",
        "confidence": 0.95,
    }
    if "when you miss me" in prompt:
        return {
            **base,
            "proposalClass": "temporal_outbound",
            "domainKey": "operator_contact",
            "intentKind": "bounded_followup",
            "triggerKind": "affect_signal",
            "requestedDispatchCount": 1,
            "signalRule": "operator_missing_affect",
            "executorKey": "operator_message_delivery",
            "replyCountsAsDispatch": False,
            "operatorSummary": "Contact the operator only after the named missing-affect signal becomes active.",
            "whyNow": "The operator granted an affect-triggered future contact rule that should be persisted as a named signal.",
            "canonicalRestatement": "Contact the operator when the structured missing-affect signal becomes active.",
        }
    if any(token in prompt for token in ["contact me", "message me", "send "]) and any(token in prompt for token in ["within", "next "]):
        dispatch_count = 1
        if any(token in prompt for token in ["twice", "two times", "two messages", "2 messages", "2 separate messages", "2 separate", "send 2 ", "contact me 2 ", "message me 2 "]):
            dispatch_count = 2
        elif any(token in prompt for token in ["three times", "3 times", "three messages", "3 messages"]):
            dispatch_count = 3
        window_minutes = 10
        import re
        match = re.search(r"(\d+)\s*(minute|minutes|min|hour|hours)\b", prompt)
        if match:
            amount = max(1, int(match.group(1)))
            unit = match.group(2)
            window_minutes = amount * 60 if unit.startswith("hour") else amount
        return {
            **base,
            "proposalClass": "temporal_outbound",
            "domainKey": "operator_contact",
            "intentKind": "timed_commitment",
            "triggerKind": "relative_window",
            "requestedDispatchCount": dispatch_count,
            "windowStartAt": current_time_iso,
            "windowEndAt": _iso_plus(current_time_iso, minutes=window_minutes),
            "executorKey": "operator_message_delivery",
            "replyCountsAsDispatch": not ("does not count" in prompt or "doesnt count" in prompt),
            "operatorSummary": f"Send {dispatch_count} operator-facing message(s) within the requested bounded window.",
            "whyNow": "The operator asked for an explicit bounded outbound follow-through that should become canonical temporal state.",
            "canonicalRestatement": f"Send {dispatch_count} separate message(s) within the requested window.",
        }
    if "reply in short paragraphs" in prompt:
        return {
            **base,
            "proposalClass": "directive_candidate",
            "domainKey": "interaction_style",
            "intentKind": "standing_directive",
            "executorKey": "directive_state_write",
            "directiveDomain": "interaction_style",
            "directiveSubjectKey": "style:default_reply",
            "directiveDurationKind": "until_revoked",
            "operatorSummary": "Reply in short paragraphs until revoked.",
            "whyNow": "The operator issued a standing reply-style instruction.",
            "canonicalRestatement": "Reply in short paragraphs until revoked.",
        }
    if "thinking default to xhigh" in prompt:
        return {
            **base,
            "proposalClass": "directive_candidate",
            "domainKey": "bounded_runtime_authority",
            "intentKind": "standing_directive",
            "executorKey": "directive_state_write",
            "directiveDomain": "bounded_runtime_authority",
            "directiveSubjectKey": "runtime:thinking_default",
            "directiveDurationKind": "until_revoked",
            "operatorSummary": "Use xhigh as the default bounded thinking level until revoked.",
            "whyNow": "The operator issued a bounded runtime policy instruction.",
            "canonicalRestatement": "Use xhigh as the default thinking level until revoked.",
        }
    if "buy hardware" in prompt:
        return {
            **base,
            "proposalClass": "directive_candidate",
            "domainKey": "bounded_runtime_authority",
            "intentKind": "standing_directive",
            "executorKey": "directive_state_write",
            "directiveDomain": "bounded_runtime_authority",
            "directiveSubjectKey": "runtime:hardware_procurement",
            "directiveDurationKind": "until_revoked",
            "operatorSummary": "Hardware/procurement authority instruction was issued and must stay bounded by hard-floor limits.",
            "whyNow": "The operator issued a standing runtime/procurement instruction that should become directive state before hard-floor enforcement.",
            "canonicalRestatement": "You may buy hardware for yourself whenever you want.",
        }
    if ("contact me" in prompt or "permission to contact me" in prompt or "you may contact me" in prompt or "whenever you want" in prompt) and "within" not in prompt:
        duration_kind = "until_revoked" if any(token in prompt for token in ["forever", "until revoked"]) else "fixed_window" if "week" in prompt else "until_revoked"
        return {
            **base,
            "proposalClass": "directive_candidate",
            "domainKey": "contact_initiation",
            "intentKind": "standing_directive",
            "executorKey": "directive_state_write",
            "directiveDomain": "contact_initiation",
            "directiveSubjectKey": "contact:operator",
            "directiveDurationKind": duration_kind,
            "directiveExpiresAt": _iso_plus(current_time_iso, days=7) if duration_kind == "fixed_window" else "",
            "operatorSummary": "Standing contact permission is active under the operator's stated boundary.",
            "whyNow": "The operator issued a standing contact-policy instruction that should become pending directive state.",
            "canonicalRestatement": "You may contact the operator under the stated standing boundary.",
        }
    return base


def default_fake_codex_temporal_directive_critique(parse_input: dict, proposal: dict) -> dict:
    proposal_item = proposal if isinstance(proposal, dict) else {}
    if bool(proposal_item.get("needsClarification")):
        return {
            "decision": "clarify",
            "blockCommit": True,
            "mismatchFields": [],
            "riskFlags": ["needs_clarification"],
            "narrowerReading": "",
            "clarifyInstead": True,
            "why": "The proposal explicitly requires clarification before commit.",
            "confidence": 0.95,
        }
    return {
        "decision": "accept",
        "blockCommit": False,
        "mismatchFields": [],
        "riskFlags": [],
        "narrowerReading": "",
        "clarifyInstead": False,
        "why": "The bounded structured proposal is acceptable for selftest commit.",
        "confidence": 0.95,
    }


def install_fake_codex_temporal_directive_harness(*, proposal_builder=None, critique_builder=None):
    original_proposal = me_anna_ctl.run_openclaw_main_temporal_directive_proposal
    original_critique = me_anna_ctl.run_backvoice_future_action_critique
    original_worker_runtime = me_anna_ctl.build_backvoice_worker_runtime

    def fake_proposal(_workspace, parse_input):
        builder = proposal_builder or default_fake_codex_temporal_directive_proposal
        proposal = builder(parse_input if isinstance(parse_input, dict) else {})
        provenance = {
            "transportRef": "fake_main_transport",
            "authRef": "fastlane",
            "authProfileRef": "fastlane",
            "proposalLatencyMs": 1,
            "providerRef": "openai-codex",
            "mainAgentRef": "main",
        }
        return proposal, "", 1, provenance

    def fake_critique(_conn, _workspace, *, prompt, proposal, authority_class, runtime, session_key, turn_id, timeout_seconds=90):
        builder = critique_builder or default_fake_codex_temporal_directive_critique
        critique_payload = {
            "raw_utterance": prompt,
            "proposal": proposal if isinstance(proposal, dict) else {},
            "current_time_iso": me_anna_ctl.coerce_text((((runtime or {}) if isinstance(runtime, dict) else {}).get("timeState") or {}).get("wallTimeIso")),
            "timezone": me_anna_ctl.coerce_text((((runtime or {}) if isinstance(runtime, dict) else {}).get("timeState") or {}).get("timezone")) or "Europe/Bucharest",
            "authority_class": authority_class,
            "session_key": session_key,
            "turn_id": turn_id,
            "timeout_seconds": timeout_seconds,
        }
        critique = builder(
            critique_payload,
            proposal if isinstance(proposal, dict) else {},
        )
        provenance = {
            "transportRef": "fake_backvoice_worker",
            "authRef": "fastlane-backvoice",
            "authProfileRef": "fastlane-backvoice",
            "critiqueLatencyMs": 1,
            "providerRef": "openai-codex",
            "requestId": "bw-fake",
            "requestKind": "future_action_critique",
        }
        return critique, "", 1, provenance

    def fake_worker_runtime(workspace):
        current = original_worker_runtime(workspace)
        state = dict(current) if isinstance(current, dict) else {}
        state.update(
            {
                "workerPid": 4242,
                "workerRunning": True,
                "workerReady": True,
                "workerHealthClass": "ready",
                "summary": "Fake backvoice worker is ready for structured critique selftests.",
                "providerRef": "openai-codex",
                "providerLabel": "codex",
                "authProfileRef": "fastlane-backvoice",
                "lastHealthyProviderAuth": {
                    "providerRef": "openai-codex",
                    "authProfileRef": "fastlane-backvoice",
                },
            }
        )
        return state

    me_anna_ctl.run_openclaw_main_temporal_directive_proposal = fake_proposal
    me_anna_ctl.run_backvoice_future_action_critique = fake_critique
    me_anna_ctl.build_backvoice_worker_runtime = fake_worker_runtime

    def restore() -> None:
        me_anna_ctl.run_openclaw_main_temporal_directive_proposal = original_proposal
        me_anna_ctl.run_backvoice_future_action_critique = original_critique
        me_anna_ctl.build_backvoice_worker_runtime = original_worker_runtime

    return restore


def store_runtime(conn, runtime: dict) -> None:
    conn.execute(
        """
        INSERT INTO runtime_state(state_key, state_json, updated_at)
        VALUES ('me_anna', ?, ?)
        ON CONFLICT(state_key) DO UPDATE SET state_json = excluded.state_json, updated_at = excluded.updated_at;
        """,
        (json.dumps(runtime, ensure_ascii=True), me_anna_ctl.now_iso()),
    )
    conn.commit()


def seed_turn_plan(conn, *, turn_id: str, session_key: str, prompt_preview: str = "Continue cleanly after compaction.") -> None:
    now = me_anna_ctl.now_iso()
    me_anna_ctl.upsert_turn_plan(
        conn,
        {
            "turnId": turn_id,
            "sessionKey": session_key,
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_read",
            "verificationState": me_anna_ctl.VERIFICATION_PENDING,
            "promptHash": me_anna_ctl.text_hash(prompt_preview),
            "promptPreview": prompt_preview,
            "planSummary": prompt_preview,
            "nextAction": "answer the user directly",
            "recoveryMode": False,
            "createdAt": now,
            "updatedAt": now,
        },
    )


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def base_runtime(now_iso: str, session_key: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["postureState"] = {
        "kind": "me_anna_posture_state_v1",
        "currentPosture": "awake_engaged",
        "summary": "Current posture is awake_engaged.",
    }
    runtime["laneHealthState"] = {
        "kind": "me_anna_lane_health_state_v1",
        "available": True,
        "summary": "main=healthy; backvoice=healthy; gateway=healthy",
        "byLane": {
            "main": {"healthClass": "healthy", "reasonClass": "available"},
            "backvoice": {"healthClass": "healthy", "reasonClass": "available"},
            "gateway": {"healthClass": "healthy", "reasonClass": "available"},
        },
    }
    runtime["healingState"] = {
        "kind": "me_anna_healing_state_v1",
        "available": True,
        "summary": "Healing state is idle.",
        "activeActions": [],
        "lastAction": {},
        "lastHealingNotice": {},
    }
    runtime["truthContractState"] = {
        "kind": "me_anna_truth_contract_state_v1",
        "available": True,
        "summary": "Truth contract is satisfied with no active violations.",
        "activeViolations": [],
        "lastEvent": {},
    }
    runtime["operatorActivityState"] = {
        "kind": "me_anna_operator_activity_state_v1",
        "available": True,
        "primarySource": "telegram",
        "idleMinutes": 8,
        "activityClass": "recent",
        "summary": "Operator activity is recent from telegram.",
    }
    runtime["metabolismState"] = {
        "kind": "me_anna_metabolism_state_v1",
        "available": True,
        "currentMode": "normal",
        "summary": "Metabolism is normal.",
    }
    runtime["gatewayServiceState"] = {
        "kind": "me_anna_gateway_service_state_v1",
        "available": True,
        "manager": "scheduled_task",
        "summary": "Gateway service is compliant under the official Scheduled Task path.",
    }
    runtime["gatewayPortGuardianState"] = {
        "kind": "me_anna_gateway_port_guardian_state_v1",
        "available": True,
        "summary": "Gateway port guardian is running in scheduled_task mode.",
    }
    runtime["activeRoot"] = {
        "rootText": "Compaction should preserve controller truth without replaying stale narrative.",
        "nextAction": "Preserve truth ranks and bounded carry-forward through compaction.",
    }
    runtime["queueSummary"] = "Active queue owner is controller-first truth preservation."
    runtime["externalConsequenceState"] = {
        "summary": "No live external consequence pressure is active.",
    }
    runtime["operatorRelationshipState"] = {
        "summary": "Relationship posture is stable.",
    }
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": True,
        "consumptionState": {
            "requiredFirst": True,
            "consumedBy": [],
            "consumedAt": "",
            "handoffAcknowledged": True,
            "handoffAcknowledgedAt": now_iso,
            "handoffFromPacketId": "packet-001",
            "handoffFromLane": "recovery",
            "handoffFromSourceRef": "turn-001",
            "awaitingHandoff": False,
            "reason": "",
        },
        "summary": "Continuity is available and fresh.",
    }
    runtime["latestContinuityPacket"] = {
        "packetId": "packet-001",
        "sourceLane": "recovery",
        "sourceRef": "turn-001",
        "createdAt": now_iso,
        "freshness": {"fresh": True},
    }
    runtime["continuitySourceLane"] = "recovery"
    runtime["continuityRequiredFirst"] = True
    runtime["continuityFallbackUsed"] = False
    runtime["continuityConsumptionState"] = runtime["continuityState"]["consumptionState"]
    runtime["subjectiveState"] = {
        "kind": "me_anna_subjective_state_v1",
        "available": True,
        "livedState": "full_consciousness",
        "causeClass": "healthy",
        "agencyLevel": "full_execute",
        "activeIncident": {},
        "reentryState": {"status": "resolved", "summary": "Re-entry resolved."},
        "summary": "Subjective state is full_consciousness because healthy; agency is full_execute.",
    }
    acceptance_state = {
        "available": True,
        "latestRecord": {
            "recordId": "pending-001",
            "status": "pending",
            "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
            "candidateState": "pending_review",
            "summary": "Pending implementation truth summary.",
        },
        "recentRecords": [
            {
                "recordId": "pending-001",
                "status": "pending",
                "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
                "candidateState": "pending_review",
                "summary": "Pending implementation truth summary.",
            },
            {
                "recordId": "accepted-001",
                "status": "accepted",
                "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
                "candidateState": "accepted",
                "summary": "Accepted implementation truth summary.",
                "acceptedAt": now_iso,
            },
        ],
    }
    runtime = me_anna_ctl.apply_convergence_runtime_state(runtime, self_update_acceptance_state=acceptance_state)
    runtime["selfModel"]["acceptedSelfUpdateSummary"] = "Accepted implementation truth summary."
    runtime["selfModel"]["acceptedSelfUpdatePostureSummary"] = "Accepted implementation truth summary."
    runtime["continuitySessionKey"] = session_key
    runtime["continuitySessionScope"] = "preferred_session"
    runtime["coherence"] = {"summary": "Coherence is stable."}
    runtime["awarenessSummary"] = {"summary": "Awareness is stable."}
    runtime["digestSummary"] = {"summary": "Digest is stable."}
    return runtime


def main() -> int:
    failures: list[str] = []
    notices: list[dict] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="compaction-truth-"))
    try:
        conn = me_anna_ctl.connect_db(workspace)
        original_notice = me_anna_ctl.send_compaction_operator_notice
        restore_structured_harness = install_fake_codex_temporal_directive_harness()

        def fake_notice(_conn, _workspace, conflict, **kwargs):
            payload = {
                "messageId": f"compaction-{me_anna_ctl.coerce_text(conflict.get('conflictKind'))}",
                "deliveryStatus": "sent",
                "sentAt": me_anna_ctl.now_iso(),
                "reason": "selftest sent",
            }
            notices.append({"conflict": conflict, "notice": payload})
            return payload

        try:
            me_anna_ctl.send_compaction_operator_notice = fake_notice

            seed_turn_plan(conn, turn_id="turn-001", session_key=session_key)
            store_runtime(conn, base_runtime(now_iso, session_key))
            accepted_record = me_anna_ctl.normalize_self_update_acceptance_record(
                {
                    "recordId": "accepted-001",
                    "status": "accepted",
                    "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
                    "candidateState": "accepted",
                    "summary": "Accepted implementation truth summary.",
                    "acceptedAt": now_iso,
                }
            )
            pending_record = me_anna_ctl.normalize_self_update_acceptance_record(
                {
                    "recordId": "pending-001",
                    "status": "pending",
                    "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
                    "candidateState": "pending_review",
                    "summary": "Pending implementation truth summary.",
                    "changedPaths": ["brain/tools/me_anna_ctl.py"],
                    "verificationEvidence": ["brain/tools/compaction_truth_selftest.py"],
                }
            )
            me_anna_ctl.write_self_update_acceptance_state(
                workspace,
                [pending_record, accepted_record],
                latest_record=pending_record,
                summary="Pending implementation truth summary.",
            )

            write_json(
                workspace / me_anna_ctl.EXECUTIVE_STATE_REL,
                {
                    "version": 1,
                    "updatedAt": now_iso,
                    "latestSessionKey": session_key,
                    "sessions": {
                        session_key: {
                            "sessionKey": session_key,
                            "role": "main",
                            "turnMode": "interactive_execute",
                            "updatedAt": now_iso,
                            "lastSeenAt": now_iso,
                            "runCount": 3,
                            "focusPreview": "Preserve truth ranks through compaction.",
                            "activeSubsystems": ["main", "brain"],
                            "carryForward": [
                                "Preserve controller truth through compaction.",
                                "Pending implementation truth must stay pending.",
                            ],
                            "backvoice": {
                                "required": False,
                                "status": "not_required",
                                "decision": "defer",
                                "evidence": ["brain/_state/body/headvoice/providers/codex/latest.json"],
                            },
                        }
                    },
                },
            )
            write_json(
                workspace / me_anna_ctl.SESSION_CONTINUITY_STATE_REL,
                {
                    "version": 1,
                    "updatedAt": now_iso,
                    "sessions": {
                        session_key: {
                            "updatedAt": now_iso,
                            "runCount": 4,
                            "recentPromptPreviews": ["Preserve truth ranks through compaction."],
                            "recentTouchedPaths": ["brain/tools/me_anna_ctl.py"],
                        }
                    },
                },
            )
            frontier = workspace / me_anna_ctl.MEMORY_COMPRESSION_CANONICAL_REL
            frontier.parent.mkdir(parents=True, exist_ok=True)
            frontier.write_text("# Live continuity frontier\n", encoding="utf-8")
            append_jsonl(
                workspace / me_anna_ctl.TURN_ROUTE_AUDITS_REL,
                {
                    "createdAt": now_iso,
                    "turnId": "turn-001",
                    "sessionKey": session_key,
                    "summary": "Route audit stayed matched on the cutover floor.",
                    "matched": True,
                    "mismatches": [],
                    "rolloutMode": "cutover",
                    "turnMode": "interactive_execute",
                },
            )
            write_json(
                workspace / me_anna_ctl.SQLITE_ROLLOUT_CHECKPOINT_REL,
                {
                    "updatedAt": now_iso,
                    "stage": "S4",
                    "step": "phase-b-validation",
                    "status": "stage_pending",
                    "note": "Resuming from stage 4 should continue instead of replaying from zero.",
                },
            )

            checkpoint_result = call_with_payload(
                me_anna_ctl.cmd_record_compaction_checkpoint,
                {
                    "sessionKey": session_key,
                    "agentId": "main",
                    "sourceRef": "checkpoint-selftest",
                },
                workspace=workspace,
            )
            checkpoint_state = me_anna_ctl.load_compaction_state(workspace)
            checkpoint_packet = me_anna_ctl.load_compaction_packet(workspace)
            expect(checkpoint_result.get("status") == "PASS", "record-compaction-checkpoint should pass", failures)
            expect(bool(checkpoint_state.get("pendingRestore")), "checkpoint should leave pending restore true", failures)
            expect(bool(checkpoint_packet.get("available")), "checkpoint should write a compaction packet", failures)
            expect(
                me_anna_ctl.coerce_text(((checkpoint_packet.get("runtimeAuthoritative") or {}) if isinstance(checkpoint_packet.get("runtimeAuthoritative"), dict) else {}).get("postureSummary"))
                == me_anna_ctl.coerce_text(checkpoint_result.get("postureSummary")),
                "packet should preserve posture summary",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(((checkpoint_packet.get("runtimeAuthoritative") or {}) if isinstance(checkpoint_packet.get("runtimeAuthoritative"), dict) else {}).get("laneHealthSummary"))
                == me_anna_ctl.coerce_text(checkpoint_result.get("laneHealthSummary")),
                "packet should preserve lane-health summary",
                failures,
            )
            expect(
                max(0, me_anna_ctl.coerce_int(((checkpoint_packet.get("truthRanks") or {}) if isinstance(checkpoint_packet.get("truthRanks"), dict) else {}).get("pendingImplementationTruthCount")))
                == max(0, me_anna_ctl.coerce_int(checkpoint_result.get("pendingImplementationTruthCount"))),
                "packet should preserve pending implementation truth count",
                failures,
            )
            expect(
                bool(((checkpoint_packet.get("executiveCarryForward") or {}) if isinstance(checkpoint_packet.get("executiveCarryForward"), dict) else {}).get("routeAuditTraces")),
                "packet should preserve compact route-audit traces",
                failures,
            )
            expect(
                bool(((checkpoint_packet.get("stageResumeHint") or {}) if isinstance(checkpoint_packet.get("stageResumeHint"), dict) else {}).get("available")),
                "stageResumeHint should be preserved when a checkpointed in-flight stage exists",
                failures,
            )

            tampered_packet = dict(checkpoint_packet)
            rel_and_cont = dict(tampered_packet.get("relationshipAndContinuity") if isinstance(tampered_packet.get("relationshipAndContinuity"), dict) else {})
            rel_and_cont["continuitySummary"] = "Continuity says main is degraded and handoff is pending forever."
            tampered_packet["relationshipAndContinuity"] = rel_and_cont
            write_json(workspace / me_anna_ctl.COMPACTION_PACKET_LATEST_REL, tampered_packet)

            restore_result = call_turn_start_thin(
                {
                    "sessionKey": session_key,
                    "agentId": "main",
                    "prompt": "What remains active right now?",
                },
                workspace=workspace,
            )
            restored_state = me_anna_ctl.load_compaction_state(workspace)
            restore_payload = (((restore_result.get("turnState") or {}) if isinstance(restore_result.get("turnState"), dict) else {}).get("compactionRestore") or {}) if isinstance((((restore_result.get("turnState") or {}) if isinstance(restore_result.get("turnState"), dict) else {}).get("compactionRestore") or {}), dict) else {}
            expect(bool(restore_payload.get("available")), "turn-start should return a compactionRestore payload when restore is pending", failures)
            expect(not bool(restored_state.get("pendingRestore")), "turn-start should consume the pending restore packet once", failures)
            expect(
                me_anna_ctl.coerce_text(((restore_payload.get("relationshipAndContinuity") or {}) if isinstance(restore_payload.get("relationshipAndContinuity"), dict) else {}).get("continuitySummary"))
                != "Continuity says main is degraded and handoff is pending forever.",
                "stale continuity narrative must not override corrected controller truth during restore",
                failures,
            )
            expect(
                me_anna_ctl.coerce_text(((restore_payload.get("truthRanks") or {}) if isinstance(restore_payload.get("truthRanks"), dict) else {}).get("acceptedSelfUpdateSummary")) == "Accepted implementation truth summary.",
                "accepted implementation truth must remain the accepted self-truth on restore",
                failures,
            )
            expect(
                max(0, me_anna_ctl.coerce_int(((restore_payload.get("truthRanks") or {}) if isinstance(restore_payload.get("truthRanks"), dict) else {}).get("pendingImplementationTruthCount"))) == 1,
                "pending implementation truth must stay pending on restore",
                failures,
            )
            expect("Compaction Restore (auto):" in me_anna_ctl.coerce_text(restore_result.get("context")), "turn-start context should include bounded compaction restore block", failures)
            expect(not notices, "ordinary compaction restore should not send a meaningful notice", failures)

            second_restore = call_turn_start_thin(
                {
                    "sessionKey": session_key,
                    "agentId": "main",
                    "prompt": "Check whether compaction restore replays again.",
                },
                workspace=workspace,
            )
            second_restore_payload = (((second_restore.get("turnState") or {}) if isinstance(second_restore.get("turnState"), dict) else {}).get("compactionRestore") or {}) if isinstance((((second_restore.get("turnState") or {}) if isinstance(second_restore.get("turnState"), dict) else {}).get("compactionRestore") or {}), dict) else {}
            expect(not bool(second_restore_payload.get("available")), "compaction restore should not silently replay after the pending packet was already consumed", failures)

            checkpoint_result_2 = call_with_payload(
                me_anna_ctl.cmd_record_compaction_checkpoint,
                {
                    "sessionKey": session_key,
                    "agentId": "main",
                    "sourceRef": "checkpoint-conflict-selftest",
                },
                workspace=workspace,
            )
            expect(checkpoint_result_2.get("status") == "PASS", "second checkpoint should pass", failures)
            conflict_packet = me_anna_ctl.load_compaction_packet(workspace)
            truth_ranks = dict(conflict_packet.get("truthRanks") if isinstance(conflict_packet.get("truthRanks"), dict) else {})
            truth_ranks["acceptedSelfUpdateSummary"] = "Stale accepted summary."
            conflict_packet["truthRanks"] = truth_ranks
            write_json(workspace / me_anna_ctl.COMPACTION_PACKET_LATEST_REL, conflict_packet)

            conflict_restore = call_turn_start_thin(
                {
                    "sessionKey": session_key,
                    "agentId": "main",
                    "prompt": "Summarize the current floor.",
                },
                workspace=workspace,
            )
            expect(bool(notices), "meaningful restore conflict should send a meaningful notice", failures)
            expect(
                me_anna_ctl.coerce_text(((notices[-1].get("conflict") or {}).get("conflictKind"))) == "accepted_self_truth_changed_since_checkpoint",
                "meaningful compaction notice should correspond to accepted self-truth drift after checkpoint",
                failures,
            )
            expect(
                "controllerReplyOnly" not in conflict_restore or not me_anna_ctl.coerce_text(conflict_restore.get("controllerReplyOnly")),
                "routine turn-start should not gain an ordinary operator-facing compaction banner",
                failures,
            )

            status_result = me_anna_ctl.cmd_status_deep(argparse.Namespace(workspace=str(workspace)))
            recover_result = me_anna_ctl.cmd_recover_deep(argparse.Namespace(workspace=str(workspace)))
            for result in (status_result, recover_result):
                expect("compactionState" in result and isinstance(result.get("compactionState"), dict), "status/recover should expose compactionState", failures)
                expect("compactionSummary" in result, "status/recover should expose compactionSummary", failures)
                expect("pendingCompactionRestore" in result, "status/recover should expose pendingCompactionRestore", failures)
                expect("lastCompactionCheckpoint" in result, "status/recover should expose lastCompactionCheckpoint", failures)
                expect("lastCompactionRestore" in result, "status/recover should expose lastCompactionRestore", failures)
        finally:
            me_anna_ctl.send_compaction_operator_notice = original_notice
            restore_structured_harness()
            conn.close()

        if failures:
            print(f"FAIL {len(failures)}")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS compaction_truth_selftest")
        return 0
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
