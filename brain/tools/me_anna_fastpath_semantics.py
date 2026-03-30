#!/usr/bin/env python3
"""Deterministic controller-local fast semantics and hot-path latency state."""

from __future__ import annotations

import json
import pathlib
import statistics
import uuid
from datetime import datetime, timezone
from typing import Any

import codex_semantic_consult
import codex_semantic_directive


HOT_PATH_LATENCY_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "hot-path-latency-state.json"
HOT_PATH_LATENCY_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "hot-path-latency-events.jsonl"
HOT_PATH_PHASES = (
    "route",
    "consultParse",
    "directiveParse",
    "futureActionProposal",
    "futureActionCritique",
    "commit",
    "backvoice",
    "total",
)
RECENT_EVENT_LIMIT = 48


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def dedupe_strings(values: list[str] | tuple[str, ...] | None, *, max_items: int = 16) -> list[str]:
    out: list[str] = []
    for item in values if isinstance(values, (list, tuple)) else []:
        text = coerce_text(item)
        if not text or text in out:
            continue
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def read_jsonl(path: pathlib.Path, *, limit: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            try:
                parsed = json.loads(line)
            except Exception:
                continue
            if isinstance(parsed, dict):
                rows.append(parsed)
    if limit > 0:
        return rows[-limit:]
    return rows


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None


def build_parse_input(
    raw_utterance: str,
    *,
    source_surface: str,
    timestamp: str,
    session_key: str = "",
    message_id: str = "",
    reply_target: str = "",
) -> dict[str, Any]:
    return {
        "raw_utterance": coerce_text(raw_utterance),
        "source_surface": coerce_text(source_surface).lower() or "other",
        "timestamp": coerce_text(timestamp),
        "session_key": coerce_text(session_key),
        "message_id": coerce_text(message_id),
        "reply_target": coerce_text(reply_target),
    }


def build_local_consult_parse(
    raw_utterance: str,
    *,
    workspace: pathlib.Path,
    source_surface: str,
    timestamp: str,
    session_key: str = "",
    message_id: str = "",
    reply_target: str = "",
) -> dict[str, Any]:
    parse_input = build_parse_input(
        raw_utterance,
        source_surface=source_surface,
        timestamp=timestamp,
        session_key=session_key,
        message_id=message_id,
        reply_target=reply_target,
    )
    registry = codex_semantic_consult.load_consult_taxonomy_registry(workspace)
    parsed = codex_semantic_consult.derive_consult_parse_from_raw(raw_utterance, parse_input, registry)
    return parsed if isinstance(parsed, dict) else {}


def build_local_directive_parse(
    raw_utterance: str,
    *,
    source_surface: str,
    timestamp: str,
    session_key: str = "",
    message_id: str = "",
    reply_target: str = "",
) -> dict[str, Any]:
    parse_input = build_parse_input(
        raw_utterance,
        source_surface=source_surface,
        timestamp=timestamp,
        session_key=session_key,
        message_id=message_id,
        reply_target=reply_target,
    )
    parsed = codex_semantic_directive.derive_semantic_parse_from_raw(raw_utterance, parse_input)
    return parsed if isinstance(parsed, dict) else {}


def local_consult_fastpath_available(parsed: dict[str, Any]) -> bool:
    consult_class = coerce_text((parsed or {}).get("consult_class")).lower()
    confidence = float((parsed or {}).get("confidence") or 0.0)
    return consult_class not in {"", "routine"} and confidence >= 0.7 and not bool((parsed or {}).get("abstain"))


def local_directive_fastpath_available(parsed: dict[str, Any]) -> bool:
    if not isinstance(parsed, dict):
        return False
    utterance_kind = coerce_text(parsed.get("utterance_kind")).lower()
    action_type = coerce_text(parsed.get("action_type")).lower()
    confidence = float(parsed.get("confidence") or 0.0)
    return (
        bool(parsed.get("needs_explicit_recording"))
        and utterance_kind in {"directive", "permission", "revocation", "clarification"}
        and action_type in {"allow", "require", "forbid", "revoke"}
        and confidence >= 0.7
        and not bool(parsed.get("abstain"))
    )


def classify_fastpath_case(
    *,
    obvious_timed_outbound: bool,
    obvious_timed_directive: bool,
    consult_parse: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if obvious_timed_outbound:
        return {
            "used": True,
            "fastpathClass": "obvious_timed_outbound",
            "avoidedSubprocesses": [
                "codex_semantic_route",
                "codex_semantic_consult",
                "openclaw_main_temporal_directive_proposal",
            ],
        }
    if obvious_timed_directive:
        return {
            "used": True,
            "fastpathClass": "obvious_timed_directive",
            "avoidedSubprocesses": [
                "codex_semantic_route",
                "openclaw_main_temporal_directive_proposal",
            ],
        }
    if local_consult_fastpath_available(consult_parse or {}):
        consult_class = coerce_text((consult_parse or {}).get("consult_class")).lower() or "consult"
        return {
            "used": True,
            "fastpathClass": f"ordinary_consult:{consult_class}",
            "avoidedSubprocesses": [
                "codex_semantic_route",
                "codex_semantic_consult",
            ],
        }
    return {"used": False, "fastpathClass": "", "avoidedSubprocesses": []}


def default_hot_path_latency_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_hot_path_latency_state_v1",
        "available": False,
        "latestTurnId": "",
        "latestFastpathUsed": False,
        "latestFastpathClass": "",
        "latestParserProvenance": {},
        "latestPhaseTimingsMs": {phase: 0 for phase in HOT_PATH_PHASES},
        "latestTotalMs": 0,
        "recentCount": 0,
        "recentP50Ms": 0,
        "recentP95Ms": 0,
        "hottestPhase": "",
        "avoidedSubprocessCount": 0,
        "latestAvoidedSubprocesses": [],
        "summary": "No hot-path latency samples recorded yet.",
        "statePath": str(HOT_PATH_LATENCY_STATE_REL),
        "eventsPath": str(HOT_PATH_LATENCY_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_phase_timings(value: Any) -> dict[str, int]:
    payload = value if isinstance(value, dict) else {}
    out: dict[str, int] = {}
    for phase in HOT_PATH_PHASES:
        out[phase] = max(0, int(payload.get(phase) or 0))
    return out


def normalize_hot_path_latency_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_hot_path_latency_state()
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "available": bool(payload.get("available")) or bool(coerce_text(payload.get("latestTurnId"))),
        "latestTurnId": coerce_text(payload.get("latestTurnId")),
        "latestFastpathUsed": bool(payload.get("latestFastpathUsed")),
        "latestFastpathClass": coerce_text(payload.get("latestFastpathClass")),
        "latestParserProvenance": payload.get("latestParserProvenance") if isinstance(payload.get("latestParserProvenance"), dict) else {},
        "latestPhaseTimingsMs": normalize_phase_timings(payload.get("latestPhaseTimingsMs")),
        "latestTotalMs": max(0, int(payload.get("latestTotalMs") or 0)),
        "recentCount": max(0, int(payload.get("recentCount") or 0)),
        "recentP50Ms": max(0, int(payload.get("recentP50Ms") or 0)),
        "recentP95Ms": max(0, int(payload.get("recentP95Ms") or 0)),
        "hottestPhase": coerce_text(payload.get("hottestPhase")),
        "avoidedSubprocessCount": max(0, int(payload.get("avoidedSubprocessCount") or 0)),
        "latestAvoidedSubprocesses": dedupe_strings(payload.get("latestAvoidedSubprocesses"), max_items=16),
        "summary": normalize_preview(payload.get("summary"), 220) or base["summary"],
        "statePath": str(HOT_PATH_LATENCY_STATE_REL),
        "eventsPath": str(HOT_PATH_LATENCY_EVENTS_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def load_hot_path_latency_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_hot_path_latency_state(read_json(workspace / HOT_PATH_LATENCY_STATE_REL, {}))


def _percentile(values: list[int], pct: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    if len(ordered) == 1:
        return int(ordered[0])
    rank = max(0, min(len(ordered) - 1, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return int(ordered[rank])


def _hottest_phase(events: list[dict[str, Any]]) -> str:
    totals: dict[str, int] = {}
    for event in events:
        phase_timings = normalize_phase_timings(event.get("phaseTimingsMs"))
        for phase, value in phase_timings.items():
            if phase == "total":
                continue
            totals[phase] = totals.get(phase, 0) + max(0, int(value or 0))
    if not totals:
        return ""
    return max(totals.items(), key=lambda item: item[1])[0]


def record_hot_path_latency(
    workspace: pathlib.Path,
    *,
    turn_id: str,
    fastpath_used: bool,
    fastpath_class: str,
    parser_provenance: dict[str, Any] | None,
    phase_timings_ms: dict[str, Any] | None,
    avoided_subprocesses: list[str] | tuple[str, ...] | None,
) -> dict[str, Any]:
    event = {
        "eventId": f"hpl-{uuid.uuid4().hex[:12]}",
        "createdAt": now_iso(),
        "turnId": coerce_text(turn_id),
        "fastpathUsed": bool(fastpath_used),
        "fastpathClass": coerce_text(fastpath_class),
        "parserProvenance": parser_provenance if isinstance(parser_provenance, dict) else {},
        "phaseTimingsMs": normalize_phase_timings(phase_timings_ms),
        "avoidedSubprocesses": dedupe_strings(list(avoided_subprocesses or []), max_items=16),
    }
    append_jsonl(workspace / HOT_PATH_LATENCY_EVENTS_REL, event)
    recent = read_jsonl(workspace / HOT_PATH_LATENCY_EVENTS_REL, limit=RECENT_EVENT_LIMIT)
    totals = [max(0, int(normalize_phase_timings(item.get("phaseTimingsMs")).get("total") or 0)) for item in recent]
    latest_total = max(0, int(event["phaseTimingsMs"].get("total") or 0))
    hottest_phase = _hottest_phase(recent)
    summary = normalize_preview(
        " / ".join(
            [
                f"latest={latest_total}ms",
                f"p50={int(statistics.median(totals)) if totals else 0}ms",
                f"p95={_percentile(totals, 95)}ms",
                f"hottest={hottest_phase or 'none'}",
                f"avoided={len(event['avoidedSubprocesses'])}",
            ]
        ),
        220,
    )
    state = normalize_hot_path_latency_state(
        {
            "available": True,
            "latestTurnId": coerce_text(turn_id),
            "latestFastpathUsed": bool(fastpath_used),
            "latestFastpathClass": coerce_text(fastpath_class),
            "latestParserProvenance": parser_provenance if isinstance(parser_provenance, dict) else {},
            "latestPhaseTimingsMs": event["phaseTimingsMs"],
            "latestTotalMs": latest_total,
            "recentCount": len(recent),
            "recentP50Ms": int(statistics.median(totals)) if totals else 0,
            "recentP95Ms": _percentile(totals, 95),
            "hottestPhase": hottest_phase,
            "avoidedSubprocessCount": len(event["avoidedSubprocesses"]),
            "latestAvoidedSubprocesses": event["avoidedSubprocesses"],
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        }
    )
    write_json_file(workspace / HOT_PATH_LATENCY_STATE_REL, state)
    return state


def apply_hot_path_latency_runtime_state(workspace: pathlib.Path, runtime: dict[str, Any]) -> dict[str, Any]:
    payload = dict(runtime if isinstance(runtime, dict) else {})
    state = load_hot_path_latency_state(workspace)
    payload["hotPathLatencyState"] = state
    payload["hotPathLatencySummary"] = coerce_text(state.get("summary"))
    return payload
