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
            "lockedAt": "",
            "lockExpiresAt": "",
            "lastDrainedAt": "",
            "pendingCount": 0,
            "pendingMainCount": 0,
            "deliveryPendingCount": 0,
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
    idle_deliberation["lockedAt"] = coerce_text(idle_deliberation.get("lockedAt"))
    idle_deliberation["lockExpiresAt"] = coerce_text(idle_deliberation.get("lockExpiresAt"))
    idle_deliberation["lastDrainedAt"] = coerce_text(idle_deliberation.get("lastDrainedAt"))
    idle_deliberation["pendingCount"] = int(idle_deliberation.get("pendingCount") or base_deliberation["pendingCount"])
    idle_deliberation["pendingMainCount"] = int(idle_deliberation.get("pendingMainCount") or base_deliberation["pendingMainCount"])
    idle_deliberation["deliveryPendingCount"] = int(idle_deliberation.get("deliveryPendingCount") or base_deliberation["deliveryPendingCount"])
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
        SELECT commitment_id, status, kind, title, detail, next_action, updated_at,
               parent_commitment_id, depends_on_json, importance, state_confidence,
               last_verified_at, owner_role, origin_kind
        FROM commitments
        WHERE status IN ('open', 'blocked', 'deferred', 'watch', 'question')
        ORDER BY priority DESC, updated_at DESC
        LIMIT ?;
        """,
        (max(1, int(limit)),),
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


def refresh_idle_deliberation_runtime(conn: sqlite3.Connection, runtime: dict[str, Any]) -> dict[str, Any]:
    runtime = ensure_runtime_defaults(runtime)
    idle_state = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
    pending = conn.execute(
        """
        SELECT
          SUM(CASE WHEN state IN ('pending_backvoice', 'pending_main') THEN 1 ELSE 0 END) AS pending_count,
          SUM(CASE WHEN state = 'pending_main' THEN 1 ELSE 0 END) AS pending_main_count
        FROM idle_deliberation_queue;
        """
    ).fetchone()
    delivery = conn.execute(
        """
        SELECT COUNT(*) AS pending_count
        FROM operator_messages
        WHERE status = 'pending';
        """
    ).fetchone()
    lock_state = load_idle_deliberation_lock(conn)
    idle_state["activeLockId"] = coerce_text(lock_state.get("lockId"))
    idle_state["lockedAt"] = coerce_text(lock_state.get("acquiredAt"))
    idle_state["lockExpiresAt"] = coerce_text(lock_state.get("expiresAt"))
    idle_state["pendingCount"] = int(pending["pending_count"] or 0) if pending else 0
    idle_state["pendingMainCount"] = int(pending["pending_main_count"] or 0) if pending else 0
    idle_state["deliveryPendingCount"] = int(delivery["pending_count"] or 0) if delivery else 0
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
        ORDER BY created_at DESC
        LIMIT ?;
        """,
        (max(1, int(limit)),),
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
        FROM operator_messages;
        """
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
    advisory_prompt = build_idle_backvoice_prompt(queue_item, self_model, commitments, contradictions, recovery, memories)
    consult = maybe_consult_backvoice(
        conn,
        workspace,
        advisory_prompt,
        "interactive_plan",
        "safe_prepare",
        None,
        policy,
        runtime,
        coerce_text(queue_item.get("sessionKey")) or "__idle__",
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
) -> dict[str, Any]:
    profile, agent_id = main_profile_defaults()
    prompt = build_main_idle_review_prompt(queue_item, backvoice_review, self_model, commitments, contradictions, recovery, memories)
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
    freshness_sensitive = is_freshness_sensitive_prompt(prompt, payload)
    advisory_prompt = build_backvoice_advisory_prompt(prompt, turn_mode, authority_class, body_dispatch, freshness_sensitive)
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
    row = conn.execute(
        """
        SELECT session_key
        FROM recovery_snapshots
        ORDER BY created_at DESC
        LIMIT 1;
        """
    ).fetchone()
    if not row:
        return ""
    return str(row["session_key"] or "")


def cmd_turn_start(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    prompt = coerce_text(payload.get("prompt"))
    session_key = coerce_text(payload.get("sessionKey")) or "__no_session__"
    agent_id = coerce_text(payload.get("agentId")) or "main"
    conn = connect_db(workspace)
    policy = load_policy(workspace)
    purge_expired_working_memory(conn, workspace)
    runtime = load_runtime_state(conn, policy)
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
    self_model = load_latest_self_model(conn, runtime)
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
    save_runtime_state(conn, runtime)
    self_model = load_latest_self_model(conn, runtime)
    backvoice_runtime = normalized_backvoice_runtime(runtime, policy)
    context = render_turn_context(plan, commitments, dispatches, recovery, self_model, contradictions, relevant_memory)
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
) -> dict[str, Any]:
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
        "pendingOperatorMessages": (operator_messages or {}).get("recent") if isinstance(operator_messages, dict) else [],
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
    commitment_updates = maybe_extract_commitment_updates(prompt_text, assistant_text, turn_plan.get("nextAction", ""))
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
        return {
            "status": "SKIP",
            "reason": "backvoice not required",
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": authority_class,
            "verificationState": VERIFICATION_PENDING,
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
    main_review = run_main_idle_review(workspace, queue_item, backvoice_review, self_model, commitments, contradictions, recovery, memories, policy)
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
    updated_runtime, candidate_ids = apply_main_review_effects(conn, coerce_text(queue_item.get("sessionKey")) or "__idle__", queue_item, main_review, self_model, runtime, policy)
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
        return {
            "status": "SKIP",
            "reason": f"deliberation lock active: {coerce_text(lock_state.get('owner'))}",
            "idleDeliberation": lock_state,
            "processed": [],
            "evidencePaths": [],
            "nextAction": "wait for the active deliberation lock to clear",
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
    if not force and expires_at and expires_at > now_utc():
        return {
            "status": "SKIP",
            "reason": "idle deliberation lock is still active; rerun with force to clear it",
            "idleDeliberation": current,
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
        "reason": "idle deliberation lock cleared",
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
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    commitments = fetch_open_commitments(conn, limit=10)
    latest = conn.execute(
        """
        SELECT turn_id, session_key, turn_mode, authority_class, verification_state, prompt_preview, next_action, updated_at
        FROM turn_plans ORDER BY updated_at DESC LIMIT 1;
        """
    ).fetchone()
    recovery = last_snapshot(conn, str(latest["session_key"])) if latest else None
    contradictions = fetch_open_contradictions(conn, limit=10)
    runtime = refresh_backvoice_metrics(conn, runtime, policy)
    runtime = compute_coherence(conn, runtime, str(latest["session_key"]) if latest else "__no_session__")
    runtime = refresh_idle_deliberation_runtime(conn, runtime)
    save_runtime_state(conn, runtime)
    self_model = load_latest_self_model(conn, runtime)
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
    return {
        "status": "PASS",
        "reason": str((recovery or {}).get("summary") or "runtime status"),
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
        "recovery": recovery or {},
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
    }


def cmd_recover(args: argparse.Namespace) -> dict[str, Any]:
    payload = parse_json_stdin()
    workspace = pathlib.Path(args.workspace).resolve()
    conn = connect_db(workspace)
    session_key = coerce_text(payload.get("sessionKey")) or latest_snapshot_session_key(conn) or "__no_session__"
    snapshot = last_snapshot(conn, session_key)
    commitments = fetch_open_commitments(conn, limit=5)
    policy = load_policy(workspace)
    runtime = load_runtime_state(conn, policy)
    runtime = refresh_backvoice_metrics(conn, runtime, policy)
    runtime = compute_coherence(conn, runtime, session_key)
    runtime = refresh_idle_deliberation_runtime(conn, runtime)
    save_runtime_state(conn, runtime)
    self_model = load_latest_self_model(conn, runtime)
    contradictions = fetch_open_contradictions(conn, limit=8)
    idle_reflection = latest_idle_reflection(conn, surfaced_only=True)
    idle_state = runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}
    idle_deliberation = runtime.get("idleDeliberation") if isinstance(runtime.get("idleDeliberation"), dict) else {}
    latest_thought = latest_debated_thought(conn)
    pending_main_review_items = pending_main_reviews(conn, limit=6)
    recent_main_review_items = recent_main_reviews(conn, limit=6)
    operator_messages = recent_operator_messages(conn, limit=6)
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
            "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
            "evidencePaths": [],
            "nextAction": "",
            "authorityClass": "",
            "verificationState": "",
        }
    recovery_context_v2 = build_recovery_context_v2(snapshot, self_model, contradictions, idle_reflection, latest_thought, pending_main_review_items, operator_messages)
    return {
        "status": "PASS",
        "reason": str(snapshot.get("summary") or "recovery snapshot"),
        "recovery": snapshot,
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
        "coherence": runtime.get("coherence") if isinstance(runtime.get("coherence"), dict) else {},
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
        "nextAction": str(snapshot.get("nextAction") or ""),
        "authorityClass": "",
        "verificationState": str(snapshot.get("status") or ""),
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
