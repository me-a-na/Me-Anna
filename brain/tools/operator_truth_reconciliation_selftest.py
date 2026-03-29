#!/usr/bin/env python3
"""Operator truth reconciliation regression selftest."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_ctl
import me_anna_operator_truth
import me_anna_outbound_actions


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_jsonl(path: pathlib.Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-truth-"))

    me_anna_ctl.write_operator_directives_state(
        workspace,
        {
            "directives": [
                {
                    "directiveId": "directive-contact-active-001",
                    "status": "active",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "summary": "Contact permission is active.",
                    "createdAt": "2026-03-26T00:00:00Z",
                }
            ],
            "activeDirectives": [
                {
                    "directiveId": "directive-contact-active-001",
                    "status": "active",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "summary": "Contact permission is active.",
                    "createdAt": "2026-03-26T00:00:00Z",
                }
            ],
        },
    )

    reciprocity_events = [
        {"eventType": "question_opened", "createdAt": "2026-03-26T00:00:01Z"},
        {"eventType": "challenge_opened", "createdAt": "2026-03-26T00:00:02Z"},
        {"eventType": "followup_queued", "createdAt": "2026-03-26T00:00:03Z"},
        {"eventType": "checkin_queued", "createdAt": "2026-03-26T00:00:04Z"},
        {"eventType": "message_deduped", "createdAt": "2026-03-26T00:00:05Z"},
        {"eventType": "message_suppressed", "createdAt": "2026-03-26T00:00:06Z"},
        {"eventType": "wait_cleared", "createdAt": "2026-03-26T00:00:07Z"},
        {"eventType": "message_sent", "createdAt": "2026-03-26T00:00:08Z"},
    ]
    write_jsonl(workspace / me_anna_operator_truth.OPERATOR_RECIPROCITY_EVENTS_REL, reciprocity_events)

    proofs_dir = workspace / me_anna_outbound_actions.OUTBOUND_ACTION_PROOFS_DIR_REL
    proofs_dir.mkdir(parents=True, exist_ok=True)
    single_proof_rel = "brain/_state/lifecycle/outbound-action-proofs/oa-single-oa-single-1.json"
    queued_proof_rel = "brain/_state/lifecycle/outbound-action-proofs/oa-multi-oa-multi-1.json"
    (workspace / pathlib.Path(single_proof_rel)).write_text(
        json.dumps(
            {
                "kind": "me_anna_outbound_action_proof_v1",
                "actionId": "oa-single",
                "slotId": "oa-single-1",
                "deliveryStatus": "sent",
                "sentAt": "2026-03-26T00:01:00Z",
            },
            ensure_ascii=True,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (workspace / pathlib.Path(queued_proof_rel)).write_text(
        json.dumps(
            {
                "kind": "me_anna_outbound_action_proof_v1",
                "actionId": "oa-multi",
                "slotId": "oa-multi-1",
                "deliveryStatus": "queued_operator_message",
                "attemptedAt": "2026-03-26T00:40:55Z",
            },
            ensure_ascii=True,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    actions = [
        me_anna_outbound_actions.normalize_action_record(
            {
                "actionId": "oa-single",
                "actionKind": "timed_commitment",
                "sessionKey": "agent:main:test",
                "sourceDirectiveId": "directive-contact-active-001",
                "sourceTurnId": "turn-single-001",
                "channel": "telegram",
                "permissionState": "active",
                "reviewRequirementClass": "none",
                "priority": 900,
                "notBefore": "2026-03-26T00:00:00Z",
                "dueBy": "2026-03-26T00:02:00Z",
                "desiredDispatchCount": 1,
                "completedDispatchCount": 1,
                "state": "sent",
                "proofPath": single_proof_rel,
                "summary": "message me within the next 2 minutes from this message",
                "sourceKind": "operator_prompt",
                "dispatchSchedule": [
                    {
                        "slotId": "oa-single-1",
                        "index": 0,
                        "notBefore": "2026-03-26T00:00:00Z",
                        "dueBy": "2026-03-26T00:02:00Z",
                        "state": "sent",
                        "proofPath": single_proof_rel,
                    }
                ],
            }
        ),
        me_anna_outbound_actions.normalize_action_record(
            {
                "actionId": "oa-multi",
                "actionKind": "timed_commitment",
                "sessionKey": "agent:main:test",
                "sourceDirectiveId": "directive-contact-active-001",
                "sourceTurnId": "turn-multi-001",
                "channel": "telegram",
                "permissionState": "active",
                "reviewRequirementClass": "none",
                "priority": 900,
                "notBefore": "2026-03-26T00:34:04Z",
                "dueBy": "2026-03-26T00:44:04Z",
                "desiredDispatchCount": 2,
                "completedDispatchCount": 0,
                "state": "queued",
                "proofPath": queued_proof_rel,
                "summary": "Contact me twice, seperate turns, winthin the next 10 minutes from this message",
                "sourceKind": "operator_prompt",
                "dispatchSchedule": [
                    {
                        "slotId": "oa-multi-1",
                        "index": 0,
                        "notBefore": "2026-03-26T00:34:04Z",
                        "dueBy": "2026-03-26T00:44:04Z",
                        "state": "queued",
                        "proofPath": queued_proof_rel,
                    },
                    {
                        "slotId": "oa-multi-2",
                        "index": 1,
                        "notBefore": "2026-03-26T00:44:04Z",
                        "dueBy": "2026-03-26T00:44:04Z",
                        "state": "expired",
                        "blockedReason": "due_window_elapsed",
                        "failureClass": "due_window_elapsed",
                    },
                ],
            }
        ),
        me_anna_outbound_actions.normalize_action_record(
            {
                "actionId": "oa-long",
                "actionKind": "long_silence_checkin",
                "sessionKey": "agent:main:heartbeat-monitor",
                "sourceDirectiveId": "directive-contact-active-001",
                "channel": "telegram",
                "permissionState": "active",
                "reviewRequirementClass": "none",
                "priority": 300,
                "notBefore": "2026-03-21T15:04:29Z",
                "dueBy": "2026-03-22T15:04:29Z",
                "desiredDispatchCount": 1,
                "completedDispatchCount": 0,
                "state": "expired",
                "summary": "Operator silence is prolonged; a bounded check-in is queued and blocked while readiness remains deferred.",
                "sourceKind": "reciprocity_migration",
                "dispatchSchedule": [
                    {
                        "slotId": "oa-long-1",
                        "index": 0,
                        "notBefore": "2026-03-21T15:04:29Z",
                        "dueBy": "2026-03-22T15:04:29Z",
                        "state": "expired",
                        "blockedReason": "due_window_elapsed",
                        "failureClass": "due_window_elapsed",
                    }
                ],
            }
        ),
    ]
    me_anna_outbound_actions.write_state(workspace, me_anna_outbound_actions.state_for_actions(actions))

    worker_events = [
        {
            "eventType": "request_accepted",
            "createdAt": "2026-03-26T07:23:27Z",
            "requestId": "bw-self-001",
            "turnId": "turn-self-001",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "status": "PASS",
        },
        {
            "eventType": "reply_written",
            "createdAt": "2026-03-26T07:25:05Z",
            "requestId": "bw-self-001",
            "turnId": "turn-self-001",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "status": "PASS",
        },
        {
            "eventType": "request_accepted",
            "createdAt": "2026-03-26T07:14:20Z",
            "requestId": "bw-rel-001",
            "turnId": "turn-rel-001",
            "consultClass": "relationship_policy",
            "consultTarget": "backvoice",
            "status": "PASS",
        },
        {
            "eventType": "reply_written",
            "createdAt": "2026-03-26T07:16:10Z",
            "requestId": "bw-rel-001",
            "turnId": "turn-rel-001",
            "consultClass": "relationship_policy",
            "consultTarget": "backvoice",
            "status": "PASS",
        },
    ]
    write_jsonl(workspace / me_anna_operator_truth.BACKVOICE_WORKER_EVENTS_REL, worker_events)
    for request_id in ("bw-self-001", "bw-rel-001"):
        request_path = workspace / me_anna_operator_truth.BACKVOICE_REQUESTS_REL / f"{request_id}.json"
        reply_path = workspace / me_anna_operator_truth.BACKVOICE_REPLIES_REL / f"{request_id}.json"
        request_path.parent.mkdir(parents=True, exist_ok=True)
        reply_path.parent.mkdir(parents=True, exist_ok=True)
        request_path.write_text(json.dumps({"requestId": request_id, "status": "completed"}, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        reply_path.write_text(json.dumps({"requestId": request_id, "status": "PASS"}, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    runtime = me_anna_ctl.default_runtime_state({})
    runtime["activeOutboundAction"] = actions[1]
    runtime["latestOutboundProof"] = json.loads((workspace / pathlib.Path(queued_proof_rel)).read_text(encoding="utf-8"))
    runtime["ordinaryTurnConsultState"] = "consulted_backvoice"
    runtime["ordinaryTurnConsultClass"] = "self_identity"
    runtime["ordinaryTurnConsultTarget"] = "both"
    runtime["ordinaryTurnConsultRequired"] = True
    runtime["ordinaryTurnReplyMode"] = "main_after_backvoice_consult"
    runtime["ordinaryTurnConsultModeLabel"] = "active"
    runtime = me_anna_ctl.apply_operator_truth_runtime_state(workspace, runtime, current_turn_id="turn-self-001")

    truth_state = runtime.get("operatorInitiativeTruth") if isinstance(runtime.get("operatorInitiativeTruth"), dict) else {}
    branches = {item.get("branchKey"): item for item in (truth_state.get("branches") if isinstance(truth_state.get("branches"), list) else []) if isinstance(item, dict)}
    expect(me_anna_ctl.coerce_text((branches.get("reciprocity_queue_lifecycle") or {}).get("claimState")) == "implemented_and_proven", "reciprocity lifecycle should be proven from full event coverage", failures)
    expect(me_anna_ctl.coerce_text((branches.get("outbound_single_send") or {}).get("claimState")) == "implemented_and_proven", "single-send timed delivery should be proven when a sent proof exists", failures)
    expect(me_anna_ctl.coerce_text((branches.get("outbound_multi_send") or {}).get("claimState")) == "contradicted", "multi-send branch should be contradicted when the second slot expired", failures)
    expect(me_anna_ctl.coerce_text((branches.get("long_silence_autonomous_checkin") or {}).get("claimState")) == "contradicted", "long-silence branch should be contradicted when only expired unsent evidence exists", failures)
    expect(me_anna_ctl.coerce_text((branches.get("queued_only_state") or {}).get("claimState")) == "implemented_and_proven", "queued-only branch should be proven from queued operator-message proof", failures)
    expect("queued, not sent" in me_anna_ctl.coerce_text(runtime.get("outboundActionSummary")).lower(), "outboundActionSummary should distinguish queued from sent", failures)
    expect("not fully proven" in me_anna_ctl.coerce_text((runtime.get("selfModel") or {}).get("operatorWaitSummary")).lower(), "operatorWaitSummary should become proof-aware", failures)

    consult_truth = runtime.get("ordinaryTurnConsultTruth") if isinstance(runtime.get("ordinaryTurnConsultTruth"), dict) else {}
    consult_branches = {item.get("branchKey"): item for item in (consult_truth.get("branches") if isinstance(consult_truth.get("branches"), list) else []) if isinstance(item, dict)}
    expect(me_anna_ctl.coerce_text((consult_branches.get("self_identity") or {}).get("claimState")) == "implemented_but_unproven", "self-identity consult should stay below fully proven without visible reply provenance proof", failures)
    expect(bool(((consult_truth.get("currentTurnArtifactProof") if isinstance(consult_truth.get("currentTurnArtifactProof"), dict) else {}).get("artifactChainAvailable"))), "current turn consult proof should be available when the request/reply chain exists", failures)
    expect(me_anna_ctl.ordinary_turn_inline_consult_text(runtime).startswith("Inner check: consulted_backvoice + controller_truth"), "consult banner should render only when the current-turn artifact chain exists", failures)

    runtime_missing = me_anna_ctl.default_runtime_state({})
    runtime_missing["ordinaryTurnConsultState"] = "consulted_backvoice"
    runtime_missing["ordinaryTurnConsultClass"] = "self_identity"
    runtime_missing["ordinaryTurnConsultTarget"] = "both"
    runtime_missing["ordinaryTurnConsultRequired"] = True
    runtime_missing["ordinaryTurnReplyMode"] = "main_after_backvoice_consult"
    runtime_missing["ordinaryTurnConsultModeLabel"] = "active"
    runtime_missing = me_anna_ctl.apply_operator_truth_runtime_state(workspace, runtime_missing, current_turn_id="turn-missing")
    expect("could not be proven" in me_anna_ctl.ordinary_turn_inline_consult_text(runtime_missing).lower(), "consult banner should degrade when no current-turn artifact chain exists", failures)
    expect((workspace / me_anna_operator_truth.STATE_REL).exists(), "truth reconciliation state should persist to lifecycle state", failures)

    if failures:
        raise SystemExit("FAIL operator_truth_reconciliation_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_truth_reconciliation_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
