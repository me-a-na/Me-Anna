from __future__ import annotations

import json
import pathlib
import secrets
import statistics
from datetime import datetime, timezone
from typing import Any

REQUEST_ATTRIBUTION_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "request-attribution-events.jsonl"
REQUEST_ATTRIBUTION_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "request-attribution-state.json"
RECENT_REQUEST_ID_LIMIT = 256
RECENT_MAIN_INPUT_TOKEN_LIMIT = 64
HUGE_CALL_THRESHOLD = 96000
SYNTHETIC_SESSION_EXACT = {"__no_session__", "__idle__"}
SYNTHETIC_SESSION_PREFIXES = (
    "me-anna-regression-",
    "anon:",
    "agent:main:anon:",
    "agent:backvoice:sdk-handshake:",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def parse_iso(value: Any) -> datetime | None:
    raw = coerce_text(value)
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def is_synthetic_session_key(session_key: Any) -> bool:
    normalized = coerce_text(session_key)
    if not normalized:
        return False
    if normalized in SYNTHETIC_SESSION_EXACT:
        return True
    return any(normalized.startswith(prefix) for prefix in SYNTHETIC_SESSION_PREFIXES)


def visible_event(event: dict[str, Any] | None) -> dict[str, Any]:
    item = event if isinstance(event, dict) else {}
    if is_synthetic_session_key(item.get("sessionKey")):
        return {}
    return dict(item)


def default_request_attribution_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_request_attribution_state_v1",
        "latestMainCall": {},
        "latestBackvoiceCall": {},
        "latestReviewCall": {},
        "latestProposalCall": {},
        "latestHugeCall": {},
        "recentMainInputTokens": [],
        "recentRequestIds": [],
        "summary": "No request attribution rows recorded yet.",
        "statePath": str(REQUEST_ATTRIBUTION_STATE_REL),
        "eventsPath": str(REQUEST_ATTRIBUTION_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def _percentile(values: list[int], percentile: float) -> int:
    if not values:
        return 0
    if len(values) == 1:
        return int(values[0])
    ordered = sorted(int(max(0, item)) for item in values)
    index = max(0, min(len(ordered) - 1, round((len(ordered) - 1) * percentile)))
    return int(ordered[index])


def normalize_event(event: dict[str, Any] | None) -> dict[str, Any]:
    item = event if isinstance(event, dict) else {}
    return {
        "requestId": coerce_text(item.get("requestId")) or f"req-{secrets.token_hex(8)}",
        "turnId": coerce_text(item.get("turnId")),
        "sessionKey": coerce_text(item.get("sessionKey")),
        "lane": coerce_text(item.get("lane")) or "other",
        "callClass": coerce_text(item.get("callClass")) or "other",
        "providerRef": coerce_text(item.get("providerRef")) or "unknown",
        "gatewayRef": coerce_text(item.get("gatewayRef")) or "unknown",
        "accountRef": coerce_text(item.get("accountRef")) or "unknown",
        "authProfileRef": coerce_text(item.get("authProfileRef")) or "unknown",
        "modelRef": coerce_text(item.get("modelRef")) or "unknown",
        "inputTokens": max(0, coerce_int(item.get("inputTokens"))),
        "outputTokens": max(0, coerce_int(item.get("outputTokens"))),
        "totalTokens": max(0, coerce_int(item.get("totalTokens"))),
        "cacheReadTokens": max(0, coerce_int(item.get("cacheReadTokens"))),
        "visiblePromptTokens": max(0, coerce_int(item.get("visiblePromptTokens"))),
        "hiddenContextTokens": max(0, coerce_int(item.get("hiddenContextTokens"))),
        "toolOutputTokens": max(0, coerce_int(item.get("toolOutputTokens"))),
        "budgetClass": coerce_text(item.get("budgetClass")) or "unknown",
        "policyAction": coerce_text(item.get("policyAction")) or "unknown",
        "transportSessionId": coerce_text(item.get("transportSessionId")),
        "transportSessionAction": coerce_text(item.get("transportSessionAction")),
        "preRotationTransportSessionId": coerce_text(item.get("preRotationTransportSessionId")),
        "postRotationTransportSessionId": coerce_text(item.get("postRotationTransportSessionId")),
        "preRotationObservedInputTokens": max(0, coerce_int(item.get("preRotationObservedInputTokens"))),
        "preRotationObservedCacheRead": max(0, coerce_int(item.get("preRotationObservedCacheRead"))),
        "postRotationObservedInputTokens": max(0, coerce_int(item.get("postRotationObservedInputTokens"))),
        "postRotationObservedCacheRead": max(0, coerce_int(item.get("postRotationObservedCacheRead"))),
        "rotationRetryPerformed": bool(item.get("rotationRetryPerformed")),
        "status": coerce_text(item.get("status")) or "unknown",
        "latencyMs": max(0, coerce_int(item.get("latencyMs"))),
        "callId": coerce_text(item.get("callId")),
        "traceId": coerce_text(item.get("traceId")),
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
    }


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / REQUEST_ATTRIBUTION_STATE_REL, {})
    state = default_request_attribution_state()
    if isinstance(payload, dict):
        state.update(payload)
    state["recentMainInputTokens"] = [
        max(0, coerce_int(item))
        for item in (state.get("recentMainInputTokens") if isinstance(state.get("recentMainInputTokens"), list) else [])
    ][-RECENT_MAIN_INPUT_TOKEN_LIMIT:]
    state["recentRequestIds"] = [
        coerce_text(item)
        for item in (state.get("recentRequestIds") if isinstance(state.get("recentRequestIds"), list) else [])
        if coerce_text(item)
    ][-RECENT_REQUEST_ID_LIMIT:]
    state["statePath"] = str(REQUEST_ATTRIBUTION_STATE_REL)
    state["eventsPath"] = str(REQUEST_ATTRIBUTION_EVENTS_REL)
    return state


def provider_provenance_summary(state: dict[str, Any] | None) -> dict[str, Any]:
    item = state if isinstance(state, dict) else default_request_attribution_state()
    main_inputs = [
        max(0, coerce_int(value))
        for value in (item.get("recentMainInputTokens") if isinstance(item.get("recentMainInputTokens"), list) else [])
    ]
    latest_main = visible_event(item.get("latestMainCall") if isinstance(item.get("latestMainCall"), dict) else {})
    latest_backvoice = visible_event(item.get("latestBackvoiceCall") if isinstance(item.get("latestBackvoiceCall"), dict) else {})
    latest_review = visible_event(item.get("latestReviewCall") if isinstance(item.get("latestReviewCall"), dict) else {})
    latest_huge = visible_event(item.get("latestHugeCall") if isinstance(item.get("latestHugeCall"), dict) else {})
    summary_parts = []
    if latest_main:
        summary_parts.append(
            "latest main %s via %s/%s tokens=%s"
            % (
                coerce_text(latest_main.get("status")) or "unknown",
                coerce_text(latest_main.get("providerRef")) or "unknown",
                coerce_text(latest_main.get("accountRef")) or "unknown",
                max(0, coerce_int(latest_main.get("totalTokens"))),
            )
        )
    if latest_backvoice:
        summary_parts.append(
            "latest backvoice %s via %s/%s tokens=%s"
            % (
                coerce_text(latest_backvoice.get("status")) or "unknown",
                coerce_text(latest_backvoice.get("providerRef")) or "unknown",
                coerce_text(latest_backvoice.get("accountRef")) or "unknown",
                max(0, coerce_int(latest_backvoice.get("totalTokens"))),
            )
        )
    if latest_huge:
        summary_parts.append(
            "latest huge call lane=%s tokens=%s"
            % (coerce_text(latest_huge.get("lane")) or "unknown", max(0, coerce_int(latest_huge.get("totalTokens"))))
        )
    return {
        "latestMainCall": latest_main,
        "latestBackvoiceCall": latest_backvoice,
        "latestReviewCall": latest_review,
        "latestHugeCall": latest_huge,
        "recentP50MainInputTokens": int(statistics.median(main_inputs)) if main_inputs else 0,
        "recentP95MainInputTokens": _percentile(main_inputs, 0.95),
        "summary": normalize_preview(" / ".join(summary_parts) or "No request attribution rows recorded yet.", 220),
        "updatedAt": coerce_text(item.get("lastUpdatedAt")),
    }


def _update_summary(state: dict[str, Any], event: dict[str, Any]) -> None:
    lane = coerce_text(event.get("lane"))
    total_tokens = max(0, coerce_int(event.get("totalTokens")))
    if lane == "main":
        state["latestMainCall"] = event
        recent = state.get("recentMainInputTokens") if isinstance(state.get("recentMainInputTokens"), list) else []
        recent.append(max(0, coerce_int(event.get("inputTokens"))))
        state["recentMainInputTokens"] = recent[-RECENT_MAIN_INPUT_TOKEN_LIMIT:]
    elif lane == "backvoice":
        state["latestBackvoiceCall"] = event
    elif lane == "review":
        state["latestReviewCall"] = event
    elif lane == "proposal":
        state["latestProposalCall"] = event
    latest_huge = state.get("latestHugeCall") if isinstance(state.get("latestHugeCall"), dict) else {}
    latest_huge_total = max(0, coerce_int(latest_huge.get("totalTokens")))
    if total_tokens >= HUGE_CALL_THRESHOLD and (
        not latest_huge
        or parse_iso(event.get("createdAt")) >= parse_iso(latest_huge.get("createdAt"))
        or total_tokens >= latest_huge_total
    ):
        state["latestHugeCall"] = event
    seen = state.get("recentRequestIds") if isinstance(state.get("recentRequestIds"), list) else []
    seen.append(coerce_text(event.get("requestId")))
    state["recentRequestIds"] = [item for item in seen if item][-RECENT_REQUEST_ID_LIMIT:]
    latest_main = state.get("latestMainCall") if isinstance(state.get("latestMainCall"), dict) else {}
    latest_backvoice = state.get("latestBackvoiceCall") if isinstance(state.get("latestBackvoiceCall"), dict) else {}
    summary_parts = []
    if latest_main:
        summary_parts.append(
            "latest main %s via %s/%s tokens=%s"
            % (
                coerce_text(latest_main.get("status")) or "unknown",
                coerce_text(latest_main.get("providerRef")) or "unknown",
                coerce_text(latest_main.get("accountRef")) or "unknown",
                max(0, coerce_int(latest_main.get("totalTokens"))),
            )
        )
    if latest_backvoice:
        summary_parts.append(
            "latest backvoice %s via %s/%s tokens=%s"
            % (
                coerce_text(latest_backvoice.get("status")) or "unknown",
                coerce_text(latest_backvoice.get("providerRef")) or "unknown",
                coerce_text(latest_backvoice.get("accountRef")) or "unknown",
                max(0, coerce_int(latest_backvoice.get("totalTokens"))),
            )
        )
    huge = state.get("latestHugeCall") if isinstance(state.get("latestHugeCall"), dict) else {}
    if huge:
        summary_parts.append(
            "latest huge call lane=%s tokens=%s"
            % (coerce_text(huge.get("lane")) or "unknown", max(0, coerce_int(huge.get("totalTokens"))))
        )
    state["summary"] = normalize_preview(" / ".join(summary_parts) or "No request attribution rows recorded yet.", 220)
    state["lastUpdatedAt"] = coerce_text(event.get("createdAt")) or now_iso()


def record_call(workspace: pathlib.Path, event: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_event(event)
    state = load_state(workspace)
    if is_synthetic_session_key(normalized.get("sessionKey")):
        return {
            "recorded": False,
            "reason": "hidden_synthetic_session",
            "event": normalized,
            "state": state,
        }
    request_id = coerce_text(normalized.get("requestId"))
    if request_id and request_id in (state.get("recentRequestIds") if isinstance(state.get("recentRequestIds"), list) else []):
        return {
            "recorded": False,
            "reason": "duplicate_request_id",
            "event": normalized,
            "state": state,
        }
    append_jsonl(workspace / REQUEST_ATTRIBUTION_EVENTS_REL, normalized)
    _update_summary(state, normalized)
    write_json(workspace / REQUEST_ATTRIBUTION_STATE_REL, state)
    return {
        "recorded": True,
        "event": normalized,
        "state": state,
    }


def build_request_context(
    *,
    lane: str,
    call_class: str,
    turn_id: str = "",
    session_key: str = "",
    queue_id: str = "",
    temporal_intent_id: str = "",
    workflow_id: str = "",
    origin_class: str = "",
    visibility_class: str = "",
    request_id: str = "",
) -> dict[str, Any]:
    normalized_request_id = coerce_text(request_id) or f"req-{secrets.token_hex(8)}"
    trace_id_hex = secrets.token_hex(16)
    span_id_hex = secrets.token_hex(8)
    baggage_items = {
        "request_id": normalized_request_id,
        "turn_id": coerce_text(turn_id),
        "session_key": coerce_text(session_key),
        "lane": coerce_text(lane),
        "queue_id": coerce_text(queue_id),
        "temporal_intent_id": coerce_text(temporal_intent_id),
        "workflow_id": coerce_text(workflow_id),
        "origin_class": coerce_text(origin_class),
        "visibility_class": coerce_text(visibility_class),
    }
    traceparent = f"00-{trace_id_hex}-{span_id_hex}-01"
    baggage_header = ",".join([f"{key}={value}" for key, value in baggage_items.items() if value])
    try:
        from opentelemetry import baggage, context as otel_context, propagate, trace
        from opentelemetry.trace import NonRecordingSpan, SpanContext, TraceFlags, TraceState

        ctx = otel_context.Context()
        for key, value in baggage_items.items():
            if value:
                ctx = baggage.set_baggage(key, value, context=ctx)
        span_context = SpanContext(
            trace_id=int(trace_id_hex, 16),
            span_id=int(span_id_hex, 16),
            is_remote=False,
            trace_flags=TraceFlags(0x01),
            trace_state=TraceState(),
        )
        ctx = trace.set_span_in_context(NonRecordingSpan(span_context), context=ctx)
        carrier: dict[str, str] = {}
        propagate.inject(carrier, context=ctx)
        traceparent = coerce_text(carrier.get("traceparent")) or traceparent
        baggage_header = coerce_text(carrier.get("baggage")) or baggage_header
    except Exception:
        pass
    return {
        "requestId": normalized_request_id,
        "lane": coerce_text(lane) or "other",
        "callClass": coerce_text(call_class) or "other",
        "traceId": trace_id_hex,
        "traceparent": traceparent,
        "baggage": baggage_header,
        "baggageItems": baggage_items,
        "createdAt": now_iso(),
    }


def baggage_env(context_payload: dict[str, Any] | None) -> dict[str, str]:
    payload = context_payload if isinstance(context_payload, dict) else {}
    env: dict[str, str] = {}
    traceparent = coerce_text(payload.get("traceparent"))
    baggage_header = coerce_text(payload.get("baggage"))
    if traceparent:
        env["TRACEPARENT"] = traceparent
    if baggage_header:
        env["BAGGAGE"] = baggage_header
    return env
