#!/usr/bin/env python3
"""Runtime hygiene + packaged awareness proof closure selftest."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_ctl_core
import me_anna_internal_events


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="runtime-hygiene-awareness-"))
    (workspace / "brain" / "_state").mkdir(parents=True, exist_ok=True)
    conn = me_anna_ctl_core.connect_db(workspace)
    try:
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_GUARDIAN_STATE_REL,
            {
                "guardianPid": 17504,
                "guardianRunning": True,
                "lastPassAt": "2026-03-29T23:26:49Z",
                "lastDecision": "daemon_healthy_no_restart",
                "lastSpawnedDaemonPid": 0,
                "lockState": {
                    "lockPid": 17504,
                    "active": True,
                    "stale": False,
                    "acquiredAt": "2026-03-29T23:26:49Z",
                },
                "startupMode": "scheduled_task",
                "summary": "Controller daemon guardian is running and daemon is ready.",
                "lastUpdatedAt": "2026-03-29T23:26:49Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_GUARDIAN_LOCK_REL,
            {
                "pid": 17504,
                "acquiredAt": "2026-03-29T23:26:49Z",
                "workspace": str(workspace),
                "taskName": me_anna_ctl_core.CONTROLLER_DAEMON_STARTUP_TASK_NAME,
            },
        )
        guardian_runtime = me_anna_ctl_core.build_controller_guardian_runtime(workspace)
        expect(bool(guardian_runtime.get("stale")), "controller guardian runtime should mark stale lock residue as stale when no live guardian exists", failures)
        expect(bool(((guardian_runtime.get("lockState") or {}) if isinstance(guardian_runtime.get("lockState"), dict) else {}).get("stale")), "controller guardian lockState should expose stale lock truth", failures)
        expect(not bool(guardian_runtime.get("running")), "controller guardian runtime should not claim a running guardian when none is visible", failures)

        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_PROBE_STATE_REL,
            {
                "probePid": 0,
                "probeKind": "gateway_health",
                "startedAt": "2026-03-30T04:00:00Z",
                "deadlineAt": "2026-03-30T04:00:20Z",
                "timedOut": True,
                "lastExitCode": -1,
                "lastDurationMs": 20012,
                "summary": "Backvoice gateway probe timed out and was reaped.",
                "lastUpdatedAt": "2026-03-30T04:00:20Z",
            },
        )
        probe_runtime = me_anna_ctl_core.build_backvoice_gateway_probe_runtime(workspace)
        expect(bool(probe_runtime.get("timedOut")), "backvoice gateway probe runtime should expose timed-out probe state", failures)
        expect(int(probe_runtime.get("lastDurationMs") or 0) == 20012, "backvoice gateway probe runtime should preserve duration", failures)

        operator_surface = {
            "title": "I noticed a recurring handling problem",
            "message": "I noticed a recurring problem in how I handled one of your requests.",
            "whyNow": "This matters because the same route mistake can keep recurring until it is reviewed.",
            "boundedNextAction": "I opened a bounded learning candidate for review.",
            "stopBoundary": "This is a handling notice, not an authority-widening claim.",
            "voiceClass": "me_anna_first_person",
            "packagingState": "ready",
            "packagingSource": "controller_deterministic_template_v1",
        }
        direct_notice = me_anna_ctl_core.emit_11d_operator_notice(
            conn,
            workspace,
            title="11D candidate: reply_surface_overlay",
            message="Outbound action miss: raw internal summary",
            why_now="raw why now",
            next_action="raw next action",
            origin_class="operator",
            visibility_class="operator_visible",
            origin_ref="proof-direct",
            operator_surface=operator_surface,
            awareness_source_class="11d_candidate",
        )
        internal_state = me_anna_internal_events.load_state(workspace)
        queue_item = {
            "queueId": "q-awareness-proof",
            "reflectionId": "ref-awareness-proof",
            "sessionKey": "agent:main:test",
            "mode": "implementation_awareness_review",
            "title": operator_surface["title"],
            "summary": "raw internal implementation awareness summary",
            "packetId": "",
            "scratchPath": "",
            "originClass": "system",
            "visibilityClass": "internal_only",
            "originRef": "awdelta-proof",
            "detail": {
                "implementationAwarenessDeltaId": "awdelta-proof",
                "awarenessSourceClass": "implementation_truth",
                "operatorSurfaceCandidate": True,
                "operatorSurface": operator_surface,
                "operatorTitleHint": operator_surface["title"],
                "operatorSummaryHint": operator_surface["message"],
                "whyNowHint": operator_surface["whyNow"],
                "boundedNextActionHint": operator_surface["boundedNextAction"],
                "stopBoundaryHint": operator_surface["stopBoundary"],
            },
        }
        awareness_message = me_anna_ctl_core.create_operator_message(
            conn,
            workspace,
            queue_item,
            "important",
            operator_surface["title"],
            operator_surface["message"],
            operator_surface["whyNow"],
            operator_surface["boundedNextAction"],
            "telegram",
            "",
            "",
            [],
        )
        recent = me_anna_ctl_core.recent_operator_messages(conn, limit=6, include_synthetic=False)
        rows = recent.get("recent") if isinstance(recent.get("recent"), list) else []
        direct_row = next((item for item in rows if str(item.get("messageId") or "") == str(direct_notice.get("messageId") or "")), {})
        awareness_row = next((item for item in rows if str(item.get("messageId") or "") == str(awareness_message.get("messageId") or "")), {})
        expect(str(direct_notice.get("deliveryStatus") or "") == "suppressed", "direct 11D notice should be suppressed into an internal event", failures)
        expect(not bool(direct_row), "suppressed 11D notice should not create an operator message row", failures)
        expect(str(direct_notice.get("internalEventId") or "") == str(internal_state.get("latestEventId") or ""), "suppressed 11D notice should record the latest internal event", failures)
        expect(str(((internal_state.get("latestEvent") or {}) if isinstance(internal_state.get("latestEvent"), dict) else {}).get("eventClass") or "") == "repair_candidate_notice", "internal event should use repair_candidate_notice class", failures)
        expect(not bool((((internal_state.get("latestEvent") or {}) if isinstance(internal_state.get("latestEvent"), dict) else {}).get("operatorVisible"))), "internal repair event should not be operator visible", failures)
        expect(bool(awareness_row.get("operatorSurfaceUsed")), "awareness review operator message should mark operatorSurfaceUsed", failures)
        expect(str(awareness_row.get("implementationAwarenessDeltaId") or "") == "awdelta-proof", "awareness review operator message should expose implementation awareness delta id", failures)
        expect(str(awareness_row.get("awarenessSourceClass") or "") == "implementation_truth", "awareness review operator message should expose awareness source class", failures)
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: runtime_hygiene_packaged_awareness_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
