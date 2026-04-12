#!/usr/bin/env python3
"""Backvoice worker WinSW/service-state regression selftest."""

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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="backvoice-worker-winsw-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    original_query_windows_service_details = me_anna_ctl_core.query_windows_service_details
    original_query_scheduled_task_details = me_anna_ctl_core.query_scheduled_task_details
    try:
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
            workspace / me_anna_ctl_core.BACKVOICE_WORKER_GUARDIAN_LOCK_REL,
            {
                "pid": 999999,
                "acquiredAt": "2026-04-04T18:00:00Z",
                "workspace": str(workspace),
                "taskName": "OpenClaw Backvoice Worker (fastlane)",
            },
        )
        (workspace / "brain" / "_state" / "lifecycle" / "winsw" / "backvoice-worker").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle" / "winsw" / "backvoice-worker" / "MEAnnaBackvoiceWorker.exe").write_text("", encoding="utf-8")
        (workspace / "brain" / "_state" / "lifecycle" / "winsw" / "backvoice-worker" / "MEAnnaBackvoiceWorker.xml").write_text("<service />", encoding="utf-8")

        me_anna_ctl_core.query_windows_service_details = lambda workspace_arg, service_name: {
            "name": service_name,
            "state": "Running",
            "started": True,
            "startMode": "Auto",
            "pathName": str(me_anna_ctl_core.backvoice_worker_winsw_exe_path(workspace_arg)),
            "startName": f".\\{os.environ.get('USERNAME', '')}",
        }
        me_anna_ctl_core.query_scheduled_task_details = lambda workspace_arg, task_name: {
            "taskName": task_name,
            "enabled": False,
            "state": "Disabled",
            "arguments": f"\"{workspace_arg}\\brain\\tools\\backvoice-worker-guardian.ps1\" -WorkspaceRoot \"{workspace_arg}\"",
        }

        expect(
            me_anna_ctl_core.backvoice_worker_task_name(workspace) == "OpenClaw Backvoice Worker (fastlane)",
            "backvoice worker task name should come from the worker policy, not the gateway policy",
            failures,
        )
        worker_runtime = me_anna_ctl_core.build_backvoice_worker_runtime(workspace)
        expect(
            str(worker_runtime.get("kind") or "") == "me_anna_backvoice_worker_state_v1",
            "build_backvoice_worker_runtime should return worker state, not gateway state",
            failures,
        )
        expect(
            bool(worker_runtime.get("workerReady")),
            "worker runtime should preserve ready worker truth",
            failures,
        )
        service_state = me_anna_ctl_core.build_backvoice_worker_service_state(workspace)
        expect(
            str(service_state.get("manager") or "") == "winsw_service",
            "backvoice worker service state should report winsw_service when the service exists",
            failures,
        )
        expect(
            bool(service_state.get("compliant")),
            "backvoice worker service state should be compliant for a matching current-user service with disabled task",
            failures,
        )
        expect(
            "retired under winsw supervision" in str(service_state.get("guardianSummary") or "").lower(),
            "backvoice worker service state should retire the guardian once WinSW is healthy and the task is disabled",
            failures,
        )
    finally:
        me_anna_ctl_core.query_windows_service_details = original_query_windows_service_details
        me_anna_ctl_core.query_scheduled_task_details = original_query_scheduled_task_details
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: backvoice_worker_winsw_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
