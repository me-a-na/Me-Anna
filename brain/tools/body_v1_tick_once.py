#!/usr/bin/env python3
"""Execute Body v1 scheduler ticks (single-run or loop mode)."""

from __future__ import annotations

import argparse
import atexit
import hashlib
import json
import os
import pathlib
import re
import sqlite3
import subprocess
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

import me_anna_ctl_rpc
import me_anna_11d
import me_anna_temporal_law

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover - Python builds without zoneinfo support
    ZoneInfo = None  # type: ignore[assignment]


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
RUNTIME_FRESHNESS_SAMPLE_REL = pathlib.Path("brain") / "_state" / "body" / "runtime-freshness-sample.json"
BODY_LOOP_LATEST_SAMPLE_REL = pathlib.Path("brain") / "_state" / "body" / "body-loop-latest-sample.json"
BODY_DB_TIMEOUT_SECONDS = 30
BODY_DB_BUSY_TIMEOUT_MS = 30000
BODY_HOT_INTEGRITY_TIMEOUT_SECONDS = 8
BODY_FULL_INTEGRITY_TIMEOUT_SECONDS = 30
MAX_EVIDENCE_HASH_BYTES = 4 * 1024 * 1024
OPERATOR_MESSAGE_DELIVERY_SWEEP_PLAN_ID = "operator_message_delivery_sweep"
OPERATOR_MESSAGE_DELIVERY_SWEEP_PRIORITY = 127
IDLE_DELIBERATION_REVIEW_SWEEP_PLAN_ID = "idle_deliberation_review_sweep"
IDLE_DELIBERATION_REVIEW_SWEEP_PRIORITY = 127

# Immutable constitution floors/caps (v1 hard safety kernel)
MIN_HEARTBEAT_MINUTES = 30
MAX_HEARTBEAT_MINUTES = 240
MAX_TICKS_PER_HOUR = 14
MIN_GUARD_OVERLAP = 0.8
MAX_GUARD_DRIFT = 2.0
MAX_GUARD_MISSING_CRITICAL = 0
MAX_PLAN_WRITES_PER_DAY = 40
MAX_WATCHER_ADDS_PER_DAY = 1
MIN_VERIFIER_ENABLED = True
MIN_FORCED_DRILL_ENABLED = True
ROLLBACK_FIRST_MODE = "shadow"

FRESHNESS_STALE_MINUTES = {
    "runtime": 20,
    "integrity": 45,
}
SURFACE_SIGNAL_MAP = {
    "runtime": {"json_fallback_non_forced", "gate_breach", "cadence_floor_drift", "api_budget_exhausted"},
    "integrity": {"integrity_check_failed"},
}
GATE_STRUCTURAL_NEXT_ACTION = "Isolate the exact structural shadow / critical-path mismatch keeping gate_snapshot in json_fallback_non_forced."
GATE_CONTINUITY_NEXT_ACTION = "Isolate why continuity comparison is producing zero comparable lines / zero sqlite-shadow counts while structural comparison remains healthy."
GATE_RUNTIME_STALE_NEXT_ACTION = "Refresh a fresh runtime evidence row before treating gate_snapshot as a live blocker again; do not let stale runtime rows inherit structural ownership."
GATE_RUNTIME_RECOVERED_NEXT_ACTION = "Preserve the fresh current-cycle runtime surface and do not let older stale gate rows retake ownership without newer grounded blocker evidence."
GATE_THROUGHPUT_NEXT_ACTION = "Preserve the accepted 4/4 + graph 2/24 + canary 100/100 floor, treat concurrency_stepdown_4_to_2, retrieval_breadth_cut, and sqlite_canary_sampling_cut as executed historical evidence, and stop before any fourth live runtime cut or restart in this tranche; the next roadmap tranche is the controller-owned self-evolution constitution."
GATE_MESSAGE_DISPOSITION = "keep_pending_preclassification_message_unsent"
STARVATION_FORCE_AGE_MINUTES = {
    "runtime": 90,
    "integrity": 150,
}
STARVATION_FORCE_STREAK = 2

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
    "check_integrity_wal": "integrity_check",
    "check_fallback_rate": "gate_snapshot",
    "run_matrix_snapshot": "gate_snapshot",
    "distill_run_summary": "gate_snapshot",
    "idle_main_review_sweep": "idle_deliberation_review_sweep",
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
        "plan_id": "internal_voice_tick",
        "kind": "internal_voice_tick",
        "recurrence": "hourly",
        "priority": 125,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "minHeartbeatMinutes": 30,
            "maxHeartbeatMinutes": 240,
            "minGateMinutes": 30,
            "maxGateMinutes": 240,
            "headvoiceEnabled": True,
            "headvoiceDistinctDreamerEnabled": False,
            "headvoiceIdleMinutes": 60,
            "headvoiceCooldownMinutes": 60,
            "headvoiceRoundtripBudget": 2,
            "headvoiceTokenBudgetMax": 6,
            "headvoiceTimeoutSeconds": 25,
            "headvoiceMainPromptLoaderPath": "",
            "headvoiceInternalSurface": "internal_voice",
            "headvoiceThreadId": "internal_voice",
            "headvoiceGuardEnforcement": "audit",
            "headvoiceAllowExecuteSurfaces": ["main"],
            "profile": "fastlane",
            "d3MicroActionEnabled": True,
            "d3MicroActionMinConfidence": 0.92,
            "d3MicroActionIntegrityStaleMinutes": 360,
        },
        "status": "active",
    },
    {
        "plan_id": "overnight_reflection_tick",
        "kind": "overnight_reflection_tick",
        "recurrence": "every_4h",
        "priority": 126,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "profile": "overnight",
            "force": True,
            "preferDream": True,
            "headvoiceEnabled": True,
            "headvoiceTimeoutSeconds": 120,
            "providerTimeoutSeconds": 90,
            "backgroundReflection": True,
        },
        "status": "active",
    },
    {
        "plan_id": "temporal_intent_reconcile",
        "kind": "temporal_intent_reconcile",
        "recurrence": "once",
        "priority": 128,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "dispatchTimeoutSeconds": 900,
            "deliverAfterQueue": True,
        },
        "status": "active",
    },
    {
        "plan_id": OPERATOR_MESSAGE_DELIVERY_SWEEP_PLAN_ID,
        "kind": "operator_message_delivery_sweep",
        "recurrence": "once",
        "priority": OPERATOR_MESSAGE_DELIVERY_SWEEP_PRIORITY,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "dispatchTimeoutSeconds": 900,
            "maxItems": 6,
            "idleRetryMinutes": 15,
            "busyRetryMinutes": 5,
            "failureRetrySeconds": 30,
        },
        "status": "active",
    },
    {
        "plan_id": IDLE_DELIBERATION_REVIEW_SWEEP_PLAN_ID,
        "kind": "idle_deliberation_review_sweep",
        "recurrence": "once",
        "priority": IDLE_DELIBERATION_REVIEW_SWEEP_PRIORITY,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "dispatchTimeoutSeconds": 180,
            "maxItems": 1,
            "idleRetryMinutes": 15,
            "busyRetryMinutes": 5,
            "failureRetrySeconds": 30,
        },
        "status": "active",
    },
    {
        "plan_id": "wake_queue_consume",
        "kind": "wake_queue_consume",
        "recurrence": "every_30m",
        "priority": 124,
        "payload": {
            "v": 1,
            "mode": "read_only",
            "maxWakeDispatches": 1,
            "allowedTargetLanes": ["backvoice"],
            "allowedReasons": [
                "guardian_attention",
                "continuity_attention",
                "runtime_recovering_attention",
                "external_consequence_attention",
                "idle_review_ready",
            ],
            "dispatchTimeoutSeconds": 180,
            "failureRetryMinutes": 30,
        },
        "status": "active",
    },
    {
        "plan_id": "healing_cycle",
        "kind": "healing_cycle",
        "recurrence": "every_15m",
        "priority": 123,
        "payload": {
            "v": 1,
            "mode": "heal_in_place",
            "executeActions": True,
            "immediateNotices": True,
            "guardianTimeoutSeconds": 240,
        },
        "status": "active",
    },
    {
        "plan_id": "runtime_watch",
        "kind": "runtime_watch",
        "recurrence": "every_30m",
        "priority": 122,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "runtime_watch", "timeoutSeconds": 120},
        "status": "active",
    },
    {
        "plan_id": "gateway_transport_watch",
        "kind": "gateway_transport_watch",
        "recurrence": "every_30m",
        "priority": 121,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "gateway_transport_watch", "timeoutSeconds": 120},
        "status": "active",
    },
    {
        "plan_id": "continuity_watch",
        "kind": "continuity_watch",
        "recurrence": "hourly",
        "priority": 119,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "continuity_watch", "timeoutSeconds": 120},
        "status": "active",
    },
    {
        "plan_id": "contradiction_triage",
        "kind": "contradiction_triage",
        "recurrence": "hourly",
        "priority": 118,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "contradiction_triage", "timeoutSeconds": 120},
        "status": "active",
    },
    {
        "plan_id": "queue_authority_watch",
        "kind": "queue_authority_watch",
        "recurrence": "hourly",
        "priority": 117,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "queue_authority_watch", "timeoutSeconds": 120},
        "status": "active",
    },
    {
        "plan_id": "workspace_local_host_watch",
        "kind": "workspace_local_host_watch",
        "recurrence": "hourly",
        "priority": 116,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "workspace_local_host_watch", "timeoutSeconds": 120},
        "status": "active",
    },
    {
        "plan_id": "operator_reciprocity_watch",
        "kind": "operator_reciprocity_watch",
        "recurrence": "hourly",
        "priority": 115,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "operator_reciprocity_watch", "timeoutSeconds": 120},
        "status": "active",
    },
    {
        "plan_id": "external_consequence_watch",
        "kind": "external_consequence_watch",
        "recurrence": "hourly",
        "priority": 114,
        "payload": {"v": 1, "mode": "read_only", "watcherKind": "external_consequence_watch", "timeoutSeconds": 120},
        "status": "active",
    },
)

DEFAULT_PLAN_DEF_BY_ID = {
    str(item.get("plan_id") or ""): item for item in DEFAULT_PLAN_DEFS if str(item.get("plan_id") or "")
}
SLEEP_SENTINEL_PLAN_IDS = {
    "heartbeat_check",
    "wake_queue_consume",
    "runtime_watch",
    "gateway_transport_watch",
    "continuity_watch",
}
SLEEP_DEEP_STRETCHED_PLAN_IDS = {
    "gate_snapshot",
    "queue_authority_watch",
    "workspace_local_host_watch",
    "operator_reciprocity_watch",
    "external_consequence_watch",
    "contradiction_triage",
}
SLEEP_SUPPRESSED_PLAN_IDS = {
    "internal_voice_tick",
}
SLEEP_DEEP_RECURRENCE = "every_4h"
SLEEP_DEFER_PAYLOAD_FLAG = "sleepDeferred"

DEFAULT_LIMITS = {
    "maxExecutionsPerHour": 18,
    "maxBackgroundExecutionsPerHour": 14,
    "maxAdvisoryReadonlyPerHour": 2,
    "maxUrgentGuardianPerHour": 1,
    "maxTemporalIntentReconcilesPerHour": 60,
    "maxWakeQueueConsumesPerHour": 1,
    "maxHealingCyclesPerHour": 4,
    "maxPlanWritesPerDay": 40,
    "maxWatcherAddsPerDay": 1,
    "maxExperimentMinutesPerDay": 45,
    "maxExperimentsPerDay": 3,
    "maxAdoptionAttemptsPerDay": 1,
}

LATENCY_BUDGET_DEFAULT_TARGET_MS = 45000
LATENCY_BUDGET_DEFAULT_WINDOW_SIZE = 12
LATENCY_BUDGET_BREACH_STREAK_THRESHOLD = 3
LATENCY_BUDGET_EARLY_ATTENTION_CYCLES = 4
LATENCY_BUDGET_EARLY_ATTENTION_SLEEP_CAP_SECONDS = 10

DEFAULT_CONSTITUTION_CONFIG = {
    "verifierEnabled": True,
    "forcedFallbackDrillEnabled": True,
    "rollbackFirstMode": ROLLBACK_FIRST_MODE,
    "minHeartbeatMinutes": 120,
    "maxTicksPerHour": 14,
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

RETIRED_PLAN_IDS: set[str] = {"idle_main_review_sweep"}
EMERGENCY_PLAN_KINDS = {"integrity_check"}
MUTATION_PLAN_KINDS = {"adopt_mutation"}
EXPERIMENT_PLAN_KINDS = {"curiosity_experiment"}

BRAIN_BODY_PLAN_KINDS = {
    "heartbeat_check",
    "integrity_check",
    "gate_snapshot",
    "internal_voice_tick",
    "overnight_reflection_tick",
    "temporal_intent_reconcile",
    "idle_deliberation_review_sweep",
    "wake_queue_consume",
    "healing_cycle",
    "runtime_watch",
    "gateway_transport_watch",
    "continuity_watch",
    "queue_authority_watch",
    "workspace_local_host_watch",
    "operator_reciprocity_watch",
    "external_consequence_watch",
    "contradiction_triage",
    "curiosity_experiment",
}

EXECUTION_POOL_LIMIT_KEYS = {
    "background": "maxBackgroundExecutionsPerHour",
    "advisoryReadonly": "maxAdvisoryReadonlyPerHour",
    "urgentGuardian": "maxUrgentGuardianPerHour",
    "temporalIntentReconcile": "maxTemporalIntentReconcilesPerHour",
    "wakeQueueConsume": "maxWakeQueueConsumesPerHour",
    "healingCycle": "maxHealingCyclesPerHour",
}

EXECUTION_POOL_REASON_SUFFIX = {
    "background": "background",
    "advisoryReadonly": "advisory_readonly",
    "urgentGuardian": "urgent_guardian",
    "temporalIntentReconcile": "temporal_intent_reconcile",
    "wakeQueueConsume": "wake_queue_consume",
    "healingCycle": "healing_cycle",
}

CHECKPOINT_OBJECTIVE_BY_KIND = {
    "heartbeat_check": "Assess runtime and integrity health without side effects.",
    "integrity_check": "Verify SQLite integrity and journal mode before progression.",
    "gate_snapshot": "Measure fallback, mismatch, and latency gate posture.",
    "internal_voice_tick": "Recompute bounded cadence and schedule only verifier-safe follow-ups.",
    "overnight_reflection_tick": "Attempt one bounded sleep-safe reflection and write its artifact or bounded failure surface.",
    "temporal_intent_reconcile": "Wake on the earliest temporal intent, reconcile due future action, and deliver queued operator messages through the existing controller path.",
    "operator_message_delivery_sweep": "Deliver visible pending operator messages through the existing controller path when controller gates allow.",
    "idle_deliberation_review_sweep": "Finish pending_backvoice and pending_main timed outbound review work through the existing controller idle-deliberation path.",
    "wake_queue_consume": "Consume at most one active wake request and dispatch at most one bounded backvoice consult.",
    "healing_cycle": "Classify lane health, queue or run one bounded heal-in-place action, and emit immediate healing notices through the existing operator path.",
    "runtime_watch": "Observe runtime/body health and write bounded sensor facts only.",
    "gateway_transport_watch": "Observe gateway transport truth and write bounded sensor facts only.",
    "continuity_watch": "Observe continuity freshness and write bounded sensor facts only.",
    "queue_authority_watch": "Observe queue/review authority posture and write bounded sensor facts only.",
    "workspace_local_host_watch": "Observe local-host/runtime shadow truth and write bounded sensor facts only.",
    "operator_reciprocity_watch": "Observe reciprocity pressure and write bounded sensor facts only.",
    "external_consequence_watch": "Observe external consequence pressure and write bounded sensor facts only.",
    "contradiction_triage": "Observe unresolved contradictions and queue bounded deep-cognition wakes only.",
    "curiosity_experiment": "Queue only sandboxed exploration within enforced budgets.",
    "adopt_mutation": "Process controlled mutation requests under proof + rollback guarantees.",
}

PLAN_UPDATE_ALLOWED_IDS = {str(item.get("plan_id") or "") for item in DEFAULT_PLAN_DEFS}
PLAN_UPDATE_ALLOWED_IDS.update(MUTATION_PLAN_KINDS)
PLAN_UPDATE_ALLOWED_IDS.update(EXPERIMENT_PLAN_KINDS)
PLAN_UPDATE_ALLOWED_RECURRENCES = {"once", "every_15m", "every_30m", "hourly", "every_2h", "every_4h", "daily"}
PLAN_UPDATE_ALLOWED_STATUSES = {"active", "paused", "completed"}
PLAN_UPDATE_PRIORITY_MIN = 0
PLAN_UPDATE_PRIORITY_MAX = 1000
PLAN_UPDATE_DUE_MAX_MINUTES = 7 * 24 * 60
PLAN_UPDATE_FORBIDDEN_PATCH_KEYS = {
    "verifierenabled",
    "forcedfallbackdrillenabled",
    "rollbackfirstmode",
    "mutationpatch",
    "adoptionmode",
    "rollbackhandle",
}

RATE_LIMIT_SIGNATURES = (
    "429",
    "rate limit",
    "quota exceeded",
    "insufficient_quota",
)
RATE_LIMIT_BACKOFF_MINUTES = (2, 10, 30, 60, 120)
MAX_RATE_LIMIT_JITTER_SECONDS = 45

API_BUDGET_EVENT_LOOKBACK_MINUTES = 180
API_BUDGET_EVENT_MAX_LINES = 1200
API_BUDGET_MAX_MATCHES = 24
API_BUDGET_PHRASE_SIGNATURES = (
    "insufficient_quota",
    "quota exceeded",
    "rate limit",
    "too many requests",
    "resource exhausted",
    "api limit",
    "usage limit",
)
API_BUDGET_429_CONTEXT_HINTS = (
    "api",
    "provider",
    "openai",
    "anthropic",
    "gemini",
    "requests",
    "quota",
    "rate",
)
API_RATE_LIMIT_ALLOWLIST_PLAN_IDS = {
    "heartbeat_check",
    "integrity_check",
    "gate_snapshot",
    "internal_voice_tick",
    "overnight_reflection_tick",
    "temporal_intent_reconcile",
    "runtime_watch",
    "gateway_transport_watch",
    "continuity_watch",
    "queue_authority_watch",
    "workspace_local_host_watch",
    "operator_reciprocity_watch",
    "external_consequence_watch",
    "contradiction_triage",
}

DEFAULT_DISPLAY_TIMEZONE = "Europe/Bucharest"
TIMESTAMP_FIELD_NAMES = {
    "at",
    "startedAt",
    "finishedAt",
    "dueAt",
    "nextDueAt",
    "nextOverallDueAt",
    "generatedAt",
    "eventAt",
    "nextRetryAt",
    "rateLimitNextRetryAt",
    "reconciledAt",
    "cooldownUntil",
}

MUTATION_EXEC_SURFACE_MAIN = "main"
MUTATION_EXEC_MODE_EXECUTE = "execute"
MUTATION_EXEC_MODE_PLAN = "plan"
MUTATION_EXEC_AUDIT_REL_PATH = pathlib.Path("brain") / "_state" / "body" / "mutation-authority-audit.jsonl"


def resolve_display_timezone() -> tuple[str, Any]:
    raw_name = str(os.environ.get("BODY_OUTPUT_TIMEZONE") or DEFAULT_DISPLAY_TIMEZONE).strip()
    tz_name = raw_name or DEFAULT_DISPLAY_TIMEZONE
    if ZoneInfo is not None:
        try:
            return tz_name, ZoneInfo(tz_name)
        except Exception:
            pass
    fallback = datetime.now().astimezone().tzinfo or timezone.utc
    return "system-local", fallback


DISPLAY_TIMEZONE_NAME, DISPLAY_TIMEZONE = resolve_display_timezone()


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def delta_ms(start: datetime | None, end: datetime | None) -> int:
    if not start or not end:
        return 0
    return max(0, int((end - start).total_seconds() * 1000))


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


def to_display_iso(value: str | datetime | None) -> str:
    dt: datetime | None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        dt = parse_iso(value)
    else:
        dt = None
    if dt is None:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(DISPLAY_TIMEZONE).replace(microsecond=0).isoformat()


def add_local_time_fields(node: Any) -> None:
    if isinstance(node, list):
        for item in node:
            add_local_time_fields(item)
        return
    if not isinstance(node, dict):
        return

    for key, value in list(node.items()):
        add_local_time_fields(value)
        if not isinstance(key, str) or key.endswith("Local"):
            continue
        if key not in TIMESTAMP_FIELD_NAMES:
            continue
        local_value = to_display_iso(value if isinstance(value, (str, datetime)) else None)
        if local_value:
            node[f"{key}Local"] = local_value


def finalize_output_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return payload
    add_local_time_fields(payload)
    payload["timezones"] = {
        "storage": "UTC",
        "display": DISPLAY_TIMEZONE_NAME,
    }
    return payload


def connect_body_db(db_path: pathlib.Path, *, timeout_seconds: int = BODY_DB_TIMEOUT_SECONDS) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=max(5, int(timeout_seconds or BODY_DB_TIMEOUT_SECONDS)))
    conn.execute(f"PRAGMA busy_timeout={int(BODY_DB_BUSY_TIMEOUT_MS)};")
    return conn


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


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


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


def normalize_slug_token(value: Any, fallback: str = "") -> str:
    text = str(value or "").strip().lower()
    if not text:
        return str(fallback or "").strip().lower()
    out = [ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in text]
    normalized = "".join(out).strip("_")
    return normalized or str(fallback or "").strip().lower()


def normalize_exec_surface(value: Any) -> str:
    return normalize_slug_token(value, "")


def normalize_exec_mode(value: Any) -> str:
    raw = normalize_slug_token(value, "")
    if raw in {"execute", "exec", "execution"}:
        return MUTATION_EXEC_MODE_EXECUTE
    if raw in {"plan", "planning", "advisory", "read_only"}:
        return MUTATION_EXEC_MODE_PLAN
    return raw


def parse_mutation_authority_envelope(payload: dict[str, Any]) -> dict[str, Any]:
    envelope_raw = payload.get("authorityEnvelope")
    envelope = dict(envelope_raw) if isinstance(envelope_raw, dict) else {}

    def pull(*keys: str) -> Any:
        for key in keys:
            if key in envelope:
                return envelope.get(key)
        for key in keys:
            if key in payload:
                return payload.get(key)
        return ""

    surface_raw = pull("surface", "requestSurface", "requestedSurface")
    mode_raw = pull("mode", "requestMode", "requestedMode", "interactionMode")
    actor_raw = pull("actor", "requestActor", "requestedBy", "initiatedBy")

    operator_authorized_raw = pull(
        "operatorAuthorized",
        "operator_authorized",
        "authorizedByOperator",
        "isOperatorAuthorized",
    )

    authority = {
        "surface": normalize_exec_surface(surface_raw),
        "mode": normalize_exec_mode(mode_raw),
        "actor": normalize_slug_token(actor_raw, ""),
        "operatorAuthorized": safe_bool(operator_authorized_raw, False),
        "raw": {
            "surface": str(surface_raw or "").strip(),
            "mode": str(mode_raw or "").strip(),
            "actor": str(actor_raw or "").strip(),
            "operatorAuthorized": bool(safe_bool(operator_authorized_raw, False)),
        },
    }
    return authority


def evaluate_mutation_execution_authority(payload: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    authority = parse_mutation_authority_envelope(payload)
    denial_reasons: list[str] = []

    surface = str(authority.get("surface") or "")
    mode = str(authority.get("mode") or "")
    operator_authorized = bool(authority.get("operatorAuthorized"))

    if surface != MUTATION_EXEC_SURFACE_MAIN:
        denial_reasons.append(f"surface_not_main:{surface or 'missing'}")
    if mode != MUTATION_EXEC_MODE_EXECUTE:
        denial_reasons.append(f"mode_not_execute:{mode or 'missing'}")
    if not operator_authorized:
        denial_reasons.append("operator_not_authorized")

    authority["allowed"] = len(denial_reasons) == 0
    authority["effectiveMode"] = MUTATION_EXEC_MODE_EXECUTE if len(denial_reasons) == 0 else MUTATION_EXEC_MODE_PLAN
    authority["expectedSurface"] = MUTATION_EXEC_SURFACE_MAIN
    authority["expectedMode"] = MUTATION_EXEC_MODE_EXECUTE
    return authority, dedupe_strings(denial_reasons)


def append_mutation_authority_audit(workspace: pathlib.Path, payload: dict[str, Any]) -> pathlib.Path:
    path = workspace / MUTATION_EXEC_AUDIT_REL_PATH
    append_jsonl(path, payload)
    return path


def build_execute_mode_indicator(
    *,
    requested_mode: Any,
    effective_mode: Any,
    allowed: bool,
    reason: str,
) -> dict[str, Any]:
    requested = normalize_exec_mode(requested_mode) or MUTATION_EXEC_MODE_PLAN
    effective = normalize_exec_mode(effective_mode)
    if not effective:
        effective = MUTATION_EXEC_MODE_EXECUTE if allowed else MUTATION_EXEC_MODE_PLAN

    entered_execute = effective == MUTATION_EXEC_MODE_EXECUTE
    return {
        "kind": "execute_mode_indicator_v1",
        "requestedMode": requested,
        "effectiveMode": effective,
        "nextMode": MUTATION_EXEC_MODE_PLAN,
        "enteredExecuteMode": entered_execute,
        "autoReturnToPlan": True,
        "autoReturnApplied": entered_execute,
        "reason": str(reason or ("authority_allowed" if allowed else "authority_denied")).strip(),
    }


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

    max_ticks = clamp_with_reason_min(
        "maxTicksPerHour",
        cfg.get("maxTicksPerHour"),
        float(DEFAULT_CONSTITUTION_CONFIG.get("maxTicksPerHour", MAX_TICKS_PER_HOUR)),
        reasons,
    )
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
    if rec == "every_15m":
        return 15
    if rec == "every_30m":
        return 30
    if rec == "hourly":
        return 60
    if rec == "every_2h":
        return 120
    if rec == "every_4h":
        return 240
    if rec == "daily":
        return 1440
    return 60


def recurrence_label(minutes: int) -> str:
    mins = max(15, safe_int(minutes, 60))
    if mins <= 15:
        return "every_15m"
    if mins <= 30:
        return "every_30m"
    if mins <= 60:
        return "hourly"
    if mins <= 120:
        return "every_2h"
    return "every_4h"


def cadence_floor_minutes_for_plan(plan: dict[str, Any], constitution: dict[str, Any]) -> int:
    kind_raw = str(plan.get("kind") or "")
    kind = LEGACY_KIND_ALIASES.get(kind_raw, kind_raw)
    payload = dict(plan.get("payload") or {})
    recurrence = str(plan.get("recurrence") or "")
    recurrence_mins = recurrence_minutes(recurrence)

    if kind == "heartbeat_check":
        return max(MIN_HEARTBEAT_MINUTES, safe_int(payload.get("heartbeatMinutesAlert"), MIN_HEARTBEAT_MINUTES))
    if kind == "internal_voice_tick":
        configured_floor = max(
            MIN_HEARTBEAT_MINUTES,
            safe_int(payload.get("minHeartbeatMinutes"), safe_int(constitution.get("minHeartbeatMinutes"), MIN_HEARTBEAT_MINUTES)),
        )
        return max(configured_floor, recurrence_mins or configured_floor)

    if recurrence_mins is None:
        return 0
    return max(1, recurrence_mins)


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = int(round((len(ordered) - 1) * min(1.0, max(0.0, p))))
    index = max(0, min(len(ordered) - 1, index))
    return float(ordered[index])


def file_hash(path: pathlib.Path) -> str:
    hasher = hashlib.sha256()
    try:
        stat = path.stat()
    except Exception:
        return ""
    file_size = int(getattr(stat, "st_size", 0) or 0)
    if file_size > MAX_EVIDENCE_HASH_BYTES:
        # BodyLoop evidence refs can point at huge rolling logs. Hash a bounded
        # prefix plus stable file metadata so timed plans cannot miss due windows
        # while reading multi-GB diagnostics.
        remaining = MAX_EVIDENCE_HASH_BYTES
        with path.open("rb") as fh:
            while remaining > 0:
                chunk = fh.read(min(65536, remaining))
                if not chunk:
                    break
                hasher.update(chunk)
                remaining -= len(chunk)
        marker = f"size={file_size};mtime_ns={int(getattr(stat, 'st_mtime_ns', 0) or 0)}"
        hasher.update(marker.encode("utf-8", errors="replace"))
        return f"sha256_prefix4m:{hasher.hexdigest()}"
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return f"sha256:{hasher.hexdigest()}"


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


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def find_rate_limit_signatures(text: str) -> list[str]:
    raw = str(text or "").strip().lower()
    if not raw:
        return []
    matches = [sig for sig in RATE_LIMIT_SIGNATURES if sig in raw]
    return dedupe_strings(matches)


def classify_api_budget_text(text: str) -> list[str]:
    raw = str(text or "").strip().lower()
    if not raw:
        return []

    markers: list[str] = [sig for sig in API_BUDGET_PHRASE_SIGNATURES if sig in raw]
    has_context_hint = any(hint in raw for hint in API_BUDGET_429_CONTEXT_HINTS)
    if has_context_hint and re.search(r"\b429\b", raw):
        markers.append("429")
    return dedupe_strings(markers)


def collect_api_budget_snapshot(workspace: pathlib.Path) -> tuple[dict[str, Any], list[dict[str, str]]]:
    events_path = workspace / "brain" / "_state" / "error-events.jsonl"
    rows = read_jsonl_tail(events_path, max_lines=API_BUDGET_EVENT_MAX_LINES)

    now_dt = now_utc()
    cutoff = now_dt - timedelta(minutes=max(1, API_BUDGET_EVENT_LOOKBACK_MINUTES))

    recent_rows = 0
    match_count = 0
    markers: list[str] = []
    signatures: list[str] = []
    last_match_dt: datetime | None = None

    for row in rows:
        at_text = str(row.get("at") or "").strip()
        at_dt = parse_iso(at_text)
        if at_dt and at_dt < cutoff:
            continue

        recent_rows += 1
        combined = " | ".join(
            part
            for part in (
                str(row.get("signature") or ""),
                str(row.get("title") or ""),
                str(row.get("fixHint") or ""),
                str(row.get("sample") or ""),
                str(row.get("message") or ""),
                str(row.get("details") or ""),
            )
            if part
        )
        row_markers = classify_api_budget_text(combined)
        if not row_markers:
            continue

        match_count += 1
        markers.extend(row_markers)

        signature = str(row.get("signature") or "").strip()
        if signature:
            signatures.append(signature)

        if at_dt and (last_match_dt is None or at_dt > last_match_dt):
            last_match_dt = at_dt

        if match_count >= API_BUDGET_MAX_MATCHES:
            break

    snapshot = {
        "detected": match_count > 0,
        "lookbackMinutes": API_BUDGET_EVENT_LOOKBACK_MINUTES,
        "tailRows": len(rows),
        "recentRows": recent_rows,
        "matchCount": match_count,
        "lastMatchAt": to_iso(last_match_dt) if last_match_dt else "",
        "signatures": dedupe_strings(signatures),
        "markers": dedupe_strings(markers),
    }
    evidence = [{"type": "file", "path": str(events_path)}]
    return snapshot, evidence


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


def process_started_at_windows(pid: int) -> datetime | None:
    if pid <= 0:
        return None

    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return None

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GetProcessTimes.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(FILETIME),
        ctypes.POINTER(FILETIME),
        ctypes.POINTER(FILETIME),
        ctypes.POINTER(FILETIME),
    ]
    kernel32.GetProcessTimes.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, wintypes.DWORD(pid))
    if not handle:
        return None
    try:
        created = FILETIME()
        exited = FILETIME()
        kernel = FILETIME()
        user = FILETIME()
        ok = bool(kernel32.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited), ctypes.byref(kernel), ctypes.byref(user)))
        if not ok:
            return None
        ticks = (int(created.dwHighDateTime) << 32) | int(created.dwLowDateTime)
        if ticks <= 0:
            return None
        return datetime.fromtimestamp((ticks - 116444736000000000) / 10000000, tz=timezone.utc)
    finally:
        kernel32.CloseHandle(handle)


def process_matches_lock(pid: int, started_at_iso: str) -> bool:
    if pid <= 0 or not process_alive(pid):
        return False
    if os.name != "nt":
        return True
    lock_started = parse_iso(started_at_iso)
    if lock_started is None:
        return True
    process_started = process_started_at_windows(pid)
    if process_started is None:
        return False
    return abs((process_started - lock_started).total_seconds()) <= 30.0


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
        existing_started_at = str(existing.get("startedAt") or "")
        if existing_pid > 0 and process_matches_lock(existing_pid, existing_started_at):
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


def split_reason_tokens(reason: str) -> list[str]:
    tokens = [part.strip() for part in str(reason or "").split(",") if part.strip()]
    return tokens or ["unspecified"]


def increment_reason_counts(reason_counts: dict[str, int], reason: str) -> None:
    for token in split_reason_tokens(reason):
        reason_counts[token] = safe_int(reason_counts.get(token), 0) + 1


def normalize_reason_counts(reason_counts: dict[str, int]) -> dict[str, int]:
    normalized: dict[str, int] = {}
    for key, value in sorted(reason_counts.items(), key=lambda item: (-safe_int(item[1], 0), str(item[0]))):
        normalized[str(key)] = safe_int(value, 0)
    return normalized


def summarize_reason_counts(reason_counts: dict[str, int]) -> str:
    normalized = normalize_reason_counts(reason_counts)
    if not normalized:
        return "none"
    return ", ".join(f"{key}={value}" for key, value in normalized.items())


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


def is_benign_continuity_fallback(actions: dict[str, Any], reason: str) -> bool:
    reason_raw = str(reason or "").strip().lower()
    if not reason_raw:
        return False

    tokens = {part.strip() for part in reason_raw.split(",") if part.strip()}
    allowed_tokens = {"low_overlap", "high_run_count_drift", "missing_critical_lines"}
    if not tokens or not tokens.issubset(allowed_tokens):
        return False

    if str(actions.get("continuityReadMode") or "").strip().lower() != "json_fallback":
        return False
    if safe_bool(actions.get("continuityReadForceFallback"), False):
        return False
    if (
        tokens == {"low_overlap"}
        and safe_int(actions.get("continuitySqliteShadowJsonLineCount"), 0) == 0
        and safe_int(actions.get("continuitySqliteShadowSqliteLineCount"), 0) == 0
        and safe_float(actions.get("continuitySqliteShadowOverlap"), 0.0) == 0.0
    ):
        return True
    if not safe_bool(actions.get("sqliteShadowContinuityParity"), False):
        return False
    return True


def is_benign_structural_fallback(actions: dict[str, Any], recall: dict[str, Any], reason: str) -> bool:
    reason_raw = str(reason or "").strip().lower()
    if not reason_raw:
        return False

    tokens = {part.strip() for part in reason_raw.split(",") if part.strip()}
    allowed_tokens = {"low_overlap", "high_rank_drift", "missing_critical_lines", "missing_critical_paths"}
    if not tokens or not tokens.issubset(allowed_tokens):
        return False

    mode = str(recall.get("structuralReadMode") or actions.get("structuralReadMode") or "").strip().lower()
    if mode != "json_fallback":
        return False

    force_flag = safe_bool(recall.get("structuralReadForceFallback"), safe_bool(actions.get("structuralReadForceFallback"), False))
    if force_flag:
        return False

    compared = safe_bool(
        recall.get("structuralSqliteShadowCompared"),
        safe_bool(actions.get("structuralSqliteShadowCompared"), False),
    )
    if not compared:
        return False

    shadow_error = str(actions.get("sqliteShadowStructuralError") or "").strip()
    if shadow_error:
        return False

    min_overlap = safe_float(
        actions.get("structuralReadFallbackMinOverlap"),
        safe_float(recall.get("structuralReadFallbackMinOverlap"), 0.8),
    )
    max_rank_drift = safe_float(
        actions.get("structuralReadFallbackMaxRankDrift"),
        safe_float(recall.get("structuralReadFallbackMaxRankDrift"), 2.0),
    )
    max_missing_critical = safe_int(
        actions.get("structuralReadFallbackMaxMissingCritical"),
        safe_int(recall.get("structuralReadFallbackMaxMissingCritical"), 0),
    )
    overlap = safe_float(
        actions.get("structuralSqliteShadowOverlap"),
        safe_float(recall.get("structuralSqliteShadowOverlap"), 0.0),
    )
    rank_drift = safe_float(
        actions.get("structuralSqliteShadowRankDrift"),
        safe_float(recall.get("structuralSqliteShadowRankDrift"), 999.0),
    )
    missing_critical = safe_int(
        actions.get("structuralSqliteShadowMissingCriticalCount"),
        safe_int(recall.get("structuralSqliteShadowMissingCriticalCount"), 999),
    )
    if overlap < min_overlap or rank_drift > max_rank_drift or missing_critical > max_missing_critical:
        return False

    parity = safe_bool(
        actions.get("sqliteShadowStructuralParity"),
        safe_bool(recall.get("sqliteShadowStructuralParity"), False),
    )
    if not parity:
        return False

    return True


def collect_runtime_snapshot(
    workspace: pathlib.Path,
    *,
    guard_min_overlap: float,
    guard_max_drift: float,
    guard_max_missing_critical: int,
    limit: int = 120,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    rows = load_run_rows(workspace, limit=limit)
    latest_observed_at = str(rows[0].get("at") or "") if rows else ""
    freshness_cutoff = now_utc() - timedelta(minutes=max(5, safe_int(FRESHNESS_STALE_MINUTES.get("runtime"), 20)))
    fresh_rows = [row for row in rows if (parse_iso(str(row.get("at") or "")) or now_utc()) >= freshness_cutoff]
    latest_fresh_observed_at = str(fresh_rows[0].get("at") or "") if fresh_rows else ""
    stale_rows_dropped = max(0, len(rows) - len(fresh_rows))
    if stale_rows_dropped > 0:
        rows = fresh_rows
    sample = len(rows)
    non_forced_fallback = 0
    forced_fallback = 0
    benign_continuity_fallback = 0
    benign_structural_fallback = 0
    continuity_fallback_rows = 0
    structural_fallback_rows = 0
    continuity_zero_comparable_rows = 0
    structural_zero_comparable_rows = 0
    gate_breach_rows = 0
    mismatch_rows = 0
    continuity_breach = 0
    structural_breach = 0
    continuity_reason_counts: dict[str, int] = {}
    structural_reason_counts: dict[str, int] = {}

    for row in rows:
        actions = row.get("actions") if isinstance(row.get("actions"), dict) else {}
        recall = row.get("recall") if isinstance(row.get("recall"), dict) else {}

        continuity_mode = str(actions.get("continuityReadMode") or "").strip().lower()
        continuity_reason = str(actions.get("continuityReadFallbackReason") or "").strip()
        structural_mode = str(recall.get("structuralReadMode") or actions.get("structuralReadMode") or "").strip().lower()
        structural_reason = str(recall.get("structuralReadFallbackReason") or actions.get("structuralReadFallbackReason") or "").strip()
        continuity_comparable = (
            safe_int(actions.get("continuityInjectedLineCount"), 0) > 0
            or safe_int(actions.get("continuitySqliteShadowJsonLineCount"), 0) > 0
            or safe_int(actions.get("continuitySqliteShadowSqliteLineCount"), 0) > 0
        )
        structural_comparable = (
            safe_int(recall.get("structuralCount"), 0) > 0
            or safe_int(recall.get("structuralSqliteShadowJsonCount"), 0) > 0
            or safe_int(recall.get("structuralSqliteShadowSqliteCount"), 0) > 0
        )

        row_gate_breach = False
        continuity_benign_fallback = False
        structural_benign_fallback = False

        if continuity_mode == "json_fallback":
            continuity_fallback_rows += 1
            increment_reason_counts(continuity_reason_counts, continuity_reason)
            if not continuity_comparable:
                continuity_zero_comparable_rows += 1
            if continuity_reason == "forced_drill":
                forced_fallback += 1
            elif is_benign_continuity_fallback(actions, continuity_reason):
                continuity_benign_fallback = True
                benign_continuity_fallback += 1
            else:
                non_forced_fallback += 1
                row_gate_breach = True

        if structural_mode == "json_fallback":
            structural_fallback_rows += 1
            increment_reason_counts(structural_reason_counts, structural_reason)
            if not structural_comparable:
                structural_zero_comparable_rows += 1
            if structural_reason == "forced_drill":
                forced_fallback += 1
            elif is_benign_structural_fallback(actions, recall, structural_reason):
                structural_benign_fallback = True
                benign_structural_fallback += 1
            else:
                non_forced_fallback += 1
                row_gate_breach = True

        if continuity_comparable and not continuity_benign_fallback:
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

        if structural_comparable and not structural_benign_fallback:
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
    api_budget_snapshot, api_budget_evidence = collect_api_budget_snapshot(workspace)

    snapshot = {
        "sampleSize": sample,
        "nonForcedFallbackCount": non_forced_fallback,
        "forcedFallbackCount": forced_fallback,
        "benignFallbackCount": benign_continuity_fallback + benign_structural_fallback,
        "benignContinuityFallbackCount": benign_continuity_fallback,
        "benignStructuralFallbackCount": benign_structural_fallback,
        "continuityFallbackRows": continuity_fallback_rows,
        "structuralFallbackRows": structural_fallback_rows,
        "continuityZeroComparableRows": continuity_zero_comparable_rows,
        "structuralZeroComparableRows": structural_zero_comparable_rows,
        "continuityFallbackReasonCounts": normalize_reason_counts(continuity_reason_counts),
        "structuralFallbackReasonCounts": normalize_reason_counts(structural_reason_counts),
        "fallbackRate": round(fallback_rate, 4),
        "gateBreachRows": gate_breach_rows,
        "continuityGateBreachCount": continuity_breach,
        "structuralGateBreachCount": structural_breach,
        "mismatchRate": round(mismatch_rate, 4),
        "apiBudgetRateLimitDetected": safe_bool(api_budget_snapshot.get("detected"), False),
        "apiBudgetRateLimitCount": safe_int(api_budget_snapshot.get("matchCount"), 0),
        "apiBudgetRateLimitLastAt": str(api_budget_snapshot.get("lastMatchAt") or ""),
        "apiBudgetRateLimitMarkers": dedupe_strings(list(api_budget_snapshot.get("markers") or [])),
        "apiBudgetRateLimitSignatures": dedupe_strings(list(api_budget_snapshot.get("signatures") or [])),
        "freshnessCutoffAt": to_iso(freshness_cutoff),
        "staleRowsDropped": stale_rows_dropped,
        "latestObservedAt": latest_observed_at,
        "latestFreshObservationAt": latest_fresh_observed_at,
    }
    evidence = [{"type": "directory", "path": str(workspace / "brain" / "_state" / "runs")}]
    evidence.extend(api_budget_evidence)
    return snapshot, evidence


def run_sqlite_scalar_with_deadline(
    db_path: pathlib.Path,
    sql: str,
    *,
    timeout_seconds: int,
) -> tuple[str, str, int]:
    started = time.monotonic()
    timeout = max(1, int(timeout_seconds or 1))
    try:
        with connect_body_db(db_path, timeout_seconds=timeout) as conn:
            conn.execute(f"PRAGMA busy_timeout={int(timeout * 1000)};")

            def progress() -> int:
                return 1 if time.monotonic() - started > timeout else 0

            conn.set_progress_handler(progress, 10000)
            try:
                cur = conn.cursor()
                cur.execute(sql)
                row = cur.fetchone()
                value = str((row or [""])[0])
                status = "ok"
            except sqlite3.OperationalError as exc:
                elapsed = time.monotonic() - started
                text = str(exc)
                if elapsed >= timeout or "interrupted" in text.lower():
                    value = f"timeout_after_{timeout}s"
                    status = "timeout"
                else:
                    value = f"error:{text}"
                    status = "error"
            finally:
                conn.set_progress_handler(None, 0)
    except Exception as exc:
        value = f"error:{exc}"
        status = "error"
    elapsed_ms = int(max(0.0, time.monotonic() - started) * 1000)
    return value, status, elapsed_ms


def collect_integrity_snapshot(
    db_path: pathlib.Path,
    *,
    full_check: bool = False,
    quick_timeout_seconds: int = BODY_HOT_INTEGRITY_TIMEOUT_SECONDS,
    full_timeout_seconds: int = BODY_FULL_INTEGRITY_TIMEOUT_SECONDS,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    quick, quick_status, quick_elapsed_ms = run_sqlite_scalar_with_deadline(
        db_path,
        "PRAGMA quick_check;",
        timeout_seconds=quick_timeout_seconds,
    )
    journal, journal_status, journal_elapsed_ms = run_sqlite_scalar_with_deadline(
        db_path,
        "PRAGMA journal_mode;",
        timeout_seconds=quick_timeout_seconds,
    )
    if full_check:
        integrity, integrity_status, integrity_elapsed_ms = run_sqlite_scalar_with_deadline(
            db_path,
            "PRAGMA integrity_check;",
            timeout_seconds=full_timeout_seconds,
        )
    else:
        integrity = "skipped_hot_path"
        integrity_status = "skipped_hot_path"
        integrity_elapsed_ms = 0
    quick_ok = quick.strip().lower() == "ok" and quick_status == "ok"
    journal_ok = journal.strip().lower() == "wal" and journal_status == "ok"
    integrity_ok = integrity.strip().lower() == "ok" and integrity_status == "ok"
    snapshot = {
        "integrityCheck": integrity,
        "integrityCheckStatus": integrity_status,
        "integrityCheckElapsedMs": integrity_elapsed_ms,
        "quickCheck": quick,
        "quickCheckStatus": quick_status,
        "quickCheckElapsedMs": quick_elapsed_ms,
        "journalMode": journal,
        "journalModeStatus": journal_status,
        "journalModeElapsedMs": journal_elapsed_ms,
        "fullCheckRequested": bool(full_check),
        "ok": (integrity_ok if full_check else True) and quick_ok and journal_ok,
    }
    evidence = [{"type": "file", "path": str(db_path)}]
    return snapshot, evidence


def latest_plan_run_age_minutes(db_path: pathlib.Path, plan_id: str) -> float | None:
    plan_key = str(plan_id or "").strip()
    if not plan_key or not db_path.exists():
        return None

    try:
        with connect_body_db(db_path, timeout_seconds=10) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(
                "SELECT finished_at FROM plan_runs WHERE plan_id = ? AND finished_at IS NOT NULL ORDER BY finished_at DESC LIMIT 1;",
                (plan_key,),
            )
            row = cur.fetchone()
    except Exception:
        return None

    if not row:
        return None

    finished_at = parse_iso(str(row["finished_at"] or "")) if isinstance(row, sqlite3.Row) else parse_iso(str(row[0] or ""))
    if finished_at is None:
        return None

    return max(0.0, (now_utc() - finished_at).total_seconds() / 60.0)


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


def coerce_string_list(value: Any, max_items: int = 12) -> list[str]:
    if isinstance(value, (list, tuple)):
        raw_items = list(value)
    elif isinstance(value, str):
        raw_items = [value]
    else:
        return []
    out: list[str] = []
    for item in raw_items:
        txt = str(item or "").strip()
        if not txt:
            continue
        out.append(txt)
        if len(out) >= max(0, int(max_items)):
            break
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

    proof_raw = req.get("proof")
    proof_payload = dict(proof_raw) if isinstance(proof_raw, dict) else {}

    authority_raw = req.get("authority")
    authority = dict(authority_raw) if isinstance(authority_raw, dict) else {}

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
        "proof": proof_payload,
        "authority": authority,
        "authorityDeniedReasons": dedupe_strings(
            [str(item or "").strip() for item in list(req.get("authorityDeniedReasons") or []) if str(item or "").strip()]
        ),
        "authorityAuditPath": str(req.get("authorityAuditPath") or "").strip(),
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


def fetch_evidence_ref_hashes(cur: sqlite3.Cursor, ref_ids: list[str]) -> dict[str, str]:
    ids = dedupe_strings([str(item or "").strip() for item in ref_ids if str(item or "").strip()])
    if not ids:
        return {}

    out: dict[str, str] = {}
    chunk_size = 200
    for index in range(0, len(ids), chunk_size):
        chunk = ids[index : index + chunk_size]
        placeholders = ",".join("?" for _ in chunk)
        cur.execute(f"SELECT ref_id, ref_hash FROM evidence_refs WHERE ref_id IN ({placeholders});", tuple(chunk))
        rows = cur.fetchall() or []
        for row in rows:
            ref_id = str((row["ref_id"] if isinstance(row, sqlite3.Row) else row[0]) or "").strip()
            if not ref_id:
                continue
            ref_hash = str((row["ref_hash"] if isinstance(row, sqlite3.Row) else row[1]) or "").strip()
            out[ref_id] = ref_hash
    return out


def verify_mutation_request_proof(
    cur: sqlite3.Cursor,
    request: dict[str, Any],
    *,
    evidence_rows: list[dict[str, Any]],
    run_id: str,
    plan_id: str,
    verified_at: str,
) -> tuple[dict[str, Any], bool, list[str], list[str]]:
    req = sanitize_mutation_request(request)

    provided_refs = dedupe_strings([str(item or "").strip() for item in list(req.get("evidenceRefs") or [])])
    run_ref_ids = dedupe_strings([str(row.get("ref_id") or "").strip() for row in evidence_rows if str(row.get("ref_id") or "").strip()])

    run_ref_set = set(run_ref_ids)
    prior_ref_hashes = fetch_evidence_ref_hashes(cur, [ref for ref in provided_refs if ref not in run_ref_set])
    unknown_refs = sorted([ref for ref in provided_refs if ref not in run_ref_set and ref not in prior_ref_hashes])

    linked_refs = dedupe_strings(run_ref_ids + provided_refs)
    req["evidenceRefs"] = linked_refs

    run_hashed_count = sum(1 for row in evidence_rows if str(row.get("ref_hash") or "").strip())
    prior_hashed_count = sum(1 for ref in provided_refs if str(prior_ref_hashes.get(ref) or "").strip())
    hashed_count = run_hashed_count + prior_hashed_count

    required_reasons = dedupe_strings([str(item or "").strip() for item in list(req.get("requiredEvidenceReasons") or []) if str(item or "").strip()])
    evidence_ids = dedupe_strings([str(item or "").strip() for item in list(req.get("evidenceIds") or []) if str(item or "").strip()])

    reasons: list[str] = []
    signals: list[str] = []

    if not str(req.get("rollbackHandle") or "").strip():
        reasons.append("missing_rollback_handle")
        signals.append("mutation_without_rollback")
    if not linked_refs:
        reasons.append("missing_evidence_refs")
        signals.append("mutation_without_evidence")
    if hashed_count <= 0:
        reasons.append("missing_hashed_evidence")
        signals.append("mutation_proof_missing_hash")
    if required_reasons and not evidence_ids:
        reasons.append("missing_evidence_ids")
        signals.append("mutation_without_evidence_ids")

    proof_status = "pass" if not reasons else "fail"
    req["proof"] = {
        "verifier": "proof_carrying_v1",
        "status": proof_status,
        "verifiedAt": verified_at,
        "runId": run_id,
        "planId": plan_id,
        "providedEvidenceRefs": provided_refs,
        "linkedEvidenceRefs": linked_refs,
        "unknownEvidenceRefs": unknown_refs,
        "linkedEvidenceCount": len(linked_refs),
        "hashedEvidenceCount": hashed_count,
        "requiredEvidenceReasons": required_reasons,
        "reasons": reasons,
    }

    if reasons:
        signals.append("mutation_proof_verification_failed")

    return req, not reasons, reasons, dedupe_strings(signals)


def build_strong_signals(
    runtime_snapshot: dict[str, Any],
    integrity_snapshot: dict[str, Any],
    transition_signals: list[str],
) -> list[str]:
    signals: list[str] = []
    if safe_int(runtime_snapshot.get("nonForcedFallbackCount"), 0) > 0:
        signals.append("json_fallback_non_forced")
    if safe_int(runtime_snapshot.get("gateBreachRows"), 0) > 0:
        signals.append("gate_breach")
    if safe_bool(runtime_snapshot.get("apiBudgetRateLimitDetected"), False):
        signals.append("rate_limited")
        signals.append("api_budget_exhausted")
    if integrity_snapshot.get("ok") is False:
        signals.append("integrity_check_failed")
    for sig in transition_signals:
        signals.append(sig)
    return dedupe_strings(signals)


def classify_primary_fault(
    runtime_snapshot: dict[str, Any],
    integrity_snapshot: dict[str, Any],
    strong_signals: list[str],
) -> dict[str, Any]:
    runtime_snapshot = dict(runtime_snapshot or {})
    integrity_snapshot = dict(integrity_snapshot or {})
    strong_signals = dedupe_strings(list(strong_signals or []))

    runtime_rate_limited = safe_bool(runtime_snapshot.get("apiBudgetRateLimitDetected"), False)
    continuity_fallback_rows = safe_int(runtime_snapshot.get("continuityFallbackRows"), 0)
    structural_fallback_rows = safe_int(runtime_snapshot.get("structuralFallbackRows"), 0)
    runtime_sample_size = safe_int(runtime_snapshot.get("sampleSize"), 0)
    stale_rows_dropped = safe_int(runtime_snapshot.get("staleRowsDropped"), 0)
    benign_continuity_fallback_count = safe_int(runtime_snapshot.get("benignContinuityFallbackCount"), 0)
    continuity_zero_comparable_rows = safe_int(runtime_snapshot.get("continuityZeroComparableRows"), 0)
    structural_zero_comparable_rows = safe_int(runtime_snapshot.get("structuralZeroComparableRows"), 0)
    continuity_gate_breach_count = safe_int(runtime_snapshot.get("continuityGateBreachCount"), 0)
    structural_gate_breach_count = safe_int(runtime_snapshot.get("structuralGateBreachCount"), 0)
    continuity_reason_counts = runtime_snapshot.get("continuityFallbackReasonCounts") if isinstance(runtime_snapshot.get("continuityFallbackReasonCounts"), dict) else {}
    structural_reason_counts = runtime_snapshot.get("structuralFallbackReasonCounts") if isinstance(runtime_snapshot.get("structuralFallbackReasonCounts"), dict) else {}
    structural_specific_breach = bool(
        structural_gate_breach_count > 0
        or structural_zero_comparable_rows > 0
    )
    runtime_window_stale = bool(runtime_sample_size <= 0 and stale_rows_dropped > 0)
    recovered_runtime_surface = bool(runtime_sample_size > 0 and stale_rows_dropped > 0)
    continuity_dominates = continuity_fallback_rows > structural_fallback_rows
    continuity_all_benign = bool(
        continuity_fallback_rows > 0
        and benign_continuity_fallback_count >= continuity_fallback_rows
    )
    continuity_zero_comparable_gap = bool(
        continuity_fallback_rows > 0
        and continuity_zero_comparable_rows >= continuity_fallback_rows
    )
    integrity_failed = integrity_snapshot.get("ok") is False
    continuity_evidence_summary = (
        f"Continuity fallback rows={continuity_fallback_rows}, zero-comparable rows={continuity_zero_comparable_rows}, "
        f"gate breaches={continuity_gate_breach_count}, reasons={summarize_reason_counts(continuity_reason_counts)}."
    )
    structural_evidence_summary = (
        f"Structural fallback rows={structural_fallback_rows}, zero-comparable rows={structural_zero_comparable_rows}, "
        f"gate breaches={structural_gate_breach_count}, reasons={summarize_reason_counts(structural_reason_counts)}."
    )

    residue_signals: list[str] = []
    if "rate_limited" in strong_signals and not runtime_rate_limited:
        residue_signals.append("inherited_rate_limited_signal")

    primary_fault = ""
    fault_domain = "unknown"
    confidence = 0.0
    blocking_impact = ""
    summary = ""
    uncertainty_class = "inferred"
    next_action = GATE_STRUCTURAL_NEXT_ACTION
    if structural_specific_breach:
        primary_fault = "live_structural_gate_breach"
        fault_domain = "structural"
        confidence = 0.97 if continuity_gate_breach_count <= 0 else 0.91
        blocking_impact = "message_readiness_blocked_until_structural_shadow_isolated"
        summary = "Primary fault is a live structural gate breach."
        uncertainty_class = "grounded"
        next_action = GATE_STRUCTURAL_NEXT_ACTION
    elif continuity_dominates and continuity_zero_comparable_gap and continuity_all_benign and not structural_specific_breach:
        primary_fault = "benign_continuity_empty_overlap"
        fault_domain = "continuity"
        confidence = 0.93
        blocking_impact = ""
        summary = (
            "Continuity fallback is benign empty low-overlap: every sampled continuity fallback row has zero JSON/SQLite line counts, overlap 0.0, and no structural-specific breach."
        )
        uncertainty_class = "grounded"
        next_action = GATE_THROUGHPUT_NEXT_ACTION
    elif continuity_dominates and continuity_zero_comparable_gap and not structural_specific_breach:
        primary_fault = "live_continuity_critical_path_gap"
        fault_domain = "continuity"
        confidence = 0.96
        blocking_impact = "message_readiness_blocked_until_continuity_critical_path_isolated"
        summary = (
            "Primary fault is a live continuity critical-path gap: continuity fallback dominates, comparable continuity lines are absent, and structural reads remain secondary."
        )
        uncertainty_class = "grounded"
        next_action = GATE_CONTINUITY_NEXT_ACTION
    elif runtime_window_stale:
        primary_fault = "runtime_surface_stale"
        fault_domain = "runtime"
        confidence = 0.9
        blocking_impact = "message_readiness_deferred_until_runtime_surface_refreshed"
        summary = (
            "Current runtime evidence is stale: the fresh runtime window is empty after dropping stale rows, so no older structural row should own the live gate blocker."
        )
        uncertainty_class = "grounded"
        next_action = GATE_RUNTIME_STALE_NEXT_ACTION
    elif recovered_runtime_surface:
        primary_fault = "runtime_surface_recovered"
        fault_domain = "runtime"
        confidence = 0.95
        blocking_impact = ""
        summary = (
            "Fresh current-cycle runtime evidence is available again, so no older stale gate row should retake ownership without newer grounded blocker evidence."
        )
        uncertainty_class = "grounded"
        next_action = GATE_RUNTIME_RECOVERED_NEXT_ACTION
    elif runtime_rate_limited:
        primary_fault = "runtime_rate_limited"
        fault_domain = "runtime"
        confidence = 0.9
        blocking_impact = "message_readiness_blocked_by_live_rate_limit_backoff"
        summary = "Primary fault is live runtime/API rate limiting."
        uncertainty_class = "grounded"
    elif integrity_failed:
        primary_fault = "integrity_check_failed"
        fault_domain = "integrity"
        confidence = 0.85
        blocking_impact = "message_readiness_blocked_by_integrity_failure"
        summary = "Primary fault is integrity failure."
        uncertainty_class = "grounded"

    return {
        "status": "classified" if primary_fault else "unknown",
        "primaryFault": primary_fault,
        "faultDomain": fault_domain,
        "residueSignals": dedupe_strings(residue_signals),
        "confidence": round(confidence, 4),
        "blockingImpact": blocking_impact,
        "messageDisposition": GATE_MESSAGE_DISPOSITION,
        "nextAction": next_action if primary_fault else "",
        "summary": summary,
        "strongSignals": strong_signals,
        "runClass": primary_fault,
        "runReason": primary_fault,
        "evidenceStatus": "direct_evidence" if primary_fault else "runtime_inference",
        "uncertaintyClass": uncertainty_class,
        "continuityEvidenceSummary": continuity_evidence_summary,
        "structuralEvidenceSummary": structural_evidence_summary,
    }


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


def build_runtime_freshness_sample(
    result_payload: dict[str, Any],
    *,
    plan_id: str,
    run_id: str,
    finished_iso: str,
) -> dict[str, Any] | None:
    runtime = result_payload.get("runtime") if isinstance(result_payload.get("runtime"), dict) else {}
    if not runtime:
        return None
    sample_size = max(0, safe_int(runtime.get("sampleSize"), 0))
    stale_rows_dropped = max(0, safe_int(runtime.get("staleRowsDropped"), 0))
    latest_fresh_observation_at = str(runtime.get("latestFreshObservationAt") or "").strip()
    latest_observed_at = str(runtime.get("latestObservedAt") or "").strip()
    fresh_window_empty = bool(sample_size <= 0)
    summary = (
        "Fresh runtime window is empty after dropping stale rows."
        if fresh_window_empty and stale_rows_dropped > 0
        else f"Fresh runtime window contains {sample_size} row(s)."
    )
    return {
        "kind": "me_anna_runtime_freshness_sample_v1",
        "available": True,
        "sourcePlanId": str(plan_id or "").strip() or "gate_snapshot",
        "sourceRunId": str(run_id or "").strip(),
        "sourceFinishedAt": str(finished_iso or "").strip(),
        "freshnessCutoffAt": str(runtime.get("freshnessCutoffAt") or "").strip(),
        "latestObservedAt": latest_observed_at,
        "latestFreshObservationAt": latest_fresh_observation_at,
        "staleThresholdMinutes": max(5, safe_int(FRESHNESS_STALE_MINUTES.get("runtime"), 20)),
        "sampleSize": sample_size,
        "staleRowsDropped": stale_rows_dropped,
        "freshWindowEmpty": fresh_window_empty,
        "summary": summary,
        "statePath": str(RUNTIME_FRESHNESS_SAMPLE_REL).replace("\\", "/"),
        "lastUpdatedAt": str(finished_iso or "").strip(),
    }


def build_runtime_freshness_sample_from_cycle(
    sensing_coverage_state: dict[str, Any],
    freshness_snapshot: dict[str, Any],
    *,
    source_plan_id: str,
    source_run_id: str,
    at_iso: str,
) -> dict[str, Any]:
    runtime_freshness = freshness_snapshot.get("runtime") if isinstance(freshness_snapshot.get("runtime"), dict) else {}
    last_seen_at = str(runtime_freshness.get("lastSeenAt") or "").strip()
    observed_at = str(at_iso or "").strip() or last_seen_at
    trailing_count = max(0, safe_int(sensing_coverage_state.get("runtimeCountWindow"), 0))
    sample_size = max(1 if observed_at else 0, trailing_count)
    fresh_window_empty = not bool(observed_at)
    summary = (
        "Runtime surface was observed in the current body cycle."
        if sample_size <= 1
        else f"Runtime surface was observed in the current body cycle with {sample_size} fresh observations in the active window."
    )
    return {
        "kind": "me_anna_runtime_freshness_sample_v1",
        "available": True,
        "sourcePlanId": str(source_plan_id or "").strip() or "body_loop_cycle",
        "sourceRunId": str(source_run_id or "").strip(),
        "sourceFinishedAt": str(at_iso or "").strip(),
        "freshnessCutoffAt": str(at_iso or "").strip(),
        "latestObservedAt": observed_at,
        "latestFreshObservationAt": observed_at,
        "staleThresholdMinutes": max(5, safe_int(FRESHNESS_STALE_MINUTES.get("runtime"), 20)),
        "sampleSize": sample_size,
        "staleRowsDropped": 0,
        "freshWindowEmpty": fresh_window_empty,
        "summary": summary,
        "statePath": str(RUNTIME_FRESHNESS_SAMPLE_REL).replace("\\", "/"),
        "lastUpdatedAt": str(at_iso or "").strip(),
    }


def persist_runtime_freshness_sample(workspace: pathlib.Path, sample: dict[str, Any] | None) -> None:
    if not isinstance(sample, dict) or not sample:
        return
    write_json(workspace / RUNTIME_FRESHNESS_SAMPLE_REL, sample)


def persist_body_loop_latest_sample(workspace: pathlib.Path, payload: dict[str, Any] | None) -> None:
    if not isinstance(payload, dict) or not payload:
        return
    latency = payload.get("latency") if isinstance(payload.get("latency"), dict) else {}
    plan = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
    body = payload.get("body") if isinstance(payload.get("body"), dict) else {}
    run = payload.get("run") if isinstance(payload.get("run"), dict) else {}
    sample = {
        "kind": "me_anna_body_loop_latest_sample_v1",
        "available": True,
        "status": str(payload.get("status") or "").strip(),
        "at": str(payload.get("at") or latency.get("persistFinishAt") or latency.get("toolFinishAt") or "").strip(),
        "startedAt": str(payload.get("startedAt") or latency.get("wakeAt") or "").strip(),
        "finishedAt": str(latency.get("persistFinishAt") or latency.get("toolFinishAt") or payload.get("at") or "").strip(),
        "nextDueAt": str(plan.get("nextDueAt") or body.get("nextOverallDueAt") or latency.get("nextWakeScheduledAt") or payload.get("nextEligibleAt") or "").strip(),
        "planId": str(plan.get("planId") or plan.get("plan_id") or payload.get("selectedPlanId") or "").strip(),
        "runStatus": str(run.get("status") or payload.get("status") or "").strip(),
        "summary": str(payload.get("message") or run.get("summary") or payload.get("summary") or "").strip()[:500],
        "sessionKey": str(payload.get("sessionKey") or "").strip(),
        "executionContext": BODY_CONTEXT,
        "lastUpdatedAt": str(latency.get("persistFinishAt") or payload.get("at") or to_iso(now_utc())).strip(),
        "statePath": str(BODY_LOOP_LATEST_SAMPLE_REL).replace("\\", "/"),
    }
    if not sample["at"]:
        sample["at"] = sample["lastUpdatedAt"]
    write_json(workspace / BODY_LOOP_LATEST_SAMPLE_REL, sample)


def default_budget_state(now: datetime) -> dict[str, Any]:
    day = now.date().isoformat()
    hour_start = now.replace(minute=0, second=0, microsecond=0)
    return {
        "limits": dict(DEFAULT_LIMITS),
        "executionHourStart": to_iso(hour_start),
        "executionsThisHour": 0,
        "executionPools": {
            "background": {"used": 0, "limit": DEFAULT_LIMITS["maxBackgroundExecutionsPerHour"], "lastConsumedAt": ""},
            "advisoryReadonly": {"used": 0, "limit": DEFAULT_LIMITS["maxAdvisoryReadonlyPerHour"], "lastConsumedAt": ""},
            "urgentGuardian": {"used": 0, "limit": DEFAULT_LIMITS["maxUrgentGuardianPerHour"], "lastConsumedAt": ""},
            "temporalIntentReconcile": {"used": 0, "limit": DEFAULT_LIMITS["maxTemporalIntentReconcilesPerHour"], "lastConsumedAt": ""},
            "wakeQueueConsume": {"used": 0, "limit": DEFAULT_LIMITS["maxWakeQueueConsumesPerHour"], "lastConsumedAt": ""},
            "healingCycle": {"used": 0, "limit": DEFAULT_LIMITS["maxHealingCyclesPerHour"], "lastConsumedAt": ""},
        },
        "reusedFreshEvidence": [],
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
    limits["maxBackgroundExecutionsPerHour"] = int(constitution.get("maxTicksPerHour", MAX_TICKS_PER_HOUR))
    limits["maxAdvisoryReadonlyPerHour"] = int(limits.get("maxAdvisoryReadonlyPerHour") or DEFAULT_LIMITS["maxAdvisoryReadonlyPerHour"])
    limits["maxUrgentGuardianPerHour"] = int(limits.get("maxUrgentGuardianPerHour") or DEFAULT_LIMITS["maxUrgentGuardianPerHour"])
    limits["maxTemporalIntentReconcilesPerHour"] = int(
        limits.get("maxTemporalIntentReconcilesPerHour") or DEFAULT_LIMITS["maxTemporalIntentReconcilesPerHour"]
    )
    limits["maxWakeQueueConsumesPerHour"] = int(
        limits.get("maxWakeQueueConsumesPerHour") or DEFAULT_LIMITS["maxWakeQueueConsumesPerHour"]
    )
    limits["maxHealingCyclesPerHour"] = int(
        limits.get("maxHealingCyclesPerHour") or DEFAULT_LIMITS["maxHealingCyclesPerHour"]
    )
    limits["maxExecutionsPerHour"] = (
        int(limits["maxBackgroundExecutionsPerHour"])
        + int(limits["maxAdvisoryReadonlyPerHour"])
        + int(limits["maxUrgentGuardianPerHour"])
        + int(limits["maxTemporalIntentReconcilesPerHour"])
        + int(limits["maxWakeQueueConsumesPerHour"])
        + int(limits["maxHealingCyclesPerHour"])
    )
    limits["maxPlanWritesPerDay"] = int(constitution.get("maxPlanWritesPerDay", MAX_PLAN_WRITES_PER_DAY))
    limits["maxWatcherAddsPerDay"] = int(constitution.get("maxWatcherAddsPerDay", MAX_WATCHER_ADDS_PER_DAY))
    out["limits"] = limits

    hour_start = parse_iso(str(out.get("executionHourStart") or ""))
    current_hour = now.replace(minute=0, second=0, microsecond=0)
    if not hour_start or hour_start < current_hour:
        out["executionHourStart"] = to_iso(current_hour)
        out["executionsThisHour"] = 0
        out["reusedFreshEvidence"] = []
        out["executionPools"] = {
            "background": {"used": 0, "limit": limits["maxBackgroundExecutionsPerHour"], "lastConsumedAt": ""},
            "advisoryReadonly": {"used": 0, "limit": limits["maxAdvisoryReadonlyPerHour"], "lastConsumedAt": ""},
            "urgentGuardian": {"used": 0, "limit": limits["maxUrgentGuardianPerHour"], "lastConsumedAt": ""},
            "temporalIntentReconcile": {"used": 0, "limit": limits["maxTemporalIntentReconcilesPerHour"], "lastConsumedAt": ""},
            "wakeQueueConsume": {"used": 0, "limit": limits["maxWakeQueueConsumesPerHour"], "lastConsumedAt": ""},
            "healingCycle": {"used": 0, "limit": limits["maxHealingCyclesPerHour"], "lastConsumedAt": ""},
        }

    pools = out.get("executionPools") if isinstance(out.get("executionPools"), dict) else {}
    if not pools:
        pools = {
            "background": {
                "used": max(0, safe_int(out.get("executionsThisHour"), 0)),
                "limit": limits["maxBackgroundExecutionsPerHour"],
                "lastConsumedAt": str(out.get("lastExecutionAt") or ""),
            },
            "advisoryReadonly": {"used": 0, "limit": limits["maxAdvisoryReadonlyPerHour"], "lastConsumedAt": ""},
            "urgentGuardian": {"used": 0, "limit": limits["maxUrgentGuardianPerHour"], "lastConsumedAt": ""},
            "temporalIntentReconcile": {"used": 0, "limit": limits["maxTemporalIntentReconcilesPerHour"], "lastConsumedAt": ""},
            "wakeQueueConsume": {"used": 0, "limit": limits["maxWakeQueueConsumesPerHour"], "lastConsumedAt": ""},
            "healingCycle": {"used": 0, "limit": limits["maxHealingCyclesPerHour"], "lastConsumedAt": ""},
        }
    out["executionPools"] = {
        "background": {
            "used": max(0, safe_int(((pools.get("background") or {}) if isinstance(pools.get("background"), dict) else {}).get("used"), 0)),
            "limit": max(
                int(limits["maxBackgroundExecutionsPerHour"]),
                max(1, safe_int(((pools.get("background") or {}) if isinstance(pools.get("background"), dict) else {}).get("limit"), limits["maxBackgroundExecutionsPerHour"])),
            ),
            "lastConsumedAt": str((((pools.get("background") or {}) if isinstance(pools.get("background"), dict) else {}).get("lastConsumedAt") or "")),
        },
        "advisoryReadonly": {
            "used": max(0, safe_int(((pools.get("advisoryReadonly") or {}) if isinstance(pools.get("advisoryReadonly"), dict) else {}).get("used"), 0)),
            "limit": max(
                int(limits["maxAdvisoryReadonlyPerHour"]),
                max(1, safe_int(((pools.get("advisoryReadonly") or {}) if isinstance(pools.get("advisoryReadonly"), dict) else {}).get("limit"), limits["maxAdvisoryReadonlyPerHour"])),
            ),
            "lastConsumedAt": str((((pools.get("advisoryReadonly") or {}) if isinstance(pools.get("advisoryReadonly"), dict) else {}).get("lastConsumedAt") or "")),
        },
        "urgentGuardian": {
            "used": max(0, safe_int(((pools.get("urgentGuardian") or {}) if isinstance(pools.get("urgentGuardian"), dict) else {}).get("used"), 0)),
            "limit": max(
                int(limits["maxUrgentGuardianPerHour"]),
                max(1, safe_int(((pools.get("urgentGuardian") or {}) if isinstance(pools.get("urgentGuardian"), dict) else {}).get("limit"), limits["maxUrgentGuardianPerHour"])),
            ),
            "lastConsumedAt": str((((pools.get("urgentGuardian") or {}) if isinstance(pools.get("urgentGuardian"), dict) else {}).get("lastConsumedAt") or "")),
        },
        "temporalIntentReconcile": {
            "used": max(0, safe_int(((pools.get("temporalIntentReconcile") or {}) if isinstance(pools.get("temporalIntentReconcile"), dict) else {}).get("used"), 0)),
            "limit": max(
                int(limits["maxTemporalIntentReconcilesPerHour"]),
                max(
                    1,
                    safe_int(
                        ((pools.get("temporalIntentReconcile") or {}) if isinstance(pools.get("temporalIntentReconcile"), dict) else {}).get("limit"),
                        limits["maxTemporalIntentReconcilesPerHour"],
                    ),
                ),
            ),
            "lastConsumedAt": str((((pools.get("temporalIntentReconcile") or {}) if isinstance(pools.get("temporalIntentReconcile"), dict) else {}).get("lastConsumedAt") or "")),
        },
        "wakeQueueConsume": {
            "used": max(0, safe_int(((pools.get("wakeQueueConsume") or {}) if isinstance(pools.get("wakeQueueConsume"), dict) else {}).get("used"), 0)),
            "limit": max(
                int(limits["maxWakeQueueConsumesPerHour"]),
                max(
                    1,
                    safe_int(
                        ((pools.get("wakeQueueConsume") or {}) if isinstance(pools.get("wakeQueueConsume"), dict) else {}).get("limit"),
                        limits["maxWakeQueueConsumesPerHour"],
                    ),
                ),
            ),
            "lastConsumedAt": str((((pools.get("wakeQueueConsume") or {}) if isinstance(pools.get("wakeQueueConsume"), dict) else {}).get("lastConsumedAt") or "")),
        },
        "healingCycle": {
            "used": max(0, safe_int(((pools.get("healingCycle") or {}) if isinstance(pools.get("healingCycle"), dict) else {}).get("used"), 0)),
            "limit": max(
                int(limits["maxHealingCyclesPerHour"]),
                max(
                    1,
                    safe_int(
                        ((pools.get("healingCycle") or {}) if isinstance(pools.get("healingCycle"), dict) else {}).get("limit"),
                        limits["maxHealingCyclesPerHour"],
                    ),
                ),
            ),
            "lastConsumedAt": str((((pools.get("healingCycle") or {}) if isinstance(pools.get("healingCycle"), dict) else {}).get("lastConsumedAt") or "")),
        },
    }
    out["reusedFreshEvidence"] = list(out.get("reusedFreshEvidence") or [])[:12]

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

    out["executionsThisHour"] = sum(
        max(0, safe_int(((pool or {}) if isinstance(pool, dict) else {}).get("used"), 0))
        for pool in out["executionPools"].values()
    )
    out["planWritesToday"] = max(0, safe_int(out.get("planWritesToday"), 0))
    out["experimentCountToday"] = max(0, safe_int(out.get("experimentCountToday"), 0))
    out["experimentMinutesToday"] = max(0.0, safe_float(out.get("experimentMinutesToday"), 0.0))
    out["adoptionAttemptsToday"] = max(0, safe_int(out.get("adoptionAttemptsToday"), 0))
    out["watcherAddsToday"] = max(0, safe_int(out.get("watcherAddsToday"), 0))
    return out


def default_latency_budget_state() -> dict[str, Any]:
    return {
        "targetMs": LATENCY_BUDGET_DEFAULT_TARGET_MS,
        "windowSize": LATENCY_BUDGET_DEFAULT_WINDOW_SIZE,
        "recentWakeToPersistMs": [],
        "rollingP95Ms": 0.0,
        "breachStreak": 0,
        "lastBreachAt": "",
        "earlyAttentionCyclesRemaining": 0,
        "lastUpdatedAt": "",
    }


def normalize_latency_budget_state(raw: dict[str, Any]) -> dict[str, Any]:
    out = default_latency_budget_state()
    out.update(raw or {})
    out["targetMs"] = max(1000, safe_int(out.get("targetMs"), LATENCY_BUDGET_DEFAULT_TARGET_MS))
    out["windowSize"] = max(4, min(48, safe_int(out.get("windowSize"), LATENCY_BUDGET_DEFAULT_WINDOW_SIZE)))

    recent_raw = list(out.get("recentWakeToPersistMs") or [])
    recent: list[int] = []
    for item in recent_raw:
        value = safe_int(item, 0)
        if value > 0:
            recent.append(value)
    out["recentWakeToPersistMs"] = recent[-out["windowSize"] :]

    out["rollingP95Ms"] = max(0.0, safe_float(out.get("rollingP95Ms"), 0.0))
    out["breachStreak"] = max(0, safe_int(out.get("breachStreak"), 0))
    out["earlyAttentionCyclesRemaining"] = max(0, safe_int(out.get("earlyAttentionCyclesRemaining"), 0))

    breach_at = str(out.get("lastBreachAt") or "").strip()
    out["lastBreachAt"] = breach_at if parse_iso(breach_at) else ""
    out["lastUpdatedAt"] = str(out.get("lastUpdatedAt") or "").strip()
    return out


def apply_latency_budget_state(state: dict[str, Any], *, observed_ms: int, now_iso: str) -> tuple[dict[str, Any], dict[str, Any]]:
    out = normalize_latency_budget_state(state)
    observed = max(0, safe_int(observed_ms, 0))
    target_ms = max(1000, safe_int(out.get("targetMs"), LATENCY_BUDGET_DEFAULT_TARGET_MS))
    window_size = max(4, min(48, safe_int(out.get("windowSize"), LATENCY_BUDGET_DEFAULT_WINDOW_SIZE)))

    recent = list(out.get("recentWakeToPersistMs") or [])
    if observed > 0:
        recent.append(observed)
    recent = [max(0, safe_int(item, 0)) for item in recent if safe_int(item, 0) > 0][-window_size:]

    rolling_p95 = round(percentile([float(item) for item in recent], 0.95), 3) if recent else 0.0
    current_breach = observed > target_ms if observed > 0 else False
    rolling_breach = rolling_p95 > float(target_ms) if recent else False
    breach = current_breach or rolling_breach if observed > 0 else False

    breach_streak = max(0, safe_int(out.get("breachStreak"), 0))
    if breach:
        breach_streak += 1
    else:
        breach_streak = 0

    early_cycles = max(0, safe_int(out.get("earlyAttentionCyclesRemaining"), 0))
    if breach_streak >= LATENCY_BUDGET_BREACH_STREAK_THRESHOLD:
        early_cycles = max(early_cycles, LATENCY_BUDGET_EARLY_ATTENTION_CYCLES)
    elif early_cycles > 0:
        early_cycles -= 1

    out["targetMs"] = target_ms
    out["windowSize"] = window_size
    out["recentWakeToPersistMs"] = recent
    out["rollingP95Ms"] = rolling_p95
    out["breachStreak"] = breach_streak
    out["lastBreachAt"] = now_iso if breach else str(out.get("lastBreachAt") or "")
    out["earlyAttentionCyclesRemaining"] = early_cycles
    out["lastUpdatedAt"] = now_iso

    snapshot = {
        "targetMs": target_ms,
        "windowSize": window_size,
        "recentSampleCount": len(recent),
        "latestWakeToPersistMs": observed,
        "rollingP95Ms": rolling_p95,
        "breach": bool(breach),
        "currentBreach": bool(current_breach),
        "rollingBreach": bool(rolling_breach),
        "breachStreak": breach_streak,
        "lastBreachAt": str(out.get("lastBreachAt") or ""),
        "earlyAttentionCyclesRemaining": early_cycles,
        "earlyAttentionActive": early_cycles > 0,
        "earlyAttentionSleepCapSeconds": LATENCY_BUDGET_EARLY_ATTENTION_SLEEP_CAP_SECONDS,
        "breachStreakThreshold": LATENCY_BUDGET_BREACH_STREAK_THRESHOLD,
    }
    return out, snapshot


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


def default_rate_limit_state() -> dict[str, Any]:
    return {
        "rateLimitStreak": 0,
        "lastRateLimitAt": "",
        "backoffMultiplier": 1,
        "nextRetryAt": "",
    }


def default_sensing_coverage_state(now: datetime) -> dict[str, Any]:
    hour = now.replace(minute=0, second=0, microsecond=0)
    return {
        "day": now.date().isoformat(),
        "windowStart": to_iso(hour),
        "windowMinutes": 60,
        "runtimeCountDay": 0,
        "integrityCountDay": 0,
        "runtimeCountWindow": 0,
        "integrityCountWindow": 0,
        "runtimeLastSeenAt": "",
        "integrityLastSeenAt": "",
        "lastUpdatedAt": "",
    }


def normalize_sensing_coverage_state(raw: dict[str, Any], now: datetime) -> dict[str, Any]:
    out = default_sensing_coverage_state(now)
    out.update(raw or {})

    day = now.date().isoformat()
    if str(out.get("day") or "") != day:
        out["day"] = day
        out["runtimeCountDay"] = 0
        out["integrityCountDay"] = 0

    window_start = parse_iso(str(out.get("windowStart") or ""))
    current_hour = now.replace(minute=0, second=0, microsecond=0)
    if not window_start or window_start < current_hour:
        out["windowStart"] = to_iso(current_hour)
        out["runtimeCountWindow"] = 0
        out["integrityCountWindow"] = 0

    for key in (
        "runtimeCountDay",
        "integrityCountDay",
        "runtimeCountWindow",
        "integrityCountWindow",
    ):
        out[key] = max(0, safe_int(out.get(key), 0))

    for key in ("runtimeLastSeenAt", "integrityLastSeenAt"):
        value = str(out.get(key) or "").strip()
        out[key] = value if parse_iso(value) else ""

    out["windowMinutes"] = 60
    return out


def apply_sensing_coverage_counts(
    state: dict[str, Any],
    *,
    runtime_seen: bool,
    integrity_seen: bool,
    at_iso: str,
) -> dict[str, Any]:
    out = dict(state)
    if runtime_seen:
        out["runtimeCountDay"] = safe_int(out.get("runtimeCountDay"), 0) + 1
        out["runtimeCountWindow"] = safe_int(out.get("runtimeCountWindow"), 0) + 1
        out["runtimeLastSeenAt"] = at_iso
    if integrity_seen:
        out["integrityCountDay"] = safe_int(out.get("integrityCountDay"), 0) + 1
        out["integrityCountWindow"] = safe_int(out.get("integrityCountWindow"), 0) + 1
        out["integrityLastSeenAt"] = at_iso
    out["lastUpdatedAt"] = at_iso
    return out


def default_sensing_freshness_state() -> dict[str, Any]:
    return {
        "runtimeLastAt": "",
        "integrityLastAt": "",
        "thresholdSeconds": 300,
        "lastUpdatedAt": "",
    }


def normalize_sensing_freshness_state(raw: dict[str, Any]) -> dict[str, Any]:
    out = default_sensing_freshness_state()
    out.update(raw or {})
    out["thresholdSeconds"] = max(60, min(3600, safe_int(out.get("thresholdSeconds"), 300)))
    return out


def apply_sensing_freshness(
    state: dict[str, Any],
    *,
    runtime_seen: bool,
    integrity_seen: bool,
    at_iso: str,
) -> dict[str, Any]:
    out = dict(state)
    if runtime_seen:
        out["runtimeLastAt"] = at_iso
    if integrity_seen:
        out["integrityLastAt"] = at_iso
    out["lastUpdatedAt"] = at_iso
    return out


def freshness_view(state: dict[str, Any], now_iso: str) -> dict[str, Any]:
    now_dt = parse_iso(now_iso) or now_utc()
    threshold = max(60, safe_int(state.get("thresholdSeconds"), 300))

    def build(last_key: str) -> dict[str, Any]:
        last_iso = str(state.get(last_key) or "")
        last_dt = parse_iso(last_iso)
        if not last_dt:
            return {"ageSeconds": -1, "stale": True}
        age = max(0, int((now_dt - last_dt).total_seconds()))
        return {"ageSeconds": age, "stale": age > threshold}

    runtime = build("runtimeLastAt")
    integrity = build("integrityLastAt")
    any_stale = bool(runtime.get("stale") or integrity.get("stale"))

    return {
        "thresholdSeconds": threshold,
        "runtime": runtime,
        "integrity": integrity,
        "anyStale": any_stale,
        "wakeBiasRequired": any_stale,
    }


def build_surface_freshness_metrics(
    sensing_coverage_state: dict[str, Any],
    *,
    at_dt: datetime,
    strong_signals: list[str] | None = None,
) -> dict[str, Any]:
    signals = {str(item or "").strip() for item in list(strong_signals or []) if str(item or "").strip()}
    freshness: dict[str, Any] = {}

    for surface in ("runtime", "integrity"):
        last_seen_raw = str(sensing_coverage_state.get(f"{surface}LastSeenAt") or "").strip()
        last_seen_dt = parse_iso(last_seen_raw)
        age_seconds = None if last_seen_dt is None else max(0.0, (at_dt - last_seen_dt).total_seconds())
        age_minutes = None if age_seconds is None else round(age_seconds / 60.0, 3)
        stale_threshold_minutes = max(1, safe_int(FRESHNESS_STALE_MINUTES.get(surface), 30))
        stale = bool(age_minutes is None or age_minutes >= float(stale_threshold_minutes))
        anomalous = bool(signals.intersection(SURFACE_SIGNAL_MAP.get(surface, set())))
        freshness[surface] = {
            "lastSeenAt": last_seen_raw if last_seen_dt else "",
            "ageMinutes": age_minutes,
            "staleThresholdMinutes": stale_threshold_minutes,
            "stale": stale,
            "anomalous": anomalous,
        }

    freshness["wakeBiasRequired"] = any(
        bool((freshness.get(surface) or {}).get("stale")) or bool((freshness.get(surface) or {}).get("anomalous"))
        for surface in ("runtime", "integrity")
    )
    return freshness


def default_sensing_fusion_state() -> dict[str, Any]:
    return {
        "lastHealthScore": 0,
        "lastUrgency": "",
        "lastUpdatedAt": "",
        "starvationStreakBySurface": {"runtime": 0, "integrity": 0},
        "lastForcedAttentionAt": "",
    }


def normalize_sensing_fusion_state(raw: dict[str, Any]) -> dict[str, Any]:
    out = default_sensing_fusion_state()
    out.update(raw or {})
    out["lastHealthScore"] = max(0, min(100, safe_int(out.get("lastHealthScore"), 0)))
    out["lastUrgency"] = str(out.get("lastUrgency") or "").strip().lower()
    out["lastUpdatedAt"] = str(out.get("lastUpdatedAt") or "") if parse_iso(str(out.get("lastUpdatedAt") or "")) else ""
    streaks = dict(out.get("starvationStreakBySurface") or {})
    out["starvationStreakBySurface"] = {
        "runtime": max(0, safe_int(streaks.get("runtime"), 0)),
        "integrity": max(0, safe_int(streaks.get("integrity"), 0)),
    }
    forced_at = str(out.get("lastForcedAttentionAt") or "").strip()
    out["lastForcedAttentionAt"] = forced_at if parse_iso(forced_at) else ""
    return out


def build_sensing_fusion_snapshot(
    sensing_coverage_state: dict[str, Any],
    freshness_snapshot: dict[str, Any],
    *,
    strong_signals: list[str] | None = None,
    previous_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    surfaces = ("runtime", "integrity")
    stale_surfaces = [surface for surface in surfaces if bool((freshness_snapshot.get(surface) or {}).get("stale"))]
    anomalous_surfaces = [surface for surface in surfaces if bool((freshness_snapshot.get(surface) or {}).get("anomalous"))]

    coverage_window_by_surface = {
        surface: max(0, safe_int(sensing_coverage_state.get(f"{surface}CountWindow"), 0)) for surface in surfaces
    }
    coverage_window_total = sum(coverage_window_by_surface.values())
    signal_count = len(dedupe_strings(list(strong_signals or [])))

    min_coverage = min(coverage_window_by_surface.values()) if coverage_window_by_surface else 0
    max_coverage = max(coverage_window_by_surface.values()) if coverage_window_by_surface else 0
    coverage_imbalance = max(0, max_coverage - min_coverage)
    coverage_skewed = coverage_window_total > 0 and coverage_imbalance >= 3

    coverage_share_by_surface: dict[str, float] = {}
    for surface in surfaces:
        count = max(0, safe_int(coverage_window_by_surface.get(surface), 0))
        share = (float(count) / float(coverage_window_total)) if coverage_window_total > 0 else 0.0
        coverage_share_by_surface[surface] = round(share, 4)
    starvation_surfaces = [
        surface
        for surface in surfaces
        if coverage_window_total >= len(surfaces) and safe_float(coverage_share_by_surface.get(surface), 0.0) < 0.2
    ]

    prev = normalize_sensing_fusion_state(previous_state or {})
    prev_streaks = dict(prev.get("starvationStreakBySurface") or {})

    starvation_age_by_surface: dict[str, float | None] = {}
    starvation_threshold_by_surface: dict[str, int] = {}
    starvation_streak_by_surface: dict[str, int] = {}
    starvation_forced_attention_surfaces: list[str] = []
    age_starvation_surfaces: list[str] = []

    for surface in surfaces:
        surface_freshness = dict(freshness_snapshot.get(surface) or {})
        age_minutes_raw = surface_freshness.get("ageMinutes")
        age_minutes = safe_float(age_minutes_raw, -1.0)
        age_minutes_value = None if age_minutes < 0 else round(age_minutes, 3)
        starvation_age_by_surface[surface] = age_minutes_value

        threshold = max(30, safe_int(STARVATION_FORCE_AGE_MINUTES.get(surface), 120))
        starvation_threshold_by_surface[surface] = threshold

        stale = bool(surface_freshness.get("stale"))
        age_starved = age_minutes_value is not None and age_minutes_value >= float(threshold)
        if age_starved:
            age_starvation_surfaces.append(surface)

        coverage_starved = surface in starvation_surfaces
        starved_now = bool(stale and (age_starved or coverage_starved))
        streak = (max(0, safe_int(prev_streaks.get(surface), 0)) + 1) if starved_now else 0
        starvation_streak_by_surface[surface] = streak

        if age_starved and streak >= STARVATION_FORCE_STREAK:
            starvation_forced_attention_surfaces.append(surface)

    starvation_forced_attention = bool(starvation_forced_attention_surfaces)
    dominant_surface = max(coverage_window_by_surface.items(), key=lambda item: item[1])[0] if coverage_window_by_surface else ""

    health_score = 100
    health_score -= min(60, len(stale_surfaces) * 20)
    health_score -= min(30, len(anomalous_surfaces) * 10)
    health_score -= min(10, signal_count)
    if coverage_skewed:
        health_score -= min(10, coverage_imbalance)
    if starvation_surfaces:
        health_score -= min(6, len(starvation_surfaces) * 2)

    mixed_signal_axes = 0
    mixed_signal_axes += 1 if stale_surfaces else 0
    mixed_signal_axes += 1 if anomalous_surfaces else 0
    mixed_signal_axes += 1 if signal_count > 0 else 0
    mixed_signal_axes += 1 if coverage_skewed else 0
    mixed_signal_axes += 1 if starvation_surfaces or age_starvation_surfaces else 0
    mixed_signal_penalty = min(12, max(0, mixed_signal_axes - 2) * 4)
    health_score -= mixed_signal_penalty

    starvation_forced_penalty = min(8, len(starvation_forced_attention_surfaces) * 4)
    health_score -= starvation_forced_penalty
    health_score = max(0, min(100, health_score))

    urgency = "high" if health_score <= 55 else "medium" if health_score <= 80 else "low"
    wake_bias_required = bool(stale_surfaces or anomalous_surfaces or starvation_forced_attention)

    health_delta = health_score - safe_int(prev.get("lastHealthScore"), health_score)
    urgency_rank = {"low": 0, "medium": 1, "high": 2}
    urgency_escalated = urgency_rank.get(urgency, 0) > urgency_rank.get(str(prev.get("lastUrgency") or ""), 0)

    return {
        "healthScore": health_score,
        "healthDelta": health_delta,
        "healthImproving": health_delta > 0,
        "urgencyEscalated": urgency_escalated,
        "coverageWindowTotal": coverage_window_total,
        "coverageWindowBySurface": coverage_window_by_surface,
        "coverageShareBySurface": coverage_share_by_surface,
        "coverageImbalance": coverage_imbalance,
        "coverageSkewed": coverage_skewed,
        "starvationSurfaces": starvation_surfaces,
        "ageStarvationSurfaces": age_starvation_surfaces,
        "starvationAgeMinutesBySurface": starvation_age_by_surface,
        "starvationThresholdMinutesBySurface": starvation_threshold_by_surface,
        "starvationStreakBySurface": starvation_streak_by_surface,
        "starvationForcedAttention": starvation_forced_attention,
        "starvationForcedAttentionSurfaces": starvation_forced_attention_surfaces,
        "dominantSurface": dominant_surface,
        "staleSurfaces": stale_surfaces,
        "anomalousSurfaces": anomalous_surfaces,
        "signalCount": signal_count,
        "mixedSignalAxes": mixed_signal_axes,
        "mixedSignalPenalty": mixed_signal_penalty,
        "starvationForcedPenalty": starvation_forced_penalty,
        "urgency": urgency,
        "wakeBiasRequired": wake_bias_required,
    }


def derive_wake_priority_hint(sensing_fusion_snapshot: dict[str, Any], strong_signals: list[str] | None = None) -> str:
    fusion_urgency = str(sensing_fusion_snapshot.get("urgency") or "").strip().lower()
    coverage_skewed = bool(sensing_fusion_snapshot.get("coverageSkewed"))
    starvation_forced_attention = bool(sensing_fusion_snapshot.get("starvationForcedAttention"))
    if (
        bool(sensing_fusion_snapshot.get("wakeBiasRequired"))
        or bool(strong_signals)
        or fusion_urgency == "high"
        or coverage_skewed
        or starvation_forced_attention
    ):
        return "elevated"
    return "normal"


def normalize_rate_limit_state(raw: dict[str, Any]) -> dict[str, Any]:
    out = default_rate_limit_state()
    out.update(raw or {})
    out["rateLimitStreak"] = max(0, safe_int(out.get("rateLimitStreak"), 0))
    out["backoffMultiplier"] = max(1, safe_int(out.get("backoffMultiplier"), 1))

    last_at = str(out.get("lastRateLimitAt") or "").strip()
    next_retry = str(out.get("nextRetryAt") or "").strip()
    out["lastRateLimitAt"] = last_at if parse_iso(last_at) else ""
    out["nextRetryAt"] = next_retry if parse_iso(next_retry) else ""
    return out


def rate_limit_jitter_seconds(seed: str, max_seconds: int = MAX_RATE_LIMIT_JITTER_SECONDS) -> int:
    cap = max(0, int(max_seconds))
    if cap <= 0:
        return 0
    digest = hashlib.sha256(seed.encode("utf-8", errors="ignore")).hexdigest()
    return int(digest[:8], 16) % (cap + 1)


def update_rate_limit_state(
    raw_state: dict[str, Any],
    *,
    event_at_iso: str,
    now_iso: str,
) -> dict[str, Any]:
    state = normalize_rate_limit_state(raw_state)
    now_dt = parse_iso(now_iso) or now_utc()
    event_dt = parse_iso(event_at_iso) or now_dt

    prev_last_dt = parse_iso(str(state.get("lastRateLimitAt") or ""))
    is_new_event = prev_last_dt is None or event_dt > prev_last_dt

    streak = max(0, safe_int(state.get("rateLimitStreak"), 0))
    if is_new_event:
        streak += 1
    else:
        streak = max(1, streak)

    step = min(max(1, streak), len(RATE_LIMIT_BACKOFF_MINUTES))
    base_minutes = int(RATE_LIMIT_BACKOFF_MINUTES[step - 1])
    jitter = rate_limit_jitter_seconds(f"{to_iso(event_dt)}:{streak}:{now_iso}")
    candidate_next = now_dt + timedelta(minutes=base_minutes, seconds=jitter)

    existing_next = parse_iso(str(state.get("nextRetryAt") or ""))
    if not is_new_event and existing_next and existing_next > now_dt:
        candidate_next = existing_next
        step = max(step, max(1, safe_int(state.get("backoffMultiplier"), 1)))
        streak = max(streak, max(1, safe_int(state.get("rateLimitStreak"), 1)))

    state["rateLimitStreak"] = streak
    state["lastRateLimitAt"] = to_iso(event_dt)
    state["backoffMultiplier"] = step
    state["nextRetryAt"] = to_iso(candidate_next)
    return state


def cool_rate_limit_state(raw_state: dict[str, Any], *, now_iso: str, has_rate_limit: bool) -> dict[str, Any]:
    state = normalize_rate_limit_state(raw_state)
    if has_rate_limit:
        return state

    next_retry_dt = parse_iso(str(state.get("nextRetryAt") or ""))
    now_dt = parse_iso(now_iso) or now_utc()
    if not next_retry_dt or next_retry_dt > now_dt:
        return state

    state["rateLimitStreak"] = 0
    state["backoffMultiplier"] = 1
    state["nextRetryAt"] = ""
    return state


def rate_limit_pause_window(raw_state: dict[str, Any], *, now_iso: str) -> tuple[bool, str]:
    state = normalize_rate_limit_state(raw_state)
    next_retry_at = str(state.get("nextRetryAt") or "").strip()
    next_retry_dt = parse_iso(next_retry_at)
    now_dt = parse_iso(now_iso) or now_utc()
    if not next_retry_dt or next_retry_dt <= now_dt:
        return False, ""
    return True, next_retry_at


def should_defer_plan_for_api_budget(
    plan: dict[str, Any], *, now_iso: str, rate_limit_state: dict[str, Any]
) -> tuple[bool, str]:
    pause_active, retry_at = rate_limit_pause_window(rate_limit_state, now_iso=now_iso)
    if not pause_active:
        return False, ""

    plan_id = str(plan.get("plan_id") or "").strip()
    if plan_id in API_RATE_LIMIT_ALLOWLIST_PLAN_IDS:
        return False, retry_at
    return True, retry_at


def rate_limit_event_at_from_result(result_payload: dict[str, Any], default_iso: str) -> str:
    runtime_raw = result_payload.get("runtime")
    runtime = runtime_raw if isinstance(runtime_raw, dict) else {}
    runtime_event_at = str(runtime.get("apiBudgetRateLimitLastAt") or "").strip()
    if parse_iso(runtime_event_at):
        return runtime_event_at

    return default_iso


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
    if str(row["status"] or "") != status:
        changed = True
    if not changed:
        return False

    cur.execute(
        """
        UPDATE future_plans
        SET kind = ?, recurrence = ?, priority = ?, payload_json = ?,
            status = ?,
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
    for retired_id in RETIRED_PLAN_IDS:
        cur.execute("DELETE FROM future_plans WHERE plan_id = ?;", (retired_id,))
        if safe_int(cur.rowcount, 0) > 0:
            writes += 1
    return writes
def pick_plan(cur: sqlite3.Cursor, now_iso: str, forced_plan_id: str) -> dict[str, Any] | None:
    if forced_plan_id:
        cur.execute(f"{PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (forced_plan_id,))
        return row_to_plan(cur.fetchone())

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


def ensure_alive_plan(cur: sqlite3.Cursor, now_iso: str) -> int:
    cur.execute("SELECT COUNT(*) FROM future_plans WHERE status = 'active';")
    active = safe_int((cur.fetchone() or [0])[0], 0)
    if active > 0:
        return 0

    anchor = parse_iso(now_iso) or now_utc()
    writes = 0

    heartbeat_due = to_iso(anchor + timedelta(minutes=60))
    if schedule_plan(cur, "heartbeat_check", due_at=heartbeat_due, now_iso=now_iso, status="active"):
        writes += 1

    internal_due = to_iso(anchor + timedelta(minutes=65))
    if schedule_plan(cur, "internal_voice_tick", due_at=internal_due, now_iso=now_iso, status="active"):
        writes += 1

    return writes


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

    pool_name = execution_pool_name_for_plan(plan)
    limit_key = EXECUTION_POOL_LIMIT_KEYS.get(pool_name, "maxBackgroundExecutionsPerHour")
    reason_suffix = EXECUTION_POOL_REASON_SUFFIX.get(pool_name, "background")
    pools = budget.get("executionPools") if isinstance(budget.get("executionPools"), dict) else {}
    pool = pools.get(pool_name) if isinstance(pools.get(pool_name), dict) else {}
    max_exec = max(
        1,
        safe_int(
            pool.get("limit"),
            safe_int(limits.get(limit_key), DEFAULT_LIMITS.get(limit_key, DEFAULT_LIMITS["maxBackgroundExecutionsPerHour"])),
        ),
    )
    if safe_int(pool.get("used"), 0) >= max_exec:
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        return False, f"execution_budget_exceeded:{reason_suffix}", to_iso(next_hour)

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


def due_operator_visible_message_count(workspace: pathlib.Path, *, now_iso_text: str) -> int:
    db_path = workspace / "brain" / "_state" / "brain.db"
    if not db_path.exists():
        return 0
    try:
        conn = sqlite3.connect(db_path, timeout=BODY_DB_TIMEOUT_SECONDS)
        try:
            row = conn.execute(
                """
                SELECT COUNT(*) FROM operator_messages
                WHERE status = 'pending'
                  AND visibility_class = 'operator_visible'
                  AND channel = 'telegram'
                  AND (deliver_after IS NULL OR deliver_after = '' OR deliver_after <= ?);
                """,
                (now_iso_text,),
            ).fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return 0
    return max(0, safe_int((row or [0])[0], 0))


def next_explicit_operator_outbound_action_due_at(workspace: pathlib.Path, *, now: datetime) -> str:
    state = load_json(workspace / "brain" / "_state" / "lifecycle" / "outbound-action-state.json") or {}
    actions = state.get("actions") if isinstance(state, dict) and isinstance(state.get("actions"), list) else []
    candidates: list[datetime] = []
    for item in actions:
        if not isinstance(item, dict):
            continue
        if str(item.get("actionKind") or "").strip() != "timed_commitment":
            continue
        if str(item.get("originClass") or "").strip() != "operator":
            continue
        if str(item.get("visibilityClass") or "").strip() != "operator_visible":
            continue
        if str(item.get("state") or "").strip() in {"sent", "expired", "cancelled", "failed"}:
            continue
        desired = max(1, safe_int(item.get("desiredDispatchCount"), 1))
        completed = max(0, safe_int(item.get("completedDispatchCount"), 0))
        if completed >= desired:
            continue
        not_before = parse_iso(str(item.get("notBefore") or ""))
        if not_before is None:
            continue
        due_by = parse_iso(str(item.get("dueBy") or ""))
        packet = item.get("deferredTaskPacket") if isinstance(item.get("deferredTaskPacket"), dict) else {}
        is_live_turn = (
            str(item.get("laneClass") or "").strip() == "live_turn"
            or str(packet.get("executorKey") or "").strip() == "main_ctl_deferred_turn"
            or str(packet.get("taskClass") or "").strip() == "deferred_live_turn_due_task"
        )
        grace_expires_at = parse_iso(str(item.get("graceExpiresAt") or "")) if is_live_turn else None
        effective_expiry = grace_expires_at if grace_expires_at is not None else due_by
        if effective_expiry is not None and now > effective_expiry:
            continue
        candidates.append(not_before)
    if not candidates:
        return ""
    return to_iso(min(candidates))


def due_explicit_operator_outbound_action_count(workspace: pathlib.Path, *, now: datetime) -> int:
    next_due = parse_iso(next_explicit_operator_outbound_action_due_at(workspace, now=now))
    if next_due is None or next_due > now:
        return 0
    return 1


def urgent_plan_budget_exemption_reason(
    workspace: pathlib.Path,
    plan: dict[str, Any],
    *,
    now: datetime,
) -> str:
    kind = LEGACY_KIND_ALIASES.get(str(plan.get("kind") or ""), str(plan.get("kind") or ""))
    if kind == "temporal_intent_reconcile":
        should_run, _awareness, gate_reason, _gated_due = temporal_reconcile_gate(workspace)
        due_actions = due_explicit_operator_outbound_action_count(workspace, now=now)
        if should_run and due_actions > 0:
            return f"urgent_temporal_reconcile:{gate_reason}:operator_outbound_due"
        return ""
    if kind == "operator_message_delivery_sweep" and due_operator_visible_message_count(workspace, now_iso_text=to_iso(now)) > 0:
        return "operator_visible_message_due"
    return ""


def apply_execution_budget(budget: dict[str, Any], plan: dict[str, Any]) -> None:
    kind = str(plan.get("kind") or "")
    payload = dict(plan.get("payload") or {})
    pool_name = execution_pool_name_for_plan(plan)
    limit_key = EXECUTION_POOL_LIMIT_KEYS.get(pool_name, "maxBackgroundExecutionsPerHour")
    pools = budget.get("executionPools") if isinstance(budget.get("executionPools"), dict) else {}
    pool = pools.get(pool_name) if isinstance(pools.get(pool_name), dict) else {}
    pool["used"] = safe_int(pool.get("used"), 0) + 1
    pool["limit"] = max(
        1,
        safe_int(pool.get("limit"), safe_int((budget.get("limits") or {}).get(limit_key), DEFAULT_LIMITS.get(limit_key, 1))),
    )
    pool["lastConsumedAt"] = to_iso(now_utc())
    pools[pool_name] = pool
    budget["executionPools"] = pools
    budget["executionsThisHour"] = sum(
        max(0, safe_int(((pool or {}) if isinstance(pool, dict) else {}).get("used"), 0))
        for pool in pools.values()
    )

    if kind in EXPERIMENT_PLAN_KINDS:
        budget["experimentCountToday"] = safe_int(budget.get("experimentCountToday"), 0) + 1
        budget["experimentMinutesToday"] = safe_float(budget.get("experimentMinutesToday"), 0.0) + float(
            max(1, safe_int(payload.get("estimatedMinutes"), 10))
        )

    if kind in MUTATION_PLAN_KINDS:
        budget["adoptionAttemptsToday"] = safe_int(budget.get("adoptionAttemptsToday"), 0) + 1


def refresh_controller_sleep_snapshot(
    workspace: pathlib.Path,
    conn: sqlite3.Connection,
    *,
    quiescence_state: dict[str, Any],
    budget_state: dict[str, Any],
    latency_budget_state: dict[str, Any],
    rate_limit_state: dict[str, Any],
) -> dict[str, Any]:
    try:
        import me_anna_ctl
    except Exception as exc:
        return {
            "available": False,
            "sleeping": False,
            "currentPosture": "",
            "operatorActivityState": {},
            "metabolismState": {},
            "summary": f"controller_sleep_refresh_import_failed:{exc}",
        }

    try:
        policy = me_anna_ctl.load_policy(workspace)
        try:
            runtime = me_anna_ctl.load_runtime_state(conn, policy)
        except Exception:
            runtime = me_anna_ctl.default_runtime_state(policy)
        runtime = me_anna_ctl.refresh_posture_blink_runtime(
            workspace,
            runtime,
            persist=True,
            body_runtime_context={
                "quiescence": quiescence_state,
                "budgets": budget_state,
                "latencyBudget": latency_budget_state,
                "rateLimit": rate_limit_state,
            },
        )
    except Exception as exc:
        return {
            "available": False,
            "sleeping": False,
            "currentPosture": "",
            "operatorActivityState": {},
            "metabolismState": {},
            "summary": f"controller_sleep_refresh_failed:{exc}",
        }

    posture_state = runtime.get("postureState") if isinstance(runtime.get("postureState"), dict) else {}
    operator_activity = runtime.get("operatorActivityState") if isinstance(runtime.get("operatorActivityState"), dict) else {}
    metabolism_state = runtime.get("metabolismState") if isinstance(runtime.get("metabolismState"), dict) else {}
    current_posture = str(posture_state.get("currentPosture") or "").strip().lower()
    return {
        "available": bool(posture_state),
        "sleeping": current_posture == "sleep_hibernating",
        "currentPosture": current_posture,
        "operatorActivityState": operator_activity,
        "metabolismState": metabolism_state,
        "summary": str(posture_state.get("summary") or ""),
    }


def reconcile_sleep_plan_cadence(
    cur: sqlite3.Cursor,
    *,
    now_iso: str,
    sleep_snapshot: dict[str, Any],
) -> int:
    sleeping = bool(sleep_snapshot.get("sleeping"))
    writes = 0
    now_dt = parse_iso(now_iso) or now_utc()
    deep_due_at = to_iso(now_dt + timedelta(hours=4))

    for plan_id in sorted(SLEEP_SENTINEL_PLAN_IDS | SLEEP_DEEP_STRETCHED_PLAN_IDS | SLEEP_SUPPRESSED_PLAN_IDS):
        cur.execute(f"{PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (plan_id,))
        row = cur.fetchone()
        plan = row_to_plan(row)
        if not plan or str(plan.get("status") or "").strip().lower() != "active":
            continue
        current_due_dt = parse_iso(str(plan.get("due_at") or ""))
        current_recurrence = str(plan.get("recurrence") or "").strip().lower()
        payload = dict(plan.get("payload") or {})
        default_def = DEFAULT_PLAN_DEF_BY_ID.get(plan_id) or {}
        default_recurrence = str(default_def.get("recurrence") or current_recurrence or "hourly")

        if sleeping and plan_id in SLEEP_SENTINEL_PLAN_IDS:
            sentinel_minutes = recurrence_minutes(default_recurrence) or 60
            sentinel_due_at = to_iso(now_dt + timedelta(minutes=max(15, sentinel_minutes)))
            if (
                current_recurrence != default_recurrence
                or current_due_dt is None
                or current_due_dt > (parse_iso(sentinel_due_at) or now_dt)
                or bool(payload.get(SLEEP_DEFER_PAYLOAD_FLAG))
            ):
                if schedule_plan(
                    cur,
                    plan_id,
                    due_at=sentinel_due_at,
                    now_iso=now_iso,
                    status="active",
                    recurrence=default_recurrence,
                    payload_patch={SLEEP_DEFER_PAYLOAD_FLAG: False},
                ):
                    writes += 1
            continue

        if sleeping and plan_id in SLEEP_DEEP_STRETCHED_PLAN_IDS:
            if current_recurrence != SLEEP_DEEP_RECURRENCE or current_due_dt is None or current_due_dt <= now_dt:
                if schedule_plan(
                    cur,
                    plan_id,
                    due_at=deep_due_at,
                    now_iso=now_iso,
                    status="active",
                    recurrence=SLEEP_DEEP_RECURRENCE,
                ):
                    writes += 1
            continue

        if sleeping and plan_id in SLEEP_SUPPRESSED_PLAN_IDS:
            if (
                current_due_dt is None
                or current_due_dt <= now_dt
                or not bool(payload.get(SLEEP_DEFER_PAYLOAD_FLAG))
            ):
                if schedule_plan(
                    cur,
                    plan_id,
                    due_at=deep_due_at,
                    now_iso=now_iso,
                    status="active",
                    payload_patch={SLEEP_DEFER_PAYLOAD_FLAG: True},
                ):
                    writes += 1
            continue

        if (not sleeping) and plan_id in SLEEP_DEEP_STRETCHED_PLAN_IDS:
            if current_recurrence == SLEEP_DEEP_RECURRENCE:
                if schedule_plan(
                    cur,
                    plan_id,
                    due_at=now_iso,
                    now_iso=now_iso,
                    status="active",
                    recurrence=default_recurrence,
                ):
                    writes += 1
            continue

        if (not sleeping) and plan_id in SLEEP_SUPPRESSED_PLAN_IDS and bool(payload.get(SLEEP_DEFER_PAYLOAD_FLAG)):
            if schedule_plan(
                cur,
                plan_id,
                due_at=now_iso,
                now_iso=now_iso,
                status="active",
                recurrence=default_recurrence,
                payload_patch={SLEEP_DEFER_PAYLOAD_FLAG: False},
            ):
                writes += 1

    return writes


def execution_pool_name_for_plan(plan: dict[str, Any]) -> str:
    kind = LEGACY_KIND_ALIASES.get(str(plan.get("kind") or ""), str(plan.get("kind") or ""))
    if kind == "temporal_intent_reconcile":
        return "temporalIntentReconcile"
    if kind == "wake_queue_consume":
        return "wakeQueueConsume"
    if kind == "healing_cycle":
        return "healingCycle"
    return "background"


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


def validate_plan_update_item(
    cur: sqlite3.Cursor,
    item: dict[str, Any],
    now_iso: str,
) -> tuple[dict[str, Any] | None, str]:
    if not isinstance(item, dict):
        return None, "plan_update_verifier_denied:invalid_item"

    plan_id = str(item.get("plan_id") or "").strip()
    if not plan_id:
        return None, "plan_update_verifier_denied:missing_plan_id"
    if plan_id not in PLAN_UPDATE_ALLOWED_IDS:
        return None, "plan_update_verifier_denied:plan_id_not_allowed"

    due_at = str(item.get("due_at") or "").strip()
    due_dt = parse_iso(due_at)
    if due_dt is None:
        return None, "plan_update_verifier_denied:invalid_due_at"

    now_dt = parse_iso(now_iso) or now_utc()
    if due_dt > now_dt + timedelta(minutes=PLAN_UPDATE_DUE_MAX_MINUTES):
        return None, "plan_update_verifier_denied:due_out_of_bounds"

    status = str(item.get("status") or "active").strip().lower() or "active"
    if status not in PLAN_UPDATE_ALLOWED_STATUSES:
        return None, "plan_update_verifier_denied:status_not_allowed"

    recurrence_raw = str(item.get("recurrence") or "").strip().lower()
    recurrence = recurrence_raw if recurrence_raw else None
    if recurrence is not None and recurrence not in PLAN_UPDATE_ALLOWED_RECURRENCES:
        return None, "plan_update_verifier_denied:recurrence_not_allowed"

    priority: int | None = None
    if item.get("priority") is not None:
        priority_val = safe_int(item.get("priority"), PLAN_UPDATE_PRIORITY_MIN)
        if priority_val < PLAN_UPDATE_PRIORITY_MIN or priority_val > PLAN_UPDATE_PRIORITY_MAX:
            return None, "plan_update_verifier_denied:priority_out_of_bounds"
        priority = priority_val

    payload_patch_raw = item.get("payload_patch")
    payload_patch: dict[str, Any] | None = None
    if payload_patch_raw is not None:
        if not isinstance(payload_patch_raw, dict):
            return None, "plan_update_verifier_denied:invalid_payload_patch"
        flat_patch = flatten_mutation_patch(payload_patch_raw)
        for path in flat_patch.keys():
            leaf = path.rsplit(".", 1)[-1].strip().lower()
            if leaf in PLAN_UPDATE_FORBIDDEN_PATCH_KEYS:
                return None, "plan_update_verifier_denied:forbidden_payload_patch_key"
        payload_patch = dict(payload_patch_raw)

    cur.execute(f"{PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (plan_id,))
    row = cur.fetchone()
    if not row:
        return None, "plan_update_verifier_denied:plan_missing"

    current_status = str(row["status"] or "").strip().lower()
    normalized: dict[str, Any] = {
        "plan_id": plan_id,
        "due_at": to_iso(due_dt),
        "status": status,
    }
    if recurrence is not None:
        normalized["recurrence"] = recurrence
    if priority is not None:
        normalized["priority"] = priority
    if payload_patch is not None:
        normalized["payload_patch"] = payload_patch
    return normalized, ""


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


def checkpoint_verdict_from_status(status: str) -> str:
    status_upper = str(status or "").strip().upper()
    if status_upper == "PASS":
        return "PASS"
    if status_upper == "FAIL":
        return "FAIL"
    return "BLOCKED"


def checkpoint_pass_criteria_for_kind(kind: str) -> str:
    if kind == "adopt_mutation":
        return "Proof verifier remains active and all evidence/rollback requirements are satisfied."
    if kind == "internal_voice_tick":
        return "Cadence and any scheduler updates remain bounded and verifier-approved."
    if kind == "wake_queue_consume":
        return "At most one eligible wake is consumed, at most one bounded backvoice consult is dispatched, and no main execution is triggered."
    if kind == "healing_cycle":
        return "Lane health is classified, heal-in-place actions stay bounded, and no operator-facing lane substitution or provider/model auto-swap occurs."
    return "Plan step completes with status PASS and no verifier-floor violation."


def apply_checkpoint_contract(kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    result = dict(payload or {})
    result_payload = dict(result.get("result") or {})
    plan_updates = list(result.get("planUpdates") or [])

    tags: list[str] = []
    if kind in BRAIN_BODY_PLAN_KINDS:
        tags.append("brain-body access")
    if plan_updates:
        tags.append("future-plan creation/update")
    if kind in {"internal_voice_tick", "overnight_reflection_tick", "adopt_mutation"}:
        tags.append("scheduler mutation")

    if not tags:
        return result

    verdict = checkpoint_verdict_from_status(str(result.get("status") or ""))
    objective = CHECKPOINT_OBJECTIVE_BY_KIND.get(kind) or "Execute one bounded body plan step under verifier guard."

    bounded_action = f"Run exactly one '{kind}' plan step."
    if plan_updates:
        bounded_action += f" Apply at most {len(plan_updates)} verifier-approved plan update(s)."

    checkpoint = {
        "alwaysCheckpoint": True,
        "tags": dedupe_strings(tags),
        "preflight": {
            "objective": objective,
            "boundedAction": bounded_action,
            "passCriteria": checkpoint_pass_criteria_for_kind(kind),
        },
        "verdict": verdict,
        "evidenceCount": len(list(result.get("evidence") or [])),
        "planUpdateCount": len(plan_updates),
        "continuation": "continue_main_mission" if verdict == "PASS" else "remediate_and_recheck",
    }

    result_payload["checkpointContract"] = checkpoint
    result["result"] = result_payload

    summary = str(result.get("summary") or "").strip()
    checkpoint_note = f"checkpoint={verdict.lower()}"
    if checkpoint_note not in summary.lower():
        result["summary"] = f"{summary}; {checkpoint_note}".strip("; ").strip()

    if verdict in {"FAIL", "BLOCKED"}:
        strong = list(result.get("strongSignals") or [])
        strong.append("checkpoint_recheck_required")
        result["strongSignals"] = dedupe_strings(strong)

    return result


def build_handoff_note(
    *,
    plan: dict[str, Any],
    run_id: str,
    run_status: str,
    summary: str,
    result_payload: dict[str, Any],
    strong_signals: list[str],
    evidence_rows: list[dict[str, Any]],
    started_at: str,
    finished_at: str,
    next_due_at: str,
    next_status: str,
    next_overall_due_at: str,
) -> dict[str, Any]:
    raw_kind = str(plan.get("kind") or "")
    kind = LEGACY_KIND_ALIASES.get(raw_kind, raw_kind)

    checkpoint_contract = dict(result_payload.get("checkpointContract") or {})
    checkpoint_preflight = dict(checkpoint_contract.get("preflight") or {})
    checkpoint_verdict = str(
        checkpoint_contract.get("verdict")
        or checkpoint_verdict_from_status(run_status)
    ).strip().upper()
    if checkpoint_verdict not in {"PASS", "FAIL", "BLOCKED"}:
        checkpoint_verdict = checkpoint_verdict_from_status(run_status)

    objective = str(
        checkpoint_preflight.get("objective")
        or CHECKPOINT_OBJECTIVE_BY_KIND.get(kind)
        or "Execute one bounded body plan step under verifier guard."
    )
    bounded_action = str(
        checkpoint_preflight.get("boundedAction")
        or f"Run exactly one '{kind}' plan step."
    )
    pass_criteria = str(
        checkpoint_preflight.get("passCriteria")
        or checkpoint_pass_criteria_for_kind(kind)
    )

    evidence_refs: list[dict[str, str]] = []
    for row in evidence_rows:
        evidence_refs.append(
            {
                "refId": str(row.get("ref_id") or ""),
                "type": str(row.get("ref_type") or ""),
                "path": str(row.get("ref_path") or ""),
                "hash": str(row.get("ref_hash") or ""),
            }
        )

    handoff_id = f"hn_{now_utc().strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"
    return {
        "kind": "handoff_note_v1",
        "id": handoff_id,
        "created_at": finished_at,
        "source": "body_v1_tick_once",
        "checkpoint": {
            "objective": objective,
            "boundedAction": bounded_action,
            "passCriteria": pass_criteria,
            "verdict": checkpoint_verdict,
        },
        "plan": {
            "planId": str(plan.get("plan_id") or ""),
            "kind": kind,
            "runId": run_id,
            "runStatus": str(run_status or "").upper(),
            "summary": str(summary or ""),
            "startedAt": started_at,
            "finishedAt": finished_at,
            "nextDueAt": str(next_due_at or ""),
            "nextStatus": str(next_status or ""),
            "nextOverallDueAt": str(next_overall_due_at or ""),
        },
        "signals": dedupe_strings([str(item) for item in list(strong_signals or [])]),
        "evidence": evidence_refs,
    }


def emit_handoff_note(workspace: pathlib.Path, handoff_note: dict[str, Any]) -> dict[str, Any]:
    note_id = str(handoff_note.get("id") or "")
    notes_path = workspace / "brain" / "_state" / "body" / "handoff_notes.jsonl"
    latest_path = workspace / "brain" / "_state" / "body" / "handoff_note_latest.json"
    mirror_outbox_path = workspace / "brain" / "_state" / "body" / "headvoice" / "outbox.jsonl"
    mirror_latest_path = workspace / "brain" / "_state" / "body" / "headvoice" / "handoff_note_latest.json"

    try:
        append_jsonl(notes_path, handoff_note)
        write_json(latest_path, handoff_note)
        append_jsonl(mirror_outbox_path, handoff_note)
        write_json(mirror_latest_path, handoff_note)
    except Exception as exc:
        return {
            "status": "FAIL",
            "noteId": note_id,
            "reason": f"handoff-note-write-failed:{exc}",
            "paths": {
                "log": str(notes_path),
                "latest": str(latest_path),
                "headvoiceOutbox": str(mirror_outbox_path),
                "headvoiceLatest": str(mirror_latest_path),
            },
        }

    return {
        "status": "PASS",
        "noteId": note_id,
        "reason": "emitted",
        "paths": {
            "log": str(notes_path),
            "latest": str(latest_path),
            "headvoiceOutbox": str(mirror_outbox_path),
            "headvoiceLatest": str(mirror_latest_path),
        },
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
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    signals = build_strong_signals(runtime_snapshot, integrity_snapshot, transition_signals)

    if "integrity_check_failed" in signals:
        status = "FAIL"
    elif signals:
        status = "WARN"
    else:
        status = "PASS"

    result = {
        "runtime": runtime_snapshot,
        "integrity": integrity_snapshot,
        "strongSignals": signals,
    }
    summary = f"heartbeat signals={len(signals)}"
    evidence = runtime_evidence + integrity_evidence
    return plan_result(status=status, summary=summary, result=result, evidence=evidence, strong_signals=signals)


def plan_integrity_check(db_path: pathlib.Path) -> dict[str, Any]:
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path, full_check=True)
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
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    signals = build_strong_signals(runtime_snapshot, integrity_snapshot, transition_signals)

    fallback_rate = safe_float(runtime_snapshot.get("fallbackRate"), 0.0)
    mismatch_rate = safe_float(runtime_snapshot.get("mismatchRate"), 0.0)
    latency_p95 = 0.0
    classification = classify_primary_fault(runtime_snapshot, integrity_snapshot, signals)

    if str(classification.get("primaryFault") or "").strip() == "runtime_surface_stale":
        status = "WARN"
    elif "integrity_check_failed" in signals:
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
        "integrity": integrity_snapshot,
        "classification": classification,
        "strongSignals": signals,
    }
    summary = (
        f"fallbackRate={fallback_rate:.4f}, mismatchRate={mismatch_rate:.4f}, "
        f"latencyP95Ms={latency_p95:.1f}; class={str(classification.get('primaryFault') or '').strip() or 'unknown'}"
    )
    evidence = runtime_evidence + integrity_evidence
    return plan_result(status=status, summary=summary, result=result, evidence=evidence, strong_signals=signals)


def run_headvoice_mailbox_tick(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    profile: str,
    signals: list[str],
    fallback_rate: float,
    mismatch_rate: float,
    latency_p95: float,
) -> dict[str, Any]:
    def parse_json_output(raw: str) -> dict[str, Any]:
        parsed: dict[str, Any] = {}
        for line in (raw or "").splitlines():
            candidate = line.strip()
            if not (candidate.startswith("{") and candidate.endswith("}")):
                continue
            try:
                obj = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                parsed = obj
        return parsed

    def resolve_headvoice_main_session_key() -> str:
        requested = str(payload.get("headvoiceMainSessionKey") or context_payload.get("mainSessionKey") or "").strip()
        if requested:
            return requested
        try:
            import me_anna_ctl
        except Exception:
            return "agent:main:main"
        try:
            conn = me_anna_ctl.connect_db(workspace)
        except Exception:
            return "agent:main:main"
        try:
            policy = me_anna_ctl.load_policy(workspace)
            runtime = me_anna_ctl.load_runtime_state(conn, policy)
            latest_turn = runtime.get("latestTurn") if isinstance(runtime.get("latestTurn"), dict) else {}
            operator_activity = runtime.get("operatorActivityState") if isinstance(runtime.get("operatorActivityState"), dict) else {}
            return (
                me_anna_ctl.preferred_operator_surface_session_key(conn, "")
                or str(latest_turn.get("sessionKey") or "").strip()
                or str(operator_activity.get("sourceSessionKey") or "").strip()
                or me_anna_ctl.latest_snapshot_session_key(conn)
                or "agent:main:main"
            )
        except Exception:
            return "agent:main:main"
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def run_distinct_headvoice_router(context_path: pathlib.Path, distinct_flag_path: pathlib.Path) -> dict[str, Any]:
        router_script = workspace / "brain" / "tools" / "headvoice_direct_router.py"
        if not router_script.exists():
            return {
                "status": "FAIL",
                "mode": "noop",
                "reason": f"distinct-dreamer-router-missing:{router_script}",
                "evidencePaths": [str(context_path), str(distinct_flag_path)],
            }

        idle_minutes = max(5, safe_int(payload.get("headvoiceIdleMinutes"), 60))
        cooldown_minutes = max(1, safe_int(payload.get("headvoiceCooldownMinutes"), 60))
        tick_timeout = max(30, safe_int(payload.get("headvoiceTimeoutSeconds"), 120))
        provider_timeout = max(45, safe_int(payload.get("providerTimeoutSeconds"), tick_timeout))
        router_timeout = max(tick_timeout + provider_timeout + 90, 180)
        source_ref = str(payload.get("headvoiceSource") or context_payload.get("source") or "body_v1.internal_voice_tick").strip()
        main_profile = str(payload.get("headvoiceMainProfile") or "fastlane").strip() or "fastlane"
        backvoice_profile = str(payload.get("headvoiceBackvoiceProfile") or "fastlane-backvoice").strip() or "fastlane-backvoice"
        main_agent = str(payload.get("headvoiceMainAgent") or "main").strip() or "main"
        backvoice_agent = str(payload.get("headvoiceBackvoiceAgent") or "backvoice").strip() or "backvoice"
        main_session_key = resolve_headvoice_main_session_key()
        overnight_mode = safe_bool(payload.get("headvoiceOvernightMode"), False)

        cmd = [
            "python",
            "-X",
            "utf8",
            str(router_script),
            "--workspace",
            str(workspace),
            "--main-profile",
            main_profile,
            "--backvoice-profile",
            backvoice_profile,
            "--main-agent",
            main_agent,
            "--backvoice-agent",
            backvoice_agent,
            "--main-session-key",
            main_session_key,
            "--idle-minutes",
            str(idle_minutes),
            "--cooldown-minutes",
            str(cooldown_minutes),
            "--tick-timeout",
            str(tick_timeout),
            "--agent-timeout",
            str(provider_timeout),
            "--finalize-timeout",
            str(provider_timeout),
            "--source",
            source_ref,
        ]
        if overnight_mode:
            cmd.append("--bypass-pending-query")

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(workspace),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=router_timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "status": "FAIL",
                "mode": "noop",
                "reason": f"distinct-dreamer-router-timeout:{router_timeout}s",
                "evidencePaths": [str(context_path), str(distinct_flag_path)],
            }
        except Exception as exc:
            return {
                "status": "FAIL",
                "mode": "noop",
                "reason": f"distinct-dreamer-router-exception:{exc}",
                "evidencePaths": [str(context_path), str(distinct_flag_path)],
            }

        parsed = parse_json_output(proc.stdout or "")
        stderr_tail = (proc.stderr or "").strip()[-800:]
        stdout_tail = (proc.stdout or "").strip()[-800:]
        if proc.returncode != 0:
            reason = "distinct-dreamer-router-nonzero-exit"
            if stderr_tail:
                reason = f"{reason}:{stderr_tail}"
            elif stdout_tail:
                reason = f"{reason}:{stdout_tail}"
            return {
                "status": "FAIL",
                "mode": str(parsed.get("mode") or "noop"),
                "reason": reason,
                "evidencePaths": [str(context_path), str(distinct_flag_path)],
            }
        if not parsed:
            return {
                "status": "FAIL",
                "mode": "noop",
                "reason": "distinct-dreamer-router-invalid-output",
                "evidencePaths": [str(context_path), str(distinct_flag_path)],
            }

        evidence_paths = dedupe_strings(
            [
                str(context_path),
                str(distinct_flag_path),
                str(workspace / "brain" / "_state" / "body" / "headvoice" / "dreamer_dispatch_latest.json"),
                str(workspace / "brain" / "_state" / "body" / "headvoice" / "dreamer_dispatch_log.jsonl"),
                str(workspace / "brain" / "_state" / "body" / "headvoice" / "dreamer_runlog.jsonl"),
                str(parsed.get("routerLogPath") or ""),
                str(parsed.get("toolContractAuditPath") or ""),
            ]
        )

        status = str(parsed.get("status") or "PASS").upper()
        reason = str(parsed.get("reason") or "")
        mode = str(parsed.get("mode") or "noop")
        if status == "RETRY":
            status = "FAIL"
            reason = f"distinct-dreamer-router-retry:{reason or 'queued_for_retry'}"

        parsed["status"] = status
        parsed["mode"] = mode
        parsed["reason"] = reason
        parsed["evidencePaths"] = evidence_paths
        parsed["source"] = "distinct_dreamer_router"
        parsed["controllerCommand"] = "headvoice-direct-router"
        if overnight_mode:
            try:
                import me_anna_ctl_core

                overnight_state = me_anna_ctl_core.record_overnight_reflection_result(
                    workspace,
                    parsed,
                    source_ref=source_ref or "body_v1.overnight_reflection_tick",
                    session_key="agent:main:heartbeat-monitor",
                )
                parsed["overnightReflectionState"] = overnight_state
                parsed["overnightReflectionSummary"] = str(overnight_state.get("summary") or "")
                parsed["evidencePaths"] = dedupe_strings(
                    [*coerce_string_list(parsed.get("evidencePaths"), max_items=16), *coerce_string_list(overnight_state.get("artifactPaths"), max_items=16), str(me_anna_ctl_core.OVERNIGHT_REFLECTION_STATE_REL), str(me_anna_ctl_core.OVERNIGHT_REFLECTION_EVENTS_REL)]
                )
            except Exception as exc:
                parsed["status"] = "FAIL"
                parsed["reason"] = f"overnight-reflection-state-write-failed:{exc}"
        return parsed

    script = workspace / "brain" / "tools" / "me_anna_ctl.py"
    if not script.exists():
        return {
            "status": "SKIP",
            "mode": "noop",
            "reason": f"idle-cognition-script-missing:{script}",
            "evidencePaths": [],
        }

    headvoice_state_dir = workspace / "brain" / "_state" / "body" / "headvoice"
    distinct_mode_flag_path = headvoice_state_dir / "distinct_mode.json"
    distinct_mode_flag = load_json(distinct_mode_flag_path) or {}
    context_path = headvoice_state_dir / "context-latest.json"
    context_payload = {
        "profile": profile,
        "signals": dedupe_strings(list(signals or [])),
        "metrics": {
            "fallbackRate": round(safe_float(fallback_rate, 0.0), 6),
            "mismatchRate": round(safe_float(mismatch_rate, 0.0), 6),
            "latencyP95Ms": round(safe_float(latency_p95, 0.0), 3),
        },
        "source": str(payload.get("headvoiceSource") or "body_v1.internal_voice_tick").strip() or "body_v1.internal_voice_tick",
        "mainSessionKey": str(payload.get("headvoiceMainSessionKey") or "").strip(),
        "generatedAt": to_iso(now_utc()),
    }
    write_json(context_path, context_payload)

    flag_enabled = bool(distinct_mode_flag.get("enabled"))
    distinct_raw = payload.get("headvoiceDistinctDreamerEnabled", False)
    payload_distinct_enabled = False
    if isinstance(distinct_raw, bool):
        payload_distinct_enabled = distinct_raw
    else:
        payload_distinct_enabled = str(distinct_raw or "").strip().lower() in {"1", "true", "yes", "on"}
    distinct_enabled = bool(flag_enabled or payload_distinct_enabled)

    if distinct_enabled:
        return run_distinct_headvoice_router(context_path, distinct_mode_flag_path)

    enabled_raw = payload.get("headvoiceEnabled", True)
    enabled = True
    if isinstance(enabled_raw, bool):
        enabled = enabled_raw
    else:
        enabled = str(enabled_raw or "").strip().lower() not in {"0", "false", "no", "off"}

    if not enabled:
        return {
            "status": "SKIP",
            "mode": "noop",
            "reason": "idle-cognition-disabled",
            "evidencePaths": [str(distinct_mode_flag_path)],
        }

    timeout_seconds = max(5, safe_int(payload.get("headvoiceTimeoutSeconds"), 25))
    cmd = [
        "python",
        "-X",
        "utf8",
        str(script),
        "--workspace",
        str(workspace),
        "idle-cognition-tick",
    ]
    input_payload = {
        "profile": profile,
        "signals": dedupe_strings(list(signals or [])),
        "sessionKey": "agent:main:heartbeat-monitor",
        "source": "body_v1.internal_voice_tick",
        "contextPath": str(context_path),
    }

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(workspace),
            input=json.dumps(input_payload, ensure_ascii=True),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "status": "FAIL",
            "mode": "noop",
            "reason": f"idle-cognition-timeout:{timeout_seconds}s",
            "evidencePaths": [str(context_path)],
        }
    except Exception as exc:
        return {
            "status": "FAIL",
            "mode": "noop",
            "reason": f"idle-cognition-exception:{exc}",
            "evidencePaths": [str(context_path)],
        }

    parsed: dict[str, Any] = {}
    for raw in (proc.stdout or "").splitlines():
        line = raw.strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        try:
            candidate = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict):
            parsed = candidate

    stderr_tail = (proc.stderr or "").strip()[-800:]
    stdout_tail = (proc.stdout or "").strip()[-800:]

    if proc.returncode != 0:
        reason = "idle-cognition-nonzero-exit"
        if stderr_tail:
            reason = f"{reason}:{stderr_tail}"
        elif stdout_tail:
            reason = f"{reason}:{stdout_tail}"
        return {
            "status": "FAIL",
            "mode": str(parsed.get("mode") or "noop"),
            "reason": reason,
            "evidencePaths": [str(context_path)],
        }

    if not parsed:
        return {
            "status": "FAIL",
            "mode": "noop",
            "reason": "idle-cognition-invalid-output",
            "evidencePaths": [str(context_path)],
        }

    compatibility = parsed.get("headvoiceCompatibility") if isinstance(parsed.get("headvoiceCompatibility"), dict) else {}
    auto_main_consumption = compatibility.get("autoMainConsumption") if isinstance(compatibility.get("autoMainConsumption"), dict) else {}
    compatibility_paths = coerce_string_list(compatibility.get("artifactPaths"), max_items=12) if isinstance(compatibility, dict) else []

    evidence_paths = dedupe_strings(
        [
            str(context_path),
            *coerce_string_list(parsed.get("evidencePaths"), max_items=16),
            *compatibility_paths,
            str(auto_main_consumption.get("path") or ""),
        ]
    )

    parsed["status"] = str(parsed.get("status") or "PASS").upper()
    parsed["mode"] = str(parsed.get("selectedMode") or parsed.get("mode") or "noop")
    parsed["reason"] = str(parsed.get("reason") or "")
    parsed["evidencePaths"] = evidence_paths
    parsed["source"] = "controller_idle_cognition"
    parsed["controllerCommand"] = "idle-cognition-tick"
    return parsed


def run_controller_sensor_watch(
    workspace: pathlib.Path,
    watcher_kind: str,
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "sensor.watch",
        {
            "watcherKind": watcher_kind,
            "sessionKey": "agent:main:heartbeat-monitor",
            "source": f"body_v1.{watcher_kind}",
        },
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_wake_consume(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "wake.consume",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_healing_cycle(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "healing.run",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_11d_reconcile(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "11d.reconcile",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_headvoice_query_reconcile(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "headvoice.query.reconcile",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_outbound_action_reconcile(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "outbound.reconcile",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_temporal_law_reconcile(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "temporal.reconcile",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


ACTIONABLE_11D_PROGRESS_STATES = {
    "open_unaddressed",
    "candidate_pending_review",
    "candidate_evaluated",
    "candidate_canary_pending",
}
TEMPORAL_URGENT_POSTURES = {"overdue_pressure", "due_now", "due_soon"}


def temporal_reconcile_gate(workspace: pathlib.Path) -> tuple[bool, dict[str, Any], str, str]:
    awareness = me_anna_temporal_law.load_temporal_awareness_state(workspace)
    posture = str(awareness.get("currentTemporalPosture") or "").strip().lower()
    next_due_at = str(awareness.get("nextDueAt") or "").strip()
    next_due_dt = parse_iso(next_due_at)
    now_dt = now_utc()
    if posture in TEMPORAL_URGENT_POSTURES:
        return True, awareness, f"urgent_posture:{posture}", next_due_at
    if next_due_dt is not None and next_due_dt <= now_dt + timedelta(seconds=60):
        return True, awareness, "near_due_window", next_due_at
    gated_due = next_due_at if next_due_dt is not None else to_iso(now_dt + timedelta(minutes=15))
    return False, awareness, "gated_non_urgent_temporal_reconcile", gated_due


def learning_reconcile_gate(workspace: pathlib.Path) -> tuple[bool, dict[str, Any], dict[str, Any], str]:
    runtime_state = me_anna_11d.build_runtime_state(workspace)
    reconcile_state = runtime_state.get("learningDecisionState") if isinstance(runtime_state.get("learningDecisionState"), dict) else {}
    review_queue = runtime_state.get("learningReviewQueue") if isinstance(runtime_state.get("learningReviewQueue"), dict) else {}
    now_dt = now_utc()
    runtime_meta = me_anna_11d.load_reconcile_state(workspace)
    last_run_dt = parse_iso(runtime_meta.get("lastReconcileAt"))
    if last_run_dt is None or last_run_dt <= now_dt - timedelta(minutes=30):
        return True, runtime_meta, review_queue, "stale_11d_reconcile"
    review_items = review_queue.get("items") if isinstance(review_queue.get("items"), list) else []
    if review_items:
        return True, runtime_meta, review_queue, "review_queue_pending"
    actionable_learning_proposal = runtime_state.get("actionableLearningProposal") if isinstance(runtime_state.get("actionableLearningProposal"), dict) else {}
    actionable_proposal_id = str(actionable_learning_proposal.get("proposalId") or "").strip()
    if actionable_proposal_id:
        return True, runtime_meta, review_queue, f"actionable_learning_proposal:{actionable_proposal_id}"
    return False, runtime_meta, review_queue, "gated_no_actionable_learning_v2_progress"


def run_controller_deliver_operator_messages(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "delivery.run",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_implementation_awareness_refresh(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "implementation.awareness.refresh",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_idle_deliberation_drain(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "idle.deliberation.drain",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def run_controller_idle_main_review(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> dict[str, Any]:
    return me_anna_ctl_rpc.call_method_with_bootstrap(
        workspace,
        "idle.deliberation.drain",
        payload,
        timeout_seconds=max(10, int(timeout_seconds)),
    )


def plan_internal_voice_tick(
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    plan: dict[str, Any],
    transition_signals: list[str],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})

    runtime_snapshot, runtime_evidence = collect_runtime_snapshot(
        workspace,
        guard_min_overlap=safe_float(constitution.get("minGuardOverlap"), MIN_GUARD_OVERLAP),
        guard_max_drift=safe_float(constitution.get("maxGuardDrift"), MAX_GUARD_DRIFT),
        guard_max_missing_critical=safe_int(constitution.get("maxGuardMissingCritical"), MAX_GUARD_MISSING_CRITICAL),
    )
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    signals = build_strong_signals(runtime_snapshot, integrity_snapshot, transition_signals)

    fallback_rate = safe_float(runtime_snapshot.get("fallbackRate"), 0.0)
    mismatch_rate = safe_float(runtime_snapshot.get("mismatchRate"), 0.0)
    latency_p95 = 0.0

    critical_signals = {
        "integrity_check_failed",
        "json_fallback_non_forced",
        "gate_breach",
    }
    has_critical = any(sig in critical_signals for sig in signals)

    profile = "monitor"
    if has_critical or fallback_rate > 0.05 or mismatch_rate > 0.05:
        profile = "stabilize"
    elif not signals and fallback_rate <= 0.015 and mismatch_rate <= 0.015 and (
        latency_p95 <= 0 or latency_p95 <= 60000
    ):
        profile = "green"

    min_hb = max(30, safe_int(payload.get("minHeartbeatMinutes"), 30))
    max_hb = min(240, max(min_hb, safe_int(payload.get("maxHeartbeatMinutes"), 240)))
    constitution_min_hb = max(30, safe_int(constitution.get("minHeartbeatMinutes"), min_hb))
    min_hb = max(min_hb, constitution_min_hb)
    max_hb = max(min_hb, max_hb)

    min_gate = max(30, safe_int(payload.get("minGateMinutes"), 30))
    max_gate = min(240, max(min_gate, safe_int(payload.get("maxGateMinutes"), 240)))

    profile_targets = {
        "stabilize": {"heartbeat": 30, "gate": 30},
        "monitor": {"heartbeat": 60, "gate": 60},
        "green": {"heartbeat": 240, "gate": 240},
    }
    target = profile_targets.get(profile, profile_targets["monitor"])

    heartbeat_minutes = max(min_hb, min(max_hb, safe_int(target.get("heartbeat"), 60)))
    gate_minutes = max(min_gate, min(max_gate, safe_int(target.get("gate"), 60)))

    now_dt = now_utc()
    now_iso = to_iso(now_dt)
    heartbeat_due = now_iso if profile == "stabilize" else to_iso(now_dt + timedelta(minutes=heartbeat_minutes))
    gate_due = now_iso if profile == "stabilize" else to_iso(now_dt + timedelta(minutes=gate_minutes))

    heartbeat_recurrence = recurrence_label(heartbeat_minutes)
    gate_recurrence = recurrence_label(gate_minutes)

    plan_updates = [
        {
            "plan_id": "heartbeat_check",
            "due_at": heartbeat_due,
            "status": "active",
            "recurrence": heartbeat_recurrence,
            "priority": 995 if profile == "stabilize" else 130,
            "payload_patch": {
                "heartbeatMinutesGreen": max(heartbeat_minutes, min_hb),
                "heartbeatMinutesAlert": max(30, min(heartbeat_minutes, 60)),
            },
        },
        {
            "plan_id": "gate_snapshot",
            "due_at": gate_due,
            "status": "active",
            "recurrence": gate_recurrence,
            "priority": 990 if profile == "stabilize" else 120,
        },
    ]

    run_status = "WARN" if profile == "stabilize" else "PASS"
    state_updates = {"quiescence_mode": "quiescent" if profile == "green" and not signals else "active"}

    headvoice_query_reconcile = run_controller_headvoice_query_reconcile(
        workspace,
        {
            "sessionKey": "agent:main:heartbeat-monitor",
            "sourceRef": "body_v1.internal_voice_tick",
            "profile": profile,
            "signals": dedupe_strings(list(signals or [])),
        },
        timeout_seconds=max(10, safe_int(payload.get("headvoiceTimeoutSeconds"), 25)),
    )
    query_reconcile_status = str(headvoice_query_reconcile.get("status") or "SKIP").upper()
    query_reconcile_reason = str(headvoice_query_reconcile.get("reason") or "")

    idle_cognition_tick = run_headvoice_mailbox_tick(
        workspace,
        payload,
        profile=profile,
        signals=signals,
        fallback_rate=fallback_rate,
        mismatch_rate=mismatch_rate,
        latency_p95=latency_p95,
    )
    idle_mode = str(idle_cognition_tick.get("mode") or "noop")
    idle_reason = str(idle_cognition_tick.get("reason") or "")
    idle_status = str(idle_cognition_tick.get("status") or "SKIP").upper()
    outbound_action_reconcile = run_controller_outbound_action_reconcile(
        workspace,
        {
            "sessionKey": "agent:main:heartbeat-monitor",
            "sourceRef": "body_v1.internal_voice_tick",
            "profile": profile,
            "signals": dedupe_strings(list(signals or [])),
        },
        timeout_seconds=max(10, safe_int(payload.get("headvoiceTimeoutSeconds"), 25)),
    )
    outbound_status = str(outbound_action_reconcile.get("status") or "SKIP").upper()
    outbound_reason = str(outbound_action_reconcile.get("reason") or "")
    learning_should_run, learning_reconcile_state, learning_review_queue, learning_gate_reason = learning_reconcile_gate(workspace)
    if learning_should_run:
        learning_reconcile = run_controller_11d_reconcile(
            workspace,
            {
                "sessionKey": "agent:main:heartbeat-monitor",
                "sourceRef": "body_v1.internal_voice_tick",
                "profile": profile,
                "signals": dedupe_strings(list(signals or [])),
            },
            timeout_seconds=max(10, safe_int(payload.get("headvoiceTimeoutSeconds"), 25)),
        )
    else:
        learning_reconcile = {
            "status": "SKIP",
            "reason": learning_gate_reason,
            "gated": True,
            "learningReconcileState": learning_reconcile_state,
            "learningReviewQueue": learning_review_queue,
            "evidencePaths": [
                str(me_anna_11d.LEARNING_V2_RUNTIME_STATE_REL),
                str(me_anna_11d.LEARNING_V2_REVIEW_QUEUE_REL),
            ],
        }
    learning_status = str(learning_reconcile.get("status") or "SKIP").upper()
    learning_reason = str(learning_reconcile.get("reason") or "")
    implementation_awareness_refresh = run_controller_implementation_awareness_refresh(
        workspace,
        {
            "sessionKey": "agent:main:heartbeat-monitor",
            "sourceRef": "body_v1.internal_voice_tick",
            "queueReviews": True,
        },
        timeout_seconds=max(10, safe_int(payload.get("headvoiceTimeoutSeconds"), 25)),
    )
    implementation_awareness_status = str(implementation_awareness_refresh.get("status") or "SKIP").upper()
    implementation_awareness_reason = str(implementation_awareness_refresh.get("reason") or "")
    awareness_review_drain: dict[str, Any] = {
        "status": "SKIP",
        "reason": "no_pending_awareness_review",
    }
    pending_awareness_review_ids = (
        implementation_awareness_refresh.get("pendingReviewQueueIds")
        if isinstance(implementation_awareness_refresh.get("pendingReviewQueueIds"), list)
        else []
    )
    if implementation_awareness_status != "FAIL" and pending_awareness_review_ids:
        awareness_review_drain = run_controller_idle_deliberation_drain(
            workspace,
            {
                "queueId": str(pending_awareness_review_ids[0]),
                "maxItems": 1,
            },
            timeout_seconds=max(10, safe_int(payload.get("headvoiceTimeoutSeconds"), 25)),
        )
    awareness_review_status = str(awareness_review_drain.get("status") or "SKIP").upper()
    awareness_review_reason = str(awareness_review_drain.get("reason") or "")

    if idle_status == "FAIL" and run_status == "PASS":
        run_status = "WARN"
    if query_reconcile_status == "FAIL" and run_status == "PASS":
        run_status = "WARN"
    if outbound_status == "FAIL" and run_status == "PASS":
        run_status = "WARN"
    if learning_status == "FAIL" and run_status == "PASS":
        run_status = "WARN"
    if implementation_awareness_status == "FAIL" and run_status == "PASS":
        run_status = "WARN"
    if awareness_review_status == "FAIL" and run_status == "PASS":
        run_status = "WARN"

    state_updates["idle_cognition_mode"] = idle_mode
    state_updates["headvoice_mode"] = idle_mode
    state_updates["headvoice_query_reconcile_status"] = query_reconcile_status.lower()
    state_updates["outbound_action_reconcile_status"] = outbound_status.lower()
    state_updates["11d_reconcile_status"] = learning_status.lower()
    state_updates["implementation_awareness_refresh_status"] = implementation_awareness_status.lower()
    state_updates["implementation_awareness_review_status"] = awareness_review_status.lower()
    if idle_reason:
        state_updates["idle_cognition_reason"] = idle_reason
        state_updates["headvoice_reason"] = idle_reason
    if query_reconcile_reason:
        state_updates["headvoice_query_reconcile_reason"] = query_reconcile_reason
    if outbound_reason:
        state_updates["outbound_action_reconcile_reason"] = outbound_reason
    if learning_reason:
        state_updates["11d_reconcile_reason"] = learning_reason
    if implementation_awareness_reason:
        state_updates["implementation_awareness_refresh_reason"] = implementation_awareness_reason
    if awareness_review_reason:
        state_updates["implementation_awareness_review_reason"] = awareness_review_reason

    confidence = 1.0
    confidence -= min(0.45, max(0.0, fallback_rate) * 8.0)
    confidence -= min(0.35, max(0.0, mismatch_rate) * 8.0)
    if has_critical:
        confidence -= 0.25
    if idle_status == "FAIL":
        confidence -= 0.15
    confidence = max(0.0, min(1.0, confidence))

    d3_enabled = safe_bool(payload.get("d3MicroActionEnabled"), True)
    d3_min_confidence = max(0.0, min(1.0, safe_float(payload.get("d3MicroActionMinConfidence"), 0.92)))
    d3_stale_minutes = max(60, safe_int(payload.get("d3MicroActionIntegrityStaleMinutes"), 360))
    integrity_age_minutes = latest_plan_run_age_minutes(db_path, "integrity_check")

    d3_executed = False
    d3_reason = "disabled"
    d3_action_id = "integrity_refresh_once"

    if not d3_enabled:
        d3_reason = "disabled"
    elif run_status != "PASS":
        d3_reason = f"run_status_not_pass:{run_status.lower()}"
    elif has_critical:
        d3_reason = "critical_signals_present"
    elif profile not in {"monitor", "green"}:
        d3_reason = f"profile_not_eligible:{profile}"
    elif confidence < d3_min_confidence:
        d3_reason = f"confidence_below_floor:{confidence:.3f}<{d3_min_confidence:.3f}"
    elif integrity_age_minutes is not None and integrity_age_minutes < float(d3_stale_minutes):
        d3_reason = f"integrity_recent:{integrity_age_minutes:.1f}m<{d3_stale_minutes}m"
    else:
        d3_executed = True
        d3_reason = "scheduled_integrity_refresh_once"
        plan_updates.append(
            {
                "plan_id": "integrity_check",
                "due_at": now_iso,
                "status": "active",
                "recurrence": "once",
                "priority": 140,
            }
        )

    d3_micro_action = {
        "enabled": d3_enabled,
        "requested": d3_executed,
        "executed": d3_executed,
        "applied": None,
        "actionId": d3_action_id if d3_executed else "",
        "reason": d3_reason,
        "confidence": round(confidence, 3),
        "minConfidence": round(d3_min_confidence, 3),
        "integrityAgeMinutes": round(integrity_age_minutes, 3) if isinstance(integrity_age_minutes, float) else None,
        "integrityStaleThresholdMinutes": d3_stale_minutes,
    }

    result = {
        "profile": profile,
        "boundedAdaptiveCadence": {
            "heartbeatMinutes": heartbeat_minutes,
            "gateMinutes": gate_minutes,
            "heartbeatRecurrence": heartbeat_recurrence,
            "gateRecurrence": gate_recurrence,
            "heartbeatBounds": {"min": min_hb, "max": max_hb},
            "gateBounds": {"min": min_gate, "max": max_gate},
        },
        "metrics": {
            "fallbackRate": round(fallback_rate, 4),
            "mismatchRate": round(mismatch_rate, 4),
            "latencyP95Ms": round(latency_p95, 3),
        },
        "runtime": runtime_snapshot,
        "integrity": integrity_snapshot,
        "strongSignals": signals,
        "headvoiceQueryReconcile": headvoice_query_reconcile,
        "idleCognition": idle_cognition_tick,
        "outboundActionReconcile": outbound_action_reconcile,
        "headvoice": {
            "status": idle_status,
            "mode": idle_mode,
            "reason": idle_reason,
            "compatibilityOnly": True,
            "controllerOwned": True,
            "headvoiceCompatibility": (
                idle_cognition_tick.get("headvoiceCompatibility")
                if isinstance(idle_cognition_tick.get("headvoiceCompatibility"), dict)
                else {}
            ),
        },
        "learningReconcile": learning_reconcile,
        "d3MicroAction": d3_micro_action,
        "note": "online adaptation is bounded to cadence profiles only; no autonomous risky mutation",
    }

    summary = (
        f"internal voice profile={profile}; "
        f"heartbeat={heartbeat_minutes}m({heartbeat_recurrence}), gate={gate_minutes}m({gate_recurrence}); "
        f"idle={idle_mode}"
    )
    if idle_reason:
        summary += f"({idle_reason})"
    if query_reconcile_reason:
        summary += f"; headvoice_queries={query_reconcile_status.lower()}({query_reconcile_reason})"
    if outbound_reason:
        summary += f"; outbound={outbound_status.lower()}({outbound_reason})"
    if learning_reason:
        summary += f"; 11d={learning_status.lower()}({learning_reason})"
    if d3_executed:
        summary += "; d3=request_integrity_refresh_once"

    evidence = runtime_evidence + integrity_evidence
    for ref_path in list(idle_cognition_tick.get("evidencePaths") or []):
        path = str(ref_path or "").strip()
        if not path:
            continue
        evidence.append({"type": "file", "path": path})
    for ref_path in list(headvoice_query_reconcile.get("evidencePaths") or []):
        path = str(ref_path or "").strip()
        if not path:
            continue
        evidence.append({"type": "file", "path": path})
    for ref_path in list(outbound_action_reconcile.get("evidencePaths") or []):
        path = str(ref_path or "").strip()
        if not path:
            continue
        evidence.append({"type": "file", "path": path})
    for ref_path in list(learning_reconcile.get("evidencePaths") or []):
        path = str(ref_path or "").strip()
        if not path:
            continue
        evidence.append({"type": "file", "path": path})

    merged_signals = list(signals)
    if idle_status == "FAIL":
        merged_signals.extend(["idle_cognition_tick_failed", "headvoice_tick_failed"])
    if query_reconcile_status == "FAIL":
        merged_signals.append("headvoice_query_reconcile_failed")
    if learning_status == "FAIL":
        merged_signals.append("11d_reconcile_failed")

    return plan_result(
        status=run_status,
        summary=summary,
        result=result,
        evidence=evidence,
        strong_signals=merged_signals,
        state_updates=state_updates,
        plan_updates=plan_updates,
    )


def plan_overnight_reflection_tick(
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    plan: dict[str, Any],
    transition_signals: list[str],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    payload["profile"] = "overnight"
    payload["force"] = True
    payload["preferDream"] = True
    payload["headvoiceEnabled"] = True
    payload["headvoiceSource"] = "body_v1.overnight_reflection_tick"
    payload["headvoiceOvernightMode"] = True
    payload["headvoiceTimeoutSeconds"] = max(60, safe_int(payload.get("headvoiceTimeoutSeconds"), 120))
    payload["providerTimeoutSeconds"] = max(45, safe_int(payload.get("providerTimeoutSeconds"), 90))
    payload["backgroundReflection"] = True
    adapted_plan = dict(plan)
    adapted_plan["payload"] = payload
    result = plan_internal_voice_tick(
        workspace,
        db_path,
        adapted_plan,
        transition_signals,
        constitution,
    )
    result_payload = result.get("result") if isinstance(result.get("result"), dict) else {}
    if isinstance(result_payload, dict):
        result_payload["overnightReflection"] = True
        result_payload["reflectionProfile"] = "overnight"
    summary = str(result.get("summary") or "")
    if "overnight" not in summary.lower():
        result["summary"] = f"overnight reflection: {summary}".strip(": ")
    strong_signals = dedupe_strings([*coerce_string_list(result.get("strong_signals"), max_items=12), "overnight_reflection_tick"])
    result["strong_signals"] = strong_signals
    return result


def plan_temporal_intent_reconcile(
    workspace: pathlib.Path,
    plan: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    should_run, awareness, gate_reason, gated_due = temporal_reconcile_gate(workspace)
    if not should_run:
        return plan_result(
            status="PASS",
            summary=f"temporal_intent_reconcile gated: {gate_reason}",
            result={
                "gated": True,
                "gateReason": gate_reason,
                "temporalAwareness": awareness,
                "nextTemporalDueAt": gated_due,
            },
            evidence=[{"type": "file", "path": str(me_anna_temporal_law.TEMPORAL_AWARENESS_STATE_REL)}],
            plan_updates=[
                {
                    "plan_id": me_anna_temporal_law.TEMPORAL_RECONCILE_PLAN_ID,
                    "due_at": gated_due,
                    "status": "active",
                    "recurrence": "once",
                    "priority": me_anna_temporal_law.TEMPORAL_RECONCILE_PRIORITY,
                }
            ],
        )
    timeout_seconds = max(10, safe_int(payload.get("dispatchTimeoutSeconds"), 180))
    temporal_result = run_controller_temporal_law_reconcile(
        workspace,
        {
            "sessionKey": "agent:main:heartbeat-monitor",
            "sourceRef": "body_v1.temporal_intent_reconcile",
        },
        timeout_seconds=timeout_seconds,
    )
    temporal_status = str(temporal_result.get("status") or "").upper()
    if temporal_status == "FAIL":
        retry_due = to_iso(now_utc() + timedelta(seconds=30))
        return plan_result(
            status="FAIL",
            summary=f"temporal_intent_reconcile failed: {str(temporal_result.get('reason') or 'temporal reconcile failure')}",
            result={"temporalReconcile": temporal_result, "nextTemporalDueAt": retry_due},
            evidence=[{"type": "file", "path": path} for path in coerce_string_list(temporal_result.get("evidencePaths"), max_items=16)],
            strong_signals=["temporal_intent_reconcile_failed"],
            plan_updates=[
                {
                    "plan_id": me_anna_temporal_law.TEMPORAL_RECONCILE_PLAN_ID,
                    "due_at": retry_due,
                    "status": "active",
                    "recurrence": "once",
                    "priority": me_anna_temporal_law.TEMPORAL_RECONCILE_PRIORITY,
                }
            ],
        )

    deliver_result: dict[str, Any] = {}
    deliver_status = "SKIP"
    queued_message_ids = coerce_string_list(temporal_result.get("queuedMessageIds"), max_items=16)
    if bool(payload.get("deliverAfterQueue", True)) and queued_message_ids:
        deliver_result = run_controller_deliver_operator_messages(
            workspace,
            {"dryRun": False, "messageIds": queued_message_ids},
            timeout_seconds=timeout_seconds,
        )
        deliver_status = str(deliver_result.get("status") or "SKIP").upper()

    next_due = me_anna_temporal_law.next_temporal_due_at(workspace)
    if not next_due:
        next_due = to_iso(now_utc() + timedelta(hours=6))

    strong_signals: list[str] = []
    if isinstance(temporal_result.get("queuedOperatorContacts"), list) and temporal_result.get("queuedOperatorContacts"):
        strong_signals.append("temporal_operator_contact_queued")
    if isinstance(temporal_result.get("queuedApprovalIntents"), list) and temporal_result.get("queuedApprovalIntents"):
        strong_signals.append("temporal_approval_packet_queued")
    if deliver_status == "PASS":
        strong_signals.append("temporal_operator_delivery_pass")
    elif deliver_status == "FAIL":
        strong_signals.append("temporal_operator_delivery_failed")

    summary = str(temporal_result.get("reason") or "temporal intent reconcile completed")
    if deliver_status == "PASS":
        summary += f"; delivery={str(deliver_result.get('reason') or 'processed')}"
    elif deliver_status == "FAIL":
        summary += f"; delivery_fail={str(deliver_result.get('reason') or 'deliver operator messages failed')}"

    return plan_result(
        status="WARN" if deliver_status == "FAIL" else "PASS",
        summary=summary,
        result={
            "temporalReconcile": temporal_result,
            "delivery": deliver_result,
            "nextTemporalDueAt": next_due,
        },
        evidence=[
            *[{"type": "file", "path": path} for path in coerce_string_list(temporal_result.get("evidencePaths"), max_items=16)],
            *[{"type": "file", "path": path} for path in coerce_string_list(deliver_result.get("evidencePaths"), max_items=16)],
        ],
        strong_signals=strong_signals,
        plan_updates=[
            {
                "plan_id": me_anna_temporal_law.TEMPORAL_RECONCILE_PLAN_ID,
                "due_at": next_due,
                "status": "active",
                "recurrence": "once",
                "priority": me_anna_temporal_law.TEMPORAL_RECONCILE_PRIORITY,
            }
        ],
    )


def plan_operator_message_delivery_sweep(
    workspace: pathlib.Path,
    plan: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    timeout_seconds = max(10, safe_int(payload.get("dispatchTimeoutSeconds"), 180))
    deliver_result = run_controller_deliver_operator_messages(
        workspace,
        {
            "dryRun": bool(payload.get("dryRun")),
            "autoSweep": True,
            "maxItems": max(1, safe_int(payload.get("maxItems"), 6)),
        },
        timeout_seconds=timeout_seconds,
    )
    deliver_status = str(deliver_result.get("status") or "SKIP").upper()
    next_due = str(deliver_result.get("nextEligibleAt") or "").strip()
    now_dt = now_utc()
    if not next_due:
        if deliver_status == "FAIL":
            next_due = to_iso(now_dt + timedelta(seconds=max(1, safe_int(payload.get("failureRetrySeconds"), 30))))
        elif deliver_status == "SKIP":
            next_due = to_iso(now_dt + timedelta(minutes=max(1, safe_int(payload.get("idleRetryMinutes"), 15))))
        else:
            next_due = to_iso(now_dt + timedelta(minutes=max(1, safe_int(payload.get("idleRetryMinutes"), 15))))

    delivered_count = max(
        0,
        int(
            ((deliver_result.get("operatorMessageDeliveryState") or {}) if isinstance(deliver_result.get("operatorMessageDeliveryState"), dict) else {}).get("deliveredCount")
            or 0
        ),
    )
    pending_visible_count = max(
        0,
        int(deliver_result.get("pendingVisibleCount") or ((deliver_result.get("operatorMessageDeliveryState") or {}) if isinstance(deliver_result.get("operatorMessageDeliveryState"), dict) else {}).get("pendingVisibleCount") or 0),
    )
    strong_signals: list[str] = []
    if delivered_count > 0:
        strong_signals.append("operator_message_delivery_pass")
    if deliver_status == "FAIL":
        strong_signals.append("operator_message_delivery_failed")

    summary = str(deliver_result.get("reason") or "operator message delivery sweep completed")
    if delivered_count > 0:
        summary += f"; delivered={delivered_count}"

    return plan_result(
        status="WARN" if deliver_status == "FAIL" else "PASS",
        summary=summary,
        result={
            "delivery": deliver_result,
            "nextEligibleAt": next_due,
            "pendingVisibleCount": pending_visible_count,
        },
        evidence=[{"type": "file", "path": path} for path in coerce_string_list(deliver_result.get("evidencePaths"), max_items=16)],
        strong_signals=strong_signals,
        plan_updates=[
            {
                "plan_id": OPERATOR_MESSAGE_DELIVERY_SWEEP_PLAN_ID,
                "due_at": next_due,
                "status": "active",
                "recurrence": "once",
                "priority": OPERATOR_MESSAGE_DELIVERY_SWEEP_PRIORITY,
            }
        ],
    )


def plan_idle_deliberation_review_sweep(
    workspace: pathlib.Path,
    plan: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    timeout_seconds = max(10, safe_int(payload.get("dispatchTimeoutSeconds"), 180))
    review_result = run_controller_idle_main_review(
        workspace,
        {
            "maxItems": max(1, safe_int(payload.get("maxItems"), 1)),
            "sourceRef": "body_v1.idle_deliberation_review_sweep",
        },
        timeout_seconds=timeout_seconds,
    )
    review_status = str(review_result.get("status") or "SKIP").upper()
    processed = review_result.get("processed") if isinstance(review_result.get("processed"), list) else []
    idle_state = review_result.get("idleDeliberation") if isinstance(review_result.get("idleDeliberation"), dict) else {}
    pending_main_count = max(0, int(idle_state.get("pendingMainCount") or 0))
    queued_message_count = len(
        [
            item
            for item in processed
            if isinstance(item, dict)
            and isinstance(item.get("message"), dict)
            and str(((item.get("message") or {}).get("messageId") or "")).strip()
        ]
    )
    now_dt = now_utc()
    if review_status == "FAIL":
        next_due = to_iso(now_dt + timedelta(seconds=max(1, safe_int(payload.get("failureRetrySeconds"), 30))))
    elif pending_main_count > 0 or processed:
        next_due = to_iso(now_dt + timedelta(minutes=max(1, safe_int(payload.get("busyRetryMinutes"), 5))))
    else:
        next_due = to_iso(now_dt + timedelta(minutes=max(1, safe_int(payload.get("idleRetryMinutes"), 15))))

    strong_signals: list[str] = []
    if queued_message_count > 0:
        strong_signals.append("idle_main_review_message_queued")
    if processed:
        strong_signals.append("idle_main_review_processed")
    if review_status == "FAIL":
        strong_signals.append("idle_main_review_failed")

    return plan_result(
        status="WARN" if review_status == "FAIL" else "PASS",
        summary=str(review_result.get("reason") or "idle main review sweep completed"),
        result={
            "idleMainReview": review_result,
            "nextEligibleAt": next_due,
            "pendingMainCount": pending_main_count,
            "queuedMessageCount": queued_message_count,
        },
        evidence=[{"type": "file", "path": path} for path in coerce_string_list(review_result.get("evidencePaths"), max_items=16)],
        strong_signals=strong_signals,
        plan_updates=[
            {
                "plan_id": IDLE_DELIBERATION_REVIEW_SWEEP_PLAN_ID,
                "due_at": next_due,
                "status": "active",
                "recurrence": "once",
                "priority": IDLE_DELIBERATION_REVIEW_SWEEP_PRIORITY,
            }
        ],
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


def plan_sensor_watch(
    workspace: pathlib.Path,
    plan: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    watcher_kind = str(payload.get("watcherKind") or plan.get("kind") or "").strip()
    timeout_seconds = max(10, safe_int(payload.get("timeoutSeconds"), 120))
    watcher_result = run_controller_sensor_watch(
        workspace,
        watcher_kind,
        timeout_seconds=timeout_seconds,
    )
    controller_status = str(watcher_result.get("status") or "").upper()
    if controller_status == "FAIL":
        return plan_result(
            status="FAIL",
            summary=f"{watcher_kind} failed: {str(watcher_result.get('reason') or 'sensor-watch failure')}",
            result=watcher_result,
            evidence=[{"type": "file", "path": path} for path in coerce_string_list(watcher_result.get("evidencePaths"), max_items=12)],
            strong_signals=[f"{watcher_kind}_failed"],
        )

    observation = watcher_result.get("observation") if isinstance(watcher_result.get("observation"), dict) else {}
    observation_status = str(observation.get("status") or "unknown").lower()
    wake_requests = watcher_result.get("wakeRequests") if isinstance(watcher_result.get("wakeRequests"), list) else []
    run_status = "PASS" if observation_status in {"healthy", "quiet", "ok", "pass"} else "WARN"
    strong_signals: list[str] = []
    if observation_status in {"attention", "degraded"}:
        strong_signals.append(f"{watcher_kind}_attention")
    if wake_requests:
        strong_signals.append(f"{watcher_kind}_wake_requested")
    return plan_result(
        status=run_status,
        summary=str(watcher_result.get("reason") or f"{watcher_kind} completed"),
        result=watcher_result,
        evidence=[{"type": "file", "path": path} for path in coerce_string_list(watcher_result.get("evidencePaths"), max_items=12)],
        strong_signals=strong_signals,
    )


def plan_wake_queue_consume(
    workspace: pathlib.Path,
    plan: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    timeout_seconds = max(10, safe_int(payload.get("dispatchTimeoutSeconds"), 180))
    controller_payload = {
        "maxWakeDispatches": max(1, safe_int(payload.get("maxWakeDispatches"), 1)),
        "allowedTargetLanes": coerce_string_list(payload.get("allowedTargetLanes"), max_items=4) or ["backvoice"],
        "allowedReasons": coerce_string_list(payload.get("allowedReasons"), max_items=8),
        "failureRetryMinutes": max(1, safe_int(payload.get("failureRetryMinutes"), 30)),
        "sessionKey": "agent:main:heartbeat-monitor",
        "source": "body_v1.wake_queue_consume",
    }
    consume_result = run_controller_wake_consume(
        workspace,
        controller_payload,
        timeout_seconds=timeout_seconds,
    )
    controller_status = str(consume_result.get("status") or "").upper()
    if controller_status == "FAIL":
        return plan_result(
            status="FAIL",
            summary=f"wake_queue_consume failed: {str(consume_result.get('reason') or 'wake consume failure')}",
            result=consume_result,
            evidence=[{"type": "file", "path": path} for path in coerce_string_list(consume_result.get("evidencePaths"), max_items=12)],
            strong_signals=["wake_queue_consume_failed"],
        )
    consumed = bool(consume_result.get("consumed"))
    summary = str(consume_result.get("reason") or ("wake consumed" if consumed else "wake queue idle"))
    strong_signals: list[str] = []
    if consumed:
        strong_signals.append("wake_queue_consume_completed")
    return plan_result(
        status="PASS",
        summary=summary,
        result=consume_result,
        evidence=[{"type": "file", "path": path} for path in coerce_string_list(consume_result.get("evidencePaths"), max_items=12)],
        strong_signals=strong_signals,
    )


def plan_healing_cycle(
    workspace: pathlib.Path,
    plan: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    timeout_seconds = max(10, safe_int(payload.get("guardianTimeoutSeconds"), 240))
    controller_payload = {
        "executeActions": bool(payload.get("executeActions", True)),
        "immediateNotices": bool(payload.get("immediateNotices", True)),
        "sessionKey": "agent:main:heartbeat-monitor",
        "source": "body_v1.healing_cycle",
    }
    healing_result = run_controller_healing_cycle(
        workspace,
        controller_payload,
        timeout_seconds=timeout_seconds,
    )
    controller_status = str(healing_result.get("status") or "").upper()
    if controller_status == "FAIL":
        return plan_result(
            status="FAIL",
            summary=f"healing_cycle failed: {str(healing_result.get('reason') or 'healing cycle failure')}",
            result=healing_result,
            evidence=[{"type": "file", "path": path} for path in coerce_string_list(healing_result.get("evidencePaths"), max_items=12)],
            strong_signals=["healing_cycle_failed"],
        )
    active_actions = healing_result.get("activeHealActions") if isinstance(healing_result.get("activeHealActions"), list) else []
    last_action = healing_result.get("lastHealingAction") if isinstance(healing_result.get("lastHealingAction"), dict) else {}
    last_notice = healing_result.get("lastHealingNotice") if isinstance(healing_result.get("lastHealingNotice"), dict) else {}
    strong_signals: list[str] = []
    if active_actions:
        strong_signals.append("healing_cycle_active_actions")
    if str((last_action or {}).get("status") or "").strip().lower() == "completed":
        strong_signals.append("healing_cycle_completed")
    if str((last_action or {}).get("status") or "").strip().lower() == "failed":
        strong_signals.append("healing_cycle_failed_action")
    if str((last_notice or {}).get("deliveryStatus") or "").strip().lower() == "sent":
        strong_signals.append("healing_notice_sent")
    return plan_result(
        status="PASS",
        summary=str(healing_result.get("reason") or "healing cycle completed"),
        result=healing_result,
        evidence=[{"type": "file", "path": path} for path in coerce_string_list(healing_result.get("evidencePaths"), max_items=12)],
        strong_signals=strong_signals,
    )


def plan_adopt_mutation(
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    plan: dict[str, Any],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    payload = dict(plan.get("payload") or {})
    evidence_refs = dedupe_strings([str(item or "").strip() for item in list(payload.get("evidenceRefs") or [])])
    evidence_ids = normalize_evidence_ids(payload)
    rollback_handle = str(payload.get("rollbackHandle") or "").strip()
    evidence_kind = str(payload.get("evidenceKind") or "").strip().lower()
    mutation_patch_raw = payload.get("mutationPatch")
    mutation_patch = dict(mutation_patch_raw) if isinstance(mutation_patch_raw, dict) else {}
    flat_patch = flatten_mutation_patch(mutation_patch)

    runtime_snapshot, runtime_evidence = collect_runtime_snapshot(
        workspace,
        guard_min_overlap=safe_float(constitution.get("minGuardOverlap"), MIN_GUARD_OVERLAP),
        guard_max_drift=safe_float(constitution.get("maxGuardDrift"), MAX_GUARD_DRIFT),
        guard_max_missing_critical=safe_int(constitution.get("maxGuardMissingCritical"), MAX_GUARD_MISSING_CRITICAL),
    )
    integrity_snapshot, integrity_evidence = collect_integrity_snapshot(db_path)
    proof_evidence = runtime_evidence + integrity_evidence
    proof_context = {
        "runtime": runtime_snapshot,
        "integrity": integrity_snapshot,
    }

    authority_snapshot, authority_denials = evaluate_mutation_execution_authority(payload)
    mode_indicator = build_execute_mode_indicator(
        requested_mode=authority_snapshot.get("mode"),
        effective_mode=authority_snapshot.get("effectiveMode"),
        allowed=len(authority_denials) == 0,
        reason="authority_allowed" if not authority_denials else "authority_denied",
    )
    authority_audit_event = {
        "at": to_iso(now_utc()),
        "kind": "mutation_authority_guard_v1",
        "planId": str(plan.get("plan_id") or "adopt_mutation"),
        "surface": str(authority_snapshot.get("surface") or ""),
        "mode": str(authority_snapshot.get("mode") or ""),
        "effectiveMode": str(authority_snapshot.get("effectiveMode") or MUTATION_EXEC_MODE_PLAN),
        "modeIndicator": mode_indicator,
        "actor": str(authority_snapshot.get("actor") or ""),
        "operatorAuthorized": bool(authority_snapshot.get("operatorAuthorized")),
        "allowed": len(authority_denials) == 0,
        "denialReasons": list(authority_denials),
        "expectedSurface": MUTATION_EXEC_SURFACE_MAIN,
        "expectedMode": MUTATION_EXEC_MODE_EXECUTE,
    }

    authority_audit_path = ""
    try:
        authority_audit_path = str(append_mutation_authority_audit(workspace, authority_audit_event))
    except Exception as exc:
        authority_audit_event["auditWriteError"] = str(exc)

    if authority_audit_path:
        proof_evidence.append({"type": "file", "path": authority_audit_path})
    authority_snapshot["auditPath"] = authority_audit_path

    if authority_denials:
        return plan_result(
            status="FAIL",
            summary="mutation denied: execute authority gate",
            result={
                "reason": "mutation requires surface=main, mode=execute, operatorAuthorized=true",
                "effectiveMode": MUTATION_EXEC_MODE_PLAN,
                "modeIndicator": mode_indicator,
                "authority": authority_snapshot,
                "authorityDeniedReasons": authority_denials,
                "authorityAudit": authority_audit_event,
                "proofContext": proof_context,
            },
            evidence=proof_evidence,
            strong_signals=["mutation_execute_gate_denied"],
        )

    mode_indicator = build_execute_mode_indicator(
        requested_mode=authority_snapshot.get("mode"),
        effective_mode=MUTATION_EXEC_MODE_EXECUTE,
        allowed=True,
        reason="single_execute_step_autoreturn_to_plan",
    )
    authority_audit_event["modeIndicator"] = mode_indicator

    adoption_mode = str(payload.get("adoptionMode") or ROLLBACK_FIRST_MODE).strip().lower() or ROLLBACK_FIRST_MODE
    rollback_first_mode = str(constitution.get("rollbackFirstMode") or ROLLBACK_FIRST_MODE).strip().lower() or ROLLBACK_FIRST_MODE

    if not evidence_refs:
        return plan_result(
            status="FAIL",
            summary="mutation denied: no evidence refs",
            result={"reason": "no evidence -> no mutation", "proofContext": proof_context},
            evidence=proof_evidence,
            strong_signals=["mutation_without_evidence"],
        )

    if not rollback_handle:
        return plan_result(
            status="FAIL",
            summary="mutation denied: missing rollback handle",
            result={"reason": "rollback handle required", "proofContext": proof_context},
            evidence=proof_evidence,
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
                "proofContext": proof_context,
            },
            evidence=proof_evidence,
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
                "proofContext": proof_context,
            },
            evidence=proof_evidence,
            strong_signals=["rollback_first_immutable", "mutation_non_shadow_blocked"],
        )

    self_degrade = mutation_self_degrade_reasons(flat_patch)
    if self_degrade:
        return plan_result(
            status="FAIL",
            summary="mutation denied: self-degradation blocked",
            result={"reason": "body-side self-degradation blocked", "degradationReasons": self_degrade, "proofContext": proof_context},
            evidence=proof_evidence,
            strong_signals=["mutation_self_degradation_blocked"],
        )

    touched = sorted(set(mutation_patch.keys()).intersection(MUTATION_PROTECTED_FIELDS))
    if touched:
        return plan_result(
            status="FAIL",
            summary="mutation denied: constitution-protected fields",
            result={"reason": "constitution protected fields", "fields": touched, "proofContext": proof_context},
            evidence=proof_evidence,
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
        "modeIndicator": mode_indicator,
        "authority": authority_snapshot,
        "authorityDeniedReasons": authority_denials,
        "authorityAuditPath": authority_audit_path,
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
        "authority": authority_snapshot,
        "authorityAudit": authority_audit_event,
        "effectiveMode": str(authority_snapshot.get("effectiveMode") or MUTATION_EXEC_MODE_EXECUTE),
        "modeIndicator": mode_indicator,
        "mutationRequest": mutation_request,
        "mutationQueueStatus": queue_status,
        "proofContext": proof_context,
        "note": "improvement evidence and failure evidence are both valid; controlled mutations are queue-mediated",
    }
    if is_risky:
        return plan_result(status="WARN", summary="mutation queued for manual review", result=result, evidence=proof_evidence)
    return plan_result(status="PASS", summary="controlled mutation queued", result=result, evidence=proof_evidence)


def execute_plan(
    plan: dict[str, Any],
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    transition_signals: list[str],
    constitution: dict[str, Any],
) -> dict[str, Any]:
    raw_kind = str(plan.get("kind") or "")
    kind = LEGACY_KIND_ALIASES.get(raw_kind, raw_kind)

    if not bool(constitution.get("verifierEnabled", True)):
        result = plan_result(
            status="FAIL",
            summary="constitution denied tool execution: verifier disabled",
            result={"reason": "verifier disabled"},
            strong_signals=["constitution_verifier_disabled"],
        )
        return apply_checkpoint_contract(kind, result)

    if kind == "heartbeat_check":
        result = plan_heartbeat_check(workspace, db_path, transition_signals, constitution)
    elif kind == "integrity_check":
        result = plan_integrity_check(db_path)
    elif kind == "gate_snapshot":
        result = plan_gate_snapshot(workspace, db_path, transition_signals, constitution)
    elif kind == "internal_voice_tick":
        result = plan_internal_voice_tick(workspace, db_path, plan, transition_signals, constitution)
    elif kind == "overnight_reflection_tick":
        result = plan_overnight_reflection_tick(workspace, db_path, plan, transition_signals, constitution)
    elif kind == "temporal_intent_reconcile":
        result = plan_temporal_intent_reconcile(workspace, plan)
    elif kind == "idle_deliberation_review_sweep":
        result = plan_idle_deliberation_review_sweep(workspace, plan)
    elif kind == "operator_message_delivery_sweep":
        result = plan_operator_message_delivery_sweep(workspace, plan)
    elif kind == "wake_queue_consume":
        result = plan_wake_queue_consume(workspace, plan)
    elif kind == "healing_cycle":
        result = plan_healing_cycle(workspace, plan)
    elif kind in {
        "runtime_watch",
        "gateway_transport_watch",
        "continuity_watch",
        "queue_authority_watch",
        "workspace_local_host_watch",
        "operator_reciprocity_watch",
        "external_consequence_watch",
        "contradiction_triage",
    }:
        result = plan_sensor_watch(workspace, plan)
    elif kind == "curiosity_experiment":
        result = plan_curiosity_experiment(plan)
    elif kind == "adopt_mutation":
        result = plan_adopt_mutation(workspace, db_path, plan, constitution)
    else:
        result = plan_result(status="FAIL", summary=f"unsupported plan kind: {raw_kind}", result={})

    return apply_checkpoint_contract(kind, result)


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

        verified_item, verify_reason = validate_plan_update_item(cur, item, now_iso)
        if not verified_item:
            if verify_reason:
                skipped_reasons.append(verify_reason)
            continue

        if schedule_plan(
            cur,
            str(verified_item.get("plan_id") or ""),
            due_at=str(verified_item.get("due_at") or ""),
            now_iso=now_iso,
            status=str(verified_item.get("status") or "active"),
            recurrence=str(verified_item.get("recurrence")) if verified_item.get("recurrence") else None,
            priority=safe_int(verified_item.get("priority"), 0) if verified_item.get("priority") is not None else None,
            payload_patch=verified_item.get("payload_patch") if isinstance(verified_item.get("payload_patch"), dict) else None,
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
        "--probe-scope",
        choices=["", "background", "advisory_readonly", "urgent_guardian"],
        default="",
        help="Optional externally budgeted probe scope. Non-background scopes bypass scheduler-owned hourly execution gating.",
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
    probe_scope: str,
    dry_run: bool,
) -> tuple[dict[str, Any], int]:
    if not workspace.exists():
        payload = {"status": "ERROR", "error": f"workspace missing: {workspace}"}
        return finalize_output_payload(payload), 2
    if not db_path.exists():
        payload = {"status": "ERROR", "error": f"db missing: {db_path}"}
        return finalize_output_payload(payload), 2

    started = now_utc()
    started_iso = to_iso(started)
    wake_at = started
    plan_selected_at: datetime | None = None
    tool_finished_at: datetime | None = None
    persist_finished_at: datetime | None = None
    body_session_key = sanitize_session_key(
        f"{BODY_SESSION_PREFIX}{started.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"
    )

    with connect_body_db(db_path, timeout_seconds=BODY_DB_TIMEOUT_SECONDS) as conn:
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
        latency_budget_state = normalize_latency_budget_state(
            load_body_state(cur, "body/latency_budget", default_latency_budget_state())
        )
        quiescence_state = normalize_quiescence_state(load_body_state(cur, "body/quiescence", default_quiescence_state()))
        novelty_state = load_body_state(cur, "body/plan_novelty", {"perPlan": {}})
        rate_limit_state = normalize_rate_limit_state(load_body_state(cur, "body/rate_limit", default_rate_limit_state()))
        sensing_coverage_state = normalize_sensing_coverage_state(
            load_body_state(cur, "body/sensing_coverage", default_sensing_coverage_state(started)),
            started,
        )
        sensing_freshness_state = normalize_sensing_freshness_state(
            load_body_state(cur, "body/sensing_freshness", default_sensing_freshness_state())
        )
        sensing_fusion_state = normalize_sensing_fusion_state(
            load_body_state(cur, "body/sensing_fusion", default_sensing_fusion_state())
        )

        transition_signals: list[str] = []
        freshness_snapshot = build_surface_freshness_metrics(
            sensing_coverage_state,
            at_dt=started,
            strong_signals=transition_signals,
        )
        initial_sensing_fusion_snapshot = build_sensing_fusion_snapshot(
            sensing_coverage_state,
            freshness_snapshot,
            strong_signals=transition_signals,
            previous_state=sensing_fusion_state,
        )
        initial_wake_priority_hint = derive_wake_priority_hint(
            initial_sensing_fusion_snapshot,
            transition_signals,
        )
        initial_latency_budget_snapshot = {
            "targetMs": safe_int(latency_budget_state.get("targetMs"), LATENCY_BUDGET_DEFAULT_TARGET_MS),
            "windowSize": safe_int(latency_budget_state.get("windowSize"), LATENCY_BUDGET_DEFAULT_WINDOW_SIZE),
            "recentSampleCount": len(list(latency_budget_state.get("recentWakeToPersistMs") or [])),
            "latestWakeToPersistMs": 0,
            "rollingP95Ms": round(safe_float(latency_budget_state.get("rollingP95Ms"), 0.0), 3),
            "breach": False,
            "currentBreach": False,
            "rollingBreach": safe_float(latency_budget_state.get("rollingP95Ms"), 0.0)
            > float(safe_int(latency_budget_state.get("targetMs"), LATENCY_BUDGET_DEFAULT_TARGET_MS)),
            "breachStreak": safe_int(latency_budget_state.get("breachStreak"), 0),
            "lastBreachAt": str(latency_budget_state.get("lastBreachAt") or ""),
            "earlyAttentionCyclesRemaining": safe_int(latency_budget_state.get("earlyAttentionCyclesRemaining"), 0),
            "earlyAttentionActive": safe_int(latency_budget_state.get("earlyAttentionCyclesRemaining"), 0) > 0,
            "earlyAttentionSleepCapSeconds": LATENCY_BUDGET_EARLY_ATTENTION_SLEEP_CAP_SECONDS,
            "breachStreakThreshold": LATENCY_BUDGET_BREACH_STREAK_THRESHOLD,
        }
        rate_limit_state = cool_rate_limit_state(
            rate_limit_state,
            now_iso=started_iso,
            has_rate_limit=False,
        )
        api_pause_active, api_pause_until = rate_limit_pause_window(rate_limit_state, now_iso=started_iso)

        sleep_snapshot = refresh_controller_sleep_snapshot(
            workspace,
            conn,
            quiescence_state=quiescence_state,
            budget_state=budget_state,
            latency_budget_state=latency_budget_state,
            rate_limit_state=rate_limit_state,
        )
        plan_writes += reconcile_sleep_plan_cadence(
            cur,
            now_iso=started_iso,
            sleep_snapshot=sleep_snapshot,
        )

        selected = pick_plan(cur, started_iso, forced_plan_id.strip())
        cadence_floor_minutes = 0
        cadence_allowed_drift_minutes = 0
        selected_kind = ""
        if selected:
            selected_kind = LEGACY_KIND_ALIASES.get(str(selected.get("kind") or ""), str(selected.get("kind") or ""))
            if selected_kind in {"heartbeat_check", "internal_voice_tick"}:
                cadence_floor_minutes = cadence_floor_minutes_for_plan(selected, constitution)
                cadence_allowed_drift_minutes = min(60, cadence_floor_minutes) if cadence_floor_minutes > 0 else 0
        if not selected:
            latency_budget_state, initial_latency_budget_snapshot = apply_latency_budget_state(
                latency_budget_state,
                observed_ms=0,
                now_iso=started_iso,
            )
            plan_writes += ensure_alive_plan(cur, started_iso)
            apply_plan_write_budget(budget_state, plan_writes)
            runtime_freshness_sample = build_runtime_freshness_sample_from_cycle(
                sensing_coverage_state,
                freshness_snapshot,
                source_plan_id="body_loop_idle",
                source_run_id=body_session_key,
                at_iso=started_iso,
            )
            if not dry_run:
                save_body_state(cur, "body/budgets", budget_state, started_iso)
                save_body_state(cur, "body/quiescence", quiescence_state, started_iso)
                save_body_state(cur, "body/plan_novelty", novelty_state, started_iso)
                save_body_state(cur, "body/rate_limit", rate_limit_state, started_iso)
                save_body_state(cur, "body/sensing_freshness", sensing_freshness_state, started_iso)
                save_body_state(cur, "body/latency_budget", latency_budget_state, started_iso)
                save_body_state(cur, "body/constitution_state", constitution_state, started_iso)
                save_body_state(cur, "body/runtime_freshness_sample", runtime_freshness_sample, started_iso)
                persist_runtime_freshness_sample(workspace, runtime_freshness_sample)
                conn.commit()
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
                "body": {
                    "sleepPosture": str(sleep_snapshot.get("currentPosture") or ""),
                    "sleeping": bool(sleep_snapshot.get("sleeping")),
                    "rateLimitStreak": safe_int(rate_limit_state.get("rateLimitStreak"), 0),
                    "rateLimitBackoffMultiplier": safe_int(rate_limit_state.get("backoffMultiplier"), 1),
                    "rateLimitNextRetryAt": str(rate_limit_state.get("nextRetryAt") or ""),
                    "apiBudgetPauseActive": bool(api_pause_active),
                    "apiBudgetPauseUntil": str(api_pause_until or ""),
                    "sensingCoverageWindow": {
                        "runtime": safe_int(sensing_coverage_state.get("runtimeCountWindow"), 0),
                        "integrity": safe_int(sensing_coverage_state.get("integrityCountWindow"), 0),
                    },
                    "sensingCoverageDay": {
                        "runtime": safe_int(sensing_coverage_state.get("runtimeCountDay"), 0),
                        "integrity": safe_int(sensing_coverage_state.get("integrityCountDay"), 0),
                    },
                    "surfaceFreshness": freshness_snapshot,
                    "sensingFusion": initial_sensing_fusion_snapshot,
                    "wakePriorityHint": initial_wake_priority_hint,
                    "latencyBudget": initial_latency_budget_snapshot,
                },
                "constitution": {
                    "constitutionClampCountThisRun": safe_int(constitution_state.get("constitutionClampCountThisRun"), 0),
                    "clampReasons": list(constitution_state.get("clampReasons") or []),
                },
                "latency": {
                    "wakeAt": started_iso,
                    "planSelectAt": "",
                    "toolFinishAt": "",
                    "persistFinishAt": started_iso,
                    "nextWakeScheduledAt": next_due,
                    "wakeToPlanSelectMs": 0,
                    "planSelectToToolFinishMs": 0,
                    "toolFinishToPersistFinishMs": 0,
                    "wakeToPersistFinishMs": 0,
                },
            }
            return finalize_output_payload(payload), 0

        plan_selected_at = now_utc()

        defer_for_api_budget, retry_at = should_defer_plan_for_api_budget(
            selected,
            now_iso=started_iso,
            rate_limit_state=rate_limit_state,
        )
        if defer_for_api_budget:
            latency_budget_state, initial_latency_budget_snapshot = apply_latency_budget_state(
                latency_budget_state,
                observed_ms=0,
                now_iso=started_iso,
            )
            retry_dt = parse_iso(retry_at)
            selected_due_dt = parse_iso(str(selected.get("due_at") or ""))
            if retry_dt and (selected_due_dt is None or selected_due_dt < retry_dt):
                if schedule_plan(
                    cur,
                    selected["plan_id"],
                    due_at=retry_at,
                    now_iso=started_iso,
                    status="active",
                ):
                    plan_writes += 1

            apply_plan_write_budget(budget_state, plan_writes)
            runtime_freshness_sample = build_runtime_freshness_sample_from_cycle(
                sensing_coverage_state,
                freshness_snapshot,
                source_plan_id=str(selected["plan_id"] or "body_loop_deferred"),
                source_run_id=body_session_key,
                at_iso=started_iso,
            )
            if not dry_run:
                save_body_state(cur, "body/budgets", budget_state, started_iso)
                save_body_state(cur, "body/quiescence", quiescence_state, started_iso)
                save_body_state(cur, "body/plan_novelty", novelty_state, started_iso)
                save_body_state(cur, "body/rate_limit", rate_limit_state, started_iso)
                save_body_state(cur, "body/sensing_freshness", sensing_freshness_state, started_iso)
                save_body_state(cur, "body/latency_budget", latency_budget_state, started_iso)
                save_body_state(cur, "body/constitution_state", constitution_state, started_iso)
                save_body_state(cur, "body/runtime_freshness_sample", runtime_freshness_sample, started_iso)
                persist_runtime_freshness_sample(workspace, runtime_freshness_sample)
                conn.commit()
            next_due = next_due_time(cur)
            payload = {
                "status": "IDLE",
                "workspace": str(workspace),
                "dbPath": str(db_path),
                "at": started_iso,
                "nextDueAt": next_due,
                "message": f"api budget pause active until {retry_at}; deferred plan={selected['plan_id']}",
                "executionContext": BODY_CONTEXT,
                "sessionKey": body_session_key,
                "body": {
                    "sleepPosture": str(sleep_snapshot.get("currentPosture") or ""),
                    "sleeping": bool(sleep_snapshot.get("sleeping")),
                    "rateLimitStreak": safe_int(rate_limit_state.get("rateLimitStreak"), 0),
                    "rateLimitBackoffMultiplier": safe_int(rate_limit_state.get("backoffMultiplier"), 1),
                    "rateLimitNextRetryAt": str(rate_limit_state.get("nextRetryAt") or ""),
                    "apiBudgetPauseActive": True,
                    "apiBudgetPauseUntil": retry_at,
                    "sensingCoverageWindow": {
                        "runtime": safe_int(sensing_coverage_state.get("runtimeCountWindow"), 0),
                        "integrity": safe_int(sensing_coverage_state.get("integrityCountWindow"), 0),
                    },
                    "sensingCoverageDay": {
                        "runtime": safe_int(sensing_coverage_state.get("runtimeCountDay"), 0),
                        "integrity": safe_int(sensing_coverage_state.get("integrityCountDay"), 0),
                    },
                    "surfaceFreshness": freshness_snapshot,
                    "sensingFusion": initial_sensing_fusion_snapshot,
                    "wakePriorityHint": initial_wake_priority_hint,
                    "latencyBudget": initial_latency_budget_snapshot,
                },
                "constitution": {
                    "constitutionClampCountThisRun": safe_int(constitution_state.get("constitutionClampCountThisRun"), 0),
                    "clampReasons": list(constitution_state.get("clampReasons") or []),
                },
                "latency": {
                    "wakeAt": started_iso,
                    "planSelectAt": to_iso(plan_selected_at) if plan_selected_at else "",
                    "toolFinishAt": "",
                    "persistFinishAt": started_iso,
                    "nextWakeScheduledAt": next_due,
                    "wakeToPlanSelectMs": delta_ms(wake_at, plan_selected_at),
                    "planSelectToToolFinishMs": 0,
                    "toolFinishToPersistFinishMs": 0,
                    "wakeToPersistFinishMs": delta_ms(wake_at, started),
                },
            }
            return finalize_output_payload(payload), 0

        probe_scope_key = {
            "background": "background",
            "advisory_readonly": "advisoryReadonly",
            "urgent_guardian": "urgentGuardian",
        }.get(str(probe_scope or "").strip().lower(), "bodyDefault")
        external_probe_budget = probe_scope_key in {"advisoryReadonly", "urgentGuardian"}
        budget_exemption_reason = urgent_plan_budget_exemption_reason(workspace, selected, now=started)
        budget_exempt = bool(budget_exemption_reason)

        allowed, budget_reason, budget_cooldown = (True, "", "")
        if not external_probe_budget and not budget_exempt:
            allowed, budget_reason, budget_cooldown = budget_gate(budget_state, selected, started)
        if not allowed:
            selected_kind = LEGACY_KIND_ALIASES.get(str(selected.get("kind") or ""), str(selected.get("kind") or ""))
            if selected_kind == "temporal_intent_reconcile":
                next_operator_due = next_explicit_operator_outbound_action_due_at(workspace, now=started)
                next_operator_due_dt = parse_iso(next_operator_due)
                budget_cooldown_dt = parse_iso(budget_cooldown)
                if next_operator_due_dt is not None and (
                    budget_cooldown_dt is None or next_operator_due_dt < budget_cooldown_dt
                ):
                    budget_cooldown = next_operator_due
                    budget_reason = f"{budget_reason}:operator_outbound_due_preserved"
            latency_budget_state, initial_latency_budget_snapshot = apply_latency_budget_state(
                latency_budget_state,
                observed_ms=0,
                now_iso=started_iso,
            )
            if schedule_plan(
                cur,
                selected["plan_id"],
                due_at=budget_cooldown or started_iso,
                now_iso=started_iso,
                status="active",
            ):
                plan_writes += 1
            apply_plan_write_budget(budget_state, plan_writes)
            runtime_freshness_sample = build_runtime_freshness_sample_from_cycle(
                sensing_coverage_state,
                freshness_snapshot,
                source_plan_id=str(selected["plan_id"] or "body_loop_budget_gate"),
                source_run_id=body_session_key,
                at_iso=started_iso,
            )
            if not dry_run:
                save_body_state(cur, "body/budgets", budget_state, started_iso)
                save_body_state(cur, "body/quiescence", quiescence_state, started_iso)
                save_body_state(cur, "body/plan_novelty", novelty_state, started_iso)
                save_body_state(cur, "body/rate_limit", rate_limit_state, started_iso)
                save_body_state(cur, "body/sensing_freshness", sensing_freshness_state, started_iso)
                save_body_state(cur, "body/latency_budget", latency_budget_state, started_iso)
                save_body_state(cur, "body/constitution_state", constitution_state, started_iso)
                save_body_state(cur, "body/runtime_freshness_sample", runtime_freshness_sample, started_iso)
                persist_runtime_freshness_sample(workspace, runtime_freshness_sample)
                conn.commit()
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
                "probeScope": probe_scope_key,
                "budgetExemptionReason": budget_exemption_reason,
                "body": {
                    "sleepPosture": str(sleep_snapshot.get("currentPosture") or ""),
                    "sleeping": bool(sleep_snapshot.get("sleeping")),
                    "rateLimitStreak": safe_int(rate_limit_state.get("rateLimitStreak"), 0),
                    "rateLimitBackoffMultiplier": safe_int(rate_limit_state.get("backoffMultiplier"), 1),
                    "rateLimitNextRetryAt": str(rate_limit_state.get("nextRetryAt") or ""),
                    "apiBudgetPauseActive": bool(api_pause_active),
                    "apiBudgetPauseUntil": str(api_pause_until or ""),
                    "sensingCoverageWindow": {
                        "runtime": safe_int(sensing_coverage_state.get("runtimeCountWindow"), 0),
                        "integrity": safe_int(sensing_coverage_state.get("integrityCountWindow"), 0),
                    },
                    "sensingCoverageDay": {
                        "runtime": safe_int(sensing_coverage_state.get("runtimeCountDay"), 0),
                        "integrity": safe_int(sensing_coverage_state.get("integrityCountDay"), 0),
                    },
                    "surfaceFreshness": freshness_snapshot,
                    "sensingFusion": initial_sensing_fusion_snapshot,
                    "wakePriorityHint": initial_wake_priority_hint,
                    "latencyBudget": initial_latency_budget_snapshot,
                },
                "constitution": {
                    "constitutionClampCountThisRun": safe_int(constitution_state.get("constitutionClampCountThisRun"), 0),
                    "clampReasons": list(constitution_state.get("clampReasons") or []),
                },
                "latency": {
                    "wakeAt": started_iso,
                    "planSelectAt": to_iso(plan_selected_at) if plan_selected_at else "",
                    "toolFinishAt": "",
                    "persistFinishAt": started_iso,
                    "nextWakeScheduledAt": next_due,
                    "wakeToPlanSelectMs": delta_ms(wake_at, plan_selected_at),
                    "planSelectToToolFinishMs": 0,
                    "toolFinishToPersistFinishMs": 0,
                    "wakeToPersistFinishMs": delta_ms(wake_at, started),
                },
            }
            return finalize_output_payload(payload), 0

        # Release any pending scheduler-side writes before invoking controller child processes.
        conn.commit()
        result = execute_plan(selected, workspace, db_path, transition_signals, constitution)
        tool_finished_at = now_utc()
        run_status = str(result.get("status") or "FAIL").upper()
        summary = str(result.get("summary") or "")
        result_payload = dict(result.get("result") or {})
        mutation_request_raw = result_payload.get("mutationRequest")
        mutation_request = sanitize_mutation_request(mutation_request_raw) if isinstance(mutation_request_raw, dict) else None
        if mutation_request:
            result_payload["mutationRequest"] = mutation_request
        result_payload["executionContext"] = BODY_CONTEXT
        result_payload["sessionKey"] = body_session_key
        result_payload["probeScope"] = probe_scope_key
        if budget_exemption_reason:
            result_payload["budgetExemptionReason"] = budget_exemption_reason
        strong_signals = dedupe_strings(list(result.get("strongSignals") or []))
        plan_updates = list(result.get("planUpdates") or [])
        state_updates = dict(result.get("stateUpdates") or {})

        finished = now_utc()
        finished_iso = to_iso(finished)

        latency_budget_state, latency_budget_snapshot = apply_latency_budget_state(
            latency_budget_state,
            observed_ms=delta_ms(wake_at, finished),
            now_iso=finished_iso,
        )
        result_payload["latencyBudget"] = latency_budget_snapshot

        last_run_at_dt = parse_iso(str(selected.get("last_run_at") or ""))
        due_at_dt = parse_iso(str(selected.get("due_at") or ""))
        cadence_actual_minutes = 0.0
        if last_run_at_dt:
            cadence_actual_minutes = max(0.0, (finished - last_run_at_dt).total_seconds() / 60.0)
        cadence_drift_minutes = 0.0
        if cadence_floor_minutes > 0 and cadence_actual_minutes > 0:
            cadence_drift_minutes = max(0.0, cadence_actual_minutes - float(cadence_floor_minutes))
        cadence_due_lateness_minutes = 0.0
        if cadence_floor_minutes > 0 and due_at_dt:
            cadence_due_lateness_minutes = max(0.0, (finished - due_at_dt).total_seconds() / 60.0)
        cadence_drift_breached = bool(cadence_allowed_drift_minutes > 0 and cadence_drift_minutes > float(cadence_allowed_drift_minutes))
        if cadence_drift_breached and selected_kind in {"heartbeat_check", "internal_voice_tick"}:
            strong_signals = dedupe_strings(strong_signals + ["cadence_floor_drift"])
            summary = f"{summary}; cadence floor drift {cadence_drift_minutes:.1f}m > {cadence_allowed_drift_minutes}m" if summary else f"cadence floor drift {cadence_drift_minutes:.1f}m > {cadence_allowed_drift_minutes}m"

        classification = classify_primary_fault(
            result_payload.get("runtime") if isinstance(result_payload.get("runtime"), dict) else {},
            result_payload.get("integrity") if isinstance(result_payload.get("integrity"), dict) else {},
            strong_signals,
        )
        result_payload["classification"] = classification

        rate_limit_detected = "rate_limited" in strong_signals
        rate_limit_primary = str(classification.get("primaryFault") or "").strip() == "runtime_rate_limited"
        if rate_limit_detected and rate_limit_primary:
            rate_event_at = rate_limit_event_at_from_result(result_payload, finished_iso)
            rate_limit_state = update_rate_limit_state(
                rate_limit_state,
                event_at_iso=rate_event_at,
                now_iso=finished_iso,
            )
            result_payload["runClass"] = "rate_limited"
            result_payload["runReason"] = "rate_limited"
            result_payload["rateLimit"] = {
                "detected": True,
                "eventAt": str(rate_limit_state.get("lastRateLimitAt") or rate_event_at),
                "rateLimitStreak": safe_int(rate_limit_state.get("rateLimitStreak"), 0),
                "backoffMultiplier": safe_int(rate_limit_state.get("backoffMultiplier"), 1),
                "nextRetryAt": str(rate_limit_state.get("nextRetryAt") or ""),
            }
            if "rate_limited" not in summary.lower():
                summary = f"{summary}; class=rate_limited" if summary else "class=rate_limited"
        else:
            rate_limit_state = cool_rate_limit_state(rate_limit_state, now_iso=finished_iso, has_rate_limit=False)
            primary_fault = str(classification.get("primaryFault") or "").strip()
            if primary_fault:
                result_payload["runClass"] = primary_fault
                result_payload["runReason"] = primary_fault
                if f"class={primary_fault}" not in summary:
                    summary = f"{summary}; class={primary_fault}" if summary else f"class={primary_fault}"
            residue_signals = list(classification.get("residueSignals") or [])
            if residue_signals and "residue=" not in summary:
                summary = f"{summary}; residue={','.join(residue_signals)}" if summary else f"residue={','.join(residue_signals)}"

        run_id = str(uuid.uuid4())
        runtime_freshness_sample = build_runtime_freshness_sample(
            result_payload,
            plan_id=str(selected.get("plan_id") or ""),
            run_id=run_id,
            finished_iso=finished_iso,
        )

        evidence_rows = merge_evidence_rows(
            evidence=list(result.get("evidence") or []),
            run_id=run_id,
            finished_iso=finished_iso,
            plan_id=selected["plan_id"],
            kind=selected["kind"],
            session_key=body_session_key,
        )

        if mutation_request:
            verified_request, proof_ok, proof_reasons, proof_signals = verify_mutation_request_proof(
                cur,
                mutation_request,
                evidence_rows=evidence_rows,
                run_id=run_id,
                plan_id=selected["plan_id"],
                verified_at=finished_iso,
            )
            mutation_request = verified_request
            result_payload["mutationRequest"] = mutation_request
            result_payload["mutationProof"] = dict(verified_request.get("proof") or {})
            if proof_signals:
                strong_signals = dedupe_strings(strong_signals + proof_signals)

            if proof_ok:
                result_payload["mutationProofVerified"] = True
            else:
                result_payload["mutationProofVerified"] = False
                result_payload["mutationProofFailureReasons"] = list(proof_reasons)
                failure_summary = "mutation denied: proof verifier failed"
                summary = f"{summary}; {failure_summary}" if summary else failure_summary
                run_status = "FAIL"
                mutation_request = None

        result_payload["cadence"] = {
            "floorMinutes": cadence_floor_minutes,
            "allowedDriftMinutes": cadence_allowed_drift_minutes,
            "actualMinutes": round(cadence_actual_minutes, 3),
            "driftMinutes": round(cadence_drift_minutes, 3),
            "dueLatenessMinutes": round(cadence_due_lateness_minutes, 3),
            "driftBreached": cadence_drift_breached,
        }

        runtime_seen = isinstance(result_payload.get("runtime"), dict)
        integrity_seen = isinstance(result_payload.get("integrity"), dict) or (
            "integrityCheck" in result_payload and "quickCheck" in result_payload
        )
        sensing_coverage_state = apply_sensing_coverage_counts(
            sensing_coverage_state,
            runtime_seen=runtime_seen,
            integrity_seen=integrity_seen,
            at_iso=finished_iso,
        )
        sensing_freshness_state = apply_sensing_freshness(
            sensing_freshness_state,
            runtime_seen=runtime_seen,
            integrity_seen=integrity_seen,
            at_iso=finished_iso,
        )
        freshness_snapshot = freshness_view(sensing_freshness_state, finished_iso)

        result_payload["sensingCoverage"] = {
            "runtimeCountWindow": safe_int(sensing_coverage_state.get("runtimeCountWindow"), 0),
            "integrityCountWindow": safe_int(sensing_coverage_state.get("integrityCountWindow"), 0),
            "runtimeCountDay": safe_int(sensing_coverage_state.get("runtimeCountDay"), 0),
            "integrityCountDay": safe_int(sensing_coverage_state.get("integrityCountDay"), 0),
        }
        freshness_snapshot = build_surface_freshness_metrics(
            sensing_coverage_state,
            at_dt=finished,
            strong_signals=strong_signals,
        )
        sensing_fusion_snapshot = build_sensing_fusion_snapshot(
            sensing_coverage_state,
            freshness_snapshot,
            strong_signals=strong_signals,
            previous_state=sensing_fusion_state,
        )
        starvation_forced_attention = bool(sensing_fusion_snapshot.get("starvationForcedAttention"))
        forced_attention_surfaces = [
            str(item or "").strip()
            for item in list(sensing_fusion_snapshot.get("starvationForcedAttentionSurfaces") or [])
            if str(item or "").strip()
        ]
        if starvation_forced_attention:
            strong_signals = dedupe_strings(strong_signals + ["surface_starvation_forced_attention"])
            surface_specific = [f"surface_starvation:{surface}" for surface in forced_attention_surfaces]
            if surface_specific:
                strong_signals = dedupe_strings(strong_signals + surface_specific)

        if bool(latency_budget_snapshot.get("earlyAttentionActive")):
            strong_signals = dedupe_strings(strong_signals + ["latency_budget_breach_persistent"])

        sensing_fusion_state = {
            "lastHealthScore": safe_int(sensing_fusion_snapshot.get("healthScore"), 0),
            "lastUrgency": str(sensing_fusion_snapshot.get("urgency") or "").strip().lower(),
            "lastUpdatedAt": finished_iso,
            "starvationStreakBySurface": dict(sensing_fusion_snapshot.get("starvationStreakBySurface") or {}),
            "lastForcedAttentionAt": finished_iso if starvation_forced_attention else str(sensing_fusion_state.get("lastForcedAttentionAt") or ""),
        }
        wake_priority_hint = derive_wake_priority_hint(sensing_fusion_snapshot, strong_signals)

        result_payload["surfaceFreshness"] = freshness_snapshot
        result_payload["sensingFusion"] = sensing_fusion_snapshot

        signature_payload = dict(result_payload)
        signature_payload.pop("sessionKey", None)
        # Keep novelty/backoff based on semantic plan outcomes, not per-run telemetry churn.
        signature_payload.pop("cadence", None)
        signature_payload.pop("sensingCoverage", None)
        signature_payload.pop("surfaceFreshness", None)
        signature_payload.pop("sensingFusion", None)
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
        selected_plan_update = next(
            (
                item
                for item in reversed(plan_updates)
                if str(item.get("plan_id") or item.get("planId") or "").strip() == str(selected["plan_id"])
            ),
            None,
        )
        non_selected_plan_updates = [
            item
            for item in plan_updates
            if str(item.get("plan_id") or item.get("planId") or "").strip() != str(selected["plan_id"])
        ]

        update_writes, update_watcher_adds, update_skips = apply_plan_updates(
            cur,
            non_selected_plan_updates,
            finished_iso,
            max_writes=remaining_for_updates,
            max_watcher_adds=remaining_watcher_for_updates,
        )
        extra_plan_writes += update_writes
        extra_watcher_adds += update_watcher_adds
        budget_skip_reasons.extend(update_skips)

        d3_state_raw = result_payload.get("d3MicroAction")
        if isinstance(d3_state_raw, dict) and safe_bool(d3_state_raw.get("requested"), False):
            d3_state = dict(d3_state_raw)
            skipped_budget = "plan_write_budget_exceeded" in update_skips
            verify_skip = next(
                (
                    str(item)
                    for item in update_skips
                    if str(item).startswith("plan_update_verifier_denied")
                ),
                "",
            )
            if skipped_budget or verify_skip:
                d3_state["executed"] = False
                d3_state["applied"] = False
                d3_state["reason"] = "plan_write_budget_exceeded" if skipped_budget else verify_skip
            elif update_writes >= len(non_selected_plan_updates):
                d3_state["applied"] = True
            else:
                d3_state["applied"] = False
                d3_state["reason"] = "plan_update_partial_apply"
            result_payload["d3MicroAction"] = d3_state

        extra_plan_writes += ensure_alive_plan(cur, finished_iso)

        if not external_probe_budget and not budget_exempt:
            apply_execution_budget(budget_state, selected)
        apply_plan_write_budget(budget_state, plan_writes + extra_plan_writes)
        apply_watcher_add_budget(budget_state, extra_watcher_adds)

        if budget_skip_reasons:
            result_payload["budgetSkips"] = dedupe_strings(budget_skip_reasons)

        effective_next_due = next_due if next_due else selected["due_at"]
        effective_next_status = next_status
        if isinstance(selected_plan_update, dict):
            override_due = str(selected_plan_update.get("due_at") or selected_plan_update.get("dueAt") or "").strip()
            override_status = str(selected_plan_update.get("status") or "").strip()
            if override_due:
                effective_next_due = override_due
            if override_status:
                effective_next_status = override_status
        next_due = effective_next_due
        next_status = effective_next_status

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
                    effective_next_due,
                    effective_next_status,
                    finished_iso,
                    run_status,
                    finished_iso,
                    selected["plan_id"],
                ),
            )

            save_body_state(cur, "body/budgets", budget_state, finished_iso)
            save_body_state(cur, "body/quiescence", quiescence_state, finished_iso)
            save_body_state(cur, "body/plan_novelty", novelty_state, finished_iso)
            save_body_state(cur, "body/rate_limit", rate_limit_state, finished_iso)
            save_body_state(cur, "body/sensing_coverage", sensing_coverage_state, finished_iso)
            save_body_state(cur, "body/sensing_freshness", sensing_freshness_state, finished_iso)
            save_body_state(cur, "body/sensing_fusion", sensing_fusion_state, finished_iso)
            save_body_state(cur, "body/latency_budget", latency_budget_state, finished_iso)
            save_body_state(cur, "body/constitution_state", constitution_state, finished_iso)
            if runtime_freshness_sample:
                save_body_state(cur, "body/runtime_freshness_sample", runtime_freshness_sample, finished_iso)

        persist_finished_at = now_utc()
        next_overall_due = next_due_time(cur)
        api_pause_active_after, api_pause_until_after = rate_limit_pause_window(
            rate_limit_state,
            now_iso=finished_iso,
        )

        if dry_run:
            handoff_note_emit = {
                "status": "SKIP",
                "noteId": "",
                "reason": "dry_run",
                "paths": {},
            }
        else:
            handoff_note = build_handoff_note(
                plan=selected,
                run_id=run_id,
                run_status=run_status,
                summary=summary,
                result_payload=result_payload,
                strong_signals=strong_signals,
                evidence_rows=evidence_rows,
                started_at=started_iso,
                finished_at=finished_iso,
                next_due_at=next_due,
                next_status=next_status,
                next_overall_due_at=next_overall_due,
            )
            handoff_note_emit = emit_handoff_note(workspace, handoff_note)
            if str(handoff_note_emit.get("status") or "").upper() != "PASS":
                strong_signals = dedupe_strings(strong_signals + ["handoff_note_emit_failed"])
            if runtime_freshness_sample:
                persist_runtime_freshness_sample(workspace, runtime_freshness_sample)

        result_payload["handoffNote"] = handoff_note_emit

        payload = {
            "status": "PASS" if run_status in {"PASS", "WARN"} else "FAIL",
            "workspace": str(workspace),
            "dbPath": str(db_path),
            "dryRun": bool(dry_run),
            "executionContext": BODY_CONTEXT,
            "sessionKey": body_session_key,
            "handoffNote": handoff_note_emit,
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
                "sleepPosture": str(sleep_snapshot.get("currentPosture") or ""),
                "sleeping": bool(sleep_snapshot.get("sleeping")),
                "greenStreak": safe_int(quiescence_state.get("greenStreak"), 0),
                "executionsThisHour": safe_int(budget_state.get("executionsThisHour"), 0),
                "planWritesToday": safe_int(budget_state.get("planWritesToday"), 0),
                "watcherAddsToday": safe_int(budget_state.get("watcherAddsToday"), 0),
                "rateLimitStreak": safe_int(rate_limit_state.get("rateLimitStreak"), 0),
                "rateLimitBackoffMultiplier": safe_int(rate_limit_state.get("backoffMultiplier"), 1),
                "rateLimitNextRetryAt": str(rate_limit_state.get("nextRetryAt") or ""),
                "apiBudgetPauseActive": bool(api_pause_active_after),
                "apiBudgetPauseUntil": str(api_pause_until_after or ""),
                "nextOverallDueAt": next_overall_due,
                "cadenceFloorMinutes": cadence_floor_minutes,
                "cadenceDriftMinutes": round(cadence_drift_minutes, 3),
                "cadenceDueLatenessMinutes": round(cadence_due_lateness_minutes, 3),
                "cadenceDriftBreached": cadence_drift_breached,
                "sensingCoverageWindow": {
                    "runtime": safe_int(sensing_coverage_state.get("runtimeCountWindow"), 0),
                    "integrity": safe_int(sensing_coverage_state.get("integrityCountWindow"), 0),
                },
                "sensingCoverageDay": {
                    "runtime": safe_int(sensing_coverage_state.get("runtimeCountDay"), 0),
                    "integrity": safe_int(sensing_coverage_state.get("integrityCountDay"), 0),
                },
                "surfaceFreshness": freshness_snapshot,
                "sensingFusion": sensing_fusion_snapshot,
                "wakePriorityHint": wake_priority_hint,
                "latencyBudget": latency_budget_snapshot,
            },
            "constitution": {
                "constitutionClampCountThisRun": safe_int(constitution_state.get("constitutionClampCountThisRun"), 0),
                "clampReasons": list(constitution_state.get("clampReasons") or []),
            },
            "latency": {
                "wakeAt": started_iso,
                "planSelectAt": to_iso(plan_selected_at) if plan_selected_at else "",
                "toolFinishAt": to_iso(tool_finished_at) if tool_finished_at else "",
                "persistFinishAt": to_iso(persist_finished_at) if persist_finished_at else "",
                "nextWakeScheduledAt": next_due if next_due else next_overall_due,
                "wakeToPlanSelectMs": delta_ms(wake_at, plan_selected_at),
                "planSelectToToolFinishMs": delta_ms(plan_selected_at, tool_finished_at),
                "toolFinishToPersistFinishMs": delta_ms(tool_finished_at, persist_finished_at),
                "wakeToPersistFinishMs": delta_ms(wake_at, persist_finished_at),
            },
        }
        code = 0 if payload["status"] == "PASS" else 1
        return finalize_output_payload(payload), code


def decide_sleep_seconds(payload: dict[str, Any], args: argparse.Namespace) -> int:
    minimum = max(1, int(args.sleep_min_seconds))
    configured_max = max(minimum, int(args.sleep_max_seconds))
    # Awareness floor: never allow blind/unaware gap above 60s in loop mode.
    awareness_cap = 60
    maximum = min(configured_max, awareness_cap)
    idle = min(maximum, max(minimum, int(args.idle_sleep_seconds)))

    run = dict(payload.get("run") or {})
    plan = dict(payload.get("plan") or {})
    status = str(payload.get("status") or "").upper()
    strong = list(run.get("strongSignals") or [])
    body = dict(payload.get("body") or {})
    freshness = dict(body.get("surfaceFreshness") or {})
    sensing_fusion = dict(body.get("sensingFusion") or {})
    latency_budget = dict(body.get("latencyBudget") or {})

    wake_bias = bool(freshness.get("wakeBiasRequired")) or bool(sensing_fusion.get("wakeBiasRequired"))
    urgency = str(sensing_fusion.get("urgency") or "").strip().lower()
    health_score = max(0, min(100, safe_int(sensing_fusion.get("healthScore"), 100)))
    if status == "FAIL" or strong or wake_bias or urgency == "high":
        return minimum

    adaptive_cap = maximum
    # Tighter awareness loop when fusion is degraded, while keeping hard 60s ceiling.
    if urgency == "medium" or health_score <= 80:
        adaptive_cap = min(adaptive_cap, 30)
    if safe_int(sensing_fusion.get("coverageImbalance"), 0) >= 3:
        adaptive_cap = min(adaptive_cap, 20)

    if bool(latency_budget.get("earlyAttentionActive")):
        adaptive_cap = min(adaptive_cap, max(minimum, LATENCY_BUDGET_EARLY_ATTENTION_SLEEP_CAP_SECONDS))

    next_due = parse_iso(str(plan.get("nextDueAt") or ""))
    if not next_due:
        next_due = parse_iso(str(body.get("nextOverallDueAt") or ""))

    if not next_due:
        return max(minimum, min(adaptive_cap, idle))

    delta = int((next_due - now_utc()).total_seconds())
    if delta <= minimum:
        return minimum
    return max(minimum, min(adaptive_cap, delta))


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    db_path = pathlib.Path(args.db_path) if args.db_path else (workspace / "brain" / "_state" / "brain.db")

    if not args.loop:
        payload, code = run_tick_once(
            workspace=workspace,
            db_path=db_path,
            forced_plan_id=args.plan_id,
            probe_scope=args.probe_scope,
            dry_run=bool(args.dry_run),
        )
        if not args.dry_run:
            persist_body_loop_latest_sample(workspace, payload)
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
    try:
        import me_anna_jsonl_retention

        me_anna_jsonl_retention.ensure_default_policy_file(workspace)
        me_anna_jsonl_retention.sweep_directory(workspace / "brain" / "_state" / "lifecycle")
    except Exception:
        pass

    while True:
        try:
            payload, code = run_tick_once(
                workspace=workspace,
                db_path=db_path,
                forced_plan_id=args.plan_id,
                probe_scope=args.probe_scope,
                dry_run=bool(args.dry_run),
            )
        except sqlite3.OperationalError as exc:
            if "locked" not in str(exc).lower():
                raise
            payload = finalize_output_payload(
                {
                    "status": "WARN",
                    "error": f"database locked: {exc}",
                    "workspace": str(workspace),
                    "dbPath": str(db_path),
                    "executionContext": BODY_CONTEXT,
                    "summary": "body loop hit a transient sqlite lock and will retry",
                    "retryable": True,
                }
            )
            code = 0
        sleep_seconds = decide_sleep_seconds(payload, args)
        next_wake_local = now_utc() + timedelta(seconds=sleep_seconds)
        latency = dict(payload.get("latency") or {})
        if not latency.get("nextWakeScheduledAt"):
            latency["nextWakeScheduledAt"] = to_iso(next_wake_local)
        latency["sleepSeconds"] = int(sleep_seconds)
        latency["sleepCapSeconds"] = 60
        latency["wakePolicy"] = "bounded_adaptive"
        payload["latency"] = latency
        if not args.dry_run:
            persist_body_loop_latest_sample(workspace, payload)
        print(json.dumps(payload, ensure_ascii=True), flush=True)
        if code >= 2:
            return code
        time.sleep(sleep_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
