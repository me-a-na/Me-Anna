#!/usr/bin/env python3
"""Long-lived local controller daemon for hot ME-ANNA control paths."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import socketserver
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable

import me_anna_ctl_backvoice
import me_anna_ctl_healing
import me_anna_ctl_intake
import me_anna_ctl_monitoring
import me_anna_ctl_probe_cache
import me_anna_ctl_rpc
import me_anna_ctl_runtime
import me_anna_ctl_temporal


TURN_START_RPC_METHODS = {
    "turn.start",
}

HOT_READ_RPC_METHODS = {
    "turn.state.get",
    "debug.context.get",
    "status.get",
    "recover.get",
    "recall.family.review",
    "temporal.awareness.review",
    "spacetime.journal.review",
    "due.task.review",
    "headvoice.query.review",
}


def existing_ready_daemon_instance(workspace: pathlib.Path, *, current_pid: int) -> dict[str, Any]:
    service_state = me_anna_ctl_rpc.controller_service_observation(workspace)
    instances = [
        item
        for item in me_anna_ctl_rpc.running_daemon_instances(workspace, service_state=service_state)
        if isinstance(item, dict) and max(0, int(item.get("pid") or 0)) > 0 and max(0, int(item.get("pid") or 0)) != current_pid
    ]
    if not instances:
        return {}
    canonical = me_anna_ctl_rpc.choose_canonical_daemon_instance(workspace, instances=instances, service_state=service_state)
    if isinstance(canonical, dict) and max(0, int(canonical.get("pid") or 0)) > 0 and (bool(canonical.get("ready")) or max(0, int(canonical.get("port") or 0)) > 0):
        return dict(canonical)
    ready = [item for item in instances if bool(item.get("ready"))]
    return dict(ready[0]) if ready else {}


def resolve_rpc_lock_class(method: str) -> str:
    normalized = me_anna_ctl_rpc.coerce_text(method)
    if normalized in TURN_START_RPC_METHODS:
        return "turn_start"
    if normalized in HOT_READ_RPC_METHODS:
        return "hot_read"
    return "maintenance"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ME-ANNA controller daemon")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--host", default=me_anna_ctl_rpc.CONTROLLER_DAEMON_HOST)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--heartbeat-seconds", type=int, default=5)
    return parser.parse_args()


def daemon_probe_payload(workspace: pathlib.Path) -> dict[str, Any]:
    cache = me_anna_ctl_probe_cache.load_cache(workspace)
    return {
        "controllerProbeCacheState": cache,
        "controllerProbeCacheSummary": me_anna_ctl_probe_cache.cache_summary(cache),
        "controllerProbeCacheFreshness": me_anna_ctl_probe_cache.freshness(cache),
    }


def daemon_health_payload(workspace: pathlib.Path) -> dict[str, Any]:
    state = me_anna_ctl_rpc.load_state(workspace)
    payload = {
        "status": "PASS",
        "reason": me_anna_ctl_rpc.coerce_text(state.get("summary")) or "controller daemon ready",
        "controllerDaemonState": state,
        "controllerDaemonSummary": me_anna_ctl_rpc.coerce_text(state.get("summary")),
        "controllerDaemonReady": bool(state.get("ready")),
    }
    payload.update(daemon_probe_payload(workspace))
    return payload


class ControllerDaemon:
    def __init__(self, workspace: pathlib.Path, host: str, port: int, heartbeat_seconds: int) -> None:
        self.workspace = workspace.resolve()
        self.host = host or me_anna_ctl_rpc.CONTROLLER_DAEMON_HOST
        self.port = int(port or 0)
        self.heartbeat_seconds = max(2, int(heartbeat_seconds or 5))
        self.started_at = me_anna_ctl_rpc.now_iso()
        self.token = me_anna_ctl_rpc.load_token(self.workspace) or self._bootstrap_token()
        self.token_hash = me_anna_ctl_rpc.token_hash(self.token)
        self.server: ThreadingHTTPServer | None = None
        self._stop = threading.Event()
        self._heartbeat_thread: threading.Thread | None = None
        self._probe_thread: threading.Thread | None = None
        self._maintenance_thread: threading.Thread | None = None
        self._turn_start_handler_lock = threading.RLock()
        self._hot_read_handler_lock = threading.RLock()
        self._maintenance_handler_lock = threading.RLock()
        self.handlers: dict[str, Callable[[pathlib.Path, dict[str, Any] | None], dict[str, Any]]] = {
            "turn.start": me_anna_ctl_intake.turn_start,
            "turn.state.get": me_anna_ctl_runtime.turn_state_get,
            "debug.context.get": me_anna_ctl_runtime.debug_context_get,
            "status.get": me_anna_ctl_runtime.status_get,
            "recover.get": me_anna_ctl_runtime.recover_get,
            "status.deep": me_anna_ctl_runtime.status_deep_get,
            "recover.deep": me_anna_ctl_runtime.recover_deep_get,
            "recall.family.review": me_anna_ctl_runtime.recall_family_review,
            "temporal.awareness.review": me_anna_ctl_runtime.temporal_awareness_review,
            "spacetime.journal.review": me_anna_ctl_runtime.spacetime_journal_review,
            "spacetime.journal.import": me_anna_ctl_runtime.spacetime_journal_import,
            "due.task.review": me_anna_ctl_runtime.due_task_review,
            "headvoice.query.review": me_anna_ctl_runtime.headvoice_query_review,
            "headvoice.query.import": me_anna_ctl_runtime.headvoice_query_import,
            "headvoice.query.reconcile": me_anna_ctl_runtime.headvoice_query_reconcile,
            "temporal.reconcile": me_anna_ctl_temporal.temporal_reconcile,
            "outbound.reconcile": me_anna_ctl_temporal.outbound_reconcile,
            "delivery.run": me_anna_ctl_temporal.delivery_run,
            "wake.consume": me_anna_ctl_healing.wake_consume,
            "healing.run": me_anna_ctl_healing.healing_run,
            "sensor.watch": me_anna_ctl_monitoring.sensor_watch,
            "11d.reconcile": me_anna_ctl_monitoring.reconcile_11d,
            "implementation.awareness.refresh": me_anna_ctl_monitoring.refresh_implementation_awareness,
            "idle.deliberation.drain": me_anna_ctl_monitoring.idle_deliberation_drain,
            "probe.refresh": self.probe_refresh,
            "health.get": lambda workspace, payload: daemon_health_payload(workspace),
        }

    def _lock_for_method(self, method: str) -> tuple[str, threading.RLock]:
        lock_class = resolve_rpc_lock_class(method)
        if lock_class == "turn_start":
            return lock_class, self._turn_start_handler_lock
        if lock_class == "hot_read":
            return lock_class, self._hot_read_handler_lock
        return lock_class, self._maintenance_handler_lock

    def _bootstrap_token(self) -> str:
        import secrets

        token = secrets.token_hex(24)
        me_anna_ctl_rpc.write_token(self.workspace, token)
        return token

    def _pick_port(self) -> int:
        if self.port > 0:
            return self.port
        state = me_anna_ctl_rpc.load_state(self.workspace)
        preferred = int(state.get("port") or 0)
        picked = me_anna_ctl_rpc.pick_port(preferred)
        if picked <= 0:
            raise RuntimeError("no free controller daemon port available")
        self.port = picked
        return picked

    def _write_state(self, *, ready: bool, last_error: str = "") -> dict[str, Any]:
        summary = "Controller daemon is ready." if ready else (
            me_anna_ctl_rpc.normalize_preview(last_error, 220) or "Controller daemon is starting."
        )
        payload = {
            "kind": "me_anna_controller_daemon_state_v1",
            "available": True,
            "ready": ready,
            "host": self.host,
            "port": int(self.port or 0),
            "pid": int(__import__("os").getpid()),
            "startedAt": self.started_at,
            "heartbeatAt": me_anna_ctl_rpc.now_iso(),
            "tokenHash": self.token_hash,
            "tokenPath": str(me_anna_ctl_rpc.CONTROLLER_DAEMON_TOKEN_REL).replace("\\", "/"),
            "lastError": me_anna_ctl_rpc.normalize_preview(last_error, 220),
            "summary": summary,
        }
        return me_anna_ctl_rpc.write_state(self.workspace, payload)

    def _heartbeat_loop(self) -> None:
        while not self._stop.is_set():
            self._write_state(ready=True)
            self._stop.wait(self.heartbeat_seconds)

    def _task_names(self) -> list[str]:
        names = [
            "OpenClaw Gateway (fastlane)",
            "OpenClaw Gateway Port Guardian (fastlane)",
            "OpenClaw Body Loop (fastlane)",
            "OpenClaw Hard Save Rotation (fastlane)",
            me_anna_ctl_rpc.CONTROLLER_DAEMON_TASK_NAME,
        ]
        try:
            task_name = me_anna_ctl_backvoice.core.backvoice_worker_task_name(self.workspace)
        except Exception:
            task_name = "OpenClaw Backvoice Worker (fastlane)"
        if me_anna_ctl_rpc.coerce_text(task_name):
            names.append(me_anna_ctl_rpc.coerce_text(task_name))
        deduped: list[str] = []
        for name in names:
            text = me_anna_ctl_rpc.coerce_text(name)
            if text and text not in deduped:
                deduped.append(text)
        return deduped

    def _refresh_probe_cache(self, *, force: bool = False) -> dict[str, Any]:
        current = me_anna_ctl_probe_cache.load_cache(self.workspace)
        now = time.time()
        task_due = force or not me_anna_ctl_rpc.coerce_text(current.get("taskProbeRefreshedAt"))
        process_due = force or not me_anna_ctl_rpc.coerce_text(current.get("processProbeRefreshedAt"))
        loopback_due = force or not me_anna_ctl_rpc.coerce_text(current.get("loopbackProbeRefreshedAt"))
        if not force:
            task_at = current.get("taskProbeRefreshedAt")
            process_at = current.get("processProbeRefreshedAt")
            loopback_at = current.get("loopbackProbeRefreshedAt")
            def age_seconds(value: Any) -> float:
                text = me_anna_ctl_rpc.coerce_text(value)
                if not text:
                    return 1e9
                try:
                    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
                except Exception:
                    return 1e9
                return max(0.0, now - dt.timestamp())
            task_due = age_seconds(task_at) >= me_anna_ctl_probe_cache.TASK_REFRESH_SECONDS
            process_due = age_seconds(process_at) >= me_anna_ctl_probe_cache.PROCESS_REFRESH_SECONDS
            loopback_due = age_seconds(loopback_at) >= me_anna_ctl_probe_cache.LOOPBACK_REFRESH_SECONDS

        tasks = current.get("tasks") if isinstance(current.get("tasks"), dict) else {}
        processes = current.get("processes") if isinstance(current.get("processes"), dict) else {}
        loopback = current.get("loopback") if isinstance(current.get("loopback"), dict) else {}
        if task_due:
            tasks = me_anna_ctl_probe_cache.refresh_tasks(self.workspace, self._task_names())
        if process_due:
            processes = me_anna_ctl_probe_cache.refresh_processes(self.workspace)
        if loopback_due:
            loopback = me_anna_ctl_probe_cache.refresh_loopback_states([("127.0.0.1", 18790)])
        updated = me_anna_ctl_probe_cache.write_cache(
            self.workspace,
            {
                **current,
                "available": True,
                "ready": True,
                "updatedAt": me_anna_ctl_probe_cache.now_iso(),
                "summary": "Controller daemon probe cache is ready.",
                "tasks": {"detailsByName": tasks.get("detailsByName", {})},
                "taskProbeRefreshedAt": me_anna_ctl_rpc.coerce_text(tasks.get("refreshedAt")) or me_anna_ctl_rpc.coerce_text(current.get("taskProbeRefreshedAt")),
                "processes": {
                    "pidSet": processes.get("pidSet", []),
                    "gatewayPortGuardianProcesses": processes.get("gatewayPortGuardianProcesses", []),
                    "bodyLoopWorkerProcesses": processes.get("bodyLoopWorkerProcesses", []),
                    "backvoiceDrainProcesses": processes.get("backvoiceDrainProcesses", []),
                },
                "processProbeRefreshedAt": me_anna_ctl_rpc.coerce_text(processes.get("refreshedAt")) or me_anna_ctl_rpc.coerce_text(current.get("processProbeRefreshedAt")),
                "loopback": {"statesByTarget": loopback.get("statesByTarget", {})},
                "loopbackProbeRefreshedAt": me_anna_ctl_rpc.coerce_text(loopback.get("refreshedAt")) or me_anna_ctl_rpc.coerce_text(current.get("loopbackProbeRefreshedAt")),
            },
        )
        return updated

    def _probe_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self._refresh_probe_cache(force=False)
            except Exception as exc:  # pragma: no cover - background guard
                me_anna_ctl_rpc.append_event(
                    self.workspace,
                    {
                        "eventType": "controller_probe_cache_refresh_failed",
                        "summary": "Controller probe cache refresh failed.",
                        "reason": str(exc),
                        "port": self.port,
                        "pid": __import__("os").getpid(),
                    },
                )
            self._stop.wait(5.0)

    def _maintenance_loop(self) -> None:
        while not self._stop.is_set():
            try:
                with self._maintenance_handler_lock:
                    me_anna_ctl_runtime.maintain_hot_read_cache(self.workspace, {"background": True})
            except Exception as exc:  # pragma: no cover - background guard
                me_anna_ctl_rpc.append_event(
                    self.workspace,
                    {
                        "eventType": "controller_hot_read_maintenance_failed",
                        "summary": "Controller hot-read maintenance refresh failed.",
                        "reason": str(exc),
                        "port": self.port,
                        "pid": __import__("os").getpid(),
                    },
                )
            self._stop.wait(max(5.0, float(self.heartbeat_seconds)))

    def probe_refresh(self, workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        cache = self._refresh_probe_cache(force=True)
        result = {"status": "PASS", "reason": "controller_probe_cache_refreshed"}
        result.update(daemon_probe_payload(workspace))
        result["controllerProbeCacheState"] = cache
        return result

    def start(self) -> None:
        self._pick_port()
        os.environ[me_anna_ctl_probe_cache.ENV_USE_PROBE_CACHE] = "1"
        os.environ[me_anna_ctl_probe_cache.ENV_PROBE_CACHE_PATH] = str(me_anna_ctl_probe_cache.cache_path(self.workspace))
        try:
            import me_anna_jsonl_retention

            me_anna_jsonl_retention.ensure_default_policy_file(self.workspace)
            retention_sweep = me_anna_jsonl_retention.sweep_directory(self.workspace / "brain" / "_state" / "lifecycle")
        except Exception as exc:  # pragma: no cover - startup guard
            retention_sweep = {"status": "FAIL", "reason": str(exc)}
        daemon = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "MEAnnaCtlDaemon/1.0"

            def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
                return

            def _write_json(self, status_code: int, payload: dict[str, Any]) -> None:
                self.send_response(status_code)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(payload, ensure_ascii=True).encode("utf-8"))

            def _authorized(self) -> bool:
                header = str(self.headers.get("Authorization") or "")
                return header == f"Bearer {daemon.token}"

            def do_GET(self) -> None:  # noqa: N802
                if self.path != "/health":
                    self._write_json(404, {"status": "FAIL", "reason": "not_found"})
                    return
                if not self._authorized():
                    self._write_json(401, {"status": "FAIL", "reason": "unauthorized"})
                    return
                self._write_json(200, daemon_health_payload(daemon.workspace))

            def do_POST(self) -> None:  # noqa: N802
                if self.path != "/rpc":
                    self._write_json(404, {"status": "FAIL", "reason": "not_found"})
                    return
                if not self._authorized():
                    self._write_json(401, {"status": "FAIL", "reason": "unauthorized"})
                    return
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length).decode("utf-8", errors="replace")
                try:
                    payload = json.loads(raw) if raw else {}
                except Exception:
                    self._write_json(400, {"status": "FAIL", "reason": "invalid_json"})
                    return
                method = me_anna_ctl_rpc.coerce_text((payload if isinstance(payload, dict) else {}).get("method"))
                handler = daemon.handlers.get(method)
                if not handler:
                    self._write_json(400, {"status": "FAIL", "reason": f"unsupported_method:{method}"})
                    return
                request_payload = (payload.get("payload") if isinstance(payload.get("payload"), dict) else {}) if isinstance(payload, dict) else {}
                started = time.perf_counter()
                lock_class, handler_lock = daemon._lock_for_method(method)
                lock_wait_started = time.perf_counter()
                lock_wait_ms = 0
                handler_ms = 0
                try:
                    with handler_lock:
                        lock_wait_ms = int((time.perf_counter() - lock_wait_started) * 1000)
                        handler_started = time.perf_counter()
                        result = handler(daemon.workspace, request_payload)
                        handler_ms = int((time.perf_counter() - handler_started) * 1000)
                except Exception as exc:  # pragma: no cover - defensive daemon boundary
                    daemon._write_state(ready=True, last_error=str(exc))
                    me_anna_ctl_rpc.append_event(
                        daemon.workspace,
                        {
                            "eventType": "controller_daemon_handler_failed",
                            "summary": f"{method} failed",
                            "reason": str(exc),
                            "port": daemon.port,
                            "pid": __import__("os").getpid(),
                        },
                    )
                    self._write_json(
                        500,
                        {
                            "status": "FAIL",
                            "reason": me_anna_ctl_rpc.normalize_preview(exc, 220),
                            "controllerRpcLockClass": lock_class,
                            "controllerRpcLockWaitMs": lock_wait_ms,
                            "controllerRpcHandlerMs": handler_ms,
                        },
                    )
                    return
                response = dict(result) if isinstance(result, dict) else {"status": "FAIL", "reason": "invalid_handler_result"}
                response["controllerRpcLatencyMs"] = int((time.perf_counter() - started) * 1000)
                response["controllerRpcLockClass"] = lock_class
                response["controllerRpcLockWaitMs"] = lock_wait_ms
                response["controllerRpcHandlerMs"] = handler_ms
                response["controllerDaemonState"] = me_anna_ctl_rpc.load_state(daemon.workspace)
                response["controllerDaemonSummary"] = me_anna_ctl_rpc.coerce_text((response.get("controllerDaemonState") or {}).get("summary"))
                response["controllerDaemonReady"] = bool((response.get("controllerDaemonState") or {}).get("ready"))
                response.update(daemon_probe_payload(daemon.workspace))
                self._write_json(200, response)

        class ReusableThreadingHTTPServer(ThreadingHTTPServer):
            daemon_threads = True
            allow_reuse_address = True

        self.server = ReusableThreadingHTTPServer((self.host, self.port), Handler)
        self._write_state(ready=False)
        me_anna_ctl_rpc.append_event(
            self.workspace,
            {
                "eventType": "controller_daemon_started",
                "summary": "Controller daemon started.",
                "port": self.port,
                "pid": __import__("os").getpid(),
            },
        )
        if int(retention_sweep.get("rotatedCount") or 0) > 0 or int(retention_sweep.get("prunedCount") or 0) > 0:
            me_anna_ctl_rpc.append_event(
                self.workspace,
                {
                    "eventType": "controller_lifecycle_retention_startup_sweep",
                    "summary": "Controller lifecycle retention startup sweep rotated or pruned lifecycle logs.",
                    "rotatedCount": int(retention_sweep.get("rotatedCount") or 0),
                    "prunedCount": int(retention_sweep.get("prunedCount") or 0),
                    "port": self.port,
                    "pid": __import__("os").getpid(),
                },
            )
        elif str(retention_sweep.get("status") or "") == "FAIL":
            me_anna_ctl_rpc.append_event(
                self.workspace,
                {
                    "eventType": "controller_lifecycle_retention_startup_sweep_failed",
                    "summary": "Controller lifecycle retention startup sweep failed.",
                    "reason": me_anna_ctl_rpc.normalize_preview(retention_sweep.get("reason"), 220),
                    "port": self.port,
                    "pid": __import__("os").getpid(),
                },
            )
        self._heartbeat_thread = threading.Thread(target=self._heartbeat_loop, name="me-anna-controller-heartbeat", daemon=True)
        self._heartbeat_thread.start()
        me_anna_ctl_probe_cache.write_cache(
            self.workspace,
            {
                "available": True,
                "ready": False,
                "updatedAt": me_anna_ctl_probe_cache.now_iso(),
                "summary": "Controller probe cache is warming.",
            },
        )
        self._probe_thread = threading.Thread(target=self._probe_loop, name="me-anna-controller-probe-cache", daemon=True)
        self._probe_thread.start()
        self._maintenance_thread = threading.Thread(target=self._maintenance_loop, name="me-anna-controller-maintenance", daemon=True)
        self._maintenance_thread.start()
        try:
            with self._maintenance_handler_lock:
                me_anna_ctl_runtime.maintain_hot_read_cache(self.workspace, {"background": True})
        except Exception as exc:  # pragma: no cover - startup guard
            me_anna_ctl_rpc.append_event(
                self.workspace,
                {
                    "eventType": "controller_hot_read_startup_refresh_failed",
                    "summary": "Controller hot-read startup refresh failed.",
                    "reason": str(exc),
                    "port": self.port,
                    "pid": __import__("os").getpid(),
                },
            )
        self._write_state(ready=True)

    def serve(self) -> None:
        assert self.server is not None
        try:
            self.server.serve_forever(poll_interval=0.5)
        finally:
            self._stop.set()
            self._write_state(ready=False, last_error="controller daemon stopped")
            me_anna_ctl_rpc.append_event(
                self.workspace,
                {
                    "eventType": "controller_daemon_stopped",
                    "summary": "Controller daemon stopped.",
                    "port": self.port,
                    "pid": __import__("os").getpid(),
                },
            )


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    me_anna_ctl_rpc.clear_stale_bootstrap_lock(workspace)
    acquired, _ = me_anna_ctl_rpc.acquire_bootstrap_lock(workspace)
    if not acquired:
        deadline = time.time() + 10.0
        while time.time() < deadline:
            existing = existing_ready_daemon_instance(workspace, current_pid=os.getpid())
            if existing:
                me_anna_ctl_rpc.append_event(
                    workspace,
                    {
                        "eventType": "controller_daemon_duplicate_start_blocked",
                        "summary": f"Blocked duplicate controller daemon start because pid {int(existing.get('pid') or 0)} is already live.",
                        "reason": f"existing_pid={int(existing.get('pid') or 0)} origin={me_anna_ctl_rpc.coerce_text(existing.get('origin'))} port={int(existing.get('port') or 0)}",
                        "pid": os.getpid(),
                        "port": int(existing.get("port") or 0),
                    },
                )
                return 0
            time.sleep(0.5)
        return 0
    try:
        existing = existing_ready_daemon_instance(workspace, current_pid=os.getpid())
        if existing:
            me_anna_ctl_rpc.append_event(
                workspace,
                {
                    "eventType": "controller_daemon_duplicate_start_blocked",
                    "summary": f"Blocked duplicate controller daemon start because pid {int(existing.get('pid') or 0)} is already live.",
                    "reason": f"existing_pid={int(existing.get('pid') or 0)} origin={me_anna_ctl_rpc.coerce_text(existing.get('origin'))} port={int(existing.get('port') or 0)}",
                    "pid": os.getpid(),
                    "port": int(existing.get("port") or 0),
                },
            )
            return 0
        daemon = ControllerDaemon(workspace, args.host, args.port, args.heartbeat_seconds)
        daemon.start()
    finally:
        me_anna_ctl_rpc.release_bootstrap_lock(workspace)
    daemon.serve()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
