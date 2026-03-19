#!/usr/bin/env python3
"""Gateway supervision normalization regression selftest."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def base_runtime() -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["selfModel"] = me_anna_ctl.ensure_runtime_defaults(runtime)["selfModel"]
    runtime["awarenessSummary"] = me_anna_ctl.ensure_runtime_defaults(runtime)["awarenessSummary"]
    runtime["digestSummary"] = me_anna_ctl.ensure_runtime_defaults(runtime)["digestSummary"]
    runtime["gatewayPortGuardianState"] = {
        "available": True,
        "running": True,
        "stale": False,
        "startupMode": "scheduled_task",
        "summary": "Gateway port guardian is running under scheduled_task.",
    }
    return runtime


def write_text(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="gateway-supervision-"))
    conn = me_anna_ctl.connect_db(workspace)

    original_launcher_path = me_anna_ctl.gateway_service_launcher_path
    original_query_task = me_anna_ctl.query_scheduled_task_details
    original_gateway_install = me_anna_ctl.run_fastlane_gateway_install
    original_guardian_supervision = me_anna_ctl.run_gateway_port_guardian_supervision_action
    original_gateway_status = me_anna_ctl.run_fastlane_gateway_status_text
    original_gateway_reachable = me_anna_ctl.gateway_loopback_reachable
    original_sync_snapshot = me_anna_ctl.sync_gateway_supervision_private_state
    original_refresh_runtime = me_anna_ctl.refresh_runtime_after_convergence_mutation
    try:
        live_launcher = workspace / "live-gateway.cmd"
        me_anna_ctl.gateway_service_launcher_path = lambda: live_launcher
        me_anna_ctl.query_scheduled_task_details = lambda _workspace, _task_name: {
            "taskName": me_anna_ctl.GATEWAY_SERVICE_TASK_NAME,
            "taskPath": "\\",
            "state": "Ready",
            "execute": str(live_launcher),
            "arguments": "",
        }

        write_text(
            live_launcher,
            "@echo off\nset OPENCLAW_PROFILE=fastlane\nset OPENCLAW_GATEWAY_PORT=18790\nset OPENCLAW_GATEWAY_TOKEN=bad-token\n",
        )
        old_state = me_anna_ctl.build_gateway_service_state(workspace)
        expect(bool(old_state.get("embeddedGatewayToken")), "old gateway launcher should report embedded token warning", failures)
        expect(not bool(old_state.get("compliant")), "embedded gateway token must make gateway service non-compliant", failures)

        write_text(
            live_launcher,
            "@echo off\nset OPENCLAW_PROFILE=fastlane\nset OPENCLAW_GATEWAY_PORT=18790\npowershell.exe -File something.ps1\n",
        )
        compliant_state = me_anna_ctl.build_gateway_service_state(workspace)
        expect(bool(compliant_state.get("compliant")), "gateway service should be compliant once embedded token is removed", failures)

        def fake_refresh_runtime(*args, **kwargs):
            return {"runtime": base_runtime()}

        me_anna_ctl.run_fastlane_gateway_install = lambda _workspace, **kwargs: {"status": "PASS", "parsed": {}, "stdout": "", "stderr": "", "evidencePaths": []}
        me_anna_ctl.run_fastlane_gateway_status_text = lambda _workspace: {"status": "PASS", "text": "", "warnings": []}
        me_anna_ctl.gateway_loopback_reachable = lambda *args, **kwargs: True
        me_anna_ctl.sync_gateway_supervision_private_state = lambda _workspace: ["private-state/full-save/.openclaw-fastlane/openclaw.json"]
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh_runtime

        me_anna_ctl.run_gateway_port_guardian_supervision_action = lambda _workspace, **kwargs: {
            "status": "PASS",
            "reason": "gateway port guardian is running under scheduled_task",
            "guardianState": {
                "available": True,
                "running": True,
                "stale": False,
                "startupMode": "scheduled_task",
                "summary": "Gateway port guardian is running under scheduled_task.",
            },
            "evidencePaths": [str(me_anna_ctl.GUARDIAN_STATE_REL)],
        }
        result_ok = me_anna_ctl.cmd_normalize_gateway_supervision(type("Args", (), {"workspace": str(workspace)})())
        expect(result_ok.get("status") == "PASS", "normalization should pass on compliant service + scheduled task guardian", failures)

        me_anna_ctl.run_gateway_port_guardian_supervision_action = lambda _workspace, **kwargs: {
            "status": "FAIL",
            "reason": "Gateway port guardian is running Startup mode is startup_folder.",
            "guardianState": {
                "available": True,
                "running": True,
                "stale": False,
                "startupMode": "startup_folder",
                "summary": "Gateway port guardian is running Startup mode is startup_folder.",
            },
            "evidencePaths": [str(me_anna_ctl.GUARDIAN_STATE_REL)],
        }
        result_guardian_fail = me_anna_ctl.cmd_normalize_gateway_supervision(type("Args", (), {"workspace": str(workspace)})())
        expect(result_guardian_fail.get("status") == "FAIL", "startup_folder guardian must not be accepted as done", failures)
    finally:
        me_anna_ctl.gateway_service_launcher_path = original_launcher_path
        me_anna_ctl.query_scheduled_task_details = original_query_task
        me_anna_ctl.run_fastlane_gateway_install = original_gateway_install
        me_anna_ctl.run_gateway_port_guardian_supervision_action = original_guardian_supervision
        me_anna_ctl.run_fastlane_gateway_status_text = original_gateway_status
        me_anna_ctl.gateway_loopback_reachable = original_gateway_reachable
        me_anna_ctl.sync_gateway_supervision_private_state = original_sync_snapshot
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS gateway_supervision_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
