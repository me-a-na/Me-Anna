#!/usr/bin/env python3
"""Focused regression for fast-path gateway guardian runtime reads."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_ctl_core as ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="gateway-guardian-fastpath-"))

    original_query_service = ctl.query_windows_service_details
    original_query_task = ctl.query_scheduled_task_details
    original_guardian_processes = ctl.gateway_port_guardian_processes
    original_process_exists = ctl.process_exists
    original_startup_cmd = ctl.gateway_port_guardian_startup_cmd_path
    try:
        startup_path = workspace / "startup" / "openclaw-gateway-port-guardian-fastlane-18790.cmd"
        ctl.gateway_port_guardian_startup_cmd_path = lambda: startup_path
        helper_path = workspace / ctl.MAIN_GATEWAY_WINSW_HELPER_REL
        helper_path.parent.mkdir(parents=True, exist_ok=True)
        helper_path.write_text("", encoding="utf-8")

        scan_calls = {"count": 0}

        def fail_scan(_workspace: pathlib.Path):
            scan_calls["count"] += 1
            raise AssertionError("guardian process scan should be skipped in clear WinSW-retired and no-owner cases")

        ctl.gateway_port_guardian_processes = fail_scan
        ctl.query_windows_service_details = lambda _workspace, service_name: {"name": service_name, "state": "Running", "started": True}
        ctl.query_scheduled_task_details = lambda _workspace, task_name: {}
        retired_state = ctl.build_gateway_port_guardian_runtime(workspace)
        expect(scan_calls["count"] == 0, "WinSW-retired guardian runtime should skip the expensive process scan", failures)
        expect(ctl.coerce_text(retired_state.get("startupMode")) == "winsw_service", "WinSW-retired runtime should resolve startupMode=winsw_service", failures)
        expect("retired under winsw supervision" in ctl.coerce_text(retired_state.get("summary")).lower(), "WinSW-retired runtime should report retired guardian summary", failures)

        scan_calls["count"] = 0
        ctl.query_windows_service_details = lambda _workspace, service_name: {}
        ctl.query_scheduled_task_details = lambda _workspace, task_name: {}
        empty_state = ctl.build_gateway_port_guardian_runtime(workspace)
        expect(scan_calls["count"] == 0, "temp-workspace with no plausible guardian owner should skip the process scan", failures)
        expect(ctl.coerce_text(empty_state.get("startupMode")) == "none", "no-owner temp runtime should resolve startupMode=none", failures)

        write_json(
            workspace / ctl.GUARDIAN_STATE_REL,
            {
                "guardianPid": 4242,
                "running": True,
                "startupMode": "scheduled_task",
                "lastCheckAt": ctl.now_iso(),
            },
        )
        scan_calls["count"] = 0

        def scan_running(_workspace: pathlib.Path):
            scan_calls["count"] += 1
            return [
                {
                    "processId": 4242,
                    "name": "powershell.exe",
                    "commandLine": "powershell -File gateway-port-guardian.ps1 -Profile fastlane -Port 18790",
                    "startedAt": ctl.now_iso(),
                }
            ]

        ctl.gateway_port_guardian_processes = scan_running
        ctl.process_exists = lambda pid: int(pid) == 4242
        ctl.query_windows_service_details = lambda _workspace, service_name: {}
        ctl.query_scheduled_task_details = lambda _workspace, task_name: {"enabled": True, "state": "Ready"}
        active_state = ctl.build_gateway_port_guardian_runtime(workspace)
        expect(scan_calls["count"] == 1, "scheduled-task guardian cases should still use the live process scan", failures)
        expect(bool(active_state.get("running")), "scheduled-task guardian runtime should report running when the scan finds a live guardian", failures)
    finally:
        ctl.query_windows_service_details = original_query_service
        ctl.query_scheduled_task_details = original_query_task
        ctl.gateway_port_guardian_processes = original_guardian_processes
        ctl.process_exists = original_process_exists
        ctl.gateway_port_guardian_startup_cmd_path = original_startup_cmd
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS gateway_guardian_runtime_fastpath_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
