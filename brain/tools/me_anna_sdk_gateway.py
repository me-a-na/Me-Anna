#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

import backvoice_gateway
import me_anna_sdk_provider_envelope as sdk_envelope
import me_anna_sdk_session_shell as sdk_session_shell
import me_anna_sdk_adapter


CONFIG_REL = pathlib.Path("brain") / "config" / "me_anna_sdk_gateway.json"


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
    ok, code, stdout, stderr, latency_ms = backvoice_gateway.run_openclaw_gateway_command(
        workspace,
        client_profile=client_profile,
        args=[
            "gateway",
            "call",
            "sessions.get",
            "--url",
            gateway_url,
            "--token",
            gateway_token,
            "--json",
            "--params",
            json.dumps({"key": session_key}, ensure_ascii=True),
        ],
        timeout_seconds=timeout_seconds,
    )
    parsed = backvoice_gateway.parse_json_output(stdout)
    if not ok or not isinstance(parsed, dict):
        return None, coerce_text(stderr or stdout or f"sessions.get failed (code={code})"), latency_ms
    return parsed, "", latency_ms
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
    requested_thinking = coerce_text(thinking_level).lower() or "low"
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
    requested_session_id = str(uuid.uuid4())
    cli_path = pathlib.Path.home() / "AppData" / "Roaming" / "npm" / "openclaw.cmd"
    if not cli_path.exists():
        lane_contract = me_anna_sdk_adapter.resolve_lane_contract(workspace, "main")
        return False, {
            "lane": "main",
            "gatewayMode": "custom",
            "modelAlias": "me-anna-main",
            "requestId": request_id,
            "traceId": trace_id,
            "latencyMs": 0,
            "providerRef": "openai-codex",
            "providerKind": "openai_compat",
            "authProfileRef": coerce_text(lane_contract.get("authProfileRef")),
            "accountFingerprint": coerce_text(lane_contract.get("accountFingerprint")),
            "syntheticHidden": True,
            "sessionShell": shell,
            "requestEnvelope": envelope,
            "providerEnvelopeVersion": sdk_envelope.PROVIDER_ENVELOPE_VERSION,
            "sessionKey": "",
            "status": "FAIL",
            "summary": "openclaw.cmd is missing",
            "content": "",
            "error": "openclaw.cmd is missing",
            "cleanupObserved": True,
            "sessionResidueObserved": False,
        }
    state_root = sdk_session_shell.lane_state_root(config, "main")
    before_index = sdk_session_shell.load_session_index(state_root, "main")
    started = time.perf_counter()
    synthetic_message = sdk_envelope.extract_user_text(envelope.get("messages"))
    proc = subprocess.run(
        [
            str(cli_path),
            "--profile",
            "fastlane",
            "agent",
            "--agent",
            "main",
            "--session-id",
            requested_session_id,
            "--message",
            synthetic_message,
            "--thinking",
            requested_thinking,
        ],
        cwd=str(workspace),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_seconds + 30,
        check=False,
    )
    raw = coerce_text(proc.stdout or proc.stderr)
    text = raw
    actual_session_id = requested_session_id
    actual_session_key = ""
    after_index = sdk_session_shell.load_session_index(state_root, "main")
    for key, item in after_index.items():
        entry = item if isinstance(item, dict) else {}
        if coerce_text(entry.get("sessionId")) == requested_session_id:
            actual_session_key = coerce_text(key)
            actual_session_id = requested_session_id
            break
    if not actual_session_key:
        changed_keys: list[str] = []
        for key, item in after_index.items():
            entry = item if isinstance(item, dict) else {}
            before_entry = before_index.get(key) if isinstance(before_index.get(key), dict) else {}
            if not before_entry or coerce_text(before_entry.get("updatedAt")) != coerce_text(entry.get("updatedAt")):
                changed_keys.append(coerce_text(key))
        if changed_keys:
            actual_session_key = changed_keys[0]
            actual_session_id = coerce_text(((after_index.get(actual_session_key) or {}) if isinstance(after_index.get(actual_session_key), dict) else {}).get("sessionId")) or actual_session_id
    cleanup = sdk_session_shell.cleanup_session(
        sdk_session_shell.build_cleanup_plan(
            config,
            lane="main",
            session_key=actual_session_key,
            session_id=actual_session_id,
        )
    )
    lane_contract = me_anna_sdk_adapter.resolve_lane_contract(workspace, "main")
    success = proc.returncode == 0 and bool(text)
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return success, {
        "lane": "main",
        "gatewayMode": "custom",
        "modelAlias": "me-anna-main",
        "requestId": request_id,
        "traceId": trace_id,
        "latencyMs": elapsed_ms,
        "providerRef": "openai-codex",
        "providerKind": "openai_compat",
        "authProfileRef": coerce_text(lane_contract.get("authProfileRef")),
        "accountFingerprint": coerce_text(lane_contract.get("accountFingerprint")),
        "syntheticHidden": True,
        "sessionShell": shell,
        "requestEnvelope": envelope,
        "providerEnvelopeVersion": sdk_envelope.PROVIDER_ENVELOPE_VERSION,
        "sessionKey": actual_session_key,
        "status": "PASS" if success else "FAIL",
        "summary": coerce_text(text) or "main handshake failed",
        "content": text,
        "error": "" if success else raw,
        "cleanupObserved": bool(cleanup.get("cleanupObserved")),
        "sessionResidueObserved": bool(cleanup.get("sessionResidueObserved")),
        "cleanupPlan": cleanup.get("cleanupPlan") if isinstance(cleanup.get("cleanupPlan"), dict) else {},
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
    requested_thinking = coerce_text(thinking_level).lower() or "low"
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
