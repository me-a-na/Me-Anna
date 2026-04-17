#!/usr/bin/env python3
"""Focused selftest for controller hot-read stale-fast runtime behavior."""

from __future__ import annotations

import json
import pathlib
import tempfile
from datetime import datetime, timedelta, timezone

import me_anna_ctl_runtime as runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


class FakeCore:
    def __init__(self) -> None:
        self.refresh_calls = 0

    def refresh_controller_hot_read_state(self, workspace: pathlib.Path, *, include_synthetic: bool = False, force: bool = False) -> dict:
        self.refresh_calls += 1
        return {
            "available": True,
            "snapshotAt": now_iso(),
            "freshnessState": "fresh",
            "refreshInProgress": False,
            "lastRefreshCompletedAt": now_iso(),
            "lastRefreshDurationMs": 7,
            "lastRefreshFailureReason": "",
            "statusView": {"status": "PASS", "reason": "refreshed"},
            "recoverView": {"status": "PASS", "reason": "refreshed"},
        }

    def build_controller_hot_status_response(self, workspace: pathlib.Path, *, include_synthetic: bool = False) -> dict:
        raise AssertionError("request path should not build status view directly")

    def build_controller_hot_recover_response(self, workspace: pathlib.Path, *, include_synthetic: bool = False) -> dict:
        raise AssertionError("request path should not build recover view directly")

    def load_controller_hot_read_state(self, workspace: pathlib.Path) -> dict:
        return runtime._hot_read_state(workspace)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="controller-hot-read-runtime-"))
    state_path = workspace / runtime.CONTROLLER_HOT_READ_STATE_REL

    original_hot_call_daemon_observation = runtime.ctl_rpc.hot_call_daemon_observation
    original_process_exists = runtime.ctl_rpc.process_exists
    original_load_core = runtime._load_core
    original_process_alive = runtime._process_alive

    fake_core = FakeCore()

    matching_observation = {
        "state": {
            "ready": True,
            "host": "127.0.0.1",
            "port": 18794,
            "pid": 35292,
            "daemonOrigin": "winsw_service_owned",
            "serviceManagedWorkspace": True,
        },
        "serviceState": {"manager": "winsw_service", "serviceExists": True, "rogueDaemonPids": []},
        "rogueInstances": [],
    }

    try:
        runtime.ctl_rpc.hot_call_daemon_observation = lambda _workspace: dict(matching_observation)
        runtime.ctl_rpc.process_exists = lambda pid: int(pid or 0) == 35292
        runtime._process_alive = lambda pid: False
        runtime._load_core = lambda: fake_core

        fresh_state = {
            "kind": "me_anna_controller_hot_read_state_v1",
            "available": True,
            "snapshotAt": now_iso(),
            "freshnessState": "fresh",
            "refreshInProgress": False,
            "lastRefreshCompletedAt": now_iso(),
            "lastRefreshDurationMs": 11,
            "lastRefreshFailureReason": "",
            "statusView": {
                "status": "PASS",
                "reason": "fresh status",
                "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
                "controllerDaemonState": {"pid": 35292},
            },
            "recoverView": {
                "status": "PASS",
                "reason": "fresh recover",
                "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
                "controllerDaemonState": {"pid": 35292},
            },
        }
        write_json(state_path, fresh_state)
        expect(not runtime._hot_state_requires_refresh(workspace, fresh_state["statusView"]), "matching daemon pid should not invalidate a fresh cache on Windows", failures)

        fake_core.refresh_calls = 0
        fresh_result = runtime.status_get(workspace, {})
        expect(str(fresh_result.get("status")) == "PASS", "fresh cached status should pass", failures)
        expect(str((fresh_result.get("hotReadState") or {}).get("freshnessState")) == "fresh", "fresh cached status should preserve fresh freshness state", failures)
        expect(fake_core.refresh_calls == 0, "fresh cached status should not trigger a rebuild", failures)

        stale_iso = (datetime.now(timezone.utc) - timedelta(seconds=runtime.CONTROLLER_HOT_READ_STALE_SECONDS + 30)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        stale_state = dict(fresh_state)
        stale_state["snapshotAt"] = stale_iso
        stale_state["freshnessState"] = "fresh"
        stale_state["lastRefreshCompletedAt"] = stale_iso
        write_json(state_path, stale_state)
        before_stale = state_path.read_text(encoding="utf-8")
        stale_result = runtime.status_get(workspace, {})
        expect(str(stale_result.get("status")) == "PASS", "stale cached status should still return immediately", failures)
        expect(str((stale_result.get("hotReadState") or {}).get("freshnessState")) == "stale", "stale cached status should expose stale freshness state", failures)
        expect(fake_core.refresh_calls == 0, "stale cached status should not rebuild on the request path", failures)
        expect(state_path.read_text(encoding="utf-8") == before_stale, "stale cached status should not rewrite the hot-read cache file", failures)

        stale_recover = runtime.recover_get(workspace, {})
        expect(str(stale_recover.get("status")) == "PASS", "stale cached recover should still return immediately", failures)
        expect(str((stale_recover.get("hotReadState") or {}).get("freshnessState")) == "stale", "stale cached recover should expose stale freshness state", failures)

        if state_path.exists():
            state_path.unlink()
        missing_result = runtime.status_get(workspace, {})
        expect(str(missing_result.get("status")) == "PASS", "missing cache should return a bounded degraded operational response", failures)
        expect(str((missing_result.get("hotReadState") or {}).get("freshnessState")) == "missing", "missing cache should report missing freshness state", failures)
        expect(fake_core.refresh_calls == 0, "missing cache should not rebuild on the request path", failures)
        expect(not state_path.exists(), "missing cache request path should not materialize a new hot-read file", failures)

        stale_state["snapshotAt"] = stale_iso
        stale_state["freshnessState"] = "stale"
        write_json(state_path, stale_state)
        fake_core.refresh_calls = 0
        refresh_result = runtime.maintain_hot_read_cache(workspace, {})
        expect(str(refresh_result.get("status")) == "PASS", "maintenance refresh should run for stale hot-read state", failures)
        expect(fake_core.refresh_calls == 1, "maintenance refresh should call the controller hot-read refresh exactly once", failures)
    finally:
        runtime.ctl_rpc.hot_call_daemon_observation = original_hot_call_daemon_observation
        runtime.ctl_rpc.process_exists = original_process_exists
        runtime._load_core = original_load_core
        runtime._process_alive = original_process_alive

    if failures:
        raise SystemExit("FAIL controller_hot_read_runtime_selftest\n- " + "\n- ".join(failures))
    print("PASS controller_hot_read_runtime_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
