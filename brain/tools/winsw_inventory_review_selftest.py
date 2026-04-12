#!/usr/bin/env python3
"""WinSW inventory review + hard-gate regression selftest."""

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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="winsw-inventory-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    (workspace / "brain" / "_state" / "body").mkdir(parents=True, exist_ok=True)
    original_query_windows_service_details = me_anna_ctl_core.query_windows_service_details
    original_query_scheduled_task_details = me_anna_ctl_core.query_scheduled_task_details
    original_backvoice_gateway_runtime = me_anna_ctl_core.backvoice_gateway.build_runtime_state
    original_main_gateway_health_probe = me_anna_ctl_core.main_gateway_health_probe
    original_list_main_gateway_processes = me_anna_ctl_core.list_main_gateway_processes
    original_gateway_loopback_reachable = me_anna_ctl_core.gateway_loopback_reachable
    try:
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_STATE_REL,
            {
                "kind": "me_anna_controller_daemon_state_v1",
                "available": True,
                "ready": True,
                "pid": os.getpid(),
                "summary": "Controller daemon is ready.",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_GUARDIAN_STATE_REL,
            {
                "guardianPid": 999999,
                "lastPassAt": "2026-04-04T18:00:00Z",
                "lastDecision": "supervisor_replaced_by_winsw_service",
                "startupMode": "winsw_service",
                "lockState": {"lockPid": 0, "active": False, "stale": False, "acquiredAt": ""},
                "summary": "Controller daemon guardian is retired under WinSW supervision.",
                "lastUpdatedAt": "2026-04-04T18:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_WORKER_POLICY_REL,
            {
                "kind": "me_anna_backvoice_worker_policy_v1",
                "queue": {"staleHeartbeatSeconds": 45},
                "transport": {
                    "authProfileRef": "fastlane-backvoice",
                    "mainProfile": "fastlane",
                    "backvoiceProfile": "fastlane-backvoice",
                    "runtimeRoot": str(pathlib.Path.home() / ".openclaw-fastlane-backvoice"),
                },
                "worker": {"taskName": "OpenClaw Backvoice Worker (fastlane)"},
                "gateway": {"taskName": "OpenClaw Backvoice Gateway (fastlane)"},
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_WORKER_STATE_REL,
            {
                "kind": "me_anna_backvoice_worker_state_v1",
                "available": True,
                "workerPid": os.getpid(),
                "workerRunning": True,
                "workerHealthClass": "ready",
                "workerReady": True,
                "lastHeartbeatAt": me_anna_ctl_core.now_iso(),
                "summary": "Backvoice worker is ready.",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_GUARDIAN_STATE_REL,
            {
                "guardianPid": os.getpid(),
                "guardianRunning": True,
                "canonicalPid": os.getpid(),
                "canonicalSource": "launcher_only_fallback",
                "singletonState": "healthy",
                "summary": "Backvoice gateway guardian is running and gateway is ready.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_GUARDIAN_LOCK_REL,
            {
                "pid": os.getpid(),
                "acquiredAt": "2026-04-04T18:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_PROBE_STATE_REL,
            {
                "probePid": 0,
                "timedOut": False,
                "lastExitCode": 0,
                "lastDurationMs": 1200,
                "summary": "Backvoice gateway probe confirmed readiness.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_GUARDIAN_STATE_REL,
            {
                "guardian": {"running": True, "pid": os.getpid(), "heartbeatAt": me_anna_ctl_core.now_iso()},
                "guardianHeartbeatAt": me_anna_ctl_core.now_iso(),
                "summary": "Body loop running under guardian.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_GUARDIAN_LOCK_REL,
            {"pid": os.getpid(), "startedAt": "2026-04-04T18:00:00Z"},
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_LOCK_REL,
            {"pid": os.getpid(), "startedAt": "2026-04-04T18:00:00Z"},
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_STATE_REL,
            {
                "available": True,
                "running": True,
                "workerPid": os.getpid(),
                "canonicalPid": 0,
                "canonicalStartedAt": "",
                "canonicalSource": "",
                "singletonState": "not_running",
                "summary": "Body loop running under guardian.",
                "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            },
        )

        (workspace / me_anna_ctl_core.CONTROLLER_WINSW_HELPER_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.CONTROLLER_WINSW_HELPER_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.CONTROLLER_WINSW_TEMPLATE_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.CONTROLLER_WINSW_TEMPLATE_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.BACKVOICE_WORKER_WINSW_HELPER_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BACKVOICE_WORKER_WINSW_HELPER_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.BACKVOICE_WORKER_WINSW_TEMPLATE_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BACKVOICE_WORKER_WINSW_TEMPLATE_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_HELPER_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_HELPER_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_TEMPLATE_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_WINSW_TEMPLATE_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_HELPER_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_HELPER_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_TEMPLATE_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_WINSW_TEMPLATE_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_VISIBLE_WINDOW_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.MAIN_GATEWAY_VISIBLE_WINDOW_REL).write_text("", encoding="utf-8")
        me_anna_ctl_core.controller_winsw_root(workspace).mkdir(parents=True, exist_ok=True)
        me_anna_ctl_core.controller_winsw_exe_path(workspace).write_text("", encoding="utf-8")
        me_anna_ctl_core.controller_winsw_config_path(workspace).write_text("<service />", encoding="utf-8")
        me_anna_ctl_core.backvoice_worker_winsw_root(workspace).mkdir(parents=True, exist_ok=True)
        me_anna_ctl_core.backvoice_worker_winsw_exe_path(workspace).write_text("", encoding="utf-8")
        me_anna_ctl_core.backvoice_worker_winsw_config_path(workspace).write_text("<service />", encoding="utf-8")

        def fake_service_details(workspace_arg: pathlib.Path, service_name: str) -> dict[str, object]:
            if service_name == me_anna_ctl_core.CONTROLLER_WINSW_SERVICE_NAME:
                return {
                    "name": service_name,
                    "state": "Running",
                    "started": True,
                    "startMode": "Auto",
                    "pathName": str(me_anna_ctl_core.controller_winsw_exe_path(workspace_arg)),
                    "startName": f".\\{os.environ.get('USERNAME', '')}",
                }
            if service_name == me_anna_ctl_core.BACKVOICE_WORKER_WINSW_SERVICE_NAME:
                return {
                    "name": service_name,
                    "state": "Running",
                    "started": True,
                    "startMode": "Auto",
                    "pathName": str(me_anna_ctl_core.backvoice_worker_winsw_exe_path(workspace_arg)),
                    "startName": f".\\{os.environ.get('USERNAME', '')}",
                }
            return {}

        def fake_task_details(workspace_arg: pathlib.Path, task_name: str) -> dict[str, object]:
            if task_name == me_anna_ctl_core.CONTROLLER_DAEMON_STARTUP_TASK_NAME:
                return {"taskName": task_name, "enabled": False, "state": "Disabled", "arguments": ""}
            if task_name == "OpenClaw Backvoice Worker (fastlane)":
                return {"taskName": task_name, "enabled": False, "state": "Disabled", "arguments": f"\"{workspace_arg}\""}
            if task_name == "OpenClaw Backvoice Gateway (fastlane)":
                return {"taskName": task_name, "enabled": True, "state": "Ready", "arguments": f"\"{workspace_arg}\""}
            if task_name == me_anna_ctl_core.GATEWAY_SERVICE_TASK_NAME:
                return {"taskName": task_name, "enabled": True, "state": "Ready", "execute": str(me_anna_ctl_core.gateway_service_launcher_path()), "arguments": f"\"{workspace_arg}\""}
            if task_name == me_anna_ctl_core.GATEWAY_PORT_GUARDIAN_STARTUP_TASK_NAME:
                return {"taskName": task_name, "enabled": True, "state": "Ready", "arguments": f"\"{workspace_arg}\""}
            if task_name == me_anna_ctl_core.BODY_LOOP_STARTUP_TASK_NAME:
                return {"taskName": task_name, "enabled": True, "state": "Ready", "arguments": f"\"{workspace_arg}\""}
            return {}

        me_anna_ctl_core.query_windows_service_details = fake_service_details
        me_anna_ctl_core.query_scheduled_task_details = fake_task_details
        me_anna_ctl_core.main_gateway_health_probe = lambda workspace_arg: {
            "ok": True,
            "status": "PASS",
            "payload": {"ok": True},
            "reason": "",
        }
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
        me_anna_ctl_core.backvoice_gateway.build_runtime_state = lambda workspace_arg: {
            "kind": "me_anna_backvoice_gateway_state_v1",
            "available": True,
            "ready": True,
            "running": True,
            "pid": os.getpid(),
            "summary": "Backvoice gateway is ready.",
        }

        state = me_anna_ctl_core.build_winsw_inventory_state(workspace)
        lanes = state.get("lanes") if isinstance(state.get("lanes"), dict) else {}
        controller = lanes.get("controller_daemon") if isinstance(lanes.get("controller_daemon"), dict) else {}
        backvoice_worker = lanes.get("backvoice_worker") if isinstance(lanes.get("backvoice_worker"), dict) else {}
        backvoice_gateway = lanes.get("backvoice_gateway") if isinstance(lanes.get("backvoice_gateway"), dict) else {}
        main_gateway = lanes.get("main_gateway") if isinstance(lanes.get("main_gateway"), dict) else {}
        body_loop = lanes.get("body_loop") if isinstance(lanes.get("body_loop"), dict) else {}

        expect(set(state.get("migratedHealthyLaneIds") or []) == {"controller_daemon", "backvoice_worker"}, "controller daemon and backvoice worker should be migrated healthy lanes", failures)
        expect(set(state.get("readyForCutoverLaneIds") or []) == {"backvoice_gateway", "main_gateway"}, "backvoice gateway and main gateway should be ready for cutover", failures)
        expect(set(state.get("blockedLaneIds") or []) == {"body_loop"}, "body loop should remain blocked", failures)
        expect(str(controller.get("inventoryStatus") or "") == "migrated_healthy", "controller daemon inventory status should be migrated_healthy", failures)
        expect(str(backvoice_worker.get("inventoryStatus") or "") == "migrated_healthy", "backvoice worker inventory status should be migrated_healthy", failures)
        expect(str(backvoice_gateway.get("inventoryStatus") or "") == "ready_for_cutover", "backvoice gateway inventory status should be ready_for_cutover", failures)
        expect(str(main_gateway.get("inventoryStatus") or "") == "ready_for_cutover", "main gateway inventory status should be ready_for_cutover", failures)
        expect(bool(backvoice_gateway.get("cutoverAllowed")), "backvoice gateway inventory gate should allow first cutover", failures)
        expect(bool(main_gateway.get("cutoverAllowed")), "main gateway inventory gate should allow first cutover", failures)
        expect(bool(controller.get("replaceAllowed")), "controller daemon inventory should allow forced replace after migration", failures)
        expect(bool(backvoice_worker.get("replaceAllowed")), "backvoice worker inventory should allow forced replace after migration", failures)
        expect(str(state.get("nextCandidateLaneId") or "") == "main_gateway", "main gateway should be the next WinSW cutover candidate after the new inventory ordering", failures)
        expect(not bool(body_loop.get("cutoverAllowed")), "body loop inventory gate should block cutover", failures)
        expect(
            "body_loop_winsw_helper_missing" in (body_loop.get("blockingGaps") or []),
            "body loop inventory should stay blocked when the helper/template/service surfaces are not present",
            failures,
        )
        gate = me_anna_ctl_core.winsw_inventory_gate(workspace, "backvoice_gateway")
        expect(bool(gate.get("cutoverAllowed")), "inventory gate helper should allow the backvoice gateway lane once prerequisites are mapped", failures)
        expect(not bool(gate.get("replaceAllowed")), "inventory gate helper should not mark an unmigrated gateway lane as replace-allowed", failures)
        expect((workspace / me_anna_ctl_core.WINSW_INVENTORY_STATE_REL).exists(), "aggregate WinSW inventory state file should be written", failures)
        expect(me_anna_ctl_core.winsw_inventory_lane_path(workspace, "controller_daemon").exists(), "per-lane controller inventory file should be written", failures)
        autostart = me_anna_ctl_core.backvoice_worker_autostart_state(workspace)
        expect(str(autostart.get("manager") or "") == "winsw_service", "backvoice worker autostart should resolve through the WinSW service after migration", failures)
        expect(bool(autostart.get("autoStartEnabled")), "backvoice worker autostart should stay enabled under WinSW", failures)
    finally:
        me_anna_ctl_core.query_windows_service_details = original_query_windows_service_details
        me_anna_ctl_core.query_scheduled_task_details = original_query_scheduled_task_details
        me_anna_ctl_core.backvoice_gateway.build_runtime_state = original_backvoice_gateway_runtime
        me_anna_ctl_core.main_gateway_health_probe = original_main_gateway_health_probe
        me_anna_ctl_core.list_main_gateway_processes = original_list_main_gateway_processes
        me_anna_ctl_core.gateway_loopback_reachable = original_gateway_loopback_reachable
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: winsw_inventory_review_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
