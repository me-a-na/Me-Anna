#!/usr/bin/env python3
"""Grouped runtime/status/recover controller wrappers for daemon use."""

from __future__ import annotations

import importlib
import json
import os
import pathlib
import time
from datetime import datetime, timedelta, timezone
from typing import Any

from me_anna_ctl_command_bridge import invoke_command
import me_anna_ctl_rpc as ctl_rpc


CONTROLLER_HOT_READ_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-hot-read-state.json"
CONTROLLER_DAEMON_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-daemon-state.json"
CONTROLLER_HOT_READ_STALE_SECONDS = 300
CONTROLLER_HOT_READ_REFRESH_STUCK_SECONDS = 180
SYNTHETIC_SESSION_EXACT = {"__no_session__", "__idle__"}
SYNTHETIC_SESSION_PREFIXES = (
    "me-anna-regression-",
    "anon:",
    "agent:main:anon:",
    "agent:backvoice:sdk-handshake:",
)


def _load_core():
    return importlib.import_module("me_anna_ctl_core")


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _hot_read_state(workspace: pathlib.Path) -> dict[str, Any]:
    return _read_json(pathlib.Path(workspace).resolve() / CONTROLLER_HOT_READ_STATE_REL)


def _parse_iso_utc(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        normalized = text.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
    except Exception:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _hot_state_is_fresh(state: dict[str, Any]) -> bool:
    if not isinstance(state, dict) or not bool(state.get("available")):
        return False
    if str(state.get("refreshRequestedAt") or "").strip():
        return False
    snapshot_at = _parse_iso_utc(state.get("snapshotAt"))
    if snapshot_at is None:
        return False
    return (datetime.now(timezone.utc) - snapshot_at).total_seconds() <= CONTROLLER_HOT_READ_STALE_SECONDS


def _hot_state_metadata(state: dict[str, Any], *, freshness_state: str = "") -> dict[str, Any]:
    item = dict(state if isinstance(state, dict) else {})
    freshness = str(freshness_state or item.get("freshnessState") or "missing").strip() or "missing"
    return {
        "snapshotAt": str(item.get("snapshotAt") or "").strip(),
        "freshnessState": freshness,
        "refreshInProgress": bool(item.get("refreshInProgress")),
        "refreshRequestedAt": str(item.get("refreshRequestedAt") or "").strip(),
        "refreshRequestedReason": str(item.get("refreshRequestedReason") or "").strip(),
        "lastRefreshCompletedAt": str(item.get("lastRefreshCompletedAt") or "").strip(),
        "lastRefreshDurationMs": max(0, int(item.get("lastRefreshDurationMs") or 0)),
        "lastRefreshFailureReason": str(item.get("lastRefreshFailureReason") or "").strip(),
    }


def _hot_state_refresh_stuck(state: dict[str, Any]) -> bool:
    if not isinstance(state, dict) or not bool(state.get("refreshInProgress")):
        return False
    started_at = _parse_iso_utc(state.get("lastRefreshStartedAt"))
    if started_at is None:
        return True
    return (datetime.now(timezone.utc) - started_at).total_seconds() >= CONTROLLER_HOT_READ_REFRESH_STUCK_SECONDS


def _clear_stuck_hot_refresh(workspace: pathlib.Path, state: dict[str, Any]) -> dict[str, Any]:
    core = _load_core()
    payload = dict(state if isinstance(state, dict) else {})
    payload["refreshInProgress"] = False
    payload["freshnessState"] = "stale" if bool(payload.get("available")) else "missing"
    if not str(payload.get("lastRefreshFailureReason") or "").strip():
        payload["lastRefreshFailureReason"] = "stale_refresh_in_progress_cleared"
    return core.write_controller_hot_read_state(pathlib.Path(workspace).resolve(), payload)


def _is_synthetic_session_key(value: Any) -> bool:
    normalized = str(value or "").strip()
    if not normalized:
        return False
    if normalized in SYNTHETIC_SESSION_EXACT:
        return True
    return any(normalized.startswith(prefix) for prefix in SYNTHETIC_SESSION_PREFIXES)


def _read_controller_daemon_pid(workspace: pathlib.Path) -> int:
    observation = ctl_rpc.canonical_daemon_observation(pathlib.Path(workspace).resolve())
    payload = observation.get("state") if isinstance(observation.get("state"), dict) else _read_json(pathlib.Path(workspace).resolve() / CONTROLLER_DAEMON_STATE_REL)
    try:
        return int((payload if isinstance(payload, dict) else {}).get("pid") or 0)
    except Exception:
        return 0


def _process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _hot_state_invalidation_reason(workspace: pathlib.Path, state: dict[str, Any], *, observation: dict[str, Any] | None = None) -> str:
    if not isinstance(state, dict):
        return "missing_view"
    latest_turn = state.get("latestTurn") if isinstance(state.get("latestTurn"), dict) else {}
    if _is_synthetic_session_key(latest_turn.get("sessionKey")):
        return "synthetic_latest_turn"
    hot_daemon = state.get("controllerDaemonState") if isinstance(state.get("controllerDaemonState"), dict) else {}
    try:
        hot_pid = int(hot_daemon.get("pid") or 0)
    except Exception:
        hot_pid = 0
    observed = observation if isinstance(observation, dict) else ctl_rpc.hot_call_daemon_observation(pathlib.Path(workspace).resolve())
    current_state = observed.get("state") if isinstance(observed.get("state"), dict) else {}
    current_pid = int((current_state if isinstance(current_state, dict) else {}).get("pid") or 0)
    if current_pid > 0 and hot_pid != current_pid:
        return "daemon_pid_mismatch"
    if hot_pid > 0 and not ctl_rpc.process_exists(hot_pid):
        return "daemon_pid_not_running"
    if isinstance(observed.get("rogueInstances"), list) and observed.get("rogueInstances"):
        return "rogue_instances_present"
    return ""


def _hot_state_requires_refresh(workspace: pathlib.Path, state: dict[str, Any]) -> bool:
    return bool(_hot_state_invalidation_reason(workspace, state))


def _hot_state_repairable_invalidation_reason(reason: str) -> bool:
    return str(reason or "").strip() in {"daemon_pid_mismatch", "daemon_pid_not_running", "rogue_instances_present"}


def _repair_cached_daemon_truth(workspace: pathlib.Path, state: dict[str, Any]) -> dict[str, Any]:
    core = _load_core()
    repaired = dict(state if isinstance(state, dict) else {})
    status_view = repaired.get("statusView") if isinstance(repaired.get("statusView"), dict) else {}
    recover_view = repaired.get("recoverView") if isinstance(repaired.get("recoverView"), dict) else {}
    if status_view:
        repaired["statusView"] = _apply_canonical_daemon_state(workspace, status_view)
    if recover_view:
        repaired["recoverView"] = _apply_canonical_daemon_state(workspace, recover_view)
    repaired["lastRefreshFailureReason"] = ""
    return core.write_controller_hot_read_state(pathlib.Path(workspace).resolve(), repaired)


def _text(value: Any) -> str:
    return str(value or "").strip()


def _apply_live_body_loop_state(workspace: pathlib.Path, view: dict[str, Any]) -> dict[str, Any]:
    payload = dict(view if isinstance(view, dict) else {})
    try:
        core = _load_core()
        resolved_workspace = pathlib.Path(workspace).resolve()
        body_loop_state = core.build_body_loop_runtime(resolved_workspace, None)
        body_loop_service_state = core.build_body_loop_service_state(resolved_workspace, None)
        payload["bodyLoopState"] = body_loop_state if isinstance(body_loop_state, dict) else {}
        payload["bodyLoopSummary"] = _text((body_loop_state or {}).get("summary")) if isinstance(body_loop_state, dict) else ""
        payload["bodyLoopServiceState"] = body_loop_service_state if isinstance(body_loop_service_state, dict) else {}
        payload["bodyLoopServiceSummary"] = _text((body_loop_service_state or {}).get("summary")) if isinstance(body_loop_service_state, dict) else ""
        payload["bodyLoopSupervisionMode"] = core.body_loop_supervision_mode(
            body_loop_service_state if isinstance(body_loop_service_state, dict) else {},
            body_loop_state if isinstance(body_loop_state, dict) else {},
        )
        payload["bodyLoopSupervisionSummary"] = core.body_loop_supervision_summary(
            body_loop_service_state if isinstance(body_loop_service_state, dict) else {},
            body_loop_state if isinstance(body_loop_state, dict) else {},
        )
    except Exception as exc:
        payload["bodyLoopStateRefreshError"] = f"{type(exc).__name__}: {exc}"
    return payload


def _serve_cached_hot_view(workspace: pathlib.Path, state: dict[str, Any], view: dict[str, Any], *, freshness_state: str, observation: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = _apply_live_body_loop_state(workspace, view)
    payload = _apply_canonical_daemon_state(workspace, payload, observation=observation)
    payload["hotReadState"] = _hot_state_metadata(state, freshness_state=freshness_state)
    return payload


def _wait_for_hot_read_refresh_completion(workspace: pathlib.Path, *, timeout_seconds: float = 5.0, poll_seconds: float = 0.25) -> tuple[dict[str, Any], dict[str, Any], str]:
    deadline = time.time() + max(0.1, float(timeout_seconds))
    latest_state: dict[str, Any] = {}
    latest_view: dict[str, Any] = {}
    latest_invalid_reason = ""
    while time.time() < deadline:
        latest_state = _hot_read_state(workspace)
        latest_view = latest_state.get("statusView") if isinstance(latest_state.get("statusView"), dict) else {}
        latest_invalid_reason = _hot_state_invalidation_reason(workspace, latest_view) if latest_view else ""
        if latest_view and not bool(latest_state.get("refreshInProgress")) and not latest_invalid_reason:
            return latest_state, latest_view, latest_invalid_reason
        time.sleep(max(0.05, float(poll_seconds)))
    latest_state = _hot_read_state(workspace)
    latest_view = latest_state.get("statusView") if isinstance(latest_state.get("statusView"), dict) else {}
    latest_invalid_reason = _hot_state_invalidation_reason(workspace, latest_view) if latest_view else ""
    return latest_state, latest_view, latest_invalid_reason


def _force_hot_read_refresh_now(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    include_synthetic = bool((payload or {}).get("includeSynthetic")) if isinstance(payload, dict) else False
    return _load_core().refresh_controller_hot_read_state(
        workspace,
        include_synthetic=include_synthetic,
        force=True,
    )


def _bounded_hot_read_degraded_response(workspace: pathlib.Path, state: dict[str, Any], *, label: str, reason: str) -> dict[str, Any]:
    summary = str((state if isinstance(state, dict) else {}).get("summary") or "").strip()
    if summary:
        response_reason = f"Controller hot-read {label} is serving degraded state. {reason} Last cached summary: {summary}"
    else:
        response_reason = f"Controller hot-read {label} is serving degraded state. {reason}"
    return _apply_canonical_daemon_state(
        workspace,
        {
            "status": "PASS",
            "reason": response_reason,
            "hotReadState": _hot_state_metadata(state, freshness_state=str((state if isinstance(state, dict) else {}).get("freshnessState") or "missing")),
        },
    )


def maintain_hot_read_cache(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    resolved_workspace = pathlib.Path(workspace).resolve()
    state = _load_core().load_controller_hot_read_state(resolved_workspace)
    background = bool((payload or {}).get("background")) if isinstance(payload, dict) else False
    if bool(state.get("refreshInProgress")):
        if _hot_state_refresh_stuck(state):
            state = _clear_stuck_hot_refresh(resolved_workspace, state)
        else:
            return {"status": "SKIP", "reason": "controller_hot_read_refresh_in_progress", "hotReadState": _hot_state_metadata(state)}
    if bool(state.get("refreshInProgress")):
        return {"status": "SKIP", "reason": "controller_hot_read_refresh_in_progress", "hotReadState": _hot_state_metadata(state)}
    include_synthetic = bool((payload or {}).get("includeSynthetic")) if isinstance(payload, dict) else False
    missing = not bool(state.get("available"))
    stale = bool(state.get("available")) and not _hot_state_is_fresh(state)
    invalid = False
    invalid_reason = ""
    if isinstance(state.get("statusView"), dict):
        invalid_reason = _hot_state_invalidation_reason(resolved_workspace, state.get("statusView"))
        invalid = bool(invalid_reason)
    if not missing and not stale and not invalid:
        return {"status": "SKIP", "reason": "controller_hot_read_fresh", "hotReadState": _hot_state_metadata(state)}
    if invalid and _hot_state_repairable_invalidation_reason(invalid_reason):
        repaired = _repair_cached_daemon_truth(resolved_workspace, state)
        freshness_state = "fresh" if _hot_state_is_fresh(repaired) else "stale"
        return {"status": "PASS", "reason": "controller_hot_read_daemon_truth_repaired", "hotReadState": _hot_state_metadata(repaired, freshness_state=freshness_state)}
    if background and stale and not invalid:
        return {"status": "SKIP", "reason": "controller_hot_read_stale_background_suppressed", "hotReadState": _hot_state_metadata(state, freshness_state="stale")}
    refreshed = _load_core().refresh_controller_hot_read_state(
        resolved_workspace,
        include_synthetic=include_synthetic,
        force=True,
    )
    return {
        "status": "PASS" if bool(refreshed.get("available")) else "FAIL",
        "reason": str(refreshed.get("summary") or "controller_hot_read_refresh_complete"),
        "hotReadState": _hot_state_metadata(refreshed),
    }


def _apply_canonical_daemon_state(workspace: pathlib.Path, view: dict[str, Any], *, observation: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = dict(view if isinstance(view, dict) else {})
    observed = observation if isinstance(observation, dict) else ctl_rpc.hot_call_daemon_observation(pathlib.Path(workspace).resolve())
    state = observed.get("state") if isinstance(observed.get("state"), dict) else {}
    rogue_instances = observed.get("rogueInstances") if isinstance(observed.get("rogueInstances"), list) else []
    if isinstance(state, dict) and state:
        payload["controllerDaemonState"] = state
        payload["controllerDaemonReady"] = bool(state.get("ready")) or bool(payload.get("controllerDaemonReady"))
    payload["controllerDaemonOwnership"] = {
        "serviceManagedWorkspace": bool((state or {}).get("serviceManagedWorkspace")),
        "canonicalPid": int((state or {}).get("pid") or 0),
        "canonicalOrigin": str((state or {}).get("daemonOrigin") or ""),
        "roguePids": [
            int(item.get("pid") or 0)
            for item in rogue_instances
            if isinstance(item, dict) and int(item.get("pid") or 0) > 0
        ],
    }
    return payload


def status_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    resolved_workspace = pathlib.Path(workspace).resolve()
    state = _hot_read_state(resolved_workspace)
    view = state.get("statusView") if isinstance(state.get("statusView"), dict) else {}
    observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if view else {}
    invalid_reason = _hot_state_invalidation_reason(resolved_workspace, view, observation=observation) if view else ""
    if invalid_reason:
        refreshed = maintain_hot_read_cache(resolved_workspace, payload if isinstance(payload, dict) else {})
        refreshed_state = _hot_read_state(resolved_workspace)
        refreshed_view = refreshed_state.get("statusView") if isinstance(refreshed_state.get("statusView"), dict) else {}
        refreshed_observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if refreshed_view else {}
        refreshed_invalid_reason = _hot_state_invalidation_reason(resolved_workspace, refreshed_view, observation=refreshed_observation) if refreshed_view else ""
        if bool(refreshed_state.get("refreshInProgress")):
            refreshed_state, refreshed_view, refreshed_invalid_reason = _wait_for_hot_read_refresh_completion(resolved_workspace)
            refreshed_observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if refreshed_view else {}
        if bool(refreshed_state.get("refreshInProgress")):
            forced = _force_hot_read_refresh_now(resolved_workspace, payload if isinstance(payload, dict) else {})
            refreshed_state = forced if isinstance(forced, dict) else _hot_read_state(resolved_workspace)
            refreshed_view = refreshed_state.get("statusView") if isinstance(refreshed_state.get("statusView"), dict) else {}
            refreshed_observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if refreshed_view else {}
            refreshed_invalid_reason = _hot_state_invalidation_reason(resolved_workspace, refreshed_view, observation=refreshed_observation) if refreshed_view else ""
        if refreshed_view and _hot_state_is_fresh(refreshed_state) and not refreshed_invalid_reason:
            return _serve_cached_hot_view(resolved_workspace, refreshed_state, refreshed_view, freshness_state="fresh", observation=refreshed_observation)
        if refreshed_view and not refreshed_invalid_reason:
            return _serve_cached_hot_view(resolved_workspace, refreshed_state, refreshed_view, freshness_state="stale", observation=refreshed_observation)
        reason_suffix = str(refreshed.get("reason") or "").strip()
        reason = f"Cached view was invalidated ({invalid_reason}); maintenance refresh is required."
        if reason_suffix:
            reason = f"{reason} {reason_suffix}"
        return _bounded_hot_read_degraded_response(
            resolved_workspace,
            refreshed_state if isinstance(refreshed_state, dict) and refreshed_state else state,
            label="status",
            reason=reason,
        )
    if view and _hot_state_is_fresh(state) and not invalid_reason:
        return _serve_cached_hot_view(resolved_workspace, state, view, freshness_state="fresh", observation=observation)
    if view and not invalid_reason:
        return _serve_cached_hot_view(resolved_workspace, state, view, freshness_state="stale", observation=observation)
    return _bounded_hot_read_degraded_response(
        resolved_workspace,
        state,
        label="status",
        reason="No cached view is available yet; maintenance refresh is required.",
    )


def status_deep_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    include_synthetic = bool((payload or {}).get("includeSynthetic")) if isinstance(payload, dict) else False
    return invoke_command(
        core.cmd_status_deep,
        workspace,
        payload,
        args_overrides={"include_synthetic": include_synthetic},
    )


def turn_state_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_turn_state, workspace, payload)


def debug_context_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_debug_context, workspace, payload)


def recover_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    resolved_workspace = pathlib.Path(workspace).resolve()
    state = _hot_read_state(resolved_workspace)
    view = state.get("recoverView") if isinstance(state.get("recoverView"), dict) else {}
    observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if view else {}
    invalid_reason = _hot_state_invalidation_reason(resolved_workspace, view, observation=observation) if view else ""
    if invalid_reason:
        refreshed = maintain_hot_read_cache(resolved_workspace, payload if isinstance(payload, dict) else {})
        refreshed_state = _hot_read_state(resolved_workspace)
        refreshed_view = refreshed_state.get("recoverView") if isinstance(refreshed_state.get("recoverView"), dict) else {}
        refreshed_observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if refreshed_view else {}
        refreshed_invalid_reason = _hot_state_invalidation_reason(resolved_workspace, refreshed_view, observation=refreshed_observation) if refreshed_view else ""
        if bool(refreshed_state.get("refreshInProgress")):
            deadline = time.time() + 5.0
            while time.time() < deadline:
                refreshed_state = _hot_read_state(resolved_workspace)
                refreshed_view = refreshed_state.get("recoverView") if isinstance(refreshed_state.get("recoverView"), dict) else {}
                refreshed_observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if refreshed_view else {}
                refreshed_invalid_reason = _hot_state_invalidation_reason(resolved_workspace, refreshed_view, observation=refreshed_observation) if refreshed_view else ""
                if refreshed_view and not bool(refreshed_state.get("refreshInProgress")) and not refreshed_invalid_reason:
                    break
                time.sleep(0.25)
        if bool(refreshed_state.get("refreshInProgress")):
            forced = _force_hot_read_refresh_now(resolved_workspace, payload if isinstance(payload, dict) else {})
            refreshed_state = forced if isinstance(forced, dict) else _hot_read_state(resolved_workspace)
            refreshed_view = refreshed_state.get("recoverView") if isinstance(refreshed_state.get("recoverView"), dict) else {}
            refreshed_observation = ctl_rpc.hot_call_daemon_observation(resolved_workspace) if refreshed_view else {}
            refreshed_invalid_reason = _hot_state_invalidation_reason(resolved_workspace, refreshed_view, observation=refreshed_observation) if refreshed_view else ""
        if refreshed_view and _hot_state_is_fresh(refreshed_state) and not refreshed_invalid_reason:
            return _serve_cached_hot_view(resolved_workspace, refreshed_state, refreshed_view, freshness_state="fresh", observation=refreshed_observation)
        if refreshed_view and not refreshed_invalid_reason:
            return _serve_cached_hot_view(resolved_workspace, refreshed_state, refreshed_view, freshness_state="stale", observation=refreshed_observation)
        reason_suffix = str(refreshed.get("reason") or "").strip()
        reason = f"Cached view was invalidated ({invalid_reason}); maintenance refresh is required."
        if reason_suffix:
            reason = f"{reason} {reason_suffix}"
        return _bounded_hot_read_degraded_response(
            resolved_workspace,
            refreshed_state if isinstance(refreshed_state, dict) and refreshed_state else state,
            label="recover",
            reason=reason,
        )
    if view and _hot_state_is_fresh(state) and not invalid_reason:
        return _serve_cached_hot_view(resolved_workspace, state, view, freshness_state="fresh", observation=observation)
    if view and not invalid_reason:
        return _serve_cached_hot_view(resolved_workspace, state, view, freshness_state="stale", observation=observation)
    return _bounded_hot_read_degraded_response(
        resolved_workspace,
        state,
        label="recover",
        reason="No cached view is available yet; maintenance refresh is required.",
    )


def recover_deep_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    include_synthetic = bool((payload or {}).get("includeSynthetic")) if isinstance(payload, dict) else False
    return invoke_command(
        core.cmd_recover_deep,
        workspace,
        payload,
        args_overrides={"include_synthetic": include_synthetic},
    )


def temporal_awareness_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_temporal_awareness_review, workspace, payload)


def recall_family_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_recall_family_review, workspace, payload)


def spacetime_journal_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_spacetime_journal_review, workspace, payload)


def spacetime_journal_import(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_spacetime_journal_import, workspace, payload)


def due_task_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_due_task_review, workspace, payload)


def headvoice_query_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_headvoice_query_review, workspace, payload)


def headvoice_query_import(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_headvoice_query_import, workspace, payload)


def headvoice_query_reconcile(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_headvoice_query_reconcile, workspace, payload)
