#!/usr/bin/env python3
"""Focused selftest for controller daemon ownership and canonical hot-read selection."""

from __future__ import annotations

import pathlib
import tempfile
import json

import me_anna_ctl_rpc as rpc
import me_anna_ctl_runtime as runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="controller-daemon-ownership-"))
    lifecycle = workspace / "brain" / "_state" / "lifecycle"
    lifecycle.mkdir(parents=True, exist_ok=True)

    original_daemon_ready_state = rpc.daemon_ready_state
    original_start_daemon_process = rpc.start_daemon_process
    original_controller_service_observation = rpc.controller_service_observation
    original_invoke_controller_winsw_action = rpc.invoke_controller_winsw_action
    original_cleanup_rogue_local_daemons = rpc.cleanup_rogue_local_daemons
    original_hot_call_daemon_observation = rpc.hot_call_daemon_observation
    original_load_token = rpc.load_token
    original_process_exists = rpc.process_exists
    original_port_open = rpc.port_open
    original_urlopen = rpc.urllib.request.urlopen
    original_runtime_observation = runtime.ctl_rpc.canonical_daemon_observation
    original_runtime_process_alive = runtime._process_alive

    try:
        healthy_state = {
            "status": "PASS",
            "ready": True,
            "host": "127.0.0.1",
            "port": 18798,
            "pid": 19112,
            "daemonOrigin": "winsw_service_owned",
            "serviceManagedWorkspace": True,
            "ownershipWarnings": [],
        }

        start_calls = {"count": 0}

        def fail_start(_workspace: pathlib.Path) -> dict:
            start_calls["count"] += 1
            return {"status": "FAIL", "reason": "should_not_spawn_local"}

        rpc.daemon_ready_state = lambda _workspace: dict(healthy_state)
        rpc.start_daemon_process = fail_start
        rpc.controller_service_observation = lambda _workspace: {"manager": "winsw_service", "serviceExists": True, "serviceStarted": True}
        cleanup_calls = {"count": 0}

        def cleanup_probe(_workspace: pathlib.Path) -> dict:
            cleanup_calls["count"] += 1
            return {"status": "PASS", "killedPids": []}

        rpc.cleanup_rogue_local_daemons = cleanup_probe
        boot = rpc.bootstrap_and_wait_ready(workspace, timeout_seconds=3)
        expect(str(boot.get("status")) == "PASS", "service-managed healthy bootstrap should pass", failures)
        expect(start_calls["count"] == 0, "service-managed healthy bootstrap must not spawn a local daemon", failures)
        expect(cleanup_calls["count"] == 0, "service-managed healthy bootstrap should not clean up when no rogue daemon instances are present", failures)

        sequence = {"ready": 0, "winsw": 0, "start": 0}

        def delayed_ready(_workspace: pathlib.Path) -> dict | None:
            if sequence["ready"] >= 1:
                return dict(healthy_state)
            return None

        def winsw_start(_workspace: pathlib.Path, action: str, *, timeout_seconds: int = 120) -> dict:
            sequence["winsw"] += 1
            sequence["ready"] = 1
            return {"status": "PASS", "action": action, "timeout": timeout_seconds}

        def counted_start(_workspace: pathlib.Path) -> dict:
            sequence["start"] += 1
            return {"status": "PASS", "pid": 9816, "port": 18796}

        rpc.daemon_ready_state = delayed_ready
        rpc.start_daemon_process = counted_start
        rpc.controller_service_observation = lambda _workspace: {"manager": "winsw_service", "serviceExists": True, "serviceStarted": False}
        rpc.invoke_controller_winsw_action = winsw_start
        cleanup_calls["count"] = 0
        boot = rpc.bootstrap_and_wait_ready(workspace, timeout_seconds=3)
        expect(str(boot.get("status")) == "PASS", "service-managed stopped bootstrap should recover through WinSW", failures)
        expect(sequence["winsw"] == 1, "service-managed stopped bootstrap should use the WinSW helper once", failures)
        expect(sequence["start"] == 0, "service-managed stopped bootstrap must not spawn a local daemon", failures)
        expect(cleanup_calls["count"] == 0, "service-managed stopped bootstrap should not clean up when no rogue daemon instances are present", failures)

        local_sequence = {"ready": False, "start": 0}

        def local_ready(_workspace: pathlib.Path) -> dict | None:
            if local_sequence["ready"]:
                return {
                    "status": "PASS",
                    "ready": True,
                    "host": "127.0.0.1",
                    "port": 18797,
                    "pid": 22222,
                    "daemonOrigin": "bootstrap_local",
                    "serviceManagedWorkspace": False,
                    "ownershipWarnings": [],
                }
            return None

        def local_start(_workspace: pathlib.Path) -> dict:
            local_sequence["start"] += 1
            local_sequence["ready"] = True
            return {"status": "PASS", "pid": 22222, "port": 18797}

        rpc.daemon_ready_state = local_ready
        rpc.start_daemon_process = local_start
        rpc.controller_service_observation = lambda _workspace: {"manager": "manual", "serviceExists": False, "serviceStarted": False}
        rpc.invoke_controller_winsw_action = lambda _workspace, action, *, timeout_seconds=120: {"status": "FAIL", "reason": f"unexpected_winsw_{action}"}
        boot = rpc.bootstrap_and_wait_ready(workspace, timeout_seconds=3)
        expect(str(boot.get("status")) == "PASS", "non-service workspace bootstrap should still pass", failures)
        expect(local_sequence["start"] == 1, "non-service workspace bootstrap should still use local daemon spawn", failures)

        canonical = rpc.choose_canonical_daemon_instance(
            workspace,
            instances=[
                {"pid": 9816, "port": 18796, "origin": "bootstrap_local", "ready": True},
                {"pid": 19112, "port": 18798, "origin": "winsw_service_owned", "ready": True},
            ],
            service_state={"manager": "winsw_service", "serviceExists": True, "serviceStarted": True},
        )
        expect(int(canonical.get("pid") or 0) == 19112, "canonical daemon should prefer the WinSW-owned process over a bootstrap local daemon", failures)

        runtime.ctl_rpc.canonical_daemon_observation = lambda _workspace: {
            "state": {"pid": 19112, "ready": True, "daemonOrigin": "winsw_service_owned", "serviceManagedWorkspace": True},
            "rogueInstances": [],
        }
        runtime._process_alive = lambda pid: pid in {9816, 19112}
        refresh_required = runtime._hot_state_requires_refresh(
            workspace,
            {
                "available": True,
                "latestTurn": {"sessionKey": "agent:main:test"},
                "controllerDaemonState": {"pid": 9816},
            },
        )
        expect(refresh_required, "hot-read validation should refresh when cached pid is not the canonical service-owned daemon", failures)

        class FakeResponse:
            def __init__(self, payload: dict) -> None:
                self._payload = json.dumps(payload).encode("utf-8")

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self) -> bytes:
                return self._payload

        clean_observation = {
            "serviceState": {"manager": "winsw_service", "serviceExists": True, "serviceStarted": True, "rogueDaemonPids": []},
            "state": {
                "ready": True,
                "host": "127.0.0.1",
                "port": 18798,
                "pid": 19112,
                "daemonOrigin": "winsw_service_owned",
                "serviceManagedWorkspace": True,
                "ownershipWarnings": [],
            },
            "rogueInstances": [],
        }
        rpc.hot_call_daemon_observation = lambda _workspace: dict(clean_observation)
        rpc.load_token = lambda _workspace: "token"
        rpc.process_exists = lambda _pid: True
        rpc.port_open = lambda _host, _port, timeout_seconds=0.5: True
        rpc.urllib.request.urlopen = lambda request, timeout=0: FakeResponse(
            {
                "status": "PASS",
                "reason": "ok",
                "controllerDaemonState": clean_observation["state"],
            }
        )
        cleanup_calls["count"] = 0
        clean_call = rpc.call_method(workspace, "turn.start", {"prompt": "who are you?"}, timeout_seconds=10)
        expect(str(clean_call.get("status")) == "PASS", "clean hot RPC should still pass", failures)
        expect(cleanup_calls["count"] == 0, "clean service-managed hot RPC should not trigger rogue cleanup", failures)

        rogue_observation = {
            "serviceState": {"manager": "winsw_service", "serviceExists": True, "serviceStarted": True, "rogueDaemonPids": [9816]},
            "state": {
                "ready": True,
                "host": "127.0.0.1",
                "port": 18798,
                "pid": 19112,
                "daemonOrigin": "winsw_service_owned",
                "serviceManagedWorkspace": True,
                "ownershipWarnings": ["controller_daemon_rogue_local_processes_present"],
            },
            "rogueInstances": [{"pid": 9816, "origin": "bootstrap_local"}],
        }
        rpc.hot_call_daemon_observation = lambda _workspace: dict(rogue_observation)
        cleanup_calls["count"] = 0
        rogue_call = rpc.call_method(workspace, "turn.start", {"prompt": "who are you?"}, timeout_seconds=10)
        expect(str(rogue_call.get("status")) == "PASS", "rogue hot RPC should still return the daemon response", failures)
        expect(cleanup_calls["count"] == 1, "service-managed hot RPC should trigger cleanup when rogue daemon instances are present", failures)
    finally:
        rpc.daemon_ready_state = original_daemon_ready_state
        rpc.start_daemon_process = original_start_daemon_process
        rpc.controller_service_observation = original_controller_service_observation
        rpc.invoke_controller_winsw_action = original_invoke_controller_winsw_action
        rpc.cleanup_rogue_local_daemons = original_cleanup_rogue_local_daemons
        rpc.hot_call_daemon_observation = original_hot_call_daemon_observation
        rpc.load_token = original_load_token
        rpc.process_exists = original_process_exists
        rpc.port_open = original_port_open
        rpc.urllib.request.urlopen = original_urlopen
        runtime.ctl_rpc.canonical_daemon_observation = original_runtime_observation
        runtime._process_alive = original_runtime_process_alive

    if failures:
        raise SystemExit("FAIL controller_daemon_ownership_selftest\n- " + "\n- ".join(failures))
    print("PASS controller_daemon_ownership_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
