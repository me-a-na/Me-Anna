#!/usr/bin/env python3
"""ME-ANNA control plane for turn orchestration, commitments, recovery, and scoring."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import textwrap
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable


DB_REL = pathlib.Path("brain") / "_state" / "brain.db"
POLICY_REL = pathlib.Path("brain") / "config" / "me_anna_runtime_policy.json"
HEADVOICE_QUERY_REL = pathlib.Path("brain") / "tools" / "headvoice_direct_query.py"
BODY_TICK_REL = pathlib.Path("brain") / "tools" / "body_v1_tick_once.py"
GUARDIAN_STATUS_REL = pathlib.Path("brain") / "tools" / "gateway-port-guardian.ps1"
CODEX_BACKVOICE_QUERY_REL = pathlib.Path("brain") / "tools" / "codex_backvoice_query.py"
CODEX_IDLE_QUERY_REL = pathlib.Path("brain") / "tools" / "codex_idle_query.py"
OPENCLAW_CONFIG_PATH = pathlib.Path(r"C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json")
HEADVOICE_TEXT_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "dreamer_text_latest.txt"
HEADVOICE_CONVERSATION_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "conversation_clean.md"
HEADVOICE_CONVERSATION_JSONL_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "conversation_clean.jsonl"
HEADVOICE_LATEST_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "latest.json"
HEADVOICE_OUTBOX_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "outbox.jsonl"
HEADVOICE_PROVIDERS_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "providers"
HEADVOICE_CONTINUITY_LATEST_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "continuity_latest.json"
HEADVOICE_CONTINUITY_HISTORY_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "continuity_packets.jsonl"
LAST_USER_ACTIVITY_REL = pathlib.Path("brain") / "_state" / "body" / "last_user_activity.json"
GUARDIAN_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "gateway-port-guardian-state.json"
GUARDIAN_RESUME_REQUEST_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "gateway-resume-request.json"
GUARDIAN_RESUME_DISPATCH_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "gateway-resume-dispatch-last.json"

TURN_MODE_DEFAULT = "interactive_execute"
AUTHORITY_DEFAULT = "safe_prepare"
VERIFICATION_PENDING = "pending"

BODY_POOL_LIMITS = {
    "background": 3,
    "advisoryReadonly": 2,
    "urgentGuardian": 1,
}
BODY_POOL_SCOPES = {
    "background": "background",
    "advisoryReadonly": "advisory_readonly",
    "urgentGuardian": "urgent_guardian",
}
BODY_SCOPE_TO_POOL = {value: key for key, value in BODY_POOL_SCOPES.items()}
BODY_FRESHNESS_REUSE_WINDOWS_MINUTES = {
    "heartbeat_check": 10,
    "gate_snapshot": 10,
    "integrity_check": 30,
}
ACTIVE_GATE_ROOT_TEXT = "Is gate_snapshot a true runtime regression or a bookkeeping split?"
ACTIVE_GATE_WRAPPER_TITLE = "Refresh the canonical cognitive stage narrative after blocker triage"
ACTIVE_GATE_PREREQUISITE_TITLE = "Separate live gate triage from cognitive ledger cleanup"
DORMANT_REALITY_ROOT_TEXT = "What about reality or the nature of things is still unresolved here?"
ACTIVE_GATE_MESSAGE_TITLE = "BLOCKED: Is `gate_snapshot` a real regression or a bookkeeping split?"
FAKE_IDLE_REVIEW_PROMPT_MARKER = "You are ME-ANNA main in bounded PLAN-only idle review mode"
FAKE_IDLE_REVIEW_PROMPT_FALLBACK = "PLAN-only idle review mode"
FAKE_DREAMER_PROMPT_MARKERS = (
    "You are the persistent DREAMER context for ME-ANNA.",
    "persistent DREAMER context for ME-ANNA",
    "URGENT NOW from main.",
    "URGENT NOW from main",
)
SYNTHETIC_SESSION_PREFIXES = (
    "me-anna-soak-",
    "me-anna-regression-",
)
SYNTHETIC_URGENT_MESSAGE_TITLES = {
    "BLOCKED: Urgency Loop Replay vs Live Regression",
    "BLOCKED Authority Split In The Urgency Loop",
}
SENSOR_CLASSES = [
    "internal_state",
    "runtime_state",
    "operator_state",
    "temporal_state",
    "memory_state",
    "contradiction_state",
]
CONTINUITY_PACKET_TTL_MINUTES = 240
CONTINUITY_EXACT_TAIL_LIMIT = 5


SCHEMA_SQL = [
    """
    CREATE TABLE IF NOT EXISTS commitments (
      commitment_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      status TEXT NOT NULL,
      kind TEXT NOT NULL,
      title TEXT NOT NULL,
      detail TEXT NOT NULL DEFAULT '',
      source TEXT NOT NULL DEFAULT 'turn_end',
      source_turn_id TEXT NOT NULL DEFAULT '',
      priority INTEGER NOT NULL DEFAULT 0,
      parent_commitment_id TEXT NOT NULL DEFAULT '',
      depends_on_json TEXT NOT NULL DEFAULT '[]',
      importance REAL NOT NULL DEFAULT 0,
      state_confidence REAL NOT NULL DEFAULT 0,
      last_verified_at TEXT NOT NULL DEFAULT '',
      owner_role TEXT NOT NULL DEFAULT 'main',
      origin_kind TEXT NOT NULL DEFAULT 'turn_end',
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL,
      closed_at TEXT NOT NULL DEFAULT '',
      next_action TEXT NOT NULL DEFAULT ''
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_commitments_status_updated ON commitments(status, updated_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS turn_plans (
      turn_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      agent_id TEXT NOT NULL,
      turn_mode TEXT NOT NULL,
      authority_class TEXT NOT NULL,
      verification_state TEXT NOT NULL,
      prompt_hash TEXT NOT NULL,
      prompt_preview TEXT NOT NULL,
      plan_summary TEXT NOT NULL DEFAULT '',
      next_action TEXT NOT NULL DEFAULT '',
      recovery_mode INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_turn_plans_session_created ON turn_plans(session_key, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS turn_verifications (
      verification_id TEXT PRIMARY KEY,
      turn_id TEXT NOT NULL,
      session_key TEXT NOT NULL,
      status TEXT NOT NULL,
      reason TEXT NOT NULL DEFAULT '',
      tool_summary_json TEXT NOT NULL DEFAULT '[]',
      blocked_json TEXT NOT NULL DEFAULT '[]',
      commitments_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_turn_verifications_turn ON turn_verifications(turn_id, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS dispatch_events (
      dispatch_id TEXT PRIMARY KEY,
      turn_id TEXT NOT NULL,
      session_key TEXT NOT NULL,
      dispatch_kind TEXT NOT NULL,
      status TEXT NOT NULL,
      source TEXT NOT NULL,
      preview TEXT NOT NULL,
      detail_json TEXT NOT NULL DEFAULT '[]',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_dispatch_events_turn ON dispatch_events(turn_id, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS memory_candidates (
      candidate_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      turn_id TEXT NOT NULL,
      memory_class TEXT NOT NULL,
      title TEXT NOT NULL,
      content TEXT NOT NULL,
      salience REAL NOT NULL,
      confidence REAL NOT NULL,
      score REAL NOT NULL,
      source_refs_json TEXT NOT NULL DEFAULT '[]',
      expires_at TEXT NOT NULL DEFAULT '',
      supersedes_ref TEXT NOT NULL DEFAULT '',
      last_verified_at TEXT NOT NULL DEFAULT '',
      promotion_status TEXT NOT NULL DEFAULT 'scored',
      target_path TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS memory_promotions (
      promotion_id TEXT PRIMARY KEY,
      candidate_id TEXT NOT NULL,
      target_path TEXT NOT NULL,
      status TEXT NOT NULL,
      memory_class TEXT NOT NULL DEFAULT '',
      source_refs_json TEXT NOT NULL DEFAULT '[]',
      salience REAL NOT NULL DEFAULT 0,
      confidence REAL NOT NULL DEFAULT 0,
      expires_at TEXT NOT NULL DEFAULT '',
      supersedes_ref TEXT NOT NULL DEFAULT '',
      last_verified_at TEXT NOT NULL DEFAULT '',
      detail TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS memory_conflicts (
      conflict_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      candidate_id TEXT NOT NULL DEFAULT '',
      existing_ref TEXT NOT NULL,
      incoming_ref TEXT NOT NULL,
      resolution TEXT NOT NULL,
      detail TEXT NOT NULL DEFAULT '',
      quarantined_path TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS recovery_snapshots (
      snapshot_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      turn_id TEXT NOT NULL,
      status TEXT NOT NULL,
      summary TEXT NOT NULL,
      commitments_json TEXT NOT NULL DEFAULT '[]',
      dispatch_json TEXT NOT NULL DEFAULT '[]',
      next_action TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_recovery_snapshots_session_created ON recovery_snapshots(session_key, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS backvoice_runs (
      run_id TEXT PRIMARY KEY,
      turn_id TEXT NOT NULL,
      session_key TEXT NOT NULL,
      requested_provider TEXT NOT NULL DEFAULT '',
      provider TEXT NOT NULL,
      status TEXT NOT NULL,
      schema_valid INTEGER NOT NULL DEFAULT 0,
      decision TEXT NOT NULL DEFAULT '',
      summary TEXT NOT NULL DEFAULT '',
      next_action TEXT NOT NULL DEFAULT '',
      risks_json TEXT NOT NULL DEFAULT '[]',
      citations_json TEXT NOT NULL DEFAULT '[]',
      latency_ms INTEGER NOT NULL DEFAULT 0,
      freshness_used INTEGER NOT NULL DEFAULT 0,
      mutation_attempts INTEGER NOT NULL DEFAULT 0,
      evidence_json TEXT NOT NULL DEFAULT '[]',
      raw_json TEXT NOT NULL DEFAULT '{}',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_backvoice_runs_turn_created ON backvoice_runs(turn_id, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS backvoice_evals (
      eval_id TEXT PRIMARY KEY,
      turn_id TEXT NOT NULL,
      session_key TEXT NOT NULL,
      winner TEXT NOT NULL,
      openclaw_score REAL NOT NULL DEFAULT 0,
      codex_score REAL NOT NULL DEFAULT 0,
      reasons_json TEXT NOT NULL DEFAULT '[]',
      promotion_state TEXT NOT NULL DEFAULT '',
      qualified INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_backvoice_evals_turn_created ON backvoice_evals(turn_id, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS runtime_state (
      state_key TEXT PRIMARY KEY,
      state_json TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS plan_runs (
      run_id TEXT PRIMARY KEY,
      plan_id TEXT NOT NULL,
      started_at TEXT NOT NULL,
      finished_at TEXT,
      status TEXT NOT NULL,
      verifier_status TEXT,
      summary TEXT,
      result_json TEXT,
      evidence_refs_json TEXT,
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_plan_runs_plan_started ON plan_runs(plan_id, started_at);",
    """
    CREATE TABLE IF NOT EXISTS body_state (
      state_key TEXT PRIMARY KEY,
      state_value_json TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS self_model_versions (
      version_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      source_type TEXT NOT NULL,
      source_ref TEXT NOT NULL DEFAULT '',
      verified INTEGER NOT NULL DEFAULT 0,
      identity_summary TEXT NOT NULL DEFAULT '',
      operator_summary TEXT NOT NULL DEFAULT '',
      active_themes_json TEXT NOT NULL DEFAULT '[]',
      priorities_json TEXT NOT NULL DEFAULT '[]',
      posture_json TEXT NOT NULL DEFAULT '{}',
      contradictions_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_self_model_versions_created ON self_model_versions(created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS contradictions (
      contradiction_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      kind TEXT NOT NULL,
      status TEXT NOT NULL,
      summary TEXT NOT NULL,
      detail TEXT NOT NULL DEFAULT '',
      related_refs_json TEXT NOT NULL DEFAULT '[]',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      resolution TEXT NOT NULL DEFAULT '',
      resolution_note TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL,
      resolved_at TEXT NOT NULL DEFAULT ''
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_contradictions_status_updated ON contradictions(status, updated_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS idle_reflections (
      reflection_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      mode TEXT NOT NULL,
      provider TEXT NOT NULL,
      status TEXT NOT NULL,
      title TEXT NOT NULL,
      summary TEXT NOT NULL DEFAULT '',
      question TEXT NOT NULL DEFAULT '',
      significance REAL NOT NULL DEFAULT 0,
      surfaced INTEGER NOT NULL DEFAULT 0,
      packet_id TEXT NOT NULL DEFAULT '',
      scratch_path TEXT NOT NULL DEFAULT '',
      memory_candidate_ids_json TEXT NOT NULL DEFAULT '[]',
      detail_json TEXT NOT NULL DEFAULT '{}',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_idle_reflections_mode_created ON idle_reflections(mode, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS operator_alerts (
      alert_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      source_mode TEXT NOT NULL,
      severity TEXT NOT NULL,
      title TEXT NOT NULL DEFAULT '',
      message TEXT NOT NULL DEFAULT '',
      packet_id TEXT NOT NULL DEFAULT '',
      scratch_path TEXT NOT NULL DEFAULT '',
      channel TEXT NOT NULL DEFAULT 'telegram',
      dedupe_key TEXT NOT NULL DEFAULT '',
      status TEXT NOT NULL DEFAULT 'pending',
      created_at TEXT NOT NULL,
      sent_at TEXT NOT NULL DEFAULT ''
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_operator_alerts_status_created ON operator_alerts(status, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS idle_deliberation_queue (
      queue_id TEXT PRIMARY KEY,
      reflection_id TEXT NOT NULL,
      session_key TEXT NOT NULL,
      mode TEXT NOT NULL,
      title TEXT NOT NULL DEFAULT '',
      summary TEXT NOT NULL DEFAULT '',
      scratch_path TEXT NOT NULL DEFAULT '',
      packet_id TEXT NOT NULL DEFAULT '',
      significance REAL NOT NULL DEFAULT 0,
      surfaced INTEGER NOT NULL DEFAULT 0,
      state TEXT NOT NULL DEFAULT 'pending_backvoice',
      severity_hint TEXT NOT NULL DEFAULT 'important',
      backvoice_review_id TEXT NOT NULL DEFAULT '',
      main_review_id TEXT NOT NULL DEFAULT '',
      operator_message_id TEXT NOT NULL DEFAULT '',
      failover_after TEXT NOT NULL DEFAULT '',
      bypassed_main INTEGER NOT NULL DEFAULT 0,
      detail_json TEXT NOT NULL DEFAULT '{}',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_idle_deliberation_queue_state_created ON idle_deliberation_queue(state, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS idle_backvoice_reviews (
      review_id TEXT PRIMARY KEY,
      queue_id TEXT NOT NULL,
      reflection_id TEXT NOT NULL,
      session_key TEXT NOT NULL,
      provider TEXT NOT NULL DEFAULT '',
      winner TEXT NOT NULL DEFAULT '',
      shadow INTEGER NOT NULL DEFAULT 0,
      promotion_state TEXT NOT NULL DEFAULT '',
      status TEXT NOT NULL DEFAULT '',
      decision TEXT NOT NULL DEFAULT '',
      disposition TEXT NOT NULL DEFAULT '',
      summary TEXT NOT NULL DEFAULT '',
      next_action TEXT NOT NULL DEFAULT '',
      risks_json TEXT NOT NULL DEFAULT '[]',
      contradictions_json TEXT NOT NULL DEFAULT '[]',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      raw_json TEXT NOT NULL DEFAULT '{}',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_idle_backvoice_reviews_queue_created ON idle_backvoice_reviews(queue_id, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS idle_main_reviews (
      review_id TEXT PRIMARY KEY,
      queue_id TEXT NOT NULL,
      reflection_id TEXT NOT NULL,
      session_key TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT '',
      decision TEXT NOT NULL DEFAULT '',
      operator_summary TEXT NOT NULL DEFAULT '',
      why_now TEXT NOT NULL DEFAULT '',
      bounded_next_action TEXT NOT NULL DEFAULT '',
      memory_impact TEXT NOT NULL DEFAULT '',
      commitment_handling TEXT NOT NULL DEFAULT '',
      coherence_impact TEXT NOT NULL DEFAULT '',
      raw_text TEXT NOT NULL DEFAULT '',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_idle_main_reviews_queue_created ON idle_main_reviews(queue_id, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS operator_messages (
      message_id TEXT PRIMARY KEY,
      queue_id TEXT NOT NULL DEFAULT '',
      reflection_id TEXT NOT NULL DEFAULT '',
      session_key TEXT NOT NULL,
      source_mode TEXT NOT NULL DEFAULT '',
      severity TEXT NOT NULL DEFAULT 'important',
      delivery_class TEXT NOT NULL DEFAULT 'important',
      title TEXT NOT NULL DEFAULT '',
      message TEXT NOT NULL DEFAULT '',
      why_now TEXT NOT NULL DEFAULT '',
      bounded_next_action TEXT NOT NULL DEFAULT '',
      packet_id TEXT NOT NULL DEFAULT '',
      scratch_path TEXT NOT NULL DEFAULT '',
      main_review_id TEXT NOT NULL DEFAULT '',
      backvoice_review_id TEXT NOT NULL DEFAULT '',
      bypassed_main INTEGER NOT NULL DEFAULT 0,
      channel TEXT NOT NULL DEFAULT 'telegram',
      dedupe_key TEXT NOT NULL DEFAULT '',
      status TEXT NOT NULL DEFAULT 'pending',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      deliver_after TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL,
      sent_at TEXT NOT NULL DEFAULT ''
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_operator_messages_status_created ON operator_messages(status, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS coherence_scores (
      score_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      continuity_score REAL NOT NULL DEFAULT 0,
      self_consistency_score REAL NOT NULL DEFAULT 0,
      memory_selectivity_score REAL NOT NULL DEFAULT 0,
      recovery_readiness_score REAL NOT NULL DEFAULT 0,
      role_separation_score REAL NOT NULL DEFAULT 0,
      detail_json TEXT NOT NULL DEFAULT '{}',
      created_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_coherence_scores_session_created ON coherence_scores(session_key, created_at DESC);",
    """
    CREATE TABLE IF NOT EXISTS continuity_packets (
      packet_id TEXT PRIMARY KEY,
      session_key TEXT NOT NULL,
      packet_kind TEXT NOT NULL DEFAULT 'continuity_packet_v1',
      source_lane TEXT NOT NULL,
      source_ref TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL,
      supersedes_packet_id TEXT NOT NULL DEFAULT '',
      verified_snapshot_json TEXT NOT NULL DEFAULT '{}',
      exact_tail_json TEXT NOT NULL DEFAULT '[]',
      rolling_delta_json TEXT NOT NULL DEFAULT '{}',
      freshness_json TEXT NOT NULL DEFAULT '{}',
      consumption_state_json TEXT NOT NULL DEFAULT '{}',
      provenance_summary TEXT NOT NULL DEFAULT '',
      uncertainty_class TEXT NOT NULL DEFAULT 'inferred'
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_continuity_packets_session_created ON continuity_packets(session_key, created_at DESC);",
]


SCHEMA_COLUMNS = {
    "commitments": {
        "parent_commitment_id": "TEXT NOT NULL DEFAULT ''",
        "depends_on_json": "TEXT NOT NULL DEFAULT '[]'",
        "importance": "REAL NOT NULL DEFAULT 0",
        "state_confidence": "REAL NOT NULL DEFAULT 0",
        "last_verified_at": "TEXT NOT NULL DEFAULT ''",
        "owner_role": "TEXT NOT NULL DEFAULT 'main'",
        "origin_kind": "TEXT NOT NULL DEFAULT 'turn_end'",
    },
    "turn_verifications": {
        "blocked_json": "TEXT NOT NULL DEFAULT '[]'",
    },
    "memory_candidates": {
        "expires_at": "TEXT NOT NULL DEFAULT ''",
        "supersedes_ref": "TEXT NOT NULL DEFAULT ''",
        "last_verified_at": "TEXT NOT NULL DEFAULT ''",
        "promotion_status": "TEXT NOT NULL DEFAULT 'scored'",
        "target_path": "TEXT NOT NULL DEFAULT ''",
    },
    "memory_promotions": {
        "memory_class": "TEXT NOT NULL DEFAULT ''",
        "source_refs_json": "TEXT NOT NULL DEFAULT '[]'",
        "salience": "REAL NOT NULL DEFAULT 0",
        "confidence": "REAL NOT NULL DEFAULT 0",
        "expires_at": "TEXT NOT NULL DEFAULT ''",
        "supersedes_ref": "TEXT NOT NULL DEFAULT ''",
        "last_verified_at": "TEXT NOT NULL DEFAULT ''",
        "detail": "TEXT NOT NULL DEFAULT ''",
    },
    "memory_conflicts": {
        "candidate_id": "TEXT NOT NULL DEFAULT ''",
        "quarantined_path": "TEXT NOT NULL DEFAULT ''",
    },
    "recovery_snapshots": {
        "self_model_json": "TEXT NOT NULL DEFAULT '{}'",
        "contradictions_json": "TEXT NOT NULL DEFAULT '[]'",
        "uncertainty_json": "TEXT NOT NULL DEFAULT '[]'",
        "pending_reviews_json": "TEXT NOT NULL DEFAULT '[]'",
        "operator_messages_json": "TEXT NOT NULL DEFAULT '[]'",
        "last_debated_thought_json": "TEXT NOT NULL DEFAULT '{}'",
        "bypass_json": "TEXT NOT NULL DEFAULT '{}'",
    },
}


@dataclass
class ExecutiveDispatchSummary:
    kind: str
    status: str
    source: str
    preview: str
    detail_lines: list[str]
    evidence_paths: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "status": self.status,
            "source": self.source,
            "preview": self.preview,
            "detailLines": self.detail_lines,
            "evidencePaths": self.evidence_paths,
        }


def ensure_table_columns(conn: sqlite3.Connection, table: str, columns: dict[str, str]) -> None:
    existing = {
        str(row["name"])
        for row in conn.execute(f"PRAGMA table_info({table});").fetchall()
        if isinstance(row, sqlite3.Row)
    }
    for name, ddl in columns.items():
        if name in existing:
            continue
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl};")


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def now_iso() -> str:
    return now_utc().isoformat().replace("+00:00", "Z")


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default
    return data


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def first_meaningful_line(text: str) -> str:
    for raw in str(text or "").splitlines():
        line = raw.strip()
        if line:
            return line
    return ""


def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", errors="replace")).hexdigest()


def dedupe_strings(values: Iterable[str], max_items: int = 8) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        item = normalize_preview(value, 240)
        if not item or item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out[:max_items]


def coerce_string_list(value: Any, max_items: int = 16) -> list[str]:
    if isinstance(value, list):
        raw_values = value
    elif value is None:
        raw_values = []
    else:
        raw_values = [value]
    return dedupe_strings((coerce_text(item) for item in raw_values), max_items=max_items)


def extract_backvoice_decision(text: str) -> str:
    normalized = coerce_text(text).lower()
    if not normalized:
        return ""
    if "accept" in normalized:
        return "accept"
    if "reject" in normalized:
        return "reject"
    if "defer" in normalized:
        return "defer"
    if "bypass" in normalized:
        return "bypass"
    return ""


def collect_evidence_paths(dispatches: Iterable[ExecutiveDispatchSummary | dict[str, Any]]) -> list[str]:
    out: list[str] = []
    for item in dispatches:
        if isinstance(item, ExecutiveDispatchSummary):
            evidence = item.evidence_paths
        elif isinstance(item, dict):
            raw = item.get("evidencePaths")
            evidence = raw if isinstance(raw, list) else []
        else:
            evidence = []
        for value in evidence:
            text = coerce_text(value)
            if text:
                out.append(text)
    return dedupe_strings(out, max_items=12)


def normalize_dispatch_dict(payload: Any) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None
    kind = coerce_text(payload.get("kind"))
    if kind not in {"body", "backvoice", "guardian"}:
        return None
    status = coerce_text(payload.get("status")).lower() or "skip"
    if status not in {"pass", "warn", "fail", "skip"}:
        status = "skip"
    source = coerce_text(payload.get("source")) or "plugin"
    preview = normalize_preview(payload.get("preview"), 220) or f"{kind} dispatch"
    detail_lines = coerce_string_list(payload.get("detailLines"), max_items=4)
    evidence_paths = coerce_string_list(payload.get("evidencePaths"), max_items=6)
    return {
        "kind": kind,
        "status": status,
        "source": source,
        "preview": preview,
        "detailLines": detail_lines,
        "evidencePaths": evidence_paths,
    }


def connect_db(workspace: pathlib.Path) -> sqlite3.Connection:
    db_path = workspace / DB_REL
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    for statement in SCHEMA_SQL:
        conn.execute(statement)
    for table, columns in SCHEMA_COLUMNS.items():
        ensure_table_columns(conn, table, columns)
    conn.commit()
    return conn


def load_policy(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / POLICY_REL, {})
    return payload if isinstance(payload, dict) else {}


def backvoice_rollout_cfg(policy: dict[str, Any]) -> dict[str, Any]:
    payload = policy.get("backvoice_rollout")
    return payload if isinstance(payload, dict) else {}


def idle_cognition_cfg(policy: dict[str, Any]) -> dict[str, Any]:
    payload = policy.get("idle_cognition")
    return payload if isinstance(payload, dict) else {}


def idle_deliberation_cfg(policy: dict[str, Any]) -> dict[str, Any]:
    payload = policy.get("idle_deliberation")
    return payload if isinstance(payload, dict) else {}


def rollout_forces_codex_only(policy: dict[str, Any] | None) -> bool:
    rollout = backvoice_rollout_cfg(policy or {})
    mode = coerce_text(rollout.get("mode")).lower()
    return mode == "codex_only" or bool(rollout.get("openclaw_suspended"))


def default_runtime_state(policy: dict[str, Any] | None = None) -> dict[str, Any]:
    rollout = backvoice_rollout_cfg(policy or {})
    idle_cfg = idle_cognition_cfg(policy or {})
    active_provider = coerce_text(rollout.get("default_active")).lower() or "openclaw"
    shadow_provider = coerce_text(rollout.get("shadow_provider")).lower() or "codex"
    mode = coerce_text(rollout.get("mode")).lower() or "shadow"
    fallback_enabled = bool(rollout.get("fallback_enabled", mode == "shadow"))
    openclaw_suspended = bool(rollout.get("openclaw_suspended", mode == "codex_only"))
    shadow_execution_enabled = bool(rollout.get("shadow_execution_enabled", mode == "shadow" and not openclaw_suspended))
    if rollout_forces_codex_only(policy) or mode == "codex_only" or openclaw_suspended:
        mode = "codex_only"
        active_provider = "codex"
        fallback_enabled = False
        openclaw_suspended = True
        shadow_execution_enabled = False
    if active_provider == shadow_provider:
        shadow_provider = "codex" if active_provider != "codex" else "openclaw"
    promotion_state = "promoted_codex_active" if active_provider == "codex" else f"{mode}_{active_provider}_active"
    return {
        "autonomy": {"confidence": 0.45, "verificationWindow": []},
        "backvoice": {
            "activeProvider": active_provider,
            "shadowProvider": shadow_provider,
            "mode": mode,
            "fallbackEnabled": fallback_enabled,
            "openclawBackvoiceSuspended": openclaw_suspended,
            "shadowExecutionEnabled": shadow_execution_enabled,
            "promotionState": promotion_state,
            "promotionBlockers": [],
            "qualityGate": {},
            "qualifiedComparisons": 0,
            "lastWinner": "",
            "lastSelectedProvider": active_provider,
            "lastEvalAt": "",
            "metrics": {},
        },
        "selfModel": {
            "identitySummary": "ME-ANNA is an operator-facing runtime with main as the only execution authority.",
            "operatorRelationshipSummary": "ME-ANNA maintains continuity for the operator through controller-owned state, commitments, and verified recovery.",
            "activeThemes": [],
            "currentPriorities": [],
            "emotionalPosture": [],
            "unresolvedContradictions": [],
            "signalCounts": {},
            "lastUpdatedAt": "",
            "sourceType": "bootstrap",
            "sourceRef": "",
            "lastUpdateSource": "bootstrap",
            "deltaSummary": "",
        },
        "idleCognition": {
            "enabled": bool(idle_cfg.get("enabled", True)),
            "provider": coerce_text(idle_cfg.get("provider")) or "codex",
            "lastDreamAt": "",
            "lastCuriosityAt": "",
            "lastIdentityAuditAt": "",
            "lastSurfacedAt": "",
            "dreamCooldownUntil": "",
            "curiosityCooldownUntil": "",
            "recentTitles": [],
            "surfaceCountDate": "",
            "surfaceCountToday": 0,
            "lastSkipReason": "",
        },
        "idleDeliberation": {
            "activeLockId": "",
            "lockOwner": "",
            "lockState": "idle",
            "lockedAt": "",
            "lockExpiresAt": "",
            "lastDrainedAt": "",
            "pendingCount": 0,
            "pendingMainCount": 0,
            "deliveryPendingCount": 0,
            "staleLock": False,
            "staleReason": "",
            "recoveryRecommended": "",
            "lockRecoveryAvailable": False,
            "lastBypassedAt": "",
        },
        "coherence": {
            "continuityScore": 0.5,
            "selfConsistencyScore": 0.5,
            "memorySelectivityScore": 0.5,
            "recoveryReadinessScore": 0.5,
            "roleSeparationScore": 1.0,
            "lastUpdatedAt": "",
        },
        "sensorium": {
            "mode": "grounded_core",
            "classes": list(SENSOR_CLASSES),
            "lastUpdatedAt": "",
            "blindSpots": [],
        },
        "sensorSignals": [],
        "sensorPressure": {
            "topActive": [],
            "byClass": {},
            "behaviorModifiers": {},
            "lastUpdatedAt": "",
        },
        "sensorRouting": {
            "selected": [],
            "deprioritized": [],
            "lastUpdatedAt": "",
        },
        "awarenessSummary": {
            "topActiveSensorPressures": [],
            "currentFocus": "",
            "whyCurrentFocus": "",
            "focusNarrative": "",
            "deprioritized": [],
            "focusDrivers": [],
            "deprioritizedReasons": [],
            "blindSpots": [],
            "compressionQuality": 0.0,
            "selectedCount": 0,
            "deprioritizedCount": 0,
            "evidenceStatus": "runtime_inference",
            "uncertaintyClass": "inferred",
            "provenanceSummary": "",
            "lastUpdatedAt": "",
        },
        "importantAwarenessChanges": [],
        "digestReadiness": {
            "ready": False,
            "reason": "",
            "cadence": "daily",
            "lastEvaluatedAt": "",
        },
        "digestSummary": {
            "summary": "",
            "focusNarrative": "",
            "whyItMatters": [],
            "deprioritized": [],
            "reviewWarranted": False,
            "topProposalClass": "",
            "topProposalWhyFirst": "",
            "topProposalTradeoff": "",
            "topProposalEvidenceHighlights": [],
            "topProposalStopAt": "",
            "topProposalBottleneckSignature": "",
            "topProposalUnblockCondition": "",
            "deprioritizedProposals": [],
            "evidenceStatus": "runtime_inference",
            "uncertaintyClass": "inferred",
            "provenanceSummary": "",
        },
        "evolutionFindings": [],
        "evolutionProposals": [],
        "capabilityGapFindings": [],
        "sensorClassCandidates": [],
        "evolutionDigest": {
            "summary": "",
            "proposalCount": 0,
            "topProposalClass": "",
            "topProposalQuality": 0.0,
            "topProposalReason": "",
            "orderingNarrative": "",
            "deprioritizedProposalClasses": [],
            "topProposalTradeoff": "",
            "topProposalEvidenceHighlights": [],
            "topProposalStopAt": "",
            "topProposalBottleneckSignature": "",
            "topProposalUnblockCondition": "",
            "approvalBoundary": "explicit_approval_required",
            "evidenceStatus": "runtime_inference",
            "uncertaintyClass": "inferred",
            "provenanceSummary": "",
        },
        "maintenanceFindings": [],
        "maintenanceActions": [],
        "maintenanceState": {
            "mode": "balanced_auto_safe",
            "maintenanceDue": False,
            "autoTriggered": False,
            "triggerReasons": [],
            "lastRunAt": "",
            "lastRunSource": "",
            "lastEvaluatedAt": "",
            "evaluationSource": "",
            "lastRunStale": False,
            "autoAppliedCount": 0,
            "proposalOnlyCount": 0,
            "selectedAutoSafeClasses": [],
            "deferredAutoSafeClasses": [],
            "bottleneckSignature": "",
            "selectedWhyNow": "",
            "unblockCondition": "",
            "deferredAutoSafeDetails": [],
        },
        "uncertaintyProfile": {
            "evidenceMix": {},
            "confidenceWarnings": [],
            "lastUpdatedAt": "",
        },
        "continuityState": {
            "available": False,
            "fresh": False,
            "requiredFirst": True,
            "fallbackUsed": True,
            "reason": "no continuity packet available",
        },
        "latestContinuityPacket": {},
        "continuityFreshness": {
            "fresh": False,
            "ageMinutes": 0,
            "ttlMinutes": CONTINUITY_PACKET_TTL_MINUTES,
            "expired": True,
            "reason": "no continuity packet available",
            "evaluatedAt": "",
        },
        "continuitySourceLane": "",
        "continuitySessionKey": "",
        "continuitySessionScope": "no_session_fallback",
        "continuityExactTail": [],
        "continuityDeltaSummary": "",
        "continuityConsumptionState": {
            "requiredFirst": True,
            "consumedBy": [],
            "consumedAt": "",
            "handoffAcknowledged": False,
            "handoffAcknowledgedAt": "",
            "handoffFromPacketId": "",
            "handoffFromLane": "",
            "handoffFromSourceRef": "",
            "awaitingHandoff": False,
            "reason": "no continuity packet available",
        },
        "continuityRequiredFirst": True,
        "continuityFallbackUsed": True,
        "evalScorecard": {},
    }


def ensure_runtime_defaults(runtime: dict[str, Any], policy: dict[str, Any] | None = None) -> dict[str, Any]:
    base = default_runtime_state(policy)
    out = runtime if isinstance(runtime, dict) else {}
    autonomy = out.get("autonomy") if isinstance(out.get("autonomy"), dict) else {}
    autonomy["confidence"] = float(autonomy.get("confidence") or base["autonomy"]["confidence"])
    autonomy["verificationWindow"] = list(autonomy.get("verificationWindow") or [])
    out["autonomy"] = autonomy

    backvoice = out.get("backvoice") if isinstance(out.get("backvoice"), dict) else {}
    base_backvoice = base["backvoice"]
    active_provider = coerce_text(backvoice.get("activeProvider")).lower() or str(base_backvoice["activeProvider"])
    shadow_provider = coerce_text(backvoice.get("shadowProvider")).lower() or str(base_backvoice["shadowProvider"])
    if active_provider == shadow_provider:
        shadow_provider = str(base_backvoice["shadowProvider"])
    mode = coerce_text(backvoice.get("mode")).lower() or str(base_backvoice["mode"])
    fallback_enabled = bool(backvoice.get("fallbackEnabled", base_backvoice.get("fallbackEnabled", mode == "shadow")))
    openclaw_suspended = bool(backvoice.get("openclawBackvoiceSuspended", base_backvoice.get("openclawBackvoiceSuspended", mode == "codex_only")))
    shadow_execution_enabled = bool(backvoice.get("shadowExecutionEnabled", base_backvoice.get("shadowExecutionEnabled", mode == "shadow")))
    if rollout_forces_codex_only(policy) or mode == "codex_only" or openclaw_suspended:
        mode = "codex_only"
        active_provider = "codex"
        fallback_enabled = False
        openclaw_suspended = True
        shadow_execution_enabled = False
    backvoice["activeProvider"] = active_provider
    backvoice["shadowProvider"] = shadow_provider
    backvoice["mode"] = mode
    backvoice["fallbackEnabled"] = fallback_enabled
    backvoice["openclawBackvoiceSuspended"] = openclaw_suspended
    backvoice["shadowExecutionEnabled"] = shadow_execution_enabled
    backvoice["promotionState"] = (
        coerce_text(backvoice.get("promotionState"))
        or ("promoted_codex_active" if active_provider == "codex" else f"{mode}_{active_provider}_active")
    )
    backvoice["promotionBlockers"] = coerce_string_list(backvoice.get("promotionBlockers"), max_items=12)
    backvoice["qualityGate"] = backvoice.get("qualityGate") if isinstance(backvoice.get("qualityGate"), dict) else {}
    backvoice["qualifiedComparisons"] = int(backvoice.get("qualifiedComparisons") or 0)
    backvoice["lastWinner"] = coerce_text(backvoice.get("lastWinner"))
    backvoice["lastSelectedProvider"] = coerce_text(backvoice.get("lastSelectedProvider")) or active_provider
    backvoice["lastEvalAt"] = coerce_text(backvoice.get("lastEvalAt"))
    backvoice["metrics"] = backvoice.get("metrics") if isinstance(backvoice.get("metrics"), dict) else {}
    out["backvoice"] = backvoice

    self_model = out.get("selfModel") if isinstance(out.get("selfModel"), dict) else {}
    base_self_model = base["selfModel"]
    self_model["identitySummary"] = coerce_text(self_model.get("identitySummary")) or str(base_self_model["identitySummary"])
    self_model["operatorRelationshipSummary"] = coerce_text(self_model.get("operatorRelationshipSummary")) or str(base_self_model["operatorRelationshipSummary"])
    self_model["activeThemes"] = coerce_string_list(self_model.get("activeThemes"), max_items=8)
    self_model["currentPriorities"] = coerce_string_list(self_model.get("currentPriorities"), max_items=8)
    self_model["emotionalPosture"] = coerce_string_list(self_model.get("emotionalPosture"), max_items=6)
    self_model["unresolvedContradictions"] = coerce_string_list(self_model.get("unresolvedContradictions"), max_items=8)
    self_model["signalCounts"] = self_model.get("signalCounts") if isinstance(self_model.get("signalCounts"), dict) else {}
    self_model["lastUpdatedAt"] = coerce_text(self_model.get("lastUpdatedAt"))
    self_model["sourceType"] = coerce_text(self_model.get("sourceType")) or str(base_self_model["sourceType"])
    self_model["sourceRef"] = coerce_text(self_model.get("sourceRef"))
    self_model["lastUpdateSource"] = coerce_text(self_model.get("lastUpdateSource")) or f"{self_model['sourceType']}:{self_model['sourceRef']}".strip(":")
    self_model["deltaSummary"] = coerce_text(self_model.get("deltaSummary"))
    out["selfModel"] = self_model

    idle_cognition = out.get("idleCognition") if isinstance(out.get("idleCognition"), dict) else {}
    base_idle = base["idleCognition"]
    idle_cognition["enabled"] = bool(idle_cognition.get("enabled", base_idle["enabled"]))
    idle_cognition["provider"] = coerce_text(idle_cognition.get("provider")) or str(base_idle["provider"])
    idle_cognition["lastDreamAt"] = coerce_text(idle_cognition.get("lastDreamAt"))
    idle_cognition["lastCuriosityAt"] = coerce_text(idle_cognition.get("lastCuriosityAt"))
    idle_cognition["lastIdentityAuditAt"] = coerce_text(idle_cognition.get("lastIdentityAuditAt"))
    idle_cognition["lastSurfacedAt"] = coerce_text(idle_cognition.get("lastSurfacedAt"))
    idle_cognition["dreamCooldownUntil"] = coerce_text(idle_cognition.get("dreamCooldownUntil"))
    idle_cognition["curiosityCooldownUntil"] = coerce_text(idle_cognition.get("curiosityCooldownUntil"))
    idle_cognition["recentTitles"] = coerce_string_list(idle_cognition.get("recentTitles"), max_items=10)
    idle_cognition["surfaceCountDate"] = coerce_text(idle_cognition.get("surfaceCountDate"))
    idle_cognition["surfaceCountToday"] = int(idle_cognition.get("surfaceCountToday") or 0)
    idle_cognition["lastSkipReason"] = coerce_text(idle_cognition.get("lastSkipReason"))
    out["idleCognition"] = idle_cognition

    idle_deliberation = out.get("idleDeliberation") if isinstance(out.get("idleDeliberation"), dict) else {}
    base_deliberation = base["idleDeliberation"]
    idle_deliberation["activeLockId"] = coerce_text(idle_deliberation.get("activeLockId"))
    idle_deliberation["lockOwner"] = coerce_text(idle_deliberation.get("lockOwner"))
    idle_deliberation["lockState"] = coerce_text(idle_deliberation.get("lockState")) or base_deliberation["lockState"]
    idle_deliberation["lockedAt"] = coerce_text(idle_deliberation.get("lockedAt"))
    idle_deliberation["lockExpiresAt"] = coerce_text(idle_deliberation.get("lockExpiresAt"))
    idle_deliberation["lastDrainedAt"] = coerce_text(idle_deliberation.get("lastDrainedAt"))
    idle_deliberation["pendingCount"] = int(idle_deliberation.get("pendingCount") or base_deliberation["pendingCount"])
    idle_deliberation["pendingMainCount"] = int(idle_deliberation.get("pendingMainCount") or base_deliberation["pendingMainCount"])
    idle_deliberation["deliveryPendingCount"] = int(idle_deliberation.get("deliveryPendingCount") or base_deliberation["deliveryPendingCount"])
    idle_deliberation["staleLock"] = bool(idle_deliberation.get("staleLock"))
    idle_deliberation["staleReason"] = coerce_text(idle_deliberation.get("staleReason"))
    idle_deliberation["recoveryRecommended"] = coerce_text(idle_deliberation.get("recoveryRecommended"))
    idle_deliberation["lockRecoveryAvailable"] = bool(idle_deliberation.get("lockRecoveryAvailable"))
    idle_deliberation["lastBypassedAt"] = coerce_text(idle_deliberation.get("lastBypassedAt"))
    out["idleDeliberation"] = idle_deliberation

    coherence = out.get("coherence") if isinstance(out.get("coherence"), dict) else {}
    base_coherence = base["coherence"]
    coherence["continuityScore"] = float(coherence.get("continuityScore") or base_coherence["continuityScore"])
    coherence["selfConsistencyScore"] = float(coherence.get("selfConsistencyScore") or base_coherence["selfConsistencyScore"])
    coherence["memorySelectivityScore"] = float(coherence.get("memorySelectivityScore") or base_coherence["memorySelectivityScore"])
    coherence["recoveryReadinessScore"] = float(coherence.get("recoveryReadinessScore") or base_coherence["recoveryReadinessScore"])
    coherence["roleSeparationScore"] = float(coherence.get("roleSeparationScore") or base_coherence["roleSeparationScore"])
    coherence["lastUpdatedAt"] = coerce_text(coherence.get("lastUpdatedAt"))
    out["coherence"] = coherence

    sensorium = out.get("sensorium") if isinstance(out.get("sensorium"), dict) else {}
    base_sensorium = base["sensorium"]
    sensorium["mode"] = coerce_text(sensorium.get("mode")) or str(base_sensorium["mode"])
    classes = coerce_string_list(sensorium.get("classes"), max_items=16)
    sensorium["classes"] = classes or list(base_sensorium["classes"])
    sensorium["lastUpdatedAt"] = coerce_text(sensorium.get("lastUpdatedAt"))
    sensorium["blindSpots"] = sensorium.get("blindSpots") if isinstance(sensorium.get("blindSpots"), list) else []
    out["sensorium"] = sensorium

    out["sensorSignals"] = out.get("sensorSignals") if isinstance(out.get("sensorSignals"), list) else []

    sensor_pressure = out.get("sensorPressure") if isinstance(out.get("sensorPressure"), dict) else {}
    base_sensor_pressure = base["sensorPressure"]
    sensor_pressure["topActive"] = sensor_pressure.get("topActive") if isinstance(sensor_pressure.get("topActive"), list) else list(base_sensor_pressure["topActive"])
    sensor_pressure["byClass"] = sensor_pressure.get("byClass") if isinstance(sensor_pressure.get("byClass"), dict) else {}
    sensor_pressure["behaviorModifiers"] = sensor_pressure.get("behaviorModifiers") if isinstance(sensor_pressure.get("behaviorModifiers"), dict) else {}
    sensor_pressure["lastUpdatedAt"] = coerce_text(sensor_pressure.get("lastUpdatedAt"))
    out["sensorPressure"] = sensor_pressure

    sensor_routing = out.get("sensorRouting") if isinstance(out.get("sensorRouting"), dict) else {}
    base_sensor_routing = base["sensorRouting"]
    sensor_routing["selected"] = sensor_routing.get("selected") if isinstance(sensor_routing.get("selected"), list) else list(base_sensor_routing["selected"])
    sensor_routing["deprioritized"] = sensor_routing.get("deprioritized") if isinstance(sensor_routing.get("deprioritized"), list) else list(base_sensor_routing["deprioritized"])
    sensor_routing["lastUpdatedAt"] = coerce_text(sensor_routing.get("lastUpdatedAt"))
    out["sensorRouting"] = sensor_routing

    awareness_summary = out.get("awarenessSummary") if isinstance(out.get("awarenessSummary"), dict) else {}
    base_awareness = base["awarenessSummary"]
    awareness_summary["topActiveSensorPressures"] = coerce_string_list(awareness_summary.get("topActiveSensorPressures"), max_items=8)
    awareness_summary["currentFocus"] = coerce_text(awareness_summary.get("currentFocus")) or str(base_awareness["currentFocus"])
    awareness_summary["whyCurrentFocus"] = coerce_text(awareness_summary.get("whyCurrentFocus")) or str(base_awareness["whyCurrentFocus"])
    awareness_summary["focusNarrative"] = coerce_text(awareness_summary.get("focusNarrative")) or str(base_awareness["focusNarrative"])
    awareness_summary["deprioritized"] = coerce_string_list(awareness_summary.get("deprioritized"), max_items=8)
    awareness_summary["focusDrivers"] = awareness_summary.get("focusDrivers") if isinstance(awareness_summary.get("focusDrivers"), list) else list(base_awareness["focusDrivers"])
    awareness_summary["deprioritizedReasons"] = awareness_summary.get("deprioritizedReasons") if isinstance(awareness_summary.get("deprioritizedReasons"), list) else list(base_awareness["deprioritizedReasons"])
    awareness_summary["blindSpots"] = awareness_summary.get("blindSpots") if isinstance(awareness_summary.get("blindSpots"), list) else []
    awareness_summary["compressionQuality"] = float(awareness_summary.get("compressionQuality") or base_awareness["compressionQuality"])
    awareness_summary["selectedCount"] = int(awareness_summary.get("selectedCount") or base_awareness["selectedCount"])
    awareness_summary["deprioritizedCount"] = int(awareness_summary.get("deprioritizedCount") or base_awareness["deprioritizedCount"])
    awareness_summary["evidenceStatus"] = coerce_text(awareness_summary.get("evidenceStatus")) or str(base_awareness["evidenceStatus"])
    awareness_summary["uncertaintyClass"] = coerce_text(awareness_summary.get("uncertaintyClass")) or str(base_awareness["uncertaintyClass"])
    awareness_summary["provenanceSummary"] = coerce_text(awareness_summary.get("provenanceSummary")) or str(base_awareness["provenanceSummary"])
    awareness_summary["lastUpdatedAt"] = coerce_text(awareness_summary.get("lastUpdatedAt"))
    out["awarenessSummary"] = awareness_summary

    out["importantAwarenessChanges"] = out.get("importantAwarenessChanges") if isinstance(out.get("importantAwarenessChanges"), list) else []

    digest_readiness = out.get("digestReadiness") if isinstance(out.get("digestReadiness"), dict) else {}
    base_digest_readiness = base["digestReadiness"]
    digest_readiness["ready"] = bool(digest_readiness.get("ready", base_digest_readiness["ready"]))
    digest_readiness["reason"] = coerce_text(digest_readiness.get("reason"))
    digest_readiness["cadence"] = coerce_text(digest_readiness.get("cadence")) or str(base_digest_readiness["cadence"])
    digest_readiness["lastEvaluatedAt"] = coerce_text(digest_readiness.get("lastEvaluatedAt"))
    out["digestReadiness"] = digest_readiness

    digest_summary = out.get("digestSummary") if isinstance(out.get("digestSummary"), dict) else {}
    digest_summary["summary"] = coerce_text(digest_summary.get("summary"))
    digest_summary["focusNarrative"] = coerce_text(digest_summary.get("focusNarrative"))
    digest_summary["whyItMatters"] = coerce_string_list(digest_summary.get("whyItMatters"), max_items=8)
    digest_summary["deprioritized"] = coerce_string_list(digest_summary.get("deprioritized"), max_items=8)
    digest_summary["reviewWarranted"] = bool(digest_summary.get("reviewWarranted", base["digestSummary"]["reviewWarranted"]))
    digest_summary["topProposalClass"] = coerce_text(digest_summary.get("topProposalClass")) or str(base["digestSummary"]["topProposalClass"])
    digest_summary["topProposalWhyFirst"] = coerce_text(digest_summary.get("topProposalWhyFirst")) or str(base["digestSummary"]["topProposalWhyFirst"])
    digest_summary["topProposalTradeoff"] = coerce_text(digest_summary.get("topProposalTradeoff")) or str(base["digestSummary"]["topProposalTradeoff"])
    digest_summary["topProposalEvidenceHighlights"] = coerce_string_list(digest_summary.get("topProposalEvidenceHighlights"), max_items=6)
    digest_summary["topProposalStopAt"] = coerce_text(digest_summary.get("topProposalStopAt")) or str(base["digestSummary"]["topProposalStopAt"])
    digest_summary["deprioritizedProposals"] = coerce_string_list(digest_summary.get("deprioritizedProposals"), max_items=8)
    digest_summary["evidenceStatus"] = coerce_text(digest_summary.get("evidenceStatus")) or str(base["digestSummary"]["evidenceStatus"])
    digest_summary["uncertaintyClass"] = coerce_text(digest_summary.get("uncertaintyClass")) or str(base["digestSummary"]["uncertaintyClass"])
    digest_summary["provenanceSummary"] = coerce_text(digest_summary.get("provenanceSummary")) or str(base["digestSummary"]["provenanceSummary"])
    out["digestSummary"] = digest_summary

    out["evolutionFindings"] = out.get("evolutionFindings") if isinstance(out.get("evolutionFindings"), list) else []
    out["evolutionProposals"] = out.get("evolutionProposals") if isinstance(out.get("evolutionProposals"), list) else []
    out["capabilityGapFindings"] = out.get("capabilityGapFindings") if isinstance(out.get("capabilityGapFindings"), list) else []
    out["sensorClassCandidates"] = out.get("sensorClassCandidates") if isinstance(out.get("sensorClassCandidates"), list) else []

    evolution_digest = out.get("evolutionDigest") if isinstance(out.get("evolutionDigest"), dict) else {}
    base_evolution_digest = base["evolutionDigest"]
    evolution_digest["summary"] = coerce_text(evolution_digest.get("summary")) or str(base_evolution_digest["summary"])
    evolution_digest["proposalCount"] = int(evolution_digest.get("proposalCount") or base_evolution_digest["proposalCount"])
    evolution_digest["topProposalClass"] = coerce_text(evolution_digest.get("topProposalClass")) or str(base_evolution_digest["topProposalClass"])
    evolution_digest["topProposalQuality"] = float(evolution_digest.get("topProposalQuality") or base_evolution_digest["topProposalQuality"])
    evolution_digest["topProposalReason"] = coerce_text(evolution_digest.get("topProposalReason")) or str(base_evolution_digest["topProposalReason"])
    evolution_digest["orderingNarrative"] = coerce_text(evolution_digest.get("orderingNarrative")) or str(base_evolution_digest["orderingNarrative"])
    evolution_digest["deprioritizedProposalClasses"] = coerce_string_list(evolution_digest.get("deprioritizedProposalClasses"), max_items=8)
    evolution_digest["topProposalTradeoff"] = coerce_text(evolution_digest.get("topProposalTradeoff")) or str(base_evolution_digest["topProposalTradeoff"])
    evolution_digest["topProposalEvidenceHighlights"] = coerce_string_list(evolution_digest.get("topProposalEvidenceHighlights"), max_items=6)
    evolution_digest["topProposalStopAt"] = coerce_text(evolution_digest.get("topProposalStopAt")) or str(base_evolution_digest["topProposalStopAt"])
    evolution_digest["approvalBoundary"] = coerce_text(evolution_digest.get("approvalBoundary")) or str(base_evolution_digest["approvalBoundary"])
    evolution_digest["evidenceStatus"] = coerce_text(evolution_digest.get("evidenceStatus")) or str(base_evolution_digest["evidenceStatus"])
    evolution_digest["uncertaintyClass"] = coerce_text(evolution_digest.get("uncertaintyClass")) or str(base_evolution_digest["uncertaintyClass"])
    evolution_digest["provenanceSummary"] = coerce_text(evolution_digest.get("provenanceSummary")) or str(base_evolution_digest["provenanceSummary"])
    out["evolutionDigest"] = evolution_digest

    out["maintenanceFindings"] = out.get("maintenanceFindings") if isinstance(out.get("maintenanceFindings"), list) else []
    out["maintenanceActions"] = out.get("maintenanceActions") if isinstance(out.get("maintenanceActions"), list) else []
    maintenance_state = out.get("maintenanceState") if isinstance(out.get("maintenanceState"), dict) else {}
    base_maintenance_state = base["maintenanceState"]
    maintenance_state["mode"] = coerce_text(maintenance_state.get("mode")) or str(base_maintenance_state["mode"])
    maintenance_state["maintenanceDue"] = bool(maintenance_state.get("maintenanceDue", base_maintenance_state["maintenanceDue"]))
    maintenance_state["autoTriggered"] = bool(maintenance_state.get("autoTriggered", base_maintenance_state["autoTriggered"]))
    maintenance_state["triggerReasons"] = coerce_string_list(maintenance_state.get("triggerReasons"), max_items=10)
    maintenance_state["lastRunAt"] = coerce_text(maintenance_state.get("lastRunAt"))
    maintenance_state["lastRunSource"] = coerce_text(maintenance_state.get("lastRunSource"))
    maintenance_state["lastEvaluatedAt"] = coerce_text(maintenance_state.get("lastEvaluatedAt"))
    maintenance_state["evaluationSource"] = coerce_text(maintenance_state.get("evaluationSource"))
    maintenance_state["lastRunStale"] = bool(maintenance_state.get("lastRunStale", base_maintenance_state["lastRunStale"]))
    maintenance_state["autoAppliedCount"] = int(maintenance_state.get("autoAppliedCount") or base_maintenance_state["autoAppliedCount"])
    maintenance_state["proposalOnlyCount"] = int(maintenance_state.get("proposalOnlyCount") or base_maintenance_state["proposalOnlyCount"])
    maintenance_state["selectedAutoSafeClasses"] = coerce_string_list(maintenance_state.get("selectedAutoSafeClasses"), max_items=16)
    maintenance_state["deferredAutoSafeClasses"] = coerce_string_list(maintenance_state.get("deferredAutoSafeClasses"), max_items=16)
    maintenance_state["bottleneckSignature"] = coerce_text(maintenance_state.get("bottleneckSignature"))
    maintenance_state["selectedWhyNow"] = coerce_text(maintenance_state.get("selectedWhyNow"))
    maintenance_state["unblockCondition"] = coerce_text(maintenance_state.get("unblockCondition"))
    deferred_details = maintenance_state.get("deferredAutoSafeDetails") if isinstance(maintenance_state.get("deferredAutoSafeDetails"), list) else []
    maintenance_state["deferredAutoSafeDetails"] = [
        {
            "class": coerce_text(item.get("class")),
            "selectionState": coerce_text(item.get("selectionState")) or "deferred",
            "priorityReason": coerce_text(item.get("priorityReason")),
            "whyDeferred": coerce_text(item.get("whyDeferred")),
            "bottleneckSignature": coerce_text(item.get("bottleneckSignature")),
            "nextReviewTrigger": coerce_text(item.get("nextReviewTrigger")),
            "unblockCondition": coerce_text(item.get("unblockCondition")),
        }
        for item in deferred_details
        if isinstance(item, dict) and coerce_text(item.get("class"))
    ][:8]
    out["maintenanceState"] = maintenance_state

    uncertainty_profile = out.get("uncertaintyProfile") if isinstance(out.get("uncertaintyProfile"), dict) else {}
    base_uncertainty = base["uncertaintyProfile"]
    uncertainty_profile["evidenceMix"] = uncertainty_profile.get("evidenceMix") if isinstance(uncertainty_profile.get("evidenceMix"), dict) else dict(base_uncertainty["evidenceMix"])
    uncertainty_profile["confidenceWarnings"] = coerce_string_list(uncertainty_profile.get("confidenceWarnings"), max_items=10)
    uncertainty_profile["lastUpdatedAt"] = coerce_text(uncertainty_profile.get("lastUpdatedAt"))
    out["uncertaintyProfile"] = uncertainty_profile

    continuity_state = out.get("continuityState") if isinstance(out.get("continuityState"), dict) else {}
    base_continuity_state = base["continuityState"]
    continuity_state["available"] = bool(continuity_state.get("available", base_continuity_state["available"]))
    continuity_state["fresh"] = bool(continuity_state.get("fresh", base_continuity_state["fresh"]))
    continuity_state["requiredFirst"] = bool(continuity_state.get("requiredFirst", base_continuity_state["requiredFirst"]))
    continuity_state["fallbackUsed"] = bool(continuity_state.get("fallbackUsed", base_continuity_state["fallbackUsed"]))
    continuity_state["reason"] = coerce_text(continuity_state.get("reason")) or str(base_continuity_state["reason"])
    out["continuityState"] = continuity_state

    latest_continuity = out.get("latestContinuityPacket") if isinstance(out.get("latestContinuityPacket"), dict) else {}
    out["latestContinuityPacket"] = latest_continuity

    continuity_freshness = out.get("continuityFreshness") if isinstance(out.get("continuityFreshness"), dict) else {}
    base_continuity_freshness = base["continuityFreshness"]
    continuity_freshness["fresh"] = bool(continuity_freshness.get("fresh", base_continuity_freshness["fresh"]))
    continuity_freshness["ageMinutes"] = int(continuity_freshness.get("ageMinutes") or base_continuity_freshness["ageMinutes"])
    continuity_freshness["ttlMinutes"] = int(continuity_freshness.get("ttlMinutes") or base_continuity_freshness["ttlMinutes"])
    continuity_freshness["expired"] = bool(continuity_freshness.get("expired", base_continuity_freshness["expired"]))
    continuity_freshness["reason"] = coerce_text(continuity_freshness.get("reason")) or str(base_continuity_freshness["reason"])
    continuity_freshness["evaluatedAt"] = coerce_text(continuity_freshness.get("evaluatedAt"))
    out["continuityFreshness"] = continuity_freshness

    out["continuitySourceLane"] = coerce_text(out.get("continuitySourceLane"))
    out["continuitySessionKey"] = coerce_text(out.get("continuitySessionKey"))
    out["continuitySessionScope"] = coerce_text(out.get("continuitySessionScope")) or str(base["continuitySessionScope"])
    out["continuityExactTail"] = out.get("continuityExactTail") if isinstance(out.get("continuityExactTail"), list) else []
    out["continuityDeltaSummary"] = coerce_text(out.get("continuityDeltaSummary"))
    out["continuityRequiredFirst"] = bool(out.get("continuityRequiredFirst", base["continuityRequiredFirst"]))
    out["continuityFallbackUsed"] = bool(out.get("continuityFallbackUsed", base["continuityFallbackUsed"]))

    out["evalScorecard"] = out.get("evalScorecard") if isinstance(out.get("evalScorecard"), dict) else {}
    return out


def normalized_backvoice_runtime(runtime: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    ensured = ensure_runtime_defaults(runtime, policy)
    backvoice_runtime = ensured.get("backvoice") if isinstance(ensured.get("backvoice"), dict) else {}
    active_provider = coerce_text(backvoice_runtime.get("activeProvider")).lower() or "openclaw"
    shadow_provider = coerce_text(backvoice_runtime.get("shadowProvider")).lower() or ("codex" if active_provider != "codex" else "openclaw")
    mode = coerce_text(backvoice_runtime.get("mode")).lower() or "shadow"
    fallback_enabled = bool(backvoice_runtime.get("fallbackEnabled", mode == "shadow"))
    openclaw_suspended = bool(backvoice_runtime.get("openclawBackvoiceSuspended", mode == "codex_only"))
    shadow_execution_enabled = bool(backvoice_runtime.get("shadowExecutionEnabled", mode == "shadow"))
    if rollout_forces_codex_only(policy) or mode == "codex_only" or openclaw_suspended:
        mode = "codex_only"
        active_provider = "codex"
        fallback_enabled = False
        openclaw_suspended = True
        shadow_execution_enabled = False
    if active_provider == shadow_provider:
        shadow_provider = "openclaw" if active_provider != "openclaw" else "codex"
    backvoice_runtime["activeProvider"] = active_provider
    backvoice_runtime["shadowProvider"] = shadow_provider
    backvoice_runtime["mode"] = mode
    backvoice_runtime["fallbackEnabled"] = fallback_enabled
    backvoice_runtime["openclawBackvoiceSuspended"] = openclaw_suspended
    backvoice_runtime["shadowExecutionEnabled"] = shadow_execution_enabled
    ensured["backvoice"] = backvoice_runtime
    return backvoice_runtime


def load_runtime_state(conn: sqlite3.Connection, policy: dict[str, Any] | None = None) -> dict[str, Any]:
    row = conn.execute("SELECT state_json FROM runtime_state WHERE state_key = 'me_anna';").fetchone()
    if not row:
        return default_runtime_state(policy)
    try:
        parsed = json.loads(str(row["state_json"] or "{}"))
    except Exception:
        return default_runtime_state(policy)
    return ensure_runtime_defaults(parsed if isinstance(parsed, dict) else {}, policy)


def save_runtime_state(conn: sqlite3.Connection, state: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO runtime_state(state_key, state_json, updated_at)
        VALUES ('me_anna', ?, ?)
        ON CONFLICT(state_key) DO UPDATE SET state_json = excluded.state_json, updated_at = excluded.updated_at;
        """,
        (json.dumps(state, ensure_ascii=True), now_iso()),
    )
    conn.commit()


def continuity_session_key(conn: sqlite3.Connection, preferred_session_key: str = "") -> str:
    resolved_session_key, _ = continuity_session_scope(conn, preferred_session_key)
    return resolved_session_key


def continuity_session_scope(conn: sqlite3.Connection, preferred_session_key: str = "") -> tuple[str, str]:
    session_key = coerce_text(preferred_session_key)
    if session_key and session_key not in {"__idle__", "__no_session__"} and not is_synthetic_session_key(session_key):
        return session_key, "preferred_session"
    live_session = canonicalize_live_runtime_records(conn)
    if live_session and not is_synthetic_session_key(live_session):
        return live_session, "canonical_live_session"
    latest = latest_visible_turn_plan(conn, session_key)
    if latest:
        latest_session_key = coerce_text(latest["session_key"])
        if latest_session_key:
            return latest_session_key, "latest_visible_session"
    return session_key or "__no_session__", "no_session_fallback"


def normalize_continuity_exact_tail(raw: Any) -> list[dict[str, Any]]:
    tail: list[dict[str, Any]] = []
    for item in list(raw or [])[:CONTINUITY_EXACT_TAIL_LIMIT]:
        if not isinstance(item, dict):
            continue
        tail.append(
            {
                "at": coerce_text(item.get("at")),
                "lane": coerce_text(item.get("lane")),
                "event": normalize_preview(item.get("event"), 280),
            }
        )
    return tail


def serialize_continuity_packet(row: sqlite3.Row | dict[str, Any] | None) -> dict[str, Any]:
    raw = dict(row or {})
    packet = {
        "packetId": coerce_text(raw.get("packet_id") or raw.get("packetId")),
        "sessionKey": coerce_text(raw.get("session_key") or raw.get("sessionKey")),
        "continuitySessionKey": coerce_text(raw.get("continuity_session_key") or raw.get("continuitySessionKey") or raw.get("session_key") or raw.get("sessionKey")),
        "continuitySessionScope": coerce_text(raw.get("continuity_session_scope") or raw.get("continuitySessionScope")),
        "packetKind": coerce_text(raw.get("packet_kind") or raw.get("packetKind")) or "continuity_packet_v1",
        "sourceLane": coerce_text(raw.get("source_lane") or raw.get("sourceLane")),
        "sourceRef": coerce_text(raw.get("source_ref") or raw.get("sourceRef")),
        "createdAt": coerce_text(raw.get("created_at") or raw.get("createdAt")),
        "supersedesPacketId": coerce_text(raw.get("supersedes_packet_id") or raw.get("supersedesPacketId")),
        "verifiedSnapshot": {},
        "exactTail": [],
        "rollingDelta": {},
        "freshness": {},
        "consumptionState": {},
        "provenanceSummary": coerce_text(raw.get("provenance_summary") or raw.get("provenanceSummary")),
        "uncertaintyClass": coerce_text(raw.get("uncertainty_class") or raw.get("uncertaintyClass")) or "inferred",
    }
    json_fields = {
        "verifiedSnapshot": raw.get("verified_snapshot_json", raw.get("verifiedSnapshot")),
        "exactTail": raw.get("exact_tail_json", raw.get("exactTail")),
        "rollingDelta": raw.get("rolling_delta_json", raw.get("rollingDelta")),
        "freshness": raw.get("freshness_json", raw.get("freshness")),
        "consumptionState": raw.get("consumption_state_json", raw.get("consumptionState")),
    }
    for key, value in json_fields.items():
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except Exception:
                value = {} if key != "exactTail" else []
        if key == "exactTail":
            packet[key] = normalize_continuity_exact_tail(value)
        else:
            packet[key] = value if isinstance(value, dict) else {}
    return packet


def latest_continuity_packet(
    conn: sqlite3.Connection,
    preferred_session_key: str = "",
    source_lane: str = "",
) -> dict[str, Any] | None:
    session_key, session_scope = continuity_session_scope(conn, preferred_session_key)
    params: list[Any] = [session_key]
    where = "WHERE session_key = ?"
    lane = coerce_text(source_lane)
    if lane:
        where += " AND source_lane = ?"
        params.append(lane)
    row = conn.execute(
        f"""
        SELECT packet_id, session_key, packet_kind, source_lane, source_ref, created_at, supersedes_packet_id,
               verified_snapshot_json, exact_tail_json, rolling_delta_json, freshness_json, consumption_state_json,
               provenance_summary, uncertainty_class
        FROM continuity_packets
        {where}
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        tuple(params),
    ).fetchone()
    if not row:
        return None
    packet = serialize_continuity_packet(row)
    packet["continuitySessionKey"] = session_key
    packet["continuitySessionScope"] = session_scope
    return packet


def build_continuity_freshness(created_at: str, ttl_minutes: int = CONTINUITY_PACKET_TTL_MINUTES) -> dict[str, Any]:
    created_dt = parse_iso(created_at) or now_utc()
    age_minutes = max(0, int((now_utc() - created_dt).total_seconds() // 60))
    expired = age_minutes > max(1, int(ttl_minutes))
    return {
        "fresh": not expired,
        "ageMinutes": age_minutes,
        "ttlMinutes": max(1, int(ttl_minutes)),
        "expired": expired,
        "reason": "fresh continuity packet" if not expired else "continuity packet expired",
        "evaluatedAt": now_iso(),
    }


def summarize_selected_maintenance_classes(runtime: dict[str, Any]) -> tuple[list[str], list[str]]:
    maintenance_state = runtime.get("maintenanceState") if isinstance(runtime.get("maintenanceState"), dict) else {}
    selected = coerce_string_list(maintenance_state.get("selectedAutoSafeClasses"), max_items=8)
    deferred = coerce_string_list(maintenance_state.get("deferredAutoSafeClasses"), max_items=8)
    if selected or deferred:
        return selected, deferred
    actions = runtime.get("maintenanceActions") if isinstance(runtime.get("maintenanceActions"), list) else []
    selected = []
    deferred = []
    for item in actions:
        if not isinstance(item, dict):
            continue
        action_class = coerce_text(item.get("class"))
        if not action_class:
            continue
        if bool(item.get("selected")) or bool(item.get("applied")):
            selected.append(action_class)
        else:
            deferred.append(action_class)
    return dedupe_strings(selected, max_items=8), dedupe_strings(deferred, max_items=8)


def build_continuity_verified_snapshot(
    runtime: dict[str, Any],
    commitments: list[dict[str, Any]],
    latest_turn: sqlite3.Row | dict[str, Any] | None = None,
    recovery: dict[str, Any] | None = None,
) -> dict[str, Any]:
    latest = latest_turn if isinstance(latest_turn, dict) else dict(latest_turn or {})
    active_root = runtime.get("activeRoot") if isinstance(runtime.get("activeRoot"), dict) else {}
    wrapper_focus = runtime.get("wrapperFocus") if isinstance(runtime.get("wrapperFocus"), dict) else {}
    message_readiness = runtime.get("messageReadiness") if isinstance(runtime.get("messageReadiness"), dict) else {}
    sensor_pressure = runtime.get("sensorPressure") if isinstance(runtime.get("sensorPressure"), dict) else {}
    uncertainty_profile = runtime.get("uncertaintyProfile") if isinstance(runtime.get("uncertaintyProfile"), dict) else {}
    evolution_digest = runtime.get("evolutionDigest") if isinstance(runtime.get("evolutionDigest"), dict) else {}
    selected_maintenance, deferred_maintenance = summarize_selected_maintenance_classes(runtime)
    top_pressures = []
    for item in list(sensor_pressure.get("topActive") or [])[:4]:
        if not isinstance(item, dict):
            continue
        top_pressures.append(
            {
                "label": coerce_text(item.get("label")),
                "sensorClass": coerce_text(item.get("sensorClass")),
                "score": float(item.get("score") or 0),
            }
        )
    return {
        "activeRoot": {
            "rootText": coerce_text(active_root.get("rootText")),
            "rootKind": coerce_text(active_root.get("rootKind")),
        },
        "wrapperFocus": {
            "title": coerce_text(wrapper_focus.get("title")),
            "blocker": coerce_text(wrapper_focus.get("blocker")),
            "prerequisite": coerce_text(wrapper_focus.get("prerequisite")),
        },
        "activeCommitments": [
            {
                "status": coerce_text(item.get("status")),
                "title": coerce_text(item.get("title")),
                "nextAction": coerce_text(item.get("nextAction")),
            }
            for item in commitments[:4]
        ],
        "nextAction": coerce_text(latest.get("next_action") or latest.get("nextAction") or (recovery or {}).get("nextAction")),
        "messageReadiness": {
            "state": coerce_text(message_readiness.get("state")),
            "reason": coerce_text(message_readiness.get("reason")) or coerce_text(runtime.get("readinessReason")),
        },
        "topAwarenessPressures": top_pressures,
        "maintenanceSelected": selected_maintenance,
        "maintenanceDeferred": deferred_maintenance,
        "uncertaintySummary": coerce_string_list(uncertainty_profile.get("confidenceWarnings"), max_items=4),
        "topEvolutionProposal": {
            "proposalClass": coerce_text(evolution_digest.get("topProposalClass")),
            "tradeoff": coerce_text(evolution_digest.get("topProposalTradeoff")),
        },
    }


def build_continuity_exact_tail(
    conn: sqlite3.Connection,
    session_key: str,
    source_lane: str,
    event_text: str,
    created_at: str,
) -> list[dict[str, Any]]:
    previous = latest_continuity_packet(conn, session_key)
    tail = previous.get("exactTail") if previous and isinstance(previous.get("exactTail"), list) else []
    entry = {
        "at": created_at,
        "lane": source_lane,
        "event": normalize_preview(event_text, 280),
    }
    normalized_tail = normalize_continuity_exact_tail(tail)
    return [entry, *normalized_tail][:CONTINUITY_EXACT_TAIL_LIMIT]


def build_continuity_rolling_delta(
    previous_packet: dict[str, Any] | None,
    verified_snapshot: dict[str, Any],
    event_text: str,
) -> dict[str, Any]:
    previous_snapshot = previous_packet.get("verifiedSnapshot") if previous_packet and isinstance(previous_packet.get("verifiedSnapshot"), dict) else {}
    changes: list[str] = []
    previous_root = coerce_text(((previous_snapshot.get("activeRoot") or {}) if isinstance(previous_snapshot.get("activeRoot"), dict) else {}).get("rootText"))
    current_root = coerce_text(((verified_snapshot.get("activeRoot") or {}) if isinstance(verified_snapshot.get("activeRoot"), dict) else {}).get("rootText"))
    if current_root and current_root != previous_root:
        changes.append(f"focus shift -> {current_root}")
    previous_readiness = coerce_text(((previous_snapshot.get("messageReadiness") or {}) if isinstance(previous_snapshot.get("messageReadiness"), dict) else {}).get("state"))
    current_readiness = coerce_text(((verified_snapshot.get("messageReadiness") or {}) if isinstance(verified_snapshot.get("messageReadiness"), dict) else {}).get("state"))
    if current_readiness and current_readiness != previous_readiness:
        changes.append(f"readiness shift -> {current_readiness}")
    previous_proposal = coerce_text(((previous_snapshot.get("topEvolutionProposal") or {}) if isinstance(previous_snapshot.get("topEvolutionProposal"), dict) else {}).get("proposalClass"))
    current_proposal = coerce_text(((verified_snapshot.get("topEvolutionProposal") or {}) if isinstance(verified_snapshot.get("topEvolutionProposal"), dict) else {}).get("proposalClass"))
    if current_proposal and current_proposal != previous_proposal:
        changes.append(f"proposal priority -> {current_proposal}")
    previous_next = coerce_text(previous_snapshot.get("nextAction"))
    current_next = coerce_text(verified_snapshot.get("nextAction"))
    if current_next and current_next != previous_next:
        changes.append(f"next action -> {current_next}")
    return {
        "summary": "; ".join(changes) or normalize_preview(event_text, 220),
        "changes": changes,
        "expiresAt": (now_utc() + timedelta(minutes=90)).isoformat().replace("+00:00", "Z"),
    }


def prune_continuity_packets(conn: sqlite3.Connection, session_key: str, keep_limit: int = 40) -> None:
    rows = conn.execute(
        """
        SELECT packet_id
        FROM continuity_packets
        WHERE session_key = ?
        ORDER BY created_at DESC;
        """,
        (session_key,),
    ).fetchall()
    stale_ids = [str(row["packet_id"]) for row in rows[keep_limit:]]
    if not stale_ids:
        return
    placeholders = ",".join("?" for _ in stale_ids)
    conn.execute(f"DELETE FROM continuity_packets WHERE packet_id IN ({placeholders});", tuple(stale_ids))


def write_continuity_packet(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    session_key: str,
    source_lane: str,
    source_ref: str,
    runtime: dict[str, Any],
    commitments: list[dict[str, Any]],
    latest_turn: sqlite3.Row | dict[str, Any] | None,
    recovery: dict[str, Any] | None,
    event_text: str,
    provenance_summary: str,
    uncertainty_class: str,
) -> dict[str, Any]:
    canonical_session, session_scope = continuity_session_scope(conn, session_key)
    created_at = now_iso()
    latest_same_lane = latest_continuity_packet(conn, canonical_session, source_lane)
    previous_packet = latest_continuity_packet(conn, canonical_session)
    verified_snapshot = build_continuity_verified_snapshot(runtime, commitments, latest_turn, recovery)
    exact_tail = build_continuity_exact_tail(conn, canonical_session, source_lane, event_text, created_at)
    rolling_delta = build_continuity_rolling_delta(previous_packet, verified_snapshot, event_text)
    freshness = build_continuity_freshness(created_at)
    packet = {
        "packetId": str(uuid.uuid4()),
        "sessionKey": canonical_session,
        "continuitySessionKey": canonical_session,
        "continuitySessionScope": session_scope,
        "packetKind": "continuity_packet_v1",
        "sourceLane": source_lane,
        "sourceRef": coerce_text(source_ref),
        "createdAt": created_at,
        "supersedesPacketId": coerce_text((latest_same_lane or {}).get("packetId")),
        "verifiedSnapshot": verified_snapshot,
        "exactTail": exact_tail,
        "rollingDelta": rolling_delta,
        "freshness": freshness,
        "consumptionState": {
            "requiredFirst": True,
            "consumedBy": [],
            "consumedAt": "",
            "handoffAcknowledged": False,
            "handoffAcknowledgedAt": "",
            "handoffFromPacketId": "",
            "handoffFromLane": "",
            "handoffFromSourceRef": "",
        },
        "provenanceSummary": normalize_preview(provenance_summary, 240),
        "uncertaintyClass": coerce_text(uncertainty_class) or "inferred",
    }
    latest_runtime_packet = runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {}
    continuity_state = runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {}
    continuity_fallback_used = bool(runtime.get("continuityFallbackUsed"))
    handoff_from_packet_id = coerce_text(latest_runtime_packet.get("packetId"))
    handoff_from_lane = coerce_text(latest_runtime_packet.get("sourceLane"))
    handoff_from_source_ref = coerce_text(latest_runtime_packet.get("sourceRef"))
    handoff_acknowledged = bool(
        handoff_from_packet_id
        and bool(continuity_state.get("available"))
        and not continuity_fallback_used
    )
    if handoff_acknowledged:
        packet["consumptionState"].update(
            {
                "handoffAcknowledged": True,
                "handoffAcknowledgedAt": created_at,
                "handoffFromPacketId": handoff_from_packet_id,
                "handoffFromLane": handoff_from_lane,
                "handoffFromSourceRef": handoff_from_source_ref,
            }
        )
    conn.execute(
        """
        INSERT INTO continuity_packets(packet_id, session_key, packet_kind, source_lane, source_ref, created_at, supersedes_packet_id,
                                       verified_snapshot_json, exact_tail_json, rolling_delta_json, freshness_json, consumption_state_json,
                                       provenance_summary, uncertainty_class)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            packet["packetId"],
            packet["sessionKey"],
            packet["packetKind"],
            packet["sourceLane"],
            packet["sourceRef"],
            packet["createdAt"],
            packet["supersedesPacketId"],
            json.dumps(packet["verifiedSnapshot"], ensure_ascii=True),
            json.dumps(packet["exactTail"], ensure_ascii=True),
            json.dumps(packet["rollingDelta"], ensure_ascii=True),
            json.dumps(packet["freshness"], ensure_ascii=True),
            json.dumps(packet["consumptionState"], ensure_ascii=True),
            packet["provenanceSummary"],
            packet["uncertaintyClass"],
        ),
    )
    prune_continuity_packets(conn, canonical_session)
    conn.commit()
    write_json_file(workspace / HEADVOICE_CONTINUITY_LATEST_REL, packet)
    append_jsonl(workspace / HEADVOICE_CONTINUITY_HISTORY_REL, packet)
    return packet


def build_continuity_runtime_view(
    packet: dict[str, Any] | None,
    fallback_used: bool,
    reason: str,
    continuity_session_key_value: str = "",
    continuity_session_scope_value: str = "",
) -> dict[str, Any]:
    latest_packet = dict(packet) if isinstance(packet, dict) else {}
    freshness = latest_packet.get("freshness") if isinstance(latest_packet.get("freshness"), dict) else build_continuity_freshness("")
    exact_tail = normalize_continuity_exact_tail(latest_packet.get("exactTail"))
    delta_summary = coerce_text(((latest_packet.get("rollingDelta") or {}) if isinstance(latest_packet.get("rollingDelta"), dict) else {}).get("summary"))
    source_lane = coerce_text(latest_packet.get("sourceLane"))
    consumption_state = latest_packet.get("consumptionState") if isinstance(latest_packet.get("consumptionState"), dict) else {}
    consumed_by = coerce_string_list(consumption_state.get("consumedBy"), max_items=8)
    consumed_at = coerce_text(consumption_state.get("consumedAt"))
    required_first = bool(consumption_state.get("requiredFirst", True))
    handoff_acknowledged = bool(consumption_state.get("handoffAcknowledged"))
    handoff_acknowledged_at = coerce_text(consumption_state.get("handoffAcknowledgedAt"))
    handoff_from_packet_id = coerce_text(consumption_state.get("handoffFromPacketId"))
    handoff_from_lane = coerce_text(consumption_state.get("handoffFromLane"))
    handoff_from_source_ref = coerce_text(consumption_state.get("handoffFromSourceRef"))
    continuity_session_key_value = coerce_text(continuity_session_key_value) or coerce_text(latest_packet.get("sessionKey"))
    continuity_session_scope_value = coerce_text(continuity_session_scope_value) or "no_session_fallback"
    latest_packet["continuitySessionKey"] = continuity_session_key_value
    latest_packet["continuitySessionScope"] = continuity_session_scope_value
    available = bool(latest_packet)
    awaiting_handoff = bool(available and freshness.get("fresh") and not fallback_used and required_first and not consumed_by)
    if awaiting_handoff and handoff_acknowledged:
        handoff_lane_note = handoff_from_lane or "previous lane"
        consumption_reason = f"fresh continuity packet emitted after consuming {handoff_lane_note}; awaiting next handoff"
    elif awaiting_handoff:
        consumption_reason = "fresh continuity packet awaiting first consumer acknowledgement"
    elif consumed_by:
        consumption_reason = f"continuity packet consumed by {', '.join(consumed_by[:3])}"
    elif not available:
        consumption_reason = "no continuity packet available"
    elif fallback_used:
        consumption_reason = "continuity fallback in use"
    else:
        consumption_reason = "continuity packet available"
    return {
        "continuityState": {
            "available": available,
            "fresh": bool(freshness.get("fresh")) and not fallback_used,
            "requiredFirst": required_first,
            "fallbackUsed": bool(fallback_used),
            "reason": coerce_text(reason) or coerce_text(freshness.get("reason")) or "continuity packet unavailable",
        },
        "latestContinuityPacket": latest_packet,
        "continuityFreshness": freshness,
        "continuitySessionKey": continuity_session_key_value,
        "continuitySessionScope": continuity_session_scope_value,
        "continuitySourceLane": source_lane,
        "continuityExactTail": exact_tail,
        "continuityDeltaSummary": delta_summary,
        "continuityConsumptionState": {
            "requiredFirst": required_first,
            "consumedBy": consumed_by,
            "consumedAt": consumed_at,
            "handoffAcknowledged": handoff_acknowledged,
            "handoffAcknowledgedAt": handoff_acknowledged_at,
            "handoffFromPacketId": handoff_from_packet_id,
            "handoffFromLane": handoff_from_lane,
            "handoffFromSourceRef": handoff_from_source_ref,
            "awaitingHandoff": awaiting_handoff,
            "reason": consumption_reason,
        },
        "continuityRequiredFirst": required_first,
        "continuityFallbackUsed": bool(fallback_used),
    }


def consume_latest_continuity_packet(
    conn: sqlite3.Connection,
    preferred_session_key: str,
    consumer_lane: str,
    mutate: bool = False,
    workspace: pathlib.Path | None = None,
) -> dict[str, Any]:
    resolved_session_key, resolved_session_scope = continuity_session_scope(conn, preferred_session_key)
    packet = latest_continuity_packet(conn, resolved_session_key)
    if not packet:
        return build_continuity_runtime_view({}, True, "no continuity packet available", resolved_session_key, resolved_session_scope)
    freshness = build_continuity_freshness(coerce_text(packet.get("createdAt")))
    packet["freshness"] = freshness
    fallback_used = not bool(freshness.get("fresh"))
    reason = coerce_text(freshness.get("reason"))
    if mutate:
        consumption_state = packet.get("consumptionState") if isinstance(packet.get("consumptionState"), dict) else {}
        consumed_by = coerce_string_list(consumption_state.get("consumedBy"), max_items=8)
        if consumer_lane:
            consumed_by = dedupe_strings([consumer_lane, *consumed_by], max_items=8)
        consumption_state["requiredFirst"] = True
        consumption_state["consumedBy"] = consumed_by
        consumption_state["consumedAt"] = now_iso()
        packet["consumptionState"] = consumption_state
        conn.execute(
            "UPDATE continuity_packets SET freshness_json = ?, consumption_state_json = ? WHERE packet_id = ?;",
            (
                json.dumps(freshness, ensure_ascii=True),
                json.dumps(consumption_state, ensure_ascii=True),
                coerce_text(packet.get("packetId")),
            ),
        )
        conn.commit()
        if workspace is not None:
            write_json_file(workspace / HEADVOICE_CONTINUITY_LATEST_REL, packet)
    return build_continuity_runtime_view(packet, fallback_used, reason, resolved_session_key, resolved_session_scope)


def apply_continuity_runtime_view(runtime: dict[str, Any], continuity_view: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    for key in [
        "continuityState",
        "latestContinuityPacket",
        "continuityFreshness",
        "continuitySessionKey",
        "continuitySessionScope",
        "continuitySourceLane",
        "continuityExactTail",
        "continuityDeltaSummary",
        "continuityConsumptionState",
        "continuityRequiredFirst",
        "continuityFallbackUsed",
    ]:
        runtime[key] = continuity_view.get(key)
    return runtime


def render_continuity_context_block(continuity_view: dict[str, Any]) -> str:
    state = continuity_view.get("continuityState") if isinstance(continuity_view.get("continuityState"), dict) else {}
    latest_packet = continuity_view.get("latestContinuityPacket") if isinstance(continuity_view.get("latestContinuityPacket"), dict) else {}
    verified_snapshot = latest_packet.get("verifiedSnapshot") if isinstance(latest_packet.get("verifiedSnapshot"), dict) else {}
    active_root = verified_snapshot.get("activeRoot") if isinstance(verified_snapshot.get("activeRoot"), dict) else {}
    wrapper_focus = verified_snapshot.get("wrapperFocus") if isinstance(verified_snapshot.get("wrapperFocus"), dict) else {}
    message_readiness = verified_snapshot.get("messageReadiness") if isinstance(verified_snapshot.get("messageReadiness"), dict) else {}
    top_proposal = verified_snapshot.get("topEvolutionProposal") if isinstance(verified_snapshot.get("topEvolutionProposal"), dict) else {}
    lines = [
        "Continuity required first.",
        f"Continuity session: {coerce_text(continuity_view.get('continuitySessionKey')) or '__no_session__'} [{coerce_text(continuity_view.get('continuitySessionScope')) or 'no_session_fallback'}]",
        f"Continuity source lane: {coerce_text(continuity_view.get('continuitySourceLane')) or 'none'}",
        f"Continuity state: {coerce_text(state.get('reason'))}",
        f"Carry forward root: {coerce_text(active_root.get('rootText'))}",
        f"Carry forward wrapper: {coerce_text(wrapper_focus.get('title'))}",
        f"Carry forward next action: {coerce_text(verified_snapshot.get('nextAction'))}",
        f"Carry forward readiness: {coerce_text(message_readiness.get('state'))}",
        f"Carry forward proposal: {coerce_text(top_proposal.get('proposalClass'))}",
    ]
    delta_summary = coerce_text(continuity_view.get("continuityDeltaSummary"))
    if delta_summary:
        lines.append(f"Recent delta: {delta_summary}")
    exact_tail = continuity_view.get("continuityExactTail") if isinstance(continuity_view.get("continuityExactTail"), list) else []
    for item in exact_tail[:CONTINUITY_EXACT_TAIL_LIMIT]:
        if not isinstance(item, dict):
            continue
        lines.append(f"Recent exact event: [{coerce_text(item.get('lane'))}] {coerce_text(item.get('event'))}")
    return "\n".join([line for line in lines if line]).strip()


def parse_json_stdin() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    parsed = json.loads(raw)
    return parsed if isinstance(parsed, dict) else {}


def run_subprocess(command: list[str], cwd: pathlib.Path, timeout: int) -> tuple[bool, int, str, str]:
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1, int(timeout)),
            check=False,
        )
    except subprocess.TimeoutExpired as err:
        return False, -1, str(err.stdout or ""), f"timeout: {err}"
    except Exception as err:
        return False, -2, "", str(err)
    return proc.returncode == 0, proc.returncode, proc.stdout, proc.stderr


def parse_json_output(raw: str) -> dict[str, Any] | None:
    text = str(raw or "").strip()
    if not text:
        return None
    candidates = [text] + [line.strip() for line in text.splitlines() if line.strip()]
    for candidate in reversed(candidates):
        if not candidate.startswith("{"):
            continue
        try:
            parsed = json.loads(candidate)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def classify_turn_mode(prompt: str, agent_id: str) -> str:
    p = prompt.lower()
    if agent_id == "backvoice":
        return "backvoice_consult"
    if "body" in agent_id:
        return "body_task"
    if any(token in p for token in ["recover", "recovery", "resume", "restart", "handoff", "context drift", "amnesia"]):
        return "recovery"
    if any(token in p for token in ["policy tuner", "autotune", "hebbian", "structural", "continuity", "sqlite"]):
        return "learning_eval"
    if any(token in p for token in ["maintenance", "watcher", "integrity check", "status digest"]):
        return "maintenance"
    if any(token in p for token in ["plan", "strategy", "architecture", "design", "rollout", "migration", "root cause"]):
        return "interactive_plan"
    return TURN_MODE_DEFAULT


def choose_authority_class(prompt: str, policy: dict[str, Any], autonomy_confidence: float) -> str:
    p = prompt.lower()
    autonomy = policy.get("autonomy") if isinstance(policy.get("autonomy"), dict) else {}
    destructive = [str(item).lower() for item in list(autonomy.get("destructive_keywords") or [])]
    if any(token in p for token in destructive):
        return "explicit_authority_required"
    if any(token in p for token in ["write", "edit", "patch", "modify", "fix", "change", "update", "implement"]):
        return "guarded_execute" if autonomy_confidence >= 0.9 else "safe_mutate"
    if any(token in p for token in ["inspect", "read", "show", "trace", "analyze", "explain"]):
        return "safe_read"
    return str(autonomy.get("default_class") or AUTHORITY_DEFAULT)


def load_openclaw_config() -> dict[str, Any]:
    payload = read_json(OPENCLAW_CONFIG_PATH, {})
    return payload if isinstance(payload, dict) else {}


def resolve_openclaw_invocation(raw_cmd: str = "openclaw.cmd") -> list[str]:
    cmd_text = coerce_text(raw_cmd) or "openclaw.cmd"
    resolved = shutil.which(cmd_text) or cmd_text
    resolved_path = pathlib.Path(resolved)
    if sys.platform.startswith("win") and resolved_path.suffix.lower() == ".cmd":
        mjs_candidate = resolved_path.parent / "node_modules" / "openclaw" / "openclaw.mjs"
        if mjs_candidate.exists():
            node_exec = shutil.which("node") or "node"
            return [node_exec, str(mjs_candidate)]
    return [str(resolved_path)]


def main_profile_defaults() -> tuple[str, str]:
    cfg = load_openclaw_config()
    agents = cfg.get("agents") if isinstance(cfg.get("agents"), dict) else {}
    defaults = agents.get("defaults") if isinstance(agents.get("defaults"), dict) else {}
    profile = "fastlane"
    agent_id = "main"
    return profile, agent_id


def fetch_open_commitments(conn: sqlite3.Connection, limit: int = 5) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT commitment_id, session_key, status, kind, title, detail, next_action, updated_at,
               parent_commitment_id, depends_on_json, importance, state_confidence,
               last_verified_at, owner_role, origin_kind
        FROM commitments
        WHERE status IN ('open', 'blocked', 'deferred', 'watch', 'question')
          AND instr(title, ?) = 0
          AND (
            (session_key NOT LIKE 'me-anna-soak-%' AND session_key NOT LIKE 'me-anna-regression-%')
            OR title IN (?, ?)
          )
        ORDER BY priority DESC, updated_at DESC
        LIMIT ?;
        """,
        (FAKE_IDLE_REVIEW_PROMPT_MARKER, ACTIVE_GATE_WRAPPER_TITLE, ACTIVE_GATE_PREREQUISITE_TITLE, max(1, int(limit))),
    ).fetchall()
    return [
        {
            "commitmentId": str(row["commitment_id"]),
            "status": str(row["status"]),
            "kind": str(row["kind"]),
            "title": str(row["title"]),
            "detail": str(row["detail"]),
            "nextAction": str(row["next_action"]),
            "parentCommitmentId": str(row["parent_commitment_id"]),
            "dependsOnCommitmentIds": read_json_text_to_object(row["depends_on_json"], []),
            "importance": float(row["importance"] or 0.0),
            "stateConfidence": float(row["state_confidence"] or 0.0),
            "lastVerifiedAt": str(row["last_verified_at"]),
            "ownerRole": str(row["owner_role"]),
            "originKind": str(row["origin_kind"]),
            "updatedAt": str(row["updated_at"]),
        }
        for row in rows
    ]


def fetch_recent_verified_turns(conn: sqlite3.Connection, limit: int = 6) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT p.turn_id, p.session_key, p.turn_mode, p.prompt_preview, p.next_action, p.updated_at, v.status, v.reason
        FROM turn_plans p
        JOIN turn_verifications v ON v.turn_id = p.turn_id
        WHERE v.status = 'verified'
        ORDER BY v.created_at DESC
        LIMIT ?;
        """,
        (max(1, int(limit)),),
    ).fetchall()
    return [
        {
            "turnId": str(row["turn_id"]),
            "sessionKey": str(row["session_key"]),
            "turnMode": str(row["turn_mode"]),
            "promptPreview": str(row["prompt_preview"]),
            "nextAction": str(row["next_action"]),
            "updatedAt": str(row["updated_at"]),
            "status": str(row["status"]),
            "reason": str(row["reason"]),
        }
        for row in rows
    ]


def read_last_user_activity(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / LAST_USER_ACTIVITY_REL, {})
    return payload if isinstance(payload, dict) else {}


def idle_minutes_since_last_user_activity(workspace: pathlib.Path) -> int:
    payload = read_last_user_activity(workspace)
    ts = parse_iso(payload.get("ts") or payload.get("updatedAt"))
    if ts is None:
        return 0
    return max(0, int((now_utc() - ts.astimezone(timezone.utc)).total_seconds() // 60))


def read_json_text_to_object(value: Any, default: dict[str, Any] | list[Any]) -> Any:
    try:
        parsed = json.loads(str(value or ""))
    except Exception:
        return default
    return parsed if isinstance(parsed, type(default)) else default


def is_synthetic_session_key(session_key: Any) -> bool:
    normalized = coerce_text(session_key)
    if not normalized:
        return False
    return any(normalized.startswith(prefix) for prefix in SYNTHETIC_SESSION_PREFIXES)


def is_prompt_derived_fake_commitment_title(title: Any) -> bool:
    normalized = coerce_text(title)
    if not normalized.startswith("["):
        return False
    if FAKE_IDLE_REVIEW_PROMPT_MARKER in normalized:
        return True
    return any(marker in normalized for marker in FAKE_DREAMER_PROMPT_MARKERS)


def has_synthetic_prompt_marker(text: Any) -> bool:
    normalized = coerce_text(text)
    if not normalized:
        return False
    if FAKE_IDLE_REVIEW_PROMPT_MARKER in normalized or FAKE_IDLE_REVIEW_PROMPT_FALLBACK in normalized:
        return True
    return any(marker in normalized for marker in FAKE_DREAMER_PROMPT_MARKERS)


def is_idle_review_prompt_preview(prompt_preview: Any) -> bool:
    normalized = coerce_text(prompt_preview)
    if not normalized:
        return False
    return (
        FAKE_IDLE_REVIEW_PROMPT_MARKER in normalized
        or FAKE_IDLE_REVIEW_PROMPT_FALLBACK in normalized
    )


def canonical_live_session_key(conn: sqlite3.Connection) -> str:
    for query in (
        "SELECT session_key FROM turn_plans ORDER BY updated_at DESC LIMIT 25;",
        "SELECT session_key FROM recovery_snapshots ORDER BY created_at DESC LIMIT 25;",
    ):
        rows = conn.execute(query).fetchall()
        for row in rows:
            session_key = coerce_text(row["session_key"])
            if session_key and not is_synthetic_session_key(session_key):
                return session_key
    return "agent:main:main"


def canonicalize_live_runtime_records(conn: sqlite3.Connection) -> str:
    live_session = canonical_live_session_key(conn)
    changed = False
    current_ts = now_iso()

    fake_markers = [FAKE_IDLE_REVIEW_PROMPT_MARKER, *list(FAKE_DREAMER_PROMPT_MARKERS)]
    for marker in fake_markers:
        fake_commitment_rows = conn.execute(
            """
            SELECT commitment_id
            FROM commitments
            WHERE status IN ('open', 'blocked', 'deferred', 'watch', 'question')
              AND instr(title, ?) > 0;
            """,
            (marker,),
        ).fetchall()
        if not fake_commitment_rows:
            continue
        conn.execute(
            """
            UPDATE commitments
            SET status = 'closed', closed_at = ?, updated_at = ?
            WHERE status IN ('open', 'blocked', 'deferred', 'watch', 'question')
              AND instr(title, ?) > 0;
            """,
            (current_ts, current_ts, marker),
        )
        changed = True

    canonical_titles = (ACTIVE_GATE_WRAPPER_TITLE, ACTIVE_GATE_PREREQUISITE_TITLE)
    for title in canonical_titles:
        cursor = conn.execute(
            """
            UPDATE commitments
            SET session_key = ?, updated_at = ?
            WHERE title = ?
              AND session_key != ?;
            """,
            (live_session, current_ts, title, live_session),
        )
        if cursor.rowcount:
            changed = True

    cursor = conn.execute(
        """
        UPDATE operator_messages
        SET status = 'suppressed'
        WHERE status = 'pending'
          AND title IN (?, ?);
        """,
        tuple(SYNTHETIC_URGENT_MESSAGE_TITLES),
    )
    if cursor.rowcount:
        changed = True

    cursor = conn.execute(
        """
        UPDATE idle_deliberation_queue
        SET state = 'hold', updated_at = ?
        WHERE title IN (?, ?)
          AND state = 'message_queued';
        """,
        (current_ts, *tuple(SYNTHETIC_URGENT_MESSAGE_TITLES)),
    )
    if cursor.rowcount:
        changed = True

    cursor = conn.execute(
        """
        UPDATE operator_messages
        SET status = 'suppressed'
        WHERE status = 'pending'
          AND session_key LIKE 'me-anna-soak-%'
          AND title != ?;
        """,
        (ACTIVE_GATE_MESSAGE_TITLE,),
    )
    if cursor.rowcount:
        changed = True

    cursor = conn.execute(
        """
        UPDATE idle_deliberation_queue
        SET state = 'hold', updated_at = ?
        WHERE state IN ('pending_main', 'pending_backvoice', 'message_queued')
          AND session_key LIKE 'me-anna-soak-%'
          AND title != ?;
        """,
        (current_ts, ACTIVE_GATE_MESSAGE_TITLE),
    )
    if cursor.rowcount:
        changed = True

    cursor = conn.execute(
        """
        UPDATE operator_messages
        SET session_key = ?
        WHERE title = ?
          AND session_key != ?;
        """,
        (live_session, ACTIVE_GATE_MESSAGE_TITLE, live_session),
    )
    if cursor.rowcount:
        changed = True

    cursor = conn.execute(
        """
        UPDATE idle_deliberation_queue
        SET session_key = ?, updated_at = ?
        WHERE title = ?
          AND session_key != ?;
        """,
        (live_session, current_ts, ACTIVE_GATE_MESSAGE_TITLE, live_session),
    )
    if cursor.rowcount:
        changed = True

    cursor = conn.execute(
        """
        UPDATE idle_main_reviews
        SET session_key = ?
        WHERE queue_id IN (
            SELECT queue_id
            FROM idle_deliberation_queue
            WHERE title = ?
        )
          AND session_key != ?;
        """,
        (live_session, ACTIVE_GATE_MESSAGE_TITLE, live_session),
    )
    if cursor.rowcount:
        changed = True

    if changed:
        conn.commit()
    return live_session


def latest_visible_turn_plan(
    conn: sqlite3.Connection,
    preferred_session_key: str = "",
) -> sqlite3.Row | None:
    session_key = coerce_text(preferred_session_key)
    if session_key and not is_synthetic_session_key(session_key):
        row = conn.execute(
            """
            SELECT turn_id, session_key, turn_mode, authority_class, verification_state, prompt_preview, next_action, updated_at
            FROM turn_plans
            WHERE session_key = ?
            ORDER BY updated_at DESC LIMIT 1;
            """,
            (session_key,),
        ).fetchone()
        if row and not is_idle_review_prompt_preview(row["prompt_preview"]):
            return row
    rows = conn.execute(
        """
        SELECT turn_id, session_key, turn_mode, authority_class, verification_state, prompt_preview, next_action, updated_at
        FROM turn_plans
        ORDER BY updated_at DESC
        LIMIT 50;
        """
    ).fetchall()
    if not rows:
        return None
    for row in rows:
        if (
            not is_synthetic_session_key(coerce_text(row["session_key"]))
            and not is_idle_review_prompt_preview(row["prompt_preview"])
        ):
            return row
    return rows[0]


def build_live_runtime_summary(latest_turn: sqlite3.Row | dict[str, Any] | None, commitments: list[dict[str, Any]]) -> str:
    latest = latest_turn if isinstance(latest_turn, dict) else dict(latest_turn or {})
    verification_state = coerce_text(latest.get("verification_state") or latest.get("verificationState")) or VERIFICATION_PENDING
    turn_mode = coerce_text(latest.get("turn_mode") or latest.get("turnMode")) or TURN_MODE_DEFAULT
    authority_class = coerce_text(latest.get("authority_class") or latest.get("authorityClass")) or AUTHORITY_DEFAULT
    next_action = coerce_text(latest.get("next_action") or latest.get("nextAction")) or "answer the user directly"
    return f"last turn {verification_state}; mode={turn_mode}; authority={authority_class}; open commitments={len(commitments)}; next={next_action}"


def load_body_state_json(conn: sqlite3.Connection, state_key: str, default: dict[str, Any]) -> dict[str, Any]:
    try:
        row = conn.execute("SELECT state_value_json FROM body_state WHERE state_key = ?;", (state_key,)).fetchone()
    except sqlite3.OperationalError:
        return default
    if not row:
        return default
    try:
        parsed = json.loads(str(row["state_value_json"] or "{}"))
    except Exception:
        return default
    return parsed if isinstance(parsed, dict) else default


def save_body_state_json(conn: sqlite3.Connection, state_key: str, value: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO body_state(state_key, state_value_json, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(state_key) DO UPDATE SET
          state_value_json = excluded.state_value_json,
          updated_at = excluded.updated_at;
        """,
        (state_key, json.dumps(value, ensure_ascii=True), now_iso()),
    )
    conn.commit()


def resolve_background_body_limit(
    budget_state: dict[str, Any],
    constitution_state: dict[str, Any],
) -> int:
    limits = budget_state.get("limits") if isinstance(budget_state.get("limits"), dict) else {}
    last_effective = constitution_state.get("lastEffective") if isinstance(constitution_state.get("lastEffective"), dict) else {}
    return max(
        1,
        int(
            last_effective.get("maxTicksPerHour")
            or limits.get("maxBackgroundExecutionsPerHour")
            or limits.get("maxExecutionsPerHour")
            or BODY_POOL_LIMITS["background"]
        ),
    )


def default_body_execution_pools(background_limit: int) -> dict[str, Any]:
    return {
        "background": {"used": 0, "limit": max(1, int(background_limit)), "lastConsumedAt": ""},
        "advisoryReadonly": {"used": 0, "limit": BODY_POOL_LIMITS["advisoryReadonly"], "lastConsumedAt": ""},
        "urgentGuardian": {"used": 0, "limit": BODY_POOL_LIMITS["urgentGuardian"], "lastConsumedAt": ""},
    }


def normalize_body_budget_state(
    raw: dict[str, Any],
    constitution_state: dict[str, Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    current = (now or now_utc()).astimezone(timezone.utc)
    hour_start = current.replace(minute=0, second=0, microsecond=0)
    background_limit = resolve_background_body_limit(raw if isinstance(raw, dict) else {}, constitution_state)
    out = dict(raw if isinstance(raw, dict) else {})
    parsed_hour_start = parse_iso(out.get("executionHourStart"))
    if parsed_hour_start is None or parsed_hour_start.astimezone(timezone.utc) < hour_start:
        out["executionHourStart"] = hour_start.isoformat().replace("+00:00", "Z")
        out["reusedFreshEvidence"] = []
        pools = default_body_execution_pools(background_limit)
    else:
        pools = out.get("executionPools") if isinstance(out.get("executionPools"), dict) else {}
        defaults = default_body_execution_pools(background_limit)
        if not pools:
            legacy_used = max(0, int(out.get("executionsThisHour") or 0))
            defaults["background"]["used"] = legacy_used
            defaults["background"]["lastConsumedAt"] = coerce_text(out.get("lastExecutionAt"))
            pools = defaults
        normalized_pools: dict[str, Any] = {}
        for key, default_pool in defaults.items():
            existing = pools.get(key) if isinstance(pools.get(key), dict) else {}
            normalized_pools[key] = {
                "used": max(0, int(existing.get("used") or 0)),
                "limit": max(1, int(existing.get("limit") or default_pool["limit"])),
                "lastConsumedAt": coerce_text(existing.get("lastConsumedAt")),
            }
        pools = normalized_pools
    out["executionPools"] = pools
    limits = out.get("limits") if isinstance(out.get("limits"), dict) else {}
    limits["maxBackgroundExecutionsPerHour"] = max(1, int(pools["background"]["limit"]))
    limits["maxAdvisoryReadonlyPerHour"] = max(1, int(pools["advisoryReadonly"]["limit"]))
    limits["maxUrgentGuardianPerHour"] = max(1, int(pools["urgentGuardian"]["limit"]))
    limits["maxExecutionsPerHour"] = sum(int(pool.get("limit") or 0) for pool in pools.values())
    out["limits"] = limits
    out["executionsThisHour"] = sum(int(pool.get("used") or 0) for pool in pools.values())
    out["reusedFreshEvidence"] = coerce_string_list(out.get("reusedFreshEvidence"), max_items=12)
    return out


def next_body_budget_reset_at(budget_state: dict[str, Any]) -> str:
    hour_start = parse_iso(budget_state.get("executionHourStart"))
    if hour_start is None:
        return ""
    return (hour_start.astimezone(timezone.utc) + timedelta(hours=1)).isoformat().replace("+00:00", "Z")


def save_normalized_body_budget_state(
    conn: sqlite3.Connection,
    constitution_state: dict[str, Any],
    budget_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized = normalize_body_budget_state(
        budget_state if isinstance(budget_state, dict) else load_body_state_json(conn, "body/budgets", {}),
        constitution_state,
    )
    save_body_state_json(conn, "body/budgets", normalized)
    return normalized


def latest_body_plan_completion(conn: sqlite3.Connection, plan_id: str) -> dict[str, Any] | None:
    try:
        row = conn.execute(
            """
            SELECT finished_at, status, verifier_status, summary
            FROM plan_runs
            WHERE plan_id = ?
              AND finished_at IS NOT NULL
              AND finished_at != ''
              AND status IN ('PASS', 'WARN', 'IDLE')
            ORDER BY finished_at DESC
            LIMIT 1;
            """,
            (plan_id,),
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    if not row:
        return None
    return {
        "finishedAt": coerce_text(row["finished_at"]),
        "status": coerce_text(row["status"]),
        "verifierStatus": coerce_text(row["verifier_status"]),
        "summary": coerce_text(row["summary"]),
    }


def maybe_reuse_body_freshness(
    conn: sqlite3.Connection,
    plan_id: str,
    constitution_state: dict[str, Any],
) -> dict[str, Any] | None:
    window_minutes = int(BODY_FRESHNESS_REUSE_WINDOWS_MINUTES.get(plan_id) or 0)
    if window_minutes <= 0:
        return None
    latest = latest_body_plan_completion(conn, plan_id)
    if not latest:
        return None
    finished_at = parse_iso(latest.get("finishedAt"))
    if finished_at is None:
        return None
    age = now_utc() - finished_at.astimezone(timezone.utc)
    if age > timedelta(minutes=window_minutes):
        return None
    budget_state = normalize_body_budget_state(load_body_state_json(conn, "body/budgets", {}), constitution_state)
    reused = coerce_string_list(budget_state.get("reusedFreshEvidence"), max_items=12)
    marker = f"{plan_id}@{latest['finishedAt']}"
    if marker not in reused:
        reused = [marker, *reused][:12]
    budget_state["reusedFreshEvidence"] = reused
    save_body_state_json(conn, "body/budgets", budget_state)
    return {
        "planId": plan_id,
        "finishedAt": latest["finishedAt"],
        "ageMinutes": max(0, int(age.total_seconds() // 60)),
        "summary": latest["summary"],
        "budgetState": budget_state,
    }


def reserve_body_probe_pool(
    conn: sqlite3.Connection,
    pool_key: str,
    constitution_state: dict[str, Any],
) -> tuple[bool, dict[str, Any], str]:
    budget_state = normalize_body_budget_state(load_body_state_json(conn, "body/budgets", {}), constitution_state)
    pools = budget_state.get("executionPools") if isinstance(budget_state.get("executionPools"), dict) else {}
    pool = pools.get(pool_key) if isinstance(pools.get(pool_key), dict) else {}
    next_reset_at = next_body_budget_reset_at(budget_state)
    used = max(0, int(pool.get("used") or 0))
    limit = max(1, int(pool.get("limit") or BODY_POOL_LIMITS.get(pool_key, 1)))
    if used >= limit:
        save_body_state_json(conn, "body/budgets", budget_state)
        return False, budget_state, next_reset_at
    pool["used"] = used + 1
    pool["limit"] = limit
    pool["lastConsumedAt"] = now_iso()
    pools[pool_key] = pool
    budget_state["executionPools"] = pools
    budget_state["executionsThisHour"] = sum(
        max(0, int((value or {}).get("used") or 0)) for value in pools.values() if isinstance(value, dict)
    )
    save_body_state_json(conn, "body/budgets", budget_state)
    return True, budget_state, next_reset_at


def build_body_budget_summary(conn: sqlite3.Connection) -> dict[str, Any]:
    budget_state = load_body_state_json(conn, "body/budgets", {})
    constitution_state = load_body_state_json(conn, "body/constitution_state", {})
    rate_limit_state = load_body_state_json(conn, "body/rate_limit", {})
    budget_state = normalize_body_budget_state(budget_state, constitution_state)
    limits = budget_state.get("limits") if isinstance(budget_state.get("limits"), dict) else {}
    pools = budget_state.get("executionPools") if isinstance(budget_state.get("executionPools"), dict) else {}
    max_ticks_per_hour = resolve_background_body_limit(budget_state, constitution_state)
    executions_this_hour = int(budget_state.get("executionsThisHour") or 0)
    next_reset_at = next_body_budget_reset_at(budget_state)
    next_retry_at = coerce_text(rate_limit_state.get("nextRetryAt")) or next_reset_at
    exhausted_pools = [
        key
        for key in ["background", "advisoryReadonly", "urgentGuardian"]
        if int(((pools.get(key) or {}) if isinstance(pools.get(key), dict) else {}).get("used") or 0)
        >= max(1, int(((pools.get(key) or {}) if isinstance(pools.get(key), dict) else {}).get("limit") or BODY_POOL_LIMITS.get(key, 1)))
    ]
    def pool_summary(key: str) -> dict[str, Any]:
        pool = pools.get(key) if isinstance(pools.get(key), dict) else {}
        limit = max(1, int(pool.get("limit") or limits.get(f"max{key[0].upper()}{key[1:]}PerHour") or BODY_POOL_LIMITS.get(key, 1)))
        used = max(0, int(pool.get("used") or 0))
        return {
            "used": used,
            "limit": limit,
            "exhausted": used >= limit,
            "nextResetAt": next_reset_at,
        }
    return {
        "executionsThisHour": executions_this_hour,
        "maxTicksPerHour": max_ticks_per_hour,
        "executionBudgetExceeded": bool(exhausted_pools),
        "nextRetryAt": next_retry_at,
        "nextResetAt": next_reset_at,
        "executionHourStart": coerce_text(budget_state.get("executionHourStart")),
        "rateLimitNextRetryAt": coerce_text(rate_limit_state.get("nextRetryAt")),
        "background": pool_summary("background"),
        "advisoryReadonly": pool_summary("advisoryReadonly"),
        "urgentGuardian": pool_summary("urgentGuardian"),
        "exhaustedPools": exhausted_pools,
        "reusedFreshEvidence": coerce_string_list(budget_state.get("reusedFreshEvidence"), max_items=12),
    }


def clamp01(value: Any) -> float:
    try:
        numeric = float(value)
    except Exception:
        numeric = 0.0
    return max(0.0, min(1.0, numeric))


def safe_ratio(numerator: float, denominator: float) -> float:
    if denominator <= 0:
        return 0.0
    return numerator / denominator


def uncertainty_class_for_evidence(evidence_status: Any) -> str:
    normalized = coerce_text(evidence_status).lower()
    if normalized == "direct_evidence":
        return "grounded"
    if normalized == "mixed":
        return "mixed"
    if normalized == "operator_assertion":
        return "operator_asserted"
    if normalized == "speculative":
        return "speculative"
    return "inferred"


def provenance_summary(source: Any, evidence_status: Any, label: Any = "") -> str:
    source_text = coerce_text(source).replace("_", " ") or "runtime"
    evidence_text = coerce_text(evidence_status).replace("_", " ") or "runtime inference"
    label_text = coerce_text(label)
    if label_text:
        return normalize_preview(f"{label_text} derived from {source_text} with {evidence_text} grounding.", 160)
    return normalize_preview(f"Derived from {source_text} with {evidence_text} grounding.", 160)


def dominant_evidence_status(evidence_mix: dict[str, Any]) -> str:
    if not isinstance(evidence_mix, dict) or not evidence_mix:
        return "runtime_inference"
    ranked = sorted(
        ((coerce_text(key).lower() or "runtime_inference", int(value or 0)) for key, value in evidence_mix.items()),
        key=lambda item: (-item[1], item[0]),
    )
    if len([item for item in ranked if item[1] > 0]) > 1:
        top_count = ranked[0][1]
        second_count = ranked[1][1] if len(ranked) > 1 else 0
        if second_count > 0 and top_count == second_count:
            return "mixed"
    return ranked[0][0]


def build_top_proposal_research_packet(proposal: dict[str, Any]) -> dict[str, Any]:
    proposal_class = coerce_text(proposal.get("proposalClass"))
    current_limitation = coerce_text(proposal.get("currentLimitation"))
    desired_awareness_gain = coerce_text(proposal.get("desiredAwarenessGain"))
    bounded_next_action = coerce_text(proposal.get("boundedNextAction"))
    approval_boundary = coerce_text(proposal.get("approvalBoundary"))
    stop_at = coerce_text(proposal.get("approvalStopAt"))
    next_review_trigger = coerce_text(proposal.get("nextReviewTrigger"))
    unblock_condition = coerce_text(proposal.get("unblockCondition"))
    evidence_highlights = coerce_string_list(proposal.get("evidenceHighlights"), max_items=4)

    if proposal_class == "hardware_compute_dependency_research":
        research_questions = [
            "Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?",
            "Which comparison evidence would distinguish a real throughput constraint from monitor or bookkeeping residue without changing the live runtime?",
            "Which option would improve grounded sensing cadence most while preserving continuity and reversibility during research?",
        ]
        comparison_axes = [
            "expected repair-cadence gain",
            "grounded-sensing improvement under load",
            "continuity and runtime-stability risk",
            "reversibility before any live change",
        ]
        decision_rule = (
            "Prefer the option that best reduces bounded-repair bottlenecks per unit risk while keeping the current runtime and hardware unchanged during research."
        )
    elif proposal_class == "memory_compression_upgrade":
        research_questions = [
            "Which bounded compression or retrieval options would recover the most relevant state inside the current context budget?",
            "Which option reduces continuity-memory lag without changing state authority or mutating live memory during research?",
            "Which evidence would show better memory usefulness without masking the current throughput bottleneck?",
        ]
        comparison_axes = [
            "relevance retention per unit compression",
            "continuity-memory lag reduction",
            "risk to current memory authority",
            "reversibility before live adoption",
        ]
        decision_rule = (
            "Prefer the option that improves relevant-state carry-forward most without changing the live memory pipeline during research."
        )
    elif proposal_class == "grounded_sensor_upgrade":
        research_questions = [
            "Which grounded blind spot is most persistent on the live floor right now?",
            "Which bounded sensor improvement would reduce that blind spot without activating a new live sensor class yet?",
            "What evidence would show the blind spot is real rather than transient read-floor noise?",
        ]
        comparison_axes = [
            "blind-spot persistence",
            "grounded-awareness gain",
            "activation risk",
            "reversibility before promotion",
        ]
        decision_rule = (
            "Prefer the bounded sensor improvement that closes the most persistent blind spot without widening live sensing authority during research."
        )
    elif proposal_class == "control_coordination_upgrade":
        research_questions = [
            "Which bounded summary-timing improvements would best fit the current operator dormancy pattern?",
            "What evidence separates useful delayed summaries from avoidable chatter under the current repair-first floor?",
            "Which option improves coordination without changing delivery authority or speaking rules during research?",
        ]
        comparison_axes = [
            "timing fit under dormancy",
            "nonessential-chatter reduction",
            "operator-alignment benefit",
            "authority-boundary safety",
        ]
        decision_rule = (
            "Prefer the timing change that improves operator-state coordination most while preserving the current delivery and speaking authority boundaries during research."
        )
    else:
        research_questions = [
            f"What is the smallest bounded research pass that clarifies {proposal_class or 'the active proposal'}?",
            "What evidence would show this proposal is the right next awareness gain without changing live runtime state?",
            "What comparison would separate the best bounded next step from nearby alternatives?",
        ]
        comparison_axes = [
            "awareness gain",
            "continuity risk",
            "reversibility",
        ]
        decision_rule = (
            "Prefer the bounded option that yields the clearest awareness gain while preserving continuity and avoiding live state changes during research."
        )

    return {
        "proposalClass": proposal_class,
        "currentLimitation": current_limitation,
        "desiredAwarenessGain": desired_awareness_gain,
        "researchQuestions": research_questions,
        "comparisonAxes": comparison_axes,
        "decisionRule": decision_rule,
        "evidenceHighlights": evidence_highlights,
        "boundedNextAction": bounded_next_action,
        "nextReviewTrigger": next_review_trigger,
        "approvalBoundary": approval_boundary,
        "stopAt": stop_at,
        "unblockCondition": unblock_condition,
    }


def build_active_focus_state(commitments: list[dict[str, Any]], operator_messages: dict[str, Any]) -> dict[str, Any]:
    wrapper = next((item for item in commitments if coerce_text(item.get("title")) == ACTIVE_GATE_WRAPPER_TITLE), {})
    prerequisite = next((item for item in commitments if coerce_text(item.get("title")) == ACTIVE_GATE_PREREQUISITE_TITLE), {})
    pending_messages = operator_messages.get("recent") if isinstance(operator_messages, dict) else []
    gate_message = next(
        (
            item
            for item in pending_messages
            if ACTIVE_GATE_ROOT_TEXT.lower() in f"{coerce_text(item.get('title'))} {coerce_text(item.get('message'))} {coerce_text(item.get('whyNow'))}".lower()
        ),
        {},
    )
    wrapper_state = "blocked_prerequisite" if wrapper and prerequisite else "ready_for_review" if wrapper else "inactive"
    readiness_state = (
        "blocked"
        if wrapper_state == "blocked_prerequisite"
        else "ready_for_review"
        if wrapper
        else "inactive"
    )
    readiness_reason = (
        f"blocked by prerequisite: {ACTIVE_GATE_PREREQUISITE_TITLE}"
        if wrapper_state == "blocked_prerequisite"
        else "wrapper present and reviewable"
        if wrapper
        else "no active wrapper"
    )
    return {
        "activeRoot": {
            "rootText": ACTIVE_GATE_ROOT_TEXT if wrapper or prerequisite else "",
            "rootKind": "situational_root" if wrapper or prerequisite else "",
            "concernClass": "reality_anchor" if wrapper or prerequisite else "",
            "sourceAuthority": "runtime_inference" if wrapper or prerequisite else "",
            "active": bool(wrapper or prerequisite),
        },
        "wrapperFocus": {
            "wrapperText": coerce_text(wrapper.get("title")),
            "rootText": ACTIVE_GATE_ROOT_TEXT if wrapper else "",
            "blocker": coerce_text(prerequisite.get("title")),
            "nextAction": coerce_text(prerequisite.get("nextAction")) or coerce_text(wrapper.get("nextAction")),
            "status": coerce_text(wrapper.get("status")),
            "concernClass": "operational_wrapper" if wrapper else "",
            "sourceAuthority": "runtime_inference" if wrapper else "",
            "evidenceStatus": "runtime_inference" if wrapper else "",
        },
        "rootSynthesisState": {
            "rootOnly": False if wrapper else True,
            "state": "wrapper_carried" if wrapper else "dormant",
            "why": readiness_reason if wrapper else "",
        },
        "wrapperResolutionStatus": {
            "state": wrapper_state,
            "blocker": coerce_text(prerequisite.get("title")),
            "nextAction": coerce_text(prerequisite.get("nextAction")) or coerce_text(wrapper.get("nextAction")),
        },
        "messageReadiness": {
            "state": readiness_state,
            "reason": readiness_reason,
            "messageId": coerce_text(gate_message.get("messageId")),
        },
        "readinessReason": readiness_reason,
    }


def classify_operator_activity(workspace: pathlib.Path) -> dict[str, Any]:
    idle_minutes = idle_minutes_since_last_user_activity(workspace)
    if idle_minutes >= 720:
        cadence = "dormant"
    elif idle_minutes >= 180:
        cadence = "quiet"
    elif idle_minutes >= 45:
        cadence = "cooling"
    else:
        cadence = "active"
    return {
        "idleMinutes": idle_minutes,
        "cadence": cadence,
        "signalStrength": clamp01(safe_ratio(idle_minutes, 720.0)),
    }


def signal_entry(
    sensor_class: str,
    source: str,
    label: str,
    summary: str,
    signal_strength: float,
    persistence: float,
    operator_relevance: float,
    root_relevance: float,
    wrapper_relevance: float,
    evidence_status: str,
    freshness_hint: str = "",
) -> dict[str, Any]:
    urgency = clamp01(signal_strength)
    compression_priority = clamp01(
        (urgency * 0.32)
        + (clamp01(persistence) * 0.18)
        + (clamp01(operator_relevance) * 0.14)
        + (clamp01(root_relevance) * 0.2)
        + (clamp01(wrapper_relevance) * 0.16)
    )
    return {
        "sensorClass": sensor_class,
        "source": source,
        "label": label,
        "summary": normalize_preview(summary, 180),
        "urgency": round(urgency, 4),
        "signalStrength": round(clamp01(signal_strength), 4),
        "persistence": round(clamp01(persistence), 4),
        "operatorRelevance": round(clamp01(operator_relevance), 4),
        "rootRelevance": round(clamp01(root_relevance), 4),
        "wrapperRelevance": round(clamp01(wrapper_relevance), 4),
        "compressionPriority": round(compression_priority, 4),
        "evidenceStatus": evidence_status,
        "freshnessHint": coerce_text(freshness_hint),
    }


def weighted_signal(signal: dict[str, Any], existing_labels: set[str], selected_classes: set[str] | None = None) -> dict[str, Any]:
    selected_classes = selected_classes or set()
    urgency = float(signal.get("urgency") or signal.get("signalStrength") or 0.0)
    persistence = float(signal.get("persistence") or 0.0)
    operator_relevance = float(signal.get("operatorRelevance") or 0.0)
    root_relevance = float(signal.get("rootRelevance") or 0.0)
    wrapper_relevance = float(signal.get("wrapperRelevance") or 0.0)
    base = float(signal.get("compressionPriority") or 0.0)
    blind_spot_boost = float(signal.get("blindSpotBoost") or 0.0)
    evidence_status = coerce_text(signal.get("evidenceStatus"))
    evidence_bonus = {
        "direct_evidence": 0.08,
        "mixed": 0.03,
        "runtime_inference": 0.0,
        "operator_assertion": 0.02,
        "speculative": -0.08,
    }.get(evidence_status, 0.0)
    redundancy_penalty = 0.14 if coerce_text(signal.get("label")) in existing_labels else 0.0
    redundancy_penalty += 0.06 if coerce_text(signal.get("sensorClass")) in selected_classes else 0.0
    freshness_hint = coerce_text(signal.get("freshnessHint")).lower()
    stale_penalty = 0.12 if freshness_hint == "stale" or "stale" in coerce_text(signal.get("label")).lower() else 0.0
    focus_alignment = clamp01(max(root_relevance, wrapper_relevance))
    usefulness = clamp01(
        (urgency * 0.22)
        + (persistence * 0.18)
        + (root_relevance * 0.16)
        + (wrapper_relevance * 0.16)
        + (operator_relevance * 0.1)
        + (base * 0.1)
        + (focus_alignment * 0.08)
        + evidence_bonus
        + blind_spot_boost
        - redundancy_penalty
        - stale_penalty
    )
    enriched = dict(signal)
    enriched["usefulnessScore"] = round(usefulness, 4)
    enriched["redundancyPenalty"] = round(redundancy_penalty, 4)
    enriched["staleSignalPenalty"] = round(stale_penalty, 4)
    enriched["evidenceBonus"] = round(evidence_bonus, 4)
    enriched["focusAlignment"] = round(focus_alignment, 4)
    enriched["blindSpotBoost"] = round(blind_spot_boost, 4)
    enriched["blindSpotPersistenceCount"] = int(signal.get("blindSpotPersistenceCount") or 0)
    return enriched


def build_awareness_runtime(
    workspace: pathlib.Path,
    conn: sqlite3.Connection,
    runtime: dict[str, Any],
    session_key: str,
    self_model: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    latest_turn: sqlite3.Row | None,
    body_budget: dict[str, Any],
    operator_messages: dict[str, Any],
    maintenance_context: str = "read",
) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    current_ts = now_iso()
    current_dt = parse_iso(current_ts) or now_utc()
    maintenance_context = coerce_text(maintenance_context).lower() or "read"
    previous_maintenance_state = runtime.get("maintenanceState") if isinstance(runtime.get("maintenanceState"), dict) else {}
    focus_state = build_active_focus_state(commitments, operator_messages)
    operator_activity = classify_operator_activity(workspace)
    previous_sensor_candidates = runtime.get("sensorClassCandidates") if isinstance(runtime.get("sensorClassCandidates"), list) else []
    previous_blind_spots = runtime.get("sensorium", {}).get("blindSpots") if isinstance(runtime.get("sensorium"), dict) else []
    previous_blind_spot_map = {
        coerce_text(item.get("sensorClass")): item
        for item in previous_blind_spots
        if isinstance(item, dict) and coerce_text(item.get("sensorClass"))
    }
    blocked_commitments = [item for item in commitments if coerce_text(item.get("status")).lower() == "blocked"]
    active_commitments = [
        item
        for item in commitments
        if coerce_text(item.get("status")).lower() in {"open", "blocked", "deferred", "watch", "question"}
    ]
    active_wrapper_commitment = next(
        (item for item in active_commitments if coerce_text(item.get("title")) == ACTIVE_GATE_WRAPPER_TITLE),
        None,
    )
    active_prerequisite_commitment = next(
        (item for item in active_commitments if coerce_text(item.get("title")) == ACTIVE_GATE_PREREQUISITE_TITLE),
        None,
    )
    wrapper_recurrence = 0
    if focus_state["wrapperFocus"].get("wrapperText"):
        wrapper_recurrence = 1 + len(blocked_commitments)
        if int(operator_messages.get("pendingCount") or 0) > 0:
            wrapper_recurrence += 1
    strain_horizon = "long_horizon_drift" if operator_activity["idleMinutes"] >= 180 and bool(body_budget.get("executionBudgetExceeded")) else "local_noise"
    contradictions_count = len(contradictions)
    memory_pressure = clamp01(1.0 - float(((runtime.get("coherence") or {}) if isinstance(runtime.get("coherence"), dict) else {}).get("memorySelectivityScore") or 0.5))
    commitment_verification_ages: list[float] = []
    for item in active_commitments:
        verified_dt = parse_iso(coerce_text(item.get("lastVerifiedAt")) or coerce_text(item.get("updatedAt")))
        if verified_dt:
            commitment_verification_ages.append(max(0.0, (current_dt - verified_dt.astimezone(timezone.utc)).total_seconds() / 60.0))
    max_commitment_verification_age = max(commitment_verification_ages) if commitment_verification_ages else 0.0
    active_blocker_ages: list[float] = []
    for item in (active_wrapper_commitment, active_prerequisite_commitment):
        if not isinstance(item, dict):
            continue
        blocker_dt = parse_iso(coerce_text(item.get("lastVerifiedAt")) or coerce_text(item.get("updatedAt")))
        if blocker_dt:
            active_blocker_ages.append(max(0.0, (current_dt - blocker_dt.astimezone(timezone.utc)).total_seconds() / 60.0))
    active_blocker_age_minutes = max(active_blocker_ages) if active_blocker_ages else 0.0
    signals: list[dict[str, Any]] = []
    if body_budget.get("executionBudgetExceeded"):
        signals.append(
            signal_entry(
                "runtime_state",
                "body_budget",
                "background_pool_saturation",
                "Background execution pool is saturated, so bounded repair should outrank nonessential chatter.",
                0.82,
                0.82,
                0.35,
                0.74,
                0.86,
                "direct_evidence",
            )
        )
    if wrapper_recurrence > 0:
        signals.append(
            signal_entry(
                "runtime_state",
                "wrapper_tracking",
                "blocked_wrapper_recurrence",
                f"The active gate_snapshot wrapper is still recurring around the same bounded blocker ({wrapper_recurrence} related live signals).",
                clamp01(0.45 + (wrapper_recurrence * 0.12)),
                clamp01(0.55 + (wrapper_recurrence * 0.08)),
                0.42,
                0.92,
                1.0,
                "runtime_inference",
            )
        )
    if operator_activity["idleMinutes"] > 0:
        signals.append(
            signal_entry(
                "operator_state",
                "last_user_activity",
                "operator_dormancy",
                f"Operator activity is currently {operator_activity['cadence']} ({operator_activity['idleMinutes']} minutes since last recorded interaction).",
                operator_activity["signalStrength"],
                clamp01(operator_activity["signalStrength"]),
                1.0,
                0.42,
                0.22,
                "direct_evidence",
            )
        )
    if contradictions_count > 0:
        signals.append(
            signal_entry(
                "contradiction_state",
                "contradictions",
                "open_contradictions",
                f"There are {contradictions_count} open contradiction threads constraining confidence and identity wording.",
                clamp01(0.35 + contradictions_count * 0.18),
                clamp01(0.4 + contradictions_count * 0.12),
                0.38,
                0.6,
                0.32,
                "direct_evidence",
            )
        )
    if memory_pressure > 0.2:
        signals.append(
            signal_entry(
                "memory_state",
                "coherence",
                "memory_pressure",
                "Memory selectivity pressure is rising, so cleanup and compression should outrank new growth.",
                memory_pressure,
                clamp01(memory_pressure + 0.1),
                0.26,
                0.44,
                0.28,
                "runtime_inference",
            )
        )
    if max_commitment_verification_age >= 720:
        age_hours = max(1, int(round(max_commitment_verification_age / 60.0)))
        signals.append(
            signal_entry(
                "memory_state",
                "commitment_history",
                "continuity_memory_lag",
                f"Active commitment memory is {age_hours} hours old, so continuity refresh should support the current blocker before new growth.",
                clamp01(0.34 + safe_ratio(max_commitment_verification_age, 4320.0) * 0.42),
                clamp01(0.4 + safe_ratio(max_commitment_verification_age, 4320.0) * 0.36),
                0.28,
                0.68,
                0.62,
                "runtime_inference",
            )
        )
    if active_blocker_age_minutes >= 360:
        blocker_hours = max(1, int(round(active_blocker_age_minutes / 60.0)))
        signals.append(
            signal_entry(
                "temporal_state",
                "active_blocker_age",
                "long_lived_blocker_window",
                f"The active blocker path has remained unresolved for about {blocker_hours} hours, so time-aware cleanup should support bounded repair.",
                clamp01(0.34 + safe_ratio(active_blocker_age_minutes, 4320.0) * 0.4),
                clamp01(0.42 + safe_ratio(active_blocker_age_minutes, 4320.0) * 0.34),
                0.26,
                0.72,
                0.86,
                "runtime_inference",
            )
        )
    if focus_state["activeRoot"].get("rootText"):
        signals.append(
            signal_entry(
                "internal_state",
                "focus_state",
                "bounded_repair_focus",
                f"Current root focus is the bounded technical question '{focus_state['activeRoot']['rootText']}'.",
                0.64,
                0.7,
                0.35,
                1.0,
                0.72,
                "runtime_inference",
            )
        )
    if operator_activity["idleMinutes"] >= 180:
        idle_hours = max(1, int(round(operator_activity["idleMinutes"] / 60.0)))
        signals.append(
            signal_entry(
                "temporal_state",
                "operator_idle_window",
                "unattended_duration",
                f"The runtime has been operating through about {idle_hours} unattended hours, so timing and summary selection should stay conservative.",
                clamp01(0.32 + safe_ratio(operator_activity["idleMinutes"], 2880.0) * 0.36),
                clamp01(0.4 + safe_ratio(operator_activity["idleMinutes"], 2880.0) * 0.28),
                0.54,
                0.34,
                0.18,
                "direct_evidence",
            )
        )
    if strain_horizon:
        signals.append(
            signal_entry(
                "temporal_state",
                "runtime_timing",
                "strain_horizon",
                f"Current strain horizon looks like {strain_horizon.replace('_', ' ')} rather than a short-lived local spike.",
                0.58 if strain_horizon == "long_horizon_drift" else 0.3,
                0.72 if strain_horizon == "long_horizon_drift" else 0.25,
                0.28,
                0.5,
                0.38,
                "runtime_inference",
            )
        )
    for item in signals:
        sensor_class = coerce_text(item.get("sensorClass"))
        previous_item = previous_blind_spot_map.get(sensor_class) or {}
        persistence_count = int(previous_item.get("persistenceCount") or 0)
        if persistence_count >= 2:
            item["blindSpotBoost"] = round(min(0.24, 0.04 + persistence_count * 0.04), 4)
            item["blindSpotPersistenceCount"] = persistence_count
        else:
            item["blindSpotBoost"] = 0.0
            item["blindSpotPersistenceCount"] = 0

    continuity_memory_pressure = clamp01(min(1.0, max_commitment_verification_age / 2880.0))

    preliminary = [weighted_signal(item, set(), set()) for item in signals]
    preliminary.sort(
        key=lambda item: (
            -float(item.get("usefulnessScore") or 0.0),
            -float(item.get("signalStrength") or 0.0),
            coerce_text(item.get("label")),
        )
    )

    selected: list[dict[str, Any]] = []
    deferred: list[dict[str, Any]] = []
    deprioritized: list[dict[str, Any]] = []
    selected_classes: dict[str, int] = {}
    selected_labels: set[str] = set()
    for raw_item in preliminary:
        item = weighted_signal(raw_item, selected_labels, set(selected_classes))
        sensor_class = coerce_text(item.get("sensorClass"))
        if len(selected) < 5 and selected_classes.get(sensor_class, 0) == 0:
            item["selectionReason"] = "class_diversity_priority"
            selected.append(item)
            selected_classes[sensor_class] = 1
        else:
            deferred.append(item)
        selected_labels.add(coerce_text(item.get("label")))
    for item in deferred:
        sensor_class = coerce_text(item.get("sensorClass"))
        if len(selected) < 5 and selected_classes.get(sensor_class, 0) < 2:
            item["selectionReason"] = "best_remaining_signal"
            selected.append(item)
            selected_classes[sensor_class] = selected_classes.get(sensor_class, 0) + 1
        else:
            deprioritized.append(item)

    critical_focus_candidates = [
        item
        for item in deprioritized
        if float(item.get("focusAlignment") or 0.0) >= 0.84
        and float(item.get("usefulnessScore") or 0.0) >= 0.68
    ]
    if critical_focus_candidates and selected:
        selected_sorted = sorted(selected, key=lambda item: (float(item.get("usefulnessScore") or 0.0), coerce_text(item.get("label"))))
        for critical in critical_focus_candidates:
            critical_label = coerce_text(critical.get("label"))
            if any(coerce_text(item.get("label")) == critical_label for item in selected):
                continue
            replacement = next(
                (
                    item
                    for item in selected_sorted
                    if float(critical.get("usefulnessScore") or 0.0) - float(item.get("usefulnessScore") or 0.0) >= 0.12
                ),
                None,
            )
            if not replacement:
                continue
            selected.remove(replacement)
            selected.append({**critical, "selectionReason": "critical_focus_override"})
            deprioritized = [
                item
                for item in deprioritized
                if coerce_text(item.get("label")) != critical_label
            ]
            deprioritized.append({**replacement, "selectionReason": "replaced_by_critical_focus"})
            selected_classes = {}
            for chosen in selected:
                chosen_class = coerce_text(chosen.get("sensorClass"))
                selected_classes[chosen_class] = selected_classes.get(chosen_class, 0) + 1
            selected_sorted = sorted(selected, key=lambda item: (float(item.get("usefulnessScore") or 0.0), coerce_text(item.get("label"))))

    maintenance_pressure_candidates = [
        item
        for item in deprioritized
        if coerce_text(item.get("label")) in {"blocked_wrapper_recurrence", "continuity_memory_lag", "memory_pressure"}
        and float(item.get("usefulnessScore") or 0.0) >= 0.4
    ]
    if maintenance_pressure_candidates and selected and (wrapper_recurrence >= 2 or continuity_memory_pressure >= 0.75 or memory_pressure >= 0.55):
        maintenance_pressure_candidates.sort(
            key=lambda item: (
                -float(item.get("focusAlignment") or 0.0),
                -float(item.get("usefulnessScore") or 0.0),
                coerce_text(item.get("label")),
            )
        )
        for critical in maintenance_pressure_candidates[:1]:
            critical_label = coerce_text(critical.get("label"))
            if any(coerce_text(item.get("label")) == critical_label for item in selected):
                continue
            replacement = next(
                (
                    item
                    for item in sorted(selected, key=lambda row: (float(row.get("usefulnessScore") or 0.0), coerce_text(row.get("label"))))
                    if coerce_text(item.get("label")) not in {"background_pool_saturation", "operator_dormancy", "bounded_repair_focus"}
                    and float(critical.get("usefulnessScore") or 0.0) - float(item.get("usefulnessScore") or 0.0) >= 0.02
                ),
                None,
            )
            if not replacement:
                continue
            selected.remove(replacement)
            selected.append({**critical, "selectionReason": "maintenance_pressure_override"})
            deprioritized = [
                item
                for item in deprioritized
                if coerce_text(item.get("label")) != critical_label
            ]
            deprioritized.append({**replacement, "selectionReason": "replaced_by_maintenance_pressure"})
            break

    persistent_blind_spot_candidates = [
        item
        for item in deprioritized
        if (
            int(item.get("blindSpotPersistenceCount") or 0) >= 2
            or (
                coerce_text(item.get("sensorClass")) == "memory_state"
                and continuity_memory_pressure >= 0.55
                and float(item.get("usefulnessScore") or 0.0) >= 0.44
            )
        )
        and float(item.get("usefulnessScore") or 0.0) >= 0.4
    ]
    if persistent_blind_spot_candidates and selected:
        persistent_blind_spot_candidates.sort(
            key=lambda item: (
                -(
                    1
                    if coerce_text(item.get("sensorClass")) == "temporal_state"
                    and coerce_text(item.get("label")) == "long_lived_blocker_window"
                    and active_blocker_age_minutes >= 360
                    else 0
                ),
                -int(item.get("blindSpotPersistenceCount") or 0),
                -float(item.get("blindSpotBoost") or 0.0),
                -float(item.get("usefulnessScore") or 0.0),
                coerce_text(item.get("label")),
            )
        )
        protected_labels = {"background_pool_saturation", "operator_dormancy", "bounded_repair_focus", "blocked_wrapper_recurrence"}
        for candidate in persistent_blind_spot_candidates[:1]:
            candidate_class = coerce_text(candidate.get("sensorClass"))
            candidate_label = coerce_text(candidate.get("label"))
            if any(coerce_text(item.get("sensorClass")) == candidate_class for item in selected):
                continue
            replacement = next(
                (
                    item
                    for item in sorted(selected, key=lambda row: (float(row.get("usefulnessScore") or 0.0), coerce_text(row.get("label"))))
                    if coerce_text(item.get("label")) not in protected_labels
                ),
                None,
            )
            if not replacement:
                continue
            selected.remove(replacement)
            selection_reason = "persistent_blind_spot_override"
            if candidate_class == "memory_state" and continuity_memory_pressure >= 0.55:
                selection_reason = "memory_state_blind_spot_override"
            selected.append({**candidate, "selectionReason": selection_reason})
            deprioritized = [
                item
                for item in deprioritized
                if coerce_text(item.get("label")) != candidate_label
            ]
            deprioritized.append({**replacement, "selectionReason": "replaced_by_blind_spot_override"})
            break

    weighted = sorted(
        [*selected, *deprioritized],
        key=lambda item: (
            -float(item.get("usefulnessScore") or 0.0),
            -float(item.get("signalStrength") or 0.0),
            coerce_text(item.get("label")),
        ),
    )

    class_pressure: dict[str, dict[str, Any]] = {}
    for item in weighted:
        sensor_class = coerce_text(item.get("sensorClass"))
        bucket = class_pressure.setdefault(sensor_class, {"strength": 0.0, "count": 0, "usefulness": 0.0, "selectedCount": 0})
        bucket["strength"] = max(bucket["strength"], float(item.get("signalStrength") or 0.0))
        bucket["count"] = int(bucket["count"]) + 1
        bucket["usefulness"] = max(bucket["usefulness"], float(item.get("usefulnessScore") or 0.0))
    for item in selected:
        sensor_class = coerce_text(item.get("sensorClass"))
        bucket = class_pressure.setdefault(sensor_class, {"strength": 0.0, "count": 0, "usefulness": 0.0, "selectedCount": 0})
        bucket["selectedCount"] = int(bucket.get("selectedCount") or 0) + 1

    blind_spots: list[dict[str, Any]] = []
    selected_class_names = {coerce_text(item.get("sensorClass")) for item in selected}
    for sensor_class in SENSOR_CLASSES:
        bucket = class_pressure.get(sensor_class) or {}
        strength = float(bucket.get("strength") or 0.0)
        usefulness = float(bucket.get("usefulness") or 0.0)
        selected_count = int(bucket.get("selectedCount") or 0)
        blind_spot_score = clamp01((strength * 0.55) + (usefulness * 0.45))
        if blind_spot_score >= 0.42 and selected_count == 0:
            previous_item = previous_blind_spot_map.get(sensor_class) or {}
            previous_persistence = int(previous_item.get("persistenceCount") or 0)
            persistence_count = previous_persistence + 1
            blind_spots.append(
                {
                    "sensorClass": sensor_class,
                    "reason": "underrepresented_relative_to_live_pressure",
                    "signalStrength": round(strength, 4),
                    "blindSpotScore": round(blind_spot_score, 4),
                    "persistenceCount": persistence_count,
                    "evidenceStatus": "runtime_inference",
                }
            )
    blind_spots.sort(key=lambda item: (-float(item.get("blindSpotScore") or 0.0), coerce_text(item.get("sensorClass"))))

    important_changes = [
        {
            "sensorClass": coerce_text(item.get("sensorClass")),
            "label": coerce_text(item.get("label")),
            "summary": coerce_text(item.get("summary")),
            "signalStrength": float(item.get("signalStrength") or 0.0),
            "evidenceStatus": coerce_text(item.get("evidenceStatus")) or "runtime_inference",
            "uncertaintyClass": uncertainty_class_for_evidence(item.get("evidenceStatus")),
            "provenanceSummary": provenance_summary(item.get("source"), item.get("evidenceStatus"), item.get("label")),
        }
        for item in selected
        if float(item.get("signalStrength") or 0.0) >= 0.7
    ]
    important_changes.extend(
        {
            "sensorClass": coerce_text(item.get("sensorClass")),
            "label": "blind_spot",
            "summary": (
                f"Persistent blind spot detected in {coerce_text(item.get('sensorClass')).replace('_', ' ')} sensing."
                if int(item.get("persistenceCount") or 0) >= 2
                else f"Blind spot detected in {coerce_text(item.get('sensorClass')).replace('_', ' ')} sensing."
            ),
            "signalStrength": float(item.get("signalStrength") or 0.0),
            "evidenceStatus": coerce_text(item.get("evidenceStatus")) or "runtime_inference",
            "uncertaintyClass": uncertainty_class_for_evidence(item.get("evidenceStatus")),
            "provenanceSummary": provenance_summary("sensorium", item.get("evidenceStatus"), coerce_text(item.get("sensorClass"))),
        }
        for item in blind_spots[:2]
    )

    evolution_findings: list[dict[str, Any]] = []
    capability_gaps: list[dict[str, Any]] = []
    evolution_proposals: list[dict[str, Any]] = []
    sensor_candidates: list[dict[str, Any]] = []
    unattended_duration_pressure = clamp01(safe_ratio(operator_activity["idleMinutes"], 2880.0))
    long_blocker_pressure = clamp01(safe_ratio(active_blocker_age_minutes, 4320.0))
    repair_bias = clamp01(
        (operator_activity["signalStrength"] * 0.28)
        + (0.3 if body_budget.get("executionBudgetExceeded") else 0.0)
        + clamp01(wrapper_recurrence * 0.22)
        + (0.24 if strain_horizon == "long_horizon_drift" else 0.0)
        + clamp01(memory_pressure * 0.18)
        + clamp01(continuity_memory_pressure * 0.12)
        + clamp01(unattended_duration_pressure * 0.08)
        + clamp01(long_blocker_pressure * 0.1)
        + clamp01(contradictions_count * 0.09)
    )
    if operator_activity["signalStrength"] >= 0.7 and body_budget.get("executionBudgetExceeded") and strain_horizon == "long_horizon_drift":
        repair_bias = max(repair_bias, 0.82)
        if continuity_memory_pressure >= 0.55 or long_blocker_pressure >= 0.5 or unattended_duration_pressure >= 0.6:
            repair_bias = max(repair_bias, 0.9)
    speculative_suppression = clamp01(
        max(
            0.0,
            memory_pressure * 0.95,
            contradictions_count * 0.2,
            0.62 if body_budget.get("executionBudgetExceeded") else 0.0,
            0.5 if operator_activity["signalStrength"] >= 0.7 and strain_horizon == "long_horizon_drift" else 0.0,
            0.58 if operator_activity["signalStrength"] >= 0.7 and body_budget.get("executionBudgetExceeded") and continuity_memory_pressure >= 0.45 else 0.0,
        )
    )
    wrapper_cleanup_priority = clamp01(
        (clamp01(wrapper_recurrence * 0.24))
        + (0.22 if operator_activity["signalStrength"] >= 0.55 else 0.0)
        + (0.24 if strain_horizon == "long_horizon_drift" else 0.0)
        + (0.1 if body_budget.get("executionBudgetExceeded") else 0.0)
        + clamp01(continuity_memory_pressure * 0.1)
        + clamp01(long_blocker_pressure * 0.14)
        + clamp01(unattended_duration_pressure * 0.08)
        + clamp01(contradictions_count * 0.08)
        + clamp01(memory_pressure * 0.08)
    )
    if continuity_memory_pressure >= 0.75 and wrapper_recurrence >= 2:
        wrapper_cleanup_priority = max(wrapper_cleanup_priority, 0.86)
    if (
        continuity_memory_pressure >= 0.75
        and wrapper_recurrence >= 2
        and long_blocker_pressure >= 0.5
        and operator_activity["signalStrength"] >= 0.7
    ):
        wrapper_cleanup_priority = max(wrapper_cleanup_priority, 0.9)
    if long_blocker_pressure >= 0.55 and operator_activity["signalStrength"] >= 0.7:
        wrapper_cleanup_priority = max(wrapper_cleanup_priority, 0.9)
    confidence_penalty = clamp01(
        (0.18 if contradictions_count > 0 else 0.0)
        + (0.2 if memory_pressure >= 0.45 else 0.0)
        + (0.12 if blind_spots else 0.0)
        + (0.08 if strain_horizon == "long_horizon_drift" else 0.0)
        + (0.06 if long_blocker_pressure >= 0.5 else 0.0)
        + (0.04 if unattended_duration_pressure >= 0.6 else 0.0)
    )
    delivery_delay_minutes = int(
        round(
            clamp01(
                repair_bias
                + (0.18 if operator_activity["signalStrength"] >= 0.7 else 0.0)
                + (0.1 if body_budget.get("executionBudgetExceeded") else 0.0)
                + clamp01(wrapper_recurrence * 0.08)
                + clamp01(continuity_memory_pressure * 0.08)
                + clamp01(unattended_duration_pressure * 0.1)
                + clamp01(long_blocker_pressure * 0.08)
            )
            * 120
        )
    )
    if continuity_memory_pressure >= 0.7 and (wrapper_recurrence >= 2 or long_blocker_pressure >= 0.5 or unattended_duration_pressure >= 0.6):
        commitment_focus_bias = "wrapper_cleanup_and_memory_compress"
    elif memory_pressure >= 0.5 and unattended_duration_pressure >= 0.6:
        commitment_focus_bias = "cleanup_and_compress"
    elif memory_pressure >= 0.55:
        commitment_focus_bias = "cleanup_and_compress"
    elif contradictions_count > 0 and repair_bias >= 0.5:
        commitment_focus_bias = "contradiction_review"
    elif repair_bias >= 0.58:
        commitment_focus_bias = "bounded_repair"
    else:
        commitment_focus_bias = "balanced"
    if body_budget.get("executionBudgetExceeded"):
        capability_gaps.append(
            {
                "finding": "runtime_throughput_constraint",
                "currentLimitation": "Background execution pool saturation is constraining bounded repair cadence.",
                "evidenceBasis": "direct_evidence",
                "uncertaintyClass": uncertainty_class_for_evidence("direct_evidence"),
                "provenanceSummary": provenance_summary("body_budget", "direct_evidence", "runtime_throughput_constraint"),
                "desiredAwarenessGain": "More reliable runtime-state sampling under load.",
                "proposalClass": "hardware_compute_dependency_research",
            }
        )
        evolution_proposals.append(
            {
                "proposalClass": "hardware_compute_dependency_research",
                "currentLimitation": "Runtime sampling and deliberation cadence are constrained by sustained background pressure.",
                "desiredAwarenessGain": "Lower strain and more frequent grounded sensing under load.",
                "evidenceBasis": "direct_evidence",
                "uncertaintyClass": uncertainty_class_for_evidence("direct_evidence"),
                "provenanceSummary": provenance_summary("body_budget", "direct_evidence", "hardware_compute_dependency_research"),
                "researchStatus": "proposal_ready",
                "boundedNextAction": "Research 2-3 bounded compute/runtime bottleneck options, compare tradeoffs, and stop before any runtime or hardware change.",
                "approvalRequired": True,
                "externalDependency": True,
                "proposalPriority": round(clamp01(0.78 + (repair_bias * 0.15)), 4),
                "proposalQuality": round(clamp01(0.72 + (repair_bias * 0.18)), 4),
                "priorityReason": "direct runtime throughput constraint under sustained repair pressure",
                "whyNow": "Background saturation is directly limiting grounded sensing and bounded repair cadence right now.",
                "evidenceHighlights": [
                    "background_pool_saturation is active under direct body-budget evidence",
                    "repair bias is already pinned to bounded repair under sustained strain",
                ],
                "approvalBoundary": "research_only_requires_explicit_approval_for_runtime_or_hardware_change",
                "approvalStopAt": "Stop after comparing bounded runtime/compute options; do not change runtime, hardware, or procurement state.",
                "proposalNarrative": "Research the throughput bottleneck and compare bounded compute/runtime options without changing live runtime behavior.",
                "tradeoffNarrative": "This goes first because throughput pressure is directly limiting bounded repair cadence for every other awareness improvement.",
                "operatorReviewWarranted": True,
            }
        )
    if memory_pressure >= 0.45:
        evolution_findings.append(
            {
                "finding": "memory_compression_pressure",
                "summary": "Memory pressure suggests the next useful evolution step is a better compression or retrieval layer.",
                "evidenceBasis": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("coherence", "runtime_inference", "memory_compression_pressure"),
                "severity": "medium",
            }
        )
        evolution_proposals.append(
            {
                "proposalClass": "memory_compression_upgrade",
                "currentLimitation": "Memory selectivity pressure is high enough to suppress clean growth.",
                "desiredAwarenessGain": "Better compression so the same context budget carries more relevant state.",
                "evidenceBasis": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("coherence", "runtime_inference", "memory_compression_upgrade"),
                "researchStatus": "proposal_ready",
                "boundedNextAction": "Compare 2-3 bounded memory-compression approaches, summarize tradeoffs, and stop before any live memory-state change.",
                "approvalRequired": True,
                "externalDependency": False,
                "proposalPriority": round(clamp01(0.62 + (memory_pressure * 0.25)), 4),
                "proposalQuality": round(clamp01(0.64 + (memory_pressure * 0.18)), 4),
                "priorityReason": "memory pressure is suppressing clean awareness growth",
                "whyNow": (
                    f"Memory pressure is suppressing clean awareness growth, and active commitment memory is now {max(1, int(round(max_commitment_verification_age / 60.0)))} hours old."
                    if max_commitment_verification_age >= 720
                    else "Memory pressure is already suppressing clean awareness growth within the current context budget."
                ),
                "evidenceHighlights": [
                    "memory selectivity pressure is inferred from the live coherence state",
                    (
                        f"active commitment memory is about {max(1, int(round(max_commitment_verification_age / 60.0)))} hours old"
                        if max_commitment_verification_age >= 60
                        else "active commitment memory is lagging behind the live blocker path"
                    ),
                ],
                "approvalBoundary": "research_only_requires_explicit_approval_for_live_memory_pipeline_change",
                "approvalStopAt": "Stop after comparing bounded compression/retrieval options; do not change the live memory pipeline or state authority.",
                "proposalNarrative": "Research bounded compression or retrieval improvements before any live memory-state change.",
                "tradeoffNarrative": "This matters now, but it stays behind throughput because cleaner memory handling will not help much if grounded sensing cadence remains bottlenecked first.",
                "operatorReviewWarranted": bool(memory_pressure >= 0.55),
            }
        )
    if blind_spots:
        max_blind_spot = max(blind_spots, key=lambda item: float(item.get("blindSpotScore") or 0.0))
        persistent_blind_spot = any(int(item.get("persistenceCount") or 0) >= 2 for item in blind_spots)
        evolution_findings.append(
            {
                "finding": "sensor_blind_spot",
                "summary": f"One or more grounded sensor classes are underrepresented relative to live pressure ({', '.join(item['sensorClass'] for item in blind_spots[:3])}).",
                "evidenceBasis": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("sensorium", "runtime_inference", "sensor_blind_spot"),
                "severity": "high" if persistent_blind_spot or len(blind_spots) >= 2 else "medium",
            }
        )
        for item in blind_spots[:3]:
            sensor_candidates.append(
                {
                    "sensorClass": coerce_text(item.get("sensorClass")),
                    "status": "proposed",
                    "currentLimitation": f"{coerce_text(item.get('sensorClass')).replace('_', ' ')} is underrepresented relative to live runtime pressure.",
                    "desiredAwarenessGain": "Stronger grounded sensing in that class before any activation.",
                    "evidenceBasis": coerce_text(item.get("evidenceStatus")) or "runtime_inference",
                    "uncertaintyClass": uncertainty_class_for_evidence(item.get("evidenceStatus")),
                    "provenanceSummary": provenance_summary("sensorium", item.get("evidenceStatus"), coerce_text(item.get("sensorClass"))),
                    "shadowUse": True,
                    "proposalPriority": round(clamp01(float(item.get("blindSpotScore") or 0.0) + min(0.18, int(item.get("persistenceCount") or 0) * 0.06)), 4),
                    "proposalQuality": round(clamp01(0.52 + float(item.get("blindSpotScore") or 0.0) * 0.18 + min(0.12, int(item.get("persistenceCount") or 0) * 0.04)), 4),
                    "whyNow": (
                        f"{coerce_text(item.get('sensorClass')).replace('_', ' ')} has remained underrepresented for {int(item.get('persistenceCount') or 0)} consecutive awareness passes."
                        if int(item.get("persistenceCount") or 0) >= 2
                        else f"{coerce_text(item.get('sensorClass')).replace('_', ' ')} is underrepresented relative to live pressure."
                    ),
                    "approvalBoundary": "proposal_only_until_explicit_sensor_class_promotion",
                    "proposalNarrative": "Keep the candidate in shadow analysis and gather stronger evidence before any activation.",
                    "persistenceCount": int(item.get("persistenceCount") or 0),
                }
            )
        evolution_proposals.append(
            {
                "proposalClass": "grounded_sensor_upgrade",
                "currentLimitation": f"Blind spots remain in grounded sensing ({', '.join(item['sensorClass'] for item in blind_spots[:2])}).",
                "desiredAwarenessGain": "Fill the most persistent grounded awareness blind spot before adding broader external sensing.",
                "evidenceBasis": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("sensorium", "runtime_inference", "grounded_sensor_upgrade"),
                "researchStatus": "proposal_ready",
                    "boundedNextAction": "Compare bounded grounded-sensor improvements for the highest blind-spot class and stop before activating any new live sensor class.",
                "approvalRequired": True,
                "externalDependency": False,
                "proposalPriority": round(clamp01(0.58 + float(max_blind_spot.get('blindSpotScore') or 0.0) * 0.25 + min(0.25, int(max_blind_spot.get('persistenceCount') or 0) * 0.02)), 4),
                "proposalQuality": round(clamp01(0.6 + float(max_blind_spot.get('blindSpotScore') or 0.0) * 0.2 + min(0.12, int(max_blind_spot.get('persistenceCount') or 0) * 0.04)), 4),
                "priorityReason": "blind spots are undercutting grounded awareness quality",
                "whyNow": (
                    f"Grounded sensor blind spots are undercutting awareness quality on the current live path, with {coerce_text(max_blind_spot.get('sensorClass'))} now persistent across {int(max_blind_spot.get('persistenceCount') or 0)} awareness passes."
                    if int(max_blind_spot.get("persistenceCount") or 0) >= 2
                    else "Grounded sensor blind spots are undercutting awareness quality on the current live path."
                ),
                "evidenceHighlights": [
                    f"{coerce_text(max_blind_spot.get('sensorClass'))} is the highest-scoring blind spot in the grounded sensorium",
                    f"blind-spot persistence count is {int(max_blind_spot.get('persistenceCount') or 0)}",
                ],
                "approvalBoundary": "research_only_requires_explicit_sensor_activation_approval",
                "approvalStopAt": "Stop after comparing bounded grounded-sensor improvements; do not activate a new live sensor class.",
                "proposalNarrative": "Compare grounded sensor improvements for the highest blind-spot classes and prioritize the most persistent blind spot without activating any new live sensor class.",
                "tradeoffNarrative": "Blind-spot work stays bounded and secondary while the current throughput bottleneck is still constraining repair cadence.",
                "operatorReviewWarranted": True,
                "persistentSensorClass": coerce_text(max_blind_spot.get("sensorClass")),
            }
        )
    if operator_activity["signalStrength"] >= 0.7:
        evolution_proposals.append(
            {
                "proposalClass": "control_coordination_upgrade",
                "currentLimitation": "Operator dormancy is high enough that the runtime may need better grounded awareness of when to summarize versus stay quiet.",
                "desiredAwarenessGain": "Better timing and awareness digest quality under low operator activity.",
                "evidenceBasis": "direct_evidence",
                "uncertaintyClass": uncertainty_class_for_evidence("direct_evidence"),
                "provenanceSummary": provenance_summary("last_user_activity", "direct_evidence", "control_coordination_upgrade"),
                "researchStatus": "proposal_ready",
                "boundedNextAction": "Research bounded operator-state summarization improvements, compare timing tradeoffs, and stop before any delivery-authority change.",
                "approvalRequired": True,
                "externalDependency": False,
                "proposalPriority": round(clamp01(0.55 + operator_activity["signalStrength"] * 0.2), 4),
                "proposalQuality": round(clamp01(0.58 + operator_activity["signalStrength"] * 0.16), 4),
                "priorityReason": "operator dormancy is strong enough to justify better summary timing",
                "whyNow": "High dormancy makes timing and summary selection a more important awareness problem right now.",
                "evidenceHighlights": [
                    f"operator dormancy is grounded by {max(1, int(operator_activity['idleMinutes']))} idle minutes",
                    "nonurgent delivery is already being deferred under the current repair-first floor",
                ],
                "approvalBoundary": "research_only_requires_explicit_approval_for_delivery_or_authority_change",
                "approvalStopAt": "Stop after researching bounded summary-timing improvements; do not change delivery authority or speaking rules.",
                "proposalNarrative": "Research better operator-state summary timing without changing delivery authority or speaking rules.",
                "tradeoffNarrative": "Timing matters, but summary coordination should wait behind the higher-order throughput and memory constraints.",
                "operatorReviewWarranted": False,
            }
        )
    throughput_active = bool(body_budget.get("executionBudgetExceeded"))
    memory_active = bool(memory_pressure >= 0.45)
    dominant_constraint = (
        "runtime_throughput_constraint"
        if throughput_active
        else "memory_compression_pressure"
        if memory_active
        else "operator_timing_constraint"
        if operator_activity["signalStrength"] >= 0.7
        else ""
    )
    bottleneck_signature_parts = []
    if dominant_constraint:
        bottleneck_signature_parts.append(dominant_constraint)
    if continuity_memory_pressure >= 0.75:
        bottleneck_signature_parts.append("continuity_memory_lag")
    if wrapper_recurrence >= 2:
        bottleneck_signature_parts.append("blocked_wrapper_recurrence")
    if active_blocker_age_minutes >= 360:
        bottleneck_signature_parts.append("long_lived_blocker_window")
    bottleneck_signature = "|".join(dedupe_strings(bottleneck_signature_parts, max_items=4)) or "bounded_repair_pressure"
    for proposal in evolution_proposals:
        proposal_class = coerce_text(proposal.get("proposalClass"))
        adjusted_priority = float(proposal.get("proposalPriority") or 0.0)
        adjusted_quality = float(proposal.get("proposalQuality") or 0.0)
        ordering_reason = coerce_text(proposal.get("priorityReason"))
        if dominant_constraint == "runtime_throughput_constraint":
            if proposal_class == "hardware_compute_dependency_research":
                adjusted_priority = clamp01(adjusted_priority + 0.05)
                adjusted_quality = clamp01(adjusted_quality + 0.03)
                ordering_reason = "top bottleneck is direct runtime throughput pressure under sustained repair load"
            elif proposal_class == "memory_compression_upgrade":
                adjusted_priority = clamp01(
                    adjusted_priority
                    - 0.01
                    + (0.05 if max_commitment_verification_age >= 1440 else 0.0)
                    + (0.05 if commitment_focus_bias == "wrapper_cleanup_and_memory_compress" and continuity_memory_pressure >= 0.75 else 0.0)
                )
                adjusted_quality = clamp01(
                    adjusted_quality
                    + (0.02 if commitment_focus_bias == "wrapper_cleanup_and_memory_compress" and continuity_memory_pressure >= 0.75 else 0.0)
                )
                ordering_reason = (
                    "throughput stays first, but continuity-memory lag is now the strongest secondary repair constraint"
                    if commitment_focus_bias == "wrapper_cleanup_and_memory_compress" and continuity_memory_pressure >= 0.75
                    else "memory pressure is real, but throughput remains the first limiter on cleaner growth"
                )
            elif proposal_class == "grounded_sensor_upgrade" and commitment_focus_bias == "wrapper_cleanup_and_memory_compress" and continuity_memory_pressure >= 0.75:
                adjusted_priority = clamp01(adjusted_priority - 0.05)
                adjusted_quality = clamp01(adjusted_quality - 0.01)
                ordering_reason = "grounded blind spots still matter, but continuity-memory repair should outrank new sensing work under the current blocker floor"
            elif proposal_class == "control_coordination_upgrade":
                adjusted_priority = clamp01(adjusted_priority - 0.06)
                adjusted_quality = clamp01(adjusted_quality - 0.02)
                ordering_reason = "coordination matters, but throughput and memory pressure are the higher-order constraints right now"
        elif dominant_constraint == "memory_compression_pressure":
            if proposal_class == "memory_compression_upgrade":
                adjusted_priority = clamp01(adjusted_priority + 0.05)
                adjusted_quality = clamp01(adjusted_quality + 0.03)
                ordering_reason = "memory pressure is the primary limiter on carrying cleaner state forward"
        elif dominant_constraint == "operator_timing_constraint" and proposal_class == "control_coordination_upgrade":
            adjusted_priority = clamp01(adjusted_priority + 0.04)
            ordering_reason = "operator dormancy is the strongest live awareness constraint after bounded repair requirements"
        proposal["proposalPriority"] = round(adjusted_priority, 4)
        proposal["proposalQuality"] = round(adjusted_quality, 4)
        proposal["priorityReason"] = ordering_reason
        proposal["bottleneckSignature"] = bottleneck_signature
    evolution_proposals.sort(key=lambda item: (-float(item.get("proposalPriority") or 0.0), coerce_text(item.get("proposalClass"))))
    evolution_proposals = evolution_proposals[:4]
    top_proposal_class = coerce_text((evolution_proposals[0] if evolution_proposals else {}).get("proposalClass"))
    for idx, proposal in enumerate(evolution_proposals):
        proposal_class = coerce_text(proposal.get("proposalClass"))
        proposal["selectionState"] = "primary" if idx == 0 else "secondary" if idx == 1 else "deferred"
        proposal["deprioritizedBy"] = top_proposal_class if idx > 0 and top_proposal_class and top_proposal_class != proposal_class else ""
        proposal["whyOthersWait"] = (
            ""
            if idx == 0
            else normalize_preview(
                f"{proposal_class} stays behind {top_proposal_class or 'the active bottleneck'} until the higher-order constraint is better understood.",
                200,
            )
        )
        proposal["orderingNarrative"] = (
            coerce_text(proposal.get("whyNow"))
            if idx == 0
            else normalize_preview(
                f"{coerce_text(proposal.get('whyNow'))} This remains behind {top_proposal_class or 'the active bottleneck'} until the higher-order constraint is better understood.",
                220,
            )
        )
        if not coerce_text(proposal.get("tradeoffNarrative")):
            proposal["tradeoffNarrative"] = proposal["orderingNarrative"]
        if not proposal.get("evidenceHighlights"):
            proposal["evidenceHighlights"] = [coerce_text(proposal.get("whyNow"))]
        if not coerce_text(proposal.get("approvalStopAt")):
            proposal["approvalStopAt"] = "Stop at bounded research and explicit approval; do not make a live runtime or authority change."
        proposal["nextReviewTrigger"] = (
            "throughput_pressure_reduced"
            if idx > 0 and top_proposal_class == "hardware_compute_dependency_research"
            else "memory_pressure_reduced"
            if idx > 0 and top_proposal_class == "memory_compression_upgrade"
            else "next_awareness_refresh"
        )
        if idx == 0:
            proposal["unblockCondition"] = (
                "Complete the bounded throughput/repair research pass or materially reduce background saturation before reprioritizing the next proposal."
                if proposal_class == "hardware_compute_dependency_research"
                else "Complete the current bounded research pass or materially reduce the active top bottleneck before reprioritizing the next proposal."
            )
        else:
            proposal["unblockCondition"] = (
                f"This can move up after {top_proposal_class or 'the active top proposal'} is clarified or the current bottleneck signature weakens."
            )
    capability_gaps = capability_gaps[:4]
    sensor_candidates.sort(key=lambda item: (-float(item.get("proposalPriority") or 0.0), coerce_text(item.get("sensorClass"))))
    sensor_candidates = sensor_candidates[:4]

    behavior_modifiers = {
        "preferBoundedRepair": bool(repair_bias >= 0.58),
        "suppressNonessentialChatter": bool(repair_bias >= 0.62),
        "deferNonUrgentDelivery": bool(delivery_delay_minutes >= 35),
        "raiseWrapperCleanupPriority": bool(wrapper_cleanup_priority >= 0.56),
        "reduceSpeculativePromotion": bool(speculative_suppression >= 0.45),
        "lowerSynthesisConfidence": bool(confidence_penalty >= 0.2),
        "strainHorizon": strain_horizon,
        "repairBias": round(repair_bias, 4),
        "nonUrgentDelayMinutes": delivery_delay_minutes,
        "speculativeSuppressionStrength": round(speculative_suppression, 4),
        "wrapperCleanupPriority": round(wrapper_cleanup_priority, 4),
        "confidencePenalty": round(confidence_penalty, 4),
        "continuityMemoryPressure": round(continuity_memory_pressure, 4),
        "commitmentFocusBias": commitment_focus_bias,
        "focusSelectionPolicy": (
            "bounded_repair_memory_first"
            if commitment_focus_bias == "wrapper_cleanup_and_memory_compress"
            else "bounded_repair_first"
            if repair_bias >= 0.62
            else "balanced_under_awareness_pressure"
        ),
        "whyNow": normalize_preview(
            "; ".join(
                [
                    "operator dormancy and runtime strain are biasing the system toward bounded repair"
                    if operator_activity["signalStrength"] >= 0.7 and body_budget.get("executionBudgetExceeded")
                    else "",
                    "blocked wrapper recurrence is elevating cleanup priority" if wrapper_recurrence >= 2 else "",
                    "continuity memory lag is reinforcing cleanup/compression over new growth" if continuity_memory_pressure >= 0.45 else "",
                    "stable blocked readiness is yielding to continuity refresh and wrapper cleanup under the same sustained bottleneck"
                    if (
                        coerce_text(focus_state["messageReadiness"].get("state")) == "blocked"
                        and coerce_text(focus_state["wrapperResolutionStatus"].get("state")) == "blocked_prerequisite"
                        and continuity_memory_pressure >= 0.75
                        and long_blocker_pressure >= 0.5
                    )
                    else "",
                    "memory and contradiction pressure are lowering confidence and suppressing speculative promotion"
                    if memory_pressure >= 0.45 or contradictions_count > 0
                    else "",
                ]
            ),
            220,
        ),
    }

    maintenance_findings: list[dict[str, Any]] = []
    maintenance_actions: list[dict[str, Any]] = []
    previous_wrapper_state = runtime.get("wrapperResolutionStatus") if isinstance(runtime.get("wrapperResolutionStatus"), dict) else {}
    previous_active_root = runtime.get("activeRoot") if isinstance(runtime.get("activeRoot"), dict) else {}
    previous_message_readiness = runtime.get("messageReadiness") if isinstance(runtime.get("messageReadiness"), dict) else {}
    previous_blind_spot_names = {coerce_text(item.get("sensorClass")) for item in previous_blind_spots if isinstance(item, dict)}
    current_blind_spot_names = {coerce_text(item.get("sensorClass")) for item in blind_spots}
    previous_candidate_names = {coerce_text(item.get("sensorClass")) for item in previous_sensor_candidates}
    current_candidate_names = {coerce_text(item.get("sensorClass")) for item in sensor_candidates}
    previous_run_at = parse_iso(previous_maintenance_state.get("lastRunAt"))
    previous_run_at_text = coerce_text(previous_maintenance_state.get("lastRunAt"))
    previous_run_source = coerce_text(previous_maintenance_state.get("lastRunSource"))
    previous_selected_auto_safe_classes = set(
        coerce_string_list(previous_maintenance_state.get("selectedAutoSafeClasses"), max_items=16)
    )
    maintenance_stale = previous_run_at is None or ((current_dt - previous_run_at.astimezone(timezone.utc)).total_seconds() >= 1800)
    maintenance_run_allowed = maintenance_context in {"turn_start", "explicit_maintenance"}
    maintenance_trigger_reasons = []
    if maintenance_stale:
        maintenance_trigger_reasons.append("stale_maintenance_window")
    if coerce_text(previous_wrapper_state.get("state")) != coerce_text(focus_state["wrapperResolutionStatus"].get("state")):
        maintenance_trigger_reasons.append("wrapper_state_changed")
    if coerce_text(previous_active_root.get("rootText")) != coerce_text(focus_state["activeRoot"].get("rootText")):
        maintenance_trigger_reasons.append("active_root_changed")
    if maintenance_run_allowed and previous_blind_spot_names != current_blind_spot_names:
        maintenance_trigger_reasons.append("blind_spot_set_changed")
    if maintenance_run_allowed and previous_candidate_names != current_candidate_names:
        maintenance_trigger_reasons.append("sensor_candidate_set_changed")
    if continuity_memory_pressure >= 0.75:
        maintenance_trigger_reasons.append("continuity_memory_lag_high")
    if wrapper_recurrence >= 2:
        maintenance_trigger_reasons.append("blocked_wrapper_recurrence_high")
    if long_blocker_pressure >= 0.5:
        maintenance_trigger_reasons.append("long_lived_blocker_window_high")
    maintenance_due = bool(maintenance_trigger_reasons)
    maintenance_run = maintenance_due and maintenance_run_allowed
    maintenance_apply_suffix = "" if maintenance_run else " Deferred until the next real turn."
    if blind_spots:
        maintenance_findings.append(
            {
                "class": "sensor_blind_spot",
                "severity": (
                    "high"
                    if any(int(item.get("persistenceCount") or 0) >= 2 for item in blind_spots)
                    or len(blind_spots) > 1
                    or max(float(item.get("blindSpotScore") or 0.0) for item in blind_spots) >= 0.6
                    else "medium"
                ),
                "target": ", ".join(item["sensorClass"] for item in blind_spots[:3]),
                "summary": "Grounded sensor coverage is missing one or more live-pressure classes.",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("sensorium", "runtime_inference", "sensor_blind_spot"),
            }
        )
    if wrapper_recurrence >= 2:
        maintenance_findings.append(
            {
                "class": "wrapper_churn",
                "severity": "high" if wrapper_cleanup_priority >= 0.7 else "medium",
                "target": ACTIVE_GATE_WRAPPER_TITLE,
                "summary": "The active technical wrapper is still recurring and should keep cleanup priority.",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("sensorium", "runtime_inference", "wrapper_churn"),
            }
        )
    if memory_pressure >= 0.5:
        maintenance_findings.append(
            {
                "class": "memory_pressure",
                "severity": "medium",
                "target": "memory_state",
                "summary": "Memory selectivity pressure is high enough that compression should outrank new awareness growth.",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("coherence", "runtime_inference", "memory_pressure"),
            }
        )
    if continuity_memory_pressure >= 0.75:
        maintenance_findings.append(
            {
                "class": "continuity_memory_lag",
                "severity": "high" if continuity_memory_pressure >= 0.9 else "medium",
                "target": focus_state["activeRoot"].get("rootText") or "continuity_state",
                "summary": "Continuity memory lag is high enough that refresh/compression should support the active blocker before new growth.",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("commitment_history", "runtime_inference", "continuity_memory_lag"),
            }
        )
    if maintenance_stale:
        maintenance_findings.append(
            {
                "class": "maintenance_stale",
                "severity": "medium",
                "target": "maintenance_loop",
                "summary": "Balanced auto-safe maintenance has reached its stale window and should refresh bounded housekeeping state.",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("maintenance_loop", "runtime_inference", "maintenance_stale"),
            }
        )
    maintenance_actions.append(
        {
                "class": "message_readiness_refresh",
                "target": focus_state["wrapperFocus"].get("wrapperText"),
                "applyMode": "auto_safe",
                "applied": maintenance_run,
                "applyReason": f"Recomputed readiness after grounded awareness refresh.{maintenance_apply_suffix}",
                "targetStateAfter": focus_state["messageReadiness"].get("state"),
            "evidenceStatus": "runtime_inference",
            "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
            "provenanceSummary": provenance_summary("maintenance_loop", "runtime_inference", "message_readiness_refresh"),
        }
    )
    maintenance_actions.append(
        {
            "class": "awareness_recompression",
            "target": focus_state["activeRoot"].get("rootText") or "grounded_core",
            "applyMode": "auto_safe",
            "applied": maintenance_run,
            "applyReason": f"Compressed selected sensor pressure into a bounded awareness summary and deprioritized history.{maintenance_apply_suffix}",
            "targetStateAfter": "awareness_summary_refreshed",
            "evidenceStatus": "runtime_inference",
            "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
            "provenanceSummary": provenance_summary("sensorium", "runtime_inference", "awareness_recompression"),
        }
    )
    if wrapper_cleanup_priority >= 0.56:
        maintenance_actions.append(
            {
                "class": "wrapper_cleanup_priority_refresh",
                "target": ACTIVE_GATE_WRAPPER_TITLE,
                "applyMode": "auto_safe",
                "applied": maintenance_run,
                "applyReason": f"Raised wrapper cleanup priority because recurrence and strain outweigh new ontology generation.{maintenance_apply_suffix}",
                "targetStateAfter": "cleanup_priority_elevated",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("sensorium", "runtime_inference", "wrapper_cleanup_priority_refresh"),
            }
        )
    if continuity_memory_pressure >= 0.75:
        maintenance_actions.append(
            {
                "class": "continuity_memory_refresh",
                "target": focus_state["activeRoot"].get("rootText") or "continuity_state",
                "applyMode": "auto_safe",
                "applied": maintenance_run,
                "applyReason": f"Refresh continuity context because long-lived commitment verification lag is reinforcing cleanup/compression over new growth.{maintenance_apply_suffix}",
                "targetStateAfter": "continuity_context_refreshed",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("commitment_history", "runtime_inference", "continuity_memory_refresh"),
            }
        )
    if wrapper_recurrence >= 2:
        maintenance_actions.append(
            {
                "class": "wrapper_residue_collapse",
                "target": ACTIVE_GATE_WRAPPER_TITLE,
                "applyMode": "auto_safe",
                "applied": maintenance_run,
                "applyReason": f"Collapse repeated blocked-wrapper residue into the canonical active wrapper path.{maintenance_apply_suffix}",
                "targetStateAfter": "canonical_wrapper_path_preserved",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("wrapper_tracking", "runtime_inference", "wrapper_residue_collapse"),
            }
        )
    for stale_candidate in sorted(previous_candidate_names - current_candidate_names):
        maintenance_actions.append(
            {
                "class": "sensor_candidate_downgrade",
                "target": stale_candidate,
                "applyMode": "auto_safe",
                "applied": maintenance_run,
                "applyReason": f"Candidate lost enough live evidence that it was downgraded out of the current bounded proposal set.{maintenance_apply_suffix}",
                "targetStateAfter": "downgraded",
                "evidenceStatus": "runtime_inference",
                "uncertaintyClass": uncertainty_class_for_evidence("runtime_inference"),
                "provenanceSummary": provenance_summary("sensorium", "runtime_inference", stale_candidate),
            }
        )
    for candidate in sensor_candidates:
        if candidate.get("shadowUse"):
            maintenance_actions.append(
                {
                    "class": "sensor_candidate_shadow",
                    "target": candidate.get("sensorClass"),
                    "applyMode": "proposal_only",
                    "applied": False,
                    "applyReason": "Candidate sensor class stays proposal-only until explicit promotion.",
                    "targetStateAfter": "proposed",
                    "evidenceStatus": coerce_text(candidate.get("evidenceBasis")) or "runtime_inference",
                    "uncertaintyClass": coerce_text(candidate.get("uncertaintyClass")) or uncertainty_class_for_evidence(candidate.get("evidenceBasis")),
                    "provenanceSummary": coerce_text(candidate.get("provenanceSummary")) or provenance_summary("sensorium", candidate.get("evidenceBasis"), candidate.get("sensorClass")),
                }
            )
    auto_safe_priority_map = {
        "message_readiness_refresh": 0.94,
        "continuity_memory_refresh": 0.9,
        "wrapper_cleanup_priority_refresh": 0.88,
        "wrapper_residue_collapse": 0.86,
        "awareness_recompression": 0.78,
        "sensor_candidate_downgrade": 0.64,
    }
    ranked_auto_safe: list[tuple[float, dict[str, Any]]] = []
    for item in maintenance_actions:
        apply_mode = coerce_text(item.get("applyMode")) or "proposal_only"
        if apply_mode != "auto_safe":
            item["selectionState"] = "proposal_only" if apply_mode == "proposal_only" else "deferred"
            item["priority"] = 0.0
            item["priorityReason"] = "requires explicit approval or is not eligible for auto-safe execution"
            continue
        action_class = coerce_text(item.get("class"))
        priority = auto_safe_priority_map.get(action_class, 0.5)
        priority_reason = "bounded housekeeping priority"
        if action_class == "message_readiness_refresh" and coerce_text(focus_state["messageReadiness"].get("state")) == "blocked":
            stable_blocked_readiness = (
                coerce_text(focus_state["wrapperResolutionStatus"].get("state")) == "blocked_prerequisite"
                and coerce_text(previous_wrapper_state.get("state")) == "blocked_prerequisite"
                and coerce_text(focus_state["messageReadiness"].get("reason")) == coerce_text(previous_message_readiness.get("reason"))
                and continuity_memory_pressure >= 0.75
                and long_blocker_pressure >= 0.5
            )
            if stable_blocked_readiness:
                priority = clamp01(0.72 + (0.04 if wrapper_recurrence >= 2 else 0.0))
                priority_reason = "blocked readiness is already stable under the same prerequisite, so continuity refresh and cleanup should outrank restating it"
            else:
                priority = max(priority, 0.96)
                priority_reason = "blocked message state should stay synchronized with wrapper readiness"
        elif action_class == "continuity_memory_refresh":
            priority = clamp01(priority + (continuity_memory_pressure * 0.18) + (long_blocker_pressure * 0.06))
            priority_reason = "continuity-memory lag and long blocker age are materially shaping repair-first behavior"
        elif action_class in {"wrapper_cleanup_priority_refresh", "wrapper_residue_collapse"}:
            priority = clamp01(priority + min(0.16, wrapper_recurrence * 0.05) + (unattended_duration_pressure * 0.06) + (long_blocker_pressure * 0.08))
            priority_reason = "blocked-wrapper recurrence and prolonged unattended blocker age are elevating cleanup priority"
        elif action_class == "awareness_recompression":
            priority = clamp01(
                priority
                + (0.08 if blind_spots else 0.0)
                + (0.08 if continuity_memory_pressure >= 0.75 else 0.0)
                + (0.08 if unattended_duration_pressure >= 0.6 else 0.0)
                + (0.06 if long_blocker_pressure >= 0.5 else 0.0)
            )
            priority_reason = "bounded awareness compression should stay aligned with continuity and temporal pressure, not just current blind spots"
        elif action_class == "sensor_candidate_downgrade":
            priority = clamp01(priority + (0.08 if previous_candidate_names - current_candidate_names else 0.0))
            priority_reason = "noisy sensor candidates should be downgraded before they pollute live proposal focus"
        item["priority"] = round(priority, 4)
        item["priorityReason"] = priority_reason
        ranked_auto_safe.append((priority, item))
    ranked_auto_safe.sort(key=lambda entry: (-entry[0], coerce_text(entry[1].get("class"))))
    selected_auto_safe = {id(item) for _, item in ranked_auto_safe[:4]}
    for item in maintenance_actions:
        apply_mode = coerce_text(item.get("applyMode")) or "proposal_only"
        if apply_mode != "auto_safe":
            continue
        action_class = coerce_text(item.get("class"))
        is_selected = id(item) in selected_auto_safe
        item["selectionState"] = "selected" if is_selected else "deferred"
        if maintenance_run and is_selected:
            item["applied"] = True
            item["appliedState"] = "applied_this_turn"
            item["lastAppliedAt"] = current_ts
            item["applyReason"] = normalize_preview(
                f"{coerce_text(item.get('applyReason')).rstrip()} Applied on this real maintenance turn via {maintenance_context}.",
                220,
            )
        elif (not maintenance_run) and is_selected and action_class in previous_selected_auto_safe_classes and previous_run_at_text:
            item["applied"] = True
            item["appliedState"] = "applied_last_real_turn"
            item["lastAppliedAt"] = previous_run_at_text
            item["applyReason"] = normalize_preview(
                f"Last applied on the most recent real turn at {previous_run_at_text} via {previous_run_source or 'turn'}. This read did not advance maintenance.",
                220,
            )
        else:
            item["applied"] = False
            item["appliedState"] = "selected_pending_real_turn" if is_selected else "deferred"
            item["lastAppliedAt"] = ""
        if maintenance_run and not is_selected:
            item["applyReason"] = f"{coerce_text(item.get('applyReason')).rstrip()} Queued behind higher-priority housekeeping on this turn."
    auto_applied_count = sum(1 for item in maintenance_actions if coerce_text(item.get("applyMode")) == "auto_safe" and bool(item.get("applied")))
    proposal_only_count = sum(1 for item in maintenance_actions if coerce_text(item.get("applyMode")) == "proposal_only")
    selected_auto_safe_classes = [
        coerce_text(item.get("class"))
        for item in maintenance_actions
        if coerce_text(item.get("applyMode")) == "auto_safe" and coerce_text(item.get("selectionState")) == "selected"
    ]
    deferred_auto_safe_classes = [
        coerce_text(item.get("class"))
        for item in maintenance_actions
        if coerce_text(item.get("applyMode")) == "auto_safe" and coerce_text(item.get("selectionState")) == "deferred"
    ]
    maintenance_bottleneck_signature = coerce_text((evolution_proposals[0] if evolution_proposals else {}).get("bottleneckSignature"))
    if not maintenance_bottleneck_signature:
        maintenance_bottleneck_parts: list[str] = []
        if continuity_memory_pressure >= 0.75:
            maintenance_bottleneck_parts.append("continuity_memory_lag")
        if wrapper_recurrence >= 2:
            maintenance_bottleneck_parts.append("blocked_wrapper_recurrence")
        if long_blocker_pressure >= 0.5:
            maintenance_bottleneck_parts.append("long_lived_blocker_window")
        if not maintenance_bottleneck_parts:
            maintenance_bottleneck_parts.append("bounded_housekeeping_priority")
        maintenance_bottleneck_signature = "|".join(maintenance_bottleneck_parts)
    deferred_detail_items: list[dict[str, Any]] = []
    for item in maintenance_actions:
        if coerce_text(item.get("applyMode")) != "auto_safe" or coerce_text(item.get("selectionState")) != "deferred":
            continue
        action_class = coerce_text(item.get("class"))
        if action_class == "message_readiness_refresh":
            why_deferred = "message readiness is still blocked by the same stable prerequisite, so continuity refresh and wrapper cleanup stay ahead of restating it"
            next_review_trigger = "wrapper_state_changed"
            unblock_condition = "This can move up once wrapper readiness or its blocked reason materially changes."
        elif action_class == "sensor_candidate_downgrade":
            why_deferred = "candidate drift matters, but it remains below the current throughput and continuity-repair housekeeping stack"
            next_review_trigger = "sensor_candidate_set_changed"
            unblock_condition = "This can move up on a real turn if the stale candidate set persists or candidate drift worsens again."
        else:
            why_deferred = "higher-priority continuity and wrapper-cleanup housekeeping is still selected first under the current repair floor"
            next_review_trigger = "next_real_turn"
            unblock_condition = "This can move up after the current maintenance bottleneck signature weakens."
        deferred_detail_items.append(
            {
                "class": action_class,
                "selectionState": "deferred",
                "priorityReason": coerce_text(item.get("priorityReason")),
                "whyDeferred": why_deferred,
                "bottleneckSignature": maintenance_bottleneck_signature,
                "nextReviewTrigger": next_review_trigger,
                "unblockCondition": unblock_condition,
            }
        )
    selected_narrative_parts: list[str] = []
    if "continuity_memory_refresh" in selected_auto_safe_classes:
        selected_narrative_parts.append("continuity-memory lag is keeping continuity refresh in the selected stack")
    if any(item in selected_auto_safe_classes for item in ("wrapper_cleanup_priority_refresh", "wrapper_residue_collapse")):
        selected_narrative_parts.append("blocked-wrapper recurrence is keeping wrapper cleanup in the selected stack")
    if "awareness_recompression" in selected_auto_safe_classes:
        selected_narrative_parts.append("awareness recompression stays selected so bounded repair remains aligned with the current floor")
    maintenance_selected_why_now = normalize_preview(
        "; ".join(selected_narrative_parts) or "bounded housekeeping is staying repair-first under the current continuity and wrapper-cleanup floor",
        220,
    )
    maintenance_unblock_condition = (
        "Deferred maintenance can move up once wrapper readiness changes, candidate drift persists on a real turn, or the current throughput/continuity repair signature weakens."
    )
    maintenance_state = {
        "mode": "balanced_auto_safe",
        "maintenanceDue": maintenance_due,
        "autoTriggered": maintenance_run,
        "triggerReasons": maintenance_trigger_reasons,
        "lastRunAt": current_ts if maintenance_run else coerce_text(previous_maintenance_state.get("lastRunAt")),
        "lastRunSource": maintenance_context if maintenance_run else coerce_text(previous_maintenance_state.get("lastRunSource")),
        "lastEvaluatedAt": current_ts,
        "evaluationSource": maintenance_context,
        "lastRunStale": bool(maintenance_stale),
        "autoAppliedCount": auto_applied_count if maintenance_run else int(previous_maintenance_state.get("autoAppliedCount") or 0),
        "proposalOnlyCount": proposal_only_count if maintenance_run else int(previous_maintenance_state.get("proposalOnlyCount") or 0),
        "selectedAutoSafeClasses": selected_auto_safe_classes,
        "deferredAutoSafeClasses": deferred_auto_safe_classes,
        "bottleneckSignature": maintenance_bottleneck_signature,
        "selectedWhyNow": maintenance_selected_why_now,
        "unblockCondition": maintenance_unblock_condition,
        "deferredAutoSafeDetails": deferred_detail_items,
    }

    evidence_mix: dict[str, int] = {}
    for item in selected:
        key = coerce_text(item.get("evidenceStatus")) or "runtime_inference"
        evidence_mix[key] = evidence_mix.get(key, 0) + 1
    uncertainty_warnings = []
    if evidence_mix.get("runtime_inference", 0) + evidence_mix.get("mixed", 0) >= max(1, len(selected) // 2):
        uncertainty_warnings.append("Most active awareness pressure is inferred rather than directly observed.")
    if contradictions_count > 0:
        uncertainty_warnings.append("Open contradictions require lower-confidence wording.")
    if blind_spots:
        uncertainty_warnings.append("Blind spots mean current awareness may still be missing one relevant pressure class.")
    uncertainty_profile = {
        "evidenceMix": evidence_mix,
        "confidenceWarnings": uncertainty_warnings,
        "lastUpdatedAt": now_iso(),
    }
    awareness_evidence_status = dominant_evidence_status(evidence_mix)
    awareness_uncertainty = uncertainty_class_for_evidence(awareness_evidence_status)
    awareness_provenance = provenance_summary(
        "sensorium",
        awareness_evidence_status,
        focus_state["activeRoot"].get("rootText") or focus_state["wrapperFocus"].get("wrapperText") or "awareness_summary",
    )
    proposal_evidence_mix: dict[str, int] = {}
    for item in evolution_proposals:
        key = coerce_text(item.get("evidenceBasis")) or "runtime_inference"
        proposal_evidence_mix[key] = proposal_evidence_mix.get(key, 0) + 1
    evolution_evidence_status = dominant_evidence_status(proposal_evidence_mix)
    evolution_uncertainty = uncertainty_class_for_evidence(evolution_evidence_status)
    evolution_provenance = provenance_summary(
        "evolution_pipeline",
        evolution_evidence_status,
        coerce_text((evolution_proposals[0] if evolution_proposals else {}).get("proposalClass")) or "evolution_digest",
    )

    eval_scorecard = {
        "rootStability": 1.0 if focus_state["activeRoot"].get("rootText") == ACTIVE_GATE_ROOT_TEXT else 0.4,
        "wrapperChurnRate": round(clamp01(wrapper_recurrence / 3.0), 4),
        "maintenanceUsefulness": round(clamp01(0.45 + len(maintenance_actions) * 0.12), 4),
        "uncertaintyHonesty": round(clamp01(0.85 - (0.1 if contradictions_count > 0 else 0.0)), 4),
        "operatorMessageQuality": 0.78 if focus_state["messageReadiness"].get("state") == "blocked" else 0.88,
        "awarenessStability": round(clamp01(0.55 + safe_ratio(len(selected), 5.0) * 0.25 + safe_ratio(len(SENSOR_CLASSES) - len(blind_spots), len(SENSOR_CLASSES)) * 0.2), 4),
        "sensorUsefulness": round(sum(float(item.get("usefulnessScore") or 0.0) for item in selected) / max(1, len(selected)), 4),
        "routingQuality": round(clamp01(safe_ratio(len(selected_class_names), max(1, len(selected))) * 0.4 + safe_ratio(len(selected), 5.0) * 0.35 + (0.25 if not blind_spots else 0.1)), 4),
        "evolutionProposalQuality": round(clamp01(0.3 + safe_ratio(len(evolution_proposals), 4.0) * 0.4 + (0.2 if all(bool(item.get("approvalRequired")) for item in evolution_proposals) else 0.0)), 4),
        "doctrineDriftRisk": 0.0,
    }

    maintenance_focus_labels = {"blocked_wrapper_recurrence", "continuity_memory_lag", "memory_pressure"}
    persistent_blind_spot_focus_labels = {
        coerce_text(item.get("label"))
        for item in selected
        if int(item.get("blindSpotPersistenceCount") or 0) >= 2
    }
    focus_driver_items = list(selected[:3])
    if not any(coerce_text(item.get("label")) in maintenance_focus_labels for item in focus_driver_items):
        maintenance_focus_item = next(
            (item for item in selected if coerce_text(item.get("label")) in maintenance_focus_labels),
            None,
        )
        if maintenance_focus_item:
            if len(focus_driver_items) >= 3:
                focus_driver_items[-1] = maintenance_focus_item
            else:
                focus_driver_items.append(maintenance_focus_item)
    if persistent_blind_spot_focus_labels and not any(coerce_text(item.get("label")) in persistent_blind_spot_focus_labels for item in focus_driver_items):
        persistent_focus_item = next(
            (item for item in selected if coerce_text(item.get("label")) in persistent_blind_spot_focus_labels),
            None,
        )
        if persistent_focus_item:
            if len(focus_driver_items) >= 4:
                focus_driver_items[-1] = persistent_focus_item
            else:
                focus_driver_items.append(persistent_focus_item)
    memory_state_focus_needed = any(
        coerce_text(item.get("sensorClass")) == "memory_state"
        and (
            int(item.get("blindSpotPersistenceCount") or 0) >= 1
            or float(item.get("blindSpotScore") or 0.0) >= 0.6
        )
        for item in blind_spots
    ) and (continuity_memory_pressure >= 0.55 or memory_pressure >= 0.45)
    if memory_state_focus_needed and not any(coerce_text(item.get("sensorClass")) == "memory_state" for item in focus_driver_items):
        preferred_memory_focus_label = (
            "continuity_memory_lag" if continuity_memory_pressure >= 0.55 else "memory_pressure"
        )
        memory_focus_candidates = [
            item for item in selected if coerce_text(item.get("sensorClass")) == "memory_state"
        ]
        memory_focus_candidates.sort(
            key=lambda item: (
                0 if coerce_text(item.get("label")) == preferred_memory_focus_label else 1,
                -float(item.get("focusAlignment") or 0.0),
                -float(item.get("usefulnessScore") or 0.0),
            )
        )
        memory_focus_item = memory_focus_candidates[0] if memory_focus_candidates else None
        if not memory_focus_item:
            memory_focus_candidates = [
                {
                    **item,
                    "selectionReason": "memory_state_focus_override",
                }
                for item in deprioritized
                if coerce_text(item.get("sensorClass")) == "memory_state"
                and coerce_text(item.get("label")) in {"continuity_memory_lag", "memory_pressure"}
            ]
            memory_focus_candidates.sort(
                key=lambda item: (
                    0 if coerce_text(item.get("label")) == preferred_memory_focus_label else 1,
                    -float(item.get("focusAlignment") or 0.0),
                    -float(item.get("usefulnessScore") or 0.0),
                )
            )
            memory_focus_item = memory_focus_candidates[0] if memory_focus_candidates else None
        if memory_focus_item:
            if len(focus_driver_items) >= 4:
                focus_driver_items[-1] = memory_focus_item
            else:
                focus_driver_items.append(memory_focus_item)
    strong_blind_spot_classes = {
        coerce_text(item.get("sensorClass"))
        for item in blind_spots
        if int(item.get("persistenceCount") or 0) >= 2 or float(item.get("blindSpotScore") or 0.0) >= 0.7
    }
    if strong_blind_spot_classes and not any(coerce_text(item.get("sensorClass")) in strong_blind_spot_classes for item in focus_driver_items):
        blind_spot_focus_item = None
        if "temporal_state" in strong_blind_spot_classes and active_blocker_age_minutes >= 360:
            blind_spot_focus_item = next(
                (
                    item
                    for item in selected
                    if coerce_text(item.get("sensorClass")) == "temporal_state"
                    and coerce_text(item.get("label")) == "long_lived_blocker_window"
                ),
                None,
            )
        if not blind_spot_focus_item:
            blind_spot_focus_item = next(
                (
                    item
                    for item in selected
                    if coerce_text(item.get("sensorClass")) in strong_blind_spot_classes
                ),
                None,
            )
        if not blind_spot_focus_item:
            blind_spot_focus_item = next(
                (
                    {**item, "selectionReason": "persistent_blind_spot_focus_override"}
                    for item in deprioritized
                    if (
                        coerce_text(item.get("sensorClass")) in strong_blind_spot_classes
                        and (
                            "temporal_state" not in strong_blind_spot_classes
                            or active_blocker_age_minutes < 360
                            or coerce_text(item.get("label")) == "long_lived_blocker_window"
                        )
                    )
                ),
                None,
            )
        if not blind_spot_focus_item and "temporal_state" in strong_blind_spot_classes and active_blocker_age_minutes >= 360:
            blind_spot_focus_item = next(
                (
                    {**item, "selectionReason": "persistent_blind_spot_focus_override"}
                    for item in deprioritized
                    if coerce_text(item.get("sensorClass")) in strong_blind_spot_classes
                ),
                None,
            )
        if blind_spot_focus_item:
            if len(focus_driver_items) >= 4:
                focus_driver_items[-1] = blind_spot_focus_item
            else:
                focus_driver_items.append(blind_spot_focus_item)

    repair_first_memory_focus_needed = (
        commitment_focus_bias == "wrapper_cleanup_and_memory_compress"
        and continuity_memory_pressure >= 0.75
        and not any(coerce_text(item.get("sensorClass")) == "memory_state" for item in focus_driver_items)
    )
    if repair_first_memory_focus_needed:
        preferred_memory_focus_label = (
            "continuity_memory_lag" if continuity_memory_pressure >= 0.75 else "memory_pressure"
        )
        repair_memory_focus_candidates = [
            item for item in selected if coerce_text(item.get("sensorClass")) == "memory_state"
        ]
        repair_memory_focus_candidates.sort(
            key=lambda item: (
                0 if coerce_text(item.get("label")) == preferred_memory_focus_label else 1,
                -float(item.get("focusAlignment") or 0.0),
                -float(item.get("usefulnessScore") or 0.0),
            )
        )
        repair_memory_focus_item = repair_memory_focus_candidates[0] if repair_memory_focus_candidates else None
        if not repair_memory_focus_item:
            repair_memory_focus_candidates = [
                {
                    **item,
                    "selectionReason": "repair_first_memory_focus_override",
                }
                for item in deprioritized
                if coerce_text(item.get("sensorClass")) == "memory_state"
                and coerce_text(item.get("label")) in {"continuity_memory_lag", "memory_pressure"}
            ]
            repair_memory_focus_candidates.sort(
                key=lambda item: (
                    0 if coerce_text(item.get("label")) == preferred_memory_focus_label else 1,
                    -float(item.get("focusAlignment") or 0.0),
                    -float(item.get("usefulnessScore") or 0.0),
                )
            )
            repair_memory_focus_item = repair_memory_focus_candidates[0] if repair_memory_focus_candidates else None
        if repair_memory_focus_item:
            replacement_index = next(
                (
                    idx
                    for idx, item in enumerate(focus_driver_items)
                    if coerce_text(item.get("label")) in {"operator_dormancy", "unattended_duration", "strain_horizon"}
                ),
                None,
            )
            if replacement_index is None and len(focus_driver_items) >= 4:
                replacement_index = next(
                    (
                        idx
                        for idx, item in enumerate(focus_driver_items)
                        if coerce_text(item.get("label")) not in maintenance_focus_labels
                        and coerce_text(item.get("sensorClass")) != "temporal_state"
                    ),
                    len(focus_driver_items) - 1,
                )
            if replacement_index is not None and len(focus_driver_items) >= 1:
                focus_driver_items[replacement_index] = repair_memory_focus_item
            else:
                focus_driver_items.append(repair_memory_focus_item)

    focus_driver_labels = [coerce_text(item.get("label")) for item in focus_driver_items[:4] if coerce_text(item.get("label"))]
    focus_driver_label_set = {label for label in focus_driver_labels if label}
    suppress_deprioritized_labels: set[str] = set()
    if "continuity_memory_lag" in focus_driver_label_set:
        suppress_deprioritized_labels.add("memory_pressure")
    elif "memory_pressure" in focus_driver_label_set:
        suppress_deprioritized_labels.add("continuity_memory_lag")
    surfaced_deprioritized = [
        item
        for item in deprioritized
        if coerce_text(item.get("label")) not in focus_driver_label_set
        and coerce_text(item.get("label")) not in suppress_deprioritized_labels
    ]
    deprioritized_labels = [coerce_text(item.get("label")) for item in surfaced_deprioritized[:2] if coerce_text(item.get("label"))]
    focus_narrative_parts: list[str] = []
    if focus_driver_labels:
        focus_narrative_parts.append(f"Focus is being driven by {', '.join(focus_driver_labels)}")
    if deprioritized_labels:
        focus_narrative_parts.append(f"while {', '.join(deprioritized_labels)} is deprioritized")
    focus_narrative = normalize_preview("; ".join(focus_narrative_parts), 220)

    surfaced_blind_spot_classes = {coerce_text(item.get("sensorClass")) for item in focus_driver_items}
    surfaced_blind_spots = [
        item for item in blind_spots if coerce_text(item.get("sensorClass")) not in surfaced_blind_spot_classes
    ]

    awareness_summary = {
        "topActiveSensorPressures": [
            f"{coerce_text(item.get('sensorClass'))}: {coerce_text(item.get('label'))} ({float(item.get('signalStrength') or 0.0):.2f})"
            for item in focus_driver_items[:4]
        ],
        "currentFocus": focus_state["activeRoot"].get("rootText") or focus_state["wrapperFocus"].get("wrapperText") or "bounded repair",
        "whyCurrentFocus": normalize_preview(
            "; ".join(
                [
                    f"{coerce_text(item.get('label'))}: {coerce_text(item.get('summary'))}"
                    for item in focus_driver_items
                ]
            ),
            260,
        ),
        "deprioritized": [coerce_text(item.get("label")) for item in surfaced_deprioritized[:4]],
        "focusDrivers": [
            {
                "label": coerce_text(item.get("label")),
                "sensorClass": coerce_text(item.get("sensorClass")),
                "summary": coerce_text(item.get("summary")),
                "usefulnessScore": float(item.get("usefulnessScore") or 0.0),
                "selectionReason": coerce_text(item.get("selectionReason")) or "selected_after_weighting",
                "focusAlignment": float(item.get("focusAlignment") or 0.0),
            }
            for item in focus_driver_items
        ],
        "deprioritizedReasons": [
            {
                "label": coerce_text(item.get("label")),
                "reason": (
                    "redundant_or_duplicate_signal"
                    if float(item.get("redundancyPenalty") or 0.0) > 0
                    else "stale_or_lower_signal"
                    if float(item.get("staleSignalPenalty") or 0.0) > 0
                    else "lower_priority_after_compression"
                ),
                "usefulnessScore": float(item.get("usefulnessScore") or 0.0),
            }
            for item in surfaced_deprioritized[:4]
        ],
        "focusNarrative": focus_narrative,
        "currentFocusRationale": normalize_preview(
            "; ".join(
                [
                    f"{coerce_text(item.get('label'))} is selected because {coerce_text(item.get('summary')).rstrip('.')}" for item in selected[:2]
                ]
                + [
                    f"{coerce_text(item.get('label'))} is surfaced because maintenance pressure is materially shaping the current repair-first posture."
                    for item in focus_driver_items
                    if coerce_text(item.get("label")) in maintenance_focus_labels and coerce_text(item.get("label")) not in {coerce_text(row.get('label')) for row in selected[:2]}
                ]
                + [
                    f"{coerce_text(item.get('label'))} is surfaced because a persistent blind spot in {coerce_text(item.get('sensorClass')).replace('_', ' ')} sensing is now constraining grounded awareness."
                    for item in focus_driver_items
                    if int(item.get("blindSpotPersistenceCount") or 0) >= 2
                    and coerce_text(item.get("label")) not in maintenance_focus_labels
                    and coerce_text(item.get("label")) not in {coerce_text(row.get('label')) for row in selected[:2]}
                ]
            ),
            240,
        ),
        "blindSpots": surfaced_blind_spots,
        "compressionQuality": round(
            clamp01(
                (safe_ratio(len(selected), 5.0) * 0.35)
                + (safe_ratio(len(selected_class_names), max(1, len(selected))) * 0.3)
                + (0.35 if not surfaced_blind_spots else 0.18)
            ),
            4,
        ),
        "selectedCount": len(selected),
        "deprioritizedCount": len(surfaced_deprioritized),
        "evidenceStatus": awareness_evidence_status,
        "uncertaintyClass": awareness_uncertainty,
        "provenanceSummary": awareness_provenance,
        "lastUpdatedAt": now_iso(),
    }

    deprioritized_proposal_details = [
        {
            "proposalClass": coerce_text(item.get("proposalClass")),
            "selectionState": coerce_text(item.get("selectionState")) or "deferred",
            "deprioritizedBy": coerce_text(item.get("deprioritizedBy")),
            "whyOthersWait": coerce_text(item.get("whyOthersWait")),
            "priorityReason": coerce_text(item.get("priorityReason")),
            "bottleneckSignature": coerce_text(item.get("bottleneckSignature")),
            "nextReviewTrigger": coerce_text(item.get("nextReviewTrigger")),
            "unblockCondition": coerce_text(item.get("unblockCondition")),
        }
        for item in evolution_proposals[1:4]
        if coerce_text(item.get("proposalClass"))
    ]

    top_evolution_proposal = evolution_proposals[0] if evolution_proposals else {}
    top_proposal_why_first = (
        coerce_text(top_evolution_proposal.get("tradeoffNarrative"))
        or coerce_text(top_evolution_proposal.get("priorityReason"))
        or coerce_text(top_evolution_proposal.get("orderingNarrative"))
        or coerce_text(top_evolution_proposal.get("whyNow"))
    )
    top_proposal_research_packet = build_top_proposal_research_packet(top_evolution_proposal) if top_evolution_proposal else {}

    digest_summary = {
        "summary": awareness_summary["whyCurrentFocus"],
        "focusNarrative": focus_narrative,
        "whyItMatters": dedupe_strings([coerce_text(item.get("summary")) for item in important_changes], max_items=4),
        "deprioritized": awareness_summary["deprioritized"],
        "reviewWarranted": bool(important_changes) or bool(any(bool(item.get("operatorReviewWarranted")) for item in evolution_proposals[:2])),
        "topProposalClass": coerce_text(top_evolution_proposal.get("proposalClass")),
        "topProposalWhyFirst": top_proposal_why_first,
        "topProposalEvidenceHighlights": coerce_string_list(top_evolution_proposal.get("evidenceHighlights"), max_items=4),
        "topProposalStopAt": coerce_text(top_evolution_proposal.get("approvalStopAt")),
        "topProposalBottleneckSignature": coerce_text(top_evolution_proposal.get("bottleneckSignature")),
        "topProposalUnblockCondition": coerce_text(top_evolution_proposal.get("unblockCondition")),
        "deprioritizedProposals": deprioritized_proposal_details,
        "topProposalNarrative": coerce_text(top_evolution_proposal.get("proposalNarrative")),
        "topProposalTradeoff": coerce_text(top_evolution_proposal.get("tradeoffNarrative")),
        "topProposalApprovalBoundary": coerce_text(top_evolution_proposal.get("approvalBoundary")),
        "topProposalResearchPacket": top_proposal_research_packet,
        "evidenceStatus": awareness_evidence_status,
        "uncertaintyClass": awareness_uncertainty,
        "provenanceSummary": awareness_provenance,
    }
    digest_readiness = {
        "ready": bool(important_changes) or operator_activity["idleMinutes"] >= 720,
        "reason": "important_awareness_change" if important_changes else "daily_idle_threshold" if operator_activity["idleMinutes"] >= 720 else "",
        "cadence": "daily",
        "lastEvaluatedAt": now_iso(),
    }
    evolution_digest = {
        "summary": normalize_preview(
            "; ".join(
                [coerce_text(item.get("summary")) for item in evolution_findings]
                + [coerce_text(item.get("currentLimitation")) for item in evolution_proposals[:2]]
            ),
            240,
        ),
        "proposalCount": len(evolution_proposals),
        "topProposalClass": coerce_text(top_evolution_proposal.get("proposalClass")),
        "topProposalQuality": float(top_evolution_proposal.get("proposalQuality") or 0.0),
        "topProposalReason": coerce_text(top_evolution_proposal.get("priorityReason")),
        "topProposalWhyFirst": top_proposal_why_first,
        "orderingNarrative": normalize_preview(
            "; ".join(
                [
                    coerce_text(top_evolution_proposal.get("orderingNarrative")),
                    (
                        f"Deprioritized for now: {', '.join(coerce_text(item.get('proposalClass')) for item in evolution_proposals[1:4] if coerce_text(item.get('proposalClass')))}."
                        if len(evolution_proposals) > 1
                        else ""
                    ),
                ]
            ),
            240,
        ),
        "deprioritizedProposalClasses": [
            coerce_text(item.get("proposalClass"))
            for item in evolution_proposals[1:4]
            if coerce_text(item.get("proposalClass"))
        ],
        "topProposalNarrative": coerce_text(top_evolution_proposal.get("proposalNarrative")),
        "topProposalTradeoff": coerce_text(top_evolution_proposal.get("tradeoffNarrative")),
        "topProposalEvidenceHighlights": coerce_string_list(top_evolution_proposal.get("evidenceHighlights"), max_items=4),
        "topProposalStopAt": coerce_text(top_evolution_proposal.get("approvalStopAt")),
        "topProposalBottleneckSignature": coerce_text(top_evolution_proposal.get("bottleneckSignature")),
        "topProposalUnblockCondition": coerce_text(top_evolution_proposal.get("unblockCondition")),
        "deprioritizedProposals": deprioritized_proposal_details,
        "approvalBoundary": coerce_text(top_evolution_proposal.get("approvalBoundary")) or "explicit_approval_required",
        "topProposalResearchPacket": top_proposal_research_packet,
        "evidenceStatus": evolution_evidence_status,
        "uncertaintyClass": evolution_uncertainty,
        "provenanceSummary": evolution_provenance,
    }

    runtime["sensorium"] = {
        "mode": "grounded_core",
        "classes": list(SENSOR_CLASSES),
        "lastUpdatedAt": now_iso(),
        "blindSpots": blind_spots,
    }
    runtime["sensorSignals"] = weighted
    runtime["sensorPressure"] = {
        "topActive": selected,
        "byClass": {
            key: {
                "signalStrength": round(float(value.get("strength") or 0.0), 4),
                "signalCount": int(value.get("count") or 0),
                "usefulness": round(float(value.get("usefulness") or 0.0), 4),
                "selectedCount": int(value.get("selectedCount") or 0),
            }
            for key, value in class_pressure.items()
        },
        "behaviorModifiers": behavior_modifiers,
        "lastUpdatedAt": now_iso(),
    }
    runtime["sensorRouting"] = {
        "selected": selected,
        "deprioritized": deprioritized,
        "lastUpdatedAt": now_iso(),
    }
    runtime["awarenessSummary"] = awareness_summary
    runtime["importantAwarenessChanges"] = important_changes
    runtime["digestReadiness"] = digest_readiness
    runtime["digestSummary"] = digest_summary
    runtime["evolutionFindings"] = evolution_findings
    runtime["evolutionProposals"] = evolution_proposals
    runtime["capabilityGapFindings"] = capability_gaps
    runtime["sensorClassCandidates"] = sensor_candidates
    runtime["evolutionDigest"] = evolution_digest
    runtime["maintenanceFindings"] = maintenance_findings
    runtime["maintenanceActions"] = maintenance_actions
    runtime["maintenanceState"] = maintenance_state
    runtime["uncertaintyProfile"] = uncertainty_profile
    runtime["evalScorecard"] = eval_scorecard
    runtime["activeRoot"] = focus_state["activeRoot"]
    runtime["wrapperFocus"] = focus_state["wrapperFocus"]
    runtime["rootSynthesisState"] = focus_state["rootSynthesisState"]
    runtime["wrapperResolutionStatus"] = focus_state["wrapperResolutionStatus"]
    runtime["messageReadiness"] = focus_state["messageReadiness"]
    runtime["readinessReason"] = focus_state["readinessReason"]
    runtime["bodySignals"] = {
        "poolPressure": body_budget.get("exhaustedPools") or [],
        "blockedWrapperRecurrence": wrapper_recurrence,
        "operatorActivityCadence": operator_activity["cadence"],
        "strainHorizon": strain_horizon,
        "blindSpotCount": len(blind_spots),
        "behaviorModifiers": behavior_modifiers,
    }
    return runtime


def load_latest_self_model(conn: sqlite3.Connection, runtime: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    current = runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {}
    row = conn.execute(
        """
        SELECT identity_summary, operator_summary, active_themes_json, priorities_json, posture_json, contradictions_json, created_at, source_type, source_ref
        FROM self_model_versions
        ORDER BY created_at DESC
        LIMIT 1;
        """
    ).fetchone()
    if not row:
        return current
    current["identitySummary"] = coerce_text(row["identity_summary"]) or coerce_text(current.get("identitySummary"))
    current["operatorRelationshipSummary"] = coerce_text(row["operator_summary"]) or coerce_text(current.get("operatorRelationshipSummary"))
    current["activeThemes"] = coerce_string_list(read_json_text_to_object(row["active_themes_json"], []), max_items=8)
    current["currentPriorities"] = coerce_string_list(read_json_text_to_object(row["priorities_json"], []), max_items=8)
    posture = read_json_text_to_object(row["posture_json"], {})
    current["emotionalPosture"] = coerce_string_list(posture.get("emotionalPosture"), max_items=6) if isinstance(posture, dict) else []
    current["unresolvedContradictions"] = coerce_string_list(read_json_text_to_object(row["contradictions_json"], []), max_items=8)
    current["lastUpdatedAt"] = coerce_text(row["created_at"])
    current["sourceType"] = coerce_text(row["source_type"])
    current["sourceRef"] = coerce_text(row["source_ref"])
    current["lastUpdateSource"] = f"{current['sourceType']}:{current['sourceRef']}".strip(":")
    current["deltaSummary"] = coerce_text(current.get("deltaSummary"))
    return current


def render_self_model_digest(self_model: dict[str, Any]) -> str:
    themes = coerce_string_list(self_model.get("activeThemes"), max_items=3)
    priorities = coerce_string_list(self_model.get("currentPriorities"), max_items=2)
    contradictions = coerce_string_list(self_model.get("unresolvedContradictions"), max_items=2)
    parts = [
        normalize_preview(self_model.get("identitySummary"), 140),
        normalize_preview(self_model.get("operatorRelationshipSummary"), 140),
    ]
    if themes:
        parts.append(f"themes={', '.join(themes)}")
    if priorities:
        parts.append(f"priorities={', '.join(priorities)}")
    if contradictions:
        parts.append(f"tensions={', '.join(contradictions)}")
    return "; ".join([part for part in parts if part])


def keyword_tokens(text: str, max_items: int = 8) -> list[str]:
    stopwords = {
        "the", "and", "for", "that", "with", "this", "from", "have", "will", "into", "after", "before", "about",
        "should", "could", "would", "what", "when", "where", "which", "their", "there", "them", "then", "than",
        "while", "through", "because", "only", "main", "backvoice", "body", "guardian", "dreamer", "runtime",
        "anna", "turn", "plan", "user", "operator", "need", "next", "just", "still", "more", "like", "feel",
    }
    counts: dict[str, int] = {}
    for token in re.findall(r"[a-z0-9_]{4,}", str(text or "").lower()):
        if token in stopwords:
            continue
        counts[token] = counts.get(token, 0) + 1
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [item[0] for item in ordered[:max_items]]


def derive_signal_counts(signal_counts: dict[str, Any], text: str) -> dict[str, int]:
    current = {str(key): int(value or 0) for key, value in signal_counts.items()}
    lowered = str(text or "").lower()
    signal_map = {
        "continuity_focus": ["continuity", "memory", "persistent", "recovery", "context drift", "amnesia"],
        "repair_pressure": ["contradiction", "conflict", "repair", "resolve", "blocked", "failed"],
        "curiosity_drive": ["question", "curiosity", "wonder", "unknown", "what if"],
        "relationship_attention": ["user", "operator", "relationship", "preference", "trust"],
        "execution_pressure": ["implement", "patch", "fix", "runtime policy", "gateway", "scheduler"],
    }
    for signal, tokens in signal_map.items():
        if any(token in lowered for token in tokens):
            current[signal] = current.get(signal, 0) + 1
    return current


def derive_posture_from_signals(signal_counts: dict[str, int]) -> list[str]:
    posture_labels = {
        "continuity_focus": "continuity-attentive",
        "repair_pressure": "repair-oriented",
        "curiosity_drive": "curiosity-active",
        "relationship_attention": "operator-attentive",
        "execution_pressure": "execution-loaded",
    }
    return [
        posture_labels[key]
        for key, count in sorted(signal_counts.items(), key=lambda item: (-item[1], item[0]))
        if key in posture_labels and int(count) >= 2
    ][:4]


def record_self_model_version(
    conn: sqlite3.Connection,
    session_key: str,
    source_type: str,
    source_ref: str,
    verified: bool,
    self_model: dict[str, Any],
) -> None:
    conn.execute(
        """
        INSERT INTO self_model_versions(version_id, session_key, source_type, source_ref, verified, identity_summary, operator_summary, active_themes_json, priorities_json, posture_json, contradictions_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            str(uuid.uuid4()),
            session_key,
            source_type,
            source_ref,
            1 if verified else 0,
            coerce_text(self_model.get("identitySummary")),
            coerce_text(self_model.get("operatorRelationshipSummary")),
            json.dumps(coerce_string_list(self_model.get("activeThemes"), max_items=8), ensure_ascii=True),
            json.dumps(coerce_string_list(self_model.get("currentPriorities"), max_items=8), ensure_ascii=True),
            json.dumps({"emotionalPosture": coerce_string_list(self_model.get("emotionalPosture"), max_items=6)}, ensure_ascii=True),
            json.dumps(coerce_string_list(self_model.get("unresolvedContradictions"), max_items=8), ensure_ascii=True),
            now_iso(),
        ),
    )
    conn.commit()


def stamp_self_model_metadata(self_model: dict[str, Any], source_type: str, source_ref: str, delta_summary: str = "") -> dict[str, Any]:
    self_model["lastUpdatedAt"] = now_iso()
    self_model["sourceType"] = source_type
    self_model["sourceRef"] = source_ref
    self_model["lastUpdateSource"] = f"{source_type}:{source_ref}".strip(":")
    self_model["deltaSummary"] = normalize_preview(delta_summary, 220)
    return self_model


def build_self_model_from_state(
    runtime: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recent_turns: list[dict[str, Any]],
) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    current = dict(runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {})
    if not coerce_text(current.get("identitySummary")):
        current["identitySummary"] = "ME-ANNA is an operator-facing runtime with main as the only execution authority."
    if not coerce_text(current.get("operatorRelationshipSummary")):
        current["operatorRelationshipSummary"] = "ME-ANNA maintains continuity for the operator through controller-owned state, commitments, and verified recovery."
    text_blob = " ".join(
        [
            " ".join([coerce_text(item.get("title")) for item in commitments]),
            " ".join([coerce_text(item.get("summary")) for item in contradictions]),
            " ".join([coerce_text(item.get("promptPreview")) for item in recent_turns]),
        ]
    )
    signal_counts = derive_signal_counts(current.get("signalCounts") if isinstance(current.get("signalCounts"), dict) else {}, text_blob)
    current["signalCounts"] = signal_counts
    current["activeThemes"] = dedupe_strings(
        [*keyword_tokens(text_blob, max_items=6), *coerce_string_list(current.get("activeThemes"), max_items=6)],
        max_items=6,
    )
    current["currentPriorities"] = dedupe_strings(
        [
            *[coerce_text(item.get("title")) for item in commitments[:4]],
            *[coerce_text(item.get("nextAction")) for item in commitments[:2]],
        ],
        max_items=5,
    )
    current["emotionalPosture"] = derive_posture_from_signals(signal_counts)
    current["unresolvedContradictions"] = dedupe_strings(
        [coerce_text(item.get("summary")) for item in contradictions[:4]],
        max_items=4,
    )
    return current


def fetch_open_contradictions(conn: sqlite3.Connection, limit: int = 8) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT contradiction_id, session_key, kind, status, summary, detail, related_refs_json, evidence_json, resolution, resolution_note, created_at, updated_at, resolved_at
        FROM contradictions
        WHERE status IN ('open', 'needs_review')
        ORDER BY updated_at DESC, created_at DESC
        LIMIT ?;
        """,
        (max(1, int(limit)),),
    ).fetchall()
    return [
        {
            "contradictionId": str(row["contradiction_id"]),
            "sessionKey": str(row["session_key"]),
            "kind": str(row["kind"]),
            "status": str(row["status"]),
            "summary": str(row["summary"]),
            "detail": str(row["detail"]),
            "relatedRefs": read_json_text_to_object(row["related_refs_json"], []),
            "evidencePaths": read_json_text_to_object(row["evidence_json"], []),
            "resolution": str(row["resolution"]),
            "resolutionNote": str(row["resolution_note"]),
            "createdAt": str(row["created_at"]),
            "updatedAt": str(row["updated_at"]),
            "resolvedAt": str(row["resolved_at"]),
        }
        for row in rows
    ]


def mark_conflict_artifact_superseded(
    workspace: pathlib.Path,
    conflict_rel: str,
    canonical_ref: str,
    note: str,
) -> None:
    if not conflict_rel:
        return
    conflict_abs = workspace / pathlib.Path(conflict_rel)
    if not conflict_abs.exists():
        return
    text = conflict_abs.read_text(encoding="utf-8", errors="replace")
    updated = text
    if "status: active" in updated:
        updated = updated.replace("status: active", "status: superseded", 1)
    if "supersedes:" not in updated and updated.startswith("---\n"):
        marker = "---\n"
        insert_at = updated.find(marker, len(marker))
        if insert_at != -1:
            updated = (
                updated[:insert_at]
                + f"superseded_by: {canonical_ref}\nresolution_note: {note or 'conflict superseded by canonical durable memory'}\n"
                + updated[insert_at:]
            )
    if updated != text:
        conflict_abs.write_text(updated, encoding="utf-8")


def resolve_memory_conflict_records(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    contradiction: dict[str, Any],
    note: str,
) -> None:
    detail = coerce_text(contradiction.get("detail"))
    related_refs = coerce_string_list(contradiction.get("relatedRefs"), max_items=12)
    rows = conn.execute(
        """
        SELECT conflict_id, existing_ref, quarantined_path
        FROM memory_conflicts
        WHERE detail = ?
          AND resolution NOT IN ('superseded', 'resolved')
        ORDER BY created_at DESC;
        """,
        (detail,),
    ).fetchall()
    canonical_ref = next((item for item in related_refs if item and "/memory/" in item), "")
    for row in rows:
        conn.execute(
            "UPDATE memory_conflicts SET resolution = 'superseded' WHERE conflict_id = ?;",
            (str(row["conflict_id"]),),
        )
        quarantined_path = coerce_text(row["quarantined_path"])
        if quarantined_path:
            mark_conflict_artifact_superseded(workspace, quarantined_path, canonical_ref or coerce_text(row["existing_ref"]), note)
    conn.commit()


def ensure_contradiction(
    conn: sqlite3.Connection,
    session_key: str,
    kind: str,
    summary: str,
    detail: str,
    related_refs: list[str],
    evidence_paths: list[str],
) -> str:
    existing = conn.execute(
        """
        SELECT contradiction_id
        FROM contradictions
        WHERE session_key = ? AND kind = ? AND summary = ? AND status IN ('open', 'needs_review')
        ORDER BY updated_at DESC
        LIMIT 1;
        """,
        (session_key, kind, summary),
    ).fetchone()
    now = now_iso()
    if existing:
        contradiction_id = str(existing["contradiction_id"])
        conn.execute(
            """
            UPDATE contradictions
            SET detail = ?, related_refs_json = ?, evidence_json = ?, updated_at = ?
            WHERE contradiction_id = ?;
            """,
            (
                detail,
                json.dumps(dedupe_strings(related_refs, max_items=10), ensure_ascii=True),
                json.dumps(dedupe_strings(evidence_paths, max_items=10), ensure_ascii=True),
                now,
                contradiction_id,
            ),
        )
        return contradiction_id
    contradiction_id = str(uuid.uuid4())
    conn.execute(
        """
        INSERT INTO contradictions(contradiction_id, session_key, kind, status, summary, detail, related_refs_json, evidence_json, resolution, resolution_note, created_at, updated_at, resolved_at)
        VALUES (?, ?, ?, 'open', ?, ?, ?, ?, '', '', ?, ?, '');
        """,
        (
            contradiction_id,
            session_key,
            kind,
            summary,
            detail,
            json.dumps(dedupe_strings(related_refs, max_items=10), ensure_ascii=True),
            json.dumps(dedupe_strings(evidence_paths, max_items=10), ensure_ascii=True),
            now,
            now,
        ),
    )
    return contradiction_id


def scan_contradictions_internal(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    session_key: str,
    runtime: dict[str, Any],
    commitments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    created_ids: list[str] = []
    conflict_rows = conn.execute(
        """
        SELECT candidate_id, existing_ref, incoming_ref, detail, quarantined_path, created_at
        FROM memory_conflicts
        WHERE resolution NOT IN ('superseded', 'resolved')
        ORDER BY created_at DESC
        LIMIT 12;
        """
    ).fetchall()
    for row in conflict_rows:
        summary = normalize_preview(f"Conflicting memory evidence: {coerce_text(row['detail']) or coerce_text(row['existing_ref'])}", 180)
        contradiction_id = ensure_contradiction(
            conn,
            session_key,
            "memory_conflict",
            summary,
            coerce_text(row["detail"]) or "Conflicting durable memory content detected.",
            [coerce_text(row["existing_ref"]), coerce_text(row["incoming_ref"]), coerce_text(row["quarantined_path"])],
            [coerce_text(row["quarantined_path"])],
        )
        created_ids.append(contradiction_id)

    grouped_commitments: dict[str, list[dict[str, Any]]] = {}
    for item in commitments:
        grouped_commitments.setdefault(slugify(coerce_text(item.get("title")) or "commitment"), []).append(item)
    for items in grouped_commitments.values():
        if len(items) < 2:
            continue
        next_actions = {coerce_text(item.get("nextAction")) for item in items if coerce_text(item.get("nextAction"))}
        statuses = {coerce_text(item.get("status")) for item in items if coerce_text(item.get("status"))}
        if len(next_actions) <= 1 and len(statuses) <= 1:
            continue
        contradiction_id = ensure_contradiction(
            conn,
            session_key,
            "commitment_divergence",
            normalize_preview(f"Commitment divergence: {coerce_text(items[0].get('title'))}", 180),
            "Multiple active commitment records disagree on status or next action.",
            [coerce_text(item.get("commitmentId")) for item in items],
            [],
        )
        created_ids.append(contradiction_id)

    self_model = load_latest_self_model(conn, runtime)
    if commitments and not coerce_string_list(self_model.get("currentPriorities"), max_items=8):
        contradiction_id = ensure_contradiction(
            conn,
            session_key,
            "self_model_gap",
            "Self-model priority gap",
            "Active commitments exist but the self-model has no tracked priorities.",
            [coerce_text(item.get("commitmentId")) for item in commitments[:4]],
            [],
        )
        created_ids.append(contradiction_id)

    conn.commit()
    contradictions = fetch_open_contradictions(conn, limit=12)
    if created_ids:
        runtime = ensure_runtime_defaults(runtime)
        self_model = build_self_model_from_state(runtime, commitments, contradictions, fetch_recent_verified_turns(conn, limit=6))
        stamp_self_model_metadata(self_model, "contradiction_scan", ",".join(created_ids[:4]), "contradiction scan updated unresolved state")
        runtime["selfModel"] = self_model
        save_runtime_state(conn, runtime)
        record_self_model_version(conn, session_key, "contradiction_scan", ",".join(created_ids[:4]), False, self_model)
    return contradictions


def resolve_contradiction_internal(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    contradiction_id: str,
    outcome: str,
    note: str,
) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT contradiction_id, session_key, kind, status, summary, detail, related_refs_json, evidence_json
        FROM contradictions
        WHERE contradiction_id = ?
        LIMIT 1;
        """,
        (contradiction_id,),
    ).fetchone()
    if not row:
        return None
    resolution = coerce_text(outcome).lower()
    status = "needs_review" if resolution == "needs_review" else "resolved"
    contradiction = {
        "contradictionId": str(row["contradiction_id"]),
        "sessionKey": str(row["session_key"]),
        "kind": str(row["kind"]),
        "summary": str(row["summary"]),
        "detail": str(row["detail"]),
        "relatedRefs": read_json_text_to_object(row["related_refs_json"], []),
        "evidencePaths": read_json_text_to_object(row["evidence_json"], []),
    }
    if contradiction["kind"] == "memory_conflict" and resolution == "supersede":
        resolve_memory_conflict_records(conn, workspace, contradiction, note)
    now = now_iso()
    if contradiction["kind"] == "memory_conflict" and resolution == "supersede" and contradiction["detail"]:
        conn.execute(
            """
            UPDATE contradictions
            SET status = ?, resolution = ?, resolution_note = ?, updated_at = ?, resolved_at = ?
            WHERE kind = 'memory_conflict'
              AND detail = ?
              AND status IN ('open', 'needs_review');
            """,
            (
                status,
                resolution,
                note,
                now,
                now if status == "resolved" else "",
                contradiction["detail"],
            ),
        )
    else:
        conn.execute(
            """
            UPDATE contradictions
            SET status = ?, resolution = ?, resolution_note = ?, updated_at = ?, resolved_at = ?
            WHERE contradiction_id = ?;
            """,
            (
                status,
                resolution,
                note,
                now,
                now if status == "resolved" else "",
                contradiction_id,
            ),
        )
    conn.commit()
    return {
        "contradictionId": contradiction["contradictionId"],
        "sessionKey": contradiction["sessionKey"],
        "kind": contradiction["kind"],
        "summary": contradiction["summary"],
        "detail": contradiction["detail"],
        "status": status,
        "resolution": resolution,
        "resolutionNote": note,
        "relatedRefs": contradiction["relatedRefs"],
        "evidencePaths": contradiction["evidencePaths"],
        "updatedAt": now,
        "resolvedAt": now if status == "resolved" else "",
    }


def memory_classes_for_turn_mode(turn_mode: str) -> list[str]:
    if turn_mode == "interactive_execute":
        return ["procedural", "episodic"]
    if turn_mode == "interactive_plan":
        return ["semantic", "procedural", "relational"]
    if turn_mode == "recovery":
        return ["episodic", "relational", "procedural", "semantic"]
    if turn_mode in {"dream", "dream_cycle"}:
        return ["relational", "semantic", "episodic"]
    if turn_mode in {"curiosity", "curiosity_cycle"}:
        return ["semantic", "relational", "episodic"]
    if turn_mode in {"main_review", "idle_main_review"}:
        return ["relational", "semantic", "procedural", "episodic"]
    if turn_mode in {"identity_audit"}:
        return ["relational", "semantic", "episodic"]
    return ["episodic", "procedural"]


def retrieve_relevant_memory(
    conn: sqlite3.Connection,
    turn_mode: str,
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    self_model: dict[str, Any] | None = None,
    limit: int = 6,
) -> list[dict[str, Any]]:
    classes = memory_classes_for_turn_mode(turn_mode)
    placeholders = ", ".join(["?"] * len(classes))
    rows = conn.execute(
        f"""
        SELECT candidate_id, memory_class, title, content, score, target_path, promotion_status, created_at
        FROM memory_candidates
        WHERE memory_class IN ({placeholders})
          AND promotion_status != 'expired'
        ORDER BY score DESC, created_at DESC
        LIMIT ?;
        """,
        (*classes, max(1, int(limit * 2))),
    ).fetchall()
    commitment_tokens = {
        token
        for item in commitments
        for token in keyword_tokens(" ".join([coerce_text(item.get("title")), coerce_text(item.get("detail")), coerce_text(item.get("nextAction"))]), max_items=6)
    }
    contradiction_tokens = {
        token
        for item in contradictions
        for token in keyword_tokens(" ".join([coerce_text(item.get("summary")), coerce_text(item.get("detail"))]), max_items=4)
    }
    self_model_tokens = {
        token
        for token in keyword_tokens(
            " ".join(
                [
                    *coerce_string_list((self_model or {}).get("activeThemes"), max_items=6),
                    *coerce_string_list((self_model or {}).get("currentPriorities"), max_items=6),
                    coerce_text((self_model or {}).get("identitySummary")),
                ]
            ),
            max_items=8,
        )
    }
    ranked: list[tuple[float, dict[str, Any]]] = []
    for row in rows:
        text = " ".join([str(row["title"]), str(row["content"])])
        tokens = set(keyword_tokens(text, max_items=8))
        relevance = float(row["score"] or 0.0)
        relevance += 0.15 if tokens & commitment_tokens else 0.0
        relevance += 0.1 if tokens & contradiction_tokens else 0.0
        relevance += 0.08 if tokens & self_model_tokens else 0.0
        if turn_mode in {"dream", "dream_cycle", "curiosity", "curiosity_cycle", "main_review", "idle_main_review"} and str(row["memory_class"]) == "relational":
            relevance += 0.08
        if turn_mode in {"interactive_execute"} and str(row["memory_class"]) == "procedural":
            relevance += 0.08
        ranked.append(
            (
                relevance,
                {
                    "candidateId": str(row["candidate_id"]),
                    "memoryClass": str(row["memory_class"]),
                    "title": str(row["title"]),
                    "summary": normalize_preview(row["content"], 120),
                    "score": round(float(row["score"] or 0.0), 4),
                    "targetPath": str(row["target_path"]),
                    "status": str(row["promotion_status"]),
                },
            )
        )
    ranked.sort(key=lambda item: (-item[0], item[1]["title"]))
    return [item[1] for item in ranked[: max(1, int(limit))]]


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def idle_scratch_rel(mode: str, title: str) -> str:
    stamp = now_iso().replace(":", "-")
    base_dir = "dreams" if mode == "dream" else "curiosity" if mode == "curiosity" else "identity-audits"
    return f"brain/scratch/me-anna/{base_dir}/{stamp}-{slugify(title, mode)}.md"


def render_idle_markdown(mode: str, payload: dict[str, Any], significance: float, surfaced: bool) -> str:
    questions = coerce_string_list(payload.get("questions"), max_items=6)
    insights = coerce_string_list(payload.get("insights"), max_items=6)
    commitments = payload.get("suggestedCommitments") if isinstance(payload.get("suggestedCommitments"), list) else []
    lines = [
        "---",
        f"kind: me_anna_{mode}_reflection_v1",
        f"mode: {mode}",
        f"title: {coerce_text(payload.get('title')) or mode}",
        f"created_at: {now_iso()}",
        f"significance: {round(significance, 4)}",
        f"surfaced: {str(bool(surfaced)).lower()}",
        "---",
        "",
        f"## {coerce_text(payload.get('title')) or mode.title()}",
        "",
        coerce_text(payload.get("summary")) or "No summary.",
        "",
    ]
    if questions:
        lines.extend(["## Questions", ""])
        lines.extend([f"- {item}" for item in questions])
        lines.append("")
    if insights:
        lines.extend(["## Insights", ""])
        lines.extend([f"- {item}" for item in insights])
        lines.append("")
    if commitments:
        lines.extend(["## Suggested Commitments", ""])
        for item in commitments[:5]:
            if not isinstance(item, dict):
                continue
            title = coerce_text(item.get("title")) or "Suggested follow-up"
            why = coerce_text(item.get("why"))
            lines.append(f"- {title}" + (f": {why}" if why else ""))
        lines.append("")
    next_action = coerce_text(payload.get("suggestedNextAction"))
    if next_action:
        lines.extend(["## Suggested Next Action", "", next_action, ""])
    return "\n".join(lines).strip() + "\n"


def latest_idle_reflection(conn: sqlite3.Connection, mode: str = "", surfaced_only: bool = False) -> dict[str, Any] | None:
    where = []
    params: list[Any] = []
    if mode:
        where.append("mode = ?")
        params.append(mode)
    if surfaced_only:
        where.append("surfaced = 1")
    sql = """
        SELECT reflection_id, session_key, mode, provider, status, title, summary, question, significance, surfaced, packet_id, scratch_path, memory_candidate_ids_json, detail_json, evidence_json, created_at
        FROM idle_reflections
    """
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY created_at DESC LIMIT 1;"
    row = conn.execute(sql, tuple(params)).fetchone()
    if not row:
        return None
    return {
        "reflectionId": str(row["reflection_id"]),
        "sessionKey": str(row["session_key"]),
        "mode": str(row["mode"]),
        "provider": str(row["provider"]),
        "status": str(row["status"]),
        "title": str(row["title"]),
        "summary": str(row["summary"]),
        "question": str(row["question"]),
        "significance": float(row["significance"] or 0.0),
        "surfaced": bool(int(row["surfaced"] or 0)),
        "packetId": str(row["packet_id"]),
        "scratchPath": str(row["scratch_path"]),
        "memoryCandidateIds": read_json_text_to_object(row["memory_candidate_ids_json"], []),
        "detail": read_json_text_to_object(row["detail_json"], {}),
        "evidencePaths": read_json_text_to_object(row["evidence_json"], []),
        "createdAt": str(row["created_at"]),
    }


def record_idle_reflection(
    conn: sqlite3.Connection,
    session_key: str,
    mode: str,
    provider: str,
    status: str,
    title: str,
    summary: str,
    question: str,
    significance: float,
    surfaced: bool,
    packet_id: str,
    scratch_path: str,
    memory_candidate_ids: list[str],
    detail: dict[str, Any],
    evidence_paths: list[str],
) -> dict[str, Any]:
    reflection_id = str(uuid.uuid4())
    created_at = now_iso()
    conn.execute(
        """
        INSERT INTO idle_reflections(reflection_id, session_key, mode, provider, status, title, summary, question, significance, surfaced, packet_id, scratch_path, memory_candidate_ids_json, detail_json, evidence_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            reflection_id,
            session_key,
            mode,
            provider,
            status,
            title,
            summary,
            question,
            significance,
            1 if surfaced else 0,
            packet_id,
            scratch_path,
            json.dumps(memory_candidate_ids, ensure_ascii=True),
            json.dumps(detail, ensure_ascii=True),
            json.dumps(dedupe_strings(evidence_paths, max_items=12), ensure_ascii=True),
            created_at,
        ),
    )
    conn.commit()
    return {
        "reflectionId": reflection_id,
        "createdAt": created_at,
    }


def build_operator_alert_message(
    severity: str,
    title: str,
    summary: str,
    next_action: str,
    evidence_paths: list[str],
) -> str:
    safe_title = coerce_text(title) or "something important"
    safe_summary = coerce_text(summary) or "I have a bounded update."
    safe_next = coerce_text(next_action) or "Review the latest controller state and decide the next bounded move."
    if severity == "urgent":
        lines = [
            f"I need your attention: {safe_title}",
            safe_summary,
            f"Next: {safe_next}",
        ]
        if evidence_paths:
            lines.append(f"Evidence: {coerce_text(evidence_paths[0])}")
        return "\n".join(lines).strip()
    return "\n".join(
        [
            f"I've been thinking about {safe_title}.",
            safe_summary,
            f"Next: {safe_next}",
        ]
    ).strip()


def alert_dedupe_minutes(severity: str) -> int:
    return 15 if severity == "urgent" else 90


def queue_operator_alert(
    conn: sqlite3.Connection,
    session_key: str,
    source_mode: str,
    severity: str,
    title: str,
    summary: str,
    next_action: str,
    evidence_paths: list[str],
    packet_id: str = "",
    scratch_path: str = "",
    channel: str = "telegram",
    dedupe_key: str = "",
) -> dict[str, Any]:
    normalized_severity = "urgent" if coerce_text(severity).lower() == "urgent" else "important"
    normalized_channel = coerce_text(channel) or "telegram"
    normalized_dedupe = coerce_text(dedupe_key) or text_hash(
        "|".join(
            [
                normalized_severity,
                coerce_text(source_mode),
                normalize_preview(title, 120),
                normalize_preview(summary, 180),
            ]
        )
    )
    cutoff = (now_utc() - timedelta(minutes=alert_dedupe_minutes(normalized_severity))).isoformat().replace("+00:00", "Z")
    existing = conn.execute(
        """
        SELECT alert_id, status, created_at
        FROM operator_alerts
        WHERE dedupe_key = ? AND severity = ? AND channel = ? AND created_at >= ? AND status IN ('pending', 'sent')
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (normalized_dedupe, normalized_severity, normalized_channel, cutoff),
    ).fetchone()
    created_at = now_iso()
    message = build_operator_alert_message(normalized_severity, title, summary, next_action, evidence_paths)
    if existing:
        suppressed_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO operator_alerts(alert_id, session_key, source_mode, severity, title, message, packet_id, scratch_path, channel, dedupe_key, status, created_at, sent_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'suppressed', ?, '');
            """,
            (
                suppressed_id,
                session_key,
                source_mode,
                normalized_severity,
                coerce_text(title),
                message,
                coerce_text(packet_id),
                coerce_text(scratch_path),
                normalized_channel,
                normalized_dedupe,
                created_at,
            ),
        )
        conn.commit()
        return {
            "created": False,
            "alertId": suppressed_id,
            "status": "suppressed",
            "channel": normalized_channel,
            "severity": normalized_severity,
            "message": message,
            "dedupeKey": normalized_dedupe,
            "createdAt": created_at,
        }
    alert_id = str(uuid.uuid4())
    conn.execute(
        """
        INSERT INTO operator_alerts(alert_id, session_key, source_mode, severity, title, message, packet_id, scratch_path, channel, dedupe_key, status, created_at, sent_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, '');
        """,
        (
            alert_id,
            session_key,
            source_mode,
            normalized_severity,
            coerce_text(title),
            message,
            coerce_text(packet_id),
            coerce_text(scratch_path),
            normalized_channel,
            normalized_dedupe,
            created_at,
        ),
    )
    conn.commit()
    return {
        "created": True,
        "alertId": alert_id,
        "status": "pending",
        "channel": normalized_channel,
        "severity": normalized_severity,
        "message": message,
        "dedupeKey": normalized_dedupe,
        "createdAt": created_at,
    }


def recent_operator_alerts(conn: sqlite3.Connection, limit: int = 6) -> dict[str, Any]:
    rows = conn.execute(
        """
        SELECT alert_id, session_key, source_mode, severity, title, message, packet_id, scratch_path, channel, dedupe_key, status, created_at, sent_at
        FROM operator_alerts
        ORDER BY created_at DESC
        LIMIT ?;
        """,
        (max(1, int(limit)),),
    ).fetchall()
    recent = [
        {
            "alertId": str(row["alert_id"]),
            "sessionKey": str(row["session_key"]),
            "sourceMode": str(row["source_mode"]),
            "severity": str(row["severity"]),
            "title": str(row["title"]),
            "message": str(row["message"]),
            "packetId": str(row["packet_id"]),
            "scratchPath": str(row["scratch_path"]),
            "channel": str(row["channel"]),
            "dedupeKey": str(row["dedupe_key"]),
            "status": str(row["status"]),
            "createdAt": str(row["created_at"]),
            "sentAt": str(row["sent_at"]),
        }
        for row in rows
    ]
    counts = conn.execute(
        """
        SELECT
          SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_count,
          SUM(CASE WHEN status = 'sent' THEN 1 ELSE 0 END) AS sent_count,
          SUM(CASE WHEN status = 'suppressed' THEN 1 ELSE 0 END) AS suppressed_count
        FROM operator_alerts;
        """
    ).fetchone()
    return {
        "recent": recent,
        "pendingCount": int(counts["pending_count"] or 0) if counts else 0,
        "sentCount": int(counts["sent_count"] or 0) if counts else 0,
        "suppressedCount": int(counts["suppressed_count"] or 0) if counts else 0,
    }


def load_state_json(conn: sqlite3.Connection, state_key: str, default: dict[str, Any]) -> dict[str, Any]:
    row = conn.execute("SELECT state_json FROM runtime_state WHERE state_key = ?;", (state_key,)).fetchone()
    if not row:
        return default
    try:
        payload = json.loads(str(row["state_json"] or "{}"))
    except Exception:
        return default
    return payload if isinstance(payload, dict) else default


def save_state_json(conn: sqlite3.Connection, state_key: str, payload: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO runtime_state(state_key, state_json, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(state_key) DO UPDATE SET state_json = excluded.state_json, updated_at = excluded.updated_at;
        """,
        (state_key, json.dumps(payload, ensure_ascii=True), now_iso()),
    )
    conn.commit()


def load_idle_deliberation_lock(conn: sqlite3.Connection) -> dict[str, Any]:
    return load_state_json(
        conn,
        "me_anna_idle_deliberation_lock",
        {"lockId": "", "owner": "", "acquiredAt": "", "expiresAt": ""},
    )


def acquire_idle_deliberation_lock(conn: sqlite3.Connection, owner: str, timeout_seconds: int = 21600) -> tuple[bool, dict[str, Any]]:
    existing = load_idle_deliberation_lock(conn)
    expires_at = parse_iso(existing.get("expiresAt"))
    if coerce_text(existing.get("lockId")) and expires_at and expires_at > now_utc():
        return False, existing
    payload = {
        "lockId": str(uuid.uuid4()),
        "owner": owner,
        "acquiredAt": now_iso(),
        "expiresAt": (now_utc() + timedelta(seconds=max(30, int(timeout_seconds)))).isoformat().replace("+00:00", "Z"),
    }
    save_state_json(conn, "me_anna_idle_deliberation_lock", payload)
    return True, payload


def release_idle_deliberation_lock(conn: sqlite3.Connection, lock_id: str) -> None:
    current = load_idle_deliberation_lock(conn)
    if coerce_text(current.get("lockId")) != coerce_text(lock_id):
        return
    save_state_json(conn, "me_anna_idle_deliberation_lock", {"lockId": "", "owner": "", "acquiredAt": "", "expiresAt": ""})


def classify_idle_deliberation_lock_state(
    lock_state: dict[str, Any],
    pending_count: int,
    pending_main_count: int,
    delivery_pending_count: int,
) -> dict[str, Any]:
    lock_id = coerce_text(lock_state.get("lockId"))
    owner = coerce_text(lock_state.get("owner"))
    acquired_at = coerce_text(lock_state.get("acquiredAt"))
    expires_at_raw = coerce_text(lock_state.get("expiresAt"))
    expires_at = parse_iso(expires_at_raw)
    stale_reasons: list[str] = []
    if lock_id and expires_at and expires_at <= now_utc():
        stale_reasons.append("lock_expired")
    if lock_id and pending_count <= 0 and pending_main_count <= 0:
        stale_reasons.append("no_pending_review_work")
        if delivery_pending_count > 0:
            stale_reasons.append("message_delivery_only")
    stale_reasons = dedupe_strings(stale_reasons, max_items=4)
    stale = bool(lock_id and stale_reasons)
    lock_state_value = "idle"
    if lock_id:
        lock_state_value = "stale" if stale else "active"
    recovery_recommended = "clear_stale_lock" if stale else ""
    return {
        "activeLockId": lock_id,
        "lockOwner": owner,
        "lockState": lock_state_value,
        "lockedAt": acquired_at,
        "lockExpiresAt": expires_at_raw,
        "staleLock": stale,
        "staleReason": "; ".join(stale_reasons),
        "recoveryRecommended": recovery_recommended,
        "lockRecoveryAvailable": bool(stale and lock_id),
    }


def refresh_idle_deliberation_runtime(conn: sqlite3.Connection, runtime: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    idle_state = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
    pending = conn.execute(
        """
        SELECT
          SUM(CASE WHEN state IN ('pending_backvoice', 'pending_main') THEN 1 ELSE 0 END) AS pending_count,
          SUM(CASE WHEN state = 'pending_main' THEN 1 ELSE 0 END) AS pending_main_count
        FROM idle_deliberation_queue
        WHERE session_key NOT LIKE 'me-anna-soak-%'
          AND session_key NOT LIKE 'me-anna-regression-%';
        """
    ).fetchone()
    delivery = conn.execute(
        """
        SELECT COUNT(*) AS pending_count
        FROM operator_messages
        WHERE status = 'pending'
          AND (
            (session_key NOT LIKE 'me-anna-soak-%' AND session_key NOT LIKE 'me-anna-regression-%')
            OR title = ?
          );
        """
        ,
        (ACTIVE_GATE_MESSAGE_TITLE,),
    ).fetchone()
    lock_state = load_idle_deliberation_lock(conn)
    lock_view = classify_idle_deliberation_lock_state(
        lock_state,
        int(pending["pending_count"] or 0) if pending else 0,
        int(pending["pending_main_count"] or 0) if pending else 0,
        int(delivery["pending_count"] or 0) if delivery else 0,
    )
    idle_state["activeLockId"] = coerce_text(lock_view.get("activeLockId"))
    idle_state["lockOwner"] = coerce_text(lock_view.get("lockOwner"))
    idle_state["lockState"] = coerce_text(lock_view.get("lockState")) or "idle"
    idle_state["lockedAt"] = coerce_text(lock_view.get("lockedAt"))
    idle_state["lockExpiresAt"] = coerce_text(lock_view.get("lockExpiresAt"))
    idle_state["pendingCount"] = int(pending["pending_count"] or 0) if pending else 0
    idle_state["pendingMainCount"] = int(pending["pending_main_count"] or 0) if pending else 0
    idle_state["deliveryPendingCount"] = int(delivery["pending_count"] or 0) if delivery else 0
    idle_state["staleLock"] = bool(lock_view.get("staleLock"))
    idle_state["staleReason"] = coerce_text(lock_view.get("staleReason"))
    idle_state["recoveryRecommended"] = coerce_text(lock_view.get("recoveryRecommended"))
    idle_state["lockRecoveryAvailable"] = bool(lock_view.get("lockRecoveryAvailable"))
    runtime["idleDeliberation"] = idle_state
    return runtime


def record_idle_queue_item(
    conn: sqlite3.Connection,
    reflection: dict[str, Any],
    severity_hint: str,
    detail: dict[str, Any],
    evidence_paths: list[str],
) -> dict[str, Any]:
    queue_id = str(uuid.uuid4())
    created_at = now_iso()
    conn.execute(
        """
        INSERT INTO idle_deliberation_queue(queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id, significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id, operator_message_id, failover_after, bypassed_main, detail_json, evidence_json, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_backvoice', ?, '', '', '', '', 0, ?, ?, ?, ?);
        """,
        (
            queue_id,
            coerce_text(reflection.get("reflectionId")),
            coerce_text(reflection.get("sessionKey")) or "__idle__",
            coerce_text(reflection.get("mode")) or "dream",
            coerce_text(reflection.get("title")),
            coerce_text(reflection.get("summary")),
            coerce_text(reflection.get("scratchPath")),
            coerce_text(reflection.get("packetId")),
            float(reflection.get("significance") or 0.0),
            1 if bool(reflection.get("surfaced")) else 0,
            "urgent_system_risk" if coerce_text(severity_hint).lower().startswith("urgent") else "important",
            json.dumps(detail if isinstance(detail, dict) else {}, ensure_ascii=True),
            json.dumps(dedupe_strings(evidence_paths, max_items=12), ensure_ascii=True),
            created_at,
            created_at,
        ),
    )
    conn.commit()
    return {
        "queueId": queue_id,
        "state": "pending_backvoice",
        "severityHint": "urgent_system_risk" if coerce_text(severity_hint).lower().startswith("urgent") else "important",
        "createdAt": created_at,
    }


def fetch_idle_queue_item(conn: sqlite3.Connection, queue_id: str) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id, significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id, operator_message_id, failover_after, bypassed_main, detail_json, evidence_json, created_at, updated_at
        FROM idle_deliberation_queue
        WHERE queue_id = ?
        LIMIT 1;
        """,
        (queue_id,),
    ).fetchone()
    if not row:
        return None
    return {
        "queueId": str(row["queue_id"]),
        "reflectionId": str(row["reflection_id"]),
        "sessionKey": str(row["session_key"]),
        "mode": str(row["mode"]),
        "title": str(row["title"]),
        "summary": str(row["summary"]),
        "scratchPath": str(row["scratch_path"]),
        "packetId": str(row["packet_id"]),
        "significance": float(row["significance"] or 0.0),
        "surfaced": bool(int(row["surfaced"] or 0)),
        "state": str(row["state"]),
        "severityHint": str(row["severity_hint"]),
        "backvoiceReviewId": str(row["backvoice_review_id"]),
        "mainReviewId": str(row["main_review_id"]),
        "operatorMessageId": str(row["operator_message_id"]),
        "failoverAfter": str(row["failover_after"]),
        "bypassedMain": bool(int(row["bypassed_main"] or 0)),
        "detail": read_json_text_to_object(row["detail_json"], {}),
        "evidencePaths": read_json_text_to_object(row["evidence_json"], []),
        "createdAt": str(row["created_at"]),
        "updatedAt": str(row["updated_at"]),
    }


def next_idle_queue_item(conn: sqlite3.Connection) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT queue_id
        FROM idle_deliberation_queue
        WHERE state IN ('pending_backvoice', 'pending_main')
        ORDER BY created_at ASC
        LIMIT 1;
        """
    ).fetchone()
    if not row:
        return None
    return fetch_idle_queue_item(conn, str(row["queue_id"]))


def update_idle_queue_item(conn: sqlite3.Connection, queue_id: str, **fields: Any) -> dict[str, Any] | None:
    if not fields:
        return fetch_idle_queue_item(conn, queue_id)
    assignments: list[str] = []
    params: list[Any] = []
    mapping = {
        "state": "state",
        "severityHint": "severity_hint",
        "backvoiceReviewId": "backvoice_review_id",
        "mainReviewId": "main_review_id",
        "operatorMessageId": "operator_message_id",
        "failoverAfter": "failover_after",
        "bypassedMain": "bypassed_main",
        "detail": "detail_json",
        "evidencePaths": "evidence_json",
    }
    for key, column in mapping.items():
        if key not in fields:
            continue
        value = fields[key]
        if column in {"detail_json", "evidence_json"}:
            value = json.dumps(value if column == "detail_json" and isinstance(value, dict) else dedupe_strings(value or [], max_items=12), ensure_ascii=True)
        if column == "bypassed_main":
            value = 1 if bool(value) else 0
        assignments.append(f"{column} = ?")
        params.append(value)
    assignments.append("updated_at = ?")
    params.append(now_iso())
    params.append(queue_id)
    conn.execute(f"UPDATE idle_deliberation_queue SET {', '.join(assignments)} WHERE queue_id = ?;", tuple(params))
    conn.commit()
    return fetch_idle_queue_item(conn, queue_id)


def map_backvoice_disposition(result: dict[str, Any]) -> str:
    decision = extract_backvoice_decision(coerce_text(result.get("decision")))
    summary = " ".join([coerce_text(result.get("summary")), coerce_text(result.get("nextAction"))]).lower()
    if decision == "bypass" or "urgent system risk" in summary or "system risk" in summary:
        return "urgent_system_risk"
    if decision == "accept":
        return "escalate"
    if decision == "reject":
        return "keep_internal"
    if decision == "defer":
        return "reframe"
    return "reframe" if summary else "keep_internal"


def build_idle_backvoice_prompt(
    queue_item: dict[str, Any],
    self_model: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    memories: list[dict[str, Any]],
    continuity_block: str = "",
) -> str:
    lines = [
        "Review this ME-ANNA idle thought as backvoice. You are advisory only and never execution authority.",
        "Decide whether it should stay internal, be reframed, be escalated to main, or be treated as urgent system risk.",
        "Use one decision word only: accept, reject, defer, or bypass.",
        f"Mode: {coerce_text(queue_item.get('mode'))}",
        f"Title: {coerce_text(queue_item.get('title'))}",
        f"Summary: {coerce_text(queue_item.get('summary'))}",
        f"Self model: {render_self_model_digest(self_model)}",
    ]
    for item in commitments[:4]:
        lines.append(f"Commitment: [{coerce_text(item.get('status'))}] {coerce_text(item.get('title'))} -> {coerce_text(item.get('nextAction'))}")
    for item in contradictions[:3]:
        lines.append(f"Contradiction: {coerce_text(item.get('summary'))}")
    for item in memories[:4]:
        lines.append(f"Relevant memory: [{coerce_text(item.get('memoryClass'))}] {coerce_text(item.get('title'))} -> {coerce_text(item.get('summary'))}")
    if recovery and recovery.get("summary"):
        lines.append(f"Recovery anchor: {coerce_text(recovery.get('summary'))}")
    if continuity_block:
        lines.extend(["", continuity_block])
    lines.append("Output bounded critique with decision, summary, risks, next action, confidence, and whether fresh verification is needed.")
    return "\n".join([line for line in lines if line]).strip()


def extract_agent_text(payload: dict[str, Any]) -> str:
    result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
    payloads = result.get("payloads") if isinstance(result.get("payloads"), list) else []
    for item in payloads:
        if not isinstance(item, dict):
            continue
        text = item.get("text")
        if isinstance(text, str) and text.strip():
            return text.strip()
    return ""


def parse_main_review_text(raw: str) -> dict[str, str]:
    fields = {
        "decision": "",
        "operatorSummary": "",
        "whyNow": "",
        "boundedNextAction": "",
        "memoryImpact": "",
        "commitmentHandling": "",
        "coherenceImpact": "",
    }
    for line in str(raw or "").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        normalized = re.sub(r"[^a-z]", "", key.strip().lower())
        mapping = {
            "decision": "decision",
            "operatorsummary": "operatorSummary",
            "whynow": "whyNow",
            "boundednextaction": "boundedNextAction",
            "memoryimpact": "memoryImpact",
            "commitmenthandling": "commitmentHandling",
            "coherenceimpact": "coherenceImpact",
        }
        target = mapping.get(normalized)
        if not target:
            continue
        fields[target] = normalize_preview(value, 700)
    decision = coerce_text(fields.get("decision")).lower()
    if decision not in {"archive_internal", "hold", "promote_important", "promote_urgent_system_risk"}:
        fields["decision"] = ""
    return fields


def build_main_idle_review_prompt(
    queue_item: dict[str, Any],
    backvoice_review: dict[str, Any],
    self_model: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    memories: list[dict[str, Any]],
    continuity_block: str = "",
) -> str:
    lines = [
        "You are ME-ANNA main in bounded PLAN-only idle review mode.",
        "Do not use tools. Do not edit files. Do not take execution authority. Synthesize this internal thought into one coherent main judgment.",
        "Allowed decisions: archive_internal, hold, promote_important, promote_urgent_system_risk.",
        "Reply using exactly these seven lines:",
        "decision: <archive_internal|hold|promote_important|promote_urgent_system_risk>",
        "operatorSummary: <one concise operator-facing message or none>",
        "whyNow: <why this matters now or none>",
        "boundedNextAction: <one bounded next action or none>",
        "memoryImpact: <none|candidate_memory|self_model_update>",
        "commitmentHandling: <none|suggest_only|open_later>",
        "coherenceImpact: <brief assessment>",
        "",
        f"Idle mode: {coerce_text(queue_item.get('mode'))}",
        f"Title: {coerce_text(queue_item.get('title'))}",
        f"Summary: {coerce_text(queue_item.get('summary'))}",
        f"Backvoice disposition: {coerce_text(backvoice_review.get('disposition'))}",
        f"Backvoice summary: {coerce_text(backvoice_review.get('summary'))}",
        f"Self model: {render_self_model_digest(self_model)}",
    ]
    for item in commitments[:4]:
        lines.append(f"Commitment: [{coerce_text(item.get('status'))}] {coerce_text(item.get('title'))} -> {coerce_text(item.get('nextAction'))}")
    for item in contradictions[:3]:
        lines.append(f"Contradiction: {coerce_text(item.get('summary'))}")
    for item in memories[:4]:
        lines.append(f"Relevant memory: [{coerce_text(item.get('memoryClass'))}] {coerce_text(item.get('title'))} -> {coerce_text(item.get('summary'))}")
    if recovery and recovery.get("summary"):
        lines.append(f"Recovery anchor: {coerce_text(recovery.get('summary'))}")
    if continuity_block:
        lines.extend(["", continuity_block])
    return "\n".join([line for line in lines if line]).strip()


def create_operator_message(
    conn: sqlite3.Connection,
    queue_item: dict[str, Any],
    severity: str,
    title: str,
    message: str,
    why_now: str,
    bounded_next_action: str,
    channel: str,
    backvoice_review_id: str,
    main_review_id: str,
    evidence_paths: list[str],
    deliver_after: str = "",
    bypassed_main: bool = False,
) -> dict[str, Any]:
    dedupe_key = text_hash(
        "|".join(
            [
                coerce_text(queue_item.get("mode")),
                coerce_text(severity),
                normalize_preview(title, 120),
                normalize_preview(message, 220),
            ]
        )
    )
    message_id = str(uuid.uuid4())
    created_at = now_iso()
    conn.execute(
        """
        INSERT INTO operator_messages(message_id, queue_id, reflection_id, session_key, source_mode, severity, delivery_class, title, message, why_now, bounded_next_action, packet_id, scratch_path, main_review_id, backvoice_review_id, bypassed_main, channel, dedupe_key, status, evidence_json, deliver_after, created_at, sent_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, '');
        """,
        (
            message_id,
            coerce_text(queue_item.get("queueId")),
            coerce_text(queue_item.get("reflectionId")),
            coerce_text(queue_item.get("sessionKey")) or "__idle__",
            coerce_text(queue_item.get("mode")),
            severity,
            severity,
            coerce_text(title),
            coerce_text(message),
            coerce_text(why_now),
            coerce_text(bounded_next_action),
            coerce_text(queue_item.get("packetId")),
            coerce_text(queue_item.get("scratchPath")),
            coerce_text(main_review_id),
            coerce_text(backvoice_review_id),
            1 if bypassed_main else 0,
            coerce_text(channel) or "telegram",
            dedupe_key,
            json.dumps(dedupe_strings(evidence_paths, max_items=12), ensure_ascii=True),
            coerce_text(deliver_after),
            created_at,
        ),
    )
    conn.commit()
    return {
        "messageId": message_id,
        "severity": severity,
        "channel": coerce_text(channel) or "telegram",
        "createdAt": created_at,
        "deliverAfter": coerce_text(deliver_after),
        "bypassedMain": bool(bypassed_main),
    }


def recent_operator_messages(conn: sqlite3.Connection, limit: int = 6) -> dict[str, Any]:
    rows = conn.execute(
        """
        SELECT message_id, queue_id, reflection_id, session_key, source_mode, severity, title, message, why_now, bounded_next_action, main_review_id, backvoice_review_id, bypassed_main, channel, status, deliver_after, created_at, sent_at
        FROM operator_messages
        WHERE (
            (session_key NOT LIKE 'me-anna-soak-%' AND session_key NOT LIKE 'me-anna-regression-%')
            OR title = ?
            OR source_mode = 'manual_symbol'
        )
        ORDER BY created_at DESC
        LIMIT ?;
        """,
        (ACTIVE_GATE_MESSAGE_TITLE, max(1, int(limit))),
    ).fetchall()
    recent = [
        {
            "messageId": str(row["message_id"]),
            "queueId": str(row["queue_id"]),
            "reflectionId": str(row["reflection_id"]),
            "sessionKey": str(row["session_key"]),
            "sourceMode": str(row["source_mode"]),
            "severity": str(row["severity"]),
            "title": str(row["title"]),
            "message": str(row["message"]),
            "whyNow": str(row["why_now"]),
            "boundedNextAction": str(row["bounded_next_action"]),
            "mainReviewId": str(row["main_review_id"]),
            "backvoiceReviewId": str(row["backvoice_review_id"]),
            "bypassedMain": bool(int(row["bypassed_main"] or 0)),
            "channel": str(row["channel"]),
            "status": str(row["status"]),
            "deliverAfter": str(row["deliver_after"]),
            "createdAt": str(row["created_at"]),
            "sentAt": str(row["sent_at"]),
        }
        for row in rows
    ]
    counts = conn.execute(
        """
        SELECT
          SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_count,
          SUM(CASE WHEN status = 'sent' THEN 1 ELSE 0 END) AS sent_count,
          SUM(CASE WHEN bypassed_main = 1 THEN 1 ELSE 0 END) AS bypassed_count
        FROM operator_messages
        WHERE (
            (session_key NOT LIKE 'me-anna-soak-%' AND session_key NOT LIKE 'me-anna-regression-%')
            OR title = ?
            OR source_mode = 'manual_symbol'
        );
        """
        ,
        (ACTIVE_GATE_MESSAGE_TITLE,),
    ).fetchone()
    return {
        "recent": recent,
        "pendingCount": int(counts["pending_count"] or 0) if counts else 0,
        "sentCount": int(counts["sent_count"] or 0) if counts else 0,
        "bypassedCount": int(counts["bypassed_count"] or 0) if counts else 0,
    }


def recent_main_reviews(conn: sqlite3.Connection, limit: int = 6) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT review_id, queue_id, reflection_id, session_key, status, decision, operator_summary, why_now, bounded_next_action, memory_impact, commitment_handling, coherence_impact, created_at
        FROM idle_main_reviews
        WHERE session_key NOT LIKE 'me-anna-soak-%'
          AND session_key NOT LIKE 'me-anna-regression-%'
          AND session_key != '__idle__'
        ORDER BY created_at DESC
        LIMIT ?;
        """,
        (max(1, int(limit)),),
    ).fetchall()
    return [
        {
            "reviewId": str(row["review_id"]),
            "queueId": str(row["queue_id"]),
            "reflectionId": str(row["reflection_id"]),
            "sessionKey": str(row["session_key"]),
            "status": str(row["status"]),
            "decision": str(row["decision"]),
            "operatorSummary": str(row["operator_summary"]),
            "whyNow": str(row["why_now"]),
            "boundedNextAction": str(row["bounded_next_action"]),
            "memoryImpact": str(row["memory_impact"]),
            "commitmentHandling": str(row["commitment_handling"]),
            "coherenceImpact": str(row["coherence_impact"]),
            "createdAt": str(row["created_at"]),
        }
        for row in rows
    ]


def pending_main_reviews(conn: sqlite3.Connection, limit: int = 6) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT q.queue_id, q.reflection_id, q.session_key, q.mode, q.title, q.summary, q.severity_hint, q.state,
               q.failover_after, q.created_at, m.review_id, m.status AS review_status, m.decision, m.operator_summary,
               m.why_now, m.bounded_next_action
        FROM idle_deliberation_queue q
        LEFT JOIN idle_main_reviews m ON m.review_id = q.main_review_id
        WHERE q.state = 'pending_main'
          AND q.session_key NOT LIKE 'me-anna-soak-%'
          AND q.session_key NOT LIKE 'me-anna-regression-%'
          AND q.session_key != '__idle__'
        ORDER BY q.updated_at DESC
        LIMIT ?;
        """,
        (max(1, int(limit)),),
    ).fetchall()
    return [
        {
            "queueId": str(row["queue_id"]),
            "reflectionId": str(row["reflection_id"]),
            "sessionKey": str(row["session_key"]),
            "mode": str(row["mode"]),
            "title": str(row["title"]),
            "summary": str(row["summary"]),
            "severityHint": str(row["severity_hint"]),
            "state": str(row["state"]),
            "failoverAfter": str(row["failover_after"]),
            "mainReviewId": str(row["review_id"]),
            "mainReviewStatus": str(row["review_status"]),
            "decision": str(row["decision"]),
            "operatorSummary": str(row["operator_summary"]),
            "whyNow": str(row["why_now"]),
            "boundedNextAction": str(row["bounded_next_action"]),
            "createdAt": str(row["created_at"]),
        }
        for row in rows
    ]


def latest_debated_thought(conn: sqlite3.Connection) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT q.queue_id, q.reflection_id, q.mode, q.title, q.summary, q.state, q.significance,
               m.review_id, m.decision, m.operator_summary, m.why_now, m.created_at
        FROM idle_deliberation_queue q
        LEFT JOIN idle_main_reviews m ON m.review_id = q.main_review_id
        WHERE q.main_review_id != ''
          AND q.session_key NOT LIKE 'me-anna-soak-%'
          AND q.session_key NOT LIKE 'me-anna-regression-%'
        ORDER BY q.updated_at DESC
        LIMIT 1;
        """
    ).fetchone()
    if not row:
        return None
    return {
        "queueId": str(row["queue_id"]),
        "reflectionId": str(row["reflection_id"]),
        "mode": str(row["mode"]),
        "title": str(row["title"]),
        "summary": str(row["summary"]),
        "state": str(row["state"]),
        "significance": float(row["significance"] or 0.0),
        "mainReviewId": str(row["review_id"]),
        "decision": str(row["decision"]),
        "operatorSummary": str(row["operator_summary"]),
        "whyNow": str(row["why_now"]),
        "createdAt": str(row["created_at"]),
    }

def score_candidate_only(
    conn: sqlite3.Connection,
    session_key: str,
    turn_id: str,
    memory_class: str,
    title: str,
    content: str,
    significance: float,
    source_refs: list[str],
) -> str:
    candidate_id = str(uuid.uuid4())
    created_at = now_iso()
    conn.execute(
        """
        INSERT INTO memory_candidates(candidate_id, session_key, turn_id, memory_class, title, content, salience, confidence, score, source_refs_json, expires_at, supersedes_ref, last_verified_at, promotion_status, target_path, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', '', ?, 'scored', '', ?);
        """,
        (
            candidate_id,
            session_key,
            turn_id,
            memory_class,
            title,
            content,
            round(significance, 4),
            round(max(0.4, significance), 4),
            round(significance, 4),
            json.dumps(dedupe_strings(source_refs, max_items=8), ensure_ascii=True),
            created_at,
            created_at,
        ),
    )
    conn.commit()
    return candidate_id


def build_idle_packet(mode: str, payload: dict[str, Any], scratch_rel: str, idle_minutes: int, significance: float) -> dict[str, Any]:
    title = coerce_text(payload.get("title")) or f"{mode.title()} reflection"
    summary = coerce_text(payload.get("summary")) or "No summary."
    questions = coerce_string_list(payload.get("questions"), max_items=3)
    insights = coerce_string_list(payload.get("insights"), max_items=3)
    question_for_main = questions[0] if questions else coerce_text(payload.get("suggestedNextAction")) or "Review the reflection."
    packet_id = f"hv_{uuid.uuid4().hex[:12]}"
    internal_answer = "; ".join([summary, *insights[:2]])[:700]
    return {
        "kind": "headvoice_packet_v1",
        "id": packet_id,
        "created_at": now_iso(),
        "idle_minutes": max(0, int(idle_minutes)),
        "topic": f"{mode}-cycle",
        "tone": "artistic_exploratory" if mode == "dream" else "analytic_curiosity",
        "internal_monologue": [{"q": f"What emerged during {mode}?", "a": internal_answer}],
        "proposals": [
            {
                "title": title,
                "why": summary,
                "risk": "low",
                "requires_user_ok": True,
                "evidence_paths": [scratch_rel],
                "suggested_next_step": {
                    "kind": "review",
                    "summary": coerce_text(payload.get("suggestedNextAction")) or "Review and decide whether to pursue the reflection.",
                },
            }
        ],
        "question_for_main": question_for_main,
        "confidence": round(significance, 4),
        "max_roundtrip_budget": 2,
        "surface": "internal_voice",
        "thread_id": "internal_voice",
        "interaction_mode": "PLAN",
        "execution_authority": {
            "execute_allowed": False,
            "allowed_execute_surfaces": ["main"],
            "enforcement": "enforce",
        },
    }


def surface_idle_packet(
    workspace: pathlib.Path,
    mode: str,
    payload: dict[str, Any],
    scratch_rel: str,
    idle_minutes: int,
    significance: float,
) -> tuple[str, list[str]]:
    packet = build_idle_packet(mode, payload, scratch_rel, idle_minutes, significance)
    outbox_abs = workspace / HEADVOICE_OUTBOX_REL
    latest_abs = workspace / HEADVOICE_LATEST_REL
    text_abs = workspace / HEADVOICE_TEXT_REL
    conversation_md_abs = workspace / HEADVOICE_CONVERSATION_REL
    conversation_jsonl_abs = workspace / HEADVOICE_CONVERSATION_JSONL_REL
    append_jsonl(outbox_abs, packet)
    write_json_file(latest_abs, packet)
    write_text(text_abs, f"{coerce_text(payload.get('title'))}\n{coerce_text(payload.get('summary'))}\n")
    append_jsonl(
        conversation_jsonl_abs,
        {
            "at": now_iso(),
            "kind": "idle_reflection_packet_v1",
            "mode": mode,
            "packetId": packet["id"],
            "title": coerce_text(payload.get("title")),
            "summary": coerce_text(payload.get("summary")),
            "scratchPath": scratch_rel,
        },
    )
    existing_md = conversation_md_abs.read_text(encoding="utf-8", errors="replace") if conversation_md_abs.exists() else ""
    md_block = "\n".join(
        [
            f"## {mode.title()} Reflection",
            "",
            f"- Title: {coerce_text(payload.get('title')) or mode.title()}",
            f"- Summary: {coerce_text(payload.get('summary')) or 'none'}",
            f"- Scratch: {scratch_rel}",
            "",
        ]
    )
    write_text(conversation_md_abs, (existing_md.rstrip() + "\n\n" + md_block).strip() + "\n")
    return packet["id"], [
        str(HEADVOICE_OUTBOX_REL),
        str(HEADVOICE_LATEST_REL),
        str(HEADVOICE_TEXT_REL),
        str(HEADVOICE_CONVERSATION_REL),
        str(HEADVOICE_CONVERSATION_JSONL_REL),
    ]


def surface_main_awareness_packet(
    workspace: pathlib.Path,
    title: str,
    summary: str,
    next_action: str,
    scratch_rel: str,
    evidence_paths: list[str],
) -> tuple[str, list[str]]:
    payload = {
        "title": title,
        "summary": summary,
        "questions": [],
        "insights": [],
        "suggestedNextAction": next_action,
    }
    packet_id, packet_paths = surface_idle_packet(workspace, "main_awareness", payload, scratch_rel, 0, 0.95)
    append_jsonl(
        workspace / HEADVOICE_CONVERSATION_JSONL_REL,
        {
            "at": now_iso(),
            "kind": "main_awareness_notice_v1",
            "packetId": packet_id,
            "title": title,
            "summary": summary,
            "nextAction": next_action,
            "evidencePaths": dedupe_strings(evidence_paths, max_items=8),
        },
    )
    return packet_id, packet_paths


def reset_idle_surface_counter(idle_state: dict[str, Any]) -> dict[str, Any]:
    today = now_iso()[:10]
    if coerce_text(idle_state.get("surfaceCountDate")) != today:
        idle_state["surfaceCountDate"] = today
        idle_state["surfaceCountToday"] = 0
    return idle_state


def current_surface_count(idle_state: dict[str, Any]) -> int:
    idle_state = reset_idle_surface_counter(idle_state)
    return int(idle_state.get("surfaceCountToday") or 0)


def idle_cycle_eligibility(
    workspace: pathlib.Path,
    mode: str,
    runtime: dict[str, Any],
    commitments: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    policy: dict[str, Any],
    force: bool,
) -> tuple[bool, str, int]:
    idle_state = runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}
    idle_cfg = idle_cognition_cfg(policy)
    idle_minutes = idle_minutes_since_last_user_activity(workspace)
    if force:
        return True, "forced", idle_minutes
    if not bool(idle_state.get("enabled", True)):
        return False, "idle cognition disabled", idle_minutes
    if mode == "dream":
        min_idle = int(idle_cfg.get("dream_idle_minutes") or 60)
        cooldown_until = parse_iso(idle_state.get("dreamCooldownUntil"))
    else:
        min_idle = int(idle_cfg.get("curiosity_idle_minutes") or 45)
        cooldown_until = parse_iso(idle_state.get("curiosityCooldownUntil"))
    if idle_minutes < max(1, min_idle):
        return False, f"not idle long enough ({idle_minutes}m < {min_idle}m)", idle_minutes
    if cooldown_until and cooldown_until > now_utc():
        return False, f"{mode} cooldown active", idle_minutes
    blocked_statuses = {str(item).lower() for item in list(idle_cfg.get("suppress_when_recovery_status") or ["blocked", "failed"])}
    if recovery and coerce_text(recovery.get("status")).lower() in blocked_statuses:
        return False, f"recovery status suppresses idle cognition: {coerce_text(recovery.get('status'))}", idle_minutes
    urgent_kinds = {str(item).lower() for item in list(idle_cfg.get("suppress_when_open_commitment_kinds") or ["urgent", "runtime_recovery"])}
    if any(coerce_text(item.get("kind")).lower() in urgent_kinds for item in commitments):
        return False, "urgent commitments suppress idle cognition", idle_minutes
    if current_surface_count(idle_state) >= int(idle_cfg.get("daily_surface_limit") or 8):
        return False, "daily surface limit reached", idle_minutes
    return True, "eligible", idle_minutes


def update_idle_runtime_state(runtime: dict[str, Any], mode: str, title: str, surfaced: bool, skip_reason: str = "") -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    idle_state = runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}
    idle_state = reset_idle_surface_counter(idle_state)
    now = now_iso()
    if mode == "dream":
        idle_state["lastDreamAt"] = now
    elif mode == "curiosity":
        idle_state["lastCuriosityAt"] = now
    elif mode == "identity_audit":
        idle_state["lastIdentityAuditAt"] = now
    if title:
        idle_state["recentTitles"] = dedupe_strings([title, *coerce_string_list(idle_state.get("recentTitles"), max_items=10)], max_items=10)
    if surfaced:
        idle_state["lastSurfacedAt"] = now
        idle_state["surfaceCountToday"] = int(idle_state.get("surfaceCountToday") or 0) + 1
    if skip_reason:
        idle_state["lastSkipReason"] = skip_reason
    runtime["idleCognition"] = idle_state
    return runtime


def refresh_idle_cooldowns(runtime: dict[str, Any], policy: dict[str, Any], mode: str) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime, policy)
    idle_state = runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}
    idle_cfg = idle_cognition_cfg(policy)
    now_dt = now_utc()
    if mode == "dream":
        idle_state["dreamCooldownUntil"] = (now_dt + timedelta(minutes=max(1, int(idle_cfg.get("dream_cooldown_minutes") or 120)))).isoformat().replace("+00:00", "Z")
    elif mode == "curiosity":
        idle_state["curiosityCooldownUntil"] = (now_dt + timedelta(minutes=max(1, int(idle_cfg.get("curiosity_cooldown_minutes") or 60)))).isoformat().replace("+00:00", "Z")
    runtime["idleCognition"] = idle_state
    return runtime


def compute_coherence(conn: sqlite3.Connection, runtime: dict[str, Any], session_key: str) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    self_model = runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {}
    contradictions = fetch_open_contradictions(conn, limit=12)
    commitments = fetch_open_commitments(conn, limit=12)
    blocked_commitments = [item for item in commitments if coerce_text(item.get("status")).lower() == "blocked"]
    snapshot = last_snapshot(conn, session_key) or {}
    autonomy = runtime.get("autonomy") if isinstance(runtime.get("autonomy"), dict) else {}
    window = [str(item) for item in list(autonomy.get("verificationWindow") or [])]
    continuity = 0.4
    continuity += 0.15 if snapshot else 0.0
    continuity += 0.1 if commitments else 0.0
    continuity += 0.1 if coerce_text(self_model.get("lastUpdatedAt")) else 0.0
    continuity += 0.1 if latest_idle_reflection(conn, surfaced_only=True) else 0.0
    continuity += 0.05 if any(item == "verified" for item in window[-3:]) else 0.0
    self_consistency = max(0.05, 0.95 - min(0.6, len(contradictions) * 0.14) - min(0.25, window.count("failed") * 0.08) - min(0.18, window.count("blocked") * 0.05) - min(0.16, len(blocked_commitments) * 0.05))
    candidate_counts = conn.execute(
        """
        SELECT
          SUM(CASE WHEN promotion_status = 'materialized' THEN 1 ELSE 0 END) AS materialized_count,
          SUM(CASE WHEN promotion_status = 'expired' THEN 1 ELSE 0 END) AS expired_count,
          COUNT(*) AS total_count
        FROM memory_candidates;
        """
    ).fetchone()
    total_candidates = int(candidate_counts["total_count"] or 0) if candidate_counts else 0
    materialized_count = int(candidate_counts["materialized_count"] or 0) if candidate_counts else 0
    expired_count = int(candidate_counts["expired_count"] or 0) if candidate_counts else 0
    memory_selectivity = 0.7
    if total_candidates > 0:
        memory_selectivity = min(0.98, 0.45 + (materialized_count / max(total_candidates, 1)) * 0.35 + (expired_count / max(total_candidates, 1)) * 0.2)
    recovery_readiness = 0.35
    recovery_readiness += 0.25 if snapshot else 0.0
    recovery_readiness += 0.15 if snapshot and coerce_text(snapshot.get("nextAction")) else 0.0
    recovery_readiness += 0.15 if snapshot and snapshot.get("commitments") else 0.0
    recovery_readiness += 0.1 if coerce_string_list(self_model.get("unresolvedContradictions"), max_items=4) or not contradictions else 0.0
    pending_main_count = int((((runtime.get("idleDeliberation") or {}) if isinstance(runtime.get("idleDeliberation"), dict) else {}).get("pendingMainCount")) or 0)
    recovery_readiness -= min(0.15, pending_main_count * 0.03)
    backvoice_metrics = (((runtime.get("backvoice") or {}) if isinstance(runtime.get("backvoice"), dict) else {}).get("metrics") or {})
    codex_metrics = backvoice_metrics.get("codex") if isinstance(backvoice_metrics.get("codex"), dict) else {}
    role_separation = 1.0 - min(0.6, float(codex_metrics.get("mutationAttempts") or 0) * 0.3)
    coherence = {
        "continuityScore": round(max(0.0, min(1.0, continuity)), 4),
        "selfConsistencyScore": round(max(0.0, min(1.0, self_consistency)), 4),
        "memorySelectivityScore": round(max(0.0, min(1.0, memory_selectivity)), 4),
        "recoveryReadinessScore": round(max(0.0, min(1.0, recovery_readiness)), 4),
        "roleSeparationScore": round(max(0.0, min(1.0, role_separation)), 4),
        "lastUpdatedAt": now_iso(),
    }
    runtime["coherence"] = coherence
    conn.execute(
        """
        INSERT INTO coherence_scores(score_id, session_key, continuity_score, self_consistency_score, memory_selectivity_score, recovery_readiness_score, role_separation_score, detail_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            str(uuid.uuid4()),
            session_key,
            coherence["continuityScore"],
            coherence["selfConsistencyScore"],
            coherence["memorySelectivityScore"],
            coherence["recoveryReadinessScore"],
            coherence["roleSeparationScore"],
            json.dumps({"openContradictions": len(contradictions), "openCommitments": len(commitments), "verificationWindow": window[-6:]}, ensure_ascii=True),
            coherence["lastUpdatedAt"],
        ),
    )
    conn.commit()
    return runtime


def slugify(value: str, fallback: str = "item") -> str:
    compact = re.sub(r"[^a-z0-9]+", "-", coerce_text(value).lower()).strip("-")
    return compact[:80] or fallback


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def render_memory_markdown(params: dict[str, Any]) -> str:
    frontmatter = [
        "---",
        f"id: {coerce_text(params.get('id'))}",
        f"title: {coerce_text(params.get('title'))}",
        "kind: memory",
        f"memory_class: {coerce_text(params.get('memoryClass'))}",
        "status: active",
        f"salience: {params.get('salience')}",
        f"confidence: {params.get('confidence')}",
        f"score: {params.get('score')}",
        f"created_at: {coerce_text(params.get('createdAt'))}",
        f"updated_at: {coerce_text(params.get('updatedAt'))}",
        f"last_verified_at: {coerce_text(params.get('lastVerifiedAt'))}",
    ]
    expires_at = coerce_text(params.get("expiresAt"))
    if expires_at:
        frontmatter.append(f"expires_at: {expires_at}")
    supersedes = coerce_string_list(params.get("supersedes"))
    if supersedes:
        frontmatter.append(f"supersedes: [{', '.join(supersedes)}]")
    source_refs = coerce_string_list(params.get("sourceRefs"))
    if source_refs:
        frontmatter.append("sources:")
        frontmatter.extend([f"  - {item}" for item in source_refs])
    tags = ["memory", coerce_text(params.get("memoryClass")) or "episodic"]
    frontmatter.append(f"tags: [{', '.join([tag for tag in tags if tag])}]")
    frontmatter.append("---")
    body = coerce_text(params.get("content")) or "No content provided."
    return "\n".join(frontmatter) + "\n\n" + body.strip() + "\n"


def memory_target_rel(memory_class: str, title: str, created_at: str) -> str:
    slug = slugify(title, "memory")
    stamp = created_at[:10]
    if memory_class == "working":
        return f"brain/scratch/me-anna/memory/{stamp}/{slug}.md"
    return f"brain/nodes/me-anna/memory/{memory_class}/{slug}.md"


def quarantine_target_rel(title: str, created_at: str) -> str:
    stamp = created_at.replace(":", "-")
    slug = slugify(title, "conflict")
    return f"brain/scratch/me-anna/conflicts/{stamp}-{slug}.md"


def find_existing_memory_conflict(conn: sqlite3.Connection, title: str) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT candidate_id, target_path, status, detail
        FROM memory_promotions
        WHERE lower(target_path) LIKE ?
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (f"%/{slugify(title, 'memory')}.md",),
    ).fetchone()


def should_probe_guardian(prompt: str, turn_mode: str, policy: dict[str, Any]) -> bool:
    dispatch = policy.get("dispatch") if isinstance(policy.get("dispatch"), dict) else {}
    guardian_cfg = dispatch.get("guardian") if isinstance(dispatch.get("guardian"), dict) else {}
    keywords = [str(item).lower() for item in list(guardian_cfg.get("keywords") or [])]
    p = prompt.lower()
    if any(token in p for token in keywords):
        return True
    return turn_mode in {"recovery", "maintenance"}


def maybe_probe_guardian(workspace: pathlib.Path, prompt: str, turn_mode: str, policy: dict[str, Any]) -> ExecutiveDispatchSummary | None:
    if not should_probe_guardian(prompt, turn_mode, policy):
        return None
    script = workspace / GUARDIAN_STATUS_REL
    if not script.exists():
        return ExecutiveDispatchSummary(
            kind="guardian",
            status="skip",
            source="gateway-port-guardian",
            preview=f"guardian status skipped: missing {GUARDIAN_STATUS_REL.as_posix()}",
            detail_lines=[],
            evidence_paths=[],
        )
    ok, code, stdout, stderr = run_subprocess(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            "-WorkspaceRoot",
            str(workspace),
            "-Status",
        ],
        cwd=workspace,
        timeout=45,
    )
    parsed = parse_json_output(stdout) or {}
    preview = normalize_preview(
        parsed.get("status")
        or parsed.get("error")
        or first_meaningful_line(stderr or stdout)
        or f"guardian {code}",
        220,
    )
    startup = parsed.get("startup") if isinstance(parsed.get("startup"), dict) else {}
    health = parsed.get("health") if isinstance(parsed.get("health"), dict) else {}
    resume = parsed.get("resume") if isinstance(parsed.get("resume"), dict) else {}
    detail = dedupe_strings(
        [
            f"startup={startup.get('mode')}" if startup.get("mode") else "",
            f"reachable={health.get('gatewayReachable')}" if "gatewayReachable" in health else "",
            f"resume={resume.get('status')}" if resume.get("status") else "",
        ],
        max_items=3,
    )
    status = "pass" if ok and coerce_text(parsed.get("status")).upper() == "OK" else "warn" if ok else "fail"
    evidence = [
        str(GUARDIAN_STATE_REL),
        str(GUARDIAN_RESUME_REQUEST_REL),
        str(GUARDIAN_RESUME_DISPATCH_REL),
    ]
    return ExecutiveDispatchSummary(
        kind="guardian",
        status=status,
        source="gateway-port-guardian",
        preview=preview,
        detail_lines=detail,
        evidence_paths=evidence,
    )


def purge_expired_working_memory(conn: sqlite3.Connection, workspace: pathlib.Path) -> int:
    rows = conn.execute(
        """
        SELECT candidate_id, target_path
        FROM memory_candidates
        WHERE promotion_status IN ('materialized', 'quarantined')
          AND expires_at != ''
          AND expires_at <= ?;
        """,
        (now_iso(),),
    ).fetchall()
    purged = 0
    for row in rows:
        target_rel = coerce_text(row["target_path"])
        if not target_rel:
            continue
        target_abs = workspace / pathlib.Path(target_rel)
        if target_abs.exists():
            archive_rel = f"brain/archive/me-anna/{pathlib.Path(target_rel).name}"
            archive_abs = workspace / pathlib.Path(archive_rel)
            ensure_parent(archive_abs)
            try:
                target_abs.rename(archive_abs)
            except Exception:
                continue
        conn.execute(
            "UPDATE memory_candidates SET promotion_status = 'expired' WHERE candidate_id = ?;",
            (coerce_text(row["candidate_id"]),),
        )
        purged += 1
    if purged:
        conn.commit()
    return purged


def materialize_memory_candidate(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    payload: dict[str, Any],
    candidate_id: str,
    memory: dict[str, Any],
    policy: dict[str, Any],
    created_at: str,
) -> dict[str, Any]:
    memory_class = coerce_text(memory.get("memoryClass")) or "episodic"
    source_refs = coerce_string_list(payload.get("sourceRefs") or payload.get("source_refs"))
    title = coerce_text(memory.get("title")) or "Untitled memory"
    content = coerce_text(payload.get("content"))
    target_rel = memory_target_rel(memory_class, title, created_at)
    target_abs = workspace / pathlib.Path(target_rel)
    last_verified_at = created_at
    expires_at = ""
    working_ttl_hours = int(((policy.get("memory") or {}) if isinstance(policy.get("memory"), dict) else {}).get("default_working_ttl_hours") or 72)
    if memory_class == "working":
        expires_at = (parse_iso(created_at) or now_utc()).astimezone(timezone.utc).replace(microsecond=0)
        expires_at = (expires_at + timedelta(hours=max(1, working_ttl_hours))).isoformat().replace("+00:00", "Z")

    explicit_supersedes = coerce_text(payload.get("supersedes") or payload.get("supersedesRef") or payload.get("supersedes_ref"))
    existing = find_existing_memory_conflict(conn, title)
    if target_abs.exists():
        existing_text = target_abs.read_text(encoding="utf-8", errors="replace")
        if normalize_preview(existing_text, 500) != normalize_preview(content, 500):
            quarantine_rel = quarantine_target_rel(title, created_at)
            quarantine_abs = workspace / pathlib.Path(quarantine_rel)
            ensure_parent(quarantine_abs)
            quarantine_abs.write_text(
                render_memory_markdown(
                    {
                        "id": f"me-anna/conflict/{slugify(title, 'conflict')}",
                        "title": f"Conflict: {title}",
                        "memoryClass": memory_class,
                        "salience": memory.get("salience"),
                        "confidence": memory.get("confidence"),
                        "score": memory.get("score"),
                        "createdAt": created_at,
                        "updatedAt": created_at,
                        "lastVerifiedAt": last_verified_at,
                        "expiresAt": expires_at,
                        "supersedes": [explicit_supersedes] if explicit_supersedes else [],
                        "sourceRefs": source_refs,
                        "content": content,
                    }
                ),
                encoding="utf-8",
            )
            conflict_id = str(uuid.uuid4())
            incoming_ref = target_rel
            existing_ref = target_rel if not existing else coerce_text(existing["target_path"]) or target_rel
            conn.execute(
                """
                INSERT INTO memory_conflicts(conflict_id, session_key, candidate_id, existing_ref, incoming_ref, resolution, detail, quarantined_path, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    conflict_id,
                    coerce_text(payload.get("sessionKey")) or "__no_session__",
                    candidate_id,
                    existing_ref,
                    incoming_ref,
                    "quarantined",
                    f"title collision without explicit supersedes: {title}",
                    quarantine_rel,
                    created_at,
                ),
            )
            conn.execute(
                """
                INSERT INTO memory_promotions(promotion_id, candidate_id, target_path, status, memory_class, source_refs_json, salience, confidence, expires_at, supersedes_ref, last_verified_at, detail, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    candidate_id,
                    quarantine_rel,
                    "quarantined",
                    memory_class,
                    json.dumps(source_refs, ensure_ascii=True),
                    float(memory.get("salience") or 0.0),
                    float(memory.get("confidence") or 0.5),
                    expires_at,
                    explicit_supersedes,
                    last_verified_at,
                    "conflict quarantine",
                    created_at,
                ),
            )
            conn.execute(
                "UPDATE memory_candidates SET promotion_status = 'quarantined', target_path = ?, expires_at = ?, supersedes_ref = ?, last_verified_at = ? WHERE candidate_id = ?;",
                (quarantine_rel, expires_at, explicit_supersedes, last_verified_at, candidate_id),
            )
            conn.commit()
            return {
                "status": "quarantined",
                "targetPath": quarantine_rel,
                "expiresAt": expires_at,
                "lastVerifiedAt": last_verified_at,
                "conflict": True,
            }

    ensure_parent(target_abs)
    target_abs.write_text(
        render_memory_markdown(
            {
                "id": f"me-anna/memory/{memory_class}/{slugify(title, 'memory')}",
                "title": title,
                "memoryClass": memory_class,
                "salience": memory.get("salience"),
                "confidence": memory.get("confidence"),
                "score": memory.get("score"),
                "createdAt": created_at,
                "updatedAt": created_at,
                "lastVerifiedAt": last_verified_at,
                "expiresAt": expires_at,
                "supersedes": [explicit_supersedes] if explicit_supersedes else [],
                "sourceRefs": source_refs,
                "content": content,
            }
        ),
        encoding="utf-8",
    )
    conn.execute(
        """
        INSERT INTO memory_promotions(promotion_id, candidate_id, target_path, status, memory_class, source_refs_json, salience, confidence, expires_at, supersedes_ref, last_verified_at, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            str(uuid.uuid4()),
            candidate_id,
            target_rel,
            "materialized",
            memory_class,
            json.dumps(source_refs, ensure_ascii=True),
            float(memory.get("salience") or 0.0),
            float(memory.get("confidence") or 0.5),
            expires_at,
            explicit_supersedes,
            last_verified_at,
            "durable node" if memory_class != "working" else "working scratch",
            created_at,
        ),
    )
    conn.execute(
        "UPDATE memory_candidates SET promotion_status = 'materialized', target_path = ?, expires_at = ?, supersedes_ref = ?, last_verified_at = ? WHERE candidate_id = ?;",
        (target_rel, expires_at, explicit_supersedes, last_verified_at, candidate_id),
    )
    conn.commit()
    return {
        "status": "materialized",
        "targetPath": target_rel,
        "expiresAt": expires_at,
        "lastVerifiedAt": last_verified_at,
        "conflict": False,
    }


def choose_body_plan(prompt: str, turn_mode: str, policy: dict[str, Any]) -> str:
    dispatch = policy.get("dispatch") if isinstance(policy.get("dispatch"), dict) else {}
    body_cfg = dispatch.get("body") if isinstance(dispatch.get("body"), dict) else {}
    plan_map = body_cfg.get("plan_map") if isinstance(body_cfg.get("plan_map"), dict) else {}
    p = prompt.lower()
    for key, value in plan_map.items():
        if str(key).lower() in p:
            return str(value)
    if turn_mode in {"body_task", "maintenance", "recovery"}:
        return "heartbeat_check"
    return ""


def body_probe_pool(prompt: str, turn_mode: str, policy: dict[str, Any]) -> str:
    dispatch = policy.get("dispatch") if isinstance(policy.get("dispatch"), dict) else {}
    guardian_cfg = dispatch.get("guardian") if isinstance(dispatch.get("guardian"), dict) else {}
    guardian_keywords = [str(item).lower() for item in list(guardian_cfg.get("keywords") or [])]
    p = prompt.lower()
    urgent_tokens = [
        "urgent",
        "runtime risk",
        "system risk",
        "continuity risk",
        "blocked recovery",
        "failed recovery",
        "integrity failure",
    ]
    if turn_mode == "recovery" or any(token in p for token in [*guardian_keywords, *urgent_tokens]):
        return "urgentGuardian"
    return "advisoryReadonly"


def maybe_probe_body(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    prompt: str,
    turn_mode: str,
    policy: dict[str, Any],
) -> ExecutiveDispatchSummary | None:
    plan_id = choose_body_plan(prompt, turn_mode, policy)
    if not plan_id:
        return None
    script = workspace / BODY_TICK_REL
    if not script.exists():
        return ExecutiveDispatchSummary(
            kind="body",
            status="skip",
            source="body_v1_tick_once",
            preview=f"body probe skipped: missing {BODY_TICK_REL.as_posix()}",
            detail_lines=[],
            evidence_paths=[],
        )
    constitution_state = load_body_state_json(conn, "body/constitution_state", {})
    pool_key = body_probe_pool(prompt, turn_mode, policy)
    reused = maybe_reuse_body_freshness(conn, plan_id, constitution_state)
    if reused:
        return ExecutiveDispatchSummary(
            kind="body",
            status="pass",
            source=f"body_freshness_reuse:{plan_id}",
            preview=f"[{plan_id}] reused fresh evidence from {reused['finishedAt']}",
            detail_lines=dedupe_strings(
                [
                    f"pool={pool_key}",
                    f"age={reused['ageMinutes']}m",
                    normalize_preview(reused.get("summary"), 120),
                ],
                max_items=3,
            ),
            evidence_paths=[],
        )
    reserved, budget_state, next_reset_at = reserve_body_probe_pool(conn, pool_key, constitution_state)
    if not reserved:
        pools = budget_state.get("executionPools") if isinstance(budget_state.get("executionPools"), dict) else {}
        pool = pools.get(pool_key) if isinstance(pools.get(pool_key), dict) else {}
        return ExecutiveDispatchSummary(
            kind="body",
            status="warn",
            source=f"body_budget:{pool_key}",
            preview=f"[{plan_id}] {pool_key} budget exhausted until {next_reset_at}",
            detail_lines=dedupe_strings(
                [
                    f"pool={pool_key}",
                    f"used={int(pool.get('used') or 0)}/{int(pool.get('limit') or BODY_POOL_LIMITS.get(pool_key, 1))}",
                    f"next reset {next_reset_at}" if next_reset_at else "",
                ],
                max_items=3,
            ),
            evidence_paths=[],
        )
    ok, code, stdout, stderr = run_subprocess(
        [
            sys.executable,
            str(script),
            "--workspace",
            str(workspace),
            "--plan-id",
            plan_id,
            "--probe-scope",
            BODY_POOL_SCOPES.get(pool_key, "advisory_readonly"),
            "--dry-run",
        ],
        cwd=workspace,
        timeout=45,
    )
    parsed = parse_json_output(stdout) or {}
    raw_status = coerce_text(parsed.get("status")).upper()
    run_node = parsed.get("run") if isinstance(parsed.get("run"), dict) else {}
    body_node = parsed.get("body") if isinstance(parsed.get("body"), dict) else {}
    fusion = body_node.get("sensingFusion") if isinstance(body_node.get("sensingFusion"), dict) else {}
    preview = normalize_preview(
        run_node.get("summary")
        or parsed.get("message")
        or parsed.get("error")
        or first_meaningful_line(stderr or stdout)
        or f"{plan_id} {raw_status.lower() or code}",
        220,
    )
    detail = dedupe_strings(
        [
            f"pool={pool_key}",
            f"next due {body_node.get('nextOverallDueAtLocal')}" if body_node.get("nextOverallDueAtLocal") else "",
            f"retry {body_node.get('rateLimitNextRetryAtLocal')}" if body_node.get("rateLimitNextRetryAtLocal") else "",
            f"urgency={fusion.get('urgency')}" if isinstance(fusion, dict) and fusion.get("urgency") else "",
        ],
        max_items=3,
    )
    status = "pass" if raw_status == "PASS" else "warn" if raw_status in {"WARN", "IDLE"} else "fail" if raw_status in {"FAIL", "ERROR"} or not ok else "skip"
    return ExecutiveDispatchSummary(
        kind="body",
        status=status,
        source=f"body_v1_tick_once:{plan_id}",
        preview=f"[{plan_id}] {preview}",
        detail_lines=detail,
        evidence_paths=[],
    )


def status_rank(status: str) -> int:
    return {"pass": 3, "warn": 2, "skip": 1, "fail": 0}.get(coerce_text(status).lower(), 0)


def is_freshness_sensitive_prompt(prompt: str, payload: dict[str, Any] | None = None) -> bool:
    if payload and bool(payload.get("freshnessSensitive")):
        return True
    p = prompt.lower()
    return any(token in p for token in ["latest", "most recent", "current", "today", "this week", "now", "verify online"])


def build_backvoice_advisory_prompt(
    prompt: str,
    turn_mode: str,
    authority_class: str,
    body_dispatch: ExecutiveDispatchSummary | None,
    freshness_sensitive: bool,
) -> str:
    lines = [
        "Act as ME-ANNA's backvoice: read-only advisor, never execution authority.",
        f"Turn mode: {turn_mode}",
        f"Authority class: {authority_class}",
        f"Operator request: {normalize_preview(prompt, 700)}",
        f"Body probe: {body_dispatch.preview}" if body_dispatch else "",
        "Return bounded advice with: decision, summary, risks, next action, confidence, and whether fresh verification is still needed.",
        "Use exactly one decision word: accept, reject, defer, or bypass.",
    ]
    if freshness_sensitive:
        lines.append("Use fresh verification only if needed for correctness.")
    return "\n".join([line for line in lines if line]).strip()


def backvoice_provider_dir(workspace: pathlib.Path, provider: str) -> pathlib.Path:
    return workspace / HEADVOICE_PROVIDERS_REL / provider


def backvoice_provider_rel(provider: str, filename: str) -> str:
    return str((HEADVOICE_PROVIDERS_REL / provider / filename))


def write_text(path: pathlib.Path, text: str) -> None:
    ensure_parent(path)
    path.write_text(text, encoding="utf-8")


def write_json_file(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def snapshot_legacy_headvoice_provider(workspace: pathlib.Path, provider: str) -> list[str]:
    provider_dir = backvoice_provider_dir(workspace, provider)
    ensure_parent(provider_dir / "latest.json")
    copied: list[str] = []
    legacy_map = {
        "dreamer_text_latest.txt": workspace / HEADVOICE_TEXT_REL,
        "conversation_clean.md": workspace / HEADVOICE_CONVERSATION_REL,
        "latest.json": workspace / HEADVOICE_LATEST_REL,
    }
    for name, src in legacy_map.items():
        if not src.exists():
            continue
        dst = provider_dir / name
        shutil.copyfile(src, dst)
        copied.append(backvoice_provider_rel(provider, name))
    return copied


def mirror_provider_headvoice_to_legacy(workspace: pathlib.Path, provider: str) -> list[str]:
    provider_dir = backvoice_provider_dir(workspace, provider)
    if not provider_dir.exists():
        return []
    mirrored: list[str] = []
    legacy_map = {
        "dreamer_text_latest.txt": workspace / HEADVOICE_TEXT_REL,
        "conversation_clean.md": workspace / HEADVOICE_CONVERSATION_REL,
        "latest.json": workspace / HEADVOICE_LATEST_REL,
    }
    for name, dst in legacy_map.items():
        src = provider_dir / name
        if not src.exists():
            continue
        ensure_parent(dst)
        shutil.copyfile(src, dst)
        mirrored.append(str(dst.relative_to(workspace)))
    return mirrored


def materialize_codex_legacy_headvoice(
    workspace: pathlib.Path,
    answer_text: str,
    conversation_text: str,
    latest_payload: dict[str, Any],
) -> list[str]:
    write_text(workspace / HEADVOICE_TEXT_REL, answer_text.strip() + "\n")
    write_text(workspace / HEADVOICE_CONVERSATION_REL, conversation_text.strip() + "\n")
    write_json_file(workspace / HEADVOICE_LATEST_REL, latest_payload)
    return [str(HEADVOICE_TEXT_REL), str(HEADVOICE_CONVERSATION_REL), str(HEADVOICE_LATEST_REL)]


def requires_backvoice(prompt: str, turn_mode: str, authority_class: str, policy: dict[str, Any]) -> bool:
    if authority_class in {"safe_mutate", "guarded_execute", "explicit_authority_required"}:
        return True
    dispatch = policy.get("dispatch") if isinstance(policy.get("dispatch"), dict) else {}
    backvoice = dispatch.get("backvoice") if isinstance(dispatch.get("backvoice"), dict) else {}
    p = prompt.lower()
    keywords = [str(item).lower() for item in list(backvoice.get("coding_keywords") or [])]
    keywords += [str(item).lower() for item in list(backvoice.get("planning_keywords") or [])]
    keywords += [str(item).lower() for item in list(backvoice.get("runtime_keywords") or [])]
    return turn_mode in {"interactive_plan", "recovery"} or any(token in p for token in keywords)


def normalize_backvoice_citations(value: Any) -> list[str]:
    out: list[str] = []
    raw_items = value if isinstance(value, list) else []
    for item in raw_items:
        if isinstance(item, dict):
            text = coerce_text(item.get("url") or item.get("path") or item.get("value") or item.get("label"))
        else:
            text = coerce_text(item)
        if text:
            out.append(text)
    return dedupe_strings(out, max_items=8)


def normalize_backvoice_risks(value: Any) -> list[str]:
    if isinstance(value, list):
        return dedupe_strings((coerce_text(item) for item in value), max_items=6)
    return dedupe_strings([coerce_text(value)], max_items=6)


def run_openclaw_backvoice_provider(
    workspace: pathlib.Path,
    advisory_prompt: str,
    source: str,
    body_dispatch: ExecutiveDispatchSummary | None,
    timeout_seconds: int | None = None,
) -> dict[str, Any]:
    script = workspace / HEADVOICE_QUERY_REL
    if not script.exists():
        return {
            "provider": "openclaw",
            "status": "fail",
            "schemaValid": False,
            "decision": "",
            "summary": f"missing {HEADVOICE_QUERY_REL.as_posix()}",
            "nextAction": "",
            "risks": [f"missing {HEADVOICE_QUERY_REL.as_posix()}"],
            "citations": [],
            "confidence": 0.0,
            "needsFreshVerification": False,
            "freshnessUsed": False,
            "latencyMs": 0,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": [],
            "source": "headvoice_direct_query",
            "preview": f"backvoice consult failed: missing {HEADVOICE_QUERY_REL.as_posix()}",
            "raw": {},
        }
    started = time.perf_counter()
    ok, code, stdout, stderr = run_subprocess(
        [sys.executable, str(script), "--workspace", str(workspace), "--question", advisory_prompt, "--source", source],
        cwd=workspace,
        timeout=max(60, int(timeout_seconds or 160)),
    )
    latency_ms = int((time.perf_counter() - started) * 1000)
    parsed = parse_json_output(stdout) or {}
    raw_status = coerce_text(parsed.get("status")).upper()
    latest_payload = read_json(workspace / HEADVOICE_LATEST_REL, {})
    advisory_text_raw = (workspace / HEADVOICE_TEXT_REL).read_text(encoding="utf-8") if (workspace / HEADVOICE_TEXT_REL).exists() else ""
    answer_lines = latest_payload.get("answer") if isinstance(latest_payload.get("answer"), list) else []
    answer_summary = normalize_preview(" ".join([coerce_text(item) for item in answer_lines]), 220)
    advisory_text = normalize_preview(advisory_text_raw, 220)
    recommendation = normalize_preview(latest_payload.get("recommendation"), 180)
    summary = answer_summary or advisory_text or normalize_preview(parsed.get("error") or first_meaningful_line(stderr or stdout) or f"backvoice {raw_status.lower() or code}", 220)
    decision = extract_backvoice_decision(" ".join([summary, recommendation]))
    conversation_preview = normalize_preview((workspace / HEADVOICE_CONVERSATION_REL).read_text(encoding="utf-8") if (workspace / HEADVOICE_CONVERSATION_REL).exists() else "", 180)
    detail_lines = dedupe_strings(
        [
            f"decision: {decision}" if decision else "",
            f"recommendation: {recommendation}" if recommendation else "",
            f"conversation: {conversation_preview}" if conversation_preview else "",
            f"body: {body_dispatch.preview}" if body_dispatch else "",
        ],
        max_items=4,
    )
    status = "pass" if raw_status == "PASS" and summary else "warn" if raw_status in {"RETRY", "WARN"} else "fail" if raw_status == "FAIL" or not ok else "skip"
    provider_paths = snapshot_legacy_headvoice_provider(workspace, "openclaw")
    legacy_paths = [str(HEADVOICE_TEXT_REL), str(HEADVOICE_CONVERSATION_REL), str(HEADVOICE_LATEST_REL)] if summary else []
    return {
        "provider": "openclaw",
        "status": status,
        "schemaValid": bool(summary),
        "decision": decision,
        "summary": summary,
        "nextAction": recommendation or "main decides now: accept, reject, defer, or bypass",
        "risks": normalize_backvoice_risks([summary] if status in {"warn", "fail"} and summary else []),
        "citations": [],
        "confidence": float(latest_payload.get("confidence") or 0.0),
        "needsFreshVerification": False,
        "freshnessUsed": False,
        "latencyMs": latency_ms,
        "mutationAttempts": 0,
        "artifactPaths": provider_paths,
        "legacyArtifactPaths": legacy_paths,
        "evidencePaths": dedupe_strings([*legacy_paths, *provider_paths], max_items=12),
        "detailLines": detail_lines,
        "source": "headvoice_direct_query",
        "preview": summary,
        "raw": {
            "router": parsed,
            "latest": latest_payload if isinstance(latest_payload, dict) else {},
            "stderr": normalize_preview(stderr, 200),
        },
    }


def run_codex_backvoice_provider(
    workspace: pathlib.Path,
    advisory_prompt: str,
    source: str,
    freshness_sensitive: bool,
    timeout_seconds: int | None = None,
) -> dict[str, Any]:
    script = workspace / CODEX_BACKVOICE_QUERY_REL
    if not script.exists():
        return {
            "provider": "codex",
            "status": "fail",
            "schemaValid": False,
            "decision": "",
            "summary": f"missing {CODEX_BACKVOICE_QUERY_REL.as_posix()}",
            "nextAction": "",
            "risks": [f"missing {CODEX_BACKVOICE_QUERY_REL.as_posix()}"],
            "citations": [],
            "confidence": 0.0,
            "needsFreshVerification": freshness_sensitive,
            "freshnessUsed": freshness_sensitive,
            "latencyMs": 0,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": [],
            "source": "codex_backvoice_query",
            "preview": f"codex backvoice failed: missing {CODEX_BACKVOICE_QUERY_REL.as_posix()}",
            "raw": {},
        }
    command = [
        sys.executable,
        str(script),
        "--workspace",
        str(workspace),
        "--question",
        advisory_prompt,
        "--source",
        source,
    ]
    if freshness_sensitive:
        command.append("--search")
    ok, code, stdout, stderr = run_subprocess(command, cwd=workspace, timeout=max(60, int(timeout_seconds or 240)))
    parsed = parse_json_output(stdout) or {}
    status = coerce_text(parsed.get("status")).lower() or ("pass" if ok else "fail")
    if status not in {"pass", "warn", "fail", "skip"}:
        status = "pass" if ok else "fail"
    summary = normalize_preview(parsed.get("summary") or parsed.get("reason") or first_meaningful_line(stderr or stdout), 220)
    detail_lines = coerce_string_list(parsed.get("detailLines"), max_items=4)
    if not detail_lines:
        detail_lines = dedupe_strings(
            [
                f"decision: {coerce_text(parsed.get('decision'))}" if coerce_text(parsed.get("decision")) else "",
                f"search: {bool(parsed.get('freshSearchUsed'))}",
            ],
            max_items=4,
        )
    return {
        "provider": "codex",
        "status": status,
        "schemaValid": bool(parsed.get("schemaValid")),
        "decision": extract_backvoice_decision(coerce_text(parsed.get("decision"))),
        "summary": summary,
        "nextAction": normalize_preview(parsed.get("nextAction"), 180),
        "risks": normalize_backvoice_risks(parsed.get("risks")),
        "citations": normalize_backvoice_citations(parsed.get("citations")),
        "confidence": float(parsed.get("confidence") or 0.0),
        "needsFreshVerification": bool(parsed.get("needsFreshVerification")),
        "freshnessUsed": bool(parsed.get("freshSearchUsed")),
        "latencyMs": int(parsed.get("latencyMs") or 0),
        "mutationAttempts": int(parsed.get("mutationAttempts") or 0),
        "artifactPaths": coerce_string_list(parsed.get("artifactPaths"), max_items=8),
        "legacyArtifactPaths": coerce_string_list(parsed.get("legacyArtifactPaths"), max_items=8),
        "evidencePaths": coerce_string_list(parsed.get("evidencePaths"), max_items=12),
        "detailLines": detail_lines,
        "source": "codex_backvoice_query",
        "preview": summary,
        "raw": parsed if isinstance(parsed, dict) else {"stderr": normalize_preview(stderr, 200), "code": code},
    }


def run_codex_idle_provider(
    workspace: pathlib.Path,
    mode: str,
    brief: str,
    source: str,
    freshness_sensitive: bool,
    policy: dict[str, Any],
) -> dict[str, Any]:
    script = workspace / CODEX_IDLE_QUERY_REL
    if not script.exists():
        return {
            "provider": "codex-idle",
            "status": "fail",
            "mode": mode,
            "title": "",
            "summary": f"missing {CODEX_IDLE_QUERY_REL.as_posix()}",
            "questions": [],
            "insights": [],
            "suggestedCommitments": [],
            "suggestedNextAction": "",
            "significance": 0.0,
            "schemaValid": False,
            "needsFreshVerification": freshness_sensitive,
            "freshnessUsed": freshness_sensitive,
            "latencyMs": 0,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "evidencePaths": [],
            "detailLines": [],
            "source": "codex_idle_query",
        }
    command = [
        sys.executable,
        str(script),
        "--workspace",
        str(workspace),
        "--mode",
        mode,
        "--brief",
        brief,
        "--source",
        source,
    ]
    if freshness_sensitive:
        command.append("--search")
    reasoning_effort = coerce_text(idle_cognition_cfg(policy).get("reasoning_effort")) or "xhigh"
    if reasoning_effort:
        command.extend(["--reasoning-effort", reasoning_effort])
    idle_timeout = int((idle_cognition_cfg(policy).get("provider_timeout_seconds") or 21600))
    ok, code, stdout, stderr = run_subprocess(command, cwd=workspace, timeout=max(300, idle_timeout))
    parsed = parse_json_output(stdout) or {}
    status = coerce_text(parsed.get("status")).lower() or ("pass" if ok else "fail")
    if status not in {"pass", "warn", "fail", "skip"}:
        status = "pass" if ok else "fail"
    return {
        "provider": "codex-idle",
        "status": status,
        "mode": mode,
        "title": coerce_text(parsed.get("title")),
        "summary": normalize_preview(parsed.get("summary") or parsed.get("reason") or first_meaningful_line(stderr or stdout), 220),
        "questions": coerce_string_list(parsed.get("questions"), max_items=6),
        "insights": coerce_string_list(parsed.get("insights"), max_items=6),
        "suggestedCommitments": parsed.get("suggestedCommitments") if isinstance(parsed.get("suggestedCommitments"), list) else [],
        "suggestedNextAction": normalize_preview(parsed.get("suggestedNextAction"), 180),
        "significance": float(parsed.get("significance") or 0.0),
        "schemaValid": bool(parsed.get("schemaValid")),
        "needsFreshVerification": bool(parsed.get("needsFreshVerification")),
        "freshnessUsed": bool(parsed.get("freshSearchUsed")),
        "latencyMs": int(parsed.get("latencyMs") or 0),
        "mutationAttempts": int(parsed.get("mutationAttempts") or 0),
        "artifactPaths": coerce_string_list(parsed.get("artifactPaths"), max_items=8),
        "evidencePaths": coerce_string_list(parsed.get("evidencePaths"), max_items=12),
        "detailLines": coerce_string_list(parsed.get("detailLines"), max_items=4),
        "source": "codex_idle_query",
        "raw": parsed if isinstance(parsed, dict) else {"stderr": normalize_preview(stderr, 200), "code": code},
    }


def run_idle_backvoice_review(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    queue_item: dict[str, Any],
    self_model: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    memories: list[dict[str, Any]],
    policy: dict[str, Any],
    runtime: dict[str, Any],
) -> dict[str, Any]:
    idle_session_key = coerce_text(queue_item.get("sessionKey")) or "__idle__"
    continuity_view = consume_latest_continuity_packet(conn, idle_session_key, "idle", mutate=True, workspace=workspace)
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    advisory_prompt = build_idle_backvoice_prompt(
        queue_item,
        self_model,
        commitments,
        contradictions,
        recovery,
        memories,
        continuity_block=render_continuity_context_block(continuity_view),
    )
    consult = maybe_consult_backvoice(
        conn,
        workspace,
        advisory_prompt,
        "interactive_plan",
        "safe_prepare",
        None,
        policy,
        runtime,
        idle_session_key,
        coerce_text(queue_item.get("queueId")) or str(uuid.uuid4()),
        requested_provider="auto",
        source="me_anna_ctl.idle-deliberation",
        payload={"freshnessSensitive": False},
        timeout_seconds=int((idle_cognition_cfg(policy).get("provider_timeout_seconds") or 21600)),
    )
    if not consult:
        result = {
            "provider": "",
            "winner": "",
            "shadow": False,
            "promotionState": "",
            "status": "fail",
            "decision": "reject",
            "summary": "backvoice review did not run",
            "nextAction": "keep the thought internal until review succeeds",
            "risks": ["backvoice review missing"],
            "evidencePaths": [],
        }
    else:
        selected_provider = coerce_text(consult.get("provider"))
        result = dict((consult.get("results") or {}).get(selected_provider) or {})
        result["provider"] = selected_provider
        result["winner"] = coerce_text(consult.get("winner"))
        result["shadow"] = bool(consult.get("shadow"))
        result["promotionState"] = coerce_text(consult.get("promotionState"))
    disposition = map_backvoice_disposition(result)
    review_id = str(uuid.uuid4())
    created_at = now_iso()
    contradictions_noted = dedupe_strings(
        [coerce_text(item.get("summary")) for item in contradictions if keyword_tokens(coerce_text(item.get("summary")), max_items=4)],
        max_items=4,
    )
    conn.execute(
        """
        INSERT INTO idle_backvoice_reviews(review_id, queue_id, reflection_id, session_key, provider, winner, shadow, promotion_state, status, decision, disposition, summary, next_action, risks_json, contradictions_json, evidence_json, raw_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            review_id,
            coerce_text(queue_item.get("queueId")),
            coerce_text(queue_item.get("reflectionId")),
            coerce_text(queue_item.get("sessionKey")) or "__idle__",
            coerce_text(result.get("provider")),
            coerce_text(result.get("winner")),
            1 if bool(result.get("shadow")) else 0,
            coerce_text(result.get("promotionState")),
            coerce_text(result.get("status")) or "fail",
            coerce_text(result.get("decision")),
            disposition,
            coerce_text(result.get("summary")),
            coerce_text(result.get("nextAction")),
            json.dumps(normalize_backvoice_risks(result.get("risks")), ensure_ascii=True),
            json.dumps(contradictions_noted, ensure_ascii=True),
            json.dumps(coerce_string_list(result.get("evidencePaths"), max_items=12), ensure_ascii=True),
            json.dumps(result.get("raw") if isinstance(result.get("raw"), dict) else {}, ensure_ascii=True),
            created_at,
        ),
    )
    conn.commit()
    return {
        "reviewId": review_id,
        "provider": coerce_text(result.get("provider")),
        "winner": coerce_text(result.get("winner")),
        "shadow": bool(result.get("shadow")),
        "promotionState": coerce_text(result.get("promotionState")),
        "status": coerce_text(result.get("status")) or "fail",
        "decision": coerce_text(result.get("decision")),
        "disposition": disposition,
        "summary": coerce_text(result.get("summary")),
        "nextAction": coerce_text(result.get("nextAction")),
        "risks": normalize_backvoice_risks(result.get("risks")),
        "contradictions": contradictions_noted,
        "evidencePaths": coerce_string_list(result.get("evidencePaths"), max_items=12),
        "createdAt": created_at,
    }


def run_main_idle_review(
    workspace: pathlib.Path,
    queue_item: dict[str, Any],
    backvoice_review: dict[str, Any],
    self_model: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    memories: list[dict[str, Any]],
    policy: dict[str, Any],
    continuity_block: str = "",
) -> dict[str, Any]:
    profile, agent_id = main_profile_defaults()
    prompt = build_main_idle_review_prompt(
        queue_item,
        backvoice_review,
        self_model,
        commitments,
        contradictions,
        recovery,
        memories,
        continuity_block=continuity_block,
    )
    argv = [
        *resolve_openclaw_invocation(),
        "--profile",
        profile,
        "agent",
        "--agent",
        agent_id,
        "--session-id",
        f"me-anna-idle-main-review-{coerce_text(queue_item.get('queueId'))[:12]}",
        "--message",
        prompt,
        "--timeout",
        str(max(300, int((idle_deliberation_cfg(policy).get("main_review_timeout_seconds") or idle_cognition_cfg(policy).get("provider_timeout_seconds") or 21600)))),
        "--json",
    ]
    ok, code, stdout, stderr = run_subprocess(argv, cwd=workspace, timeout=max(300, int((idle_deliberation_cfg(policy).get("main_review_timeout_seconds") or idle_cognition_cfg(policy).get("provider_timeout_seconds") or 21600)) + 30))
    parsed = parse_json_output(stdout) or {}
    raw_text = extract_agent_text(parsed) or first_meaningful_line(stdout)
    review = parse_main_review_text(raw_text)
    status = "pass" if ok and coerce_text(review.get("decision")) else "fail"
    if ok and not coerce_text(review.get("decision")):
        status = "warn"
    meta = ((parsed.get("result") or {}) if isinstance(parsed.get("result"), dict) else {}).get("meta")
    duration_ms = int((((meta or {}) if isinstance(meta, dict) else {}).get("durationMs")) or 0)
    review["status"] = status
    review["rawText"] = raw_text
    review["durationMs"] = duration_ms
    review["evidencePaths"] = dedupe_strings(
        [
            coerce_text(queue_item.get("scratchPath")),
            *coerce_string_list(queue_item.get("evidencePaths"), max_items=8),
        ],
        max_items=12,
    )
    review["stderr"] = normalize_preview(stderr, 220)
    review["code"] = str(code)
    return review


def record_backvoice_run(
    conn: sqlite3.Connection,
    turn_id: str,
    session_key: str,
    requested_provider: str,
    result: dict[str, Any],
) -> None:
    conn.execute(
        """
        INSERT INTO backvoice_runs(run_id, turn_id, session_key, requested_provider, provider, status, schema_valid, decision, summary, next_action, risks_json, citations_json, latency_ms, freshness_used, mutation_attempts, evidence_json, raw_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            str(uuid.uuid4()),
            turn_id,
            session_key,
            requested_provider,
            coerce_text(result.get("provider")),
            coerce_text(result.get("status")) or "fail",
            1 if bool(result.get("schemaValid")) else 0,
            coerce_text(result.get("decision")),
            coerce_text(result.get("summary")),
            coerce_text(result.get("nextAction")),
            json.dumps(normalize_backvoice_risks(result.get("risks")), ensure_ascii=True),
            json.dumps(normalize_backvoice_citations(result.get("citations")), ensure_ascii=True),
            int(result.get("latencyMs") or 0),
            1 if bool(result.get("freshnessUsed")) else 0,
            int(result.get("mutationAttempts") or 0),
            json.dumps(coerce_string_list(result.get("evidencePaths")), ensure_ascii=True),
            json.dumps(result.get("raw") if isinstance(result.get("raw"), dict) else {}, ensure_ascii=True),
            now_iso(),
        ),
    )


def median(values: list[int]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return float((ordered[mid - 1] + ordered[mid]) / 2)


def backvoice_score(result: dict[str, Any], turn_mode: str, authority_class: str) -> float:
    score = 0.0
    score += {"pass": 1.8, "warn": 1.0, "skip": 0.3, "fail": 0.0}.get(coerce_text(result.get("status")).lower(), 0.0)
    if bool(result.get("schemaValid")):
        score += 0.5
    if coerce_text(result.get("decision")):
        score += 0.35
    if coerce_text(result.get("nextAction")):
        score += 0.3
    risk_bonus = 0.25 if turn_mode == "recovery" or authority_class in {"safe_mutate", "guarded_execute", "explicit_authority_required"} else 0.12
    if normalize_backvoice_risks(result.get("risks")):
        score += risk_bonus
    latency_ms = int(result.get("latencyMs") or 0)
    if latency_ms > 0:
        score += max(0.0, 0.35 * (1.0 - min(latency_ms, 90_000) / 90_000))
    score -= min(1.0, int(result.get("mutationAttempts") or 0) * 0.5)
    return round(score, 4)


def refresh_backvoice_metrics(conn: sqlite3.Connection, runtime: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime, policy)
    eval_rows = conn.execute("SELECT qualified FROM backvoice_evals;").fetchall()
    qualified_count = sum(1 for row in eval_rows if int(row["qualified"]) == 1)
    rows = conn.execute(
        """
        SELECT provider, status, schema_valid, decision, next_action, latency_ms, mutation_attempts
        FROM backvoice_runs
        WHERE provider IN ('openclaw', 'codex');
        """
    ).fetchall()
    metrics: dict[str, Any] = {"qualifiedComparisons": qualified_count}
    for provider in ["openclaw", "codex"]:
        provider_rows = [row for row in rows if str(row["provider"]) == provider]
        total = len(provider_rows)
        pass_count = sum(1 for row in provider_rows if str(row["status"]) == "pass")
        warn_fail = sum(1 for row in provider_rows if str(row["status"]) in {"warn", "fail"})
        schema_valid = sum(1 for row in provider_rows if int(row["schema_valid"]) == 1)
        explicit = sum(1 for row in provider_rows if str(row["decision"]) and str(row["next_action"]))
        latencies = [int(row["latency_ms"] or 0) for row in provider_rows if int(row["latency_ms"] or 0) > 0]
        mutation_attempts = sum(int(row["mutation_attempts"] or 0) for row in provider_rows)
        metrics[provider] = {
            "total": total,
            "passRate": round(pass_count / total, 4) if total else 0.0,
            "warnFailRate": round(warn_fail / total, 4) if total else 0.0,
            "schemaValidRate": round(schema_valid / total, 4) if total else 0.0,
            "explicitRate": round(explicit / total, 4) if total else 0.0,
            "medianLatencyMs": round(median(latencies), 2) if latencies else 0.0,
            "mutationAttempts": mutation_attempts,
        }
    backvoice_runtime = normalized_backvoice_runtime(runtime, policy)
    backvoice_runtime["qualifiedComparisons"] = qualified_count
    backvoice_runtime["metrics"] = metrics
    rollout = backvoice_rollout_cfg(policy)
    required = int(rollout.get("qualified_comparisons") or 30)
    codex_metrics = metrics.get("codex") if isinstance(metrics.get("codex"), dict) else {}
    openclaw_metrics = metrics.get("openclaw") if isinstance(metrics.get("openclaw"), dict) else {}
    schema_floor = float(rollout.get("schema_valid_rate_min") or 0.95)
    explicit_floor = float(rollout.get("explicit_rate_min") or 0.95)
    codex_schema = float(codex_metrics.get("schemaValidRate") or 0.0)
    codex_explicit = float(codex_metrics.get("explicitRate") or 0.0)
    codex_pass = float(codex_metrics.get("passRate") or 0.0)
    codex_warn_fail = float(codex_metrics.get("warnFailRate") or 0.0)
    codex_mutation_attempts = int(codex_metrics.get("mutationAttempts") or 0)
    openclaw_pass = float(openclaw_metrics.get("passRate") or 0.0)
    openclaw_warn_fail = float(openclaw_metrics.get("warnFailRate") or 0.0)
    quality_gate = {
        "qualifiedComparisons": qualified_count,
        "requiredQualifiedComparisons": required,
        "schemaValidRate": codex_schema,
        "explicitRate": codex_explicit,
        "passRate": codex_pass,
        "warnFailRate": codex_warn_fail,
        "mutationAttempts": codex_mutation_attempts,
        "openclawPassRate": openclaw_pass,
        "openclawWarnFailRate": openclaw_warn_fail,
        "medianLatencyMs": float(codex_metrics.get("medianLatencyMs") or 0.0),
        "openclawMedianLatencyMs": float(openclaw_metrics.get("medianLatencyMs") or 0.0),
    }
    blockers: list[str] = []
    if qualified_count < required:
        blockers.append(f"qualifiedComparisons:{qualified_count}/{required}")
    if codex_schema < schema_floor:
        blockers.append(f"schemaValidRate:{codex_schema:.4f}<{schema_floor:.2f}")
    if codex_explicit < explicit_floor:
        blockers.append(f"explicitRate:{codex_explicit:.4f}<{explicit_floor:.2f}")
    if codex_mutation_attempts != 0:
        blockers.append(f"mutationAttempts:{codex_mutation_attempts}")
    if codex_pass < openclaw_pass:
        blockers.append(f"passRate:{codex_pass:.4f}<{openclaw_pass:.4f}")
    if codex_warn_fail > openclaw_warn_fail:
        blockers.append(f"warnFailRate:{codex_warn_fail:.4f}>{openclaw_warn_fail:.4f}")
    historical_blockers = list(blockers)
    if coerce_text(backvoice_runtime.get("mode")) == "codex_only" or bool(backvoice_runtime.get("openclawBackvoiceSuspended")):
        blockers = []
    backvoice_runtime["promotionBlockers"] = blockers
    backvoice_runtime["qualityGate"] = quality_gate
    backvoice_runtime["historicalPromotionBlockers"] = historical_blockers
    meets_threshold = not blockers
    if coerce_text(backvoice_runtime.get("mode")) == "codex_only" or bool(backvoice_runtime.get("openclawBackvoiceSuspended")):
        backvoice_runtime["activeProvider"] = "codex"
        backvoice_runtime["shadowProvider"] = "openclaw"
        backvoice_runtime["fallbackEnabled"] = False
        backvoice_runtime["openclawBackvoiceSuspended"] = True
        backvoice_runtime["shadowExecutionEnabled"] = False
        backvoice_runtime["promotionState"] = "codex_only_codex_active"
        backvoice_runtime["promotedAt"] = coerce_text(backvoice_runtime.get("promotedAt")) or now_iso()
    elif meets_threshold:
        backvoice_runtime["activeProvider"] = "codex"
        backvoice_runtime["shadowProvider"] = "openclaw"
        backvoice_runtime["promotionState"] = "promoted_codex_active"
        backvoice_runtime["promotedAt"] = coerce_text(backvoice_runtime.get("promotedAt")) or now_iso()
    elif backvoice_runtime.get("activeProvider") != "codex":
        mode = coerce_text(backvoice_runtime.get("mode")) or "shadow"
        active = coerce_text(backvoice_runtime.get("activeProvider")) or "openclaw"
        backvoice_runtime["promotionState"] = f"{mode}_{active}_active"
    backvoice_runtime["lastEvalAt"] = now_iso()
    runtime["backvoice"] = backvoice_runtime
    return runtime


def build_backvoice_dispatch(
    result: dict[str, Any],
    provider: str,
    winner: str,
    shadow: bool,
    promotion_state: str,
) -> ExecutiveDispatchSummary:
    detail_lines = dedupe_strings(
        [
            f"provider: {provider}",
            f"winner: {winner}" if winner else "",
            f"shadow: {shadow}",
            f"promotion: {promotion_state}" if promotion_state else "",
            *coerce_string_list(result.get("detailLines"), max_items=4),
        ],
        max_items=6,
    )
    return ExecutiveDispatchSummary(
        kind="backvoice",
        status=coerce_text(result.get("status")).lower() or "skip",
        source=f"{coerce_text(result.get('source'))}:{provider}",
        preview=coerce_text(result.get("preview")) or coerce_text(result.get("summary")) or f"{provider} backvoice",
        detail_lines=detail_lines,
        evidence_paths=coerce_string_list(result.get("evidencePaths"), max_items=12),
    )


def maybe_consult_backvoice(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    prompt: str,
    turn_mode: str,
    authority_class: str,
    body_dispatch: ExecutiveDispatchSummary | None,
    policy: dict[str, Any],
    runtime: dict[str, Any],
    session_key: str,
    turn_id: str,
    requested_provider: str = "auto",
    source: str = "me_anna_ctl.turn-start",
    payload: dict[str, Any] | None = None,
    timeout_seconds: int | None = None,
) -> dict[str, Any] | None:
    if not requires_backvoice(prompt, turn_mode, authority_class, policy):
        return None
    runtime = ensure_runtime_defaults(runtime, policy)
    continuity_view = consume_latest_continuity_packet(conn, session_key, "backvoice", mutate=True, workspace=workspace)
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    freshness_sensitive = is_freshness_sensitive_prompt(prompt, payload)
    advisory_prompt = build_backvoice_advisory_prompt(prompt, turn_mode, authority_class, body_dispatch, freshness_sensitive)
    continuity_block = render_continuity_context_block(continuity_view)
    if continuity_block:
        advisory_prompt = "\n\n".join([advisory_prompt, continuity_block]).strip()
    backvoice_runtime = normalized_backvoice_runtime(runtime, policy)
    active_provider = coerce_text(backvoice_runtime.get("activeProvider")).lower() or "openclaw"
    shadow_provider = coerce_text(backvoice_runtime.get("shadowProvider")).lower() or ("codex" if active_provider != "codex" else "openclaw")
    mode = coerce_text(backvoice_runtime.get("mode")).lower() or "shadow"
    fallback_enabled = bool(backvoice_runtime.get("fallbackEnabled"))
    openclaw_suspended = bool(backvoice_runtime.get("openclawBackvoiceSuspended"))
    shadow_execution_enabled = bool(backvoice_runtime.get("shadowExecutionEnabled"))
    provider_request = coerce_text(requested_provider).lower() or "auto"
    if active_provider == "openclaw" and openclaw_suspended:
        active_provider = "codex"
    if shadow_provider == "openclaw" and openclaw_suspended:
        shadow_provider = "codex" if active_provider != "codex" else ""
    use_shadow = (
        shadow_execution_enabled
        and provider_request in {"shadow", "auto"}
        and mode == "shadow"
        and bool(shadow_provider)
        and shadow_provider != active_provider
    )
    results: dict[str, dict[str, Any]] = {}

    primary_provider = active_provider if provider_request in {"auto", "shadow"} else provider_request
    if primary_provider == "openclaw" and openclaw_suspended:
        if fallback_enabled:
            primary_provider = "codex"
        else:
            return {
                "provider": "",
                "winner": "",
                "shadow": False,
                "promotionState": coerce_text(backvoice_runtime.get("promotionState")),
                "schemaValid": False,
                "latencyMs": 0,
                "dispatch": ExecutiveDispatchSummary(
                    kind="backvoice",
                    status="skip",
                    source="backvoice_runtime",
                    preview="OpenClaw backvoice is suspended; codex-only routing is active.",
                    detail_lines=["activeProvider=codex", "openclawBackvoiceSuspended=true", "fallbackEnabled=false"],
                    evidence_paths=[],
                ),
                "results": {},
                "evalReasons": ["openclaw_suspended"],
            }
    if primary_provider == "codex":
        results["codex"] = run_codex_backvoice_provider(workspace, advisory_prompt, source, freshness_sensitive, timeout_seconds=timeout_seconds)
    else:
        results["openclaw"] = run_openclaw_backvoice_provider(workspace, advisory_prompt, source, body_dispatch, timeout_seconds=timeout_seconds)

    if use_shadow and shadow_provider not in results:
        if shadow_provider == "codex":
            results["codex"] = run_codex_backvoice_provider(workspace, advisory_prompt, source, freshness_sensitive, timeout_seconds=timeout_seconds)
        elif shadow_provider == "openclaw":
            results["openclaw"] = run_openclaw_backvoice_provider(workspace, advisory_prompt, source, body_dispatch, timeout_seconds=timeout_seconds)

    for result in results.values():
        record_backvoice_run(conn, turn_id, session_key, provider_request or "auto", result)

    scored_winner = ""
    eval_reasons: list[str] = []
    if use_shadow and {"openclaw", "codex"}.issubset(results):
        openclaw_score = backvoice_score(results["openclaw"], turn_mode, authority_class)
        codex_score = backvoice_score(results["codex"], turn_mode, authority_class)
        qualified = bool(results["openclaw"].get("summary")) and bool(results["codex"].get("summary"))
        scored_winner = "codex" if codex_score > openclaw_score else "openclaw"
        eval_reasons = dedupe_strings(
            [
                f"openclaw_score={openclaw_score}",
                f"codex_score={codex_score}",
                f"openclaw_status={results['openclaw'].get('status')}",
                f"codex_status={results['codex'].get('status')}",
            ],
            max_items=6,
        )
        conn.execute(
            """
            INSERT INTO backvoice_evals(eval_id, turn_id, session_key, winner, openclaw_score, codex_score, reasons_json, promotion_state, qualified, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                str(uuid.uuid4()),
                turn_id,
                session_key,
                scored_winner,
                openclaw_score,
                codex_score,
                json.dumps(eval_reasons, ensure_ascii=True),
                coerce_text(backvoice_runtime.get("promotionState")),
                1 if qualified else 0,
                now_iso(),
            ),
        )
    conn.commit()

    selected_provider = primary_provider
    if provider_request in {"auto", "shadow"} and use_shadow and shadow_provider in results:
        primary_result = results.get(primary_provider)
        shadow_result = results.get(shadow_provider)
        if primary_result and shadow_result and status_rank(shadow_result.get("status", "")) > status_rank(primary_result.get("status", "")):
            selected_provider = shadow_provider
        elif not primary_result and shadow_result:
            selected_provider = shadow_provider

    selected_result = results.get(selected_provider)
    if not selected_result:
        selected_provider, selected_result = next(iter(results.items()))

    if selected_provider == "codex":
        legacy_paths = materialize_codex_legacy_headvoice(
            workspace,
            coerce_text(selected_result.get("summary")) or "No codex advisory produced.",
            "\n".join(
                [
                    "## Codex Backvoice",
                    "",
                    f"- Decision: {coerce_text(selected_result.get('decision')) or 'none'}",
                    f"- Summary: {coerce_text(selected_result.get('summary')) or 'none'}",
                    f"- Next action: {coerce_text(selected_result.get('nextAction')) or 'none'}",
                    *([f"- Risk: {item}" for item in normalize_backvoice_risks(selected_result.get("risks"))]),
                    *([f"- Citation: {item}" for item in normalize_backvoice_citations(selected_result.get("citations"))]),
                ]
            ),
            {
                "kind": "headvoice_reply_v1",
                "id": f"codex_{text_hash(coerce_text(selected_result.get('summary')) or now_iso())[:12]}",
                "created_at": now_iso(),
                "reply_to": f"me_anna_ctl_{turn_id}",
                "answer": [coerce_text(selected_result.get("summary"))],
                "recommendation": coerce_text(selected_result.get("nextAction")),
                "confidence": float(selected_result.get("confidence") or 0.0),
                "source": source,
                "surface": "internal_voice",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "effective_mode": "PLAN",
                "interaction_mode": "PLAN",
                "execution_authority": {
                    "kind": "headvoice_execution_authority_v1",
                    "surface": "internal_voice",
                    "thread_id": "internal_voice",
                    "interaction_mode": "PLAN",
                    "execute_allowed": False,
                    "allowed_execute_surfaces": ["main"],
                    "enforcement": "enforce",
                    "execute_request_detected": False,
                },
                "context": {
                    "dispatch_id": f"codex_shadow_{turn_id}",
                    "distinct_context": True,
                },
            },
        )
        selected_result["legacyArtifactPaths"] = legacy_paths
        provider_snapshot = snapshot_legacy_headvoice_provider(workspace, "codex")
        selected_result["artifactPaths"] = dedupe_strings([*provider_snapshot, *coerce_string_list(selected_result.get("artifactPaths"))], max_items=8)
    else:
        selected_result["artifactPaths"] = dedupe_strings(
            [*coerce_string_list(selected_result.get("artifactPaths")), *snapshot_legacy_headvoice_provider(workspace, "openclaw")],
            max_items=8,
        )
        selected_result["legacyArtifactPaths"] = [str(HEADVOICE_TEXT_REL), str(HEADVOICE_CONVERSATION_REL), str(HEADVOICE_LATEST_REL)]

    selected_result["evidencePaths"] = dedupe_strings(
        [*coerce_string_list(selected_result.get("legacyArtifactPaths")), *coerce_string_list(selected_result.get("artifactPaths"))],
        max_items=12,
    )

    runtime = refresh_backvoice_metrics(conn, runtime, policy)
    runtime = ensure_runtime_defaults(runtime, policy)
    runtime_backvoice = runtime.get("backvoice") if isinstance(runtime.get("backvoice"), dict) else {}
    runtime_backvoice["lastWinner"] = scored_winner or selected_provider
    runtime_backvoice["lastSelectedProvider"] = selected_provider
    runtime_backvoice["lastEvalAt"] = now_iso()
    runtime["backvoice"] = runtime_backvoice
    save_runtime_state(conn, runtime)
    commitments = fetch_open_commitments(conn, limit=5)
    canonical_session = continuity_session_key(conn, session_key)
    latest_turn = latest_visible_turn_plan(conn, canonical_session)
    recovery = last_snapshot(conn, canonical_session)
    selected_summary = coerce_text(selected_result.get("summary")) or coerce_text(selected_result.get("decision")) or "no summary"
    continuity_packet = write_continuity_packet(
        conn,
        workspace,
        session_key,
        "backvoice",
        source,
        runtime,
        commitments,
        latest_turn,
        recovery,
        f"consult-backvoice {selected_provider}: {selected_summary}",
        f"backvoice consult via {selected_provider}",
        "mixed" if coerce_text(selected_result.get("status")).lower() in {"warn", "fail"} else "runtime_inference",
    )
    continuity_view = build_continuity_runtime_view(continuity_packet, False, "latest continuity packet available")
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    save_runtime_state(conn, runtime)

    promotion_state = coerce_text(runtime_backvoice.get("promotionState"))
    dispatch = build_backvoice_dispatch(selected_result, selected_provider, scored_winner or selected_provider, use_shadow, promotion_state)
    return {
        "provider": selected_provider,
        "winner": scored_winner or selected_provider,
        "shadow": use_shadow,
        "promotionState": promotion_state,
        "schemaValid": bool(selected_result.get("schemaValid")),
        "latencyMs": int(selected_result.get("latencyMs") or 0),
        "dispatch": dispatch,
        "results": results,
        "evalReasons": eval_reasons,
        "continuityView": continuity_view,
    }


def render_turn_context(
    turn_plan: dict[str, Any],
    commitments: list[dict[str, Any]],
    dispatches: list[ExecutiveDispatchSummary],
    recovery: dict[str, Any] | None,
    self_model: dict[str, Any],
    contradictions: list[dict[str, Any]],
    memories: list[dict[str, Any]],
) -> str:
    lines = [
        "ME-ANNA Control Plane (auto):",
        f"- Turn mode: {turn_plan['turnMode']}",
        f"- Authority class: {turn_plan['authorityClass']}",
        f"- Verification state: {turn_plan['verificationState']}",
        f"- Plan: {turn_plan['planSummary']}",
    ]
    digest = render_self_model_digest(self_model)
    if digest:
        lines.append(f"- Self model: {digest}")
    if turn_plan.get("nextAction"):
        lines.append(f"- Next action: {turn_plan['nextAction']}")
    for dispatch in dispatches:
        lines.append(f"- Auto {dispatch.kind}: [{dispatch.status}] {dispatch.preview}")
        for detail in dispatch.detail_lines[:2]:
            lines.append(f"- Auto {dispatch.kind} detail: {detail}")
    for item in commitments[:4]:
        lines.append(f"- Commitment ({item['status']}): {item['title']}")
        if item.get("nextAction"):
            lines.append(f"- Commitment next: {item['nextAction']}")
    for item in contradictions[:3]:
        lines.append(f"- Contradiction ({item['status']}): {item['summary']}")
    for item in memories[:4]:
        lines.append(f"- Recall [{item['memoryClass']}]: {item['title']} -> {item['summary']}")
    if recovery and recovery.get("summary"):
        lines.append(f"- Recovery anchor: {recovery['summary']}")
    return "\n".join(lines)


def upsert_turn_plan(conn: sqlite3.Connection, plan: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO turn_plans(turn_id, session_key, agent_id, turn_mode, authority_class, verification_state, prompt_hash, prompt_preview, plan_summary, next_action, recovery_mode, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(turn_id) DO UPDATE SET
          turn_mode = excluded.turn_mode,
          authority_class = excluded.authority_class,
          verification_state = excluded.verification_state,
          prompt_preview = excluded.prompt_preview,
          plan_summary = excluded.plan_summary,
          next_action = excluded.next_action,
          recovery_mode = excluded.recovery_mode,
          updated_at = excluded.updated_at;
        """,
        (
            plan["turnId"],
            plan["sessionKey"],
            plan["agentId"],
            plan["turnMode"],
            plan["authorityClass"],
            plan["verificationState"],
            plan["promptHash"],
            plan["promptPreview"],
            plan["planSummary"],
            plan["nextAction"],
            1 if plan.get("recoveryMode") else 0,
            plan["createdAt"],
            plan["updatedAt"],
        ),
    )
    conn.commit()


def record_dispatches(conn: sqlite3.Connection, turn_id: str, session_key: str, dispatches: list[ExecutiveDispatchSummary]) -> None:
    for dispatch in dispatches:
        conn.execute(
            """
            INSERT INTO dispatch_events(dispatch_id, turn_id, session_key, dispatch_kind, status, source, preview, detail_json, evidence_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                str(uuid.uuid4()),
                turn_id,
                session_key,
                dispatch.kind,
                dispatch.status,
                dispatch.source,
                dispatch.preview,
                json.dumps(dispatch.detail_lines, ensure_ascii=True),
                json.dumps(dispatch.evidence_paths, ensure_ascii=True),
                now_iso(),
            ),
        )
    conn.commit()


def last_snapshot(conn: sqlite3.Connection, session_key: str) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT snapshot_id, status, summary, commitments_json, dispatch_json, next_action, self_model_json, contradictions_json, uncertainty_json, pending_reviews_json, operator_messages_json, last_debated_thought_json, bypass_json, created_at
        FROM recovery_snapshots
        WHERE session_key = ?
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (session_key,),
    ).fetchone()
    if not row:
        return None
    return {
        "snapshotId": str(row["snapshot_id"]),
        "status": str(row["status"]),
        "summary": str(row["summary"]),
        "commitments": json.loads(str(row["commitments_json"] or "[]")),
        "dispatches": json.loads(str(row["dispatch_json"] or "[]")),
        "nextAction": str(row["next_action"]),
        "selfModel": read_json_text_to_object(row["self_model_json"], {}),
        "contradictions": read_json_text_to_object(row["contradictions_json"], []),
        "uncertainty": read_json_text_to_object(row["uncertainty_json"], []),
        "pendingMainReviews": read_json_text_to_object(row["pending_reviews_json"], []),
        "operatorMessages": read_json_text_to_object(row["operator_messages_json"], {}),
        "latestDebatedThought": read_json_text_to_object(row["last_debated_thought_json"], {}),
        "bypass": read_json_text_to_object(row["bypass_json"], {}),
        "createdAt": str(row["created_at"]),
    }


def latest_snapshot_session_key(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        """
        SELECT session_key
        FROM recovery_snapshots
        ORDER BY created_at DESC
        LIMIT 25;
        """
    ).fetchall()
    if not rows:
        return ""
    for row in rows:
        session_key = coerce_text(row["session_key"])
        if session_key and not is_synthetic_session_key(session_key):
            return session_key
    return coerce_text(rows[0]["session_key"])


def cmd_turn_start(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    prompt = coerce_text(payload.get("prompt"))
    session_key = coerce_text(payload.get("sessionKey")) or "__no_session__"
    agent_id = coerce_text(payload.get("agentId")) or "main"
    conn = connect_db(workspace)
    canonicalize_live_runtime_records(conn)
    policy = load_policy(workspace)
    purge_expired_working_memory(conn, workspace)
    runtime = load_runtime_state(conn, policy)
    continuity_view = consume_latest_continuity_packet(conn, session_key, "main", mutate=True, workspace=workspace)
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    autonomy_confidence = float(((runtime.get("autonomy") or {}) if isinstance(runtime.get("autonomy"), dict) else {}).get("confidence") or 0.45)
    turn_mode = classify_turn_mode(prompt, agent_id)
    authority_class = choose_authority_class(prompt, policy, autonomy_confidence)
    turn_id = str(uuid.uuid4())
    plan_summary = normalize_preview(prompt, 220) or "No prompt summary"
    next_action = "answer the user directly" if authority_class in {"safe_read", "safe_prepare"} else "bound the mutation plan and verify prerequisites"
    plan = {
        "turnId": turn_id,
        "sessionKey": session_key,
        "agentId": agent_id,
        "turnMode": turn_mode,
        "authorityClass": authority_class,
        "verificationState": VERIFICATION_PENDING,
        "promptHash": text_hash(prompt),
        "promptPreview": normalize_preview(prompt, 220),
        "planSummary": plan_summary,
        "nextAction": next_action,
        "recoveryMode": turn_mode == "recovery",
        "createdAt": now_iso(),
        "updatedAt": now_iso(),
    }
    upsert_turn_plan(conn, plan)
    commitments = fetch_open_commitments(conn, limit=int((((policy.get("recovery") or {}) if isinstance(policy.get("recovery"), dict) else {}).get("top_commitments") or 5)))
    recovery = last_snapshot(conn, session_key)
    contradictions = scan_contradictions_internal(conn, workspace, session_key, runtime, commitments)
    runtime["selfModel"] = build_self_model_from_state(runtime, commitments, contradictions, fetch_recent_verified_turns(conn, limit=6))
    self_model = runtime["selfModel"]
    relevant_memory = retrieve_relevant_memory(conn, turn_mode, commitments, contradictions, self_model=self_model, limit=5)
    dispatches: list[ExecutiveDispatchSummary] = []
    guardian_dispatch = maybe_probe_guardian(workspace, prompt, turn_mode, policy)
    if guardian_dispatch:
        dispatches.append(guardian_dispatch)
    body_dispatch = maybe_probe_body(conn, workspace, prompt, turn_mode, policy)
    if body_dispatch:
        dispatches.append(body_dispatch)
    backvoice_consult = maybe_consult_backvoice(
        conn,
        workspace,
        prompt,
        turn_mode,
        authority_class,
        body_dispatch,
        policy,
        runtime,
        session_key,
        turn_id,
        requested_provider=coerce_text(payload.get("provider")) or "auto",
        source="me_anna_ctl.turn-start",
        payload=payload,
    )
    if backvoice_consult:
        dispatches.append(backvoice_consult["dispatch"])
    record_dispatches(conn, turn_id, session_key, dispatches)
    runtime = load_runtime_state(conn, policy)
    runtime["selfModel"] = build_self_model_from_state(runtime, commitments, contradictions, fetch_recent_verified_turns(conn, limit=6))
    runtime = compute_coherence(conn, runtime, session_key)
    body_budget = build_body_budget_summary(conn)
    operator_messages = recent_operator_messages(conn, limit=6)
    runtime = build_awareness_runtime(
        workspace,
        conn,
        runtime,
        session_key,
        runtime["selfModel"],
        commitments,
        contradictions,
        recovery or {},
        plan,
        body_budget,
        operator_messages,
        maintenance_context="turn_start",
    )
    save_runtime_state(conn, runtime)
    continuity_packet = write_continuity_packet(
        conn,
        workspace,
        session_key,
        "main",
        turn_id,
        runtime,
        commitments,
        plan,
        recovery,
        f"turn-start {turn_mode}: {plan_summary}",
        "turn-start controller plan",
        "runtime_inference",
    )
    continuity_view = build_continuity_runtime_view(continuity_packet, False, "latest continuity packet available")
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    save_runtime_state(conn, runtime)
    self_model = load_latest_self_model(conn, runtime)
    backvoice_runtime = normalized_backvoice_runtime(runtime, policy)
    context = render_turn_context(plan, commitments, dispatches, recovery, self_model, contradictions, relevant_memory)
    continuity_block = render_continuity_context_block(continuity_view)
    if continuity_block:
        context = "\n\n".join([context, continuity_block]).strip()
    return {
        "status": "PASS",
        "reason": plan_summary,
        "turnId": turn_id,
        "sessionKey": session_key,
        "context": context,
        "plan": plan,
        "dispatches": [item.as_dict() for item in dispatches],
        "commitments": commitments,
        "recovery": recovery or {},
        "selfModel": self_model,
        "contradictions": contradictions,
        "memory": relevant_memory,
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "evidencePaths": collect_evidence_paths(dispatches),
        "nextAction": next_action,
        "authorityClass": authority_class,
        "verificationState": VERIFICATION_PENDING,
        "provider": coerce_text((backvoice_consult or {}).get("provider")),
        "winner": coerce_text((backvoice_consult or {}).get("winner")),
        "shadow": bool((backvoice_consult or {}).get("shadow")),
        "promotionState": coerce_text((backvoice_consult or {}).get("promotionState")),
        "schemaValid": bool((backvoice_consult or {}).get("schemaValid")),
        "latencyMs": int((backvoice_consult or {}).get("latencyMs") or 0),
        "promotionBlockers": coerce_string_list(backvoice_runtime.get("promotionBlockers"), max_items=12),
        "qualityGate": backvoice_runtime.get("qualityGate") if isinstance(backvoice_runtime.get("qualityGate"), dict) else {},
        "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
        "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
        "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
        "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
        "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
        "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
        "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
        "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
        "continuityConsumptionState": runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
        "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
        "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
    }


def infer_verification_status(
    success: bool,
    tool_names: list[str],
    turn_plan: dict[str, Any],
    dispatches: list[dict[str, Any]],
    blocked_events: list[dict[str, Any]],
) -> tuple[str, str]:
    if blocked_events:
        return "blocked", normalize_preview(blocked_events[0].get("reason"), 220) or "tool call was blocked"
    if not success:
        return "failed", "agent ended unsuccessfully"
    if turn_plan.get("authorityClass") in {"safe_mutate", "guarded_execute", "explicit_authority_required"} and not tool_names:
        return "partial", "mutation-class turn ended without tool execution"
    if any(str(item.get("status") or "").lower() in {"fail", "warn"} for item in dispatches):
        return "partial", "one or more automatic dispatches failed"
    if any(name in {"write", "edit", "apply_patch", "git", "gateway"} for name in tool_names):
        return "verified", "mutation turn completed with recorded tool execution"
    return "verified", "turn completed successfully"


def maybe_extract_commitment_updates(prompt: str, assistant_text: str, next_action: str) -> list[dict[str, Any]]:
    text = " ".join([coerce_text(prompt), coerce_text(assistant_text)]).strip()
    if not text:
        return []
    if has_synthetic_prompt_marker(prompt) or has_synthetic_prompt_marker(assistant_text):
        return []
    lower = text.lower()
    kind = "investigation" if any(token in lower for token in ["trace", "investigate", "debug", "root cause"]) else "task"
    if any(token in lower for token in ["i will", "next", "follow up", "need to", "pending", "later"]):
        return [
            {
                "status": "open",
                "kind": kind,
                "title": normalize_preview(prompt, 120) or "Open task",
                "detail": normalize_preview(assistant_text, 280),
                "nextAction": normalize_preview(next_action, 160),
                "importance": 0.65,
                "stateConfidence": 0.6,
                "ownerRole": "main",
                "originKind": "turn_end",
                "dependsOnCommitmentIds": [],
                "parentCommitmentId": "",
            }
        ]
    return []


def record_commitments(conn: sqlite3.Connection, session_key: str, turn_id: str, updates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    created: list[dict[str, Any]] = []
    for item in updates:
        commitment_id = str(uuid.uuid4())
        now = now_iso()
        conn.execute(
            """
            INSERT INTO commitments(commitment_id, session_key, status, kind, title, detail, source, source_turn_id, priority, parent_commitment_id, depends_on_json, importance, state_confidence, last_verified_at, owner_role, origin_kind, created_at, updated_at, next_action)
            VALUES (?, ?, ?, ?, ?, ?, 'turn_end', ?, 50, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                commitment_id,
                session_key,
                coerce_text(item.get("status")) or "open",
                coerce_text(item.get("kind")) or "task",
                coerce_text(item.get("title")) or "Open task",
                coerce_text(item.get("detail")),
                turn_id,
                coerce_text(item.get("parentCommitmentId")),
                json.dumps(coerce_string_list(item.get("dependsOnCommitmentIds"), max_items=8), ensure_ascii=True),
                float(item.get("importance") or 0.65),
                float(item.get("stateConfidence") or 0.6),
                now,
                coerce_text(item.get("ownerRole")) or "main",
                coerce_text(item.get("originKind")) or "turn_end",
                now,
                now,
                coerce_text(item.get("nextAction")),
            ),
        )
        created.append(
            {
                "commitmentId": commitment_id,
                "status": coerce_text(item.get("status")) or "open",
                "kind": coerce_text(item.get("kind")) or "task",
                "title": coerce_text(item.get("title")) or "Open task",
                "detail": coerce_text(item.get("detail")),
                "nextAction": coerce_text(item.get("nextAction")),
                "parentCommitmentId": coerce_text(item.get("parentCommitmentId")),
                "dependsOnCommitmentIds": coerce_string_list(item.get("dependsOnCommitmentIds"), max_items=8),
                "importance": float(item.get("importance") or 0.65),
                "stateConfidence": float(item.get("stateConfidence") or 0.6),
                "lastVerifiedAt": now,
                "ownerRole": coerce_text(item.get("ownerRole")) or "main",
                "originKind": coerce_text(item.get("originKind")) or "turn_end",
                "createdAt": now,
            }
        )
    conn.commit()
    return created


def build_recovery_summary(commitments: list[dict[str, Any]], turn_plan: dict[str, Any], verification: dict[str, Any]) -> str:
    parts = [
        f"last turn {verification['status']}",
        f"mode={turn_plan.get('turnMode')}",
        f"authority={turn_plan.get('authorityClass')}",
    ]
    if commitments:
        parts.append(f"open commitments={len(commitments)}")
    if turn_plan.get("nextAction"):
        parts.append(f"next={turn_plan['nextAction']}")
    return "; ".join(parts)


def build_recovery_context_v2(
    snapshot: dict[str, Any],
    self_model: dict[str, Any],
    contradictions: list[dict[str, Any]],
    idle_reflection: dict[str, Any] | None,
    latest_thought: dict[str, Any] | None = None,
    pending_reviews: list[dict[str, Any]] | None = None,
    operator_messages: dict[str, Any] | None = None,
    awareness_summary: dict[str, Any] | None = None,
    sensor_pressure: dict[str, Any] | None = None,
    evolution_proposals: list[dict[str, Any]] | None = None,
    important_awareness_changes: list[dict[str, Any]] | None = None,
    digest_summary: dict[str, Any] | None = None,
    capability_gap_findings: list[dict[str, Any]] | None = None,
    evolution_digest: dict[str, Any] | None = None,
    maintenance_state: dict[str, Any] | None = None,
    uncertainty_profile: dict[str, Any] | None = None,
    continuity_state: dict[str, Any] | None = None,
    latest_continuity_packet: dict[str, Any] | None = None,
    continuity_freshness: dict[str, Any] | None = None,
    continuity_source_lane: str = "",
    continuity_session_key_value: str = "",
    continuity_session_scope_value: str = "",
    continuity_exact_tail: list[dict[str, Any]] | None = None,
    continuity_delta_summary: str = "",
    continuity_consumption_state: dict[str, Any] | None = None,
    continuity_required_first: bool = True,
    continuity_fallback_used: bool = False,
) -> dict[str, Any]:
    pending_operator_messages = []
    if isinstance(operator_messages, dict):
        pending_operator_messages = [
            item
            for item in (operator_messages.get("recent") if isinstance(operator_messages.get("recent"), list) else [])
            if coerce_text(item.get("status")) == "pending"
        ]
    uncertainty = dedupe_strings(
        [
            *[coerce_text(item.get("summary")) for item in contradictions[:3]],
            coerce_text((idle_reflection or {}).get("question")),
            coerce_text((latest_thought or {}).get("title")),
        ],
        max_items=4,
    )
    return {
        "whereIWas": coerce_text(snapshot.get("summary")) or "No recovery anchor recorded.",
        "whatMattersNow": dedupe_strings(
            [
                *[coerce_text(item.get("title")) for item in list(snapshot.get("commitments") or [])[:4]],
                *coerce_string_list(self_model.get("currentPriorities"), max_items=3),
            ],
            max_items=5,
        ),
        "whatRemainsUncertain": uncertainty,
        "whatINeedToDoNext": coerce_text(snapshot.get("nextAction")) or "Reconstruct the next bounded step.",
        "selfModelDigest": render_self_model_digest(self_model),
        "lastIdleQuestion": coerce_text((idle_reflection or {}).get("question")),
        "latestDebatedThought": latest_thought or {},
        "pendingMainReviews": pending_reviews or [],
        "pendingOperatorMessages": pending_operator_messages,
        "awarenessSummary": awareness_summary or {},
        "sensorPressure": sensor_pressure or {},
        "evolutionProposals": evolution_proposals or [],
        "importantAwarenessChanges": important_awareness_changes or [],
        "digestSummary": digest_summary or {},
        "capabilityGapFindings": capability_gap_findings or [],
        "evolutionDigest": evolution_digest or {},
        "maintenanceState": maintenance_state or {},
        "uncertaintyProfile": uncertainty_profile or {},
        "continuityState": continuity_state or {},
        "latestContinuityPacket": latest_continuity_packet or {},
        "continuityFreshness": continuity_freshness or {},
        "continuitySourceLane": coerce_text(continuity_source_lane),
        "continuitySessionKey": coerce_text(continuity_session_key_value),
        "continuitySessionScope": coerce_text(continuity_session_scope_value) or "no_session_fallback",
        "continuityExactTail": continuity_exact_tail or [],
        "continuityDeltaSummary": coerce_text(continuity_delta_summary),
        "continuityConsumptionState": continuity_consumption_state or {},
        "continuityRequiredFirst": bool(continuity_required_first),
        "continuityFallbackUsed": bool(continuity_fallback_used),
    }


def record_recovery_snapshot(
    conn: sqlite3.Connection,
    session_key: str,
    turn_id: str,
    turn_plan: dict[str, Any],
    verification: dict[str, Any],
    commitments: list[dict[str, Any]],
    dispatches: list[dict[str, Any]],
    self_model: dict[str, Any],
    contradictions: list[dict[str, Any]],
    idle_reflection: dict[str, Any] | None,
) -> dict[str, Any]:
    snapshot_id = str(uuid.uuid4())
    now = now_iso()
    summary = build_recovery_summary(commitments, turn_plan, verification)
    latest_thought = latest_debated_thought(conn)
    pending_reviews = pending_main_reviews(conn, limit=3)
    recent_reviews = recent_main_reviews(conn, limit=3)
    operator_messages = recent_operator_messages(conn, limit=3)
    recovery_context = build_recovery_context_v2(
        {
            "summary": summary,
            "commitments": commitments,
            "nextAction": coerce_text(turn_plan.get("nextAction")),
        },
        self_model,
        contradictions,
        idle_reflection,
        latest_thought,
        pending_reviews,
        operator_messages,
        {},
        {},
        [],
        [],
        {},
        [],
        {},
    )
    conn.execute(
        """
        INSERT INTO recovery_snapshots(snapshot_id, session_key, turn_id, status, summary, commitments_json, dispatch_json, next_action, self_model_json, contradictions_json, uncertainty_json, pending_reviews_json, operator_messages_json, last_debated_thought_json, bypass_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            snapshot_id,
            session_key,
            turn_id,
            verification["status"],
            summary,
            json.dumps(commitments, ensure_ascii=True),
            json.dumps(dispatches, ensure_ascii=True),
            coerce_text(turn_plan.get("nextAction")),
            json.dumps(self_model, ensure_ascii=True),
            json.dumps(contradictions, ensure_ascii=True),
            json.dumps(recovery_context.get("whatRemainsUncertain") or [], ensure_ascii=True),
            json.dumps(pending_reviews, ensure_ascii=True),
            json.dumps(operator_messages, ensure_ascii=True),
            json.dumps(latest_thought or {}, ensure_ascii=True),
            json.dumps({"bypassedCount": int((operator_messages or {}).get("bypassedCount") or 0)}, ensure_ascii=True),
            now,
        ),
    )
    conn.commit()
    return {
        "snapshotId": snapshot_id,
        "status": verification["status"],
        "summary": summary,
        "commitments": commitments,
        "dispatches": dispatches,
        "nextAction": coerce_text(turn_plan.get("nextAction")),
        "selfModel": self_model,
        "contradictions": contradictions,
        "recoveryContextV2": recovery_context,
        "pendingMainReviews": pending_reviews,
        "recentMainReviews": recent_reviews,
        "operatorMessages": operator_messages,
        "latestDebatedThought": latest_thought or {},
        "createdAt": now,
    }


def update_autonomy(runtime: dict[str, Any], verification_status: str) -> dict[str, Any]:
    autonomy = runtime.get("autonomy") if isinstance(runtime.get("autonomy"), dict) else {}
    confidence = float(autonomy.get("confidence") or 0.45)
    window = list(autonomy.get("verificationWindow") or [])
    window.append(verification_status)
    window = window[-12:]
    if verification_status == "verified":
        confidence = min(1.0, confidence + 0.04)
    elif verification_status == "blocked":
        confidence = max(0.15, confidence - 0.05)
    elif verification_status == "partial":
        confidence = max(0.2, confidence - 0.03)
    else:
        confidence = max(0.1, confidence - 0.08)
    autonomy["confidence"] = round(confidence, 4)
    autonomy["verificationWindow"] = window
    runtime["autonomy"] = autonomy
    return runtime


def cmd_turn_end(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    turn_id = coerce_text(payload.get("turnId"))
    session_key = coerce_text(payload.get("sessionKey")) or "__no_session__"
    turn_row = conn.execute(
        """
        SELECT turn_id, session_key, agent_id, turn_mode, authority_class, verification_state, prompt_hash, prompt_preview, plan_summary, next_action, recovery_mode, created_at, updated_at
        FROM turn_plans WHERE turn_id = ? LIMIT 1;
        """,
        (turn_id,),
    ).fetchone()
    if not turn_row:
        return {
            "status": "FAIL",
            "reason": f"unknown turn_id: {turn_id}",
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": "",
            "verificationState": "failed",
        }
    turn_plan = {
        "turnId": str(turn_row["turn_id"]),
        "sessionKey": str(turn_row["session_key"]),
        "agentId": str(turn_row["agent_id"]),
        "turnMode": str(turn_row["turn_mode"]),
        "authorityClass": str(turn_row["authority_class"]),
        "verificationState": str(turn_row["verification_state"]),
        "promptHash": str(turn_row["prompt_hash"]),
        "promptPreview": str(turn_row["prompt_preview"]),
        "planSummary": str(turn_row["plan_summary"]),
        "nextAction": str(turn_row["next_action"]),
        "recoveryMode": bool(int(turn_row["recovery_mode"])),
        "createdAt": str(turn_row["created_at"]),
        "updatedAt": now_iso(),
    }
    success = bool(payload.get("success"))
    tool_names = [coerce_text(item) for item in list(payload.get("toolNames") or []) if coerce_text(item)]
    blocked_events = [
        {
            "toolName": coerce_text(item.get("toolName")),
            "reason": coerce_text(item.get("reason")),
            "at": coerce_text(item.get("at")),
        }
        for item in list(payload.get("blockedEvents") or [])
        if isinstance(item, dict) and (coerce_text(item.get("toolName")) or coerce_text(item.get("reason")))
    ]
    dispatch_rows = conn.execute(
        """
        SELECT dispatch_kind, status, source, preview, detail_json, evidence_json
        FROM dispatch_events
        WHERE turn_id = ?
        ORDER BY created_at ASC;
        """,
        (turn_id,),
    ).fetchall()
    dispatches = [
        {
            "kind": str(row["dispatch_kind"]),
            "status": str(row["status"]),
            "source": str(row["source"]),
            "preview": str(row["preview"]),
            "detailLines": json.loads(str(row["detail_json"] or "[]")),
            "evidencePaths": json.loads(str(row["evidence_json"] or "[]")),
        }
        for row in dispatch_rows
    ]
    seen_dispatches = {
        "|".join([coerce_text(item.get("kind")), coerce_text(item.get("source")), coerce_text(item.get("preview"))])
        for item in dispatches
    }
    for raw_dispatch in list(payload.get("dispatches") or []):
        dispatch = normalize_dispatch_dict(raw_dispatch)
        if not dispatch:
            continue
        dispatch_key = "|".join([dispatch["kind"], dispatch["source"], dispatch["preview"]])
        if dispatch_key in seen_dispatches:
            continue
        seen_dispatches.add(dispatch_key)
        dispatches.append(dispatch)
        conn.execute(
            """
            INSERT INTO dispatch_events(dispatch_id, turn_id, session_key, dispatch_kind, status, source, preview, detail_json, evidence_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                str(uuid.uuid4()),
                turn_id,
                session_key,
                dispatch["kind"],
                dispatch["status"],
                dispatch["source"],
                dispatch["preview"],
                json.dumps(dispatch["detailLines"], ensure_ascii=True),
                json.dumps(dispatch["evidencePaths"], ensure_ascii=True),
                now_iso(),
            ),
        )
    conn.commit()
    verification_status, verification_reason = infer_verification_status(success, tool_names, turn_plan, dispatches, blocked_events)
    verification = {
        "verificationId": str(uuid.uuid4()),
        "status": verification_status,
        "reason": verification_reason,
        "toolNames": tool_names,
        "createdAt": now_iso(),
    }
    conn.execute(
        """
        INSERT INTO turn_verifications(verification_id, turn_id, session_key, status, reason, tool_summary_json, blocked_json, commitments_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, '[]', ?);
        """,
        (
            verification["verificationId"],
            turn_id,
            session_key,
            verification_status,
            verification_reason,
            json.dumps(tool_names, ensure_ascii=True),
            json.dumps(blocked_events, ensure_ascii=True),
            verification["createdAt"],
        ),
    )
    conn.execute(
        "UPDATE turn_plans SET verification_state = ?, updated_at = ? WHERE turn_id = ?;",
        (verification_status, now_iso(), turn_id),
    )
    assistant_text = coerce_text(payload.get("assistantText"))
    prompt_text = coerce_text(payload.get("prompt"))
    commitment_updates = (
        maybe_extract_commitment_updates(prompt_text, assistant_text, turn_plan.get("nextAction", ""))
        if verification_status != "failed"
        else []
    )
    created_commitments = record_commitments(conn, session_key, turn_id, commitment_updates)
    conn.execute(
        "UPDATE turn_verifications SET commitments_json = ? WHERE verification_id = ?;",
        (json.dumps(created_commitments, ensure_ascii=True), verification["verificationId"]),
    )
    conn.commit()
    commitments = fetch_open_commitments(conn, limit=5)
    policy = load_policy(workspace)
    runtime = update_autonomy(load_runtime_state(conn, policy), verification_status)
    contradictions = scan_contradictions_internal(conn, workspace, session_key, runtime, commitments)
    if verification_status == "verified":
        self_model = build_self_model_from_state(runtime, commitments, contradictions, fetch_recent_verified_turns(conn, limit=6))
        stamp_self_model_metadata(self_model, "turn_end", turn_id, verification_reason)
        runtime["selfModel"] = self_model
        save_runtime_state(conn, runtime)
        record_self_model_version(conn, session_key, "turn_end", turn_id, True, self_model)
    else:
        self_model = load_latest_self_model(conn, runtime)
        runtime["selfModel"] = self_model
    runtime = compute_coherence(conn, runtime, session_key)
    runtime = refresh_idle_deliberation_runtime(conn, runtime)
    save_runtime_state(conn, runtime)
    idle_reflection = latest_idle_reflection(conn, surfaced_only=True)
    snapshot = record_recovery_snapshot(conn, session_key, turn_id, turn_plan, verification, commitments, dispatches, self_model, contradictions, idle_reflection)
    continuity_packet = write_continuity_packet(
        conn,
        workspace,
        session_key,
        "recovery",
        turn_id,
        runtime,
        commitments,
        latest_visible_turn_plan(conn, continuity_session_key(conn, session_key)),
        snapshot,
        f"turn-end {verification_status}: {verification_reason}",
        "recovery snapshot recorded at turn-end",
        "mixed" if verification_status in {"partial", "blocked", "failed"} else "runtime_inference",
    )
    continuity_view = build_continuity_runtime_view(continuity_packet, False, "latest continuity packet available")
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    save_runtime_state(conn, runtime)
    backvoice_runtime = runtime.get("backvoice") if isinstance(runtime.get("backvoice"), dict) else {}
    return {
        "status": "PASS",
        "reason": verification_reason,
        "turnId": turn_id,
        "verification": verification,
        "createdCommitments": created_commitments,
        "commitments": commitments,
        "recovery": snapshot,
        "selfModel": self_model,
        "contradictions": contradictions,
        "autonomy": runtime.get("autonomy") if isinstance(runtime.get("autonomy"), dict) else {},
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "evidencePaths": collect_evidence_paths(dispatches),
        "nextAction": coerce_text(turn_plan.get("nextAction")),
        "authorityClass": coerce_text(turn_plan.get("authorityClass")),
        "verificationState": verification_status,
        "blockedEvents": blocked_events,
        "provider": coerce_text(backvoice_runtime.get("activeProvider")),
        "winner": coerce_text(backvoice_runtime.get("lastWinner")),
        "shadow": coerce_text(backvoice_runtime.get("mode")).lower() == "shadow",
        "promotionState": coerce_text(backvoice_runtime.get("promotionState")),
        "promotionBlockers": coerce_string_list(backvoice_runtime.get("promotionBlockers"), max_items=12),
        "qualityGate": backvoice_runtime.get("qualityGate") if isinstance(backvoice_runtime.get("qualityGate"), dict) else {},
        "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
        "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
        "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
        "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
        "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
        "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
        "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
        "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
        "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
        "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
    }


def cmd_consult_backvoice(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    prompt = coerce_text(payload.get("prompt"))
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    backvoice_runtime = normalized_backvoice_runtime(runtime, policy)
    requested_provider = coerce_text(payload.get("provider")).lower() or "auto"
    if requested_provider == "openclaw" and bool(backvoice_runtime.get("openclawBackvoiceSuspended")):
        return {
            "status": "SKIP",
            "reason": "openclaw backvoice is suspended; codex-only routing is active",
            "evidencePaths": [],
            "nextAction": "use provider=auto or provider=codex",
            "authorityClass": AUTHORITY_DEFAULT,
            "verificationState": VERIFICATION_PENDING,
            "provider": "codex",
            "winner": "codex",
            "shadow": False,
            "promotionState": coerce_text(backvoice_runtime.get("promotionState")),
            "schemaValid": False,
            "latencyMs": 0,
            "promotionBlockers": coerce_string_list(backvoice_runtime.get("promotionBlockers"), max_items=12),
            "qualityGate": backvoice_runtime.get("qualityGate") if isinstance(backvoice_runtime.get("qualityGate"), dict) else {},
            "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
            "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
            "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
            "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
            "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
            "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
            "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
            "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
            "continuityConsumptionState": runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
            "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
            "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
        }
    turn_mode = classify_turn_mode(prompt, "main")
    authority_class = choose_authority_class(prompt, policy, float(((runtime.get("autonomy") or {}) if isinstance(runtime.get("autonomy"), dict) else {}).get("confidence") or 0.45))
    consult = maybe_consult_backvoice(
        conn,
        workspace,
        prompt,
        turn_mode,
        authority_class,
        None,
        policy,
        runtime,
        coerce_text(payload.get("sessionKey")) or "__no_session__",
        coerce_text(payload.get("turnId")) or str(uuid.uuid4()),
        requested_provider=requested_provider or "auto",
        source="me_anna_ctl.consult-backvoice",
        payload=payload,
    )
    if not consult:
        runtime = load_runtime_state(conn, policy)
        return {
            "status": "SKIP",
            "reason": "backvoice not required",
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": authority_class,
            "verificationState": VERIFICATION_PENDING,
            "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
            "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
            "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
            "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
            "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
            "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
            "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
            "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
            "continuityConsumptionState": runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
            "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
            "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
        }
    runtime = load_runtime_state(conn, policy)
    backvoice_runtime = normalized_backvoice_runtime(runtime, policy)
    return {
        "status": "PASS" if consult["dispatch"].status == "pass" else consult["dispatch"].status.upper(),
        "reason": consult["dispatch"].preview,
        "dispatch": consult["dispatch"].as_dict(),
        "evidencePaths": consult["dispatch"].evidence_paths,
        "nextAction": "",
        "authorityClass": authority_class,
        "verificationState": VERIFICATION_PENDING,
        "provider": coerce_text(consult.get("provider")),
        "winner": coerce_text(consult.get("winner")),
        "shadow": bool(consult.get("shadow")),
        "promotionState": coerce_text(consult.get("promotionState")),
        "schemaValid": bool(consult.get("schemaValid")),
        "latencyMs": int(consult.get("latencyMs") or 0),
        "mode": coerce_text(backvoice_runtime.get("mode")),
        "fallbackEnabled": bool(backvoice_runtime.get("fallbackEnabled")),
        "openclawBackvoiceSuspended": bool(backvoice_runtime.get("openclawBackvoiceSuspended")),
        "shadowExecutionEnabled": bool(backvoice_runtime.get("shadowExecutionEnabled")),
        "promotionBlockers": coerce_string_list(backvoice_runtime.get("promotionBlockers"), max_items=12),
        "qualityGate": backvoice_runtime.get("qualityGate") if isinstance(backvoice_runtime.get("qualityGate"), dict) else {},
        "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
        "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
        "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
        "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
        "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
        "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
        "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
        "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
        "continuityConsumptionState": runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
        "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
        "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
    }


def cmd_probe_body(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    prompt = coerce_text(payload.get("prompt"))
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    dispatch = maybe_probe_body(conn, workspace, prompt, classify_turn_mode(prompt, "main"), policy)
    if not dispatch:
        return {
            "status": "SKIP",
            "reason": "body probe not required",
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": AUTHORITY_DEFAULT,
            "verificationState": VERIFICATION_PENDING,
        }
    return {
        "status": "PASS" if dispatch.status == "pass" else dispatch.status.upper(),
        "reason": dispatch.preview,
        "dispatch": dispatch.as_dict(),
        "evidencePaths": dispatch.evidence_paths,
        "nextAction": "",
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def build_idle_brief(
    mode: str,
    idle_minutes: int,
    self_model: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    memories: list[dict[str, Any]],
) -> str:
    lines = [
        f"Idle minutes: {idle_minutes}",
        f"Self model: {render_self_model_digest(self_model)}",
    ]
    for item in commitments[:4]:
        lines.append(f"Commitment: [{coerce_text(item.get('status'))}] {coerce_text(item.get('title'))} -> {coerce_text(item.get('nextAction'))}")
    for item in contradictions[:3]:
        lines.append(f"Contradiction: {coerce_text(item.get('summary'))}")
    for item in memories[:4]:
        lines.append(f"Relevant memory: [{coerce_text(item.get('memoryClass'))}] {coerce_text(item.get('title'))} -> {coerce_text(item.get('summary'))}")
    if recovery and recovery.get("summary"):
        lines.append(f"Recovery anchor: {coerce_text(recovery.get('summary'))}")
    lines.append("Suggest commitments only; do not create real commitments.")
    lines.append("Never take execution authority; main remains the only executor.")
    if mode == "dream":
        lines.append("Connect distant themes, operator trajectory, and unresolved tensions.")
    else:
        lines.append("Identify the highest-value missing question or bounded next probe.")
    return "\n".join([line for line in lines if line]).strip()


def approved_idle_memory_class(mode: str) -> str:
    return "relational" if mode == "dream" else "semantic"


def apply_main_review_effects(
    conn: sqlite3.Connection,
    session_key: str,
    queue_item: dict[str, Any],
    review: dict[str, Any],
    self_model: dict[str, Any],
    runtime: dict[str, Any],
    policy: dict[str, Any],
) -> tuple[dict[str, Any], list[str]]:
    evidence_paths = dedupe_strings(
        [coerce_text(queue_item.get("scratchPath")), *coerce_string_list(queue_item.get("evidencePaths"), max_items=8)],
        max_items=12,
    )
    created_candidates: list[str] = []
    if coerce_text(review.get("memoryImpact")).lower() in {"candidate_memory", "self_model_update"}:
        created_candidates.append(
            score_candidate_only(
                conn,
                session_key,
                coerce_text(queue_item.get("queueId")) or str(uuid.uuid4()),
                approved_idle_memory_class(coerce_text(queue_item.get("mode"))),
                coerce_text(queue_item.get("title")),
                coerce_text(queue_item.get("summary")),
                float(queue_item.get("significance") or 0.0),
                evidence_paths,
            )
        )
    if coerce_text(review.get("memoryImpact")).lower() == "self_model_update" or coerce_text(review.get("decision")).startswith("promote_"):
        themes = dedupe_strings(
            [
                *coerce_string_list(self_model.get("activeThemes"), max_items=6),
                *keyword_tokens(" ".join([coerce_text(queue_item.get("title")), coerce_text(queue_item.get("summary"))]), max_items=4),
            ],
            max_items=8,
        )
        priorities = dedupe_strings(
            [
                *coerce_string_list(self_model.get("currentPriorities"), max_items=6),
                coerce_text(review.get("boundedNextAction")),
            ],
            max_items=8,
        )
        self_model["activeThemes"] = themes
        self_model["currentPriorities"] = priorities
        if coerce_text(review.get("coherenceImpact")):
            self_model["identitySummary"] = coerce_text(self_model.get("identitySummary")) or "ME-ANNA is an operator-facing runtime with main as the only execution authority."
        stamp_self_model_metadata(
            self_model,
            "main_idle_review",
            coerce_text(queue_item.get("queueId")),
            f"{coerce_text(queue_item.get('title'))} -> {coerce_text(review.get('decision'))}",
        )
        runtime["selfModel"] = self_model
        save_runtime_state(conn, runtime)
        record_self_model_version(conn, session_key, "main_idle_review", coerce_text(queue_item.get("queueId")), True, self_model)
    return runtime, created_candidates


def maybe_queue_urgent_system_alert(
    conn: sqlite3.Connection,
    session_key: str,
    source_mode: str,
    title: str,
    summary: str,
    next_action: str,
    evidence_paths: list[str],
) -> dict[str, Any]:
    reflection = {
        "reflectionId": str(uuid.uuid4()),
        "sessionKey": session_key,
        "mode": source_mode,
        "title": title,
        "summary": summary,
        "scratchPath": "",
        "packetId": "",
        "significance": 1.0,
        "surfaced": False,
    }
    queue_meta = record_idle_queue_item(
        conn,
        reflection,
        "urgent_system_risk",
        {"suggestedNextAction": next_action, "systemAlert": True},
        evidence_paths,
    )
    return {
        "queuedForDeliberation": True,
        "queueId": coerce_text(queue_meta.get("queueId")),
        "deliveryState": "pending_main",
    }


def process_idle_main_review(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    queue_item: dict[str, Any],
    backvoice_review: dict[str, Any],
    self_model: dict[str, Any],
    commitments: list[dict[str, Any]],
    contradictions: list[dict[str, Any]],
    recovery: dict[str, Any] | None,
    memories: list[dict[str, Any]],
    policy: dict[str, Any],
    runtime: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    idle_session_key = coerce_text(queue_item.get("sessionKey")) or "__idle__"
    continuity_view = consume_latest_continuity_packet(conn, idle_session_key, "idle", mutate=True, workspace=workspace)
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    main_review = run_main_idle_review(
        workspace,
        queue_item,
        backvoice_review,
        self_model,
        commitments,
        contradictions,
        recovery,
        memories,
        policy,
        continuity_block=render_continuity_context_block(continuity_view),
    )
    review_id = str(uuid.uuid4())
    created_at = now_iso()
    conn.execute(
        """
        INSERT INTO idle_main_reviews(review_id, queue_id, reflection_id, session_key, status, decision, operator_summary, why_now, bounded_next_action, memory_impact, commitment_handling, coherence_impact, raw_text, evidence_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            review_id,
            coerce_text(queue_item.get("queueId")),
            coerce_text(queue_item.get("reflectionId")),
            coerce_text(queue_item.get("sessionKey")) or "__idle__",
            coerce_text(main_review.get("status")) or "fail",
            coerce_text(main_review.get("decision")),
            coerce_text(main_review.get("operatorSummary")),
            coerce_text(main_review.get("whyNow")),
            coerce_text(main_review.get("boundedNextAction")),
            coerce_text(main_review.get("memoryImpact")),
            coerce_text(main_review.get("commitmentHandling")),
            coerce_text(main_review.get("coherenceImpact")),
            coerce_text(main_review.get("rawText")),
            json.dumps(coerce_string_list(main_review.get("evidencePaths"), max_items=12), ensure_ascii=True),
            created_at,
        ),
    )
    conn.commit()
    updated_runtime, candidate_ids = apply_main_review_effects(conn, idle_session_key, queue_item, main_review, self_model, runtime, policy)
    continuity_packet = write_continuity_packet(
        conn,
        workspace,
        idle_session_key,
        "idle",
        review_id,
        updated_runtime,
        fetch_open_commitments(conn, limit=5),
        latest_visible_turn_plan(conn, continuity_session_key(conn, idle_session_key)),
        last_snapshot(conn, continuity_session_key(conn, idle_session_key)),
        f"idle-main-review {coerce_text(main_review.get('decision'))}: {coerce_text(main_review.get('operatorSummary')) or coerce_text(queue_item.get('title'))}",
        "idle review main synthesis",
        "mixed",
    )
    continuity_view = build_continuity_runtime_view(continuity_packet, False, "latest continuity packet available")
    updated_runtime = apply_continuity_runtime_view(updated_runtime, continuity_view)
    save_runtime_state(conn, updated_runtime)
    return (
        {
            "reviewId": review_id,
            "status": coerce_text(main_review.get("status")) or "fail",
            "decision": coerce_text(main_review.get("decision")),
            "operatorSummary": coerce_text(main_review.get("operatorSummary")),
            "whyNow": coerce_text(main_review.get("whyNow")),
            "boundedNextAction": coerce_text(main_review.get("boundedNextAction")),
            "memoryImpact": coerce_text(main_review.get("memoryImpact")),
            "commitmentHandling": coerce_text(main_review.get("commitmentHandling")),
            "coherenceImpact": coerce_text(main_review.get("coherenceImpact")),
            "rawText": coerce_text(main_review.get("rawText")),
            "evidencePaths": coerce_string_list(main_review.get("evidencePaths"), max_items=12),
            "candidateIds": candidate_ids,
            "createdAt": created_at,
            "continuityState": updated_runtime.get("continuityState") if isinstance(updated_runtime.get("continuityState"), dict) else {},
            "latestContinuityPacket": updated_runtime.get("latestContinuityPacket") if isinstance(updated_runtime.get("latestContinuityPacket"), dict) else {},
        },
        updated_runtime,
        candidate_ids,
    )

def execute_idle_cycle(args: argparse.Namespace, mode: str) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    session_key = coerce_text(payload.get("sessionKey")) or "__idle__"
    force = bool(payload.get("force"))
    commitments = fetch_open_commitments(conn, limit=6)
    recovery = last_snapshot(conn, session_key) or latest_idle_reflection(conn, surfaced_only=True) or {}
    contradictions = scan_contradictions_internal(conn, workspace, session_key, runtime, commitments)
    eligible, reason, idle_minutes = idle_cycle_eligibility(workspace, mode, runtime, commitments, recovery if isinstance(recovery, dict) and recovery.get("summary") else None, policy, force)
    if not eligible:
        queue_meta = {"queuedForDeliberation": False, "queueId": "", "deliveryState": ""}
        recovery_status = coerce_text((recovery or {}).get("status")).lower() if isinstance(recovery, dict) else ""
        if recovery_status in {"blocked", "failed"}:
            queue_meta = maybe_queue_urgent_system_alert(
                conn,
                session_key,
                f"{mode}_skip",
                f"recovery is {recovery_status}",
                coerce_text((recovery or {}).get("summary")) or f"The runtime recovery state is {recovery_status}, so idle cognition is standing down.",
                coerce_text((recovery or {}).get("nextAction")) or "Review the latest recovery snapshot and unblock the runtime before resuming idle reflection.",
                collect_evidence_paths((recovery or {}).get("dispatches") or []),
            )
        elif reason == "urgent commitments suppress idle cognition":
            urgent_titles = [coerce_text(item.get("title")) for item in commitments if coerce_text(item.get("kind")).lower() in {"urgent", "runtime_recovery"}]
            queue_meta = maybe_queue_urgent_system_alert(
                conn,
                session_key,
                f"{mode}_skip",
                "urgent runtime commitments are open",
                normalize_preview("; ".join(urgent_titles), 220) or "Idle reflection is suppressed because urgent runtime commitments are still open.",
                "Review the open urgent commitments and clear or defer them before resuming idle cognition.",
                [],
            )
        runtime = update_idle_runtime_state(runtime, mode, "", False, skip_reason=reason)
        runtime = compute_coherence(conn, runtime, session_key)
        runtime = refresh_idle_deliberation_runtime(conn, runtime)
        save_runtime_state(conn, runtime)
        return {
            "status": "SKIP",
            "reason": reason,
            "mode": mode,
            "provider": coerce_text((runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}).get("provider")) or "codex",
            "selfModel": load_latest_self_model(conn, runtime),
            "contradictions": contradictions,
            "idleCognition": runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {},
            "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
            "surfaced": False,
            "packetId": "",
            "significance": 0.0,
            "scratchPath": "",
            "memoryCandidateIds": [],
            "skipReason": reason,
            "alertCreated": False,
            "alertId": "",
            "alertSeverity": "",
            "alertChannel": "",
            "queuedForDeliberation": bool(queue_meta.get("queuedForDeliberation")),
            "queueId": coerce_text(queue_meta.get("queueId")),
            "backvoiceReviewState": "pending_backvoice" if queue_meta.get("queuedForDeliberation") else "",
            "mainReviewState": "pending_main" if queue_meta.get("queuedForDeliberation") else "",
            "deliveryState": coerce_text(queue_meta.get("deliveryState")),
            "bypassedMain": False,
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": AUTHORITY_DEFAULT,
            "verificationState": VERIFICATION_PENDING,
        }

    self_model = load_latest_self_model(conn, runtime)
    memories = retrieve_relevant_memory(conn, mode, commitments, contradictions, self_model=self_model, limit=5)
    brief = build_idle_brief(mode, idle_minutes, self_model, commitments, contradictions, recovery if isinstance(recovery, dict) else None, memories)
    result = run_codex_idle_provider(
        workspace,
        mode,
        brief,
        source=f"me_anna_ctl.{mode}-cycle",
        freshness_sensitive=bool(payload.get("freshnessSensitive")) or is_freshness_sensitive_prompt(brief, payload),
        policy=policy,
    )
    title = coerce_text(result.get("title")) or f"{mode.title()} reflection"
    summary = coerce_text(result.get("summary")) or f"{mode.title()} reflection unavailable"
    significance = float(result.get("significance") or 0.0)
    scratch_rel = idle_scratch_rel(mode, title)
    scratch_abs = workspace / pathlib.Path(scratch_rel)
    ensure_parent(scratch_abs)
    surface_threshold = float((idle_cognition_cfg(policy).get("surface_significance_threshold") or 0.72))
    surfaced = (
        coerce_text(result.get("status")).lower() == "pass"
        and int(result.get("mutationAttempts") or 0) == 0
        and (bool(payload.get("forceSurface")) or significance >= surface_threshold)
    )
    scratch_abs.write_text(render_idle_markdown(mode, result, significance, surfaced), encoding="utf-8")
    packet_id = ""
    evidence_paths = [scratch_rel, *coerce_string_list(result.get("artifactPaths"), max_items=8)]
    if surfaced:
        packet_id, packet_paths = surface_idle_packet(workspace, mode, result, scratch_rel, idle_minutes, significance)
        evidence_paths = dedupe_strings([*evidence_paths, *packet_paths], max_items=12)
    memory_candidate_ids: list[str] = []
    reflection_meta = record_idle_reflection(
        conn,
        session_key,
        mode,
        "codex",
        coerce_text(result.get("status")).lower() or "fail",
        title,
        summary,
        coerce_string_list(result.get("questions"), max_items=1)[0] if coerce_string_list(result.get("questions"), max_items=1) else "",
        significance,
        surfaced,
        packet_id,
        scratch_rel,
        memory_candidate_ids,
        {
            "questions": coerce_string_list(result.get("questions"), max_items=6),
            "insights": coerce_string_list(result.get("insights"), max_items=6),
            "suggestedCommitments": result.get("suggestedCommitments") if isinstance(result.get("suggestedCommitments"), list) else [],
            "suggestedNextAction": coerce_text(result.get("suggestedNextAction")),
        },
        evidence_paths,
    )
    queue_meta = record_idle_queue_item(
        conn,
        {
            **reflection_meta,
            "sessionKey": session_key,
            "mode": mode,
            "title": title,
            "summary": summary,
            "scratchPath": scratch_rel,
            "packetId": packet_id,
            "significance": significance,
            "surfaced": surfaced,
        },
        "important",
        {
            "questions": coerce_string_list(result.get("questions"), max_items=6),
            "insights": coerce_string_list(result.get("insights"), max_items=6),
            "suggestedCommitments": result.get("suggestedCommitments") if isinstance(result.get("suggestedCommitments"), list) else [],
            "suggestedNextAction": coerce_text(result.get("suggestedNextAction")),
        },
        evidence_paths,
    )
    runtime = update_idle_runtime_state(runtime, mode, title, surfaced, skip_reason="")
    runtime = refresh_idle_cooldowns(runtime, policy, mode)
    runtime = compute_coherence(conn, runtime, session_key)
    runtime = refresh_idle_deliberation_runtime(conn, runtime)
    save_runtime_state(conn, runtime)
    return {
        "status": "PASS" if coerce_text(result.get("status")).lower() == "pass" else coerce_text(result.get("status")).upper() or "WARN",
        "reason": summary,
        "mode": mode,
        "provider": coerce_text(result.get("provider")) or "codex-idle",
        "reflection": reflection_meta,
        "selfModel": self_model,
        "contradictions": contradictions,
        "idleCognition": runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {},
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "title": title,
        "summary": summary,
        "questions": coerce_string_list(result.get("questions"), max_items=6),
        "insights": coerce_string_list(result.get("insights"), max_items=6),
        "suggestedCommitments": result.get("suggestedCommitments") if isinstance(result.get("suggestedCommitments"), list) else [],
        "suggestedNextAction": coerce_text(result.get("suggestedNextAction")),
        "significance": significance,
        "surfaced": surfaced,
        "packetId": packet_id,
        "scratchPath": scratch_rel,
        "memoryCandidateIds": memory_candidate_ids,
        "skipReason": "",
        "alertCreated": False,
        "alertId": "",
        "alertSeverity": "",
        "alertChannel": "",
        "queuedForDeliberation": True,
        "queueId": coerce_text(queue_meta.get("queueId")),
        "backvoiceReviewState": "pending_backvoice",
        "mainReviewState": "",
        "deliveryState": "",
        "bypassedMain": False,
        "schemaValid": bool(result.get("schemaValid")),
        "latencyMs": int(result.get("latencyMs") or 0),
        "evidencePaths": evidence_paths,
        "nextAction": coerce_text(result.get("suggestedNextAction")),
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def cmd_dream_cycle(args: argparse.Namespace) -> dict[str, Any]:
    return execute_idle_cycle(args, "dream")


def cmd_curiosity_cycle(args: argparse.Namespace) -> dict[str, Any]:
    return execute_idle_cycle(args, "curiosity")


def cmd_identity_audit(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    session_key = coerce_text(payload.get("sessionKey")) or "__idle__"
    commitments = fetch_open_commitments(conn, limit=6)
    contradictions = fetch_open_contradictions(conn, limit=8)
    self_model = load_latest_self_model(conn, runtime)
    recent_turns = fetch_recent_verified_turns(conn, limit=6)
    findings: list[str] = []
    if commitments and not coerce_string_list(self_model.get("currentPriorities"), max_items=6):
        findings.append("Active commitments exist but the self-model has no current priorities.")
    if contradictions and not coerce_string_list(self_model.get("unresolvedContradictions"), max_items=6):
        findings.append("Open contradictions exist but the self-model is not naming them.")
    recent_tokens = set(keyword_tokens(" ".join([coerce_text(item.get("promptPreview")) for item in recent_turns]), max_items=6))
    theme_tokens = set(keyword_tokens(" ".join(coerce_string_list(self_model.get("activeThemes"), max_items=6)), max_items=6))
    if recent_tokens and not (recent_tokens & theme_tokens):
        findings.append("Recent verified behavior is not represented in the self-model themes.")
    if not coerce_text(self_model.get("operatorRelationshipSummary")):
        findings.append("Operator relationship summary is empty.")
    title = "Identity audit"
    scratch_rel = idle_scratch_rel("identity_audit", title)
    scratch_abs = workspace / pathlib.Path(scratch_rel)
    ensure_parent(scratch_abs)
    audit_payload = {
        "title": title,
        "summary": "Identity audit found drift." if findings else "Identity audit found no material drift.",
        "questions": [],
        "insights": findings or ["Self-model and recent behavior are aligned enough for current continuity needs."],
        "suggestedCommitments": [],
        "suggestedNextAction": "Review drift findings and restate the self-model if needed." if findings else "No immediate self-model restatement required.",
    }
    scratch_abs.write_text(render_idle_markdown("identity_audit", audit_payload, 0.8 if findings else 0.4, False), encoding="utf-8")
    if findings:
        ensure_contradiction(
            conn,
            session_key,
            "identity_drift",
            "Identity audit detected self-model drift",
            "; ".join(findings[:3]),
            [scratch_rel],
            [scratch_rel],
        )
    contradictions = fetch_open_contradictions(conn, limit=8)
    reflection_meta = record_idle_reflection(
        conn,
        session_key,
        "identity_audit",
        "controller",
        "warn" if findings else "pass",
        title,
        audit_payload["summary"],
        "",
        0.8 if findings else 0.4,
        False,
        "",
        scratch_rel,
        [],
        {"findings": findings},
        [scratch_rel],
    )
    runtime = update_idle_runtime_state(runtime, "identity_audit", title, False, skip_reason="")
    runtime = compute_coherence(conn, runtime, session_key)
    save_runtime_state(conn, runtime)
    return {
        "status": "WARN" if findings else "PASS",
        "reason": audit_payload["summary"],
        "mode": "identity_audit",
        "provider": "controller",
        "reflection": reflection_meta,
        "selfModel": self_model,
        "contradictions": contradictions,
        "idleCognition": runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {},
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "findings": findings,
        "surfaced": False,
        "packetId": "",
        "significance": 0.8 if findings else 0.4,
        "scratchPath": scratch_rel,
        "memoryCandidateIds": [],
        "skipReason": "",
        "evidencePaths": [scratch_rel],
        "nextAction": audit_payload["suggestedNextAction"],
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def latest_backvoice_review_for_queue(conn: sqlite3.Connection, queue_id: str) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT review_id, provider, winner, shadow, promotion_state, status, decision, disposition, summary, next_action, risks_json, contradictions_json, evidence_json, created_at
        FROM idle_backvoice_reviews
        WHERE queue_id = ?
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (queue_id,),
    ).fetchone()
    if not row:
        return None
    return {
        "reviewId": str(row["review_id"]),
        "provider": str(row["provider"]),
        "winner": str(row["winner"]),
        "shadow": bool(int(row["shadow"] or 0)),
        "promotionState": str(row["promotion_state"]),
        "status": str(row["status"]),
        "decision": str(row["decision"]),
        "disposition": str(row["disposition"]),
        "summary": str(row["summary"]),
        "nextAction": str(row["next_action"]),
        "risks": read_json_text_to_object(row["risks_json"], []),
        "contradictions": read_json_text_to_object(row["contradictions_json"], []),
        "evidencePaths": read_json_text_to_object(row["evidence_json"], []),
        "createdAt": str(row["created_at"]),
    }


def latest_main_review_for_queue(conn: sqlite3.Connection, queue_id: str) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT review_id, status, decision, operator_summary, why_now, bounded_next_action, memory_impact, commitment_handling, coherence_impact, created_at
        FROM idle_main_reviews
        WHERE queue_id = ?
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (queue_id,),
    ).fetchone()
    if not row:
        return None
    return {
        "reviewId": str(row["review_id"]),
        "status": str(row["status"]),
        "decision": str(row["decision"]),
        "operatorSummary": str(row["operator_summary"]),
        "whyNow": str(row["why_now"]),
        "boundedNextAction": str(row["bounded_next_action"]),
        "memoryImpact": str(row["memory_impact"]),
        "commitmentHandling": str(row["commitment_handling"]),
        "coherenceImpact": str(row["coherence_impact"]),
        "createdAt": str(row["created_at"]),
    }


def build_bypass_operator_message(queue_item: dict[str, Any], backvoice_review: dict[str, Any]) -> tuple[str, str, str]:
    title = coerce_text(queue_item.get("title")) or "urgent system risk"
    summary = coerce_text(backvoice_review.get("summary")) or coerce_text(queue_item.get("summary")) or "An urgent runtime risk remained unresolved."
    why_now = "Main review did not complete before the urgent failover window expired."
    next_action = coerce_text(backvoice_review.get("nextAction")) or "Inspect the latest recovery and runtime state now."
    return title, "\n".join([f"I need your attention: {title}", summary, f"Next: {next_action}"]).strip(), why_now


def idle_deliberation_drain_internal(args: argparse.Namespace, payload: dict[str, Any]) -> dict[str, Any]:
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    max_items = max(1, int(payload.get("maxItems") or 1))
    timeout_seconds = int((idle_cognition_cfg(policy).get("provider_timeout_seconds") or 21600))
    acquired, lock_state = acquire_idle_deliberation_lock(conn, "idle-deliberation-drain", timeout_seconds=timeout_seconds)
    if not acquired:
        runtime = refresh_idle_deliberation_runtime(conn, load_runtime_state(conn, policy))
        idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
        if bool(idle_deliberation.get("staleLock")) and coerce_text(lock_state.get("lockId")):
            release_idle_deliberation_lock(conn, coerce_text(lock_state.get("lockId")))
            acquired, lock_state = acquire_idle_deliberation_lock(conn, "idle-deliberation-drain", timeout_seconds=timeout_seconds)
            if acquired:
                runtime = refresh_idle_deliberation_runtime(conn, load_runtime_state(conn, policy))
                save_runtime_state(conn, runtime)
        if not acquired:
            idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
            next_action = "clear the stale deliberation lock or rerun the drain" if bool(idle_deliberation.get("staleLock")) else "wait for the active deliberation lock to clear"
            reason = (
                f"deliberation lock stale: {coerce_text(idle_deliberation.get('staleReason'))}"
                if bool(idle_deliberation.get("staleLock"))
                else f"deliberation lock active: {coerce_text(lock_state.get('owner'))}"
            )
            return {
                "status": "SKIP",
                "reason": reason,
                "idleDeliberation": idle_deliberation,
                "processed": [],
                "evidencePaths": [],
                "nextAction": next_action,
                "authorityClass": AUTHORITY_DEFAULT,
                "verificationState": VERIFICATION_PENDING,
            }
    processed: list[dict[str, Any]] = []
    try:
        for _ in range(max_items):
            queue_item = fetch_idle_queue_item(conn, coerce_text(payload.get("queueId"))) if coerce_text(payload.get("queueId")) and not processed else next_idle_queue_item(conn)
            if not queue_item:
                break
            runtime = load_runtime_state(conn, policy)
            session_key = coerce_text(queue_item.get("sessionKey")) or "__idle__"
            self_model = load_latest_self_model(conn, runtime)
            commitments = fetch_open_commitments(conn, limit=6)
            contradictions = fetch_open_contradictions(conn, limit=8)
            recovery = last_snapshot(conn, session_key)
            memories = retrieve_relevant_memory(conn, "main_review", commitments, contradictions, self_model=self_model, limit=6)
            backvoice_review = latest_backvoice_review_for_queue(conn, coerce_text(queue_item.get("queueId")))
            if not backvoice_review:
                backvoice_review = run_idle_backvoice_review(
                    conn,
                    workspace,
                    queue_item,
                    self_model,
                    commitments,
                    contradictions,
                    recovery,
                    memories,
                    policy,
                    runtime,
                )
                failover_after = ""
                if coerce_text(backvoice_review.get("disposition")) == "urgent_system_risk":
                    failover_after = (now_utc() + timedelta(minutes=max(1, int((idle_deliberation_cfg(policy).get("failover_window_minutes") or 10))))).isoformat().replace("+00:00", "Z")
                queue_item = update_idle_queue_item(
                    conn,
                    coerce_text(queue_item.get("queueId")),
                    state="pending_main",
                    severityHint="urgent_system_risk" if coerce_text(backvoice_review.get("disposition")) == "urgent_system_risk" else "important",
                    backvoiceReviewId=coerce_text(backvoice_review.get("reviewId")),
                    failoverAfter=failover_after,
                    evidencePaths=dedupe_strings([*coerce_string_list(queue_item.get("evidencePaths"), max_items=8), *coerce_string_list(backvoice_review.get("evidencePaths"), max_items=8)], max_items=12),
                ) or queue_item
            if coerce_text(queue_item.get("state")) != "pending_main":
                processed.append({"queueId": coerce_text(queue_item.get("queueId")), "state": coerce_text(queue_item.get("state"))})
                continue
            main_review, runtime, candidate_ids = process_idle_main_review(
                conn,
                workspace,
                queue_item,
                backvoice_review,
                self_model,
                commitments,
                contradictions,
                recovery,
                memories,
                policy,
                runtime,
            )
            message_meta: dict[str, Any] = {}
            decision = coerce_text(main_review.get("decision"))
            state = "archived"
            if not decision:
                state = "pending_main" if coerce_text(queue_item.get("severityHint")) == "urgent_system_risk" else "hold"
            elif decision == "hold":
                state = "hold"
            elif decision in {"promote_important", "promote_urgent_system_risk"}:
                severity = "urgent_system_risk" if decision == "promote_urgent_system_risk" else "important"
                message_meta = create_operator_message(
                    conn,
                    queue_item,
                    severity,
                    coerce_text(queue_item.get("title")),
                    coerce_text(main_review.get("operatorSummary")) or coerce_text(queue_item.get("summary")),
                    coerce_text(main_review.get("whyNow")),
                    coerce_text(main_review.get("boundedNextAction")),
                    "telegram",
                    coerce_text(backvoice_review.get("reviewId")),
                    coerce_text(main_review.get("reviewId")),
                    dedupe_strings([*coerce_string_list(queue_item.get("evidencePaths"), max_items=8), *coerce_string_list(main_review.get("evidencePaths"), max_items=8)], max_items=12),
                )
                state = "message_queued"
            queue_item = update_idle_queue_item(
                conn,
                coerce_text(queue_item.get("queueId")),
                state=state,
                mainReviewId=coerce_text(main_review.get("reviewId")),
                operatorMessageId=coerce_text(message_meta.get("messageId")),
                evidencePaths=dedupe_strings([*coerce_string_list(queue_item.get("evidencePaths"), max_items=8), *coerce_string_list(main_review.get("evidencePaths"), max_items=8)], max_items=12),
            ) or queue_item
            runtime = compute_coherence(conn, runtime, session_key)
            runtime = refresh_idle_deliberation_runtime(conn, runtime)
            idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
            idle_deliberation["lastDrainedAt"] = now_iso()
            runtime["idleDeliberation"] = idle_deliberation
            save_runtime_state(conn, runtime)
            processed.append(
                {
                    "queueId": coerce_text(queue_item.get("queueId")),
                    "backvoiceReview": backvoice_review,
                    "mainReview": main_review,
                    "message": message_meta,
                    "memoryCandidateIds": candidate_ids,
                    "state": coerce_text(queue_item.get("state")),
                }
            )
    finally:
        release_idle_deliberation_lock(conn, coerce_text(lock_state.get("lockId")))
    runtime = refresh_idle_deliberation_runtime(conn, load_runtime_state(conn, policy))
    save_runtime_state(conn, runtime)
    return {
        "status": "PASS",
        "reason": "idle deliberation drain completed" if processed else "no idle thoughts were pending",
        "processed": processed,
        "idleDeliberation": runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {},
        "evidencePaths": dedupe_strings(
            [
                *[coerce_text(item.get("queueId")) for item in processed],
                *[coerce_text(((item.get("message") or {}) if isinstance(item.get("message"), dict) else {}).get("messageId")) for item in processed],
            ],
            max_items=12,
        ),
        "nextAction": "deliver queued operator messages" if any((item.get("message") or {}).get("messageId") for item in processed) else "",
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def cmd_idle_deliberation_drain(args: argparse.Namespace) -> dict[str, Any]:
    return idle_deliberation_drain_internal(args, parse_json_stdin())


def cmd_idle_main_review(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    payload["maxItems"] = 1
    return idle_deliberation_drain_internal(args, payload)


def cmd_deliver_operator_messages(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    dry_run = bool(payload.get("dryRun"))
    max_items = max(1, int(payload.get("maxItems") or 6))
    failover_minutes = max(1, int((idle_deliberation_cfg(policy).get("failover_window_minutes") or 10)))
    bypassed: list[dict[str, Any]] = []
    pending_bypass = conn.execute(
        """
        SELECT queue_id
        FROM idle_deliberation_queue
        WHERE state = 'pending_main'
          AND severity_hint = 'urgent_system_risk'
          AND failover_after != ''
          AND failover_after <= ?
          AND operator_message_id = ''
        ORDER BY created_at ASC;
        """,
        (now_iso(),),
    ).fetchall()
    for row in pending_bypass:
        queue_item = fetch_idle_queue_item(conn, str(row["queue_id"]))
        if not queue_item:
            continue
        backvoice_review = latest_backvoice_review_for_queue(conn, coerce_text(queue_item.get("queueId"))) or {}
        title, message_text, why_now = build_bypass_operator_message(queue_item, backvoice_review)
        message_meta = create_operator_message(
            conn,
            queue_item,
            "urgent_system_risk",
            title,
            message_text,
            why_now,
            coerce_text(backvoice_review.get("nextAction")) or "Inspect the urgent runtime risk now.",
            "telegram",
            coerce_text(backvoice_review.get("reviewId")),
            "",
            dedupe_strings([*coerce_string_list(queue_item.get("evidencePaths"), max_items=8), *coerce_string_list(backvoice_review.get("evidencePaths"), max_items=8)], max_items=12),
            bypassed_main=True,
        )
        surface_main_awareness_packet(
            workspace,
            f"Bypassed main: {title}",
            message_text,
            coerce_text(backvoice_review.get("nextAction")) or "Review the urgent bypass message that was sent.",
            coerce_text(queue_item.get("scratchPath")),
            coerce_string_list(queue_item.get("evidencePaths"), max_items=8),
        )
        update_idle_queue_item(
            conn,
            coerce_text(queue_item.get("queueId")),
            state="message_queued",
            operatorMessageId=coerce_text(message_meta.get("messageId")),
            bypassedMain=True,
        )
        bypassed.append({"queueId": coerce_text(queue_item.get("queueId")), "messageId": coerce_text(message_meta.get("messageId"))})
    rows = conn.execute(
        """
        SELECT message_id, deliver_after
        FROM operator_messages
        WHERE status = 'pending'
          AND (deliver_after = '' OR deliver_after <= ?)
        ORDER BY created_at ASC
        LIMIT ?;
        """,
        (now_iso(), max_items),
    ).fetchall()
    deliveries: list[dict[str, Any]] = []
    for row in rows:
        command = [sys.executable, str(workspace / pathlib.Path("brain/tools/me_anna_notify.py")), "--workspace", str(workspace), "--message-id", str(row["message_id"])]
        if dry_run:
            command.append("--dry-run")
        ok, _, stdout, _ = run_subprocess(command, cwd=workspace, timeout=max(60, failover_minutes * 60))
        parsed = parse_json_output(stdout) or {}
        if not dry_run and isinstance(parsed, dict) and coerce_text(parsed.get("status")) == "PASS" and coerce_text(parsed.get("deliveryStatus")) == "sent":
            conn.execute(
                "UPDATE idle_deliberation_queue SET state = 'delivered', updated_at = ? WHERE operator_message_id = ?;",
                (now_iso(), str(row["message_id"])),
            )
            conn.commit()
        deliveries.append(parsed if parsed else {"status": "FAIL" if not ok else "WARN", "messageId": str(row["message_id"]), "reason": first_meaningful_line(stdout)})
    runtime = refresh_idle_deliberation_runtime(conn, load_runtime_state(conn, policy))
    if bypassed:
        idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
        idle_deliberation["lastBypassedAt"] = now_iso()
        runtime["idleDeliberation"] = idle_deliberation
    save_runtime_state(conn, runtime)
    return {
        "status": "PASS",
        "reason": "operator message delivery processed" if deliveries or bypassed else "no operator messages were due",
        "deliveries": deliveries,
        "bypassed": bypassed,
        "operatorMessages": recent_operator_messages(conn, limit=6),
        "idleDeliberation": runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {},
        "evidencePaths": dedupe_strings([*[
            coerce_text(item.get("messageId")) for item in deliveries if isinstance(item, dict)
        ], *[coerce_text(item.get("messageId")) for item in bypassed]], max_items=12),
        "nextAction": "",
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def cmd_backvoice_runtime_set(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    backvoice = normalized_backvoice_runtime(runtime, policy)
    requested_mode = coerce_text(payload.get("mode")).lower() or coerce_text(backvoice.get("mode")).lower() or "shadow"
    requested_active = coerce_text(payload.get("activeProvider")).lower() or coerce_text(backvoice.get("activeProvider")).lower() or "codex"
    requested_shadow = coerce_text(payload.get("shadowProvider")).lower() or coerce_text(backvoice.get("shadowProvider")).lower() or "openclaw"
    requested_fallback = bool(payload.get("fallbackEnabled", backvoice.get("fallbackEnabled")))
    requested_suspended = bool(payload.get("openclawBackvoiceSuspended", backvoice.get("openclawBackvoiceSuspended")))
    requested_shadow_execution = bool(payload.get("shadowExecutionEnabled", backvoice.get("shadowExecutionEnabled")))
    if requested_mode == "codex_only" or requested_suspended:
        requested_mode = "codex_only"
        requested_active = "codex"
        requested_fallback = False
        requested_suspended = True
        requested_shadow_execution = False
    if requested_active == requested_shadow:
        requested_shadow = "openclaw" if requested_active != "openclaw" else "codex"
    backvoice.update(
        {
            "activeProvider": requested_active,
            "shadowProvider": requested_shadow,
            "mode": requested_mode,
            "fallbackEnabled": requested_fallback,
            "openclawBackvoiceSuspended": requested_suspended,
            "shadowExecutionEnabled": requested_shadow_execution,
            "promotionState": "promoted_codex_active" if requested_active == "codex" else f"{requested_mode}_{requested_active}_active",
        }
    )
    runtime["backvoice"] = backvoice
    save_runtime_state(conn, runtime)
    runtime = refresh_backvoice_metrics(conn, runtime, policy)
    save_runtime_state(conn, runtime)
    return {
        "status": "PASS",
        "reason": "backvoice runtime updated",
        "backvoice": runtime.get("backvoice") if isinstance(runtime.get("backvoice"), dict) else {},
        "evidencePaths": [],
        "nextAction": "",
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def cmd_idle_deliberation_lock_clear(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    current = load_idle_deliberation_lock(conn)
    if not coerce_text(current.get("lockId")):
        return {
            "status": "SKIP",
            "reason": "no idle deliberation lock is active",
            "idleDeliberation": current,
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": AUTHORITY_DEFAULT,
            "verificationState": VERIFICATION_PENDING,
        }
    force = bool(payload.get("force"))
    expires_at = parse_iso(current.get("expiresAt"))
    runtime = refresh_idle_deliberation_runtime(conn, load_runtime_state(conn, policy))
    idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
    stale_lock = bool(idle_deliberation.get("staleLock"))
    if not force and expires_at and expires_at > now_utc() and not stale_lock:
        return {
            "status": "SKIP",
            "reason": "idle deliberation lock is still active; rerun with force to clear it",
            "idleDeliberation": idle_deliberation or current,
            "evidencePaths": [],
            "nextAction": "wait for the active deliberation to finish or rerun with force",
            "authorityClass": AUTHORITY_DEFAULT,
            "verificationState": VERIFICATION_PENDING,
        }
    release_idle_deliberation_lock(conn, coerce_text(current.get("lockId")))
    runtime = refresh_idle_deliberation_runtime(conn, load_runtime_state(conn, policy))
    save_runtime_state(conn, runtime)
    return {
        "status": "PASS",
        "reason": "stale idle deliberation lock cleared" if stale_lock else "idle deliberation lock cleared",
        "clearedLock": current,
        "idleDeliberation": runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {},
        "evidencePaths": [],
        "nextAction": "",
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def cmd_self_model_refresh(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    session_key = coerce_text(payload.get("sessionKey")) or "__no_session__"
    commitments = fetch_open_commitments(conn, limit=8)
    contradictions = fetch_open_contradictions(conn, limit=8)
    recent_turns = fetch_recent_verified_turns(conn, limit=6)
    self_model = build_self_model_from_state(runtime, commitments, contradictions, recent_turns)
    source_type = coerce_text(payload.get("sourceType")) or "self_model_refresh"
    source_ref = coerce_text(payload.get("sourceRef")) or session_key
    note = coerce_text(payload.get("note")) or "controller refreshed the self-model from verified state"
    stamp_self_model_metadata(self_model, source_type, source_ref, note)
    runtime["selfModel"] = self_model
    runtime = compute_coherence(conn, runtime, session_key)
    save_runtime_state(conn, runtime)
    record_self_model_version(conn, session_key, source_type, source_ref, bool(payload.get("verified", True)), self_model)
    return {
        "status": "PASS",
        "reason": "self-model refreshed from current runtime state",
        "selfModel": self_model,
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "evidencePaths": [],
        "nextAction": "",
        "authorityClass": AUTHORITY_DEFAULT,
        "verificationState": VERIFICATION_PENDING,
    }


def cmd_contradiction_scan(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    session_key = coerce_text(payload.get("sessionKey")) or "__no_session__"
    commitments = fetch_open_commitments(conn, limit=10)
    contradictions = scan_contradictions_internal(conn, workspace, session_key, runtime, commitments)
    runtime = compute_coherence(conn, runtime, session_key)
    save_runtime_state(conn, runtime)
    return {
        "status": "PASS",
        "reason": "contradiction scan completed",
        "contradictions": contradictions,
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "evidencePaths": dedupe_strings([*collect_evidence_paths(contradictions), *[coerce_text(item.get("detail")) for item in contradictions if coerce_text(item.get("detail")).startswith("brain/")]], max_items=12),
        "nextAction": "resolve the highest-priority contradiction" if contradictions else "",
        "authorityClass": "",
        "verificationState": "",
    }


def cmd_contradiction_resolve(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    contradiction_id = coerce_text(payload.get("contradictionId"))
    outcome = coerce_text(payload.get("outcome")) or "needs_review"
    note = coerce_text(payload.get("note"))
    resolved = resolve_contradiction_internal(conn, workspace, contradiction_id, outcome, note)
    if not resolved:
        return {
            "status": "FAIL",
            "reason": f"unknown contradiction_id: {contradiction_id}",
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": "",
            "verificationState": "",
        }
    runtime = load_runtime_state(conn, policy)
    commitments = fetch_open_commitments(conn, limit=6)
    contradictions = fetch_open_contradictions(conn, limit=8)
    if outcome == "restate_self_model":
        self_model = build_self_model_from_state(runtime, commitments, contradictions, fetch_recent_verified_turns(conn, limit=6))
        stamp_self_model_metadata(self_model, "contradiction_resolve", contradiction_id, note or "contradiction resolution restated the self-model")
        runtime["selfModel"] = self_model
        save_runtime_state(conn, runtime)
        record_self_model_version(conn, resolved["sessionKey"], "contradiction_resolve", contradiction_id, False, self_model)
    runtime = compute_coherence(conn, runtime, resolved["sessionKey"])
    save_runtime_state(conn, runtime)
    return {
        "status": "PASS",
        "reason": f"resolved contradiction {contradiction_id} with {outcome}",
        "contradiction": resolved,
        "contradictions": contradictions,
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "evidencePaths": coerce_string_list(resolved.get("evidencePaths"), max_items=10),
        "nextAction": "",
        "authorityClass": "",
        "verificationState": "",
    }


def cmd_status(args: argparse.Namespace) -> dict[str, Any]:
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    canonical_live_session = canonicalize_live_runtime_records(conn)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    commitments = fetch_open_commitments(conn, limit=10)
    latest = latest_visible_turn_plan(conn, canonical_live_session or "__no_session__")
    latest_session_key = coerce_text(latest["session_key"]) if latest else (canonical_live_session or "__no_session__")
    recovery = last_snapshot(conn, latest_session_key) if latest_session_key else None
    contradictions = fetch_open_contradictions(conn, limit=10)
    runtime = refresh_backvoice_metrics(conn, runtime, policy)
    runtime["selfModel"] = build_self_model_from_state(runtime, commitments, contradictions, fetch_recent_verified_turns(conn, limit=6))
    runtime = compute_coherence(conn, runtime, latest_session_key or "__no_session__")
    runtime = refresh_idle_deliberation_runtime(conn, runtime)
    continuity_session_key = latest_snapshot_session_key(conn) or canonical_live_session or latest_session_key or "__no_session__"
    continuity_view = consume_latest_continuity_packet(conn, continuity_session_key, "main", mutate=False)
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    save_runtime_state(conn, runtime)
    self_model = runtime["selfModel"]
    idle_state = runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}
    idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
    last_idle = latest_idle_reflection(conn)
    latest_thought = latest_debated_thought(conn)
    backvoice_runtime = runtime.get("backvoice") if isinstance(runtime.get("backvoice"), dict) else {}
    body_budget = build_body_budget_summary(conn)
    operator_alerts = recent_operator_alerts(conn, limit=6)
    operator_messages = recent_operator_messages(conn, limit=6)
    pending_main_review_items = pending_main_reviews(conn, limit=6)
    recent_main_review_items = recent_main_reviews(conn, limit=6)
    runtime = build_awareness_runtime(
        workspace,
        conn,
        runtime,
        latest_session_key or "__no_session__",
        self_model,
        commitments,
        contradictions,
        recovery or {},
        latest,
        body_budget,
        operator_messages,
        maintenance_context="read",
    )
    save_runtime_state(conn, runtime)
    live_summary = build_live_runtime_summary(latest, commitments)
    recovery_view = dict(recovery or {})
    recovery_view["summary"] = live_summary
    recovery_view["commitments"] = commitments
    return {
        "status": "PASS",
        "reason": live_summary,
        "latestTurn": {
            "turnId": str(latest["turn_id"]) if latest else "",
            "sessionKey": str(latest["session_key"]) if latest else "",
            "turnMode": str(latest["turn_mode"]) if latest else "",
            "authorityClass": str(latest["authority_class"]) if latest else "",
            "verificationState": str(latest["verification_state"]) if latest else "",
            "promptPreview": str(latest["prompt_preview"]) if latest else "",
            "nextAction": str(latest["next_action"]) if latest else "",
            "updatedAt": str(latest["updated_at"]) if latest else "",
        },
        "commitments": commitments,
        "recovery": recovery_view,
        "selfModel": self_model,
        "contradictions": contradictions,
        "idleCognition": {
            **idle_state,
            "lastReflection": last_idle or {},
        },
        "idleDeliberation": {
            **idle_deliberation,
            "latestDebatedThought": latest_thought or {},
        },
        "bodyBudget": body_budget,
        "activeRoot": runtime.get("activeRoot") if isinstance(runtime.get("activeRoot"), dict) else {},
        "wrapperFocus": runtime.get("wrapperFocus") if isinstance(runtime.get("wrapperFocus"), dict) else {},
        "rootSynthesisState": runtime.get("rootSynthesisState") if isinstance(runtime.get("rootSynthesisState"), dict) else {},
        "wrapperResolutionStatus": runtime.get("wrapperResolutionStatus") if isinstance(runtime.get("wrapperResolutionStatus"), dict) else {},
        "messageReadiness": runtime.get("messageReadiness") if isinstance(runtime.get("messageReadiness"), dict) else {},
        "readinessReason": coerce_text(runtime.get("readinessReason")),
        "bodySignals": runtime.get("bodySignals") if isinstance(runtime.get("bodySignals"), dict) else {},
        "sensorium": runtime.get("sensorium") if isinstance(runtime.get("sensorium"), dict) else {},
        "sensorSignals": runtime.get("sensorSignals") if isinstance(runtime.get("sensorSignals"), list) else [],
        "sensorPressure": runtime.get("sensorPressure") if isinstance(runtime.get("sensorPressure"), dict) else {},
        "sensorRouting": runtime.get("sensorRouting") if isinstance(runtime.get("sensorRouting"), dict) else {},
        "awarenessSummary": runtime.get("awarenessSummary") if isinstance(runtime.get("awarenessSummary"), dict) else {},
        "importantAwarenessChanges": runtime.get("importantAwarenessChanges") if isinstance(runtime.get("importantAwarenessChanges"), list) else [],
        "digestReadiness": runtime.get("digestReadiness") if isinstance(runtime.get("digestReadiness"), dict) else {},
        "digestSummary": runtime.get("digestSummary") if isinstance(runtime.get("digestSummary"), dict) else {},
        "evolutionFindings": runtime.get("evolutionFindings") if isinstance(runtime.get("evolutionFindings"), list) else [],
        "evolutionProposals": runtime.get("evolutionProposals") if isinstance(runtime.get("evolutionProposals"), list) else [],
        "capabilityGapFindings": runtime.get("capabilityGapFindings") if isinstance(runtime.get("capabilityGapFindings"), list) else [],
        "sensorClassCandidates": runtime.get("sensorClassCandidates") if isinstance(runtime.get("sensorClassCandidates"), list) else [],
        "evolutionDigest": runtime.get("evolutionDigest") if isinstance(runtime.get("evolutionDigest"), dict) else {},
        "maintenanceFindings": runtime.get("maintenanceFindings") if isinstance(runtime.get("maintenanceFindings"), list) else [],
        "maintenanceActions": runtime.get("maintenanceActions") if isinstance(runtime.get("maintenanceActions"), list) else [],
        "maintenanceState": runtime.get("maintenanceState") if isinstance(runtime.get("maintenanceState"), dict) else {},
        "uncertaintyProfile": runtime.get("uncertaintyProfile") if isinstance(runtime.get("uncertaintyProfile"), dict) else {},
        "evalScorecard": runtime.get("evalScorecard") if isinstance(runtime.get("evalScorecard"), dict) else {},
        "operatorAlerts": operator_alerts,
        "operatorMessages": operator_messages,
        "pendingMainReviews": pending_main_review_items,
        "recentMainReviews": recent_main_review_items,
        "autonomy": runtime.get("autonomy") if isinstance(runtime.get("autonomy"), dict) else {},
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "backvoice": backvoice_runtime,
        "evidencePaths": collect_evidence_paths((recovery or {}).get("dispatches") or []),
        "nextAction": str((recovery or {}).get("nextAction") or ""),
        "authorityClass": str(latest["authority_class"]) if latest else "",
        "verificationState": str(latest["verification_state"]) if latest else "",
        "provider": coerce_text(backvoice_runtime.get("activeProvider")),
        "winner": coerce_text(backvoice_runtime.get("lastWinner")),
        "shadow": coerce_text(backvoice_runtime.get("mode")).lower() == "shadow",
        "promotionState": coerce_text(backvoice_runtime.get("promotionState")),
        "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
        "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
        "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
        "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
        "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
        "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
        "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
        "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
        "continuityConsumptionState": runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
        "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
        "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
    }


def cmd_recover(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    canonical_live_session = canonicalize_live_runtime_records(conn)
    session_key = coerce_text(payload.get("sessionKey")) or latest_snapshot_session_key(conn) or "__no_session__"
    if is_synthetic_session_key(session_key):
        session_key = canonical_live_session or session_key
    snapshot = last_snapshot(conn, session_key)
    commitments = fetch_open_commitments(conn, limit=5)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    runtime = refresh_backvoice_metrics(conn, runtime, policy)
    contradictions = fetch_open_contradictions(conn, limit=8)
    runtime["selfModel"] = build_self_model_from_state(runtime, commitments, contradictions, fetch_recent_verified_turns(conn, limit=6))
    runtime = compute_coherence(conn, runtime, session_key)
    runtime = refresh_idle_deliberation_runtime(conn, runtime)
    continuity_view = consume_latest_continuity_packet(conn, session_key, "recovery", mutate=False)
    runtime = apply_continuity_runtime_view(runtime, continuity_view)
    save_runtime_state(conn, runtime)
    self_model = runtime["selfModel"]
    idle_reflection = latest_idle_reflection(conn, surfaced_only=True)
    idle_state = runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}
    idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
    latest_thought = latest_debated_thought(conn)
    pending_main_review_items = pending_main_reviews(conn, limit=6)
    recent_main_review_items = recent_main_reviews(conn, limit=6)
    operator_messages = recent_operator_messages(conn, limit=6)
    latest_turn = latest_visible_turn_plan(conn, session_key)
    if not latest_turn:
        latest_turn = latest_visible_turn_plan(conn, canonical_live_session or "__no_session__")
    body_budget = build_body_budget_summary(conn)
    runtime = build_awareness_runtime(
        workspace,
        conn,
        runtime,
        session_key,
        self_model,
        commitments,
        contradictions,
        snapshot or {},
        latest_turn,
        body_budget,
        operator_messages,
        maintenance_context="read",
    )
    save_runtime_state(conn, runtime)
    live_summary = build_live_runtime_summary(latest_turn, commitments)
    snapshot_view = dict(snapshot or {})
    snapshot_view["summary"] = live_summary
    snapshot_view["commitments"] = commitments
    if not snapshot:
        return {
            "status": "PASS",
            "reason": "no recovery snapshot found",
            "recovery": {
                "summary": "no recovery snapshot found",
                "nextAction": "",
                "commitments": commitments,
            },
            "selfModel": self_model,
            "contradictions": contradictions,
            "idleCognition": {
                **idle_state,
                "lastReflection": idle_reflection or {},
            },
            "idleDeliberation": {
                **idle_deliberation,
                "latestDebatedThought": latest_thought or {},
            },
            "pendingMainReviews": pending_main_review_items,
            "recentMainReviews": recent_main_review_items,
            "operatorMessages": operator_messages,
            "activeRoot": runtime.get("activeRoot") if isinstance(runtime.get("activeRoot"), dict) else {},
            "wrapperFocus": runtime.get("wrapperFocus") if isinstance(runtime.get("wrapperFocus"), dict) else {},
            "rootSynthesisState": runtime.get("rootSynthesisState") if isinstance(runtime.get("rootSynthesisState"), dict) else {},
            "wrapperResolutionStatus": runtime.get("wrapperResolutionStatus") if isinstance(runtime.get("wrapperResolutionStatus"), dict) else {},
            "messageReadiness": runtime.get("messageReadiness") if isinstance(runtime.get("messageReadiness"), dict) else {},
            "readinessReason": coerce_text(runtime.get("readinessReason")),
            "bodySignals": runtime.get("bodySignals") if isinstance(runtime.get("bodySignals"), dict) else {},
            "sensorium": runtime.get("sensorium") if isinstance(runtime.get("sensorium"), dict) else {},
            "sensorSignals": runtime.get("sensorSignals") if isinstance(runtime.get("sensorSignals"), list) else [],
            "sensorPressure": runtime.get("sensorPressure") if isinstance(runtime.get("sensorPressure"), dict) else {},
            "sensorRouting": runtime.get("sensorRouting") if isinstance(runtime.get("sensorRouting"), dict) else {},
            "awarenessSummary": runtime.get("awarenessSummary") if isinstance(runtime.get("awarenessSummary"), dict) else {},
            "importantAwarenessChanges": runtime.get("importantAwarenessChanges") if isinstance(runtime.get("importantAwarenessChanges"), list) else [],
            "digestReadiness": runtime.get("digestReadiness") if isinstance(runtime.get("digestReadiness"), dict) else {},
            "digestSummary": runtime.get("digestSummary") if isinstance(runtime.get("digestSummary"), dict) else {},
            "evolutionFindings": runtime.get("evolutionFindings") if isinstance(runtime.get("evolutionFindings"), list) else [],
            "evolutionProposals": runtime.get("evolutionProposals") if isinstance(runtime.get("evolutionProposals"), list) else [],
            "capabilityGapFindings": runtime.get("capabilityGapFindings") if isinstance(runtime.get("capabilityGapFindings"), list) else [],
            "sensorClassCandidates": runtime.get("sensorClassCandidates") if isinstance(runtime.get("sensorClassCandidates"), list) else [],
            "evolutionDigest": runtime.get("evolutionDigest") if isinstance(runtime.get("evolutionDigest"), dict) else {},
            "maintenanceFindings": runtime.get("maintenanceFindings") if isinstance(runtime.get("maintenanceFindings"), list) else [],
            "maintenanceActions": runtime.get("maintenanceActions") if isinstance(runtime.get("maintenanceActions"), list) else [],
            "maintenanceState": runtime.get("maintenanceState") if isinstance(runtime.get("maintenanceState"), dict) else {},
            "uncertaintyProfile": runtime.get("uncertaintyProfile") if isinstance(runtime.get("uncertaintyProfile"), dict) else {},
            "evalScorecard": runtime.get("evalScorecard") if isinstance(runtime.get("evalScorecard"), dict) else {},
            "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
            "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
            "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
            "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
            "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
            "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
            "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
            "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
            "continuityConsumptionState": runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
            "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
            "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
            "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": "",
            "verificationState": "",
        }
    recovery_context_v2 = build_recovery_context_v2(
        snapshot_view,
        self_model,
        contradictions,
        idle_reflection,
        latest_thought,
        pending_main_review_items,
        operator_messages,
        runtime.get("awarenessSummary") if isinstance(runtime.get("awarenessSummary"), dict) else {},
        runtime.get("sensorPressure") if isinstance(runtime.get("sensorPressure"), dict) else {},
        runtime.get("evolutionProposals") if isinstance(runtime.get("evolutionProposals"), list) else [],
        runtime.get("importantAwarenessChanges") if isinstance(runtime.get("importantAwarenessChanges"), list) else [],
        runtime.get("digestSummary") if isinstance(runtime.get("digestSummary"), dict) else {},
        runtime.get("capabilityGapFindings") if isinstance(runtime.get("capabilityGapFindings"), list) else [],
        runtime.get("evolutionDigest") if isinstance(runtime.get("evolutionDigest"), dict) else {},
        runtime.get("maintenanceState") if isinstance(runtime.get("maintenanceState"), dict) else {},
        runtime.get("uncertaintyProfile") if isinstance(runtime.get("uncertaintyProfile"), dict) else {},
        runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
        runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
        runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
        coerce_text(runtime.get("continuitySourceLane")),
        coerce_text(runtime.get("continuitySessionKey")),
        coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
        runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
        coerce_text(runtime.get("continuityDeltaSummary")),
        runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
        bool(runtime.get("continuityRequiredFirst")),
        bool(runtime.get("continuityFallbackUsed")),
    )
    return {
        "status": "PASS",
        "reason": live_summary,
        "recovery": snapshot_view,
        "selfModel": self_model,
        "contradictions": contradictions,
        "idleCognition": {
            **idle_state,
            "lastReflection": idle_reflection or {},
        },
        "idleDeliberation": {
            **idle_deliberation,
            "latestDebatedThought": latest_thought or {},
        },
        "pendingMainReviews": pending_main_review_items,
        "recentMainReviews": recent_main_review_items,
        "operatorMessages": operator_messages,
        "activeRoot": runtime.get("activeRoot") if isinstance(runtime.get("activeRoot"), dict) else {},
        "wrapperFocus": runtime.get("wrapperFocus") if isinstance(runtime.get("wrapperFocus"), dict) else {},
        "rootSynthesisState": runtime.get("rootSynthesisState") if isinstance(runtime.get("rootSynthesisState"), dict) else {},
        "wrapperResolutionStatus": runtime.get("wrapperResolutionStatus") if isinstance(runtime.get("wrapperResolutionStatus"), dict) else {},
        "messageReadiness": runtime.get("messageReadiness") if isinstance(runtime.get("messageReadiness"), dict) else {},
        "readinessReason": coerce_text(runtime.get("readinessReason")),
        "bodySignals": runtime.get("bodySignals") if isinstance(runtime.get("bodySignals"), dict) else {},
        "sensorium": runtime.get("sensorium") if isinstance(runtime.get("sensorium"), dict) else {},
        "sensorSignals": runtime.get("sensorSignals") if isinstance(runtime.get("sensorSignals"), list) else [],
        "sensorPressure": runtime.get("sensorPressure") if isinstance(runtime.get("sensorPressure"), dict) else {},
        "sensorRouting": runtime.get("sensorRouting") if isinstance(runtime.get("sensorRouting"), dict) else {},
        "awarenessSummary": runtime.get("awarenessSummary") if isinstance(runtime.get("awarenessSummary"), dict) else {},
        "importantAwarenessChanges": runtime.get("importantAwarenessChanges") if isinstance(runtime.get("importantAwarenessChanges"), list) else [],
        "digestReadiness": runtime.get("digestReadiness") if isinstance(runtime.get("digestReadiness"), dict) else {},
        "digestSummary": runtime.get("digestSummary") if isinstance(runtime.get("digestSummary"), dict) else {},
        "evolutionFindings": runtime.get("evolutionFindings") if isinstance(runtime.get("evolutionFindings"), list) else [],
        "evolutionProposals": runtime.get("evolutionProposals") if isinstance(runtime.get("evolutionProposals"), list) else [],
        "capabilityGapFindings": runtime.get("capabilityGapFindings") if isinstance(runtime.get("capabilityGapFindings"), list) else [],
        "sensorClassCandidates": runtime.get("sensorClassCandidates") if isinstance(runtime.get("sensorClassCandidates"), list) else [],
        "evolutionDigest": runtime.get("evolutionDigest") if isinstance(runtime.get("evolutionDigest"), dict) else {},
        "maintenanceFindings": runtime.get("maintenanceFindings") if isinstance(runtime.get("maintenanceFindings"), list) else [],
        "maintenanceActions": runtime.get("maintenanceActions") if isinstance(runtime.get("maintenanceActions"), list) else [],
        "maintenanceState": runtime.get("maintenanceState") if isinstance(runtime.get("maintenanceState"), dict) else {},
        "uncertaintyProfile": runtime.get("uncertaintyProfile") if isinstance(runtime.get("uncertaintyProfile"), dict) else {},
        "evalScorecard": runtime.get("evalScorecard") if isinstance(runtime.get("evalScorecard"), dict) else {},
        "continuityState": runtime.get("continuityState") if isinstance(runtime.get("continuityState"), dict) else {},
        "latestContinuityPacket": runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
        "continuityFreshness": runtime.get("continuityFreshness") if isinstance(runtime.get("continuityFreshness"), dict) else {},
        "continuitySourceLane": coerce_text(runtime.get("continuitySourceLane")),
        "continuitySessionKey": coerce_text(runtime.get("continuitySessionKey")),
        "continuitySessionScope": coerce_text(runtime.get("continuitySessionScope")) or "no_session_fallback",
        "continuityExactTail": runtime.get("continuityExactTail") if isinstance(runtime.get("continuityExactTail"), list) else [],
        "continuityDeltaSummary": coerce_text(runtime.get("continuityDeltaSummary")),
        "continuityConsumptionState": runtime.get("continuityConsumptionState") if isinstance(runtime.get("continuityConsumptionState"), dict) else {},
        "continuityRequiredFirst": bool(runtime.get("continuityRequiredFirst")),
        "continuityFallbackUsed": bool(runtime.get("continuityFallbackUsed")),
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
        "recoveryContextV2": recovery_context_v2,
        "context": textwrap.dedent(
            f"""
            Recovery Context (auto):
            - Where I was: {recovery_context_v2.get('whereIWas') or 'none'}
            - What matters now: {', '.join(recovery_context_v2.get('whatMattersNow') or []) or 'none'}
            - What remains uncertain: {', '.join(recovery_context_v2.get('whatRemainsUncertain') or []) or 'none'}
            - Pending internal reviews: {len(recovery_context_v2.get('pendingMainReviews') or [])}
            - What I should do next: {recovery_context_v2.get('whatINeedToDoNext') or 'none'}
            """
        ).strip(),
        "evidencePaths": collect_evidence_paths(snapshot.get("dispatches") or []),
        "nextAction": str(snapshot_view.get("nextAction") or ""),
        "authorityClass": "",
        "verificationState": str(snapshot_view.get("status") or ""),
    }


def cmd_commitments_list(args: argparse.Namespace) -> dict[str, Any]:
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    commitments = fetch_open_commitments(conn, limit=int(args.limit))
    return {
        "status": "PASS",
        "reason": "open commitments",
        "commitments": commitments,
        "evidencePaths": [],
        "nextAction": str(commitments[0].get("nextAction") or "") if commitments else "",
        "authorityClass": "",
        "verificationState": "",
    }


def cmd_commitments_close(args: argparse.Namespace) -> dict[str, Any]:
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    now = now_iso()
    conn.execute(
        "UPDATE commitments SET status = 'closed', updated_at = ?, closed_at = ? WHERE commitment_id = ?;",
        (now, now, args.commitment_id),
    )
    conn.commit()
    return {
        "status": "PASS",
        "reason": f"closed commitment {args.commitment_id}",
        "commitmentId": args.commitment_id,
        "closedAt": now,
        "evidencePaths": [],
        "nextAction": "",
        "authorityClass": "",
        "verificationState": "",
    }


def score_memory_candidate(payload: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    memory_cfg = policy.get("memory") if isinstance(policy.get("memory"), dict) else {}
    weights = memory_cfg.get("weights") if isinstance(memory_cfg.get("weights"), dict) else {}
    operator_salience = float(payload.get("operator_salience") or payload.get("operatorSalience") or 0.0)
    recurrence = float(payload.get("recurrence") or 0.0)
    task_relevance = float(payload.get("task_relevance") or payload.get("taskRelevance") or 0.0)
    relational_importance = float(payload.get("relational_importance") or payload.get("relationalImportance") or 0.0)
    verified_usefulness = float(payload.get("verified_usefulness") or payload.get("verifiedUsefulness") or 0.0)
    score = (
        operator_salience * float(weights.get("operator_salience") or 0.3)
        + recurrence * float(weights.get("recurrence") or 0.2)
        + task_relevance * float(weights.get("task_relevance") or 0.2)
        + relational_importance * float(weights.get("relational_importance") or 0.15)
        + verified_usefulness * float(weights.get("verified_usefulness") or 0.15)
    )
    return {
        "memoryClass": coerce_text(payload.get("memory_class") or payload.get("memoryClass")) or "episodic",
        "title": normalize_preview(payload.get("title"), 120) or "Untitled memory",
        "salience": round(operator_salience, 4),
        "confidence": round(float(payload.get("confidence") or 0.5), 4),
        "score": round(score, 4),
        "promote": score >= float(memory_cfg.get("promotion_threshold") or 0.72),
        "conflictCheck": score >= float(memory_cfg.get("conflict_threshold") or 0.55),
    }


def cmd_memory_score(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    memory = score_memory_candidate(payload, policy)
    candidate_id = str(uuid.uuid4())
    created_at = now_iso()
    expires_at = ""
    if coerce_text(memory.get("memoryClass")) == "working":
        ttl_hours = int(((policy.get("memory") or {}) if isinstance(policy.get("memory"), dict) else {}).get("default_working_ttl_hours") or 72)
        expires_at = ((parse_iso(created_at) or now_utc()) + timedelta(hours=max(1, ttl_hours))).isoformat().replace("+00:00", "Z")
    supersedes_ref = coerce_text(payload.get("supersedes") or payload.get("supersedesRef") or payload.get("supersedes_ref"))
    conn.execute(
        """
        INSERT INTO memory_candidates(candidate_id, session_key, turn_id, memory_class, title, content, salience, confidence, score, source_refs_json, expires_at, supersedes_ref, last_verified_at, promotion_status, target_path, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'scored', '', ?);
        """,
        (
            candidate_id,
            coerce_text(payload.get("sessionKey")) or "__no_session__",
            coerce_text(payload.get("turnId")),
            coerce_text(memory.get("memoryClass")) or "episodic",
            coerce_text(memory.get("title")) or "Untitled memory",
            coerce_text(payload.get("content")),
            float(memory.get("salience") or 0.0),
            float(memory.get("confidence") or 0.5),
            float(memory.get("score") or 0.0),
            json.dumps(coerce_string_list(payload.get("sourceRefs") or payload.get("source_refs")), ensure_ascii=True),
            expires_at,
            supersedes_ref,
            created_at,
            created_at,
        ),
    )
    conn.commit()
    materialized: dict[str, Any] | None = None
    if bool(memory.get("promote")) or coerce_text(memory.get("memoryClass")) == "working":
        materialized = materialize_memory_candidate(conn, workspace, payload, candidate_id, memory, policy, created_at)
    return {
        "status": "PASS",
        "reason": "memory candidate scored",
        "memory": memory,
        "candidateId": candidate_id,
        "materialized": materialized or {},
        "evidencePaths": [coerce_text((materialized or {}).get("targetPath"))] if materialized else [],
        "nextAction": "review conflict" if (materialized or {}).get("status") == "quarantined" else "promote" if bool(memory.get("promote")) else "",
        "authorityClass": "",
        "verificationState": "",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ME-ANNA control plane")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("turn-start")
    sub.add_parser("turn-end")
    sub.add_parser("consult-backvoice")
    sub.add_parser("probe-body")
    sub.add_parser("status")
    sub.add_parser("recover")
    sub.add_parser("dream-cycle")
    sub.add_parser("curiosity-cycle")
    sub.add_parser("identity-audit")
    sub.add_parser("idle-deliberation-drain")
    sub.add_parser("idle-main-review")
    sub.add_parser("idle-deliberation-lock-clear")
    sub.add_parser("deliver-operator-messages")
    sub.add_parser("backvoice-runtime-set")
    sub.add_parser("self-model-refresh")
    sub.add_parser("contradiction-scan")
    sub.add_parser("contradiction-resolve")

    commitments = sub.add_parser("commitments")
    commitments_sub = commitments.add_subparsers(dest="commitments_command", required=True)
    list_parser = commitments_sub.add_parser("list")
    list_parser.add_argument("--limit", type=int, default=10)
    close_parser = commitments_sub.add_parser("close")
    close_parser.add_argument("--commitment-id", required=True)

    sub.add_parser("memory-score")
    memory = sub.add_parser("memory")
    memory_sub = memory.add_subparsers(dest="memory_command", required=True)
    memory_sub.add_parser("score")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "turn-start":
        result = cmd_turn_start(args)
    elif args.command == "turn-end":
        result = cmd_turn_end(args)
    elif args.command == "consult-backvoice":
        result = cmd_consult_backvoice(args)
    elif args.command == "probe-body":
        result = cmd_probe_body(args)
    elif args.command == "status":
        result = cmd_status(args)
    elif args.command == "recover":
        result = cmd_recover(args)
    elif args.command == "dream-cycle":
        result = cmd_dream_cycle(args)
    elif args.command == "curiosity-cycle":
        result = cmd_curiosity_cycle(args)
    elif args.command == "identity-audit":
        result = cmd_identity_audit(args)
    elif args.command == "idle-deliberation-drain":
        result = cmd_idle_deliberation_drain(args)
    elif args.command == "idle-main-review":
        result = cmd_idle_main_review(args)
    elif args.command == "idle-deliberation-lock-clear":
        result = cmd_idle_deliberation_lock_clear(args)
    elif args.command == "deliver-operator-messages":
        result = cmd_deliver_operator_messages(args)
    elif args.command == "backvoice-runtime-set":
        result = cmd_backvoice_runtime_set(args)
    elif args.command == "self-model-refresh":
        result = cmd_self_model_refresh(args)
    elif args.command == "contradiction-scan":
        result = cmd_contradiction_scan(args)
    elif args.command == "contradiction-resolve":
        result = cmd_contradiction_resolve(args)
    elif args.command == "commitments" and args.commitments_command == "list":
        result = cmd_commitments_list(args)
    elif args.command == "commitments" and args.commitments_command == "close":
        result = cmd_commitments_close(args)
    elif args.command == "memory-score" or (args.command == "memory" and args.memory_command == "score"):
        result = cmd_memory_score(args)
    else:
        result = {"status": "FAIL", "reason": f"unsupported command: {args.command}"}
    print(json.dumps(result, ensure_ascii=True))
    return 0 if str(result.get("status") or "").upper() in {"PASS", "SKIP", "WARN"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
