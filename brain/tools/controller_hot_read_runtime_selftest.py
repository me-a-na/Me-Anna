#!/usr/bin/env python3
"""Focused selftest for controller hot-read stale-fast runtime behavior."""

from __future__ import annotations

import json
import pathlib
import tempfile
from datetime import datetime, timedelta, timezone

import me_anna_ctl_core as core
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
        self.body_loop_runtime_calls = 0
        self.body_loop_service_calls = 0

    def refresh_controller_hot_read_state(self, workspace: pathlib.Path, *, include_synthetic: bool = False, force: bool = False) -> dict:
        self.refresh_calls += 1
        return {
            "available": True,
            "snapshotAt": now_iso(),
            "freshnessState": "fresh",
            "refreshInProgress": False,
            "refreshRequestedAt": "",
            "refreshRequestedReason": "",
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

    def write_controller_hot_read_state(self, workspace: pathlib.Path, payload: dict) -> dict:
        write_json(pathlib.Path(workspace) / runtime.CONTROLLER_HOT_READ_STATE_REL, payload)
        return runtime._hot_read_state(workspace)

    def build_body_loop_runtime(self, workspace: pathlib.Path, conn=None) -> dict:
        self.body_loop_runtime_calls += 1
        return {
            "kind": "me_anna_body_loop_runtime_v1",
            "available": True,
            "running": True,
            "workerPid": 24680,
            "lastLoopSampleAt": now_iso(),
            "lastLoopSampleStatus": "PASS",
            "lastLoopSampleFresh": True,
            "lastUpdatedAt": now_iso(),
            "summary": "live body loop sample",
        }

    def build_body_loop_service_state(self, workspace: pathlib.Path, conn=None) -> dict:
        self.body_loop_service_calls += 1
        return {
            "kind": "me_anna_body_loop_service_state_v1",
            "available": True,
            "manager": "winsw_service",
            "serviceName": "MEAnnaBodyLoop",
            "serviceExists": True,
            "serviceStarted": True,
            "summary": "live body loop service",
        }

    def body_loop_supervision_mode(self, service_state: dict, body_state: dict) -> str:
        return "winsw_service"

    def body_loop_supervision_summary(self, service_state: dict, body_state: dict) -> str:
        return "Body loop service is installed under WinSW and running."


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="controller-hot-read-runtime-"))
    state_path = workspace / runtime.CONTROLLER_HOT_READ_STATE_REL

    original_hot_call_daemon_observation = runtime.ctl_rpc.hot_call_daemon_observation
    original_process_exists = runtime.ctl_rpc.process_exists
    original_load_core = runtime._load_core
    original_process_alive = runtime._process_alive
    original_hot_read_state = runtime._hot_read_state
    original_maintain_hot_read_cache = runtime.maintain_hot_read_cache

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

        compacted_sdk = core.compact_hot_read_sdk_runtime_state(
            {
                "kind": "sdk",
                "sdkAvailable": True,
                "summary": "ok",
                "latestMainTransportPolicy": {"huge": True},
                "backvoiceConsultCutoverState": {"huge": True},
            }
        )
        expect("latestMainTransportPolicy" not in compacted_sdk, "compacted sdk runtime should drop large transport payloads", failures)
        expect("backvoiceConsultCutoverState" not in compacted_sdk, "compacted sdk runtime should drop cutover state payloads", failures)

        compacted_workspace = core.compact_hot_read_active_self_workspace(
            {
                "summary": "workspace",
                "compiledProposalSet": [{"proposalId": "p1"}],
                "alwaysVisibleMemoryBlocks": [{"blockId": "b1"}],
                "compiledProposalSetSummary": "1 proposal",
            }
        )
        expect("compiledProposalSet" not in compacted_workspace, "compacted active self workspace should drop compiledProposalSet", failures)
        expect(compacted_workspace.get("compiledProposalCount") == 1, "compacted active self workspace should keep proposal count", failures)
        expect(compacted_workspace.get("alwaysVisibleMemoryBlockCount") == 1, "compacted active self workspace should keep memory block count", failures)

        fresh_state = {
            "kind": "me_anna_controller_hot_read_state_v1",
            "available": True,
            "snapshotAt": now_iso(),
            "freshnessState": "fresh",
            "refreshInProgress": False,
            "refreshRequestedAt": "",
            "refreshRequestedReason": "",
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
        expect(str(fresh_result.get("bodyLoopSummary")) == "live body loop sample", "fresh cached status should overlay live body-loop truth", failures)
        expect(str((fresh_result.get("bodyLoopState") or {}).get("lastLoopSampleStatus")) == "PASS", "fresh cached status should expose live loop sample status", failures)
        expect(str(fresh_result.get("bodyLoopSupervisionMode")) == "winsw_service", "fresh cached status should preserve WinSW body-loop ownership", failures)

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
        expect(str(stale_result.get("bodyLoopSummary")) == "live body loop sample", "stale cached status should still overlay live body-loop truth", failures)

        stale_recover = runtime.recover_get(workspace, {})
        expect(str(stale_recover.get("status")) == "PASS", "stale cached recover should still return immediately", failures)
        expect(str((stale_recover.get("hotReadState") or {}).get("freshnessState")) == "stale", "stale cached recover should expose stale freshness state", failures)

        requested_state = dict(fresh_state)
        requested_state["refreshRequestedAt"] = now_iso()
        requested_state["refreshRequestedReason"] = "operator_message_delivery_completed"
        write_json(state_path, requested_state)
        fake_core.refresh_calls = 0
        requested_result = runtime.status_get(workspace, {})
        expect(str(requested_result.get("status")) == "PASS", "refresh-requested cached status should still return immediately", failures)
        expect(str((requested_result.get("hotReadState") or {}).get("freshnessState")) == "stale", "refresh-requested cached status should expose stale freshness state", failures)
        expect(str((requested_result.get("hotReadState") or {}).get("refreshRequestedReason") or "") == "operator_message_delivery_completed", "refresh-requested cached status should preserve the pending refresh reason", failures)
        expect(fake_core.refresh_calls == 0, "refresh-requested cached status should not rebuild on the request path", failures)

        pid_mismatch_state = dict(fresh_state)
        pid_mismatch_state["snapshotAt"] = now_iso()
        pid_mismatch_state["lastRefreshCompletedAt"] = now_iso()
        pid_mismatch_state["statusView"] = {
            "status": "PASS",
            "reason": "fresh status",
            "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
            "controllerDaemonState": {"pid": 9816},
        }
        pid_mismatch_state["recoverView"] = {
            "status": "PASS",
            "reason": "fresh recover",
            "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
            "controllerDaemonState": {"pid": 9816},
        }
        write_json(state_path, pid_mismatch_state)
        fake_core.refresh_calls = 0
        pid_mismatch_result = runtime.status_get(workspace, {})
        expect(str(pid_mismatch_result.get("status")) == "PASS", "pid mismatch should still return PASS", failures)
        expect(str((pid_mismatch_result.get("hotReadState") or {}).get("freshnessState")) == "fresh", "pid mismatch repair should preserve a fresh hot-read view", failures)
        expect(fake_core.refresh_calls == 0, "pid mismatch should repair cached daemon truth without a full hot-read rebuild", failures)
        repaired_state = runtime._hot_read_state(workspace)
        repaired_status = repaired_state.get("statusView") if isinstance(repaired_state.get("statusView"), dict) else {}
        expect(int(((repaired_status.get("controllerDaemonState") or {}) if isinstance(repaired_status.get("controllerDaemonState"), dict) else {}).get("pid") or 0) == 35292, "pid mismatch repair should rewrite cached daemon pid", failures)

        staged_states = [
            {
                "available": True,
                "snapshotAt": now_iso(),
                "freshnessState": "fresh",
                "refreshInProgress": True,
                "lastRefreshCompletedAt": stale_iso,
                "lastRefreshDurationMs": 11,
                "lastRefreshFailureReason": "",
                "statusView": {
                    "status": "PASS",
                    "reason": "stale status",
                    "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
                    "controllerDaemonState": {"pid": 9816},
                },
                "recoverView": {
                    "status": "PASS",
                    "reason": "stale recover",
                    "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
                    "controllerDaemonState": {"pid": 9816},
                },
            },
            {
                "available": True,
                "snapshotAt": now_iso(),
                "freshnessState": "fresh",
                "refreshInProgress": False,
                "lastRefreshCompletedAt": now_iso(),
                "lastRefreshDurationMs": 7,
                "lastRefreshFailureReason": "",
                "statusView": {
                    "status": "PASS",
                    "reason": "refreshed",
                    "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
                    "controllerDaemonState": {"pid": 35292},
                },
                "recoverView": {
                    "status": "PASS",
                    "reason": "refreshed",
                    "latestTurn": {"sessionKey": "agent:main:telegram:direct:test"},
                    "controllerDaemonState": {"pid": 35292},
                },
            },
        ]
        runtime.maintain_hot_read_cache = lambda _workspace, _payload=None: {"status": "SKIP", "reason": "controller_hot_read_refresh_in_progress"}
        runtime._hot_read_state = lambda _workspace: dict(staged_states[0] if len(staged_states) == 1 else staged_states.pop(0))
        refreshed_during_in_progress = runtime.status_get(workspace, {})
        expect(str(refreshed_during_in_progress.get("status")) == "PASS", "refresh-in-progress pid mismatch should wait briefly and return the refreshed view when it lands", failures)
        expect(str((refreshed_during_in_progress.get("hotReadState") or {}).get("freshnessState")) == "fresh", "refresh-in-progress wait path should return a fresh view once the cache lands", failures)
        runtime.maintain_hot_read_cache = original_maintain_hot_read_cache
        runtime._hot_read_state = original_hot_read_state

        if state_path.exists():
            state_path.unlink()
        fake_core.refresh_calls = 0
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

        write_json(state_path, stale_state)
        fake_core.refresh_calls = 0
        background_result = runtime.maintain_hot_read_cache(workspace, {"background": True})
        expect(str(background_result.get("status")) == "SKIP", "background maintenance should not rebuild stale hot-read state", failures)
        expect(str(background_result.get("reason")) == "controller_hot_read_stale_background_suppressed", "background maintenance should explain stale suppression", failures)
        expect(fake_core.refresh_calls == 0, "background stale maintenance should not call controller hot-read refresh", failures)
    finally:
        runtime.ctl_rpc.hot_call_daemon_observation = original_hot_call_daemon_observation
        runtime.ctl_rpc.process_exists = original_process_exists
        runtime._load_core = original_load_core
        runtime._process_alive = original_process_alive
        runtime._hot_read_state = original_hot_read_state
        runtime.maintain_hot_read_cache = original_maintain_hot_read_cache

    if failures:
        raise SystemExit("FAIL controller_hot_read_runtime_selftest\n- " + "\n- ".join(failures))
    print("PASS controller_hot_read_runtime_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
