#!/usr/bin/env python3
"""Body loop WinSW/service-state regression selftest."""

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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="body-loop-winsw-"))
    (workspace / "brain" / "_state" / "body").mkdir(parents=True, exist_ok=True)
    original_query_windows_service_details = me_anna_ctl_core.query_windows_service_details
    original_query_scheduled_task_details = me_anna_ctl_core.query_scheduled_task_details
    original_body_loop_worker_processes = me_anna_ctl_core.body_loop_worker_processes
    original_process_exists = me_anna_ctl_core.process_exists
    original_body_loop_startup_cmd_path = me_anna_ctl_core.body_loop_startup_cmd_path
    try:
        startup_cmd = workspace / "startup" / "openclaw-body-loop-fastlane.cmd"
        startup_cmd.parent.mkdir(parents=True, exist_ok=True)
        startup_cmd.write_text("@echo off\n", encoding="utf-8")
        me_anna_ctl_core.body_loop_startup_cmd_path = lambda: startup_cmd

        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_LOCK_REL,
            {
                "pid": os.getpid(),
                "startedAt": me_anna_ctl_core.now_iso(),
                "token": "test-lock",
                "executionContext": "body_v1",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_GUARDIAN_LOCK_REL,
            {
                "pid": 999999,
                "startedAt": me_anna_ctl_core.now_iso(),
                "token": "guardian-lock",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_STATE_REL,
            {
                "available": True,
                "running": False,
                "workerPid": 0,
                "canonicalPid": 0,
                "canonicalStartedAt": "",
                "canonicalSource": "",
                "singletonState": "not_running",
                "lastSingletonDecision": "none",
                "lastSingletonDecisionAt": "2026-04-01T15:13:33Z",
                "summary": "stale body loop state",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_GUARDIAN_STATE_REL,
            {
                "updatedAt": "2026-04-01T15:13:33Z",
                "guardianHeartbeatAt": "2026-04-01T15:13:33Z",
                "summary": "stale guardian state",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_SERVICE_STATE_REL,
            {"kind": "me_anna_body_loop_service_state_v1", "available": True, "summary": "placeholder"},
        )
        (workspace / me_anna_ctl_core.BODY_LOOP_WINSW_HELPER_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BODY_LOOP_WINSW_HELPER_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.BODY_LOOP_WINSW_TEMPLATE_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BODY_LOOP_WINSW_TEMPLATE_REL).write_text("", encoding="utf-8")
        (workspace / me_anna_ctl_core.BODY_LOOP_VISIBLE_WINDOW_REL).parent.mkdir(parents=True, exist_ok=True)
        (workspace / me_anna_ctl_core.BODY_LOOP_VISIBLE_WINDOW_REL).write_text("", encoding="utf-8")

        me_anna_ctl_core.body_loop_worker_processes = lambda workspace_arg: [
            {
                "processId": os.getpid(),
                "name": "python.exe",
                "commandLine": f"python {workspace_arg}\\brain\\tools\\body_v1_tick_once.py --workspace {workspace_arg} --loop",
                "startedAt": me_anna_ctl_core.now_iso(),
            }
        ]
        me_anna_ctl_core.process_exists = lambda pid: int(pid or 0) == os.getpid()
        me_anna_ctl_core.query_scheduled_task_details = lambda workspace_arg, task_name: (
            {"taskName": task_name, "enabled": True, "state": "Ready", "execute": "wscript.exe", "arguments": f"\"{workspace_arg}\""}
            if task_name == me_anna_ctl_core.BODY_LOOP_STARTUP_TASK_NAME
            else {}
        )
        me_anna_ctl_core.query_windows_service_details = lambda workspace_arg, service_name: {}

        body_state = me_anna_ctl_core.build_body_loop_runtime(workspace, None)
        expect(bool(body_state.get("running")), "body runtime should report running when the live worker and lock agree", failures)
        expect(int(body_state.get("canonicalPid") or 0) == os.getpid(), "body runtime should promote the live worker to canonicalPid", failures)
        expect(str(body_state.get("singletonState") or "") == "healthy", "body runtime should report singletonState=healthy when one worker owns the lock", failures)
        expect(str(body_state.get("canonicalSource") or "") == "lock_pid_match", "body runtime should prefer lock_pid_match as canonical source when lock and worker agree", failures)
        repaired_loop_state = me_anna_ctl_core.read_json(workspace / me_anna_ctl_core.BODY_LOOP_STATE_REL, {})
        expect(int((repaired_loop_state if isinstance(repaired_loop_state, dict) else {}).get("workerPid") or 0) == os.getpid(), "body runtime should repair stale body-loop-state workerPid to the live worker", failures)
        expect(int((repaired_loop_state if isinstance(repaired_loop_state, dict) else {}).get("canonicalPid") or 0) == os.getpid(), "body runtime should repair stale body-loop-state canonicalPid to the live worker", failures)
        expect(str((repaired_loop_state if isinstance(repaired_loop_state, dict) else {}).get("singletonState") or "") == "healthy", "body runtime should repair stale body-loop-state singleton truth", failures)

        service_state = me_anna_ctl_core.build_body_loop_service_state(workspace, None)
        expect(str(service_state.get("manager") or "") == "scheduled_task_guardian", "body service state should report scheduled_task_guardian before cutover", failures)
        expect(bool(service_state.get("compliant")), "body service state should be compliant on the clean guardian path", failures)

        inventory = me_anna_ctl_core.build_body_loop_winsw_inventory(workspace, None)
        expect(str(inventory.get("inventoryStatus") or "") == "ready_for_cutover", "body inventory should report ready_for_cutover after readiness hardening lands", failures)
        expect(bool(inventory.get("cutoverAllowed")), "body inventory should allow first cutover once helper/template/viewer/service-state exist and singleton truth is healthy", failures)

        me_anna_ctl_core.body_loop_winsw_root(workspace).mkdir(parents=True, exist_ok=True)
        me_anna_ctl_core.body_loop_winsw_exe_path(workspace).write_text("", encoding="utf-8")
        me_anna_ctl_core.body_loop_winsw_config_path(workspace).write_text("<service />", encoding="utf-8")
        if startup_cmd.exists():
            startup_cmd.unlink()
        me_anna_ctl_core.query_windows_service_details = lambda workspace_arg, service_name: (
            {
                "name": service_name,
                "state": "Running",
                "started": True,
                "startMode": "Auto",
                "pathName": str(me_anna_ctl_core.body_loop_winsw_exe_path(workspace_arg)),
                "startName": f".\\{os.environ.get('USERNAME', '')}",
            }
            if service_name == me_anna_ctl_core.BODY_LOOP_WINSW_SERVICE_NAME
            else {}
        )
        me_anna_ctl_core.query_scheduled_task_details = lambda workspace_arg, task_name: (
            {"taskName": task_name, "enabled": False, "state": "Disabled", "execute": "wscript.exe", "arguments": f"\"{workspace_arg}\""}
            if task_name == me_anna_ctl_core.BODY_LOOP_STARTUP_TASK_NAME
            else {}
        )

        migrated_service_state = me_anna_ctl_core.build_body_loop_service_state(workspace, None)
        expect(str(migrated_service_state.get("manager") or "") == "winsw_service", "body service state should report winsw_service after cutover", failures)
        expect(bool(migrated_service_state.get("compliant")), "body service state should be compliant for the running current-user service with retired legacy startup", failures)
        migrated_loop_state = me_anna_ctl_core.read_json(workspace / me_anna_ctl_core.BODY_LOOP_STATE_REL, {})
        migrated_loop_state = migrated_loop_state if isinstance(migrated_loop_state, dict) else {}
        expect(
            str(migrated_loop_state.get("lastUpdatedAt") or "") != "2026-04-01T15:13:33Z",
            "WinSW body runtime should publish a fresh inspection timestamp instead of stale guardian time",
            failures,
        )
        expect(
            str(migrated_loop_state.get("lastSingletonDecisionAt") or "") != "2026-04-01T15:13:33Z",
            "WinSW body runtime should publish a fresh singleton decision timestamp instead of stale guardian time",
            failures,
        )
        expect(
            str(migrated_loop_state.get("lastLoopSampleStatus") or "") == "no_fresh_sample",
            "WinSW body runtime should honestly report no fresh sample when no loop sample has been published yet",
            failures,
        )
        expect(
            "no fresh loop sample" in str(migrated_loop_state.get("summary") or "").lower(),
            "WinSW body runtime summary should disclose missing loop sample instead of looking stale silently",
            failures,
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_LATEST_SAMPLE_REL,
            {
                "kind": "me_anna_body_loop_latest_sample_v1",
                "status": "PASS",
                "at": "2026-04-01T15:13:33Z",
                "finishedAt": "2026-04-01T15:13:33Z",
                "summary": "old sample",
            },
        )
        stale_sample_state = me_anna_ctl_core.build_body_loop_runtime(workspace, None)
        expect(
            str(stale_sample_state.get("lastLoopSampleStatus") or "") == "stale_sample",
            "WinSW body runtime should not treat an old sample as fresh",
            failures,
        )
        expect(
            bool(stale_sample_state.get("lastLoopSampleFresh")) is False,
            "WinSW body runtime should mark old loop samples as not fresh",
            failures,
        )
        expect(
            "latest loop sample is stale" in str(stale_sample_state.get("summary") or "").lower(),
            "WinSW body runtime summary should disclose stale loop samples",
            failures,
        )

        migrated_inventory = me_anna_ctl_core.build_body_loop_winsw_inventory(workspace, None)
        expect(str(migrated_inventory.get("inventoryStatus") or "") == "migrated_healthy", "body inventory should report migrated_healthy once the service is live and canonical truth is healthy", failures)
        expect(bool(migrated_inventory.get("replaceAllowed")), "body inventory should allow forced replace after migration", failures)
    finally:
        me_anna_ctl_core.query_windows_service_details = original_query_windows_service_details
        me_anna_ctl_core.query_scheduled_task_details = original_query_scheduled_task_details
        me_anna_ctl_core.body_loop_worker_processes = original_body_loop_worker_processes
        me_anna_ctl_core.process_exists = original_process_exists
        me_anna_ctl_core.body_loop_startup_cmd_path = original_body_loop_startup_cmd_path
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: body_loop_winsw_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
