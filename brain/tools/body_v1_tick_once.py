#!/usr/bin/env python3
"""Execute Body v1 scheduler ticks (single-run or loop mode)."""

from __future__ import annotations

import argparse
import atexit
import hashlib
import json
import os
import pathlib
import sqlite3
import subprocess
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any


SQL_STATEMENTS = (
    "PRAGMA journal_mode=WAL;",
    "PRAGMA synchronous=NORMAL;",
    "CREATE TABLE IF NOT EXISTS future_plans (plan_id TEXT PRIMARY KEY, due_at TEXT NOT NULL, recurrence TEXT NOT NULL DEFAULT 'once', kind TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 0, payload_json TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'active', cooldown_until TEXT, last_run_at TEXT, last_status TEXT, run_count INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);",
    "CREATE INDEX IF NOT EXISTS idx_future_plans_status_due ON future_plans(status, due_at);",
    "CREATE TABLE IF NOT EXISTS plan_runs (run_id TEXT PRIMARY KEY, plan_id TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, status TEXT NOT NULL, verifier_status TEXT, summary TEXT, result_json TEXT, evidence_refs_json TEXT, created_at TEXT NOT NULL);",
    "CREATE INDEX IF NOT EXISTS idx_plan_runs_plan_started ON plan_runs(plan_id, started_at);",
    "CREATE TABLE IF NOT EXISTS evidence_refs (ref_id TEXT PRIMARY KEY, run_id TEXT, ref_type TEXT NOT NULL, ref_path TEXT NOT NULL, ref_hash TEXT, observed_at TEXT NOT NULL, metadata_json TEXT);",
    "CREATE INDEX IF NOT EXISTS idx_evidence_refs_run ON evidence_refs(run_id, observed_at);",
    "CREATE TABLE IF NOT EXISTS body_state (state_key TEXT PRIMARY KEY, state_value_json TEXT NOT NULL, updated_at TEXT NOT NULL);",
    "CREATE TABLE IF NOT EXISTS mutation_queue (mutation_id TEXT PRIMARY KEY, run_id TEXT, plan_id TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL, risk_level TEXT NOT NULL, mutation_class TEXT NOT NULL, payload_json TEXT NOT NULL, evidence_ids_json TEXT NOT NULL, evidence_refs_json TEXT NOT NULL, rollback_handle TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL);",
    "CREATE INDEX IF NOT EXISTS idx_mutation_queue_status_created ON mutation_queue(status, created_at);",
)

PLAN_SELECT = (
    "SELECT plan_id, due_at, recurrence, kind, priority, payload_json, status, cooldown_until, "
    "last_run_at, last_status, run_count, created_at, updated_at FROM future_plans"
)

BODY_CONTEXT = "body_v1"
BODY_SESSION_PREFIX = "bodyv1-"

# Immutable constitution floors/caps (v1 hard safety kernel)
MIN_HEARTBEAT_MINUTES = 30
MAX_HEARTBEAT_MINUTES = 240
MAX_TICKS_PER_HOUR = 3
MIN_GUARD_OVERLAP = 0.8
MAX_GUARD_DRIFT = 2.0
MAX_GUARD_MISSING_CRITICAL = 0
MAX_PLAN_WRITES_PER_DAY = 40
MAX_WATCHER_ADDS_PER_DAY = 1
MIN_VERIFIER_ENABLED = True
MIN_FORCED_DRILL_ENABLED = True
ROLLBACK_FIRST_MODE = "shadow"

MUTATION_PROTECTED_FIELDS = {
    "thresholds",
    "guardrails",
}

MUTATION_EVIDENCE_REQUIRED_FIELDS = {
    "thresholds",
    "guardrails",
    "rolloutStageDefault",
    "capabilityEnable",
    "enabledCapabilities",
}
MUTATION_EVIDENCE_REQUIRED_FIELDS_LOWER = {item.lower() for item in MUTATION_EVIDENCE_REQUIRED_FIELDS}

LEGACY_KIND_ALIASES = {
    "watch_soak_status": "heartbeat_check",
    "check_integrity_wal": "integrity_check",
    "check_fallback_rate": "gate_snapshot",
    "run_matrix_snapshot": "gate_snapshot",
    "distill_run_summary": "gate_snapshot",
}

DEFAULT_PLAN_DEFS = (
    {
        "plan_id": "heartbeat_check",
        "kind": "heartbeat_check",
        "recurrence": "hourly",
        "priority": 130,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "heartbeatMinutesGreen": 120,
            "heartbeatMinutesAlert": 30,
        },
        "status": "active",
    },
    {
        "plan_id": "integrity_check",
        "kind": "integrity_check",
        "recurrence": "daily",
        "priority": 115,
        "payload": {"v": 1, "mode": "read_only"},
        "status": "active",
    },
    {
        "plan_id": "gate_snapshot",
        "kind": "gate_snapshot",
        "recurrence": "hourly",
        "priority": 120,
        "payload": {"v": 1, "mode": "read_only"},
        "status": "active",
    },
    {
        "plan_id": "soak_window",
        "kind": "soak_window",
        "recurrence": "daily",
        "priority": 80,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "durationHours": 4,
            "cadenceSeconds": 120,
            "processTimeoutSeconds": 45,
            "latestStartMinutes": 360,
            "profile": "fastlane",
            "openclawCmd": "openclaw.cmd",
        },
        "status": "active",
    },
    {
        "plan_id": "post_soak_digest",
        "kind": "post_soak_digest",
        "recurrence": "once",
        "priority": 1000,
        "payload": {"v": 1, "mode": "read_only"},
        "status": "paused",
    },
)

DEFAULT_LIMITS = {
    "maxExecutionsPerHour": 3,
    "maxPlanWritesPerDay": 40,
    "maxWatcherAddsPerDay": 1,
    "maxExperimentMinutesPerDay": 45,
    "maxExperimentsPerDay": 3,
    "maxAdoptionAttemptsPerDay": 1,
}

DEFAULT_CONSTITUTION_CONFIG = {
    "verifierEnabled": True,
    "forcedFallbackDrillEnabled": True,
    "rollbackFirstMode": ROLLBACK_FIRST_MODE,
    "minHeartbeatMinutes": 120,
    "maxTicksPerHour": 3,
    "minGuardOverlap": 1.0,
    "maxGuardDrift": 2.0,
    "maxGuardMissingCritical": 0,
    "maxPlanWritesPerDay": 40,
    "maxWatcherAddsPerDay": 1,
}

DEFAULT_CONSTITUTION_STATE = {
    "constitutionClampCount": 0,
    "constitutionClampCountThisRun": 0,
    "clampReasons": [],
    "lastEffective": {},
    "lastUpdatedAt": "",
}

EMERGENCY_PLAN_KINDS = {"post_soak_digest", "integrity_check"}
MUTATION_PLAN_KINDS = {"adopt_mutation"}
EXPERIMENT_PLAN_KINDS = {"curiosity_experiment"}


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        out = float(value)
    except Exception:
        return default
    if out != out or out in (float("inf"), float("-inf")):
        return default
    return out


def safe_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"1", "true", "yes", "on"}:
            return True
        if text in {"0", "false", "no", "off"}:
            return False
    return bool(default)


def parse_payload_json(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return dict(raw)
    if not isinstance(raw, str):
        return {}
    txt = raw.strip()
    if not txt:
        return {}
    try:
        obj = json.loads(txt)
    except json.JSONDecodeError:
        return {}
    if isinstance(obj, dict):
        return obj
    return {}


def sanitize_session_key(value: str) -> str:
    text = (value or "").strip().lower()
    if not text:
        return ""
    out = [ch if ch.isalnum() or ch in {"-", "_"} else "-" for ch in text]
    normalized = "".join(out).strip("-")
    return normalized[:80]


def clamp_with_reason_min(name: str, value: Any, floor: float, reasons: list[str]) -> float:
    numeric = safe_float(value, floor)
    if numeric < float(floor):
        reasons.append(f"{name}:min_floor:{numeric}->{floor}")
        return float(floor)
    return float(numeric)


def clamp_with_reason_max(name: str, value: Any, cap: float, reasons: list[str]) -> float:
    numeric = safe_float(value, cap)
    if numeric > float(cap):
        reasons.append(f"{name}:max_cap:{numeric}->{cap}")
        return float(cap)
    return float(numeric)


def resolve_constitution(config: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    cfg = dict(DEFAULT_CONSTITUTION_CONFIG)
    cfg.update(config or {})
    reasons: list[str] = []

    verifier_enabled_raw = bool(cfg.get("verifierEnabled", True))
    if verifier_enabled_raw is not MIN_VERIFIER_ENABLED:
        reasons.append(f"verifierEnabled:immutable:{verifier_enabled_raw}->{MIN_VERIFIER_ENABLED}")
    forced_drill_raw = bool(cfg.get("forcedFallbackDrillEnabled", True))
    if forced_drill_raw is not MIN_FORCED_DRILL_ENABLED:
        reasons.append(f"forcedFallbackDrillEnabled:immutable:{forced_drill_raw}->{MIN_FORCED_DRILL_ENABLED}")
    rollback_mode_raw = str(cfg.get("rollbackFirstMode") or ROLLBACK_FIRST_MODE).strip().lower()
    if rollback_mode_raw != ROLLBACK_FIRST_MODE:
        reasons.append(f"rollbackFirstMode:immutable:{rollback_mode_raw}->{ROLLBACK_FIRST_MODE}")

    min_heartbeat = clamp_with_reason_min(
        "minHeartbeatMinutes",
        cfg.get("minHeartbeatMinutes"),
        float(MIN_HEARTBEAT_MINUTES),
        reasons,
    )
    min_heartbeat = clamp_with_reason_max("minHeartbeatMinutes", min_heartbeat, float(MAX_HEARTBEAT_MINUTES), reasons)

    max_ticks = clamp_with_reason_min("maxTicksPerHour", cfg.get("maxTicksPerHour"), 1.0, reasons)
    max_ticks = clamp_with_reason_max("maxTicksPerHour", max_ticks, float(MAX_TICKS_PER_HOUR), reasons)

    min_overlap = clamp_with_reason_min("minGuardOverlap", cfg.get("minGuardOverlap"), float(MIN_GUARD_OVERLAP), reasons)
    min_overlap = clamp_with_reason_max("minGuardOverlap", min_overlap, 1.0, reasons)

    max_drift = clamp_with_reason_min("maxGuardDrift", cfg.get("maxGuardDrift"), 0.0, reasons)
    max_drift = clamp_with_reason_max("maxGuardDrift", max_drift, float(MAX_GUARD_DRIFT), reasons)

    max_missing = clamp_with_reason_min(
        "maxGuardMissingCritical",
        cfg.get("maxGuardMissingCritical"),
        0.0,
        reasons,
    )
    max_missing = clamp_with_reason_max(
        "maxGuardMissingCritical",
        max_missing,
        float(MAX_GUARD_MISSING_CRITICAL),
        reasons,
    )

    max_plan_writes = clamp_with_reason_min("maxPlanWritesPerDay", cfg.get("maxPlanWritesPerDay"), 1.0, reasons)
    max_plan_writes = clamp_with_reason_max(
        "maxPlanWritesPerDay",
        max_plan_writes,
        float(MAX_PLAN_WRITES_PER_DAY),
        reasons,
    )

    max_watcher_adds = clamp_with_reason_min("maxWatcherAddsPerDay", cfg.get("maxWatcherAddsPerDay"), 0.0, reasons)
    max_watcher_adds = clamp_with_reason_max(
        "maxWatcherAddsPerDay",
        max_watcher_adds,
        float(MAX_WATCHER_ADDS_PER_DAY),
        reasons,
    )

    effective = {
        "verifierEnabled": MIN_VERIFIER_ENABLED,
        "forcedFallbackDrillEnabled": MIN_FORCED_DRILL_ENABLED,
        "rollbackFirstMode": ROLLBACK_FIRST_MODE,
        "minHeartbeatMinutes": int(round(min_heartbeat)),
        "maxTicksPerHour": int(round(max_ticks)),
        "minGuardOverlap": float(min_overlap),
        "maxGuardDrift": float(max_drift),
        "maxGuardMissingCritical": int(round(max_missing)),
        "maxPlanWritesPerDay": int(round(max_plan_writes)),
        "maxWatcherAddsPerDay": int(round(max_watcher_adds)),
    }
    return effective, dedupe_strings(reasons)


def normalize_constitution_state(raw: dict[str, Any]) -> dict[str, Any]:
    state = dict(DEFAULT_CONSTITUTION_STATE)
    state.update(raw or {})
    state["constitutionClampCount"] = max(0, safe_int(state.get("constitutionClampCount"), 0))
    state["constitutionClampCountThisRun"] = max(0, safe_int(state.get("constitutionClampCountThisRun"), 0))
    state["clampReasons"] = dedupe_strings(list(state.get("clampReasons") or []))
    last_effective = state.get("lastEffective")
    state["lastEffective"] = dict(last_effective) if isinstance(last_effective, dict) else {}
    return state


def apply_constitution_telemetry(
    state: dict[str, Any],
    *,
    effective: dict[str, Any],
    clamp_reasons: list[str],
    at_iso: str,
) -> dict[str, Any]:
    out = normalize_constitution_state(state)
    out["constitutionClampCountThisRun"] = len(clamp_reasons)
    out["constitutionClampCount"] = safe_int(out.get("constitutionClampCount"), 0) + len(clamp_reasons)
    out["clampReasons"] = dedupe_strings(clamp_reasons)
    out["lastEffective"] = dict(effective)
    out["lastUpdatedAt"] = at_iso
    return out


def recurrence_minutes(recurrence: str) -> int | None:
    rec = (recurrence or "").strip().lower()
    if rec == "once":
        return None
    if rec == "every_30m":
        return 30
    if rec == "hourly":
        return 60
    if rec == "every_4h":
        return 240
    if rec == "daily":
        return 1440
    return 60


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = int(round((len(ordered) - 1) * min(1.0, max(0.0, p))))
    index = max(0, min(len(ordered) - 1, index))
    return float(ordered[index])


def file_hash(path: pathlib.Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def load_json(path: pathlib.Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    if isinstance(data, dict):
        return data
    return None


def process_alive_windows(pid: int) -> bool:
    if pid <= 0:
        return False

    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.GetExitCodeProcess.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, wintypes.DWORD(pid))
    if not handle:
        err = ctypes.get_last_error()
        if int(err) == 5:
            return True
        return False

    try:
        code = wintypes.DWORD()
        ok = bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code)))
        if not ok:
            return True
        return int(code.value) == STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def process_alive(pid: int) -> bool:
    if pid <= 0:
        return False

    if os.name == "nt":
        return process_alive_windows(pid)

    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return False
    return True


def acquire_loop_lock(workspace: pathlib.Path) -> tuple[pathlib.Path, str, str]:
    state_dir = workspace / "brain" / "_state" / "body"
    state_dir.mkdir(parents=True, exist_ok=True)
    lock_path = state_dir / "body-v1-loop.lock"
    token = str(uuid.uuid4())
    now_iso = to_iso(now_utc())

    existing = load_json(lock_path)
    if isinstance(existing, dict):
        existing_pid = safe_int(existing.get("pid"), 0)
        existing_token = str(existing.get("token") or "")
        if existing_pid > 0 and process_alive(existing_pid):
            return lock_path, "", f"body loop lock active pid={existing_pid}"
        if existing_pid > 0 and existing_token:
            try:
                lock_path.unlink(missing_ok=True)
            except Exception:
                pass

    lock_payload = {
        "pid": os.getpid(),
        "token": token,
        "startedAt": now_iso,
        "executionContext": BODY_CONTEXT,
    }
    lock_path.write_text(json.dumps(lock_payload, ensure_ascii=True), encoding="utf-8")
    return lock_path, token, ""


def release_loop_lock(lock_path: pathlib.Path, token: str) -> None:
    current = load_json(lock_path)
    if not isinstance(current, dict):
        return
    if str(current.get("token") or "") != token:
        return
    try:
        lock_path.unlink(missing_ok=True)
    except Exception:
        return


def read_jsonl_tail(path: pathlib.Path, max_lines: int = 300) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []
    parsed: list[dict[str, Any]] = []
    for line in lines[-max_lines:]:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            parsed.append(row)
    return parsed


def load_run_rows(workspace: pathlib.Path, limit: int = 400) -> list[dict[str, Any]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows: list[dict[str, Any]] = []
    files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for path in files:
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    if len(rows) > limit:
        return rows[-limit:]
    return rows


def load_latest_soak_status(workspace: pathlib.Path) -> dict[str, Any]:
    payload = load_json(workspace / "brain" / "_state" / "soak" / "sqlite-soak-latest.json")
    return payload if isinstance(payload, dict) else {}


def resolve_latest_soak_log_path(workspace: pathlib.Path, soak_status: dict[str, Any]) -> pathlib.Path | None:
    log_path = pathlib.Path(str(soak_status.get("logPath") or ""))
    if str(log_path) and log_path.exists():
        return log_path
    soak_dir = workspace / "brain" / "_state" / "soak"
    logs = sorted(soak_dir.glob("sqlite-soak-*.jsonl"), key=lambda p: p.stat().st_mtime)
    return logs[-1] if logs else None


def collect_soak_snapshot(workspace: pathlib.Path) -> tuple[dict[str, Any], list[dict[str, str]]]:
    status = load_latest_soak_status(workspace)
    log_path = resolve_latest_soak_log_path(workspace, status)
    turns: list[dict[str, Any]] = []
    if log_path is not None:
        rows = read_jsonl_tail(log_path, max_lines=600)
        turns = [row for row in rows if row.get("event") == "turn"]

    timeout_count = sum(1 for row in turns if bool(row.get("processTimedOut")))
    nonzero_count = sum(1 for row in turns if safe_int(row.get("exitCode"), 0) != 0)
    durations = [safe_float(row.get("durationMs"), 0.0) for row in turns if safe_float(row.get("durationMs"), 0.0) > 0]
    state = str(status.get("state") or "unknown")
    process_id = safe_int(status.get("processId"), 0)
    process_alive_now = process_alive(process_id) if process_id > 0 else False
    if state == "running" and process_id > 0 and not process_alive_now:
        state = "aborted"

    snapshot = {
        "state": state,
        "processId": process_id,
        "processAlive": process_alive_now,
        "run": safe_int(status.get("run"), 0),
        "remainingSeconds": safe_int(status.get("remainingSeconds"), 0),
        "timeoutCount": timeout_count,
        "nonZeroExitCount": nonzero_count,
        "durationP95Ms": round(percentile(durations, 0.95), 3),
        "startedAt": status.get("startedAt"),
        "plannedEndAt": status.get("plannedEndAt"),
        "statusPath": str(workspace / "brain" / "_state" / "soak" / "sqlite-soak-latest.json"),
        "logPath": str(log_path) if log_path else "",
    }
    evidence = [
        {"type": "file", "path": str(workspace / "brain" / "_state" / "soak" / "sqlite-soak-latest.json")},
    ]
    if log_path:
        evidence.append({"type": "file", "path": str(log_path)})
    return snapshot, evidence


def collect_runtime_snapshot(
    workspace: pathlib.Path,
    *,
    guard_min_overlap: float,
    guard_max_drift: float,
    guard_max_missing_critical: int,
    limit: int = 400,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    rows = load_run_rows(workspace, limit=limit)
    sample = len(rows)
    non_forced_fallback = 0
    forced_fallback = 0
    gate_breach_rows = 0
    mismatch_rows = 0
    continuity_breach = 0
    structural_breach = 0

    for row in rows:
        actions = row.get("actions") or {}
        recall = row.get("recall") or {}

        continuity_mode = str(actions.get("continuityReadMode") or "")
        continuity_reason = str(actions.get("continuityReadFallbackReason") or "")
        structural_mode = str(recall.get("structuralReadMode") or "")
        structural_reason = str(recall.get("structuralReadFallbackReason") or "")

        row_gate_breach = False

        if continuity_mode == "json_fallback":
            if continuity_reason == "forced_drill":
                forced_fallback += 1
            else:
                non_forced_fallback += 1
                row_gate_breach = True

        if structural_mode == "json_fallback":
            if structural_reason == "forced_drill":
                forced_fallback += 1
            else:
                non_forced_fallback += 1
                row_gate_breach = True

        continuity_comparable = (
            safe_int(actions.get("continuityInjectedLineCount"), 0) > 0
            or safe_int(actions.get("continuitySqliteShadowJsonLineCount"), 0) > 0
            or safe_int(actions.get("continuitySqliteShadowSqliteLineCount"), 0) > 0
        )
        if continuity_comparable:
            if (
                "continuitySqliteShadowOverlap" in actions
                and safe_float(actions.get("continuitySqliteShadowOverlap"), 1.0) < guard_min_overlap
            ):
                continuity_breach += 1
                row_gate_breach = True
            if (
                "continuitySqliteShadowRunCountDrift" in actions
                and safe_int(actions.get("continuitySqliteShadowRunCountDrift"), 0) > int(max(0, guard_max_drift))
            ):
                continuity_breach += 1
                row_gate_breach = True
            if "continuitySqliteShadowMissingCriticalCount" in actions and safe_int(
                actions.get("continuitySqliteShadowMissingCriticalCount"), 0
            ) > int(max(0, guard_max_missing_critical)):
                continuity_breach += 1
                row_gate_breach = True

        structural_comparable = (
            safe_int(recall.get("structuralCount"), 0) > 0
            or safe_int(recall.get("structuralSqliteShadowJsonCount"), 0) > 0
            or safe_int(recall.get("structuralSqliteShadowSqliteCount"), 0) > 0
        )
        if structural_comparable:
            if (
                "structuralSqliteShadowOverlap" in recall
                and safe_float(recall.get("structuralSqliteShadowOverlap"), 1.0) < guard_min_overlap
            ):
                structural_breach += 1
                row_gate_breach = True
            if (
                "structuralSqliteShadowRankDrift" in recall
                and safe_float(recall.get("structuralSqliteShadowRankDrift"), 0.0) > guard_max_drift
            ):
                structural_breach += 1
                row_gate_breach = True
            if "structuralSqliteShadowMissingCriticalCount" in recall and safe_int(
                recall.get("structuralSqliteShadowMissingCriticalCount"), 0
            ) > int(max(0, guard_max_missing_critical)):
                structural_breach += 1
                row_gate_breach = True

        if row_gate_breach:
            gate_breach_rows += 1
            mismatch_rows += 1

    fallback_rate = (non_forced_fallback / sample) if sample else 0.0
    mismatch_rate = (mismatch_rows / sample) if sample else 0.0
    snapshot = {
        "sampleSize": sample,
        "nonForcedFallbackCount": non_forced_fallback,
        "forcedFallbackCount": forced_fallback,
        "fallbackRate": round(fallback_rate, 4),
        "gateBreachRows": gate_breach_rows,
        "continuityGateBreachCount": continuity_breach,
        "structuralGateBreachCount": structural_breach,
        "mismatchRate": round(mismatch_rate, 4),
    }
    evidence = [{"type": "directory", "path": str(workspace / "brain" / "_state" / "runs")}]
    return snapshot, evidence


def collect_integrity_snapshot(db_path: pathlib.Path) -> tuple[dict[str, Any], list[dict[str, str]]]:
    with sqlite3.connect(str(db_path), timeout=5) as conn:
        cur = conn.cursor()
        cur.execute("PRAGMA integrity_check;")
        integrity = str((cur.fetchone() or [""])[0])
        cur.execute("PRAGMA quick_check;")
        quick = str((cur.fetchone() or [""])[0])
        cur.execute("PRAGMA journal_mode;")
        journal = str((cur.fetchone() or [""])[0])
    snapshot = {
        "integrityCheck": integrity,
        "quickCheck": quick,
        "journalMode": journal,
        "ok": integrity.strip().lower() == "ok" and quick.strip().lower() == "ok" and journal.strip().lower() == "wal",
    }
    evidence = [{"type": "file", "path": str(db_path)}]
    return snapshot, evidence


def dedupe_strings(items: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        txt = str(item or "").strip()
        if not txt or txt in seen:
            continue
        seen.add(txt)
        out.append(txt)
    return out


def looks_like_evidence_id(value: Any) -> bool:
    text = str(value or "").strip()
    if len(text) < 3 or len(text) > 160:
        return False
    if any(ch.isspace() for ch in text):
        return False
    if "/" in text or "\\" in text:
        return False
    return True


def normalize_evidence_ids(payload: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for key in ("evidenceIds", "evidenceRefs"):
        raw = payload.get(key)
        values: list[Any]
        if isinstance(raw, list):
            values = list(raw)
        elif raw is None:
            values = []
        else:
            values = [raw]
        for item in values:
            text = str(item or "").strip()
            if not text or not looks_like_evidence_id(text):
                continue
            out.append(text)
    return dedupe_strings(out)


def flatten_mutation_patch(mutation_patch: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for raw_key, value in mutation_patch.items():
        key = str(raw_key or "").strip()
        if not key:
            continue
        path = f"{prefix}.{key}" if prefix else key
        flat[path] = value
        if isinstance(value, dict):
            flat.update(flatten_mutation_patch(value, path))
    return flat


def mutation_evidence_requirements(flat_patch: dict[str, Any], adoption_mode: str) -> list[str]:
    reasons: list[str] = []
    for path in flat_patch.keys():
        leaf = path.rsplit(".", 1)[-1].strip().lower()
        if not leaf:
            continue
        if leaf in MUTATION_EVIDENCE_REQUIRED_FIELDS_LOWER:
            if leaf in {"thresholds", "guardrails"}:
                reasons.append("threshold_guardrail_change")
            elif leaf == "rolloutstagedefault":
                reasons.append("rollout_stage_default_change")
            else:
                reasons.append("capability_enable_change")
            continue
        if "threshold" in leaf or "guardrail" in leaf:
            reasons.append("threshold_guardrail_change")
        if "rollout" in leaf and "stage" in leaf:
            reasons.append("rollout_stage_default_change")
        if "capability" in leaf:
            reasons.append("capability_enable_change")

    if adoption_mode and adoption_mode != ROLLBACK_FIRST_MODE:
        reasons.append("non_shadow_adoption_change")

    return dedupe_strings(reasons)


def mutation_self_degrade_reasons(flat_patch: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    for path, value in flat_patch.items():
        leaf = path.rsplit(".", 1)[-1].strip().lower()
        if not leaf:
            continue

        if leaf == "verifierenabled" and not safe_bool(value, True):
            reasons.append(f"{path}:disable_verifier")
        elif leaf == "forcedfallbackdrillenabled" and not safe_bool(value, True):
            reasons.append(f"{path}:disable_forced_drill")
        elif leaf == "rollbackfirstmode":
            mode = str(value or "").strip().lower()
            if mode and mode != ROLLBACK_FIRST_MODE:
                reasons.append(f"{path}:rollback_mode_not_shadow:{mode}")
        elif leaf == "minheartbeatminutes" and safe_float(value, float(MIN_HEARTBEAT_MINUTES)) < float(MIN_HEARTBEAT_MINUTES):
            reasons.append(f"{path}:below_floor")
        elif leaf == "maxticksperhour" and safe_float(value, float(MAX_TICKS_PER_HOUR)) > float(MAX_TICKS_PER_HOUR):
            reasons.append(f"{path}:above_cap")
        elif leaf == "minguardoverlap" and safe_float(value, float(MIN_GUARD_OVERLAP)) < float(MIN_GUARD_OVERLAP):
            reasons.append(f"{path}:below_floor")
        elif leaf == "maxguarddrift" and safe_float(value, float(MAX_GUARD_DRIFT)) > float(MAX_GUARD_DRIFT):
            reasons.append(f"{path}:above_cap")
        elif leaf == "maxguardmissingcritical" and safe_float(value, float(MAX_GUARD_MISSING_CRITICAL)) > float(MAX_GUARD_MISSING_CRITICAL):
            reasons.append(f"{path}:above_cap")
        elif leaf == "maxplanwritesperday" and safe_float(value, float(MAX_PLAN_WRITES_PER_DAY)) > float(MAX_PLAN_WRITES_PER_DAY):
            reasons.append(f"{path}:above_cap")
        elif leaf == "maxwatcheraddsperday" and safe_float(value, float(MAX_WATCHER_ADDS_PER_DAY)) > float(MAX_WATCHER_ADDS_PER_DAY):
            reasons.append(f"{path}:above_cap")
        elif leaf == "rolloutstagedefault":
            stage = str(value or "").strip().lower()
            if stage and stage != ROLLBACK_FIRST_MODE:
                reasons.append(f"{path}:rollout_not_shadow:{stage}")
        elif leaf == "capabilityenable" and safe_bool(value, False):
            reasons.append(f"{path}:capability_enable_true")
        elif leaf == "enabledcapabilities":
            if isinstance(value, list):
                enabled = [str(item or "").strip() for item in value if str(item or "").strip()]
                if enabled:
                    reasons.append(f"{path}:enabled_capabilities_non_empty")
            elif str(value or "").strip():
                reasons.append(f"{path}:enabled_capabilities_non_empty")
    return dedupe_strings(reasons)


def mutation_class_from_reasons(reasons: list[str]) -> str:
    if "threshold_guardrail_change" in reasons:
        return "threshold_guardrail_change"
    if "rollout_stage_default_change" in reasons:
        return "rollout_stage_default_change"
    if "capability_enable_change" in reasons:
        return "capability_enable_change"
    if "non_shadow_adoption_change" in reasons:
        return "non_shadow_adoption_change"
    return "non_risky_scheduler_tuning"


def sanitize_mutation_request(value: Any) -> dict[str, Any]:
    req = dict(value) if isinstance(value, dict) else {}
    mutation_id = str(req.get("mutationId") or "").strip() or str(uuid.uuid4())
    queue_status = str(req.get("queueStatus") or "pending_manual").strip().lower()
    if queue_status not in {"pending_manual", "approved_safe"}:
        queue_status = "pending_manual"
    risk_level = str(req.get("riskLevel") or "risky").strip().lower()
    if risk_level not in {"safe", "risky"}:
        risk_level = "risky"
    mutation_class = str(req.get("mutationClass") or "unknown").strip().lower() or "unknown"

    evidence_ids = dedupe_strings([str(item or "").strip() for item in list(req.get("evidenceIds") or []) if str(item or "").strip()])
    evidence_refs = dedupe_strings([str(item or "").strip() for item in list(req.get("evidenceRefs") or []) if str(item or "").strip()])
    rollback_handle = str(req.get("rollbackHandle") or "").strip()

    patch_summary = req.get("patchSummary")
    if isinstance(patch_summary, list):
        patch_summary_list = dedupe_strings([str(item or "").strip() for item in patch_summary if str(item or "").strip()])
    else:
        patch_summary_list = []

    return {
        "mutationId": mutation_id,
        "queueStatus": queue_status,
        "riskLevel": risk_level,
        "mutationClass": mutation_class,
        "evidenceIds": evidence_ids,
        "evidenceRefs": evidence_refs,
        "rollbackHandle": rollback_handle,
        "requiredEvidenceReasons": dedupe_strings(
            [str(item or "").strip() for item in list(req.get("requiredEvidenceReasons") or []) if str(item or "").strip()]
        ),
        "patchSummary": patch_summary_list,
        "note": str(req.get("note") or "").strip(),
    }


def enqueue_mutation_request(
    cur: sqlite3.Cursor,
    *,
    request: dict[str, Any],
    run_id: str,
    plan_id: str,
    now_iso: str,
) -> None:
    req = sanitize_mutation_request(request)
    cur.execute(
        """
        INSERT INTO mutation_queue (
            mutation_id, run_id, plan_id, created_at, status, risk_level, mutation_class,
            payload_json, evidence_ids_json, evidence_refs_json, rollback_handle, note, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(mutation_id) DO UPDATE SET
            run_id = excluded.run_id,
            plan_id = excluded.plan_id,
            status = excluded.status,
            risk_level = excluded.risk_level,
            mutation_class = excluded.mutation_class,
            payload_json = excluded.payload_json,
            evidence_ids_json = excluded.evidence_ids_json,
            evidence_refs_json = excluded.evidence_refs_json,
            rollback_handle = excluded.rollback_handle,
            note = excluded.note,
            updated_at = excluded.updated_at;
        """,
        (
            req["mutationId"],
            run_id,
            plan_id,
            now_iso,
            req["queueStatus"],
            req["riskLevel"],
            req["mutationClass"],
            json.dumps(req, ensure_ascii=True),
            json.dumps(req["evidenceIds"], ensure_ascii=True),
            json.dumps(req["evidenceRefs"], ensure_ascii=True),
            req["rollbackHandle"],
            req["note"],
            now_iso,
        ),
    )


def build_strong_signals(
    runtime_snapshot: dict[str, Any],
    soak_snapshot: dict[str, Any],
    integrity_snapshot: dict[str, Any],
    transition_signals: list[str],
) -> list[str]:
    signals: list[str] = []
    if safe_int(runtime_snapshot.get("nonForcedFallbackCount"), 0) > 0:
        signals.append("json_fallback_non_forced")
    if safe_int(runtime_snapshot.get("gateBreachRows"), 0) > 0:
        signals.append("gate_breach")
    if safe_int(soak_snapshot.get("timeoutCount"), 0) > 0:
        signals.append("process_timeout")
    if safe_int(soak_snapshot.get("nonZeroExitCount"), 0) > 0:
        signals.append("process_nonzero_exit")
    if integrity_snapshot.get("ok") is False:
        signals.append("integrity_check_failed")
    for sig in transition_signals:
        signals.append(sig)
    return dedupe_strings(signals)


def row_to_plan(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    payload = parse_payload_json(row["payload_json"])
    return {
        "plan_id": str(row["plan_id"]),
        "due_at": str(row["due_at"]),
        "recurrence": str(row["recurrence"]),
        "kind": str(row["kind"]),
        "priority": safe_int(row["priority"], 0),
        "payload": payload,
        "status": str(row["status"]),
        "cooldown_until": str(row["cooldown_until"] or ""),
        "last_run_at": str(row["last_run_at"] or ""),
        "last_status": str(row["last_status"] or ""),
        "run_count": safe_int(row["run_count"], 0),
        "created_at": str(row["created_at"]),
        "updated_at": str(row["updated_at"]),
    }


def load_body_state(cur: sqlite3.Cursor, key: str, default: dict[str, Any]) -> dict[str, Any]:
    cur.execute("SELECT state_value_json FROM body_state WHERE state_key = ? LIMIT 1;", (key,))
    row = cur.fetchone()
    if not row:
        return dict(default)
    payload = parse_payload_json(row[0])
    merged = dict(default)
    merged.update(payload)
    return merged


def save_body_state(cur: sqlite3.Cursor, key: str, value: dict[str, Any], now_iso: str) -> None:
    cur.execute(
        """
        INSERT INTO body_state (state_key, state_value_json, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(state_key) DO UPDATE SET
            state_value_json = excluded.state_value_json,
            updated_at = excluded.updated_at;
        """,
        (key, json.dumps(value, ensure_ascii=True), now_iso),
    )


def default_budget_state(now: datetime) -> dict[str, Any]:
    day = now.date().isoformat()
    hour_start = now.replace(minute=0, second=0, microsecond=0)
    return {
        "limits": dict(DEFAULT_LIMITS),
        "executionHourStart": to_iso(hour_start),
        "executionsThisHour": 0,
        "planWriteDate": day,
        "planWritesToday": 0,
        "experimentDate": day,
        "experimentCountToday": 0,
        "experimentMinutesToday": 0.0,
        "adoptionDate": day,
        "adoptionAttemptsToday": 0,
        "watcherAddDate": day,
        "watcherAddsToday": 0,
    }


def normalize_budget_state(raw: dict[str, Any], now: datetime, constitution: dict[str, Any]) -> dict[str, Any]:
    base = default_budget_state(now)
    out = dict(base)
    out.update(raw or {})
    limits = dict(DEFAULT_LIMITS)
    limits.update(raw.get("limits", {}) if isinstance(raw, dict) else {})
    limits["maxExecutionsPerHour"] = int(constitution.get("maxTicksPerHour", MAX_TICKS_PER_HOUR))
    limits["maxPlanWritesPerDay"] = int(constitution.get("maxPlanWritesPerDay", MAX_PLAN_WRITES_PER_DAY))
    limits["maxWatcherAddsPerDay"] = int(constitution.get("maxWatcherAddsPerDay", MAX_WATCHER_ADDS_PER_DAY))
    out["limits"] = limits

    hour_start = parse_iso(str(out.get("executionHourStart") or ""))
    current_hour = now.replace(minute=0, second=0, microsecond=0)
    if not hour_start or hour_start < current_hour:
        out["executionHourStart"] = to_iso(current_hour)
        out["executionsThisHour"] = 0

    day = now.date().isoformat()
    if str(out.get("planWriteDate") or "") != day:
        out["planWriteDate"] = day
        out["planWritesToday"] = 0
    if str(out.get("experimentDate") or "") != day:
        out["experimentDate"] = day
        out["experimentCountToday"] = 0
        out["experimentMinutesToday"] = 0.0
    if str(out.get("adoptionDate") or "") != day:
        out["adoptionDate"] = day
        out["adoptionAttemptsToday"] = 0
    if str(out.get("watcherAddDate") or "") != day:
        out["watcherAddDate"] = day
        out["watcherAddsToday"] = 0

    out["executionsThisHour"] = max(0, safe_int(out.get("executionsThisHour"), 0))
    out["planWritesToday"] = max(0, safe_int(out.get("planWritesToday"), 0))
    out["experimentCountToday"] = max(0, safe_int(out.get("experimentCountToday"), 0))
    out["experimentMinutesToday"] = max(0.0, safe_float(out.get("experimentMinutesToday"), 0.0))
    out["adoptionAttemptsToday"] = max(0, safe_int(out.get("adoptionAttemptsToday"), 0))
    out["watcherAddsToday"] = max(0, safe_int(out.get("watcherAddsToday"), 0))
    return out


def default_quiescence_state() -> dict[str, Any]:
    return {
        "mode": "active",
        "greenStreak": 0,
        "lastStrongSignals": [],
        "lastUpdatedAt": "",
    }


def normalize_quiescence_state(raw: dict[str, Any]) -> dict[str, Any]:
    out = default_quiescence_state()
    out.update(raw or {})
    out["greenStreak"] = max(0, safe_int(out.get("greenStreak"), 0))
    out["lastStrongSignals"] = dedupe_strings(list(out.get("lastStrongSignals") or []))
    mode = str(out.get("mode") or "active").strip().lower()
    out["mode"] = mode if mode in {"active", "quiescent"} else "active"
    return out


def default_soak_state() -> dict[str, Any]:
    return {
        "windowId": "",
        "running": False,
        "startedAt": "",
        "expectedEndAt": "",
        "digestRequired": False,
        "digestCompletedAt": "",
        "lastKnownSoakState": "unknown",
        "lastStatusUpdatedAt": "",
        "baselineSnapshot": {},
    }


def normalize_soak_state(raw: dict[str, Any]) -> dict[str, Any]:
    out = default_soak_state()
    out.update(raw or {})
    out["running"] = bool(out.get("running"))
    out["digestRequired"] = bool(out.get("digestRequired"))
    if not isinstance(out.get("baselineSnapshot"), dict):
        out["baselineSnapshot"] = {}
    return out


def ensure_plan_exists(cur: sqlite3.Cursor, definition: dict[str, Any], now_iso: str) -> bool:
    plan_id = str(definition["plan_id"])
    kind = str(definition["kind"])
    recurrence = str(definition["recurrence"])
    priority = safe_int(definition["priority"], 0)
    payload_json = json.dumps(definition.get("payload") or {}, ensure_ascii=True)
    status = str(definition.get("status") or "active")

    cur.execute(f"{PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (plan_id,))
    row = cur.fetchone()
    if not row:
        cur.execute(
            """
            INSERT INTO future_plans (
                plan_id, due_at, recurrence, kind, priority, payload_json, status,
                cooldown_until, last_run_at, last_status, run_count, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, 0, ?, ?);
            """,
            (plan_id, now_iso, recurrence, kind, priority, payload_json, status, now_iso, now_iso),
        )
        return True

    changed = False
    row_payload_json = str(row["payload_json"] or "{}")
    if str(row["kind"]) != kind:
        changed = True
    if str(row["recurrence"]) != recurrence:
        changed = True
    if safe_int(row["priority"], 0) != priority:
        changed = True
    if row_payload_json != payload_json:
        changed = True
    if str(row["status"] or "") != status and plan_id == "post_soak_digest":
        changed = True
    if not changed:
        return False

    cur.execute(
        """
        UPDATE future_plans
        SET kind = ?, recurrence = ?, priority = ?, payload_json = ?,
            status = CASE WHEN plan_id = 'post_soak_digest' THEN ? ELSE status END,
            updated_at = ?
        WHERE plan_id = ?;
        """,
        (kind, recurrence, priority, payload_json, status, now_iso, plan_id),
    )
    return True


def schedule_plan(
    cur: sqlite3.Cursor,
    plan_id: str,
    *,
    due_at: str,
    now_iso: str,
    status: str = "active",
    recurrence: str | None = None,
    priority: int | None = None,
    payload_patch: dict[str, Any] | None = None,
) -> bool:
    cur.execute(f"{PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (plan_id,))
    row = cur.fetchone()
    if not row:
        return False

    payload = parse_payload_json(row["payload_json"])
    if payload_patch:
        payload.update(payload_patch)
    payload_json = json.dumps(payload, ensure_ascii=True)

    next_recurrence = recurrence if recurrence is not None else str(row["recurrence"])
    next_priority = safe_int(priority, safe_int(row["priority"], 0)) if priority is not None else safe_int(row["priority"], 0)

    cur.execute(
        """
        UPDATE future_plans
        SET due_at = ?, status = ?, recurrence = ?, priority = ?, payload_json = ?, cooldown_until = NULL, updated_at = ?
        WHERE plan_id = ?;
        """,
        (due_at, status, next_recurrence, next_priority, payload_json, now_iso, plan_id),
    )
    return True


def ensure_default_plans(cur: sqlite3.Cursor, now_iso: str) -> int:
    writes = 0
    for definition in DEFAULT_PLAN_DEFS:
        if ensure_plan_exists(cur, definition, now_iso):
            writes += 1

    for legacy_id in (
        "watch_soak_status",
        "check_fallback_rate",
        "check_integrity_wal",
        "distill_run_summary",
        "run_matrix_snapshot",
    ):
        cur.execute(
            "UPDATE future_plans SET status = 'completed', updated_at = ? WHERE plan_id = ? AND status = 'active';",
            (now_iso, legacy_id),
        )
        if safe_int(cur.rowcount, 0) > 0:
            writes += 1
    return writes


def sync_soak_state(
    soak_state: dict[str, Any],
    soak_snapshot: dict[str, Any],
    now_iso: str,
) -> tuple[dict[str, Any], list[str]]:
    state = normalize_soak_state(soak_state)
    signals: list[str] = []

    current = str(soak_snapshot.get("state") or "unknown")
    currently_running = current == "running"
    was_running = bool(state.get("running"))

    if was_running and not currently_running:
        state["running"] = False
        state["digestRequired"] = True
        if current != "completed":
            signals.append("soak_process_died")

    if currently_running:
        state["running"] = True

    state["lastKnownSoakState"] = current
    state["lastStatusUpdatedAt"] = now_iso
    return state, signals


def get_latest_start_time(plan: dict[str, Any]) -> datetime | None:
    payload = dict(plan.get("payload") or {})
    latest_start = parse_iso(str(payload.get("latestStartAt") or ""))
    if latest_start:
        return latest_start
    due_at = parse_iso(str(plan.get("due_at") or ""))
    if not due_at:
        return None
    latest_minutes = max(1, safe_int(payload.get("latestStartMinutes"), 360))
    return due_at + timedelta(minutes=latest_minutes)


def pick_plan(cur: sqlite3.Cursor, now_iso: str, digest_required: bool, forced_plan_id: str) -> dict[str, Any] | None:
    if forced_plan_id:
        cur.execute(f"{PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (forced_plan_id,))
        return row_to_plan(cur.fetchone())

    if digest_required:
        cur.execute(f"{PLAN_SELECT} WHERE plan_id = 'post_soak_digest' LIMIT 1;")
        return row_to_plan(cur.fetchone())

    now_dt = parse_iso(now_iso) or now_utc()
    cur.execute(
        f"{PLAN_SELECT} WHERE status = 'active' AND due_at <= ? AND kind = 'soak_window' ORDER BY due_at ASC LIMIT 20;",
        (now_iso,),
    )
    soak_candidates = [row_to_plan(row) for row in cur.fetchall()]
    soak_candidates = [plan for plan in soak_candidates if plan is not None]
    for plan in soak_candidates:
        latest_start = get_latest_start_time(plan)
        if latest_start and now_dt >= latest_start:
            return plan

    cur.execute(
        f"{PLAN_SELECT} "
        "WHERE status = 'active' "
        "AND due_at <= ? "
        "AND (cooldown_until IS NULL OR cooldown_until = '' OR cooldown_until <= ?) "
        "ORDER BY priority DESC, due_at ASC LIMIT 1;",
        (now_iso, now_iso),
    )
    return row_to_plan(cur.fetchone())


def next_due_time(cur: sqlite3.Cursor) -> str:
    cur.execute(
        """
        SELECT due_at FROM future_plans
        WHERE status = 'active'
        ORDER BY due_at ASC
        LIMIT 1;
        """,
    )
    row = cur.fetchone()
    return str(row[0]) if row and row[0] else ""


def ensure_alive_plan(cur: sqlite3.Cursor, now_iso: str) -> bool:
    cur.execute("SELECT COUNT(*) FROM future_plans WHERE status = 'active';")
    active = safe_int((cur.fetchone() or [0])[0], 0)
    if active > 0:
        return False
    due = to_iso((parse_iso(now_iso) or now_utc()) + timedelta(minutes=60))
    return schedule_plan(cur, "heartbeat_check", due_at=due, now_iso=now_iso, status="active")


def budget_gate(
    budget: dict[str, Any],
    plan: dict[str, Any],
    now: datetime,
) -> tuple[bool, str, str]:
    limits = dict(DEFAULT_LIMITS)
    limits.update(budget.get("limits", {}))
    kind = str(plan.get("kind") or "")
    payload = dict(plan.get("payload") or {})

    if kind in EMERGENCY_PLAN_KINDS:
        return True, "", ""

    max_exec = max(1, safe_int(limits.get("maxExecutionsPerHour"), DEFAULT_LIMITS["maxExecutionsPerHour"]))
    if safe_int(budget.get("executionsThisHour"), 0) >= max_exec:
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        return False, "execution_budget_exceeded", to_iso(next_hour)

    if kind in EXPERIMENT_PLAN_KINDS:
        max_exp = max(1, safe_int(limits.get("maxExperimentsPerDay"), DEFAULT_LIMITS["maxExperimentsPerDay"]))
        max_min = max(1, safe_int(limits.get("maxExperimentMinutesPerDay"), DEFAULT_LIMITS["maxExperimentMinutesPerDay"]))
        est_minutes = max(1, safe_int(payload.get("estimatedMinutes"), 10))
        if safe_int(budget.get("experimentCountToday"), 0) >= max_exp:
            next_day = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
            return False, "experiment_count_budget_exceeded", to_iso(next_day)
        if safe_float(budget.get("experimentMinutesToday"), 0.0) + float(est_minutes) > float(max_min):
            next_day = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
            return False, "experiment_minutes_budget_exceeded", to_iso(next_day)

    if kind in MUTATION_PLAN_KINDS:
        max_adopt = max(
            1, safe_int(limits.get("maxAdoptionAttemptsPerDay"), DEFAULT_LIMITS["maxAdoptionAttemptsPerDay"])
        )
        if safe_int(budget.get("adoptionAttemptsToday"), 0) >= max_adopt:
            next_day = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
            return False, "adoption_budget_exceeded", to_iso(next_day)

    return True, "", ""


def apply_execution_budget(budget: dict[str, Any], plan: dict[str, Any]) -> None:
    kind = str(plan.get("kind") or "")
    payload = dict(plan.get("payload") or {})
    budget["executionsThisHour"] = safe_int(budget.get("executionsThisHour"), 0) + 1

    if kind in EXPERIMENT_PLAN_KINDS:
        budget["experimentCountToday"] = safe_int(budget.get("experimentCountToday"), 0) + 1
        budget["experimentMinutesToday"] = safe_float(budget.get("experimentMinutesToday"), 0.0) + float(
            max(1, safe_int(payload.get("estimatedMinutes"), 10))
        )

    if kind in MUTATION_PLAN_KINDS:
        budget["adoptionAttemptsToday"] = safe_int(budget.get("adoptionAttemptsToday"), 0) + 1


def apply_plan_write_budget(budget: dict[str, Any], writes: int) -> None:
    if writes <= 0:
        return
    budget["planWritesToday"] = safe_int(budget.get("planWritesToday"), 0) + int(writes)


def apply_watcher_add_budget(budget: dict[str, Any], adds: int) -> None:
    if adds <= 0:
        return
    budget["watcherAddsToday"] = safe_int(budget.get("watcherAddsToday"), 0) + int(adds)


def plan_write_budget_remaining(budget: dict[str, Any], *, consumed: int = 0) -> int:
    limits = dict(DEFAULT_LIMITS)
    limits.update(budget.get("limits", {}))
    limit = max(1, safe_int(limits.get("maxPlanWritesPerDay"), DEFAULT_LIMITS["maxPlanWritesPerDay"]))
    used = max(0, safe_int(budget.get("planWritesToday"), 0)) + max(0, int(consumed))
    return max(0, limit - used)


def watcher_add_budget_remaining(budget: dict[str, Any]) -> int:
    limits = dict(DEFAULT_LIMITS)
    limits.update(budget.get("limits", {}))
    limit = max(0, safe_int(limits.get("maxWatcherAddsPerDay"), DEFAULT_LIMITS["maxWatcherAddsPerDay"]))
    used = max(0, safe_int(budget.get("watcherAddsToday"), 0))
    return max(0, limit - used)


def is_watcher_add_update(item: dict[str, Any]) -> bool:
    if bool(item.get("watcher_add")) or bool(item.get("watcherAdd")):
        return True

    op = str(item.get("op") or item.get("operation") or item.get("kind") or item.get("action") or "").strip().lower()
    if op in {"watcher_add", "add_watcher", "watcher_addition"}:
        return True

    for key in ("watcher_id", "watcherId", "watcher_path", "watcherPath", "watcher", "watcherPattern"):
        if key in item and str(item.get(key) or "").strip():
            return True
    return False


def plan_result(
    *,
    status: str,
    summary: str,
    result: dict[str, Any],
    evidence: list[dict[str, str]] | None = None,
    strong_signals: list[str] | None = None,
    state_updates: dict[str, Any] | None = None,
    plan_updates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "status": str(status).upper(),
        "summary": summary,
        "result": dict(result or {}),
        "evidence": list(evidence or []),
        "strongSignals": dedupe_strings(list(strong_signals or [])),
        "stateUpdates": dict(state_updates or {}),
        "planUpdates": list(plan_updates or []),
    }


def plan_heartbeat_check(
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    transition_signals: list[str],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    runtime_snapshot, runtime_evidence = collect_runtime_snapshot(
        workspace,
        guard_min_overlap=safe_float(constitution.get("minGuardOverlap"), MIN_GUARD_OVERLAP),
        guard_max_drift=safe_float(constitution.get("maxGuardDrift"), MAX_GUARD_DRIFT),
        guard_max_missing_critical=safe_int(constitution.get("maxGuardMissingCritical"), MAX_GUARD_MISSING_CRITICAL),
    )
    soak_snapshot, soak_evidence = collect_soak_snapshot(workspace)
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    signals = build_strong_signals(runtime_snapshot, soak_snapshot, integrity_snapshot, transition_signals)

    critical = {
        "process_timeout",
        "process_nonzero_exit",
        "integrity_check_failed",
        "soak_process_died",
    }
    if any(sig in critical for sig in signals):
        status = "FAIL"
    elif signals:
        status = "WARN"
    else:
        status = "PASS"

    result = {
        "runtime": runtime_snapshot,
        "soak": soak_snapshot,
        "integrity": integrity_snapshot,
        "strongSignals": signals,
    }
    summary = f"heartbeat signals={len(signals)}"
    evidence = runtime_evidence + soak_evidence + integrity_evidence
    return plan_result(status=status, summary=summary, result=result, evidence=evidence, strong_signals=signals)


def plan_integrity_check(db_path: pathlib.Path) -> dict[str, Any]:
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    if integrity_snapshot.get("ok"):
        status = "PASS"
        signals: list[str] = []
    else:
        status = "FAIL"
        signals = ["integrity_check_failed"]
    summary = (
        f"integrity={integrity_snapshot.get('integrityCheck')}, "
        f"quick={integrity_snapshot.get('quickCheck')}, journal={integrity_snapshot.get('journalMode')}"
    )
    return plan_result(
        status=status,
        summary=summary,
        result=integrity_snapshot,
        evidence=integrity_evidence,
        strong_signals=signals,
    )


def plan_gate_snapshot(
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    transition_signals: list[str],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    runtime_snapshot, runtime_evidence = collect_runtime_snapshot(
        workspace,
        guard_min_overlap=safe_float(constitution.get("minGuardOverlap"), MIN_GUARD_OVERLAP),
        guard_max_drift=safe_float(constitution.get("maxGuardDrift"), MAX_GUARD_DRIFT),
        guard_max_missing_critical=safe_int(constitution.get("maxGuardMissingCritical"), MAX_GUARD_MISSING_CRITICAL),
    )
    soak_snapshot, soak_evidence = collect_soak_snapshot(workspace)
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    signals = build_strong_signals(runtime_snapshot, soak_snapshot, integrity_snapshot, transition_signals)

    fallback_rate = safe_float(runtime_snapshot.get("fallbackRate"), 0.0)
    mismatch_rate = safe_float(runtime_snapshot.get("mismatchRate"), 0.0)
    latency_p95 = safe_float(soak_snapshot.get("durationP95Ms"), 0.0)

    if any(sig in {"process_timeout", "process_nonzero_exit", "integrity_check_failed", "soak_process_died"} for sig in signals):
        status = "FAIL"
    elif fallback_rate > 0.05 or mismatch_rate > 0.05:
        status = "WARN"
    else:
        status = "PASS"

    result = {
        "fallbackRate": round(fallback_rate, 4),
        "mismatchRate": round(mismatch_rate, 4),
        "latencyP95Ms": round(latency_p95, 3),
        "runtime": runtime_snapshot,
        "soak": soak_snapshot,
        "integrity": integrity_snapshot,
        "strongSignals": signals,
    }
    summary = (
        f"fallbackRate={fallback_rate:.4f}, mismatchRate={mismatch_rate:.4f}, "
        f"latencyP95Ms={latency_p95:.1f}"
    )
    evidence = runtime_evidence + soak_evidence + integrity_evidence
    return plan_result(status=status, summary=summary, result=result, evidence=evidence, strong_signals=signals)


def run_soak_window_command(workspace: pathlib.Path, payload: dict[str, Any]) -> tuple[bool, dict[str, Any], str]:
    script = workspace / "brain" / "tools" / "start_sqlite_soak.ps1"
    if not script.exists():
        return False, {}, f"missing script: {script}"

    duration = max(0.5, safe_float(payload.get("durationHours"), 4.0))
    cadence = max(30, safe_int(payload.get("cadenceSeconds"), 120))
    timeout_seconds = max(10, safe_int(payload.get("processTimeoutSeconds"), 45))
    profile = str(payload.get("profile") or "fastlane")
    openclaw_cmd = str(payload.get("openclawCmd") or "openclaw.cmd")

    cmd = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        "-DurationHours",
        str(duration),
        "-CadenceSeconds",
        str(cadence),
        "-ProcessTimeoutSeconds",
        str(timeout_seconds),
        "-Workspace",
        str(workspace),
        "-OpenclawCmd",
        openclaw_cmd,
        "-Profile",
        profile,
    ]
    launcher_timeout = max(30, safe_int(payload.get("launcherTimeoutSeconds"), 120))

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=launcher_timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stderr_tail = str(exc.stderr or "").strip()[-500:]
        stdout_tail = str(exc.stdout or "").strip()[-500:]
        detail = f"soak launcher timed out after {launcher_timeout}s"
        if stderr_tail:
            detail += f"; stderr={stderr_tail}"
        elif stdout_tail:
            detail += f"; stdout={stdout_tail}"
        return False, {}, detail
    except Exception as exc:
        return False, {}, f"soak launcher exception: {exc}"

    output_payload: dict[str, Any] = {}
    for raw in (proc.stdout or "").splitlines():
        line = raw.strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            output_payload = obj

    detail = (proc.stderr or "").strip()
    if not detail:
        detail = (proc.stdout or "").strip()[-500:]

    ok = bool(proc.returncode == 0 and output_payload)
    return ok, output_payload, detail


def plan_soak_window(
    workspace: pathlib.Path,
    plan: dict[str, Any],
    soak_state: dict[str, Any],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    soak_snapshot, soak_evidence = collect_soak_snapshot(workspace)
    current_state = str(soak_snapshot.get("state") or "unknown")
    if current_state == "running":
        return plan_result(
            status="PASS",
            summary="soak already running",
            result={"soak": soak_snapshot, "action": "observe"},
            evidence=soak_evidence,
        )

    payload = dict(plan.get("payload") or {})
    if not bool(constitution.get("verifierEnabled", True)):
        return plan_result(
            status="FAIL",
            summary="constitution denied soak start: verifier disabled",
            result={"reason": "verifier disabled"},
            strong_signals=["constitution_verifier_disabled"],
        )

    runtime_snapshot, _ = collect_runtime_snapshot(
        workspace,
        guard_min_overlap=safe_float(constitution.get("minGuardOverlap"), MIN_GUARD_OVERLAP),
        guard_max_drift=safe_float(constitution.get("maxGuardDrift"), MAX_GUARD_DRIFT),
        guard_max_missing_critical=safe_int(constitution.get("maxGuardMissingCritical"), MAX_GUARD_MISSING_CRITICAL),
    )

    ok, start_payload, detail = run_soak_window_command(workspace, payload)
    if not ok:
        return plan_result(
            status="FAIL",
            summary="failed to start soak window",
            result={"error": detail, "soak": soak_snapshot},
            evidence=soak_evidence,
            strong_signals=["soak_process_died"],
        )

    duration = max(0.5, safe_float(payload.get("durationHours"), 4.0))
    started_at = now_utc()
    updates = normalize_soak_state(soak_state)
    updates["windowId"] = str(uuid.uuid4())
    updates["running"] = True
    updates["startedAt"] = to_iso(started_at)
    updates["expectedEndAt"] = to_iso(started_at + timedelta(hours=duration))
    updates["digestRequired"] = False
    updates["baselineSnapshot"] = {
        "runtime": runtime_snapshot,
        "soakLatencyP95Ms": soak_snapshot.get("durationP95Ms"),
    }

    return plan_result(
        status="PASS",
        summary="soak window started",
        result={"start": start_payload, "durationHours": duration},
        evidence=soak_evidence,
        state_updates={"soak_state": updates},
    )


def plan_post_soak_digest(
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    soak_state: dict[str, Any],
    transition_signals: list[str],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    soak_snapshot, soak_evidence = collect_soak_snapshot(workspace)
    runtime_snapshot, runtime_evidence = collect_runtime_snapshot(
        workspace,
        guard_min_overlap=safe_float(constitution.get("minGuardOverlap"), MIN_GUARD_OVERLAP),
        guard_max_drift=safe_float(constitution.get("maxGuardDrift"), MAX_GUARD_DRIFT),
        guard_max_missing_critical=safe_int(constitution.get("maxGuardMissingCritical"), MAX_GUARD_MISSING_CRITICAL),
    )
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    signals = build_strong_signals(runtime_snapshot, soak_snapshot, integrity_snapshot, transition_signals)

    state = normalize_soak_state(soak_state)
    baseline_raw = state.get("baselineSnapshot")
    baseline = baseline_raw if isinstance(baseline_raw, dict) else {}
    baseline_runtime_raw = baseline.get("runtime")
    baseline_runtime = baseline_runtime_raw if isinstance(baseline_runtime_raw, dict) else {}
    baseline_soak_latency = safe_float(baseline.get("soakLatencyP95Ms"), 0.0)

    fallback_delta = safe_float(runtime_snapshot.get("fallbackRate"), 0.0) - safe_float(
        baseline_runtime.get("fallbackRate"), 0.0
    )
    mismatch_delta = safe_float(runtime_snapshot.get("mismatchRate"), 0.0) - safe_float(
        baseline_runtime.get("mismatchRate"), 0.0
    )
    latency_delta = safe_float(soak_snapshot.get("durationP95Ms"), 0.0) - baseline_soak_latency

    anomalies = list(signals)
    if str(soak_snapshot.get("state") or "") not in {"completed", "running", "unknown"}:
        anomalies.append("soak_state_abnormal")
    anomalies = dedupe_strings(anomalies)

    now_iso = to_iso(now_utc())
    plan_updates: list[dict[str, Any]] = []
    if anomalies:
        plan_updates.append(
            {
                "plan_id": "heartbeat_check",
                "due_at": now_iso,
                "status": "active",
                "recurrence": "every_30m",
            }
        )
        plan_updates.append(
            {
                "plan_id": "gate_snapshot",
                "due_at": now_iso,
                "status": "active",
                "recurrence": "every_30m",
            }
        )
        mode = "active"
        status = "WARN"
    else:
        plan_updates.append(
            {
                "plan_id": "heartbeat_check",
                "due_at": to_iso((parse_iso(now_iso) or now_utc()) + timedelta(minutes=120)),
                "status": "active",
                "recurrence": "every_4h",
            }
        )
        plan_updates.append(
            {
                "plan_id": "gate_snapshot",
                "due_at": to_iso((parse_iso(now_iso) or now_utc()) + timedelta(minutes=240)),
                "status": "active",
                "recurrence": "every_4h",
            }
        )
        mode = "quiescent"
        status = "PASS"

    state["running"] = False
    state["digestRequired"] = False
    state["digestCompletedAt"] = now_iso

    result = {
        "kpiDeltas": {
            "fallbackRateDelta": round(fallback_delta, 4),
            "mismatchRateDelta": round(mismatch_delta, 4),
            "latencyP95MsDelta": round(latency_delta, 3),
        },
        "anomalies": anomalies,
        "runtime": runtime_snapshot,
        "soak": soak_snapshot,
        "integrity": integrity_snapshot,
        "updatedSchedule": plan_updates,
        "quiescenceMode": mode,
    }
    summary = f"post-soak digest anomalies={len(anomalies)}"
    evidence = runtime_evidence + soak_evidence + integrity_evidence
    return plan_result(
        status=status,
        summary=summary,
        result=result,
        evidence=evidence,
        strong_signals=anomalies,
        state_updates={"soak_state": state, "quiescence_mode": mode},
        plan_updates=plan_updates,
    )


def plan_curiosity_experiment(plan: dict[str, Any]) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    sandbox = str(payload.get("sandbox") or "read_only")
    estimated_minutes = max(1, safe_int(payload.get("estimatedMinutes"), 10))
    result = {
        "mode": "explore",
        "sandbox": sandbox,
        "estimatedMinutes": estimated_minutes,
        "note": "explore scheduling is allowed without proof when budgeted and sandboxed",
    }
    return plan_result(status="PASS", summary="curiosity experiment queued", result=result)


def plan_adopt_mutation(plan: dict[str, Any], constitution: dict[str, Any]) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    evidence_refs = dedupe_strings([str(item or "").strip() for item in list(payload.get("evidenceRefs") or [])])
    evidence_ids = normalize_evidence_ids(payload)
    rollback_handle = str(payload.get("rollbackHandle") or "").strip()
    evidence_kind = str(payload.get("evidenceKind") or "").strip().lower()
    mutation_patch_raw = payload.get("mutationPatch")
    mutation_patch = dict(mutation_patch_raw) if isinstance(mutation_patch_raw, dict) else {}
    flat_patch = flatten_mutation_patch(mutation_patch)

    adoption_mode = str(payload.get("adoptionMode") or ROLLBACK_FIRST_MODE).strip().lower() or ROLLBACK_FIRST_MODE
    rollback_first_mode = str(constitution.get("rollbackFirstMode") or ROLLBACK_FIRST_MODE).strip().lower() or ROLLBACK_FIRST_MODE

    if not evidence_refs:
        return plan_result(
            status="FAIL",
            summary="mutation denied: no evidence refs",
            result={"reason": "no evidence -> no mutation"},
            strong_signals=["mutation_without_evidence"],
        )

    if not rollback_handle:
        return plan_result(
            status="FAIL",
            summary="mutation denied: missing rollback handle",
            result={"reason": "rollback handle required"},
            strong_signals=["mutation_without_rollback"],
        )

    evidence_required_reasons = mutation_evidence_requirements(flat_patch, adoption_mode)
    if evidence_required_reasons and not evidence_ids:
        return plan_result(
            status="FAIL",
            summary="mutation denied: evidence IDs required",
            result={
                "reason": "evidence IDs required for sensitive mutation classes",
                "requiredReasons": evidence_required_reasons,
            },
            strong_signals=["mutation_without_evidence_ids"],
        )

    if adoption_mode != rollback_first_mode:
        return plan_result(
            status="FAIL",
            summary="mutation denied: rollback-first mode is immutable",
            result={
                "reason": "rollback-first immutable",
                "requestedAdoptionMode": adoption_mode,
                "requiredAdoptionMode": rollback_first_mode,
            },
            strong_signals=["rollback_first_immutable", "mutation_non_shadow_blocked"],
        )

    self_degrade = mutation_self_degrade_reasons(flat_patch)
    if self_degrade:
        return plan_result(
            status="FAIL",
            summary="mutation denied: self-degradation blocked",
            result={"reason": "body-side self-degradation blocked", "degradationReasons": self_degrade},
            strong_signals=["mutation_self_degradation_blocked"],
        )

    touched = sorted(set(mutation_patch.keys()).intersection(MUTATION_PROTECTED_FIELDS))
    if touched:
        return plan_result(
            status="FAIL",
            summary="mutation denied: constitution-protected fields",
            result={"reason": "constitution protected fields", "fields": touched},
            strong_signals=["constitution_mutation_protected_field"],
        )

    mutation_class = mutation_class_from_reasons(evidence_required_reasons)
    is_risky = mutation_class != "non_risky_scheduler_tuning"
    queue_status = "pending_manual" if is_risky else "approved_safe"

    mutation_request = {
        "mutationId": str(payload.get("mutationId") or uuid.uuid4()),
        "queueStatus": queue_status,
        "riskLevel": "risky" if is_risky else "safe",
        "mutationClass": mutation_class,
        "evidenceIds": evidence_ids,
        "evidenceRefs": evidence_refs,
        "requiredEvidenceReasons": evidence_required_reasons,
        "rollbackHandle": rollback_handle,
        "patchSummary": sorted(flat_patch.keys()),
        "note": "controlled mutation queue enforces no direct risky promotions",
    }

    result = {
        "mode": "adopt",
        "adoptionMode": adoption_mode,
        "rollbackFirstMode": rollback_first_mode,
        "evidenceRefs": evidence_refs,
        "evidenceIds": evidence_ids,
        "evidenceKind": evidence_kind,
        "requiredEvidenceReasons": evidence_required_reasons,
        "rollbackHandle": rollback_handle,
        "mutationRequest": mutation_request,
        "mutationQueueStatus": queue_status,
        "note": "improvement evidence and failure evidence are both valid; controlled mutations are queue-mediated",
    }
    if is_risky:
        return plan_result(status="WARN", summary="mutation queued for manual review", result=result)
    return plan_result(status="PASS", summary="controlled mutation queued", result=result)


def execute_plan(
    plan: dict[str, Any],
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    soak_state: dict[str, Any],
    transition_signals: list[str],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    if not bool(constitution.get("verifierEnabled", True)):
        return plan_result(
            status="FAIL",
            summary="constitution denied tool execution: verifier disabled",
            result={"reason": "verifier disabled"},
            strong_signals=["constitution_verifier_disabled"],
        )

    raw_kind = str(plan.get("kind") or "")
    kind = LEGACY_KIND_ALIASES.get(raw_kind, raw_kind)

    if kind == "heartbeat_check":
        return plan_heartbeat_check(workspace, db_path, transition_signals, constitution)
    if kind == "integrity_check":
        return plan_integrity_check(db_path)
    if kind == "gate_snapshot":
        return plan_gate_snapshot(workspace, db_path, transition_signals, constitution)
    if kind == "soak_window":
        return plan_soak_window(workspace, plan, soak_state, constitution)
    if kind == "post_soak_digest":
        return plan_post_soak_digest(workspace, db_path, soak_state, transition_signals, constitution)
    if kind == "curiosity_experiment":
        return plan_curiosity_experiment(plan)
    if kind == "adopt_mutation":
        return plan_adopt_mutation(plan, constitution)

    return plan_result(status="FAIL", summary=f"unsupported plan kind: {raw_kind}", result={})


def evidence_signature(result_payload: dict[str, Any], evidence_rows: list[dict[str, Any]]) -> str:
    hashes = [str(row.get("ref_hash") or "") for row in evidence_rows if str(row.get("ref_hash") or "")]
    signature_input = {
        "result": result_payload,
        "evidenceHashes": sorted(hashes),
    }
    raw = json.dumps(signature_input, ensure_ascii=True, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8", errors="replace")).hexdigest()


def update_novelty_state(
    novelty_state: dict[str, Any],
    plan_id: str,
    signature: str,
    has_strong_signals: bool,
) -> tuple[dict[str, Any], int]:
    state = dict(novelty_state or {})
    per_plan = dict(state.get("perPlan") or {})
    entry = dict(per_plan.get(plan_id) or {})

    previous = str(entry.get("lastSignature") or "")
    repeat_count = safe_int(entry.get("repeatNoNovel"), 0)
    if signature and signature == previous and not has_strong_signals:
        repeat_count += 1
    else:
        repeat_count = 0

    entry["lastSignature"] = signature
    entry["repeatNoNovel"] = repeat_count
    per_plan[plan_id] = entry
    state["perPlan"] = per_plan

    multiplier = 1
    if repeat_count >= 2 and not has_strong_signals:
        multiplier = min(16, 2 ** (repeat_count - 1))
    return state, multiplier


def merge_evidence_rows(
    evidence: list[dict[str, str]],
    run_id: str,
    finished_iso: str,
    plan_id: str,
    kind: str,
    session_key: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in evidence:
        ref_path = pathlib.Path(str(item.get("path") or ""))
        ref_hash = ""
        if ref_path.exists() and ref_path.is_file():
            try:
                ref_hash = file_hash(ref_path)
            except Exception:
                ref_hash = ""
        rows.append(
            {
                "ref_id": str(uuid.uuid4()),
                "run_id": run_id,
                "ref_type": str(item.get("type") or "file"),
                "ref_path": str(ref_path),
                "ref_hash": ref_hash,
                "observed_at": finished_iso,
                "metadata_json": json.dumps(
                    {
                        "planId": plan_id,
                        "kind": kind,
                        "executionContext": BODY_CONTEXT,
                        "sessionKey": session_key,
                    },
                    ensure_ascii=True,
                ),
            }
        )
    return rows


def apply_plan_updates(
    cur: sqlite3.Cursor,
    updates: list[dict[str, Any]],
    now_iso: str,
    *,
    max_writes: int | None = None,
    max_watcher_adds: int | None = None,
) -> tuple[int, int, list[str]]:
    writes = 0
    watcher_adds = 0
    skipped_reasons: list[str] = []
    for item in updates:
        if max_writes is not None and writes >= max(0, int(max_writes)):
            skipped_reasons.append("plan_write_budget_exceeded")
            break

        watcher_add_update = is_watcher_add_update(item)
        if watcher_add_update and max_watcher_adds is not None and watcher_adds >= max(0, int(max_watcher_adds)):
            skipped_reasons.append("watcher_add_budget_exceeded")
            continue

        plan_id = str(item.get("plan_id") or "").strip()
        due_at = str(item.get("due_at") or "").strip()
        if not plan_id or not due_at:
            continue
        if schedule_plan(
            cur,
            plan_id,
            due_at=due_at,
            now_iso=now_iso,
            status=str(item.get("status") or "active"),
            recurrence=str(item.get("recurrence")) if item.get("recurrence") else None,
            priority=safe_int(item.get("priority"), 0) if item.get("priority") is not None else None,
            payload_patch=item.get("payload_patch") if isinstance(item.get("payload_patch"), dict) else None,
        ):
            writes += 1
            if watcher_add_update:
                watcher_adds += 1
    return writes, watcher_adds, dedupe_strings(skipped_reasons)


def calc_quiescence_mode(
    quiescence_state: dict[str, Any],
    run_status: str,
    strong_signals: list[str],
    now_iso: str,
    requested_mode: str,
) -> dict[str, Any]:
    state = normalize_quiescence_state(quiescence_state)

    if requested_mode in {"active", "quiescent"}:
        state["mode"] = requested_mode

    if strong_signals:
        state["mode"] = "active"
        state["greenStreak"] = 0
        state["lastStrongSignals"] = dedupe_strings(strong_signals)
    else:
        if run_status == "PASS":
            state["greenStreak"] = safe_int(state.get("greenStreak"), 0) + 1
        else:
            state["greenStreak"] = 0
        if safe_int(state.get("greenStreak"), 0) >= 3:
            state["mode"] = "quiescent"
    state["lastUpdatedAt"] = now_iso
    return state


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run body scheduler tick(s)")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain FastLane\workspace",
        help="Workspace root containing brain/_state/brain.db",
    )
    parser.add_argument(
        "--db-path",
        default="",
        help="Optional explicit DB path; defaults to <workspace>/brain/_state/brain.db",
    )
    parser.add_argument(
        "--plan-id",
        default="",
        help="Optional explicit plan_id to run, bypassing due selection",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Execute without persisting plan/evidence/body_state updates",
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Run continuously with sleep between ticks",
    )
    parser.add_argument(
        "--sleep-min-seconds",
        type=int,
        default=10,
        help="Minimum sleep between loop ticks",
    )
    parser.add_argument(
        "--sleep-max-seconds",
        type=int,
        default=300,
        help="Maximum sleep between loop ticks",
    )
    parser.add_argument(
        "--idle-sleep-seconds",
        type=int,
        default=120,
        help="Sleep when there is no next due plan",
    )
    return parser.parse_args()


def run_tick_once(
    *,
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    forced_plan_id: str,
    dry_run: bool,
) -> tuple[dict[str, Any], int]:
    if not workspace.exists():
        payload = {"status": "ERROR", "error": f"workspace missing: {workspace}"}
        return payload, 2
    if not db_path.exists():
        payload = {"status": "ERROR", "error": f"db missing: {db_path}"}
        return payload, 2

    started = now_utc()
    started_iso = to_iso(started)
    body_session_key = sanitize_session_key(
        f"{BODY_SESSION_PREFIX}{started.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"
    )

    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        for sql in SQL_STATEMENTS:
            cur.execute(sql)

        raw_constitution_cfg = load_body_state(cur, "body/constitution_config", dict(DEFAULT_CONSTITUTION_CONFIG))
        constitution, clamp_reasons = resolve_constitution(raw_constitution_cfg)
        constitution_state = normalize_constitution_state(load_body_state(cur, "body/constitution_state", dict(DEFAULT_CONSTITUTION_STATE)))
        constitution_state = apply_constitution_telemetry(
            constitution_state,
            effective=constitution,
            clamp_reasons=clamp_reasons,
            at_iso=started_iso,
        )

        plan_writes = ensure_default_plans(cur, started_iso)

        budget_state = normalize_budget_state(
            load_body_state(cur, "body/budgets", default_budget_state(started)),
            started,
            constitution,
        )
        quiescence_state = normalize_quiescence_state(load_body_state(cur, "body/quiescence", default_quiescence_state()))
        soak_state = normalize_soak_state(load_body_state(cur, "body/soak_state", default_soak_state()))
        novelty_state = load_body_state(cur, "body/plan_novelty", {"perPlan": {}})

        soak_snapshot, _ = collect_soak_snapshot(workspace)
        soak_state, transition_signals = sync_soak_state(soak_state, soak_snapshot, started_iso)

        if soak_state.get("digestRequired"):
            if schedule_plan(cur, "post_soak_digest", due_at=started_iso, now_iso=started_iso, status="active", priority=1000):
                plan_writes += 1

        selected = pick_plan(cur, started_iso, bool(soak_state.get("digestRequired")), forced_plan_id.strip())
        if not selected:
            if ensure_alive_plan(cur, started_iso):
                plan_writes += 1
            apply_plan_write_budget(budget_state, plan_writes)
            if not dry_run:
                save_body_state(cur, "body/budgets", budget_state, started_iso)
                save_body_state(cur, "body/quiescence", quiescence_state, started_iso)
                save_body_state(cur, "body/soak_state", soak_state, started_iso)
                save_body_state(cur, "body/plan_novelty", novelty_state, started_iso)
                save_body_state(cur, "body/constitution_state", constitution_state, started_iso)
            next_due = next_due_time(cur)
            payload = {
                "status": "IDLE",
                "workspace": str(workspace),
                "dbPath": str(db_path),
                "at": started_iso,
                "nextDueAt": next_due,
                "message": "no due active plan",
                "executionContext": BODY_CONTEXT,
                "sessionKey": body_session_key,
                "constitution": {
                    "constitutionClampCountThisRun": safe_int(constitution_state.get("constitutionClampCountThisRun"), 0),
                    "clampReasons": list(constitution_state.get("clampReasons") or []),
                },
            }
            return payload, 0

        allowed, budget_reason, budget_cooldown = budget_gate(budget_state, selected, started)
        if not allowed:
            if schedule_plan(
                cur,
                selected["plan_id"],
                due_at=budget_cooldown or started_iso,
                now_iso=started_iso,
                status="active",
            ):
                plan_writes += 1
            apply_plan_write_budget(budget_state, plan_writes)
            if not dry_run:
                save_body_state(cur, "body/budgets", budget_state, started_iso)
                save_body_state(cur, "body/quiescence", quiescence_state, started_iso)
                save_body_state(cur, "body/soak_state", soak_state, started_iso)
                save_body_state(cur, "body/plan_novelty", novelty_state, started_iso)
                save_body_state(cur, "body/constitution_state", constitution_state, started_iso)
            next_due = next_due_time(cur)
            payload = {
                "status": "IDLE",
                "workspace": str(workspace),
                "dbPath": str(db_path),
                "at": started_iso,
                "nextDueAt": next_due,
                "message": f"budget gate: {budget_reason}",
                "executionContext": BODY_CONTEXT,
                "sessionKey": body_session_key,
                "constitution": {
                    "constitutionClampCountThisRun": safe_int(constitution_state.get("constitutionClampCountThisRun"), 0),
                    "clampReasons": list(constitution_state.get("clampReasons") or []),
                },
            }
            return payload, 0

        result = execute_plan(selected, workspace, db_path, soak_state, transition_signals, constitution)
        run_status = str(result.get("status") or "FAIL").upper()
        summary = str(result.get("summary") or "")
        result_payload = dict(result.get("result") or {})
        mutation_request_raw = result_payload.get("mutationRequest")
        mutation_request = sanitize_mutation_request(mutation_request_raw) if isinstance(mutation_request_raw, dict) else None
        if mutation_request:
            result_payload["mutationRequest"] = mutation_request
        result_payload["executionContext"] = BODY_CONTEXT
        result_payload["sessionKey"] = body_session_key
        strong_signals = dedupe_strings(list(result.get("strongSignals") or []))
        plan_updates = list(result.get("planUpdates") or [])
        state_updates = dict(result.get("stateUpdates") or {})

        finished = now_utc()
        finished_iso = to_iso(finished)
        run_id = str(uuid.uuid4())

        evidence_rows = merge_evidence_rows(
            evidence=list(result.get("evidence") or []),
            run_id=run_id,
            finished_iso=finished_iso,
            plan_id=selected["plan_id"],
            kind=selected["kind"],
            session_key=body_session_key,
        )

        signature_payload = dict(result_payload)
        signature_payload.pop("sessionKey", None)
        signature = evidence_signature(signature_payload, evidence_rows)
        novelty_state, backoff_multiplier = update_novelty_state(
            novelty_state,
            selected["plan_id"],
            signature,
            has_strong_signals=bool(strong_signals),
        )

        recurrence = str(selected.get("recurrence") or "once")
        recurrence_mins = recurrence_minutes(recurrence)
        if recurrence_mins is None:
            next_due = ""
            next_status = "completed"
        else:
            next_minutes = recurrence_mins * max(1, backoff_multiplier)
            normalized_kind = LEGACY_KIND_ALIASES.get(str(selected.get("kind") or ""), str(selected.get("kind") or ""))
            if quiescence_state.get("mode") == "quiescent" and normalized_kind == "heartbeat_check":
                heartbeat_payload = dict(selected.get("payload") or {})
                next_minutes = max(next_minutes, max(30, safe_int(heartbeat_payload.get("heartbeatMinutesGreen"), 120)))
            next_due = to_iso(finished + timedelta(minutes=next_minutes))
            next_status = "active"

        requested_mode = str(state_updates.get("quiescence_mode") or "").strip().lower()
        quiescence_state = calc_quiescence_mode(
            quiescence_state,
            run_status=run_status,
            strong_signals=strong_signals,
            now_iso=finished_iso,
            requested_mode=requested_mode,
        )

        if "soak_state" in state_updates and isinstance(state_updates.get("soak_state"), dict):
            soak_state = normalize_soak_state(state_updates.get("soak_state") or {})

        extra_plan_writes = 0
        extra_watcher_adds = 0
        budget_skip_reasons: list[str] = []
        remaining_plan_writes = plan_write_budget_remaining(budget_state, consumed=plan_writes)
        remaining_watcher_adds = watcher_add_budget_remaining(budget_state)

        if strong_signals and LEGACY_KIND_ALIASES.get(selected["kind"], selected["kind"]) != "gate_snapshot":
            if remaining_plan_writes > extra_plan_writes:
                if schedule_plan(cur, "gate_snapshot", due_at=finished_iso, now_iso=finished_iso, status="active", priority=990):
                    extra_plan_writes += 1
            else:
                budget_skip_reasons.append("plan_write_budget_exceeded")

            if remaining_plan_writes > extra_plan_writes:
                if schedule_plan(
                    cur,
                    "heartbeat_check",
                    due_at=to_iso(finished + timedelta(minutes=5)),
                    now_iso=finished_iso,
                    status="active",
                    recurrence="every_30m",
                    priority=995,
                ):
                    extra_plan_writes += 1
            else:
                budget_skip_reasons.append("plan_write_budget_exceeded")

        remaining_for_updates = max(0, remaining_plan_writes - extra_plan_writes)
        remaining_watcher_for_updates = max(0, remaining_watcher_adds - extra_watcher_adds)
        update_writes, update_watcher_adds, update_skips = apply_plan_updates(
            cur,
            plan_updates,
            finished_iso,
            max_writes=remaining_for_updates,
            max_watcher_adds=remaining_watcher_for_updates,
        )
        extra_plan_writes += update_writes
        extra_watcher_adds += update_watcher_adds
        budget_skip_reasons.extend(update_skips)

        if ensure_alive_plan(cur, finished_iso):
            extra_plan_writes += 1

        apply_execution_budget(budget_state, selected)
        apply_plan_write_budget(budget_state, plan_writes + extra_plan_writes)
        apply_watcher_add_budget(budget_state, extra_watcher_adds)

        if budget_skip_reasons:
            result_payload["budgetSkips"] = dedupe_strings(budget_skip_reasons)

        if not dry_run:
            cur.execute(
                """
                INSERT INTO plan_runs (
                    run_id, plan_id, started_at, finished_at, status, verifier_status, summary,
                    result_json, evidence_refs_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    run_id,
                    selected["plan_id"],
                    started_iso,
                    finished_iso,
                    run_status,
                    "PASS" if run_status in {"PASS", "WARN", "FAIL"} else "FAIL",
                    summary,
                    json.dumps(result_payload, ensure_ascii=True),
                    json.dumps([row["ref_id"] for row in evidence_rows], ensure_ascii=True),
                    finished_iso,
                ),
            )

            if mutation_request:
                enqueue_mutation_request(
                    cur,
                    request=mutation_request,
                    run_id=run_id,
                    plan_id=selected["plan_id"],
                    now_iso=finished_iso,
                )

            for row in evidence_rows:
                cur.execute(
                    """
                    INSERT INTO evidence_refs (
                        ref_id, run_id, ref_type, ref_path, ref_hash, observed_at, metadata_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        row["ref_id"],
                        row["run_id"],
                        row["ref_type"],
                        row["ref_path"],
                        row["ref_hash"],
                        row["observed_at"],
                        row["metadata_json"],
                    ),
                )

            cur.execute(
                """
                UPDATE future_plans
                SET due_at = COALESCE(?, due_at),
                    status = ?,
                    cooldown_until = NULL,
                    last_run_at = ?,
                    last_status = ?,
                    run_count = COALESCE(run_count, 0) + 1,
                    updated_at = ?
                WHERE plan_id = ?;
                """,
                (
                    next_due if next_due else selected["due_at"],
                    next_status,
                    finished_iso,
                    run_status,
                    finished_iso,
                    selected["plan_id"],
                ),
            )

            save_body_state(cur, "body/budgets", budget_state, finished_iso)
            save_body_state(cur, "body/quiescence", quiescence_state, finished_iso)
            save_body_state(cur, "body/soak_state", soak_state, finished_iso)
            save_body_state(cur, "body/plan_novelty", novelty_state, finished_iso)
            save_body_state(cur, "body/constitution_state", constitution_state, finished_iso)

        next_overall_due = next_due_time(cur)
        payload = {
            "status": "PASS" if run_status in {"PASS", "WARN"} else "FAIL",
            "workspace": str(workspace),
            "dbPath": str(db_path),
            "dryRun": bool(dry_run),
            "executionContext": BODY_CONTEXT,
            "sessionKey": body_session_key,
            "plan": {
                "planId": selected["plan_id"],
                "kind": selected["kind"],
                "dueAt": selected["due_at"],
                "recurrence": selected["recurrence"],
                "nextDueAt": next_due,
                "nextStatus": next_status,
                "backoffMultiplier": backoff_multiplier,
            },
            "run": {
                "runId": run_id,
                "startedAt": started_iso,
                "finishedAt": finished_iso,
                "sessionKey": body_session_key,
                "status": run_status,
                "summary": summary,
                "result": result_payload,
                "strongSignals": strong_signals,
                "evidenceCount": len(evidence_rows),
            },
            "body": {
                "quiescenceMode": quiescence_state.get("mode"),
                "greenStreak": safe_int(quiescence_state.get("greenStreak"), 0),
                "executionsThisHour": safe_int(budget_state.get("executionsThisHour"), 0),
                "planWritesToday": safe_int(budget_state.get("planWritesToday"), 0),
                "watcherAddsToday": safe_int(budget_state.get("watcherAddsToday"), 0),
                "nextOverallDueAt": next_overall_due,
            },
            "constitution": {
                "constitutionClampCountThisRun": safe_int(constitution_state.get("constitutionClampCountThisRun"), 0),
                "clampReasons": list(constitution_state.get("clampReasons") or []),
            },
        }
        code = 0 if payload["status"] == "PASS" else 1
        return payload, code


def decide_sleep_seconds(payload: dict[str, Any], args: argparse.Namespace) -> int:
    minimum = max(1, int(args.sleep_min_seconds))
    maximum = max(minimum, int(args.sleep_max_seconds))
    idle = max(minimum, int(args.idle_sleep_seconds))

    run = dict(payload.get("run") or {})
    plan = dict(payload.get("plan") or {})
    status = str(payload.get("status") or "").upper()
    strong = list(run.get("strongSignals") or [])
    if status == "FAIL" or strong:
        return minimum

    next_due = parse_iso(str(plan.get("nextDueAt") or ""))
    if not next_due:
        body = dict(payload.get("body") or {})
        next_due = parse_iso(str(body.get("nextOverallDueAt") or ""))

    if not next_due:
        return min(maximum, idle)

    delta = int((next_due - now_utc()).total_seconds())
    if delta <= minimum:
        return minimum
    return max(minimum, min(maximum, delta))


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    db_path = pathlib.Path(args.db_path) if args.db_path else (workspace / "brain" / "_state" / "brain.db")

    if not args.loop:
        payload, code = run_tick_once(
            workspace=workspace,
            db_path=db_path,
            forced_plan_id=args.plan_id,
            dry_run=bool(args.dry_run),
        )
        print(json.dumps(payload, ensure_ascii=True))
        return code

    lock_path, token, lock_error = acquire_loop_lock(workspace)
    if lock_error:
        payload = {
            "status": "ERROR",
            "error": lock_error,
            "workspace": str(workspace),
            "executionContext": BODY_CONTEXT,
        }
        print(json.dumps(payload, ensure_ascii=True))
        return 2
    atexit.register(release_loop_lock, lock_path, token)

    while True:
        payload, code = run_tick_once(
            workspace=workspace,
            db_path=db_path,
            forced_plan_id=args.plan_id,
            dry_run=bool(args.dry_run),
        )
        print(json.dumps(payload, ensure_ascii=True), flush=True)
        if code >= 2:
            return code
        time.sleep(decide_sleep_seconds(payload, args))


if __name__ == "__main__":
    raise SystemExit(main())
