#!/usr/bin/env python3
"""Regression selftest for cached gateway supervision in healing runtime refresh."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="healing-gateway-cache-"))
    original_backvoice_worker_runtime = me_anna_ctl_core.build_backvoice_worker_runtime
    original_backvoice_worker_autostart = me_anna_ctl_core.backvoice_worker_autostart_state
    original_build_guardian = me_anna_ctl_core.build_gateway_port_guardian_runtime
    original_build_service = me_anna_ctl_core.build_gateway_service_state
    try:
        write_json(
            workspace / me_anna_ctl_core.GUARDIAN_STATE_REL,
            {
                "available": True,
                "running": False,
                "stale": False,
                "startupMode": "winsw_service",
                "summary": "Main gateway guardian is retired under WinSW supervision.",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.GATEWAY_SERVICE_STATE_REL,
            {
                "available": True,
                "manager": "winsw_service",
                "serviceExists": True,
                "serviceStarted": True,
                "guardianTaskEnabled": False,
                "compliant": True,
                "summary": "Main gateway service is installed under WinSW and running.",
            },
        )

        live_calls = {"guardian": 0, "service": 0}

        def fail_if_live_guardian(_workspace: pathlib.Path) -> dict[str, object]:
            live_calls["guardian"] += 1
            raise AssertionError("live guardian runtime should not be queried for cached healthy WinSW healing refresh")

        def fail_if_live_service(_workspace: pathlib.Path) -> dict[str, object]:
            live_calls["service"] += 1
            raise AssertionError("live gateway service state should not be queried for cached healthy WinSW healing refresh")

        me_anna_ctl_core.build_backvoice_worker_runtime = lambda _workspace: {
            "available": True,
            "workerRunning": True,
            "workerReady": True,
            "workerHealthClass": "ready",
            "summary": "Backvoice worker is ready.",
        }
        me_anna_ctl_core.backvoice_worker_autostart_state = lambda _workspace: {
            "autoStartEnabled": False,
            "workspaceMatches": False,
        }
        me_anna_ctl_core.build_gateway_port_guardian_runtime = fail_if_live_guardian
        me_anna_ctl_core.build_gateway_service_state = fail_if_live_service

        conn = me_anna_ctl_core.connect_db(workspace)
        try:
            runtime = me_anna_ctl_core.ensure_runtime_defaults(
                {
                    "gatewayLifecycle": {
                        "available": True,
                        "phase": "healthy",
                        "activeIncident": {},
                        "summary": "Gateway is healthy.",
                    },
                    "mainLifecycle": {
                        "available": False,
                        "phase": "unavailable",
                        "summary": "Main is unavailable.",
                    },
                }
            )
            refreshed = me_anna_ctl_core.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                runtime,
                persist=False,
                allow_action_mutation=False,
                execute_actions=True,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
        finally:
            conn.close()

        expect(live_calls["guardian"] == 0, "cached healthy guardian state should avoid live guardian runtime reads", failures)
        expect(live_calls["service"] == 0, "cached healthy WinSW service state should avoid live service reads", failures)
        expect(
            me_anna_ctl_core.coerce_text(((refreshed.get("gatewayServiceState") or {}) if isinstance(refreshed.get("gatewayServiceState"), dict) else {}).get("manager")) == "winsw_service",
            "cached gateway service state should be preserved on runtime output",
            failures,
        )
    finally:
        me_anna_ctl_core.build_backvoice_worker_runtime = original_backvoice_worker_runtime
        me_anna_ctl_core.backvoice_worker_autostart_state = original_backvoice_worker_autostart
        me_anna_ctl_core.build_gateway_port_guardian_runtime = original_build_guardian
        me_anna_ctl_core.build_gateway_service_state = original_build_service
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for message in failures:
            print(f"FAIL: {message}")
        return 1

    print("PASS: healing_gateway_cached_supervision_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
