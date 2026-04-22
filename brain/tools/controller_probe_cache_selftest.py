#!/usr/bin/env python3
"""Focused selftest for controller probe cache write retry behavior."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_probe_cache as cache


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="controller-probe-cache-selftest-"))
    target = cache.cache_path(workspace)
    original_replace = cache.os.replace
    calls = {"count": 0}

    def flaky_replace(src: str | bytes | pathlib.Path, dst: str | bytes | pathlib.Path) -> None:
        calls["count"] += 1
        if calls["count"] == 1:
            raise PermissionError(5, "Access is denied")
        return original_replace(src, dst)

    try:
        cache.os.replace = flaky_replace
        written = cache.write_cache(
            workspace,
            {
                "available": True,
                "ready": True,
                "updatedAt": cache.now_iso(),
                "summary": "ready",
            },
        )
    finally:
        cache.os.replace = original_replace

    expect(calls["count"] >= 2, "probe cache writer should retry after a transient access-denied replace failure", failures)
    expect(target.exists(), "probe cache writer should still materialize the final cache file after retry", failures)
    expect(bool(written.get("ready")), "probe cache writer should return the normalized ready payload", failures)
    tmp_files = list(target.parent.glob("controller-probe-cache.json.*.tmp"))
    expect(not tmp_files, "probe cache writer should clean up retry temp files", failures)

    original_collect_pid_set_live = cache.collect_pid_set_live
    original_all_process_rows_live = cache.all_process_rows_live
    original_gateway_port_guardian_processes_live = cache.gateway_port_guardian_processes_live
    original_body_loop_worker_processes_live = cache.body_loop_worker_processes_live
    original_backvoice_drain_processes_live = cache.backvoice_drain_processes_live
    calls = {
        "collect_pid_set_live": 0,
        "all_process_rows_live": 0,
        "gateway_port_guardian_processes_live": 0,
        "body_loop_worker_processes_live": 0,
        "backvoice_drain_processes_live": 0,
    }

    def fake_collect_pid_set_live(_workspace: pathlib.Path) -> list[int]:
        calls["collect_pid_set_live"] += 1
        return [101, 202, 303]

    def fail_all_process_rows_live(_workspace: pathlib.Path) -> list[dict]:
        calls["all_process_rows_live"] += 1
        raise AssertionError("refresh_processes should not enumerate all Win32_Process rows")

    def fake_gateway_port_guardian_processes_live(_workspace: pathlib.Path) -> list[dict]:
        calls["gateway_port_guardian_processes_live"] += 1
        return [{"pid": 101, "name": "powershell.exe", "commandLine": "gateway-port-guardian.ps1"}]

    def fake_body_loop_worker_processes_live(_workspace: pathlib.Path) -> list[dict]:
        calls["body_loop_worker_processes_live"] += 1
        return [{"pid": 202, "name": "python.exe", "commandLine": "body_v1_tick_once.py --loop"}]

    def fake_backvoice_drain_processes_live(_workspace: pathlib.Path) -> list[dict]:
        calls["backvoice_drain_processes_live"] += 1
        return [{"pid": 303, "name": "python.exe", "commandLine": "backvoice_worker.py"}]

    try:
        cache.collect_pid_set_live = fake_collect_pid_set_live
        cache.all_process_rows_live = fail_all_process_rows_live
        cache.gateway_port_guardian_processes_live = fake_gateway_port_guardian_processes_live
        cache.body_loop_worker_processes_live = fake_body_loop_worker_processes_live
        cache.backvoice_drain_processes_live = fake_backvoice_drain_processes_live
        refreshed = cache.refresh_processes(workspace)
    finally:
        cache.collect_pid_set_live = original_collect_pid_set_live
        cache.all_process_rows_live = original_all_process_rows_live
        cache.gateway_port_guardian_processes_live = original_gateway_port_guardian_processes_live
        cache.body_loop_worker_processes_live = original_body_loop_worker_processes_live
        cache.backvoice_drain_processes_live = original_backvoice_drain_processes_live

    expect(refreshed.get("pidSet") == [101, 202, 303], "refresh_processes should build pidSet from the lightweight collector", failures)
    expect(calls["collect_pid_set_live"] == 1, "refresh_processes should call the lightweight pid collector once", failures)
    expect(calls["all_process_rows_live"] == 0, "refresh_processes should not call all_process_rows_live anymore", failures)
    expect(calls["gateway_port_guardian_processes_live"] == 1, "refresh_processes should query gateway guardian rows directly", failures)
    expect(calls["body_loop_worker_processes_live"] == 1, "refresh_processes should query body loop rows directly", failures)
    expect(calls["backvoice_drain_processes_live"] == 1, "refresh_processes should query backvoice rows directly", failures)

    if failures:
        raise SystemExit("FAIL controller_probe_cache_selftest\n- " + "\n- ".join(failures))
    print("PASS controller_probe_cache_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
