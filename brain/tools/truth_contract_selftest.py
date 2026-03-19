#!/usr/bin/env python3
"""Truth contract regression selftest."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def base_runtime(now_iso: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["mainLifecycle"] = {
        "kind": "me_anna_main_lifecycle_state_v1",
        "lane": "main",
        "available": True,
        "phase": "available",
        "latestEvent": {
            "eventType": "main_verified_turn",
            "createdAt": now_iso,
            "turnId": "turn-001",
            "sourceRef": "turn-001",
            "sessionKey": "agent:main:telegram:direct:test",
        },
        "lastTurnStartedAt": now_iso,
        "lastTurnEndedAt": now_iso,
        "lastVerifiedTurnAt": now_iso,
        "summary": "Main is available.",
        "activeIncident": {},
    }
    runtime["backvoiceLifecycle"] = {
        "kind": "me_anna_backvoice_lifecycle_state_v1",
        "lane": "backvoice",
        "available": True,
        "phase": "available",
        "latestEvent": {"eventType": "backvoice_provider_confirmed", "createdAt": now_iso, "sourceRef": "backvoice-001"},
        "summary": "Backvoice is available.",
        "activeIncident": {},
    }
    runtime["gatewayLifecycle"] = {
        "kind": "me_anna_gateway_lifecycle_state_v1",
        "available": True,
        "phase": "healthy",
        "latestEvent": {"eventType": "gateway_healthy", "createdAt": now_iso, "sourceRef": "gateway-001"},
        "summary": "Gateway is healthy.",
        "activeIncident": {},
    }
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": True,
        "sourceLane": "recovery",
        "latestPacketId": "packet-001",
        "latestPacketCreatedAt": now_iso,
        "consumptionState": {
            "requiredFirst": True,
            "consumedBy": [],
            "consumedAt": "",
            "handoffAcknowledged": False,
            "handoffAcknowledgedAt": "",
            "handoffFromPacketId": "",
            "handoffFromLane": "",
            "handoffFromSourceRef": "",
            "awaitingHandoff": False,
            "reason": "",
        },
        "summary": "Continuity is available and fresh.",
    }
    runtime["latestContinuityPacket"] = {
        "packetId": "packet-001",
        "sourceLane": "recovery",
        "sourceRef": "turn-recovery-001",
        "createdAt": now_iso,
        "freshness": {"fresh": True},
    }
    runtime["continuitySourceLane"] = "recovery"
    runtime["continuityRequiredFirst"] = True
    runtime["continuityFallbackUsed"] = False
    runtime["continuityConsumptionState"] = {
        "requiredFirst": True,
        "consumedBy": [],
        "consumedAt": "",
        "handoffAcknowledged": False,
        "handoffAcknowledgedAt": "",
        "handoffFromPacketId": "",
        "handoffFromLane": "",
        "handoffFromSourceRef": "",
        "awaitingHandoff": False,
        "reason": "",
    }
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
    runtime["selfModel"] = me_anna_ctl.ensure_runtime_defaults(runtime)["selfModel"]
    runtime["awarenessSummary"] = me_anna_ctl.ensure_runtime_defaults(runtime)["awarenessSummary"]
    runtime["digestSummary"] = me_anna_ctl.ensure_runtime_defaults(runtime)["digestSummary"]
    return runtime


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="truth-contract-"))
    try:
        conn = me_anna_ctl.connect_db(workspace)
        original_notice = me_anna_ctl.send_truth_contract_operator_notice
        notices: list[dict] = []

        def fake_notice(_conn, _workspace, violation, **kwargs):
            payload = {
                "messageId": f"truth-{me_anna_ctl.coerce_text(violation.get('ruleId'))}",
                "deliveryStatus": "sent",
                "sentAt": me_anna_ctl.now_iso(),
                "reason": "selftest sent",
            }
            notices.append({"violation": violation, "notice": payload})
            return payload

        try:
            me_anna_ctl.send_truth_contract_operator_notice = fake_notice

            ack_runtime = base_runtime(now_iso)
            ack_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            ack_runtime["continuityState"]["consumptionState"]["handoffAcknowledged"] = True
            ack_runtime["continuityConsumptionState"]["awaitingHandoff"] = True
            ack_runtime["continuityConsumptionState"]["handoffAcknowledged"] = True
            corrected_ack = me_anna_ctl.refresh_truth_contract_runtime(
                conn,
                workspace,
                ack_runtime,
                persist=True,
                source_ref="ack-selftest",
                notify_meaningful=True,
                session_key="agent:main:telegram:direct:test",
            )
            expect(
                not bool(((corrected_ack.get("continuityState") or {}).get("consumptionState") or {}).get("awaitingHandoff")),
                "acknowledged handoff should clear stale awaitingHandoff",
                failures,
            )
            expect(not notices, "ordinary internal continuity correction should not send operator notice", failures)

            later_runtime = base_runtime(now_iso)
            old_iso = (
                (me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()) - me_anna_ctl.timedelta(minutes=30)
            ).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            later_runtime["latestContinuityPacket"]["createdAt"] = old_iso
            later_runtime["continuityState"]["latestPacketCreatedAt"] = old_iso
            later_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            later_runtime["continuityConsumptionState"]["awaitingHandoff"] = True
            later_runtime["mainLifecycle"]["lastTurnEndedAt"] = now_iso
            later_runtime["mainLifecycle"]["lastVerifiedTurnAt"] = now_iso
            later_runtime["mainLifecycle"]["latestEvent"]["sourceRef"] = "later-main-turn"
            corrected_later = me_anna_ctl.refresh_truth_contract_runtime(
                conn,
                workspace,
                later_runtime,
                persist=True,
                source_ref="later-main-selftest",
                notify_meaningful=True,
                session_key="agent:main:telegram:direct:test",
            )
            expect(
                not bool(((corrected_later.get("continuityState") or {}).get("consumptionState") or {}).get("awaitingHandoff")),
                "later main turn should clear stale recovery-origin handoff debt",
                failures,
            )

            live_runtime = base_runtime(now_iso)
            live_runtime["mainLifecycle"]["phase"] = "awaiting_handoff"
            live_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            live_runtime["continuityConsumptionState"]["awaitingHandoff"] = True
            live_runtime["latestContinuityPacket"]["sourceRef"] = "turn-001"
            checked_live = me_anna_ctl.refresh_truth_contract_runtime(
                conn,
                workspace,
                live_runtime,
                persist=True,
                source_ref="live-handoff-selftest",
                notify_meaningful=True,
                session_key="agent:main:telegram:direct:test",
            )
            expected_lane = me_anna_ctl.derive_lane_health_state(checked_live, None, now_at=now_iso)
            main_lane = ((expected_lane.get("byLane") or {}) if isinstance(expected_lane.get("byLane"), dict) else {}).get("main", {})
            expect(me_anna_ctl.coerce_text(main_lane.get("healthClass")) == "degraded", "truly live handoff should still leave main degraded", failures)
            expect(me_anna_ctl.coerce_text(main_lane.get("healthClass")) != "unavailable", "truly live handoff must not make main unavailable", failures)

            pending_runtime = base_runtime(now_iso)
            pending_runtime["selfUpdateAcceptanceState"] = {
                "available": True,
                "latestRecord": {
                    "recordId": "pending-001",
                    "status": "pending",
                    "promotionKind": "implementation_truth",
                    "candidateState": "pending_review",
                    "summary": "Pending implementation truth summary.",
                },
                "recentRecords": [
                    {
                        "recordId": "pending-001",
                        "status": "pending",
                        "promotionKind": "implementation_truth",
                        "candidateState": "pending_review",
                        "summary": "Pending implementation truth summary.",
                    }
                ],
            }
            pending_runtime["selfModel"]["acceptedSelfUpdateSummary"] = "Pending implementation truth summary."
            pending_runtime["selfModel"]["acceptedSelfUpdatePostureSummary"] = "Pending implementation truth summary."
            corrected_pending = me_anna_ctl.refresh_truth_contract_runtime(
                conn,
                workspace,
                pending_runtime,
                persist=True,
                source_ref="pending-promotable-selftest",
                notify_meaningful=True,
                session_key="agent:main:telegram:direct:test",
            )
            expect(
                me_anna_ctl.coerce_text(((corrected_pending.get("selfModel") or {}).get("acceptedSelfUpdateSummary"))) == "",
                "pending implementation truth must not populate accepted self-truth",
                failures,
            )
            expect(bool(notices), "blocked higher-rank truth change should send a meaningful notice", failures)
            expect(
                me_anna_ctl.coerce_text(((notices[-1].get("violation") or {}).get("ruleId"))) == "pending_impl_truth_cannot_feed_accepted_self_truth",
                "meaningful notice should correspond to the blocked promotion rule",
                failures,
            )

            accepted_runtime = base_runtime(now_iso)
            accepted_runtime["selfUpdateAcceptanceState"] = {
                "available": True,
                "latestRecord": {
                    "recordId": "accepted-001",
                    "status": "accepted",
                    "promotionKind": "implementation_truth",
                    "candidateState": "accepted",
                    "summary": "Accepted implementation truth summary.",
                },
                "recentRecords": [
                    {
                        "recordId": "accepted-001",
                        "status": "accepted",
                        "promotionKind": "implementation_truth",
                        "candidateState": "accepted",
                        "summary": "Accepted implementation truth summary.",
                    }
                ],
            }
            accepted_runtime["selfModel"]["acceptedSelfUpdateSummary"] = "Accepted implementation truth summary."
            accepted_runtime["selfModel"]["acceptedSelfUpdatePostureSummary"] = "Accepted implementation truth summary."
            corrected_accepted = me_anna_ctl.refresh_truth_contract_runtime(
                conn,
                workspace,
                accepted_runtime,
                persist=True,
                source_ref="accepted-promoted-selftest",
                notify_meaningful=True,
                session_key="agent:main:telegram:direct:test",
            )
            expect(
                me_anna_ctl.coerce_text(((corrected_accepted.get("selfModel") or {}).get("acceptedSelfUpdateSummary"))) == "Accepted implementation truth summary.",
                "accepted implementation truth should still populate accepted self-truth",
                failures,
            )

            truth_state_path = workspace / me_anna_ctl.TRUTH_CONTRACT_STATE_REL
            truth_events_path = workspace / me_anna_ctl.TRUTH_CONTRACT_EVENTS_REL
            expect(truth_state_path.exists(), "truth-contract-state.json should persist", failures)
            expect(truth_events_path.exists(), "truth-contract-events.jsonl should persist", failures)

            lifecycle_payload = me_anna_ctl.lifecycle_surface_payload(corrected_pending)
            expect("truthContractState" in lifecycle_payload and isinstance(lifecycle_payload.get("truthContractState"), dict), "lifecycle surface should expose truthContractState", failures)
            expect("truthContractSummary" in lifecycle_payload, "lifecycle surface should expose truthContractSummary", failures)
            expect("activeTruthViolations" in lifecycle_payload, "lifecycle surface should expose activeTruthViolations", failures)
            expect("lastTruthContractEvent" in lifecycle_payload, "lifecycle surface should expose lastTruthContractEvent", failures)

            rendered = me_anna_ctl.render_turn_context(
                {
                    "turnMode": "interactive_execute",
                    "authorityClass": "safe_read",
                    "verificationState": "pending",
                    "planSummary": "hello",
                    "nextAction": "answer the user directly",
                },
                [],
                [],
                {},
                corrected_pending.get("selfModel") if isinstance(corrected_pending.get("selfModel"), dict) else {},
                [],
                [],
                runtime=corrected_pending,
                route_result={},
            )
            expect("truth contract" not in rendered.lower(), "prompt renderer should not gain direct truth-contract prompt lines in tranche one", failures)
        finally:
            me_anna_ctl.send_truth_contract_operator_notice = original_notice
            conn.close()

        if failures:
            print(f"FAIL {len(failures)}")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS truth_contract_selftest")
        return 0
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
