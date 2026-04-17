#!/usr/bin/env python3
"""Main gateway WinSW/service-state regression selftest."""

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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="main-gateway-winsw-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    original_query_windows_service_details = me_anna_ctl_core.query_windows_service_details
    original_query_scheduled_task_details = me_anna_ctl_core.query_scheduled_task_details
    original_main_gateway_health_probe = me_anna_ctl_core.main_gateway_health_probe
    original_list_main_gateway_processes = me_anna_ctl_core.list_main_gateway_processes
    original_list_winsw_service_wrapper_processes = me_anna_ctl_core.list_winsw_service_wrapper_processes
    original_gateway_loopback_reachable = me_anna_ctl_core.gateway_loopback_reachable
    original_main_gateway_cmd_path = me_anna_ctl_core.main_gateway_cmd_path
    try:
        fake_gateway_cmd = workspace / "runtime" / "gateway.cmd"
        fake_gateway_cmd.parent.mkdir(parents=True, exist_ok=True)
        fake_gateway_cmd.write_text(
            "\n".join(
                [
                    "@echo off",
                    'set "TMPDIR=C:\\Users\\Ceausexu\\AppData\\Local\\Temp"',
                    f'set "OPENCLAW_STATE_DIR={workspace}\\runtime"',
                    f'set "OPENCLAW_CONFIG_PATH={workspace}\\runtime\\openclaw.json"',
                    'set "OPENCLAW_PROFILE=fastlane"',
                    'set "OPENCLAW_GATEWAY_PORT=18790"',
                    '"C:\\Program Files\\nodejs\\node.exe" C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18790',
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        write_json(
            workspace / me_anna_ctl_core.GUARDIAN_STATE_REL,
            {
                "guardianPid": 999999,
                "running": False,
                "summary": "Gateway port guardian is running.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_HELPER_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_HELPER_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_TEMPLATE_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_TEMPLATE_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_VISIBLE_WINDOW_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_VISIBLE_WINDOW_REL).write_text("", encoding="utf-8")

        me_anna_ctl_core.main_gateway_cmd_path = lambda: fake_gateway_cmd
        me_anna_ctl_core.main_gateway_health_probe = lambda workspace_arg: {
            "ok": True,
            "status": "PASS",
            "payload": {"ok": True},
            "reason": "",
        }
        me_anna_ctl_core.list_winsw_service_wrapper_processes = lambda workspace_arg, winsw_exe: []
        me_anna_ctl_core.list_main_gateway_processes = lambda workspace_arg: [
            {
                "processId": os.getpid(),
                "parentProcessId": 0,
                "name": "node.exe",
                "commandLine": "node index.js gateway --port 18790",
                "startedAt": me_anna_ctl_core.now_iso(),
            }
        ]
        me_anna_ctl_core.gateway_loopback_reachable = lambda host="127.0.0.1", port=18790, timeout_seconds=0.35: True

        me_anna_ctl_core.query_windows_service_details = lambda workspace_arg, service_name: {}
        me_anna_ctl_core.query_scheduled_task_details = lambda workspace_arg, task_name: (
            {
                "taskName": task_name,
                "enabled": True,
                "state": "Ready",
                "execute": str(fake_gateway_cmd) if task_name == me_anna_ctl_core.GATEWAY_SERVICE_TASK_NAME else "",
                "arguments": f"\"{workspace_arg}\"",
            }
            if task_name in {me_anna_ctl_core.GATEWAY_SERVICE_TASK_NAME, me_anna_ctl_core.GATEWAY_PORT_GUARDIAN_STARTUP_TASK_NAME}
            else {}
        )

        legacy_service_state = me_anna_ctl_core.build_main_gateway_service_state(workspace)
        expect(
            str(legacy_service_state.get("manager") or "") == "scheduled_task_guardian",
            "main gateway service state should report scheduled_task_guardian before cutover",
            failures,
        )
        expect(
            bool(legacy_service_state.get("compliant")),
            "main gateway legacy service state should be compliant when the launcher and live health agree",
            failures,
        )

        legacy_inventory = me_anna_ctl_core.build_main_gateway_winsw_inventory(workspace)
        expect(
            str(legacy_inventory.get("inventoryStatus") or "") == "ready_for_cutover",
            "main gateway inventory should report ready_for_cutover once helper, template, viewer, and clean legacy truth exist",
            failures,
        )
        expect(
            bool(legacy_inventory.get("cutoverAllowed")),
            "main gateway inventory should allow first cutover once prerequisites are mapped",
            failures,
        )

        me_anna_ctl_core.main_gateway_winsw_root(workspace).mkdir(parents=True, exist_ok=True)
        me_anna_ctl_core.main_gateway_winsw_exe_path(workspace).write_text("", encoding="utf-8")
        me_anna_ctl_core.main_gateway_winsw_config_path(workspace).write_text(
            (
                "<service>\n"
                "  <executable>C:\\Program Files\\nodejs\\node.exe</executable>\n"
                "  <arguments>C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18790</arguments>\n"
                "</service>\n"
            ),
            encoding="utf-8",
        )
        write_json(
            workspace / me_anna_ctl_core.GUARDIAN_STATE_REL,
            {
                "guardianPid": 0,
                "running": False,
                "startupMode": "winsw_service",
                "summary": "Main gateway guardian is retired under WinSW supervision.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )
        me_anna_ctl_core.query_windows_service_details = lambda workspace_arg, service_name: (
            {
                "name": service_name,
                "state": "Running",
                "started": True,
                "startMode": "Auto",
                "pathName": str(me_anna_ctl_core.main_gateway_winsw_exe_path(workspace_arg)),
                "startName": f".\\{os.environ.get('USERNAME', '')}",
            }
            if service_name == me_anna_ctl_core.MAIN_GATEWAY_WINSW_SERVICE_NAME
            else {}
        )
        me_anna_ctl_core.query_scheduled_task_details = lambda workspace_arg, task_name: (
            {
                "taskName": task_name,
                "enabled": False,
                "state": "Disabled",
                "execute": str(fake_gateway_cmd) if task_name == me_anna_ctl_core.GATEWAY_SERVICE_TASK_NAME else "",
                "arguments": f"\"{workspace_arg}\"",
            }
            if task_name in {me_anna_ctl_core.GATEWAY_SERVICE_TASK_NAME, me_anna_ctl_core.GATEWAY_PORT_GUARDIAN_STARTUP_TASK_NAME}
            else {}
        )

        migrated_service_state = me_anna_ctl_core.build_main_gateway_service_state(workspace)
        expect(
            str(migrated_service_state.get("manager") or "") == "winsw_service",
            "main gateway service state should report winsw_service once the service exists",
            failures,
        )
        expect(
            bool(migrated_service_state.get("serviceDirectLaunchConfigured")),
            "main gateway service state should require direct node launch after WinSW cutover",
            failures,
        )
        expect(
            bool(migrated_service_state.get("compliant")),
            "main gateway service state should be compliant for a matching direct-launch current-user service with disabled legacy tasks",
            failures,
        )

        migrated_inventory = me_anna_ctl_core.build_main_gateway_winsw_inventory(workspace)
        expect(
            str(migrated_inventory.get("inventoryStatus") or "") == "migrated_healthy",
            "main gateway inventory should report migrated_healthy once the service is live and compliant",
            failures,
        )
        expect(
            bool(migrated_inventory.get("replaceAllowed")),
            "main gateway inventory should allow forced replace once the lane is migrated and healthy",
            failures,
        )
        expect(
            not bool(migrated_inventory.get("cutoverAllowed")),
            "main gateway inventory should not advertise first-cutover mode after migration",
            failures,
        )

        me_anna_ctl_core.main_gateway_winsw_config_path(workspace).write_text(
            (
                "<service>\n"
                "  <executable>C:\\Program Files\\nodejs\\node.exe</executable>\n"
                "  <arguments>C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18790</arguments>\n"
                "  <env name=\"OPENCLAW_WINDOWS_TASK_NAME\" value=\"OpenClaw Gateway (fastlane)\" />\n"
                "  <env name=\"OPENCLAW_SERVICE_MARKER\" value=\"openclaw\" />\n"
                "  <env name=\"OPENCLAW_SYSTEMD_UNIT\" value=\"openclaw-gateway-fastlane.service\" />\n"
                "</service>\n"
            ),
            encoding="utf-8",
        )
        hinted_service_state = me_anna_ctl_core.build_main_gateway_service_state(workspace)
        expect(
            "main_gateway_service_legacy_supervisor_hints" in list(hinted_service_state.get("warnings") or []),
            "main gateway service state should warn on legacy supervisor hints in WinSW XML",
            failures,
        )
        expect(
            not bool(hinted_service_state.get("compliant")),
            "legacy supervisor hints must make main gateway WinSW state non-compliant",
            failures,
        )

        me_anna_ctl_core.main_gateway_winsw_config_path(workspace).write_text(
            (
                "<service>\n"
                "  <executable>C:\\Program Files\\nodejs\\node.exe</executable>\n"
                "  <arguments>C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18790</arguments>\n"
                "</service>\n"
            ),
            encoding="utf-8",
        )
        me_anna_ctl_core.list_main_gateway_processes = lambda workspace_arg: [
            {
                "processId": 2100,
                "parentProcessId": 0,
                "name": "node.exe",
                "commandLine": "node index.js gateway --port 18790",
                "startedAt": me_anna_ctl_core.now_iso(),
            },
            {
                "processId": 2200,
                "parentProcessId": 0,
                "name": "cmd.exe",
                "commandLine": str(fake_gateway_cmd),
                "startedAt": me_anna_ctl_core.now_iso(),
            },
            {
                "processId": 2201,
                "parentProcessId": 2200,
                "name": "node.exe",
                "commandLine": "node index.js gateway --port 18790",
                "startedAt": me_anna_ctl_core.now_iso(),
            },
        ]
        duplicated_service_state = me_anna_ctl_core.build_main_gateway_service_state(workspace)
        expect(
            "main_gateway_duplicate_live_owner" in list(duplicated_service_state.get("warnings") or []),
            "main gateway service state should warn on duplicate live owners under WinSW",
            failures,
        )
        expect(
            not bool(duplicated_service_state.get("singleLiveOwner")),
            "duplicate main gateway owners must clear singleLiveOwner",
            failures,
        )
        expect(
            not bool(duplicated_service_state.get("compliant")),
            "duplicate main gateway owners must make WinSW state non-compliant",
            failures,
        )
    finally:
        me_anna_ctl_core.query_windows_service_details = original_query_windows_service_details
        me_anna_ctl_core.query_scheduled_task_details = original_query_scheduled_task_details
        me_anna_ctl_core.main_gateway_health_probe = original_main_gateway_health_probe
        me_anna_ctl_core.list_main_gateway_processes = original_list_main_gateway_processes
        me_anna_ctl_core.list_winsw_service_wrapper_processes = original_list_winsw_service_wrapper_processes
        me_anna_ctl_core.gateway_loopback_reachable = original_gateway_loopback_reachable
        me_anna_ctl_core.main_gateway_cmd_path = original_main_gateway_cmd_path
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: main_gateway_winsw_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
