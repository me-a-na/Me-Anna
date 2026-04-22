#!/usr/bin/env python3
"""Controller daemon RPC/shim regression selftest."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import tempfile
import time

import body_v1_tick_once as body
import me_anna_ctl
import me_anna_ctl_daemon
import me_anna_ctl_rpc as rpc
from compaction_truth_selftest import base_runtime, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def pending_directive(now_iso: str, session_key: str) -> dict:
    return {
        "directiveId": "directive-pending-001",
        "status": "pending_confirmation",
        "domain": "contact_initiation",
        "subjectKey": "contact:operator",
        "rawInstruction": "From now on, you may contact me when something genuinely matters.",
        "canonicalRestatement": "Standing directive candidate: ME-ANNA may initiate contact to the operator when something genuinely matters, until revoked.",
        "scopeSummary": "Domain contact_initiation / subject contact:operator. This permits contact initiation only.",
        "durationKind": "until_revoked",
        "sourceSessionKey": session_key,
        "sourceTurnId": "turn-pending-001",
        "summary": "Standing contact permission is pending confirmation.",
        "createdAt": now_iso,
    }


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:daemon-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="controller-daemon-"))
    source_workspace = pathlib.Path(__file__).resolve().parents[2]
    shutil.copytree(source_workspace / "brain" / "tools", workspace / "brain" / "tools", dirs_exist_ok=True)
    shutil.copytree(source_workspace / "brain" / "config", workspace / "brain" / "config", dirs_exist_ok=True)
    conn = me_anna_ctl.connect_db(workspace)
    try:
        expect(me_anna_ctl_daemon.resolve_rpc_lock_class("status.deep") == "maintenance", "status.deep should use the maintenance daemon lock class", failures)
        expect(me_anna_ctl_daemon.resolve_rpc_lock_class("recover.deep") == "maintenance", "recover.deep should use the maintenance daemon lock class", failures)
        runtime = base_runtime(now_iso, session_key)
        runtime["continuityRequiredFirst"] = False
        runtime["continuityFallbackUsed"] = False
        runtime["continuityState"]["requiredFirst"] = False
        runtime["continuityState"]["fallbackUsed"] = False
        runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
        store_runtime(conn, runtime)
        me_anna_ctl.write_operator_directives_state(
            workspace,
            {
                "directives": [pending_directive(now_iso, session_key)],
                "pendingDirective": pending_directive(now_iso, session_key),
                "activeDirectives": [],
            },
        )
        conn.close()
        conn = None

        boot = rpc.bootstrap_and_wait_ready(workspace)
        expect(str(boot.get("status")) == "PASS", "daemon bootstrap should succeed", failures)
        state = rpc.load_state(workspace)
        first_pid = int(state.get("pid") or 0)
        daemon_script = pathlib.Path(__file__).resolve().parent / "me_anna_ctl_daemon.py"
        duplicate = subprocess.run(
            [
                "python",
                "-u",
                str(daemon_script),
                "--workspace",
                str(workspace),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
        refreshed_instances = rpc.running_daemon_instances(workspace)
        refreshed_state = rpc.load_state(workspace)
        expect(duplicate.returncode == 0, "duplicate daemon launch should exit cleanly", failures)
        expect(int(refreshed_state.get("pid") or 0) == first_pid, "duplicate daemon launch should not replace canonical pid", failures)
        expect(len(refreshed_instances) == 1, "duplicate daemon launch should not leave multiple live daemon instances", failures)

        health = rpc.call_method(workspace, "health.get", {}, timeout_seconds=10)
        expect(str(health.get("status")) == "PASS", "health.get should pass", failures)
        expect(bool(health.get("controllerDaemonReady")), "health.get should report daemon ready", failures)
        expect(isinstance(health.get("controllerProbeCacheState"), dict), "health.get should include probe cache state", failures)

        status = rpc.call_method(workspace, "status.get", {}, timeout_seconds=120)
        expect(str(status.get("status")) == "PASS", "status.get should pass through daemon RPC", failures)
        expect(bool(status.get("controllerDaemonReady")), "status.get should include controllerDaemonReady", failures)
        expect(isinstance(status.get("controllerDaemonState"), dict), "status.get should include controllerDaemonState", failures)
        expect(isinstance(status.get("controllerProbeCacheState"), dict), "status.get should include controllerProbeCacheState", failures)
        expect(str(status.get("controllerRpcLockClass") or "") == "hot_read", "status.get should use the hot_read daemon lock class", failures)

        recover = rpc.call_method(workspace, "recover.get", {}, timeout_seconds=120)
        expect(str(recover.get("status")) == "PASS", "recover.get should pass through daemon RPC", failures)
        expect(bool(recover.get("controllerDaemonReady")), "recover.get should include controllerDaemonReady", failures)
        expect(isinstance(recover.get("controllerDaemonState"), dict), "recover.get should include controllerDaemonState", failures)
        expect(str(recover.get("controllerRpcLockClass") or "") == "hot_read", "recover.get should use the hot_read daemon lock class", failures)

        probe_refresh = rpc.call_method(workspace, "probe.refresh", {}, timeout_seconds=30)
        expect(str(probe_refresh.get("status")) == "PASS", "probe.refresh should pass through daemon RPC", failures)
        expect(bool((probe_refresh.get("controllerProbeCacheState") or {}).get("ready")), "probe.refresh should mark cache ready", failures)

        turn = rpc.call_method(
            workspace,
            "turn.start",
            {"prompt": "I approve", "agentId": "main", "sessionKey": session_key},
            timeout_seconds=120,
        )
        expect(str(turn.get("status")) == "PASS", "turn.start should pass through daemon RPC", failures)
        expect(str(turn.get("controllerReplyOnly") or "").startswith("Accepted directive"), "daemon turn.start should preserve directive-accept short-circuit", failures)
        expect(str(turn.get("controllerRpcLockClass") or "") == "turn_start", "turn.start should use the dedicated turn_start daemon lock class", failures)

        shim_proc = subprocess.run(
            [
                "python",
                "-X",
                "utf8",
                str(pathlib.Path(__file__).resolve().parent / "me_anna_ctl.py"),
                "--workspace",
                str(workspace),
                "status",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        shim_payload = json.loads((shim_proc.stdout or "").strip())
        expect(shim_proc.returncode == 0, "CLI shim status should exit zero via daemon", failures)
        expect(bool(shim_payload.get("controllerDaemonReady")), "CLI shim status should expose daemon readiness", failures)

        healing = body.run_controller_healing_cycle(
            workspace,
            {"dryRun": True, "sessionKey": session_key, "source": "daemon-selftest"},
            timeout_seconds=120,
        )
        expect(str(healing.get("status")) == "PASS", "body helper healing-cycle should route through daemon", failures)
        expect(isinstance(healing.get("controllerDaemonState"), dict), "body helper healing-cycle should carry daemon state", failures)
    finally:
        if conn is not None:
            conn.close()
        state = rpc.load_state(workspace)
        pid = int(state.get("pid") or 0)
        if pid > 0:
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=15,
                    check=False,
                )
            except Exception:
                pass
        time.sleep(1.0)

    if failures:
        raise SystemExit("FAIL controller_daemon_selftest\n- " + "\n- ".join(failures))
    print("PASS controller_daemon_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
