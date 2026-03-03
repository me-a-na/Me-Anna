#!/usr/bin/env python3
"""Headvoice mailbox tick (inner monologue DFN, read-only advisory lane)."""

from __future__ import annotations

import argparse
import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


IGNORED_USER_PREVIEW_PREFIXES = (
    "accessed memory (auto):",
    "session continuity (auto):",
    "operational policies (auto):",
    "recent prompts:",
    "recent touched paths:",
    "frequent recall paths:",
    "recent error signatures:",
    "recent policy transitions:",
    "recent operational episodes:",
)

MODE_PLAN = "PLAN"
MODE_EXECUTE = "EXECUTE"
SURFACE_MAIN = "main"
SURFACE_INTERNAL_VOICE = "internal_voice"
THREAD_INTERNAL_VOICE = "internal_voice"
GUARD_ENFORCEMENT_AUDIT = "audit"

EXECUTE_INTENT_HINTS = (
    "execute",
    "run this",
    "apply now",
    "do it now",
    "ship it",
    "deploy",
    "restart",
    "delete",
    "remove",
    "kill process",
    "write files",
    "commit this",
)


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: Any) -> datetime | None:
    raw = str(value or "").strip()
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
        return float(value)
    except Exception:
        return default


def normalize_mode(value: Any, *, default: str = MODE_PLAN) -> str:
    raw = str(value or "").strip().upper()
    if raw == MODE_EXECUTE:
        return MODE_EXECUTE
    if raw == MODE_PLAN:
        return MODE_PLAN
    return normalize_mode(default, default=MODE_PLAN) if default != MODE_PLAN else MODE_PLAN


def normalize_slug(value: Any, fallback: str) -> str:
    text = str(value or "").strip().lower()
    if not text:
        return fallback
    allowed = [ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in text]
    cleaned = "".join(allowed).strip("_")
    return cleaned or fallback


def parse_csv_values(value: Any) -> list[str]:
    if isinstance(value, list):
        parts = [str(item or "").strip().lower() for item in value]
    else:
        parts = [part.strip().lower() for part in str(value or "").replace(";", ",").split(",")]
    out: list[str] = []
    for part in parts:
        if not part:
            continue
        out.append(normalize_slug(part, SURFACE_MAIN))
    deduped = dedupe_strings(out)
    return deduped or [SURFACE_MAIN]


def text_has_execute_intent(text: Any) -> bool:
    normalized = " ".join(str(text or "").lower().split())
    if not normalized:
        return False
    if f" {MODE_EXECUTE.lower()} " in f" {normalized} ":
        return True
    return any(hint in normalized for hint in EXECUTE_INTENT_HINTS)


def build_execution_authority(
    *,
    internal_surface: str,
    thread_id: str,
    guard_enforcement: str,
    allow_execute_surfaces: list[str],
    execute_request_detected: bool,
) -> dict[str, Any]:
    return {
        "kind": "headvoice_execution_authority_v1",
        "surface": internal_surface,
        "thread_id": thread_id,
        "interaction_mode": MODE_PLAN,
        "execute_allowed": False,
        "allowed_execute_surfaces": dedupe_strings([normalize_slug(item, SURFACE_MAIN) for item in allow_execute_surfaces]),
        "enforcement": str(guard_enforcement or GUARD_ENFORCEMENT_AUDIT).strip().lower() or GUARD_ENFORCEMENT_AUDIT,
        "execute_request_detected": bool(execute_request_detected),
    }


def build_mode_indicator(
    *,
    requested_mode: Any,
    effective_mode: Any,
    reason: str,
) -> dict[str, Any]:
    requested = normalize_mode(requested_mode, default=MODE_PLAN)
    effective = normalize_mode(effective_mode, default=MODE_PLAN)
    entered_execute = effective == MODE_EXECUTE
    return {
        "kind": "interaction_mode_indicator_v1",
        "requestedMode": requested,
        "effectiveMode": effective,
        "nextMode": MODE_PLAN,
        "enteredExecuteMode": entered_execute,
        "autoReturnToPlan": True,
        "autoReturnApplied": entered_execute,
        "reason": str(reason or ("execute_completed" if entered_execute else "plan_mode")).strip(),
    }


def dedupe_strings(values: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw in values:
        item = str(raw or "").strip()
        if not item:
            continue
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def load_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.exists():
        return dict(default or {})
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return dict(default or {})
    if isinstance(data, dict):
        return data
    return dict(default or {})


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def read_jsonl(path: Path, max_lines: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except Exception:
        return []
    if max_lines > 0:
        lines = lines[-max_lines:]
    rows: list[dict[str, Any]] = []
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def ensure_file(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")


def resolve_optional_path(workspace: Path, raw_path: str) -> Path | None:
    cleaned = str(raw_path or "").strip()
    if not cleaned:
        return None
    path = Path(cleaned).expanduser()
    if not path.is_absolute():
        path = workspace / path
    try:
        return path.resolve()
    except Exception:
        return path


def normalize_consumed_state(raw: dict[str, Any] | None = None) -> dict[str, Any]:
    state = dict(raw or {})
    state["kind"] = "headvoice_consumed_v1"
    state["last_consumed_id"] = str(state.get("last_consumed_id") or "")
    return state


def write_main_prompt_loader_snapshot(
    loader_path: Path,
    *,
    latest_payload: dict[str, Any],
    run_mode: str,
    run_reason: str,
    contract_json_path: Path,
    contract_md_path: Path,
    execution_authority: dict[str, Any],
) -> None:
    generated_at = to_iso(now_utc())
    latest_kind = str(latest_payload.get("kind") or "")
    latest_id = str(latest_payload.get("id") or "")
    latest_topic = str(latest_payload.get("topic") or "")
    latest_question = str(latest_payload.get("question_for_main") or "")
    latest_recommendation = str(latest_payload.get("recommendation") or "")
    latest_created = str(latest_payload.get("created_at") or "")

    proposals_raw = latest_payload.get("proposals")
    proposals = proposals_raw if isinstance(proposals_raw, list) else []
    proposal_titles = [
        str(item.get("title") or "")
        for item in proposals
        if isinstance(item, dict) and str(item.get("title") or "").strip()
    ]

    payload = {
        "kind": "headvoice_main_prompt_loader_payload_v1",
        "generated_at": generated_at,
        "run": {
            "mode": run_mode,
            "reason": run_reason,
        },
        "latest": {
            "kind": latest_kind,
            "id": latest_id,
            "created_at": latest_created,
            "topic": latest_topic,
            "question_for_main": latest_question,
            "recommendation": latest_recommendation,
            "proposal_titles": proposal_titles,
        },
        "contract": {
            "json_path": str(contract_json_path),
            "md_path": str(contract_md_path),
        },
        "execution_authority": dict(execution_authority or {}),
        "decision_contract": [
            "Main remains authoritative: accept / reject / defer.",
            "Internal voice is PLAN-only and never executes external actions.",
            "Use one bounded headvoice_query_v1 append only when deeper challenge is needed.",
        ],
    }

    loader_path.parent.mkdir(parents=True, exist_ok=True)
    if loader_path.suffix.lower() == ".json":
        write_json(loader_path, payload)
        return

    lines = [
        "# Headvoice Auto-Main Consumption Snapshot",
        "",
        f"Generated: {generated_at}",
        f"Run mode: {run_mode}",
        f"Run reason: {run_reason}",
        "",
        "## Latest headvoice artifact",
        f"- kind: `{latest_kind}`",
        f"- id: `{latest_id}`",
    ]
    if latest_created:
        lines.append(f"- created_at: `{latest_created}`")
    if latest_topic:
        lines.append(f"- topic: `{latest_topic}`")
    if proposal_titles:
        lines.append("- proposals:")
        for title in proposal_titles[:8]:
            lines.append(f"  - {title}")
    if latest_question:
        lines.extend(["", "## Question for main", latest_question])
    if latest_recommendation:
        lines.extend(["", "## Recommendation", latest_recommendation])

    lines.extend(
        [
            "",
            "## Contract handoff",
            f"- JSON: `{contract_json_path}`",
            f"- Markdown: `{contract_md_path}`",
            "- Main remains final arbiter: accept / reject / defer.",
            "- Internal voice lane is PLAN-only; execute requests are clamped and audited.",
            "- For deeper challenge, append one bounded `headvoice_query_v1`.",
        ]
    )

    loader_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_main_contract_snapshot(
    headvoice_dir: Path,
    *,
    latest_payload: dict[str, Any],
    run_mode: str,
    run_reason: str,
    default_roundtrip_budget: int,
    workspace: Path,
    execution_authority: dict[str, Any],
) -> tuple[Path, Path]:
    contract_json_path = headvoice_dir / "main_contract_latest.json"
    contract_md_path = headvoice_dir / "main_contract_latest.md"

    latest_kind = str(latest_payload.get("kind") or "")
    latest_id = str(latest_payload.get("id") or "")
    latest_created = str(latest_payload.get("created_at") or "")
    latest_topic = str(latest_payload.get("topic") or "")
    latest_question = str(latest_payload.get("question_for_main") or "")
    latest_recommendation = str(latest_payload.get("recommendation") or "")

    proposals_raw = latest_payload.get("proposals")
    proposals = proposals_raw if isinstance(proposals_raw, list) else []
    proposal_titles = [
        str(item.get("title") or "")
        for item in proposals
        if isinstance(item, dict) and str(item.get("title") or "").strip()
    ]

    latest_budget = safe_int(latest_payload.get("max_roundtrip_budget"), default_roundtrip_budget)
    effective_budget = max(1, min(max(1, default_roundtrip_budget), max(1, latest_budget)))

    contract_json = {
        "kind": "headvoice_main_contract_v1",
        "generated_at": to_iso(now_utc()),
        "run": {
            "mode": run_mode,
            "reason": run_reason,
        },
        "latest": {
            "kind": latest_kind,
            "id": latest_id,
            "created_at": latest_created,
            "topic": latest_topic,
            "question_for_main": latest_question,
            "recommendation": latest_recommendation,
            "max_roundtrip_budget": latest_budget,
            "proposal_titles": proposal_titles,
        },
        "execution_authority": dict(execution_authority or {}),
        "main_actions": [
            "Main remains authoritative: accept / reject / defer.",
            "Internal voice lane stays PLAN-only; execute requests are clamped and audited.",
            "If deeper debate is needed, append one headvoice_query_v1 row to inbox.jsonl.",
            "Keep max_roundtrip_remaining bounded by default unless a valid debate token exists.",
        ],
        "query_template": {
            "kind": "headvoice_query_v1",
            "id": "hq_<uuid>",
            "created_at": "<ISO-8601-Z>",
            "question": "<challenge or clarify>",
            "max_roundtrip_remaining": effective_budget,
            "surface": SURFACE_MAIN,
            "thread_id": execution_authority.get("thread_id") if isinstance(execution_authority, dict) else THREAD_INTERNAL_VOICE,
            "requested_mode": MODE_PLAN,
        },
    }
    write_json(contract_json_path, contract_json)

    lines = [
        "# Headvoice Main Contract Snapshot",
        "",
        f"Generated: {contract_json['generated_at']}",
        f"Run mode: {run_mode}",
        f"Run reason: {run_reason}",
        "",
        "## Latest headvoice artifact",
        f"- kind: `{latest_kind}`",
        f"- id: `{latest_id}`",
        f"- created_at: `{latest_created}`",
    ]

    if latest_topic:
        lines.append(f"- topic: `{latest_topic}`")

    if proposal_titles:
        lines.append("- proposals:")
        for title in proposal_titles[:8]:
            lines.append(f"  - {title}")

    if latest_question:
        lines.extend(["", "## Question for main", latest_question])

    if latest_recommendation:
        lines.extend(["", "## Recommendation", latest_recommendation])

    helper = workspace / "brain" / "tools" / "headvoice_query_append.py"
    lines.extend(
        [
            "",
            "## Main decision contract",
            "- Main is final arbiter: accept / reject / defer.",
            "- Internal voice lane is PLAN-only; execute requests are clamped and audited.",
            "- For follow-up debate, append one bounded PLAN query:",
            f"  `python \"{helper}\" --workspace \"{workspace}\" --question \"<question>\" --max-roundtrip-remaining {effective_budget} --requested-mode PLAN`",
        ]
    )

    contract_md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return contract_json_path, contract_md_path


def extract_message_text(message: dict[str, Any]) -> str:
    content = message.get("content")
    if not isinstance(content, list):
        return ""
    for part in content:
        if not isinstance(part, dict):
            continue
        if str(part.get("type") or "") != "text":
            continue
        text = str(part.get("text") or "").strip()
        if text:
            return text
    return ""


def latest_role_message(session_file: Path, role: str) -> dict[str, Any]:
    latest = {
        "timestamp": "",
        "epochMs": 0,
        "messageId": "",
        "text": "",
    }
    if not session_file.exists():
        return latest

    try:
        lines = session_file.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except Exception:
        return latest

    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        if str(row.get("type") or "") != "message":
            continue
        message = row.get("message")
        if not isinstance(message, dict):
            continue
        if str(message.get("role") or "") != role:
            continue
        text = extract_message_text(message)
        ts = parse_iso(row.get("timestamp"))
        if ts is None:
            continue
        epoch_ms = int(ts.timestamp() * 1000)
        if epoch_ms <= safe_int(latest.get("epochMs"), 0):
            continue
        latest = {
            "timestamp": to_iso(ts),
            "epochMs": epoch_ms,
            "messageId": str(row.get("id") or ""),
            "text": text,
        }
    return latest


def resolve_main_session_file(
    profile: str,
    session_key: str,
    state_root_override: str = "",
) -> tuple[str, Path | None]:
    if str(state_root_override or "").strip():
        state_root = Path(state_root_override).expanduser()
    else:
        state_root = Path.home() / f".openclaw-{profile}"
    sessions_dir = state_root / "agents" / "main" / "sessions"
    sessions_index = sessions_dir / "sessions.json"
    index = load_json(sessions_index)
    entry = index.get(session_key)
    if isinstance(entry, dict):
        session_id = str(entry.get("sessionId") or "").strip()
        if session_id:
            path = sessions_dir / f"{session_id}.jsonl"
            if path.exists():
                return session_id, path
    return "", None


def normalize_preview(text: str, max_chars: int = 180) -> str:
    normalized = " ".join(str(text or "").split()).strip()
    if len(normalized) <= max_chars:
        return normalized
    return normalized[: max(0, max_chars - 3)] + "..."


def should_ignore_user_preview(text: str) -> bool:
    normalized = normalize_preview(text, max_chars=800)
    if not normalized:
        return True
    lowered = normalized.lower()
    if lowered.startswith("system:"):
        return True
    return any(lowered.startswith(prefix) for prefix in IGNORED_USER_PREVIEW_PREFIXES)


def sanitized_user_preview(text: str, max_chars: int = 180) -> str:
    if should_ignore_user_preview(text):
        return ""
    return normalize_preview(text, max_chars=max_chars)


def build_packet_id(prefix: str) -> str:
    return f"{prefix}_{now_utc().strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"


def packet_hash(packet: dict[str, Any]) -> str:
    fingerprint_payload = {
        "kind": packet.get("kind"),
        "topic": packet.get("topic"),
        "internal_monologue": packet.get("internal_monologue"),
        "proposals": packet.get("proposals"),
        "question_for_main": packet.get("question_for_main"),
        "answer": packet.get("answer"),
        "recommendation": packet.get("recommendation"),
    }
    raw = json.dumps(fingerprint_payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(raw.encode("utf-8", errors="replace")).hexdigest()


def load_context(args: argparse.Namespace) -> dict[str, Any]:
    if args.context_path:
        return load_json(Path(args.context_path))
    raw = str(args.context_json or "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def latest_pending_query(inbox_path: Path, answered_ids: set[str]) -> dict[str, Any] | None:
    rows = read_jsonl(inbox_path, max_lines=500)
    for row in reversed(rows):
        if str(row.get("kind") or "") != "headvoice_query_v1":
            continue
        query_id = str(row.get("id") or "").strip()
        if not query_id or query_id in answered_ids:
            continue
        return row
    return None


def token_state_allows(token: dict[str, Any], now_dt: datetime) -> bool:
    if not bool(token.get("enabled")):
        return False
    expires_at = parse_iso(token.get("expires_at"))
    if expires_at is not None and now_dt > expires_at:
        return False
    budget_remaining = safe_int(token.get("budget_remaining"), 0)
    return budget_remaining > 0


def apply_token_budget(token_path: Path, token: dict[str, Any]) -> None:
    token_out = dict(token)
    token_out["budget_remaining"] = max(0, safe_int(token_out.get("budget_remaining"), 0) - 1)
    token_out["updated_at"] = to_iso(now_utc())
    write_json(token_path, token_out)


def build_unsolicited_packet(
    *,
    idle_minutes: int,
    user_preview: str,
    context: dict[str, Any],
    default_roundtrip_budget: int,
    execution_authority: dict[str, Any],
) -> dict[str, Any]:
    metrics = context.get("metrics") if isinstance(context.get("metrics"), dict) else {}
    fallback_rate = safe_float(metrics.get("fallbackRate"), 0.0)
    mismatch_rate = safe_float(metrics.get("mismatchRate"), 0.0)
    latency_p95 = safe_float(metrics.get("latencyP95Ms"), 0.0)
    profile = str(context.get("profile") or "monitor")
    signals = dedupe_strings([str(item) for item in list(context.get("signals") or [])])

    critical = any(
        sig in {"gate_breach", "integrity_check_failed", "json_fallback_non_forced", "soak_process_died", "process_timeout"}
        for sig in signals
    )

    topic = "continuity-stability" if critical else "self-improvement-while-idle"
    monologue: list[dict[str, str]] = [
        {
            "q": "What should improve while the operator is idle?",
            "a": (
                f"Prioritize bounded reliability gains; idleMinutes={idle_minutes}, profile={profile}, "
                f"fallbackRate={fallback_rate:.4f}, mismatchRate={mismatch_rate:.4f}."
            ),
        },
        {
            "q": "What is the highest-risk drift right now?",
            "a": (
                "Signal-driven instability detected: " + ", ".join(signals)
                if signals
                else "No critical drift signals in this cycle; favor strategic improvements."
            ),
        },
    ]

    if user_preview:
        monologue.append(
            {
                "q": "What user context should anchor this proposal?",
                "a": f"Latest user signal: {user_preview}",
            }
        )

    proposals: list[dict[str, Any]] = []
    if critical:
        proposals.append(
            {
                "title": "Stability-first cadence lock for two cycles",
                "why": "Critical drift signals are present; keep execution conservative until two stable cycles pass.",
                "risk": "low",
                "requires_user_ok": False,
                "evidence_paths": [
                    "brain/_state/body/live-supervisor-latest.md",
                    "brain/_state/body/headvoice/latest.json",
                ],
                "suggested_next_step": {
                    "kind": "investigation",
                    "summary": "Validate drift signatures and require explicit evidence before widening cadence.",
                },
            }
        )
    else:
        proposals.append(
            {
                "title": "Checkpoint-to-headvoice bridge refinement",
                "why": "Idle exploration is most useful when proposals attach to latest mission checkpoint and continuity metrics.",
                "risk": "low",
                "requires_user_ok": True,
                "evidence_paths": [
                    "brain/_state/body/cognitive-core.json",
                    "brain/_state/body/headvoice/latest.json",
                ],
                "suggested_next_step": {
                    "kind": "patch_plan",
                    "summary": "Add concise checkpoint digest fields to headvoice packets for tighter executive handoff.",
                },
            }
        )

    proposals.append(
        {
            "title": "Bounded internal debate policy",
            "why": "Keep creativity active without runaway loops by enforcing default roundtrip budget and tokenized extension.",
            "risk": "low",
            "requires_user_ok": False,
            "evidence_paths": [
                "brain/_state/body/headvoice/meta.json",
                "brain/_state/body/headvoice/debate_token.json",
            ],
            "suggested_next_step": {
                "kind": "test_plan",
                "summary": "Run simulated query/reply sequences and verify budget enforcement under token/no-token modes.",
            },
        }
    )

    question = (
        "Approve a deeper debate token for this topic if you want more than the default bounded exchange."
    )

    return {
        "kind": "headvoice_packet_v1",
        "id": build_packet_id("hv"),
        "created_at": to_iso(now_utc()),
        "idle_minutes": max(0, idle_minutes),
        "topic": topic,
        "tone": "artistic_exploratory",
        "internal_monologue": monologue,
        "proposals": proposals,
        "question_for_main": question,
        "confidence": 0.72 if not critical else 0.64,
        "max_roundtrip_budget": max(1, default_roundtrip_budget),
        "surface": str(execution_authority.get("surface") or SURFACE_INTERNAL_VOICE),
        "thread_id": str(execution_authority.get("thread_id") or THREAD_INTERNAL_VOICE),
        "interaction_mode": MODE_PLAN,
        "mode_indicator": build_mode_indicator(
            requested_mode=MODE_PLAN,
            effective_mode=MODE_PLAN,
            reason="unsolicited_plan_only",
        ),
        "execution_authority": dict(execution_authority or {}),
    }


def build_reply_packet(
    *,
    query: dict[str, Any],
    context: dict[str, Any],
    default_roundtrip_budget: int,
    token_allowed: bool,
    requested_mode: str,
    effective_mode: str,
    mode_clamped: bool,
    execution_authority: dict[str, Any],
) -> dict[str, Any]:
    query_id = str(query.get("id") or "")
    question = normalize_preview(str(query.get("question") or ""), max_chars=220)
    remaining = safe_int(query.get("max_roundtrip_remaining"), default_roundtrip_budget)

    signals = dedupe_strings([str(item) for item in list(context.get("signals") or [])])
    metrics = context.get("metrics") if isinstance(context.get("metrics"), dict) else {}

    answer_lines: list[str] = []
    if question:
        answer_lines.append(f"Received: {question}")

    if mode_clamped:
        answer_lines.append(
            "Execute-mode request detected; clamped to PLAN because internal voice has no execute authority."
        )

    answer_lines.append(
        "Recommendation bias: keep execution authority with main; headvoice remains advisory and read-only."
    )

    if signals:
        answer_lines.append("Current strong signals: " + ", ".join(signals[:6]))

    answer_lines.append(
        "Metrics snapshot: "
        f"fallbackRate={safe_float(metrics.get('fallbackRate'), 0.0):.4f}, "
        f"mismatchRate={safe_float(metrics.get('mismatchRate'), 0.0):.4f}, "
        f"latencyP95Ms={safe_float(metrics.get('latencyP95Ms'), 0.0):.1f}."
    )

    if remaining <= 0:
        answer_lines.append("Roundtrip budget exhausted; forcing decision handoff.")
        recommendation = "Decide now: accept / reject / defer."
    elif remaining > default_roundtrip_budget and not token_allowed:
        answer_lines.append("Requested depth exceeds default budget and no valid debate token is active.")
        recommendation = "Use default budget or provide valid debate token for deeper thread."
    else:
        recommendation = "Proceed with one bounded next question or close with accept/reject/defer."

    if mode_clamped:
        recommendation += " If execution is needed, ask main in EXECUTE mode."

    return {
        "kind": "headvoice_reply_v1",
        "id": build_packet_id("hr"),
        "created_at": to_iso(now_utc()),
        "reply_to": query_id,
        "answer": answer_lines,
        "recommendation": recommendation,
        "confidence": 0.69,
        "surface": str(execution_authority.get("surface") or SURFACE_INTERNAL_VOICE),
        "thread_id": str(execution_authority.get("thread_id") or THREAD_INTERNAL_VOICE),
        "requested_mode": normalize_mode(requested_mode),
        "effective_mode": normalize_mode(effective_mode),
        "interaction_mode": MODE_PLAN,
        "mode_indicator": build_mode_indicator(
            requested_mode=requested_mode,
            effective_mode=effective_mode,
            reason="execute_request_clamped" if mode_clamped else "reply_plan_only",
        ),
        "execution_authority": dict(execution_authority or {}),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headvoice mailbox tick")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--profile", default="fastlane")
    parser.add_argument("--state-root", default="")
    parser.add_argument("--main-session-key", default="agent:main:main")
    parser.add_argument("--idle-minutes", type=int, default=60)
    parser.add_argument("--cooldown-minutes", type=int, default=60)
    parser.add_argument("--default-roundtrip-budget", type=int, default=2)
    parser.add_argument("--token-budget-max", type=int, default=6)
    parser.add_argument("--context-path", default="")
    parser.add_argument("--context-json", default="")
    parser.add_argument("--main-prompt-loader-path", default="")
    parser.add_argument("--internal-voice-surface", default=SURFACE_INTERNAL_VOICE)
    parser.add_argument("--internal-voice-thread-id", default=THREAD_INTERNAL_VOICE)
    parser.add_argument("--guard-enforcement", default=GUARD_ENFORCEMENT_AUDIT)
    parser.add_argument("--allow-execute-surfaces", default=SURFACE_MAIN)
    parser.add_argument("--source", default="body_v1.internal_voice_tick")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    now_dt = now_utc()
    now_iso = to_iso(now_dt)

    internal_voice_surface = normalize_slug(args.internal_voice_surface, SURFACE_INTERNAL_VOICE)
    internal_voice_thread_id = normalize_slug(args.internal_voice_thread_id, internal_voice_surface or THREAD_INTERNAL_VOICE)
    guard_enforcement = normalize_slug(args.guard_enforcement, GUARD_ENFORCEMENT_AUDIT)
    allow_execute_surfaces = parse_csv_values(args.allow_execute_surfaces)

    execution_authority: dict[str, Any] = build_execution_authority(
        internal_surface=internal_voice_surface,
        thread_id=internal_voice_thread_id,
        guard_enforcement=guard_enforcement,
        allow_execute_surfaces=allow_execute_surfaces,
        execute_request_detected=False,
    )
    policy_guard_event: dict[str, Any] = {}

    headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"
    outbox_path = headvoice_dir / "outbox.jsonl"
    latest_path = headvoice_dir / "latest.json"
    inbox_path = headvoice_dir / "inbox.jsonl"
    consumed_path = headvoice_dir / "consumed.json"
    meta_path = headvoice_dir / "meta.json"
    token_path = headvoice_dir / "debate_token.json"
    runlog_path = headvoice_dir / "runlog.jsonl"
    thread_log_path = headvoice_dir / "internal_voice_thread.jsonl"
    policy_audit_path = headvoice_dir / "policy_audit.jsonl"
    last_user_activity_path = workspace / "brain" / "_state" / "body" / "last_user_activity.json"

    ensure_file(outbox_path)
    ensure_file(inbox_path)
    ensure_file(runlog_path)
    ensure_file(thread_log_path)
    ensure_file(policy_audit_path)

    context = load_context(args)

    session_id, session_file = resolve_main_session_file(
        args.profile,
        args.main_session_key,
        state_root_override=str(args.state_root or ""),
    )
    latest_user = latest_role_message(session_file, "user") if session_file else {
        "timestamp": "",
        "epochMs": 0,
        "messageId": "",
        "text": "",
    }

    last_user_activity = load_json(last_user_activity_path)
    previous_epoch = safe_int(last_user_activity.get("epochMs"), 0)
    latest_epoch = safe_int(latest_user.get("epochMs"), 0)
    last_user_updated = latest_epoch > previous_epoch and latest_epoch > 0

    if latest_epoch > 0:
        last_user_activity = {
            "kind": "headvoice_last_user_activity_v1",
            "ts": str(latest_user.get("timestamp") or ""),
            "epochMs": latest_epoch,
            "sessionKey": args.main_session_key,
            "sessionId": session_id,
            "messageId": str(latest_user.get("messageId") or ""),
            "source": "session-transcript-scan",
            "updatedAt": now_iso,
        }
        write_json(last_user_activity_path, last_user_activity)

    idle_minutes = 0
    last_user_ts = parse_iso(last_user_activity.get("ts"))
    if last_user_ts is not None:
        idle_minutes = max(0, int((now_dt - last_user_ts).total_seconds() // 60))

    meta = load_json(meta_path, default={
        "kind": "headvoice_meta_v1",
        "last_unsolicited_ts": "",
        "last_packet_id": "",
        "last_packet_hash": "",
        "cooldown_minutes": max(1, safe_int(args.cooldown_minutes, 60)),
        "answeredQueryIds": [],
    })

    answered_ids = {str(item) for item in list(meta.get("answeredQueryIds") or []) if str(item).strip()}
    pending_query = latest_pending_query(inbox_path, answered_ids)

    mode = "noop"
    reason = "not_triggered"
    emitted: dict[str, Any] | None = None
    token_state = load_json(token_path)

    default_roundtrip_budget = max(1, safe_int(args.default_roundtrip_budget, 2))
    token_budget_max = max(default_roundtrip_budget, safe_int(args.token_budget_max, 6))

    if pending_query is not None:
        query_id = str(pending_query.get("id") or "")
        query_surface = normalize_slug(pending_query.get("surface"), SURFACE_MAIN)
        query_thread_id = normalize_slug(pending_query.get("thread_id"), internal_voice_thread_id)
        requested_mode = normalize_mode(pending_query.get("requested_mode"), default=MODE_PLAN)
        question_raw = str(pending_query.get("question") or "")
        execute_requested = requested_mode == MODE_EXECUTE or text_has_execute_intent(question_raw)

        execution_authority = build_execution_authority(
            internal_surface=internal_voice_surface,
            thread_id=internal_voice_thread_id,
            guard_enforcement=guard_enforcement,
            allow_execute_surfaces=allow_execute_surfaces,
            execute_request_detected=execute_requested,
        )

        append_jsonl(
            thread_log_path,
            {
                "at": now_iso,
                "kind": "headvoice_thread_event_v1",
                "direction": "main_to_internal_voice",
                "surface": query_surface,
                "thread_id": query_thread_id,
                "messageKind": "headvoice_query_v1",
                "messageId": query_id,
                "requestedMode": requested_mode,
                "effectiveMode": MODE_PLAN,
                "executeRequested": execute_requested,
            },
        )

        if execute_requested:
            policy_guard_event = {
                "at": now_iso,
                "kind": "headvoice_guard_event_v1",
                "event": "execute_request_clamped",
                "enforcement": guard_enforcement,
                "source": "headvoice_query_v1",
                "queryId": query_id,
                "requestedMode": requested_mode,
                "effectiveMode": MODE_PLAN,
                "requestedSurface": query_surface,
                "threadId": query_thread_id,
                "allowedExecuteSurfaces": allow_execute_surfaces,
                "questionPreview": normalize_preview(question_raw, max_chars=180),
            }
            append_jsonl(policy_audit_path, policy_guard_event)

        remaining = safe_int(pending_query.get("max_roundtrip_remaining"), default_roundtrip_budget)
        token_allowed = True
        if remaining > default_roundtrip_budget:
            token_allowed = token_state_allows(token_state, now_dt)
        emitted = build_reply_packet(
            query=pending_query,
            context=context,
            default_roundtrip_budget=default_roundtrip_budget,
            token_allowed=token_allowed,
            requested_mode=requested_mode,
            effective_mode=MODE_PLAN,
            mode_clamped=execute_requested,
            execution_authority=execution_authority,
        )
        append_jsonl(outbox_path, emitted)
        write_json(latest_path, emitted)
        answered_ids.add(str(pending_query.get("id") or ""))
        if remaining > default_roundtrip_budget and token_allowed:
            apply_token_budget(token_path, token_state)
        mode = "reply"
        reason = "answered_pending_query"
    else:
        min_idle = max(5, safe_int(args.idle_minutes, 60))
        cooldown_minutes = max(1, safe_int(meta.get("cooldown_minutes"), safe_int(args.cooldown_minutes, 60)))
        last_unsolicited_ts = parse_iso(meta.get("last_unsolicited_ts"))
        cooldown_active = False
        if last_unsolicited_ts is not None:
            elapsed = int((now_dt - last_unsolicited_ts).total_seconds() // 60)
            cooldown_active = elapsed < cooldown_minutes

        if latest_epoch <= 0:
            mode = "noop"
            reason = "no_user_activity"
        elif idle_minutes < min_idle:
            mode = "noop"
            reason = f"not_idle({idle_minutes}<{min_idle})"
        elif cooldown_active:
            mode = "noop"
            reason = "cooldown_active"
        else:
            execution_authority = build_execution_authority(
                internal_surface=internal_voice_surface,
                thread_id=internal_voice_thread_id,
                guard_enforcement=guard_enforcement,
                allow_execute_surfaces=allow_execute_surfaces,
                execute_request_detected=False,
            )
            emitted = build_unsolicited_packet(
                idle_minutes=idle_minutes,
                user_preview=sanitized_user_preview(str(latest_user.get("text") or ""), max_chars=180),
                context=context,
                default_roundtrip_budget=default_roundtrip_budget,
                execution_authority=execution_authority,
            )
            fingerprint = packet_hash(emitted)
            if fingerprint and fingerprint == str(meta.get("last_packet_hash") or ""):
                mode = "noop"
                reason = "deduped_packet"
                emitted = None
            else:
                append_jsonl(outbox_path, emitted)
                write_json(latest_path, emitted)
                meta["last_unsolicited_ts"] = now_iso
                meta["last_packet_id"] = str(emitted.get("id") or "")
                meta["last_packet_hash"] = fingerprint
                mode = "unsolicited"
                reason = "idle_triggered_packet"

    if emitted is not None:
        append_jsonl(
            thread_log_path,
            {
                "at": now_iso,
                "kind": "headvoice_thread_event_v1",
                "direction": "internal_voice_to_main",
                "surface": internal_voice_surface,
                "thread_id": internal_voice_thread_id,
                "messageKind": str(emitted.get("kind") or ""),
                "messageId": str(emitted.get("id") or ""),
                "replyTo": str(emitted.get("reply_to") or ""),
                "requestedMode": str(emitted.get("requested_mode") or MODE_PLAN),
                "effectiveMode": str(emitted.get("effective_mode") or MODE_PLAN),
                "interactionMode": MODE_PLAN,
            },
        )

    trimmed_answered = [item for item in list(answered_ids) if item]
    trimmed_answered = trimmed_answered[-200:]

    meta["kind"] = "headvoice_meta_v1"
    meta["cooldown_minutes"] = max(1, safe_int(meta.get("cooldown_minutes"), safe_int(args.cooldown_minutes, 60)))
    meta["answeredQueryIds"] = trimmed_answered
    meta["lastRunAt"] = now_iso
    meta["lastRunMode"] = mode
    meta["lastRunReason"] = reason
    meta["defaultRoundtripBudget"] = default_roundtrip_budget
    meta["tokenBudgetMax"] = token_budget_max
    meta["surfacePolicy"] = execution_authority
    write_json(meta_path, meta)

    latest_for_contract = emitted if isinstance(emitted, dict) else load_json(latest_path)
    contract_json_path, contract_md_path = write_main_contract_snapshot(
        headvoice_dir,
        latest_payload=latest_for_contract,
        run_mode=mode,
        run_reason=reason,
        default_roundtrip_budget=default_roundtrip_budget,
        workspace=workspace,
        execution_authority=execution_authority,
    )

    consumed_state = normalize_consumed_state(load_json(consumed_path, default={}))
    auto_main_consumption: dict[str, Any] = {
        "enabled": False,
        "path": "",
        "status": "disabled",
        "reason": "not_configured",
        "consumedId": "",
    }

    loader_path = resolve_optional_path(workspace, str(args.main_prompt_loader_path or ""))
    if loader_path is not None:
        auto_main_consumption["enabled"] = True
        auto_main_consumption["path"] = str(loader_path)
        latest_id = str((latest_for_contract or {}).get("id") or "")
        already_consumed = latest_id and latest_id == str(consumed_state.get("last_consumed_id") or "")
        if not latest_id:
            auto_main_consumption["status"] = "noop"
            auto_main_consumption["reason"] = "no_latest_id"
        elif already_consumed:
            auto_main_consumption["status"] = "noop"
            auto_main_consumption["reason"] = "already_consumed"
            auto_main_consumption["consumedId"] = latest_id
        else:
            try:
                write_main_prompt_loader_snapshot(
                    loader_path,
                    latest_payload=latest_for_contract,
                    run_mode=mode,
                    run_reason=reason,
                    contract_json_path=contract_json_path,
                    contract_md_path=contract_md_path,
                    execution_authority=execution_authority,
                )
                consumed_state["last_consumed_id"] = latest_id
                consumed_state["last_consumed_at"] = now_iso
                consumed_state["last_loader_path"] = str(loader_path)
                consumed_state["last_loader_status"] = "consumed"
                auto_main_consumption["status"] = "consumed"
                auto_main_consumption["reason"] = "new_packet_consumed"
                auto_main_consumption["consumedId"] = latest_id
            except Exception as exc:
                consumed_state["last_loader_path"] = str(loader_path)
                consumed_state["last_loader_status"] = "failed"
                auto_main_consumption["status"] = "fail"
                auto_main_consumption["reason"] = f"loader_write_failed:{exc}"
                auto_main_consumption["consumedId"] = latest_id

    write_json(consumed_path, consumed_state)
    result_status = "FAIL" if str(auto_main_consumption.get("status") or "").lower() == "fail" else "PASS"

    runlog_row = {
        "at": now_iso,
        "source": str(args.source or "headvoice-mailbox-tick"),
        "mode": mode,
        "reason": reason,
        "idleMinutes": idle_minutes,
        "lastUserActivityTs": str(last_user_activity.get("ts") or ""),
        "pendingQueryId": str((pending_query or {}).get("id") or ""),
        "emittedId": str((emitted or {}).get("id") or ""),
        "sessionId": session_id,
        "mainContractJsonPath": str(contract_json_path),
        "mainContractMdPath": str(contract_md_path),
        "mainPromptLoaderPath": str(auto_main_consumption.get("path") or ""),
        "autoMainConsumption": auto_main_consumption,
        "internalVoiceSurface": internal_voice_surface,
        "internalVoiceThreadId": internal_voice_thread_id,
        "allowExecuteSurfaces": allow_execute_surfaces,
        "guardEnforcement": guard_enforcement,
        "executionAuthority": execution_authority,
        "policyGuardEvent": policy_guard_event,
        "threadLogPath": str(thread_log_path),
        "policyAuditPath": str(policy_audit_path),
        "status": result_status,
    }
    append_jsonl(runlog_path, runlog_row)

    result = {
        "status": result_status,
        "mode": mode,
        "reason": reason,
        "idleMinutes": idle_minutes,
        "stateRoot": str(args.state_root or ""),
        "lastUserActivityUpdated": last_user_updated,
        "pendingQueryId": str((pending_query or {}).get("id") or ""),
        "emittedId": str((emitted or {}).get("id") or ""),
        "outboxPath": str(outbox_path),
        "latestPath": str(latest_path),
        "metaPath": str(meta_path),
        "consumedPath": str(consumed_path),
        "runlogPath": str(runlog_path),
        "threadLogPath": str(thread_log_path),
        "policyAuditPath": str(policy_audit_path),
        "lastUserActivityPath": str(last_user_activity_path),
        "mainContractJsonPath": str(contract_json_path),
        "mainContractMdPath": str(contract_md_path),
        "autoMainConsumption": auto_main_consumption,
        "executionAuthority": execution_authority,
        "policyGuardEvent": policy_guard_event,
    }

    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
