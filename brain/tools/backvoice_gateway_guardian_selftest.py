#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timedelta, timezone


TOOLS_DIR = pathlib.Path(__file__).resolve().parent
GUARDIAN = TOOLS_DIR / "backvoice-gateway-guardian.ps1"
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def run_guardian(workspace: pathlib.Path, *, home: pathlib.Path | None = None, once: bool = False) -> dict:
    env = os.environ.copy()
    if home is not None:
        env["HOME"] = str(home)
        env["ME_ANNA_BACKVOICE_GATEWAY_CMD_PATH"] = str(home / ".openclaw-fastlane-backvoice" / "gateway.cmd")
    proc = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(GUARDIAN),
            "-WorkspaceRoot",
            str(workspace),
            "-Once" if once else "-Status",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
        creationflags=CREATE_NO_WINDOW,
    )
    text = (proc.stdout or proc.stderr or "").strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise RuntimeError(f"guardian output was not valid JSON: {text}")


def iso_at(delta_seconds: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_seconds)).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_policy(workspace: pathlib.Path, *, port: int, token: str = "") -> None:
    write_json(
        workspace / "brain" / "config" / "me_anna_backvoice_worker_policy.json",
        {
            "gateway": {
                "host": "127.0.0.1",
                "port": port,
                "clientProfile": "fastlane-backvoice",
                "auth": {"token": token},
            }
        },
    )


def write_gateway_cmd(home: pathlib.Path, command_lines: list[str]) -> pathlib.Path:
    gateway_dir = home / ".openclaw-fastlane-backvoice"
    gateway_dir.mkdir(parents=True, exist_ok=True)
    gateway_cmd = gateway_dir / "gateway.cmd"
    lines = ["@echo off", *command_lines]
    gateway_cmd.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    return gateway_cmd


def find_node() -> str:
    node = shutil.which("node.exe") or shutil.which("node")
    if not node:
        raise RuntimeError("node executable not found on PATH")
    return node


def start_launcher_tree(home: pathlib.Path, *, port: int, node_path: str) -> subprocess.Popen[str]:
    gateway_cmd = write_gateway_cmd(
        home,
        [
            f"\"{node_path}\" -e \"setInterval(() => {{}}, 1000)\" index.js gateway --port {port}",
        ],
    )
    return subprocess.Popen(
        ["cmd.exe", "/k", str(gateway_cmd)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )


def start_launcher_only(home: pathlib.Path) -> subprocess.Popen[str]:
    gateway_cmd = write_gateway_cmd(
        home,
        [
            "powershell -NoProfile -Command \"Start-Sleep -Seconds 600\"",
        ],
    )
    return subprocess.Popen(
        ["cmd.exe", "/k", str(gateway_cmd)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )


def start_node_only(*, port: int, node_path: str) -> subprocess.Popen[str]:
    return subprocess.Popen(
        [node_path, "-e", "setInterval(() => {}, 1000)", "index.js", "gateway", "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )


def is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", f"@(Get-Process -Id {pid} -ErrorAction SilentlyContinue).Count"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
        check=False,
    )
    return (result.stdout or "").strip() == "1"


def wait_for(predicate, *, timeout_seconds: float = 8.0, poll_seconds: float = 0.2) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(poll_seconds)
    return predicate()


def terminate_tree(proc: subprocess.Popen[str] | None) -> None:
    if proc is None:
        return
    pid = proc.pid or 0
    if pid <= 0:
        return
    subprocess.run(
        ["taskkill.exe", "/PID", str(pid), "/T", "/F"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
        check=False,
    )
    try:
        proc.wait(timeout=3)
    except Exception:
        pass


def main() -> int:
    failures: list[str] = []
    node_path = find_node()

    with tempfile.TemporaryDirectory(prefix="backvoice-gateway-guardian-") as temp_root_raw:
        workspace = pathlib.Path(temp_root_raw) / "workspace"
        home = pathlib.Path(temp_root_raw) / "home"
        state_dir = workspace / "brain" / "_state" / "lifecycle"
        config_dir = workspace / "brain" / "config"
        state_dir.mkdir(parents=True, exist_ok=True)
        config_dir.mkdir(parents=True, exist_ok=True)
        home.mkdir(parents=True, exist_ok=True)

        current_pid = os.getpid()
        token_path = state_dir / "backvoice-gateway-token.txt"
        state_path = state_dir / "backvoice-gateway-state.json"
        probe_path = state_dir / "backvoice-gateway-probe-state.json"

        # Case 1: probe in flight + recent successful probe + cached ready state => ready should stay true.
        write_policy(workspace, port=65530)
        token_path.write_text("guardian-selftest-token\n", encoding="utf-8")
        write_json(
            state_path,
            {
                "kind": "me_anna_backvoice_gateway_state_v1",
                "available": True,
                "ready": True,
                "running": True,
                "pid": current_pid,
                "heartbeatAt": "2026-01-01T00:00:00Z",
                "summary": "Backvoice gateway is ready.",
            },
        )
        write_json(
            probe_path,
            {
                "available": True,
                "probePid": current_pid,
                "probeKind": "gateway_health",
                "startedAt": iso_at(-2),
                "deadlineAt": iso_at(20),
                "timedOut": False,
                "lastExitCode": 0,
                "lastDurationMs": 101,
                "lastSuccessfulProbeAt": iso_at(-10),
                "lastSuccessfulDurationMs": 101,
                "lastSuccessfulSummary": "Backvoice gateway probe confirmed readiness.",
                "summary": "Backvoice gateway probe is running.",
            },
        )
        case1 = run_guardian(workspace, home=home)
        case1_health = case1.get("health") if isinstance(case1.get("health"), dict) else {}
        expect(bool(case1_health.get("ready")), "probe_in_flight with recent successful probe should stay ready", failures)

        # Case 2: missing token must not rely on cached ready=true fallback.
        if token_path.exists():
            token_path.unlink()
        write_json(
            state_path,
            {
                "kind": "me_anna_backvoice_gateway_state_v1",
                "available": True,
                "ready": True,
                "running": True,
                "pid": current_pid,
                "heartbeatAt": iso_at(-20),
                "summary": "Backvoice gateway is ready.",
            },
        )
        write_json(
            probe_path,
            {
                "available": True,
                "probePid": 0,
                "probeKind": "gateway_health",
                "startedAt": "",
                "deadlineAt": "",
                "timedOut": False,
                "lastExitCode": 0,
                "lastDurationMs": 0,
                "lastSuccessfulProbeAt": iso_at(-10),
                "lastSuccessfulDurationMs": 77,
                "lastSuccessfulSummary": "Backvoice gateway probe confirmed readiness.",
                "summary": "Backvoice gateway probe confirmed readiness.",
            },
        )
        case2 = run_guardian(workspace, home=home)
        case2_health = case2.get("health") if isinstance(case2.get("health"), dict) else {}
        expect(not bool(case2_health.get("ready")), "missing token should still report not ready", failures)

        # Case 3: failed probe without good cached state should still be not ready.
        token_path.write_text("guardian-selftest-token\n", encoding="utf-8")
        write_json(
            state_path,
            {
                "kind": "me_anna_backvoice_gateway_state_v1",
                "available": True,
                "ready": False,
                "running": True,
                "pid": current_pid,
                "heartbeatAt": "2026-01-01T00:00:00Z",
                "summary": "Backvoice gateway is not ready.",
            },
        )
        write_json(
            probe_path,
            {
                "available": True,
                "probePid": 0,
                "probeKind": "gateway_health",
                "startedAt": "",
                "deadlineAt": "",
                "timedOut": False,
                "lastExitCode": 1,
                "lastDurationMs": 0,
                "lastSuccessfulProbeAt": "",
                "lastSuccessfulDurationMs": 0,
                "lastSuccessfulSummary": "",
                "summary": "Backvoice gateway probe did not confirm readiness.",
            },
        )
        case3 = run_guardian(workspace, home=home)
        case3_health = case3.get("health") if isinstance(case3.get("health"), dict) else {}
        expect(not bool(case3_health.get("ready")), "failed probe without good cached state should report not ready", failures)

        # Tree-aware accounting cases use missing token so readiness stays out of scope.
        if token_path.exists():
            token_path.unlink()
        if state_path.exists():
            state_path.unlink()
        if probe_path.exists():
            probe_path.unlink()

        # Case 4: one launcher + one node child should be one healthy instance.
        write_policy(workspace, port=65531)
        launcher_tree = start_launcher_tree(home, port=65531, node_path=node_path)
        try:
            expect(wait_for(lambda: is_alive(launcher_tree.pid)), "launcher tree should start", failures)
            case4 = run_guardian(workspace, home=home)
            case4_health = case4.get("health") if isinstance(case4.get("health"), dict) else {}
            expect(int(case4_health.get("runningGatewayCount") or 0) == 1, "launcher+node should count as one gateway instance", failures)
            expect(int(case4_health.get("canonicalPid") or 0) > 0, "launcher+node should expose canonical pid", failures)
            expect(int(case4_health.get("canonicalLauncherPid") or 0) == launcher_tree.pid, "launcher+node should expose launcher pid separately", failures)
            expect(case4_health.get("canonicalPid") != launcher_tree.pid, "launcher+node should prefer node child as canonical pid", failures)
            expect(case4_health.get("canonicalSource") == "tree_node_child", "launcher+node should use tree_node_child source", failures)
            expect(case4_health.get("duplicatePids") == [], "single launcher+node tree should not report duplicates", failures)
            expect(case4_health.get("singletonState") == "healthy", "single launcher+node tree should be healthy", failures)
        finally:
            terminate_tree(launcher_tree)

        # Case 5: two launcher trees should evict the duplicate tree only.
        write_policy(workspace, port=65532)
        launcher_one = start_launcher_tree(home, port=65532, node_path=node_path)
        launcher_two = start_launcher_tree(home, port=65532, node_path=node_path)
        try:
            expect(wait_for(lambda: is_alive(launcher_one.pid) and is_alive(launcher_two.pid)), "duplicate launcher trees should start", failures)
            case5 = run_guardian(workspace, home=home, once=True)
            case5_health = case5.get("health") if isinstance(case5.get("health"), dict) else {}
            expect(int(case5_health.get("runningGatewayCount") or 0) == 1, "duplicate launcher trees should collapse to one instance after guardian pass", failures)
            expect(case5_health.get("duplicatePids") == [], "duplicate launcher trees should leave no duplicate instance pids after eviction", failures)
            remaining_launchers = [pid for pid in [launcher_one.pid, launcher_two.pid] if wait_for(lambda pid=pid: is_alive(pid), timeout_seconds=1.0)]
            expect(len(remaining_launchers) == 1, "guardian should leave exactly one launcher tree alive after duplicate eviction", failures)
        finally:
            terminate_tree(launcher_one)
            terminate_tree(launcher_two)

        # Case 6: node-only fallback should stay node_only_fallback with no launcher pid.
        write_policy(workspace, port=65533)
        node_only = start_node_only(port=65533, node_path=node_path)
        try:
            expect(wait_for(lambda: is_alive(node_only.pid)), "node-only gateway should start", failures)
            case6 = run_guardian(workspace, home=home)
            case6_health = case6.get("health") if isinstance(case6.get("health"), dict) else {}
            expect(int(case6_health.get("runningGatewayCount") or 0) == 1, "node-only gateway should count as one instance", failures)
            expect(int(case6_health.get("canonicalPid") or 0) == node_only.pid, "node-only gateway should expose node pid as canonical", failures)
            expect(int(case6_health.get("canonicalLauncherPid") or 0) == 0, "node-only gateway should not expose a launcher pid", failures)
            expect(case6_health.get("canonicalSource") == "node_only_fallback", "node-only gateway should use node_only_fallback source", failures)
        finally:
            terminate_tree(node_only)

        # Case 7: launcher-only fallback should stay launcher_only_fallback and use the launcher pid as canonical.
        write_policy(workspace, port=65534)
        launcher_only = start_launcher_only(home)
        try:
            expect(wait_for(lambda: is_alive(launcher_only.pid)), "launcher-only gateway should start", failures)
            case7 = run_guardian(workspace, home=home)
            case7_health = case7.get("health") if isinstance(case7.get("health"), dict) else {}
            expect(int(case7_health.get("runningGatewayCount") or 0) == 1, "launcher-only gateway should count as one instance", failures)
            expect(int(case7_health.get("canonicalPid") or 0) == launcher_only.pid, "launcher-only gateway should use launcher pid as canonical", failures)
            expect(int(case7_health.get("canonicalLauncherPid") or 0) == launcher_only.pid, "launcher-only gateway should expose launcher pid", failures)
            expect(case7_health.get("canonicalSource") == "launcher_only_fallback", "launcher-only gateway should use launcher_only_fallback source", failures)
        finally:
            terminate_tree(launcher_only)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS backvoice_gateway_guardian_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
