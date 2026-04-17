#!/usr/bin/env python3
"""Regression selftest for shared self-topology overlay runtime context."""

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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="self-topology-overlay-"))
    original_process_exists = me_anna_ctl_core.process_exists
    original_load_openclaw_profile_config = me_anna_ctl_core.load_openclaw_profile_config
    try:
        write_json(
            workspace / me_anna_ctl_core.SELF_TOPOLOGY_REGISTRY_REL,
            {
                "kind": "me_anna_self_topology_registry_v1",
                "version": 1,
                "organs": [
                    {"organId": "controller_daemon", "label": "Controller Daemon", "defaultState": "active"},
                    {"organId": "temporal_worker", "label": "Temporal Worker", "defaultState": "active"},
                    {"organId": "temporal_orchestration", "label": "Temporal Orchestration", "defaultState": "active"},
                ],
                "capabilities": [],
            },
        )
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_STATE_REL,
            {
                "pid": 1111,
                "ready": True,
                "summary": "Controller daemon is ready.",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.TEMPORAL_WORKER_STATE_REL,
            {
                "pid": 2222,
                "running": True,
                "summary": "Temporal worker is running.",
                "taskQueue": "default",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.me_anna_temporal_runtime.TEMPORAL_RUNTIME_STATE_REL,
            {
                "configured": True,
                "connected": True,
                "summary": "Temporal runtime is connected.",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.me_anna_temporal_mirror.TEMPORAL_MIRROR_STATE_REL,
            {
                "entries": [{"mirrorStatus": "synced"}],
                "summary": "Temporal mirror is synced.",
            },
        )

        process_exists_calls: list[int] = []

        def fake_process_exists(pid: int) -> bool:
            process_exists_calls.append(int(pid))
            return pid in {1111, 2222}

        me_anna_ctl_core.process_exists = fake_process_exists
        me_anna_ctl_core.load_openclaw_profile_config = lambda: {
            "notifications": {"telegram": {"enabled": True}},
            "agents": {"defaults": {"model": {"primary": "gpt-5.4"}}},
        }

        conn = me_anna_ctl_core.connect_db(workspace)
        try:
            runtime = me_anna_ctl_core.ensure_runtime_defaults(
                {
                    "gatewayPortGuardianState": {},
                    "gatewayServiceState": {"manager": "winsw_service", "serviceStarted": True},
                }
            )
            self_topology, self_capabilities, self_topology_summary = me_anna_ctl_core.build_self_topology_runtime(
                workspace,
                conn,
                runtime,
                commitments=[],
                operator_messages={"pendingCount": 1},
                gateway_lifecycle={"summary": "Gateway is healthy."},
                operator_reciprocity={"summary": "Operator reciprocity is healthy."},
                persist=False,
            )
        finally:
            conn.close()

        expect(process_exists_calls.count(1111) == 1, "controller daemon PID should be checked once per topology build", failures)
        expect(process_exists_calls.count(2222) == 1, "temporal worker PID should be checked once per topology build", failures)
        expect(len(process_exists_calls) == 2, "overlay context should avoid per-organ repeated process checks", failures)
        expect(isinstance(self_topology, dict) and isinstance(self_topology.get("organs"), list), "self topology runtime should still build normally", failures)
        expect(self_capabilities == [], "self topology regression fixture should preserve empty capabilities", failures)
        expect(isinstance(self_topology_summary, dict), "self topology summary should still be produced", failures)
    finally:
        me_anna_ctl_core.process_exists = original_process_exists
        me_anna_ctl_core.load_openclaw_profile_config = original_load_openclaw_profile_config
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for message in failures:
            print(f"FAIL: {message}")
        return 1

    print("PASS: self_topology_overlay_context_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
