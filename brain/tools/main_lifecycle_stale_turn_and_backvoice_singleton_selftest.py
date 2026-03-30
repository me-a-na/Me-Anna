#!/usr/bin/env python3
"""Main lifecycle stale-turn repair + backvoice worker singleton selftest."""

from __future__ import annotations

import argparse
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def wait_for(condition, *, timeout_seconds: float = 12.0, sleep_seconds: float = 0.25) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(sleep_seconds)
    return condition()


def running_worker_processes(worker_script: pathlib.Path, workspace: pathlib.Path) -> list[dict[str, str]]:
    command = (
        "$script = '{0}'; $workspace = '{1}'; "
        "$items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {{ "
        "($_.Name -match '^python(w)?\\.exe$') -and "
        "([string]$_.CommandLine -like \"*backvoice_worker.py*\") -and "
        "([string]$_.CommandLine -like \"*{1}*\") "
        "}} | Select-Object ProcessId,CommandLine; "
        "if ($items) {{ $items | ConvertTo-Json -Depth 4 -Compress }}"
    ).format(str(worker_script), str(workspace))
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=15,
        check=False,
    )
    text = (proc.stdout or "").strip()
    if not text:
        return []
    import json

    try:
        parsed = json.loads(text)
    except Exception:
        return []
    if isinstance(parsed, dict):
        parsed = [parsed]
    return [item for item in parsed if isinstance(item, dict)]


def main() -> int:
    parser = argparse.ArgumentParser(description="Main lifecycle stale-turn + backvoice singleton selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="main-lifecycle-stale-turn-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    worker_proc: subprocess.Popen[str] | None = None
    try:
        stale_turn = {
            "turnId": "turn-stale-001",
            "sessionKey": "agent:main:operator",
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "promptHash": "hash-stale",
            "promptPreview": "old stale operator turn",
            "planSummary": "old stale operator turn",
            "nextAction": "answer the user directly",
            "recoveryMode": False,
            "createdAt": "2026-03-29T04:21:25Z",
            "updatedAt": "2026-03-29T04:21:32Z",
        }
        me_anna_ctl_core.upsert_turn_plan(conn, stale_turn)
        me_anna_ctl_core.append_lane_lifecycle_event(
            workspace,
            "main",
            {
                "eventType": "main_turn_started",
                "createdAt": "2026-03-29T04:21:32Z",
                "sessionKey": stale_turn["sessionKey"],
                "turnId": stale_turn["turnId"],
                "turnMode": stale_turn["turnMode"],
                "authorityClass": stale_turn["authorityClass"],
                "verificationState": stale_turn["verificationState"],
                "sourceRef": stale_turn["turnId"],
                "summary": "Old stale operator turn",
            },
        )
        latest = me_anna_ctl_core.latest_visible_turn_plan(conn, stale_turn["sessionKey"])
        expect(latest is None, "stale pending visible turn should not remain the latest visible turn", failures)
        runtime = me_anna_ctl_core.ensure_runtime_defaults({})
        lifecycle = me_anna_ctl_core.sync_main_lifecycle_state(conn, workspace, runtime, latest, {}, persist=False)
        expect(str(lifecycle.get("phase") or "") == "stale_pending_turn", "main lifecycle should classify stale pending turns as stale_pending_turn", failures)
        expect(bool((lifecycle.get("stalePendingTurn") or {}).get("turnId")), "main lifecycle should retain stalePendingTurn details", failures)
        expect("no fresh active turn" in str(lifecycle.get("summary") or "").lower(), "stale pending turn summary should explicitly say no fresh active turn", failures)

        fresh_turn = {
            "turnId": "turn-fresh-001",
            "sessionKey": "agent:main:operator",
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "promptHash": "hash-fresh",
            "promptPreview": "fresh operator turn",
            "planSummary": "fresh operator turn",
            "nextAction": "answer the user directly",
            "recoveryMode": False,
            "createdAt": me_anna_ctl_core.now_iso(),
            "updatedAt": me_anna_ctl_core.now_iso(),
        }
        me_anna_ctl_core.upsert_turn_plan(conn, fresh_turn)
        latest_fresh = me_anna_ctl_core.latest_visible_turn_plan(conn, fresh_turn["sessionKey"])
        expect(latest_fresh is not None and str(latest_fresh["turn_id"]) == fresh_turn["turnId"], "fresh pending turn should still be selected as latest visible turn", failures)
        lifecycle_fresh = me_anna_ctl_core.sync_main_lifecycle_state(conn, workspace, runtime, latest_fresh, {}, persist=False)
        expect(str(lifecycle_fresh.get("phase") or "") == "turn_active", "fresh pending turn should still classify as turn_active", failures)

        worker_script = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools\backvoice_worker.py")
        popen_kwargs: dict[str, object] = {
            "cwd": str(worker_script.parent),
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "text": True,
        }
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            popen_kwargs["creationflags"] = int(getattr(subprocess, "CREATE_NO_WINDOW"))
        worker_proc = subprocess.Popen(
            [sys.executable, str(worker_script), "--workspace", str(workspace)],
            **popen_kwargs,
        )
        state_path = workspace / pathlib.Path("brain/_state/lifecycle/backvoice-worker-state.json")

        def first_worker_ready() -> bool:
            state = me_anna_ctl_core.read_json(state_path, {})
            pid = int((state if isinstance(state, dict) else {}).get("workerPid") or 0)
            return pid == int(worker_proc.pid or 0) and bool(worker_proc.poll() is None)

        expect(wait_for(first_worker_ready), "primary backvoice worker should acquire singleton ownership and write its pid", failures)

        second = subprocess.run(
            [sys.executable, str(worker_script), "--workspace", str(workspace), "--heartbeat-only"],
            cwd=str(worker_script.parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=20,
            check=False,
        )
        expect(second.returncode == 0, "duplicate backvoice worker should exit cleanly when singleton lock is already held", failures)
        time.sleep(1.0)
        state = me_anna_ctl_core.read_json(state_path, {})
        expect(int((state if isinstance(state, dict) else {}).get("workerPid") or 0) == int(worker_proc.pid or 0), "duplicate worker attempt should not replace the canonical worker pid in state", failures)
        live_workers = running_worker_processes(worker_script, workspace)
        expect(len(live_workers) == 1, "singleton lock should keep only one live backvoice worker process", failures)
    finally:
        if worker_proc is not None and worker_proc.poll() is None:
            try:
                worker_proc.terminate()
                worker_proc.wait(timeout=10)
            except Exception:
                try:
                    worker_proc.kill()
                except Exception:
                    pass
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: main_lifecycle_stale_turn_and_backvoice_singleton_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
