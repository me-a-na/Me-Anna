from __future__ import annotations

import uuid
from typing import Any


PROVIDER_ENVELOPE_VERSION = "sdk_openai_compat_v2"
PROBE_FAMILIES = {
    "hidden_probe": "sdk_gateway_hidden_probe",
    "handshake": "sdk_gateway_handshake",
}


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return coerce_text(value).lower() in {"1", "true", "yes", "on"}


def hidden_probe_prompt(prompt_text: str, *, lane: str) -> str:
    normalized_lane = coerce_text(lane).lower() or "main"
    prompt = coerce_text(prompt_text)
    return f"[SDK-1 hidden synthetic {normalized_lane} handshake]\n{prompt}".strip()


def build_probe_metadata(
    *,
    lane: str,
    request_id: str = "",
    trace_id: str = "",
    synthetic_marker: str = "",
    turn_id: str = "",
    thinking_level: str = "",
    request_kind: str = "",
) -> dict[str, str]:
    normalized_request_id = coerce_text(request_id) or f"sdkgw_{uuid.uuid4().hex}"
    normalized_trace_id = coerce_text(trace_id) or uuid.uuid4().hex
    normalized_lane = coerce_text(lane).lower() or "main"
    normalized_marker = coerce_text(synthetic_marker) or PROBE_FAMILIES["handshake"]
    return {
        "turn_id": coerce_text(turn_id) or f"turn_{normalized_request_id}",
        "origin_class": "synthetic_probe",
        "visibility_class": "hidden_synthetic",
        "synthetic_marker": normalized_marker,
        "trace_id": normalized_trace_id,
        "lane": normalized_lane,
        "thinking_level": coerce_text(thinking_level).lower(),
        "request_kind": coerce_text(request_kind),
    }


def build_hidden_probe_request(
    *,
    model_alias: str,
    prompt_text: str,
    lane: str,
    request_id: str = "",
    trace_id: str = "",
    synthetic_marker: str = "",
    thinking_level: str = "",
    request_kind: str = "",
) -> dict[str, Any]:
    normalized_request_id = coerce_text(request_id) or f"sdkgw_{uuid.uuid4().hex}"
    metadata = build_probe_metadata(
        lane=lane,
        request_id=normalized_request_id,
        trace_id=trace_id,
        synthetic_marker=synthetic_marker,
        thinking_level=thinking_level,
        request_kind=request_kind,
    )
    return {
        "model": coerce_text(model_alias),
        "messages": [{"role": "user", "content": hidden_probe_prompt(prompt_text, lane=lane)}],
        "metadata": metadata,
        "request_id": normalized_request_id,
        "providerEnvelopeVersion": PROVIDER_ENVELOPE_VERSION,
    }


def extract_user_text(messages: Any) -> str:
    if not isinstance(messages, list):
        return ""
    parts: list[str] = []
    for item in messages:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("role")).lower() != "user":
            continue
        content = item.get("content")
        if isinstance(content, str):
            text = coerce_text(content)
            if text:
                parts.append(text)
            continue
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if coerce_text(block.get("type")).lower() != "text":
                    continue
                text = coerce_text(block.get("text"))
                if text:
                    parts.append(text)
    return "\n".join(parts).strip()


def parse_request_metadata(body: dict[str, Any], headers: dict[str, Any] | None = None) -> dict[str, str]:
    metadata = body.get("metadata") if isinstance(body.get("metadata"), dict) else {}
    header_map = headers if isinstance(headers, dict) else {}
    return {
        "turn_id": coerce_text(metadata.get("turn_id")) or coerce_text(header_map.get("X-ME-ANNA-Turn-Id")),
        "origin_class": coerce_text(metadata.get("origin_class")) or coerce_text(header_map.get("X-ME-ANNA-Origin-Class")),
        "visibility_class": coerce_text(metadata.get("visibility_class")) or coerce_text(header_map.get("X-ME-ANNA-Visibility-Class")),
        "synthetic_marker": coerce_text(metadata.get("synthetic_marker")) or coerce_text(header_map.get("X-ME-ANNA-Synthetic")),
        "trace_id": coerce_text(metadata.get("trace_id")) or coerce_text(header_map.get("X-ME-ANNA-Trace-Id")),
        "thinking_level": coerce_text(metadata.get("thinking_level")) or coerce_text(header_map.get("X-ME-ANNA-Thinking-Level")).lower(),
        "request_kind": coerce_text(metadata.get("request_kind")) or coerce_text(header_map.get("X-ME-ANNA-Request-Kind")),
    }


def error_payload(message: str, *, error_type: str = "invalid_request_error") -> dict[str, Any]:
    return {
        "error": {
            "message": coerce_text(message) or "invalid request",
            "type": coerce_text(error_type) or "invalid_request_error",
        },
        "providerEnvelopeVersion": PROVIDER_ENVELOPE_VERSION,
    }


def normalize_chat_completion_request(
    body: dict[str, Any] | None,
    aliases: dict[str, Any] | None,
    *,
    headers: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = body if isinstance(body, dict) else {}
    alias_map = aliases if isinstance(aliases, dict) else {}
    if not payload:
        return {"ok": False, "status": 400, "error": error_payload("request body must be an object")}
    if coerce_bool(payload.get("stream")):
        return {"ok": False, "status": 400, "error": error_payload("streaming is not supported in SDK-1")}
    model_alias = coerce_text(payload.get("model"))
    alias_entry = alias_map.get(model_alias) if isinstance(alias_map.get(model_alias), dict) else {}
    lane = coerce_text(alias_entry.get("lane")).lower()
    if lane not in {"main", "backvoice"}:
        return {"ok": False, "status": 400, "error": error_payload(f"unknown model alias: {model_alias}")}
    prompt_text = extract_user_text(payload.get("messages"))
    if not prompt_text:
        return {"ok": False, "status": 400, "error": error_payload("messages must include user text")}
    request_id = coerce_text(payload.get("request_id")) or f"sdkgw_{uuid.uuid4().hex}"
    raw_metadata = parse_request_metadata(payload, headers)
    synthetic_marker = coerce_text(raw_metadata.get("synthetic_marker")) or PROBE_FAMILIES["handshake"]
    metadata = build_probe_metadata(
        lane=lane,
        request_id=request_id,
        trace_id=coerce_text(raw_metadata.get("trace_id")),
        synthetic_marker=synthetic_marker,
        turn_id=coerce_text(raw_metadata.get("turn_id")),
        thinking_level=coerce_text(raw_metadata.get("thinking_level")).lower(),
        request_kind=coerce_text(raw_metadata.get("request_kind")),
    )
    return {
        "ok": True,
        "request": {
            "requestId": request_id,
            "traceId": metadata["trace_id"],
            "lane": lane,
            "modelAlias": model_alias,
            "promptText": prompt_text,
            "thinkingLevel": coerce_text(metadata.get("thinking_level")).lower(),
            "requestKind": coerce_text(metadata.get("request_kind")),
            "metadata": metadata,
            "providerEnvelopeVersion": PROVIDER_ENVELOPE_VERSION,
        },
    }


def build_chat_completion_response(
    *,
    request: dict[str, Any],
    result: dict[str, Any],
) -> dict[str, Any]:
    me_anna = dict(result if isinstance(result, dict) else {})
    me_anna["providerEnvelopeVersion"] = PROVIDER_ENVELOPE_VERSION
    return {
        "id": coerce_text(request.get("requestId")),
        "object": "chat.completion",
        "created": int(uuid.uuid4().int % 2_000_000_000),
        "model": coerce_text(request.get("modelAlias")),
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": coerce_text(result.get("content"))},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        "me_anna": me_anna,
        "metadataEcho": request.get("metadata") if isinstance(request.get("metadata"), dict) else {},
        "providerEnvelopeVersion": PROVIDER_ENVELOPE_VERSION,
    }


def build_chat_completion_error(
    *,
    request: dict[str, Any],
    result: dict[str, Any],
) -> dict[str, Any]:
    me_anna = dict(result if isinstance(result, dict) else {})
    me_anna["providerEnvelopeVersion"] = PROVIDER_ENVELOPE_VERSION
    return {
        "error": {
            "message": coerce_text(result.get("summary")) or "gateway handshake failed",
            "type": "api_error",
        },
        "me_anna": me_anna,
        "providerEnvelopeVersion": PROVIDER_ENVELOPE_VERSION,
        "requestId": coerce_text(request.get("requestId")),
    }
