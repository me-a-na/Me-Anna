#!/usr/bin/env python3
"""Controller-first posture/blink regression selftest."""

from __future__ import annotations

import json
import pathlib
import tempfile
from datetime import timedelta

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def load_json(path: pathlib.Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def base_runtime(now_iso: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["mainLifecycle"] = {
        "kind": "me_anna_main_lifecycle_state_v1",
        "lane": "main",
        "available": True,
        "phase": "available",
        "latestEvent": {
            "eventType": "main_turn_started",
            "createdAt": now_iso,
            "turnId": "turn-001",
            "sessionKey": "agent:main:telegram:direct:test",
            "turnMode": "interactive_execute",
            "sourceRef": "turn-001",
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
        "latestEvent": {
            "eventType": "backvoice_provider_confirmed",
            "createdAt": now_iso,
            "sourceRef": "backvoice-001",
        },
        "summary": "Backvoice is available.",
        "activeIncident": {},
    }
    runtime["gatewayLifecycle"] = {
        "kind": "me_anna_gateway_lifecycle_state_v1",
        "available": True,
        "phase": "healthy",
        "latestEvent": {
            "eventType": "gateway_healthy",
            "createdAt": now_iso,
            "sourceRef": "gateway-001",
        },
        "summary": "Gateway is healthy.",
        "activeIncident": {},
    }
    runtime["subjectiveState"] = {
        "kind": "me_anna_subjective_state_v1",
        "available": True,
        "livedState": "full_consciousness",
        "causeClass": "healthy",
        "agencyLevel": "full_execute",
        "activeIncident": {},
        "reentryState": {
            "status": "resolved",
            "summary": "Re-entry resolved.",
        },
        "summary": "Subjective state is full_consciousness because healthy; agency is full_execute.",
    }
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": True,
        "latestPacketId": "packet-001",
        "latestPacketCreatedAt": now_iso,
        "consumptionState": {
            "awaitingHandoff": False,
            "handoffAcknowledged": True,
        },
        "summary": "Continuity is available and fresh.",
    }
    runtime["externalConsequenceState"] = {
        "kind": "me_anna_external_consequence_state_v1",
        "available": True,
        "activeItems": [],
        "summary": "External consequence state is quiet.",
        "lastUpdatedAt": now_iso,
    }
    runtime["selfModel"] = me_anna_ctl.ensure_runtime_defaults(runtime)["selfModel"]
    runtime["awarenessSummary"] = me_anna_ctl.ensure_runtime_defaults(runtime)["awarenessSummary"]
    return runtime


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    now_dt = me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()

    with tempfile.TemporaryDirectory(prefix="posture-blink-") as tmp:
        workspace = pathlib.Path(tmp)
        runtime = base_runtime(now_iso)

        runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, runtime, persist=True)
        posture_state = runtime.get("postureState", {})
        blink_state = runtime.get("blinkState", {})
        expect(posture_state.get("currentPosture") == "awake_engaged", "recent healthy runtime should derive awake_engaged", failures)
        expect(int((blink_state.get("counts24h") or {}).get("operator_blink", 0)) >= 1, "initial operator_blink missing", failures)

        unchanged_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, runtime, persist=True)
        unchanged_counts = (unchanged_runtime.get("blinkState") or {}).get("counts24h", {})
        expect(
            int(unchanged_counts.get("operator_blink", 0)) == int((blink_state.get("counts24h") or {}).get("operator_blink", 0)),
            "identical state should not duplicate operator_blink",
            failures,
        )

        continuity_runtime = base_runtime(now_iso)
        continuity_runtime["continuityState"]["latestPacketId"] = "packet-002"
        continuity_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, continuity_runtime, persist=True)
        continuity_counts = (continuity_runtime.get("blinkState") or {}).get("counts24h", {})
        expect(int(continuity_counts.get("continuity_blink", 0)) >= 1, "continuity packet change should emit continuity_blink", failures)

        guardian_runtime = base_runtime(now_iso)
        guardian_runtime["gatewayLifecycle"]["latestEvent"] = {
            "eventType": "gateway_restarted",
            "createdAt": me_anna_ctl.now_iso(),
            "sourceRef": "gateway-002",
        }
        guardian_runtime["gatewayLifecycle"]["summary"] = "Gateway restarted."
        guardian_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, guardian_runtime, persist=True)
        guardian_counts = (guardian_runtime.get("blinkState") or {}).get("counts24h", {})
        expect(int(guardian_counts.get("guardian_blink", 0)) >= 1, "gateway lifecycle change should emit guardian_blink", failures)

        recovering_runtime = base_runtime(now_iso)
        recovering_runtime["subjectiveState"]["livedState"] = "reentry_confusion"
        recovering_runtime["subjectiveState"]["causeClass"] = "healthy"
        recovering_runtime["subjectiveState"]["reentryState"] = {
            "status": "pending",
            "summary": "Re-entry assessment is pending for main.",
        }
        recovering_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
        recovering_runtime["mainLifecycle"]["phase"] = "awaiting_handoff"
        recovering_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, recovering_runtime, persist=True)
        recovering_posture = recovering_runtime.get("postureState", {})
        runtime_counts = (recovering_runtime.get("blinkState") or {}).get("counts24h", {})
        expect(recovering_posture.get("currentPosture") == "reentry_recovering", "reentry_confusion + awaiting_handoff should derive reentry_recovering", failures)
        expect(int(runtime_counts.get("runtime_blink", 0)) >= 1, "runtime lifecycle change should emit runtime_blink", failures)

        stale_reentry_requested_at = (now_dt - timedelta(hours=3)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        write_json(
            workspace / me_anna_ctl.SUBJECTIVE_STATE_REL,
            {
                "kind": "me_anna_subjective_state_v1",
                "available": True,
                "livedState": "reentry_confusion",
                "causeClass": "healthy",
                "agencyLevel": "bounded_execute",
                "activeIncident": {
                    "summary": "Re-entry assessment is pending for main.",
                    "createdAt": stale_reentry_requested_at,
                    "source": "reentry",
                    "incidentId": "main:test-stale-reentry",
                },
                "reentryState": {
                    "status": "pending",
                    "assessmentRequiredFor": "main",
                    "incidentId": "main:test-stale-reentry",
                    "requestedAt": stale_reentry_requested_at,
                    "pendingAction": "answer the user directly",
                    "summary": "Re-entry assessment is pending for main.",
                },
                "summary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute.",
                "lastUpdatedAt": stale_reentry_requested_at,
            },
        )
        healthy_runtime = base_runtime(now_iso)
        healthy_runtime["latestContinuityPacket"] = {
            "packetId": "packet-stable-001",
            "createdAt": now_iso,
        }
        healthy_runtime["continuityFreshness"] = {
            "fresh": True,
            "ageMinutes": 0,
            "ttlMinutes": 240,
            "expired": False,
            "reason": "fresh continuity packet",
            "evaluatedAt": now_iso,
        }
        refreshed_subjective = me_anna_ctl.refresh_subjective_state(workspace, healthy_runtime, persist=True)
        refreshed_reentry = refreshed_subjective.get("reentryState", {}) if isinstance(refreshed_subjective.get("reentryState"), dict) else {}
        expect(refreshed_reentry.get("status") == "resolved", "stale pending reentry should auto-resolve once recovery is healthy", failures)
        expect(refreshed_reentry.get("decision") == "not_applicable", "auto-resolved stale reentry should mark not_applicable decision", failures)
        expect(refreshed_subjective.get("livedState") == "full_consciousness", "auto-resolved stale reentry should stop forcing reentry_confusion", failures)

        live_turn_requested_at = (now_dt - timedelta(minutes=5)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        write_json(
            workspace / me_anna_ctl.SUBJECTIVE_STATE_REL,
            {
                "kind": "me_anna_subjective_state_v1",
                "available": True,
                "livedState": "reentry_confusion",
                "causeClass": "healthy",
                "agencyLevel": "bounded_execute",
                "activeIncident": {
                    "summary": "Re-entry assessment is pending for main.",
                    "createdAt": live_turn_requested_at,
                    "source": "reentry",
                    "incidentId": "main:test-live-turn-reentry",
                },
                "reentryState": {
                    "status": "pending",
                    "assessmentRequiredFor": "main",
                    "incidentId": "main:test-live-turn-reentry",
                    "requestedAt": live_turn_requested_at,
                    "pendingAction": "reply with the controller notice only",
                    "summary": "Re-entry assessment is pending for main.",
                },
                "summary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute.",
                "lastUpdatedAt": live_turn_requested_at,
            },
        )
        live_turn_runtime = base_runtime(now_iso)
        live_turn_runtime["mainLifecycle"]["phase"] = "turn_active"
        live_turn_runtime["mainLifecycle"]["lastTurnStartedAt"] = (
            now_dt - timedelta(minutes=8)
        ).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        live_turn_runtime["latestContinuityPacket"] = {
            "packetId": "packet-live-turn-001",
            "createdAt": now_iso,
        }
        live_turn_runtime["continuityFreshness"] = {
            "fresh": True,
            "ageMinutes": 0,
            "ttlMinutes": 240,
            "expired": False,
            "reason": "fresh continuity packet",
            "evaluatedAt": now_iso,
        }
        live_turn_runtime["gatewayLifecycle"]["latestRecovery"] = {
            "createdAt": now_iso,
            "summary": "Gateway recovered on port 18790.",
        }
        live_turn_subjective = me_anna_ctl.refresh_subjective_state(workspace, live_turn_runtime, persist=True)
        live_turn_reentry = live_turn_subjective.get("reentryState", {}) if isinstance(live_turn_subjective.get("reentryState"), dict) else {}
        expect(
            live_turn_reentry.get("status") == "resolved",
            "pending reentry should auto-resolve once a healthy main turn is already active after gateway recovery",
            failures,
        )
        expect(
            live_turn_subjective.get("livedState") == "full_consciousness",
            "live main turn recovery should stop forcing reentry_confusion",
            failures,
        )

        write_json(
            workspace / me_anna_ctl.SUBJECTIVE_STATE_REL,
            {
                "kind": "me_anna_subjective_state_v1",
                "available": True,
                "livedState": "motor_impaired",
                "causeClass": "gateway_down",
                "agencyLevel": "recovery_only",
                "activeIncident": {
                    "summary": "Gateway was down.",
                    "createdAt": stale_reentry_requested_at,
                    "source": "gateway",
                },
                "reentryState": {
                    "status": "resolved",
                    "summary": "Re-entry resolved.",
                },
                "summary": "Subjective state is motor_impaired because gateway_down; agency is recovery_only.",
                "lastUpdatedAt": stale_reentry_requested_at,
            },
        )
        immediate_recovery_runtime = base_runtime(now_iso)
        immediate_recovery_runtime["mainLifecycle"]["phase"] = "turn_active"
        immediate_recovery_runtime["mainLifecycle"]["lastTurnStartedAt"] = now_iso
        immediate_recovery_runtime["gatewayLifecycle"]["latestRecovery"] = {
            "createdAt": now_iso,
            "summary": "Gateway recovered on port 18790.",
        }
        immediate_recovery_subjective = me_anna_ctl.refresh_subjective_state(workspace, immediate_recovery_runtime, persist=True)
        immediate_reentry = immediate_recovery_subjective.get("reentryState", {}) if isinstance(immediate_recovery_subjective.get("reentryState"), dict) else {}
        expect(
            immediate_reentry.get("status") == "resolved",
            "healthy active main turn should immediately resolve newly opened gateway-recovery reentry",
            failures,
        )
        expect(
            immediate_recovery_subjective.get("livedState") == "full_consciousness",
            "healthy active main turn should prevent fresh reentry_confusion during gateway recovery",
            failures,
        )

        idle_runtime = base_runtime(now_iso)
        stale_iso = (now_dt - timedelta(minutes=45)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        idle_runtime["mainLifecycle"]["latestEvent"]["createdAt"] = stale_iso
        idle_runtime["mainLifecycle"]["lastTurnStartedAt"] = stale_iso
        idle_runtime["mainLifecycle"]["lastTurnEndedAt"] = stale_iso
        idle_runtime["mainLifecycle"]["lastVerifiedTurnAt"] = stale_iso
        idle_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, idle_runtime, persist=True)
        idle_posture = idle_runtime.get("postureState", {})
        idle_counts = (idle_runtime.get("blinkState") or {}).get("counts24h", {})
        expect(idle_posture.get("currentPosture") == "idle_wait", "stale quiet runtime should derive idle_wait", failures)
        expect(int(idle_counts.get("idle_review_blink", 0)) >= 1, "idle posture transition should emit idle_review_blink", failures)
        expect(idle_posture.get("currentPosture") != "sleep_hibernating", "sleep_hibernating must stay inactive in tranche one", failures)

        consequence_runtime = base_runtime(now_iso)
        consequence_runtime["externalConsequenceState"]["activeItems"] = [
            {"effectClass": "operator_message_delivery", "sourceId": "msg-001", "status": "active"}
        ]
        consequence_runtime["externalConsequenceState"]["summary"] = "External consequence state is tracking 1 active effect."
        consequence_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, consequence_runtime, persist=True)
        consequence_counts = (consequence_runtime.get("blinkState") or {}).get("counts24h", {})
        expect(int(consequence_counts.get("consequence_blink", 0)) >= 1, "consequence change should emit consequence_blink", failures)

        posture_file = load_json(workspace / me_anna_ctl.POSTURE_STATE_REL)
        blink_file = load_json(workspace / me_anna_ctl.BLINK_STATE_REL)
        expect(bool(posture_file.get("currentPosture")), "posture-state.json missing currentPosture", failures)
        expect("postureState" in me_anna_ctl.lifecycle_surface_payload(idle_runtime), "lifecycle surface missing postureState", failures)
        expect("blinkState" in me_anna_ctl.lifecycle_surface_payload(idle_runtime), "lifecycle surface missing blinkState", failures)
        expect(bool(blink_file.get("summary")), "blink-state.json missing summary", failures)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS posture_blink_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
