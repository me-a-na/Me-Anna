#!/usr/bin/env python3
"""Backvoice gateway WinSW/service-state regression selftest."""

from __future__ import annotations

import json
import os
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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="backvoice-gateway-winsw-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    original_query_windows_service_details = me_anna_ctl_core.query_windows_service_details
    original_query_scheduled_task_details = me_anna_ctl_core.query_scheduled_task_details
    original_build_gateway_runtime_state = me_anna_ctl_core.backvoice_gateway.build_runtime_state
    original_list_backvoice_gateway_processes = me_anna_ctl_core.list_backvoice_gateway_processes
    original_list_winsw_service_wrapper_processes = me_anna_ctl_core.list_winsw_service_wrapper_processes
    try:
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_WORKER_POLICY_REL,
            {
                "kind": "me_anna_backvoice_worker_policy_v1",
                "transport": {
                    "authProfileRef": "fastlane-backvoice",
                    "mainProfile": "fastlane",
                    "backvoiceProfile": "fastlane-backvoice",
                    "runtimeRoot": str(pathlib.Path.home() / ".openclaw-fastlane-backvoice"),
                },
                "gateway": {
                    "taskName": "OpenClaw Backvoice Gateway (fastlane)",
                    "host": "127.0.0.1",
                    "port": 18789,
                },
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_GUARDIAN_STATE_REL,
            {
                "guardianPid": 999999,
                "guardianRunning": False,
                "canonicalPid": os.getpid(),
                "canonicalSource": "port_owner_chain",
                "singletonState": "healthy",
                "summary": "Backvoice gateway guardian is retired under WinSW supervision.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_PROBE_STATE_REL,
            {
                "available": True,
                "probePid": 0,
                "timedOut": False,
                "lastExitCode": 0,
                "lastDurationMs": 250,
                "summary": "Backvoice gateway probe confirmed readiness.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_SERVICE_STATE_REL,
            {
                "kind": "me_anna_backvoice_gateway_service_state_v1",
                "available": True,
                "summary": "placeholder",
            },
        )
        gateway_root = me_anna_ctl_core.backvoice_gateway_winsw_root(workspace)
        gateway_root.mkdir(parents=True, exist_ok=True)
        me_anna_ctl_core.backvoice_gateway_winsw_exe_path(workspace).write_text("", encoding="utf-8")
        me_anna_ctl_core.backvoice_gateway_winsw_config_path(workspace).write_text(
            (
                "<service>\n"
                "  <executable>C:\\Program Files\\nodejs\\node.exe</executable>\n"
                "  <arguments>C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18789</arguments>\n"
                "</service>\n"
            ),
            encoding="utf-8",
        )
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_HELPER_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_HELPER_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_TEMPLATE_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_TEMPLATE_REL).write_text("", encoding="utf-8")

        me_anna_ctl_core.backvoice_gateway.build_runtime_state = lambda workspace_arg: {
            "kind": "me_anna_backvoice_gateway_state_v1",
            "available": True,
            "ready": True,
            "running": True,
            "pid": os.getpid(),
            "summary": "Backvoice gateway is ready.",
        }
        me_anna_ctl_core.list_backvoice_gateway_processes = lambda workspace_arg: [
            {
                "processId": os.getpid(),
                "parentProcessId": 0,
                "name": "node.exe",
                "commandLine": "node index.js gateway --port 18789",
                "startedAt": me_anna_ctl_core.now_iso(),
            }
        ]
        me_anna_ctl_core.list_winsw_service_wrapper_processes = lambda workspace_arg, winsw_exe: []
        me_anna_ctl_core.query_windows_service_details = lambda workspace_arg, service_name: {
            "name": service_name,
            "state": "Running",
            "started": True,
            "startMode": "Auto",
            "pathName": str(me_anna_ctl_core.backvoice_gateway_winsw_exe_path(workspace_arg)),
            "startName": f".\\{os.environ.get('USERNAME', '')}",
        }
        me_anna_ctl_core.query_scheduled_task_details = lambda workspace_arg, task_name: {
            "taskName": task_name,
            "enabled": False,
            "state": "Disabled",
            "arguments": f"\"{workspace_arg}\\brain\\tools\\backvoice-gateway-guardian.ps1\" -WorkspaceRoot \"{workspace_arg}\"",
        }

        service_state = me_anna_ctl_core.build_backvoice_gateway_service_state(workspace)
        expect(
            str(service_state.get("manager") or "") == "winsw_service",
            "backvoice gateway service state should report winsw_service when the service exists",
            failures,
        )
        expect(
            bool(service_state.get("compliant")),
            "backvoice gateway service state should be compliant for a matching direct-launch current-user service with disabled task",
            failures,
        )
        expect(
            bool(service_state.get("serviceDirectLaunchConfigured")),
            "backvoice gateway service state should require direct node launch after WinSW cutover",
            failures,
        )
        expect(
            "retired under winsw supervision" in str(service_state.get("guardianSummary") or "").lower(),
            "backvoice gateway service state should retire the guardian once WinSW is healthy and the task is disabled",
            failures,
        )

        inventory = me_anna_ctl_core.build_backvoice_gateway_winsw_inventory(workspace)
        expect(
            str(inventory.get("inventoryStatus") or "") == "migrated_healthy",
            "backvoice gateway inventory should report migrated_healthy once the service is live and compliant",
            failures,
        )
        expect(
            bool(inventory.get("replaceAllowed")),
            "backvoice gateway inventory should allow forced replace once the lane is migrated and healthy",
            failures,
        )
        expect(
            not bool(inventory.get("cutoverAllowed")),
            "backvoice gateway inventory should not advertise first-cutover mode after migration",
            failures,
        )

        me_anna_ctl_core.backvoice_gateway_winsw_config_path(workspace).write_text(
            (
                "<service>\n"
                "  <executable>C:\\Program Files\\nodejs\\node.exe</executable>\n"
                "  <arguments>C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18789</arguments>\n"
                "  <env name=\"OPENCLAW_WINDOWS_TASK_NAME\" value=\"OpenClaw Backvoice Gateway (fastlane)\" />\n"
                "  <env name=\"OPENCLAW_SERVICE_MARKER\" value=\"openclaw\" />\n"
                "  <env name=\"OPENCLAW_SYSTEMD_UNIT\" value=\"openclaw-backvoice-gateway-fastlane.service\" />\n"
                "</service>\n"
            ),
            encoding="utf-8",
        )
        hinted_service_state = me_anna_ctl_core.build_backvoice_gateway_service_state(workspace)
        expect(
            "backvoice_gateway_service_legacy_supervisor_hints" in list(hinted_service_state.get("warnings") or []),
            "backvoice gateway service state should warn on legacy supervisor hints in WinSW XML",
            failures,
        )
        expect(
            not bool(hinted_service_state.get("compliant")),
            "legacy supervisor hints must make backvoice gateway WinSW state non-compliant",
            failures,
        )

        me_anna_ctl_core.backvoice_gateway_winsw_config_path(workspace).write_text(
            (
                "<service>\n"
                "  <executable>C:\\Program Files\\nodejs\\node.exe</executable>\n"
                "  <arguments>C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18789</arguments>\n"
                "</service>\n"
            ),
            encoding="utf-8",
        )
        me_anna_ctl_core.list_backvoice_gateway_processes = lambda workspace_arg: [
            {
                "processId": 3100,
                "parentProcessId": 0,
                "name": "node.exe",
                "commandLine": "node index.js gateway --port 18789",
                "startedAt": me_anna_ctl_core.now_iso(),
            },
            {
                "processId": 3200,
                "parentProcessId": 0,
                "name": "cmd.exe",
                "commandLine": "cmd.exe /c backvoice gateway.cmd",
                "startedAt": me_anna_ctl_core.now_iso(),
            },
            {
                "processId": 3201,
                "parentProcessId": 3200,
                "name": "node.exe",
                "commandLine": "node index.js gateway --port 18789",
                "startedAt": me_anna_ctl_core.now_iso(),
            },
        ]
        duplicated_service_state = me_anna_ctl_core.build_backvoice_gateway_service_state(workspace)
        expect(
            "backvoice_gateway_duplicate_live_owner" in list(duplicated_service_state.get("warnings") or []),
            "backvoice gateway service state should warn on duplicate live owners under WinSW",
            failures,
        )
        expect(
            not bool(duplicated_service_state.get("singleLiveOwner")),
            "duplicate backvoice gateway owners must clear singleLiveOwner",
            failures,
        )
        expect(
            not bool(duplicated_service_state.get("compliant")),
            "duplicate backvoice gateway owners must make WinSW state non-compliant",
            failures,
        )
    finally:
        me_anna_ctl_core.query_windows_service_details = original_query_windows_service_details
        me_anna_ctl_core.query_scheduled_task_details = original_query_scheduled_task_details
        me_anna_ctl_core.backvoice_gateway.build_runtime_state = original_build_gateway_runtime_state
        me_anna_ctl_core.list_backvoice_gateway_processes = original_list_backvoice_gateway_processes
        me_anna_ctl_core.list_winsw_service_wrapper_processes = original_list_winsw_service_wrapper_processes
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: backvoice_gateway_winsw_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
