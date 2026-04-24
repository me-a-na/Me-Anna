#!/usr/bin/env python3
"""Native OpenClaw backvoice gateway helpers."""

from __future__ import annotations

import json
import os
import pathlib
import platform
import shutil
import subprocess
import tempfile
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import me_anna_reasoning_tiers
from websockets.sync.client import connect as websocket_connect


WORKSPACE_DEFAULT = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
POLICY_REL = pathlib.Path("brain") / "config" / "me_anna_backvoice_worker_policy.json"
STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-gateway-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-gateway-events.jsonl"
TOKEN_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-gateway-token.txt"
STATE_KIND = "me_anna_backvoice_gateway_state_v1"
GATEWAY_PROTOCOL_VERSION = 3
FULL_OPERATOR_SCOPES = [
    "operator.admin",
    "operator.approvals",
    "operator.pairing",
    "operator.read",
    "operator.talk.secrets",
    "operator.write",
]
DEFAULT_GATEWAY_CLIENT_ID = "cli"
DEFAULT_GATEWAY_CLIENT_MODE = "cli"
DEFAULT_GATEWAY_PLATFORM = "win32"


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


def advisory_failure_cause(text: Any) -> str:
    normalized = " ".join(coerce_text(text).split())
    lowered = normalized.lower()
    if not lowered:
        return ""
    if lowered.startswith("⚠️ agent failed before reply:") or lowered.startswith("agent failed before reply:"):
        if "oauth token refresh failed" in lowered or "re-authenticate" in lowered:
            return "auth_expired"
        if "rate limit" in lowered or "too many requests" in lowered:
            return "rate_limited"
        if "timeout" in lowered:
            return "provider_timeout"
        return "agent_failed_before_reply"
    if "oauth token refresh failed" in lowered or "re-authenticate" in lowered:
        return "auth_expired"
    if "rate limit" in lowered or "too many requests" in lowered:
        return "rate_limited"
    if "failed before reply" in lowered:
        return "agent_failed_before_reply"
    return ""


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def parse_json_output(raw: str) -> dict[str, Any] | None:
    text = coerce_text(raw)
    if not text:
        return None
    candidates = [text, *reversed([line.strip() for line in text.splitlines() if line.strip()])]
    for candidate in candidates:
        if not candidate.startswith("{"):
            continue
        try:
            parsed = json.loads(candidate)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    decoder = json.JSONDecoder()
    for idx, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            parsed, _end = decoder.raw_decode(text[idx:])
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def default_gateway_policy() -> dict[str, Any]:
    return {
        "enabled": True,
        "host": "127.0.0.1",
        "port": 18789,
        "bind": "loopback",
        "taskName": "OpenClaw Backvoice Gateway (fastlane)",
        "heartbeatIntervalSeconds": 10,
        "clientProfile": "fastlane-backvoice",
        "sessionKey": "agent:backvoice:main",
        "auth": {
            "mode": "token",
            "token": "fastlane-backvoice-token-18789",
        },
    }


def load_worker_policy(workspace: pathlib.Path) -> dict[str, Any]:
    raw = read_json(workspace / POLICY_REL, {})
    return raw if isinstance(raw, dict) else {}


def load_gateway_policy(workspace: pathlib.Path) -> dict[str, Any]:
    worker_policy = load_worker_policy(workspace)
    gateway_raw = worker_policy.get("gateway") if isinstance(worker_policy.get("gateway"), dict) else {}
    merged = dict(default_gateway_policy())
    merged.update(gateway_raw)
    auth = dict(default_gateway_policy()["auth"])
    auth.update(gateway_raw.get("auth") if isinstance(gateway_raw.get("auth"), dict) else {})
    merged["auth"] = auth
    return merged


def token_path(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / TOKEN_REL


def gateway_token(workspace: pathlib.Path) -> str:
    policy = load_gateway_policy(workspace)
    token = coerce_text(((policy.get("auth") or {}) if isinstance(policy.get("auth"), dict) else {}).get("token"))
    target = token_path(workspace)
    target.parent.mkdir(parents=True, exist_ok=True)
    if token:
        current = target.read_text(encoding="utf-8").strip() if target.exists() else ""
        if current != token:
            target.write_text(token + "\n", encoding="utf-8")
    elif target.exists():
        token = target.read_text(encoding="utf-8").strip()
    return token


def token_hash(token: str) -> str:
    import hashlib

    return hashlib.sha256(token.encode("utf-8", errors="replace")).hexdigest() if token else ""


def client_runtime_root_for_profile(client_profile: str) -> pathlib.Path | None:
    normalized = coerce_text(client_profile).lower()
    if normalized == "fastlane-backvoice":
        return pathlib.Path.home() / ".openclaw-fastlane-backvoice"
    if normalized == "fastlane":
        return pathlib.Path.home() / ".openclaw-fastlane"
    return None


def build_client_env(client_profile: str, env: dict[str, str] | None = None) -> dict[str, str]:
    merged = dict(os.environ)
    if isinstance(env, dict):
        merged.update({str(key): str(value) for key, value in env.items()})
    runtime_root = client_runtime_root_for_profile(client_profile)
    if runtime_root is None:
        return merged
    home_root = pathlib.Path.home()
    merged["OPENCLAW_HOME"] = str(home_root)
    merged["HOME"] = str(home_root)
    if os.name == "nt":
        merged["USERPROFILE"] = str(home_root)
        home_drive, home_path = os.path.splitdrive(str(home_root))
        if home_drive:
            merged["HOMEDRIVE"] = home_drive
        if home_path:
            merged["HOMEPATH"] = home_path
    merged["OPENCLAW_STATE_DIR"] = str(runtime_root)
    merged["OPENCLAW_CONFIG_PATH"] = str(runtime_root / "openclaw.json")
    merged["OPENCLAW_PROFILE"] = coerce_text(client_profile)
    return merged


def gateway_task_name(workspace: pathlib.Path) -> str:
    return coerce_text(load_gateway_policy(workspace).get("taskName")) or "OpenClaw Backvoice Gateway (fastlane)"


def resolve_openclaw_invocation() -> list[str]:
    appdata = coerce_text(os.environ.get("APPDATA"))
    node_exec = shutil.which("node.exe") or shutil.which("node")
    preferred: list[pathlib.Path] = []
    if appdata:
        preferred.append(pathlib.Path(appdata) / "npm" / "node_modules" / "openclaw" / "openclaw.mjs")
    preferred.append(pathlib.Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "openclaw" / "openclaw.mjs")
    if node_exec:
        for candidate in preferred:
            if candidate.exists():
                return [node_exec, str(candidate)]
    fallback_candidates = []
    if appdata:
        fallback_candidates.append(str(pathlib.Path(appdata) / "npm" / "openclaw.cmd"))
    fallback_candidates.extend(
        [
            str(pathlib.Path.home() / "AppData" / "Roaming" / "npm" / "openclaw.cmd"),
            shutil.which("openclaw.cmd"),
            shutil.which("openclaw"),
        ]
    )
    for candidate in fallback_candidates:
        path = coerce_text(candidate)
        if path and pathlib.Path(path).exists():
            return [path]
    return ["openclaw.cmd"]


def windows_no_window_kwargs() -> dict[str, Any]:
    if os.name != "nt":
        return {}
    out: dict[str, Any] = {}
    create_no_window = int(getattr(subprocess, "CREATE_NO_WINDOW", 0) or 0)
    if create_no_window:
        out["creationflags"] = create_no_window
    startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
    startf_use_showwindow = int(getattr(subprocess, "STARTF_USESHOWWINDOW", 0) or 0)
    if startupinfo_cls and startf_use_showwindow:
        startupinfo = startupinfo_cls()
        startupinfo.dwFlags |= startf_use_showwindow
        startupinfo.wShowWindow = 0
        out["startupinfo"] = startupinfo
    return out


def gateway_ws_url(workspace: pathlib.Path) -> str:
    policy = load_gateway_policy(workspace)
    host = coerce_text(policy.get("host")) or "127.0.0.1"
    port = max(1, coerce_int(policy.get("port"), 18789))
    return f"ws://{host}:{port}"


def gateway_ws_error_text(frame: dict[str, Any]) -> str:
    error = frame.get("error") if isinstance(frame.get("error"), dict) else {}
    message = coerce_text(error.get("message"))
    details = error.get("details") if isinstance(error.get("details"), dict) else {}
    reason = coerce_text(details.get("reason")) or coerce_text(details.get("code"))
    parts = [part for part in [message, reason] if part]
    return " / ".join(parts).strip() or normalize_preview(json.dumps(frame, ensure_ascii=True), 320)


def operator_device_identity(runtime_root: pathlib.Path) -> dict[str, Any]:
    path = runtime_root / "identity" / "device.json"
    payload = read_json(path, {})
    item = payload if isinstance(payload, dict) else {}
    return {
        "deviceId": coerce_text(item.get("deviceId")),
        "publicKeyPem": coerce_text(item.get("publicKeyPem")),
        "privateKeyPem": coerce_text(item.get("privateKeyPem")),
    }


def paired_operator_device(runtime_root: pathlib.Path, device_id: str) -> dict[str, Any]:
    path = runtime_root / "devices" / "paired.json"
    payload = read_json(path, {})
    item = payload.get(device_id) if isinstance(payload, dict) and isinstance(payload.get(device_id), dict) else {}
    return {
        "clientId": coerce_text(item.get("clientId")) or DEFAULT_GATEWAY_CLIENT_ID,
        "clientMode": coerce_text(item.get("clientMode")) or DEFAULT_GATEWAY_CLIENT_MODE,
        "platform": coerce_text(item.get("platform")) or DEFAULT_GATEWAY_PLATFORM,
        "deviceFamily": coerce_text(item.get("deviceFamily")),
        "approvedScopes": [coerce_text(value) for value in (item.get("approvedScopes") if isinstance(item.get("approvedScopes"), list) else []) if coerce_text(value)],
        "scopes": [coerce_text(value) for value in (item.get("scopes") if isinstance(item.get("scopes"), list) else []) if coerce_text(value)],
    }


def current_gateway_client_scopes(runtime_root: pathlib.Path, device_id: str) -> list[str]:
    paired = paired_operator_device(runtime_root, device_id)
    preferred = paired.get("approvedScopes") if isinstance(paired.get("approvedScopes"), list) else []
    if preferred:
        return [coerce_text(value) for value in preferred if coerce_text(value)]
    fallback = paired.get("scopes") if isinstance(paired.get("scopes"), list) else []
    if fallback:
        return [coerce_text(value) for value in fallback if coerce_text(value)]
    return list(FULL_OPERATOR_SCOPES)


def sign_gateway_device_payload_with_node(
    *,
    private_key_pem: str,
    public_key_pem: str,
    payload: str,
) -> tuple[str, str]:
    node_exe = shutil.which("node.exe") or shutil.which("node")
    if not node_exe:
        raise RuntimeError("node executable not found for gateway device signing")
    script = """
const fs = require('fs');
const crypto = require('crypto');
const args = process.argv.slice(-3);
const pem = fs.readFileSync(args[0], 'utf8');
const payload = fs.readFileSync(args[1], 'utf8');
const pubPem = fs.readFileSync(args[2], 'utf8');
function b64url(buf){ return buf.toString('base64').replaceAll('+','-').replaceAll('/','_').replace(/=+$/,''); }
const sig = crypto.sign(null, Buffer.from(payload,'utf8'), crypto.createPrivateKey({ key: pem, format: 'pem', type: 'pkcs8' }));
const pubDer = crypto.createPublicKey(pubPem).export({ type: 'spki', format: 'der' });
const raw = Buffer.from(pubDer).subarray(12);
process.stdout.write(JSON.stringify({ signature: b64url(sig), publicKey: b64url(raw) }));
""".strip()
    with tempfile.TemporaryDirectory(prefix="me-anna-gateway-sign-") as temp_root_raw:
        temp_root = pathlib.Path(temp_root_raw)
        priv_path = temp_root / "device-key.pem"
        pub_path = temp_root / "device-pub.pem"
        payload_path = temp_root / "payload.txt"
        priv_path.write_text(private_key_pem, encoding="utf-8")
        pub_path.write_text(public_key_pem, encoding="utf-8")
        payload_path.write_text(payload, encoding="utf-8")
        proc = subprocess.run(
            [node_exe, "-e", script, "--", str(priv_path), str(payload_path), str(pub_path)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
            **windows_no_window_kwargs(),
        )
        if proc.returncode != 0:
            raise RuntimeError(normalize_preview(proc.stderr or proc.stdout or f"node signer exited with code {proc.returncode}", 320))
        parsed = parse_json_output(proc.stdout)
        if not isinstance(parsed, dict):
            raise RuntimeError("node signer did not return a JSON object")
        signature = coerce_text(parsed.get("signature"))
        public_key = coerce_text(parsed.get("publicKey"))
        if not signature or not public_key:
            raise RuntimeError("node signer omitted device signature or public key")
        return signature, public_key


def gateway_ws_connect_params_common(client_profile: str, token: str, nonce: str) -> dict[str, Any]:
    runtime_root = client_runtime_root_for_profile(client_profile)
    identity = operator_device_identity(runtime_root) if runtime_root is not None else {}
    device_id = coerce_text(identity.get("deviceId"))
    paired = paired_operator_device(runtime_root, device_id) if runtime_root is not None and device_id else {}
    scopes = current_gateway_client_scopes(runtime_root, device_id) if runtime_root is not None and device_id else list(FULL_OPERATOR_SCOPES)
    client_id = coerce_text(paired.get("clientId")) or DEFAULT_GATEWAY_CLIENT_ID
    client_mode = coerce_text(paired.get("clientMode")) or DEFAULT_GATEWAY_CLIENT_MODE
    platform_name = coerce_text(paired.get("platform")) or DEFAULT_GATEWAY_PLATFORM
    device_family = coerce_text(paired.get("deviceFamily"))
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
                device_family,
            ]
        )
        signature, public_key = sign_gateway_device_payload_with_node(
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
    client_payload: dict[str, Any] = {
        "id": client_id,
        "version": "2026.3.23-2",
        "platform": platform_name,
        "mode": client_mode,
    }
    if device_family:
        client_payload["deviceFamily"] = device_family
    params = {
        "minProtocol": GATEWAY_PROTOCOL_VERSION,
        "maxProtocol": GATEWAY_PROTOCOL_VERSION,
        "client": client_payload,
        "role": "operator",
        "scopes": scopes,
        "caps": [],
        "commands": [],
        "permissions": {},
        "auth": {"token": token},
        "locale": "en-US",
        "userAgent": "openclaw-cli/2026.3.23-2",
    }
    if isinstance(device_payload, dict):
        params["device"] = device_payload
    return params


def gateway_ws_connect_params(workspace: pathlib.Path, token: str, nonce: str) -> dict[str, Any]:
    return gateway_ws_connect_params_common(
        coerce_text(load_gateway_policy(workspace).get("clientProfile")) or "fastlane-backvoice",
        token,
        nonce,
    )


def gateway_ws_connect_params_for_profile(client_profile: str, token: str, nonce: str) -> dict[str, Any]:
    return gateway_ws_connect_params_common(client_profile, token, nonce)


def gateway_ws_call_json_with_profile(
    workspace: pathlib.Path,
    *,
    client_profile: str,
    ws_url: str,
    token: str,
    method: str,
    params: dict[str, Any],
    timeout_seconds: int,
) -> tuple[dict[str, Any] | None, str, int]:
    started = time.perf_counter()
    try:
        with websocket_connect(
            ws_url,
            open_timeout=max(5, min(20, int(timeout_seconds or 30))),
            close_timeout=5,
            ping_interval=20,
            ping_timeout=20,
            proxy=None,
        ) as ws:
            challenge = parse_json_output(coerce_text(ws.recv(timeout=max(5, min(20, int(timeout_seconds or 30))))))
            if isinstance(challenge, dict) and coerce_text(challenge.get("type")) == "event" and coerce_text(challenge.get("event")) == "connect.challenge":
                pass
            connect_id = uuid.uuid4().hex
            ws.send(
                json.dumps(
                    {
                        "type": "req",
                        "id": connect_id,
                        "method": "connect",
                        "params": gateway_ws_connect_params_for_profile(
                            client_profile,
                            token,
                            coerce_text(((challenge.get("payload") or {}) if isinstance(challenge.get("payload"), dict) else {}).get("nonce")),
                        ),
                    },
                    ensure_ascii=True,
                )
            )
            connect_deadline = time.time() + max(5, min(20, int(timeout_seconds or 30)))
            while time.time() < connect_deadline:
                frame = parse_json_output(coerce_text(ws.recv(timeout=max(1, connect_deadline - time.time()))))
                if not isinstance(frame, dict):
                    continue
                if coerce_text(frame.get("type")) != "res" or coerce_text(frame.get("id")) != connect_id:
                    continue
                if not bool(frame.get("ok")):
                    latency_ms = int((time.perf_counter() - started) * 1000)
                    return None, gateway_ws_error_text(frame), latency_ms
                break
            else:
                latency_ms = int((time.perf_counter() - started) * 1000)
                return None, "gateway ws connect timed out", latency_ms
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
                frame = parse_json_output(coerce_text(ws.recv(timeout=max(1, response_deadline - time.time()))))
                if not isinstance(frame, dict):
                    continue
                if coerce_text(frame.get("type")) != "res" or coerce_text(frame.get("id")) != req_id:
                    continue
                latency_ms = int((time.perf_counter() - started) * 1000)
                if not bool(frame.get("ok")):
                    return None, gateway_ws_error_text(frame), latency_ms
                payload = frame.get("payload") if isinstance(frame.get("payload"), dict) else {}
                return payload, "", latency_ms
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return None, normalize_preview(str(exc), 320), latency_ms
    latency_ms = int((time.perf_counter() - started) * 1000)
    return None, f"gateway {method} timed out", latency_ms


def gateway_ws_call_json(
    workspace: pathlib.Path,
    *,
    method: str,
    params: dict[str, Any],
    timeout_seconds: int,
) -> tuple[dict[str, Any] | None, str, int]:
    return gateway_ws_call_json_with_profile(
        workspace,
        client_profile=coerce_text(load_gateway_policy(workspace).get("clientProfile")) or "fastlane-backvoice",
        ws_url=gateway_ws_url(workspace),
        token=gateway_token(workspace),
        method=method,
        params=params,
        timeout_seconds=timeout_seconds,
    )


def terminate_process_tree(pid: int) -> None:
    target_pid = max(0, int(pid or 0))
    if target_pid <= 0:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(target_pid), "/T", "/F"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
                **windows_no_window_kwargs(),
            )
        except Exception:
            return
        return
    try:
        os.kill(target_pid, 9)
    except Exception:
        return


def run_openclaw_gateway_command(
    workspace: pathlib.Path,
    *,
    client_profile: str,
    args: list[str],
    timeout_seconds: int,
    env: dict[str, str] | None = None,
) -> tuple[bool, int, str, str, int]:
    command = [*resolve_openclaw_invocation(), "--profile", client_profile, *args]
    command_env = build_client_env(client_profile, env)
    started = time.perf_counter()
    try:
        proc = subprocess.Popen(
            command,
            cwd=str(workspace),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=command_env,
            **windows_no_window_kwargs(),
        )
        stdout, stderr = proc.communicate(timeout=max(5, int(timeout_seconds or 30)))
        latency_ms = int((time.perf_counter() - started) * 1000)
        return proc.returncode == 0, int(proc.returncode or 0), stdout, stderr, latency_ms
    except subprocess.TimeoutExpired:
        latency_ms = int((time.perf_counter() - started) * 1000)
        try:
            terminate_process_tree(int(proc.pid or 0))
        except Exception:
            pass
        return False, -1, "", f"timeout after {max(5, int(timeout_seconds or 30))}s", latency_ms
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return False, -2, "", str(exc), latency_ms


def list_gateway_processes(workspace: pathlib.Path) -> list[dict[str, Any]]:
    script = f"""
    $rows = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {{
      ($_.Name -eq 'node.exe' -and [string]$_.CommandLine -like '*index.js gateway --port 18789*') -or
      ($_.Name -eq 'cmd.exe' -and [string]$_.CommandLine -like '*fastlane-backvoice\\\\gateway.cmd*')
    }} | Select-Object ProcessId,ParentProcessId,Name,CommandLine
    $rows | ConvertTo-Json -Depth 4 -Compress
    """
    # Gateway status does not return the Windows process list we need here.
    # Read the process table directly instead of spawning an extra status probe.
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
            **windows_no_window_kwargs(),
        )
        parsed = json.loads(proc.stdout.strip()) if proc.stdout.strip() else []
    except Exception:
        parsed = []
    items = [parsed] if isinstance(parsed, dict) else parsed if isinstance(parsed, list) else []
    out: list[dict[str, Any]] = []
    seen: set[int] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        pid = coerce_int(item.get("ProcessId"), 0)
        if pid <= 0 or pid in seen:
            continue
        seen.add(pid)
        out.append(
            {
                "pid": pid,
                "parentPid": coerce_int(item.get("ParentProcessId"), 0),
                "name": coerce_text(item.get("Name")),
                "commandLine": normalize_preview(item.get("CommandLine"), 400),
            }
        )
    out.sort(key=lambda item: (item.get("name") or "", int(item.get("pid") or 0)))
    return out


def default_state(workspace: pathlib.Path) -> dict[str, Any]:
    policy = load_gateway_policy(workspace)
    worker_policy = load_worker_policy(workspace)
    transport = worker_policy.get("transport") if isinstance(worker_policy.get("transport"), dict) else {}
    token = gateway_token(workspace)
    return {
        "kind": STATE_KIND,
        "available": True,
        "ready": False,
        "running": False,
        "host": coerce_text(policy.get("host")) or "127.0.0.1",
        "port": max(1, coerce_int(policy.get("port"), 18789)),
        "pid": 0,
        "workerPid": 0,
        "workerRunning": False,
        "workerReady": False,
        "workerHealthClass": "worker_down",
        "startedAt": "",
        "heartbeatAt": "",
        "tokenHash": token_hash(token),
        "tokenPath": str(TOKEN_REL).replace("\\", "/"),
        "lastError": "",
        "summary": "Backvoice gateway is not ready.",
        "providerRef": coerce_text(transport.get("providerRef")) or "openai-codex",
        "providerLabel": coerce_text(transport.get("providerLabel")) or "codex",
        "authProfileRef": coerce_text(transport.get("authProfileRef")) or "fastlane-backvoice",
        "mainProfileRef": coerce_text(transport.get("mainProfile")) or "fastlane",
        "backvoiceProfileRef": coerce_text(transport.get("backvoiceProfile")) or "fastlane-backvoice",
        "runtimeRoot": coerce_text(transport.get("runtimeRoot")),
        "agentId": coerce_text(transport.get("backvoiceAgent")) or "backvoice",
        "model": "openai-codex/gpt-5.4",
        "lastRequestId": "",
        "lastRequestKind": "",
        "lastSuccessAt": "",
        "lastFailureAt": "",
        "lastSuccessfulConsultSummary": "",
        "statePath": str(STATE_REL).replace("\\", "/"),
        "eventsPath": str(EVENTS_REL).replace("\\", "/"),
        "lastUpdatedAt": now_iso(),
    }


def write_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    merged = default_state(workspace)
    merged.update(payload if isinstance(payload, dict) else {})
    merged["lastUpdatedAt"] = now_iso()
    write_json(workspace / STATE_REL, merged)
    return merged


def append_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "backvoice_gateway_event",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        **((payload or {}) if isinstance(payload, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def build_runtime_state(workspace: pathlib.Path) -> dict[str, Any]:
    base = default_state(workspace)
    policy = load_gateway_policy(workspace)
    client_profile = coerce_text(policy.get("clientProfile")) or "fastlane-backvoice"
    ok, _code, stdout, stderr, latency_ms = run_openclaw_gateway_command(
        workspace,
        client_profile=client_profile,
        args=[
            "gateway",
            "health",
            "--url",
            gateway_ws_url(workspace),
            "--token",
            gateway_token(workspace),
            "--json",
        ],
        timeout_seconds=15,
    )
    health = parse_json_output(stdout)
    processes = list_gateway_processes(workspace)
    node_row = next((item for item in processes if coerce_text(item.get("name")).lower() == "node.exe"), {})
    running = bool(node_row)
    ready = bool(ok and isinstance(health, dict) and health.get("ok") is True)
    pid = coerce_int(node_row.get("pid"), 0)
    summary = "Backvoice gateway is ready." if ready else normalize_preview(stderr or stdout or "Backvoice gateway is not ready.", 220)
    state = write_state(
        workspace,
        {
            "available": True,
            "ready": ready,
            "running": running,
            "pid": pid,
            "workerPid": pid,
            "workerRunning": running,
            "workerReady": ready,
            "workerHealthClass": "ready" if ready else "worker_down",
            "heartbeatAt": now_iso(),
            "lastError": "" if ready else normalize_preview(stderr or stdout, 220),
            "summary": summary,
        },
    )
    state["healthLatencyMs"] = latency_ms
    state["processes"] = processes
    return state


def first_meaningful_line(text: str) -> str:
    for line in str(text or "").splitlines():
        item = line.strip()
        if item:
            return item
    return ""


def extract_message_text(message: dict[str, Any]) -> str:
    content = message.get("content") if isinstance(message.get("content"), list) else []
    for item in content:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("type")) != "text":
            continue
        text = coerce_text(item.get("text"))
        if text:
            return text
    return ""


def extract_visible_tools_from_session_payload(payload: dict[str, Any]) -> list[str]:
    report = payload.get("systemPromptReport") if isinstance(payload.get("systemPromptReport"), dict) else {}
    tools = report.get("tools") if isinstance(report.get("tools"), dict) else {}
    entries = tools.get("entries") if isinstance(tools.get("entries"), list) else []
    out: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = coerce_text(entry.get("name")).lower()
        if name.startswith("functions."):
            name = name.split(".", 1)[1]
        if name and name not in seen:
            seen.add(name)
            out.append(name)
    return out


def session_snapshot(
    workspace: pathlib.Path,
    *,
    client_profile: str,
    session_key: str,
    timeout_seconds: int,
) -> tuple[dict[str, Any] | None, str, int]:
    parsed, error, latency_ms = gateway_ws_call_json(
        workspace,
        method="sessions.get",
        params={"key": session_key},
        timeout_seconds=max(10, int(timeout_seconds or 20)),
    )
    if not isinstance(parsed, dict):
        return None, normalize_preview(error or "sessions.get failed", 320), latency_ms
    return parsed, "", latency_ms


def call_gateway(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    timeout_seconds: int,
) -> tuple[dict[str, Any] | None, str, int]:
    trace_context = payload.get("traceContext") if isinstance(payload.get("traceContext"), dict) else {}
    policy = load_gateway_policy(workspace)
    client_profile = coerce_text(payload.get("clientProfile")) or coerce_text(policy.get("clientProfile"))
    if not client_profile:
        return None, "backvoice gateway client profile missing", 0
    request_id = coerce_text(payload.get("requestId"))
    request_kind = coerce_text(payload.get("requestKind")) or "backvoice_consult"
    advisory_prompt = coerce_text(payload.get("advisoryPrompt")) or coerce_text(payload.get("prompt"))
    session_key = coerce_text(payload.get("gatewaySessionKey")) or coerce_text(policy.get("sessionKey")) or "agent:backvoice:main"
    thinking = me_anna_reasoning_tiers.transport_passthrough_reasoning(payload.get("thinkingLevel"))
    timeout_ms = max(5000, int(timeout_seconds or 30) * 1000)
    params = {
        "sessionKey": session_key,
        "message": advisory_prompt,
        "timeoutMs": timeout_ms,
        "idempotencyKey": request_id or f"bgw_{int(time.time() * 1000)}",
    }
    if thinking:
        params["thinking"] = thinking
    parsed, error, latency_ms = gateway_ws_call_json(
        workspace,
        method="chat.send",
        params=params,
        timeout_seconds=max(20, int(timeout_seconds or 30) + 15),
    )
    if not isinstance(parsed, dict):
        return None, normalize_preview(error or "gateway chat.send failed", 320), latency_ms
    run_id = coerce_text(parsed.get("runId"))
    started = time.time()
    snapshot: dict[str, Any] | None = None
    snapshot_latency_ms = 0
    advisory_text = ""
    structured_payload: dict[str, Any] = {}
    visible_tools: list[str] = []
    snapshot_error = ""
    while time.time() - started < max(10, int(timeout_seconds or 30)):
        current, current_error, current_latency_ms = session_snapshot(
            workspace,
            client_profile=client_profile,
            session_key=session_key,
            timeout_seconds=10,
        )
        snapshot_latency_ms += current_latency_ms
        if isinstance(current, dict):
            snapshot = current
            messages = current.get("messages") if isinstance(current.get("messages"), list) else []
            for message in reversed(messages):
                if not isinstance(message, dict):
                    continue
                if coerce_text(message.get("role")) != "assistant":
                    continue
                text = extract_message_text(message)
                if text:
                    advisory_text = text
                    break
            if advisory_text:
                visible_tools = extract_visible_tools_from_session_payload(current)
                if request_kind in {"future_action_critique", "backvoice_internal_advisory"}:
                    parsed_payload = parse_json_output(advisory_text)
                    if isinstance(parsed_payload, dict):
                        structured_payload = parsed_payload
                break
        snapshot_error = current_error
        time.sleep(1.0)
    if not advisory_text:
        return None, normalize_preview(snapshot_error or "gateway chat.send returned no advisory text", 320), latency_ms + snapshot_latency_ms
    failure_cause = advisory_failure_cause(advisory_text)
    if failure_cause:
        return None, normalize_preview(advisory_text, 320), latency_ms + snapshot_latency_ms
    if request_kind == "backvoice_internal_advisory" and not structured_payload:
        return None, "backvoice internal advisory returned no structured advisory thought", latency_ms + snapshot_latency_ms
    response = {
        "status": "PASS" if advisory_text else "FAIL",
        "available": bool(advisory_text),
        "summary": normalize_preview(advisory_text, 220),
        "reason": normalize_preview(advisory_text, 220),
        "advisoryText": advisory_text,
        "structuredPayload": payload.get("structuredPayload") if request_kind.startswith("headvoice_") else structured_payload,
        "latencyMs": latency_ms + snapshot_latency_ms,
        "providerRef": "openai-codex",
        "providerLabel": "codex",
        "authProfileRef": coerce_text(load_worker_policy(workspace).get("transport", {}).get("authProfileRef")) if isinstance(load_worker_policy(workspace).get("transport"), dict) else "fastlane-backvoice",
        "mainProfileRef": coerce_text(load_worker_policy(workspace).get("transport", {}).get("mainProfile")) if isinstance(load_worker_policy(workspace).get("transport"), dict) else "fastlane",
        "backvoiceProfileRef": coerce_text(load_worker_policy(workspace).get("transport", {}).get("backvoiceProfile")) if isinstance(load_worker_policy(workspace).get("transport"), dict) else "fastlane-backvoice",
        "runtimeRoot": coerce_text(load_worker_policy(workspace).get("transport", {}).get("runtimeRoot")) if isinstance(load_worker_policy(workspace).get("transport"), dict) else "",
        "causeClass": "" if advisory_text else "gateway_chat_send_failed",
        "artifactPaths": [],
        "requestId": request_id,
        "traceId": coerce_text(trace_context.get("traceId")),
        "traceparent": coerce_text(trace_context.get("traceparent")),
        "requestKind": request_kind,
        "thinkingLevel": thinking,
        "transportRef": "backvoice_gateway",
        "visibleTools": visible_tools,
        "toolContract": {
            "ok": bool(advisory_text),
            "visibleTools": visible_tools,
            "forbiddenVisible": [],
            "unexpectedVisible": [],
            "missingVisibility": not bool(visible_tools),
        },
        "router": parsed,
        "headvoiceLatest": snapshot if isinstance(snapshot, dict) else {},
    }
    return response, "", latency_ms + snapshot_latency_ms


def main() -> int:
    payload = {
        "status": "FAIL",
        "reason": "backvoice_gateway.py is now a helper module only. Launch the real gateway with gateway.cmd / openclaw gateway run.",
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
