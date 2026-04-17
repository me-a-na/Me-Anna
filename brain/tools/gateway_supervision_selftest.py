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
        "running": False,
        "stale": False,
        "startupMode": "winsw_service",
        "summary": "Main gateway guardian is retired under WinSW supervision.",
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
    original_build_gateway_service_state = me_anna_ctl.build_gateway_service_state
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
            "enabled": False,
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
        expect(not bool(compliant_state.get("embeddedGatewayToken")), "gateway launcher should stop reporting embedded token once removed", failures)
        expect(bool(compliant_state.get("launcherPathMatches")), "gateway launcher path should remain pinned after embedded token removal", failures)

        def fake_refresh_runtime(*args, **kwargs):
            return {"runtime": base_runtime()}

        me_anna_ctl.run_fastlane_gateway_install = lambda _workspace, **kwargs: {"status": "PASS", "parsed": {}, "stdout": "", "stderr": "", "evidencePaths": []}
        me_anna_ctl.run_fastlane_gateway_status_text = lambda _workspace: {"status": "PASS", "text": "", "warnings": []}
        me_anna_ctl.gateway_loopback_reachable = lambda *args, **kwargs: True
        me_anna_ctl.sync_gateway_supervision_private_state = lambda _workspace: ["private-state/full-save/.openclaw-fastlane/openclaw.json"]
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh_runtime

        me_anna_ctl.build_gateway_service_state = lambda _workspace: {
            "kind": "me_anna_gateway_service_state_v1",
            "manager": "winsw_service",
            "serviceExists": True,
            "serviceStarted": True,
            "serviceState": "Running",
            "servicePath": "C:\\fake\\MEAnnaMainGateway.exe",
            "serviceUser": ".\\Ceausexu",
            "winswExeExists": True,
            "winswConfigExists": True,
            "serviceDirectLaunchConfigured": True,
            "scheduledTaskEnabled": False,
            "guardianTaskEnabled": False,
            "guardianTaskExists": True,
            "singleLiveOwner": True,
            "warnings": [],
            "summary": "Main gateway service is installed under WinSW and running.",
            "compliant": True,
        }

        me_anna_ctl.run_gateway_port_guardian_supervision_action = lambda _workspace, **kwargs: {
            "status": "PASS",
            "reason": "main gateway is running under WinSW with guardian retired",
            "guardianState": {
                "available": True,
                "running": False,
                "stale": False,
                "startupMode": "winsw_service",
                "summary": "Main gateway guardian is retired under WinSW supervision.",
            },
            "serviceState": me_anna_ctl.build_gateway_service_state(_workspace),
            "evidencePaths": [str(me_anna_ctl.GUARDIAN_STATE_REL), str(me_anna_ctl.GATEWAY_SERVICE_STATE_REL)],
        }
        result_ok = me_anna_ctl.cmd_normalize_gateway_supervision(type("Args", (), {"workspace": str(workspace)})())
        expect(result_ok.get("status") == "PASS", "normalization should pass on compliant WinSW service with guardian retired", failures)

        me_anna_ctl.build_gateway_service_state = lambda _workspace: {
            "kind": "me_anna_gateway_service_state_v1",
            "manager": "winsw_service",
            "serviceExists": True,
            "serviceStarted": True,
            "serviceState": "Running",
            "servicePath": "C:\\fake\\MEAnnaMainGateway.exe",
            "serviceUser": ".\\Ceausexu",
            "winswExeExists": True,
            "winswConfigExists": True,
            "serviceDirectLaunchConfigured": True,
            "scheduledTaskEnabled": False,
            "guardianTaskEnabled": True,
            "guardianTaskExists": True,
            "singleLiveOwner": False,
            "warnings": ["main_gateway_guardian_task_still_enabled", "main_gateway_guardian_still_running"],
            "summary": "Main gateway service is installed under WinSW and running. Active service warnings: main gateway guardian task still enabled, main gateway guardian still running.",
            "compliant": False,
        }
        me_anna_ctl.run_gateway_port_guardian_supervision_action = lambda _workspace, **kwargs: {
            "status": "FAIL",
            "reason": "Main gateway guardian is still running under WinSW.",
            "guardianState": {
                "available": True,
                "running": True,
                "stale": False,
                "startupMode": "winsw_service",
                "summary": "Main gateway guardian is still running under WinSW.",
            },
            "serviceState": me_anna_ctl.build_gateway_service_state(_workspace),
            "evidencePaths": [str(me_anna_ctl.GUARDIAN_STATE_REL), str(me_anna_ctl.GATEWAY_SERVICE_STATE_REL)],
        }
        result_guardian_fail = me_anna_ctl.cmd_normalize_gateway_supervision(type("Args", (), {"workspace": str(workspace)})())
        expect(result_guardian_fail.get("status") == "FAIL", "running WinSW guardian residue must not be accepted as done", failures)

        me_anna_ctl.build_gateway_service_state = lambda _workspace: {
            "kind": "me_anna_gateway_service_state_v1",
            "manager": "winsw_service",
            "serviceExists": True,
            "serviceStarted": True,
            "serviceState": "Running",
            "servicePath": "C:\\fake\\MEAnnaMainGateway.exe",
            "serviceUser": ".\\Ceausexu",
            "winswExeExists": True,
            "winswConfigExists": True,
            "serviceDirectLaunchConfigured": True,
            "scheduledTaskEnabled": False,
            "guardianTaskEnabled": False,
            "guardianTaskExists": True,
            "singleLiveOwner": False,
            "warnings": ["main_gateway_duplicate_live_owner", "main_gateway_service_legacy_supervisor_hints"],
            "summary": "Main gateway service is installed under WinSW and running. Active service warnings: main gateway duplicate live owner, main gateway service legacy supervisor hints.",
            "compliant": False,
        }
        me_anna_ctl.run_gateway_port_guardian_supervision_action = lambda _workspace, **kwargs: {
            "status": "PASS",
            "reason": "main gateway cleanup ran but duplicate ownership remained",
            "guardianState": {
                "available": True,
                "running": False,
                "stale": False,
                "startupMode": "winsw_service",
                "summary": "Main gateway guardian is retired under WinSW supervision.",
            },
            "serviceState": me_anna_ctl.build_gateway_service_state(_workspace),
            "evidencePaths": [str(me_anna_ctl.GUARDIAN_STATE_REL), str(me_anna_ctl.GATEWAY_SERVICE_STATE_REL)],
        }
        result_duplicate_fail = me_anna_ctl.cmd_normalize_gateway_supervision(type("Args", (), {"workspace": str(workspace)})())
        expect(
            result_duplicate_fail.get("status") == "FAIL",
            "normalization must fail when duplicate owners or legacy supervisor hints remain",
            failures,
        )
    finally:
        me_anna_ctl.gateway_service_launcher_path = original_launcher_path
        me_anna_ctl.query_scheduled_task_details = original_query_task
        me_anna_ctl.build_gateway_service_state = original_build_gateway_service_state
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
