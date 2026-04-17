#!/usr/bin/env python3
"""Regression selftest for WinSW-aware guardian healing path selection."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="healing-guardian-winsw-"))
    original_build_gateway_service_state = me_anna_ctl_core.build_gateway_service_state
    original_run_gateway_port_guardian_supervision_action = me_anna_ctl_core.run_gateway_port_guardian_supervision_action
    original_run_subprocess = me_anna_ctl_core.run_subprocess
    try:
        legacy_script = workspace / "brain" / "tools" / "gateway-restart-autoresume.ps1"
        legacy_script.parent.mkdir(parents=True, exist_ok=True)
        legacy_script.write_text("Write-Output '{}'\n", encoding="utf-8")

        winsw_calls: list[dict[str, object]] = []
        subprocess_calls: list[list[str]] = []

        me_anna_ctl_core.build_gateway_service_state = lambda workspace_arg: {
            "manager": "winsw_service",
            "serviceExists": True,
            "summary": "Main gateway service is installed under WinSW and running.",
        }

        def fake_winsw_action(workspace_arg: pathlib.Path, *, timeout_seconds: int = 45) -> dict[str, object]:
            winsw_calls.append({"workspace": str(workspace_arg), "timeoutSeconds": timeout_seconds})
            return {
                "status": "PASS",
                "reason": "main gateway is running under WinSW with guardian retired",
                "artifactPath": str(workspace_arg / "brain" / "_state" / "lifecycle" / "gateway-service-state.json"),
                "evidencePaths": [str(me_anna_ctl_core.GATEWAY_SERVICE_STATE_REL)],
                "parsed": {"via": "winsw_helper"},
                "serviceState": {"manager": "winsw_service", "serviceStarted": True},
                "guardianState": {"running": False},
                "action": "cleanup",
            }

        def fake_run_subprocess(cmd: list[str], cwd: pathlib.Path, timeout: int):
            subprocess_calls.append(list(cmd))
            return True, 0, "{}", ""

        me_anna_ctl_core.run_gateway_port_guardian_supervision_action = fake_winsw_action
        me_anna_ctl_core.run_subprocess = fake_run_subprocess

        winsw_result = me_anna_ctl_core.run_guardian_healing_action(
            workspace,
            {"summary": "healing guardian restart"},
            timeout_seconds=45,
        )

        expect(len(winsw_calls) == 1, "WinSW-managed guardian healing should delegate to the WinSW supervision helper", failures)
        expect(not subprocess_calls, "WinSW-managed guardian healing must not invoke the legacy autoresume script", failures)
        expect(str(winsw_result.get("status")) == "PASS", "WinSW-managed guardian healing should return the delegated PASS result", failures)
        expect(str(winsw_result.get("executionPath")) == "winsw_service", "WinSW-managed guardian healing should report winsw_service executionPath", failures)
        expect(str(winsw_result.get("action")) == "cleanup", "WinSW-managed guardian healing should preserve the delegated action", failures)

        winsw_calls.clear()
        subprocess_calls.clear()
        me_anna_ctl_core.build_gateway_service_state = lambda workspace_arg: {
            "manager": "scheduled_task_guardian",
            "serviceExists": False,
            "summary": "Main gateway is supervised by the legacy guardian.",
        }

        def fake_legacy_subprocess(cmd: list[str], cwd: pathlib.Path, timeout: int):
            subprocess_calls.append(list(cmd))
            payload = {
                "status": "PASS",
                "reason": "legacy guardian restart completed",
                "resultClass": "legacy_guardian_restart",
                "resumeOutcome": "resume_not_requested",
                "artifactPath": str(workspace / "brain" / "_state" / "lifecycle" / "gateway-restart-autoresume-last.json"),
            }
            return True, 0, json.dumps(payload), ""

        me_anna_ctl_core.run_subprocess = fake_legacy_subprocess

        legacy_result = me_anna_ctl_core.run_guardian_healing_action(
            workspace,
            {"summary": "healing guardian restart"},
            timeout_seconds=45,
        )

        expect(not winsw_calls, "Legacy guardian healing should not delegate to the WinSW supervision helper", failures)
        expect(len(subprocess_calls) == 1, "Legacy guardian healing should still invoke the autoresume script once", failures)
        expect(
            any("gateway-restart-autoresume.ps1" in str(part) for part in subprocess_calls[0]),
            "Legacy guardian healing should invoke gateway-restart-autoresume.ps1",
            failures,
        )
        expect(str(legacy_result.get("status")) == "PASS", "Legacy guardian healing should preserve the autoresume PASS result", failures)
        expect(str(legacy_result.get("executionPath")) == "guardian_script", "Legacy guardian healing should report guardian_script executionPath", failures)
    finally:
        me_anna_ctl_core.build_gateway_service_state = original_build_gateway_service_state
        me_anna_ctl_core.run_gateway_port_guardian_supervision_action = original_run_gateway_port_guardian_supervision_action
        me_anna_ctl_core.run_subprocess = original_run_subprocess
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for message in failures:
            print(f"FAIL: {message}")
        return 1

    print("PASS: healing_guardian_winsw_path_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
