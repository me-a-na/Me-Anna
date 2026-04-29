#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

import backvoice_gateway
import me_anna_reasoning_tiers
import me_anna_sdk_provider_envelope as sdk_envelope
import me_anna_sdk_session_shell as sdk_session_shell
import me_anna_sdk_adapter
from websockets.sync.client import connect as websocket_connect


CONFIG_REL = pathlib.Path("brain") / "config" / "me_anna_sdk_gateway.json"
GATEWAY_PROTOCOL_VERSION = 3


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def load_gateway_config(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / CONFIG_REL, {})
    base = {
        "kind": "me_anna_sdk_gateway_config_v1",
        "gatewayMode": "custom",
        "host": "127.0.0.1",
        "port": 18890,
        "baseUrl": "http://127.0.0.1:18890/v1",
        "healthUrl": "http://127.0.0.1:18890/health",
        "loopbackOnly": True,
        "requestTimeoutSeconds": 150,
        "mainGatewayUrl": "ws://127.0.0.1:18790",
        "mainGatewayResponsesUrl": "http://127.0.0.1:18790/v1/responses",
        "backvoiceGatewayUrl": "ws://127.0.0.1:18789",
        "mainStateRoot": str(pathlib.Path.home() / ".openclaw-fastlane"),
        "backvoiceStateRoot": str(pathlib.Path.home() / ".openclaw-fastlane-backvoice"),
        "syntheticMainSessionKeyPrefix": "anon:sdk-gateway-main:",
        "syntheticBackvoiceSessionKeyPrefix": "agent:backvoice:sdk-handshake:",
        "aliases": {
            "me-anna-main": {"lane": "main"},
            "me-anna-backvoice": {"lane": "backvoice"},
        },
    }
    if isinstance(payload, dict):
        base.update(payload)
    return base
def main_gateway_token() -> str:
    config = read_json(pathlib.Path.home() / ".openclaw-fastlane" / "openclaw.json", {})
    gateway = config.get("gateway") if isinstance(config.get("gateway"), dict) else {}
    auth = gateway.get("auth") if isinstance(gateway.get("auth"), dict) else {}
    return coerce_text(auth.get("token"))


def main_gateway_version() -> str:
    config = read_json(pathlib.Path.home() / ".openclaw-fastlane" / "openclaw.json", {})
    meta = config.get("meta") if isinstance(config.get("meta"), dict) else {}
    return coerce_text(meta.get("lastTouchedVersion")) or "2026.3.23-2"


def main_gateway_connect_params(token: str, nonce: str) -> dict[str, Any]:
    runtime_root = backvoice_gateway.client_runtime_root_for_profile("fastlane")
    identity = backvoice_gateway.operator_device_identity(runtime_root) if runtime_root is not None else {}
    device_id = coerce_text(identity.get("deviceId"))
    scopes = backvoice_gateway.current_gateway_client_scopes(runtime_root, device_id) if runtime_root is not None and device_id else list(backvoice_gateway.FULL_OPERATOR_SCOPES)
    client_id = backvoice_gateway.DEFAULT_GATEWAY_CLIENT_ID
    client_mode = "cli"
    platform_name = backvoice_gateway.DEFAULT_GATEWAY_PLATFORM
    version = main_gateway_version()
    signed_at_ms = int(time.time() * 1000)
    device_payload = None
    if device_id and coerce_text(identity.get("privateKeyPem")) and coerce_text(identity.get("publicKeyPem")):
        sign_input = "|".join(
            [
                "v3",
                device_id,
                client_id,
                client_mode,
                "operator",
                ",".join(scopes),
                str(signed_at_ms),
                token,
                nonce,
                platform_name,
                "",
            ]
        )
        signature, public_key = backvoice_gateway.sign_gateway_device_payload_with_node(
            private_key_pem=coerce_text(identity.get("privateKeyPem")),
            public_key_pem=coerce_text(identity.get("publicKeyPem")),
            payload=sign_input,
        )
        device_payload = {
            "id": device_id,
            "publicKey": public_key,
            "signature": signature,
            "signedAt": signed_at_ms,
            "nonce": nonce,
        }
    params: dict[str, Any] = {
        "minProtocol": GATEWAY_PROTOCOL_VERSION,
        "maxProtocol": GATEWAY_PROTOCOL_VERSION,
        "client": {
            "id": client_id,
            "version": version,
            "platform": platform_name,
            "mode": client_mode,
        },
        "role": "operator",
        "scopes": scopes,
        "caps": [],
        "commands": [],
        "permissions": {},
        "auth": {"token": token},
        "locale": "en-US",
        "userAgent": f"openclaw-cli/{version}",
    }
    if isinstance(device_payload, dict):
        params["device"] = device_payload
    return params


def main_gateway_ws_call_json(
    *,
    gateway_url: str,
    token: str,
    method: str,
    params: dict[str, Any],
    timeout_seconds: int,
) -> tuple[dict[str, Any] | None, str, int]:
    started = time.perf_counter()
    try:
        with websocket_connect(
            gateway_url,
            open_timeout=max(5, min(20, int(timeout_seconds or 30))),
            close_timeout=5,
            ping_interval=20,
            ping_timeout=20,
            proxy=None,
        ) as ws:
            challenge = backvoice_gateway.parse_json_output(coerce_text(ws.recv(timeout=max(5, min(20, int(timeout_seconds or 30))))))
            connect_id = uuid.uuid4().hex
            ws.send(
                json.dumps(
                    {
                        "type": "req",
                        "id": connect_id,
                        "method": "connect",
                        "params": main_gateway_connect_params(
                            token,
                            coerce_text(((challenge.get("payload") or {}) if isinstance(challenge, dict) and isinstance(challenge.get("payload"), dict) else {}).get("nonce")),
                        ),
                    },
                    ensure_ascii=True,
                )
            )
            connect_deadline = time.time() + max(5, min(20, int(timeout_seconds or 30)))
            while time.time() < connect_deadline:
                frame = backvoice_gateway.parse_json_output(coerce_text(ws.recv(timeout=max(1, connect_deadline - time.time()))))
                if not isinstance(frame, dict):
                    continue
                if coerce_text(frame.get("type")) != "res" or coerce_text(frame.get("id")) != connect_id:
                    continue
                if not bool(frame.get("ok")):
                    latency_ms = int((time.perf_counter() - started) * 1000)
                    return None, backvoice_gateway.gateway_ws_error_text(frame), latency_ms
                break
            else:
                latency_ms = int((time.perf_counter() - started) * 1000)
                return None, "main gateway ws connect timed out", latency_ms
            req_id = uuid.uuid4().hex
            ws.send(
                json.dumps(
                    {
                        "type": "req",
                        "id": req_id,
                        "method": method,
                        "params": params,
                    },
                    ensure_ascii=True,
                )
            )
            response_deadline = time.time() + max(5, int(timeout_seconds or 30))
            while time.time() < response_deadline:
                frame = backvoice_gateway.parse_json_output(coerce_text(ws.recv(timeout=max(1, response_deadline - time.time()))))
                if not isinstance(frame, dict):
                    continue
                if coerce_text(frame.get("type")) != "res" or coerce_text(frame.get("id")) != req_id:
                    continue
                latency_ms = int((time.perf_counter() - started) * 1000)
                if not bool(frame.get("ok")):
                    return None, backvoice_gateway.gateway_ws_error_text(frame), latency_ms
                payload = frame.get("payload") if isinstance(frame.get("payload"), dict) else {}
                return payload, "", latency_ms
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return None, coerce_text(exc), latency_ms
    latency_ms = int((time.perf_counter() - started) * 1000)
    return None, f"main gateway {method} timed out", latency_ms


def gateway_call_json(
    workspace: pathlib.Path,
    *,
    client_profile: str,
    gateway_url: str,
    gateway_token: str,
    action: str,
    params: dict[str, Any],
    timeout_seconds: int,
) -> tuple[dict[str, Any] | None, str, int]:
    ok, code, stdout, stderr, latency_ms = backvoice_gateway.run_openclaw_gateway_command(
        workspace,
        client_profile=client_profile,
        args=[
            "gateway",
            "call",
            action,
            "--url",
            gateway_url,
            "--token",
            gateway_token,
            "--json",
            "--expect-final",
            "--params",
            json.dumps(params, ensure_ascii=True),
        ],
        timeout_seconds=timeout_seconds,
    )
    parsed = backvoice_gateway.parse_json_output(stdout)
    if not ok or not isinstance(parsed, dict):
        return None, coerce_text(stderr or stdout or f"gateway {action} failed (code={code})"), latency_ms
    return parsed, "", latency_ms


def session_snapshot_generic(
    workspace: pathlib.Path,
    *,
    client_profile: str,
    gateway_url: str,
    gateway_token: str,
    session_key: str,
    timeout_seconds: int,
) -> tuple[dict[str, Any] | None, str, int]:
    if client_profile == "fastlane":
        parsed, error, latency_ms = main_gateway_ws_call_json(
            gateway_url=gateway_url,
            token=gateway_token,
            method="sessions.get",
            params={"key": session_key},
            timeout_seconds=max(10, int(timeout_seconds or 20)),
        )
    else:
        parsed, error, latency_ms = backvoice_gateway.gateway_ws_call_json_with_profile(
            workspace,
            client_profile=client_profile,
            ws_url=gateway_url,
            token=gateway_token,
            method="sessions.get",
            params={"key": session_key},
            timeout_seconds=max(10, int(timeout_seconds or 20)),
        )
    if not isinstance(parsed, dict):
        return None, coerce_text(error or "sessions.get failed"), latency_ms
    return parsed, "", latency_ms


def latest_assistant_text_from_session_entry(
    entry: dict[str, Any],
    *,
    expected_user_text: str = "",
    expected_request_id: str = "",
) -> tuple[str, dict[str, Any], str]:
    session_file = pathlib.Path(coerce_text(entry.get("sessionFile")))
    if not session_file.exists():
        return "", {}, str(session_file)
    try:
        lines = session_file.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return "", {}, str(session_file)
    latest_assistant = ""
    latest_row: dict[str, Any] = {}
    pending_match = False
    for raw_line in lines:
        raw = coerce_text(raw_line)
        if not raw:
            continue
        try:
            payload = json.loads(raw)
        except Exception:
            continue
        if not isinstance(payload, dict):
            continue
        if coerce_text(payload.get("type")) != "message":
            continue
        message = payload.get("message") if isinstance(payload.get("message"), dict) else {}
        if coerce_text(message.get("role")) == "user":
            candidate_user = backvoice_gateway.extract_message_text(message)
            if expected_request_id and expected_request_id not in coerce_text(candidate_user):
                pending_match = False
                continue
            if expected_user_text and coerce_text(expected_user_text) not in coerce_text(candidate_user):
                pending_match = False
                continue
            pending_match = True
            continue
        if coerce_text(message.get("role")) != "assistant":
            continue
        candidate = backvoice_gateway.extract_message_text(message)
        if candidate and pending_match:
            latest_assistant = candidate
            latest_row = payload
            pending_match = False
    return latest_assistant, latest_row, str(session_file)


def latest_assistant_text_from_recent_main_session_files(
    state_root: pathlib.Path,
    *,
    expected_user_text: str = "",
    expected_request_id: str = "",
    max_files: int = 24,
) -> tuple[str, dict[str, Any], str]:
    sessions_dir = state_root / "agents" / "main" / "sessions"
    if not sessions_dir.exists():
        return "", {}, ""
    candidates = sorted(
        sessions_dir.glob("*.jsonl"),
        key=lambda path: path.stat().st_mtime if path.exists() else 0.0,
        reverse=True,
    )
    for path in candidates[: max(1, max_files)]:
        text, row, session_file = latest_assistant_text_from_session_entry(
            {"sessionFile": str(path)},
            expected_user_text=expected_user_text,
            expected_request_id=expected_request_id,
        )
        if text:
            return text, row, session_file
    return "", {}, ""


def main_openresponses_session_key(request_id: str) -> str:
    request_token = hashlib.sha256(coerce_text(request_id).encode("utf-8", errors="replace")).hexdigest()[:16]
    return f"agent:main:direct:sdk-gateway-main-{request_token}"


def extract_openresponses_text(payload: dict[str, Any]) -> str:
    direct = coerce_text(payload.get("output_text"))
    if direct:
        return direct
    parts: list[str] = []
    output_items = payload.get("output") if isinstance(payload.get("output"), list) else []
    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_text = coerce_text(item.get("text"))
        if item_text:
            parts.append(item_text)
        content = item.get("content") if isinstance(item.get("content"), list) else []
        for part in content:
            if not isinstance(part, dict):
                continue
            part_type = coerce_text(part.get("type")).lower()
            text = coerce_text(part.get("text")) or coerce_text(part.get("content")) or coerce_text(part.get("value"))
            if part_type in {"output_text", "text"} and text:
                parts.append(text)
    return "\n".join(part for part in parts if part).strip()


def tool_use_from_openresponses_payload(payload: dict[str, Any]) -> tuple[bool, list[str]]:
    output_items = payload.get("output") if isinstance(payload.get("output"), list) else []
    tool_names: list[str] = []
    seen: set[str] = set()
    observed = False
    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_type = coerce_text(item.get("type")).lower()
        if item_type in {"function_call", "tool_call"}:
            observed = True
            name = coerce_text(item.get("name")) or coerce_text(item.get("call_id")) or item_type
            if name and name not in seen:
                seen.add(name)
                tool_names.append(name)
        content = item.get("content") if isinstance(item.get("content"), list) else []
        for part in content:
            if not isinstance(part, dict):
                continue
            part_type = coerce_text(part.get("type")).lower()
            if part_type in {"function_call", "tool_call"}:
                observed = True
                name = coerce_text(part.get("name")) or coerce_text(part.get("call_id")) or part_type
                if name and name not in seen:
                    seen.add(name)
                    tool_names.append(name)
    return observed, tool_names


def main_gateway_http_json(
    *,
    url: str,
    token: str,
    payload: dict[str, Any],
    timeout_seconds: int,
    headers: dict[str, str] | None = None,
) -> tuple[dict[str, Any] | None, str, int, int]:
    started = time.perf_counter()
    body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    request_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    for key, value in (headers or {}).items():
        if coerce_text(key) and coerce_text(value):
            request_headers[str(key)] = str(value)
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers=request_headers,
    )
    try:
        with urllib.request.urlopen(request, timeout=max(5, int(timeout_seconds or 30))) as response:
            raw = response.read().decode("utf-8", errors="replace")
            latency_ms = int((time.perf_counter() - started) * 1000)
            parsed = json.loads(raw) if raw else {}
            return parsed if isinstance(parsed, dict) else None, "", latency_ms, int(getattr(response, "status", 200) or 200)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        latency_ms = int((time.perf_counter() - started) * 1000)
        try:
            parsed = json.loads(raw) if raw else {}
        except Exception:
            parsed = None
        return parsed if isinstance(parsed, dict) else None, raw or f"http {int(exc.code or 0)}", latency_ms, int(exc.code or 0)
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return None, coerce_text(exc), latency_ms, 0
def call_main_lane(
    workspace: pathlib.Path,
    config: dict[str, Any],
    message: str,
    request_id: str,
    trace_id: str,
    *,
    synthetic_marker: str = "",
    thinking_level: str = "",
    request_kind: str = "",
) -> tuple[bool, dict[str, Any]]:
    timeout_seconds = max(20, int(config.get("requestTimeoutSeconds") or 150))
    requested_thinking = me_anna_reasoning_tiers.cognition_lane_reasoning("main", thinking_level)
    requested_kind = coerce_text(request_kind) or coerce_text(synthetic_marker) or sdk_envelope.PROBE_FAMILIES["handshake"]
    envelope = sdk_envelope.build_hidden_probe_request(
        model_alias="me-anna-main",
        prompt_text=message,
        lane="main",
        request_id=request_id,
        trace_id=trace_id,
        synthetic_marker=coerce_text(synthetic_marker) or sdk_envelope.PROBE_FAMILIES["handshake"],
        thinking_level=requested_thinking,
        request_kind=requested_kind,
    )
    shell = sdk_session_shell.build_lane_session_shell(config, lane="main", request_id=request_id)
    response_session_key = main_openresponses_session_key(request_id)
    responses_url = coerce_text(config.get("mainGatewayResponsesUrl")) or "http://127.0.0.1:18790/v1/responses"
    gateway_token = main_gateway_token()
    started = time.perf_counter()
    payload = {
        "model": "me-anna-main",
        "input": f"[ME-ANNA hidden request {request_id}]\n{sdk_envelope.extract_user_text(envelope.get('messages'))}",
        "stream": False,
    }
    response_payload, error, latency_ms, http_status = main_gateway_http_json(
        url=responses_url,
        token=gateway_token,
        payload=payload,
        timeout_seconds=max(20, timeout_seconds + 15),
        headers={
            "x-openclaw-agent-id": "main",
            "x-openclaw-session-key": response_session_key,
            "x-openclaw-message-channel": "internal",
        },
    )
    lane_contract = me_anna_sdk_adapter.resolve_lane_contract(workspace, "main")
    response_status = coerce_text(((response_payload or {}) if isinstance(response_payload, dict) else {}).get("status"))
    tool_use_observed, tool_names = tool_use_from_openresponses_payload(response_payload or {}) if isinstance(response_payload, dict) else (False, [])
    text = extract_openresponses_text(response_payload or {}) if isinstance(response_payload, dict) else ""
    completion_source = "response_body" if text else "none"
    failure_error = ""
    if isinstance(response_payload, dict) and isinstance(response_payload.get("error"), dict):
        failure_error = coerce_text(((response_payload.get("error") or {}) if isinstance(response_payload.get("error"), dict) else {}).get("message")) or error
    if tool_use_observed:
        failure_error = f"hidden main route triggered tool use: {', '.join(tool_names) or 'unknown tool'}"
    elif not text and response_status:
        failure_error = failure_error or response_status
    elif not text:
        failure_error = failure_error or error
    success = bool(text) and not tool_use_observed and http_status == 200 and response_status == "completed"
    cleanup: dict[str, Any] = {
        "cleanupObserved": False,
        "sessionResidueObserved": True,
        "cleanupPlan": sdk_session_shell.build_cleanup_plan(
            config,
            lane="main",
            session_key=response_session_key,
        ),
    }
    if success:
        cleanup = sdk_session_shell.cleanup_session(cleanup["cleanupPlan"])
    elapsed_ms = int((time.perf_counter() - started) * 1000) + latency_ms
    return success, {
        "lane": "main",
        "gatewayMode": "custom",
        "modelAlias": "me-anna-main",
        "requestId": request_id,
        "traceId": trace_id,
        "latencyMs": elapsed_ms,
        "providerRef": "openai-codex",
        "providerKind": "gateway_call",
        "authProfileRef": coerce_text(lane_contract.get("authProfileRef")),
        "accountFingerprint": coerce_text(lane_contract.get("accountFingerprint")),
        "syntheticHidden": True,
        "sessionShell": shell,
        "requestEnvelope": envelope,
        "providerEnvelopeVersion": sdk_envelope.PROVIDER_ENVELOPE_VERSION,
        "sessionKey": response_session_key,
        "responseSessionKey": response_session_key,
        "responseId": coerce_text(((response_payload or {}) if isinstance(response_payload, dict) else {}).get("id")),
        "responseStatus": response_status,
        "responsePayload": response_payload if isinstance(response_payload, dict) else {},
        "httpStatus": http_status,
        "sessionFile": "",
        "hidden": True,
        "visible": False,
        "structured": True,
        "completionSource": completion_source,
        "status": "PASS" if success else "FAIL",
        "summary": coerce_text(text) or coerce_text(failure_error or error) or "main hidden structured call failed",
        "content": text,
        "error": "" if success else coerce_text(failure_error or error),
        "toolUseObserved": tool_use_observed,
        "toolNames": tool_names,
        "acceptedPayload": {},
        "waitPayload": {},
        "cleanupObserved": bool(cleanup.get("cleanupObserved")),
        "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
        "cleanupPlan": cleanup.get("cleanupPlan") if isinstance(cleanup.get("cleanupPlan"), dict) else {},
        "snapshot": {},
    }


def call_backvoice_lane(
    workspace: pathlib.Path,
    config: dict[str, Any],
    message: str,
    request_id: str,
    trace_id: str,
    *,
    synthetic_marker: str = "",
    thinking_level: str = "",
    request_kind: str = "",
) -> tuple[bool, dict[str, Any]]:
    timeout_seconds = max(20, int(config.get("requestTimeoutSeconds") or 150))
    requested_thinking = me_anna_reasoning_tiers.cognition_lane_reasoning("backvoice", thinking_level)
    requested_kind = coerce_text(request_kind) or coerce_text(synthetic_marker) or sdk_envelope.PROBE_FAMILIES["handshake"]
    envelope = sdk_envelope.build_hidden_probe_request(
        model_alias="me-anna-backvoice",
        prompt_text=message,
        lane="backvoice",
        request_id=request_id,
        trace_id=trace_id,
        synthetic_marker=coerce_text(synthetic_marker) or sdk_envelope.PROBE_FAMILIES["handshake"],
        thinking_level=requested_thinking,
        request_kind=requested_kind,
    )
    shell = sdk_session_shell.build_lane_session_shell(config, lane="backvoice", request_id=request_id)
    session_key = coerce_text(shell.get("sessionKey"))
    payload = {
        "requestId": request_id,
        "requestKind": requested_kind,
        "clientProfile": "fastlane-backvoice",
        "gatewaySessionKey": session_key,
        "prompt": sdk_envelope.extract_user_text(envelope.get("messages")),
        "advisoryPrompt": sdk_envelope.extract_user_text(envelope.get("messages")),
        "thinkingLevel": requested_thinking,
        "timeoutSeconds": timeout_seconds,
        "source": "me_anna_sdk_gateway",
        "structuredPayload": {"syntheticHidden": True, "providerEnvelopeVersion": sdk_envelope.PROVIDER_ENVELOPE_VERSION},
        "traceContext": {"traceId": trace_id},
    }
    reply, error, latency_ms = backvoice_gateway.call_gateway(
        workspace,
        payload,
        timeout_seconds=timeout_seconds,
    )
    lane_contract = me_anna_sdk_adapter.resolve_lane_contract(workspace, "backvoice")
    text = coerce_text((reply or {}).get("advisoryText"))
    success = isinstance(reply, dict) and bool(reply.get("available")) and bool(text)
    cleanup = sdk_session_shell.cleanup_session(
        sdk_session_shell.build_cleanup_plan(
            config,
            lane="backvoice",
            session_key=session_key,
        )
    )
    return success, {
        "lane": "backvoice",
        "gatewayMode": "custom",
        "modelAlias": "me-anna-backvoice",
        "requestId": request_id,
        "traceId": trace_id,
        "latencyMs": latency_ms,
        "providerRef": "openai-codex",
        "providerKind": "gateway_call",
        "authProfileRef": coerce_text(lane_contract.get("authProfileRef")),
        "accountFingerprint": coerce_text(lane_contract.get("accountFingerprint")),
        "syntheticHidden": True,
        "sessionShell": shell,
        "requestEnvelope": envelope,
        "providerEnvelopeVersion": sdk_envelope.PROVIDER_ENVELOPE_VERSION,
        "sessionKey": session_key,
        "status": "PASS" if success else "FAIL",
        "summary": text or coerce_text((reply or {}).get("reason")) or error or "backvoice handshake failed",
        "content": text,
        "error": error,
        "cleanupObserved": bool(cleanup.get("cleanupObserved")),
        "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
        "cleanupPlan": cleanup.get("cleanupPlan") if isinstance(cleanup.get("cleanupPlan"), dict) else {},
    }


class SdkGatewayServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], handler_class: type[BaseHTTPRequestHandler], *, workspace: pathlib.Path):
        super().__init__(server_address, handler_class)
        self.workspace = workspace
        self.config = load_gateway_config(workspace)


class SdkGatewayHandler(BaseHTTPRequestHandler):
    server_version = "MeAnnaSdkGateway/0.1"

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._json(
                200,
                {
                    "status": "PASS",
                    "gatewayMode": "custom",
                    "gatewayBaseUrl": coerce_text(self.server.config.get("baseUrl")),
                },
            )
            return
        if parsed.path == "/v1/models":
            aliases = self.server.config.get("aliases") if isinstance(self.server.config.get("aliases"), dict) else {}
            self._json(
                200,
                {
                    "object": "list",
                    "data": [
                        {
                            "id": alias,
                            "object": "model",
                            "owned_by": "me-anna-sdk-gateway",
                        }
                        for alias in aliases.keys()
                    ],
                },
            )
            return
        self._json(404, {"error": {"message": "not found", "type": "invalid_request_error"}})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/v1/chat/completions":
            self._json(404, {"error": {"message": "not found", "type": "invalid_request_error"}})
            return
        try:
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0") or "0"))
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            self._json(400, {"error": {"message": "invalid JSON body", "type": "invalid_request_error"}})
            return
        aliases = self.server.config.get("aliases") if isinstance(self.server.config.get("aliases"), dict) else {}
        normalized = sdk_envelope.normalize_chat_completion_request(
            body if isinstance(body, dict) else {},
            aliases,
            headers=dict(self.headers.items()),
        )
        if not bool(normalized.get("ok")):
            self._json(int(normalized.get("status") or 400), normalized.get("error") if isinstance(normalized.get("error"), dict) else sdk_envelope.error_payload("invalid request"))
            return
        request = normalized.get("request") if isinstance(normalized.get("request"), dict) else {}
        lane = coerce_text(request.get("lane"))
        request_id = coerce_text(request.get("requestId"))
        trace_id = coerce_text(request.get("traceId"))
        message = coerce_text(request.get("promptText"))
        metadata = request.get("metadata") if isinstance(request.get("metadata"), dict) else {}
        synthetic_marker = coerce_text(metadata.get("synthetic_marker"))
        thinking_level = coerce_text(request.get("thinkingLevel")).lower()
        request_kind = coerce_text(request.get("requestKind"))
        if lane == "main":
            ok, result = call_main_lane(
                self.server.workspace,
                self.server.config,
                message,
                request_id,
                trace_id,
                synthetic_marker=synthetic_marker,
                thinking_level=thinking_level,
                request_kind=request_kind,
            )
        else:
            ok, result = call_backvoice_lane(
                self.server.workspace,
                self.server.config,
                message,
                request_id,
                trace_id,
                synthetic_marker=synthetic_marker,
                thinking_level=thinking_level,
                request_kind=request_kind,
            )
        if not ok:
            self._json(502, sdk_envelope.build_chat_completion_error(request=request, result=result))
            return
        self._json(200, sdk_envelope.build_chat_completion_response(request=request, result=result))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ME-ANNA SDK custom gateway wrapper")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--host", default="")
    parser.add_argument("--port", type=int, default=0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    config = load_gateway_config(workspace)
    host = coerce_text(args.host) or coerce_text(config.get("host")) or "127.0.0.1"
    port = int(args.port or config.get("port") or 18890)
    server = SdkGatewayServer((host, port), SdkGatewayHandler, workspace=workspace)
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
