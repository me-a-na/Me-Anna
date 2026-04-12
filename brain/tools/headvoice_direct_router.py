#!/usr/bin/env python3
"""Script-only headvoice router: tick -> direct-send backvoice -> finalize.

Designed to run from Windows Task Scheduler every N minutes without using cron agentTurn.
Phase-1 hardening adds:
- explicit main/backvoice profile split
- deny-first policy preflight gate
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import backvoice_gateway
import me_anna_reasoning_tiers

BACKVOICE_POLICY_KIND = "headvoice_backvoice_policy_v1"
TOOL_CONTRACT_ENFORCE = "enforce"
TOOL_CONTRACT_AUDIT = "audit"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headvoice direct router")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument(
        "--profile",
        default="fastlane",
        help="Deprecated alias for --main-profile (kept for compatibility).",
    )
    parser.add_argument(
        "--main-profile",
        default="",
        help="Main/router profile used for tick context and session transcript scan.",
    )
    parser.add_argument(
        "--backvoice-profile",
        default="fastlane-backvoice",
        help="Backvoice profile used for direct advisory turns (must differ from main profile unless explicitly overridden).",
    )
    parser.add_argument(
        "--main-agent",
        default="main",
        help="Main agent id (authority lane).",
    )
    parser.add_argument(
        "--backvoice-agent",
        default="backvoice",
        help="Backvoice agent id (read-only advisory lane).",
    )
    parser.add_argument(
        "--policy-path",
        default="",
        help="Path to deny-first backvoice policy JSON (defaults to brain/config/headvoice_backvoice_policy.json).",
    )
    parser.add_argument(
        "--allow-auth-profile-match",
        action="store_true",
        help="Unsafe/testing override: allow main profile and backvoice profile to be identical.",
    )
    parser.add_argument("--session-id", default="dreamer-headvoice")
    parser.add_argument("--main-session-key", default="agent:main:main")
    parser.add_argument("--preferred-query-id", default="")
    parser.add_argument("--idle-minutes", type=int, default=60)
    parser.add_argument("--cooldown-minutes", type=int, default=60)
    parser.add_argument("--default-roundtrip-budget", type=int, default=2)
    parser.add_argument("--bypass-pending-query", action="store_true")
    parser.add_argument("--agent-timeout", type=int, default=240)
    parser.add_argument("--tick-timeout", type=int, default=90)
    parser.add_argument("--finalize-timeout", type=int, default=90)
    parser.add_argument("--openclaw-cmd", default="openclaw.cmd")
    parser.add_argument("--source", default="headvoice-direct-router")
    return parser.parse_args()


def parse_json_payload(raw: str) -> Any:
    text = str(raw or "").strip()
    if not text:
        return None

    candidates: list[str] = [text]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    candidates.extend(reversed(lines))

    for candidate in candidates:
        if not candidate.startswith("{") and not candidate.startswith("["):
            continue
        try:
            return json.loads(candidate)
        except Exception:
            continue
    return None


def parse_json_output(raw: str) -> dict[str, Any] | None:
    parsed = parse_json_payload(raw)
    return parsed if isinstance(parsed, dict) else None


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


def resolve_openclaw_invocation(raw_cmd: str) -> list[str]:
    cmd_text = str(raw_cmd or "").strip() or "openclaw.cmd"
    resolved = shutil.which(cmd_text) or cmd_text
    resolved_path = Path(resolved)

    if os.name == "nt" and resolved_path.suffix.lower() == ".cmd":
        mjs_candidate = resolved_path.parent / "node_modules" / "openclaw" / "openclaw.mjs"
        if mjs_candidate.exists():
            node_exec = shutil.which("node") or "node"
            return [node_exec, str(mjs_candidate)]

    return [str(resolved_path)]


def run_cmd(command: list[str], *, cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1, int(timeout)),
            check=False,
            env=env,
            **windows_no_window_kwargs(),
        )
        return {
            "ok": completed.returncode == 0,
            "code": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    except subprocess.TimeoutExpired as err:
        return {
            "ok": False,
            "code": -1,
            "stdout": str(err.stdout or ""),
            "stderr": f"timeout: {err}",
        }
    except Exception as err:
        return {
            "ok": False,
            "code": -2,
            "stdout": "",
            "stderr": str(err),
        }


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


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


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def truthy(value: Any, *, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    raw = str(value or "").strip().lower()
    if not raw:
        return default
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return default


def normalize_tool_name(value: Any) -> str:
    text = str(value or "").strip().lower()
    if not text:
        return ""
    if text.startswith("functions."):
        text = text.split(".", 1)[1]
    if text.startswith("tools."):
        text = text.split(".", 1)[1]
    return text


def normalize_tool_list(value: Any) -> list[str]:
    raw_values: list[str] = []
    if isinstance(value, list):
        raw_values = [str(item or "").strip() for item in value]
    else:
        text = str(value or "").strip()
        if text:
            raw_values = [part.strip() for part in text.split(",")]

    out: list[str] = []
    seen: set[str] = set()
    for item in raw_values:
        name = normalize_tool_name(item)
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(name)
    return out


def normalize_enforcement(value: Any, *, default: str = TOOL_CONTRACT_ENFORCE) -> str:
    raw = str(value or "").strip().lower()
    if raw in {TOOL_CONTRACT_ENFORCE, TOOL_CONTRACT_AUDIT}:
        return raw
    return default


def load_policy_payload(policy_path: Path) -> tuple[dict[str, Any], str, str]:
    try:
        raw = policy_path.read_text(encoding="utf-8")
    except Exception as err:
        return {}, "", f"policy read failed: {err}"

    try:
        parsed = json.loads(raw)
    except Exception as err:
        return {}, "", f"policy parse failed: {err}"

    if not isinstance(parsed, dict):
        return {}, "", "policy parse failed: root must be object"

    return parsed, sha256_hex(raw), ""


def validate_policy(
    policy: dict[str, Any],
    *,
    main_profile: str,
    backvoice_profile: str,
    main_agent: str,
    backvoice_agent: str,
    allow_auth_profile_match: bool,
) -> tuple[bool, list[str], dict[str, Any]]:
    errors: list[str] = []

    kind = str(policy.get("kind") or "").strip()
    if kind != BACKVOICE_POLICY_KIND:
        errors.append(f"policy kind must be '{BACKVOICE_POLICY_KIND}'")

    enabled = truthy(policy.get("enabled"), default=True)
    if not enabled:
        errors.append("policy must be enabled=true")

    contract = policy.get("contract") if isinstance(policy.get("contract"), dict) else {}
    auth = contract.get("auth") if isinstance(contract.get("auth"), dict) else (
        policy.get("auth") if isinstance(policy.get("auth"), dict) else {}
    )
    tools = contract.get("tools") if isinstance(contract.get("tools"), dict) else (
        policy.get("tools") if isinstance(policy.get("tools"), dict) else {}
    )
    io_policy = contract.get("io") if isinstance(contract.get("io"), dict) else (
        policy.get("io") if isinstance(policy.get("io"), dict) else {}
    )

    mode = str(contract.get("mode") or policy.get("mode") or "").strip().lower()
    if mode != "deny_first":
        errors.append("policy mode must be deny_first")

    tools_default = str(tools.get("default") or policy.get("toolsDefault") or "").strip().lower()
    if tools_default != "deny":
        errors.append("policy tools.default must be deny")

    allow_read_tools = normalize_tool_list(tools.get("allow_read_tools") or policy.get("allow_read_tools"))
    deny_write_tools = normalize_tool_list(tools.get("deny_write_tools") or policy.get("deny_write_tools"))
    tools_enforcement = normalize_enforcement(
        tools.get("enforcement") or policy.get("tools_enforcement") or policy.get("toolsEnforcement"),
        default=TOOL_CONTRACT_ENFORCE,
    )
    strict_allowlist = truthy(tools.get("strict_allowlist"), default=True)
    require_tool_visibility = truthy(tools.get("require_tool_visibility"), default=True)

    if not allow_read_tools:
        errors.append("policy must include non-empty allow_read_tools")
    if not deny_write_tools:
        errors.append("policy must include non-empty deny_write_tools")
    if tools_enforcement not in {TOOL_CONTRACT_ENFORCE, TOOL_CONTRACT_AUDIT}:
        errors.append("policy tools.enforcement must be 'enforce' or 'audit'")

    require_separate_profile = truthy(auth.get("require_separate_profile"), default=True)
    if require_separate_profile and (main_profile.strip().lower() == backvoice_profile.strip().lower()):
        if not allow_auth_profile_match:
            errors.append("auth split violation: main-profile and backvoice-profile must differ")

    require_separate_agent = truthy(auth.get("require_separate_agent"), default=True)
    if require_separate_agent and (main_agent.strip().lower() == backvoice_agent.strip().lower()):
        errors.append("auth split violation: main-agent and backvoice-agent must differ")

    require_separate_auth_profile = truthy(auth.get("require_separate_auth_profile"), default=True)
    auth_provider = str(auth.get("provider") or "openai-codex").strip().lower() or "openai-codex"

    backvoice_stdout_only = truthy(io_policy.get("backvoice_stdout_only"), default=True)
    router_is_mailbox_writer = truthy(io_policy.get("router_is_mailbox_writer"), default=True)
    backvoice_can_write_mailbox = truthy(io_policy.get("backvoice_can_write_mailbox"), default=False)

    if not backvoice_stdout_only:
        errors.append("policy io.backvoice_stdout_only must be true")
    if not router_is_mailbox_writer:
        errors.append("policy io.router_is_mailbox_writer must be true")
    if backvoice_can_write_mailbox:
        errors.append("policy io.backvoice_can_write_mailbox must be false")

    details = {
        "kind": kind,
        "enabled": enabled,
        "mode": mode,
        "toolsDefault": tools_default,
        "allowReadTools": allow_read_tools,
        "denyWriteTools": deny_write_tools,
        "toolsEnforcement": tools_enforcement,
        "strictAllowlist": strict_allowlist,
        "requireToolVisibility": require_tool_visibility,
        "requireSeparateProfile": require_separate_profile,
        "requireSeparateAgent": require_separate_agent,
        "requireSeparateAuthProfile": require_separate_auth_profile,
        "authProvider": auth_provider,
        "mainAgent": main_agent,
        "backvoiceAgent": backvoice_agent,
        "backvoiceStdoutOnly": backvoice_stdout_only,
        "routerIsMailboxWriter": router_is_mailbox_writer,
        "backvoiceCanWriteMailbox": backvoice_can_write_mailbox,
    }
    return len(errors) == 0, errors, details


def extract_visible_tools_from_agent_payload(payload: dict[str, Any]) -> list[str]:
    result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
    meta = result.get("meta") if isinstance(result.get("meta"), dict) else {}
    report = meta.get("systemPromptReport") if isinstance(meta.get("systemPromptReport"), dict) else {}
    tools = report.get("tools") if isinstance(report.get("tools"), dict) else {}
    entries = tools.get("entries") if isinstance(tools.get("entries"), list) else []

    out: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = normalize_tool_name(entry.get("name"))
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(name)
    return out


def evaluate_tool_contract(
    *,
    visible_tools: list[str],
    allow_read_tools: list[str],
    deny_write_tools: list[str],
    strict_allowlist: bool,
    require_tool_visibility: bool,
) -> dict[str, Any]:
    visible = normalize_tool_list(visible_tools)
    allow = normalize_tool_list(allow_read_tools)
    deny = normalize_tool_list(deny_write_tools)

    allow_set = set(allow)
    deny_set = set(deny)

    forbidden_visible = sorted(name for name in visible if name in deny_set)
    unexpected_visible = sorted(name for name in visible if strict_allowlist and name not in allow_set)
    missing_visibility = bool(require_tool_visibility and not visible)

    ok = not forbidden_visible and not unexpected_visible and not missing_visibility

    return {
        "ok": ok,
        "visibleTools": visible,
        "allowReadTools": allow,
        "denyWriteTools": deny,
        "forbiddenVisible": forbidden_visible,
        "unexpectedVisible": unexpected_visible,
        "missingVisibility": missing_visibility,
        "strictAllowlist": bool(strict_allowlist),
        "requireToolVisibility": bool(require_tool_visibility),
    }


def load_agents_by_id(*, openclaw_argv: list[str], profile: str, cwd: Path, timeout: int) -> tuple[dict[str, dict[str, Any]], str]:
    cmd = [
        *openclaw_argv,
        "--profile",
        str(profile),
        "agents",
        "list",
        "--json",
    ]
    run = run_cmd(
        cmd,
        cwd=cwd,
        timeout=max(10, int(timeout)),
        env=backvoice_gateway.build_client_env(profile),
    )
    if not run.get("ok"):
        err = (run.get("stderr") or run.get("stdout") or "agents list failed")[:500]
        return {}, err

    payload = parse_json_payload(run.get("stdout", ""))
    if not isinstance(payload, list):
        return {}, "agents list parse failed"

    out: dict[str, dict[str, Any]] = {}
    for item in payload:
        if not isinstance(item, dict):
            continue
        agent_id = str(item.get("id") or "").strip()
        if not agent_id:
            continue
        out[agent_id] = item
    return out, ""


def get_agent_order_profile(*, agent_dir: Path, provider: str) -> str:
    path = agent_dir / "auth-profiles.json"
    data = load_json(path)
    order = data.get("order") if isinstance(data.get("order"), dict) else {}
    entries = order.get(provider)
    if isinstance(entries, list):
        for item in entries:
            text = str(item or "").strip()
            if text:
                return text
    return ""


def decode_unverified_jwt_payload(token: Any) -> dict[str, Any]:
    text = str(token or "").strip()
    if not text:
        return {}
    parts = text.split(".")
    if len(parts) < 2:
        return {}
    segment = parts[1].strip()
    if not segment:
        return {}
    padding = "=" * ((4 - (len(segment) % 4)) % 4)
    try:
        decoded = base64.urlsafe_b64decode((segment + padding).encode("ascii"))
        parsed = json.loads(decoded.decode("utf-8"))
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def auth_profile_identity(profile_payload: dict[str, Any]) -> dict[str, str]:
    payload = profile_payload if isinstance(profile_payload, dict) else {}
    token_payload = decode_unverified_jwt_payload(payload.get("access"))
    auth_block = token_payload.get("https://api.openai.com/auth") if isinstance(token_payload.get("https://api.openai.com/auth"), dict) else {}
    profile_block = token_payload.get("https://api.openai.com/profile") if isinstance(token_payload.get("https://api.openai.com/profile"), dict) else {}
    account_id = (
        str(payload.get("accountId") or "").strip()
        or str(auth_block.get("chatgpt_account_id") or "").strip()
        or str(auth_block.get("user_id") or "").strip()
    )
    email = str(profile_block.get("email") or "").strip().lower()
    parts: list[str] = []
    if account_id:
        parts.append(f"account:{account_id}")
    if email:
        parts.append(f"email:{email}")
    return {
        "accountId": account_id,
        "email": email,
        "fingerprint": "|".join(parts),
    }


def get_agent_auth_snapshot(*, agent_dir: Path, provider: str) -> dict[str, str]:
    path = agent_dir / "auth-profiles.json"
    data = load_json(path)
    profiles = data.get("profiles") if isinstance(data.get("profiles"), dict) else {}
    selected_profile = get_agent_order_profile(agent_dir=agent_dir, provider=provider)
    profile_payload = profiles.get(selected_profile) if isinstance(profiles.get(selected_profile), dict) else {}
    identity = auth_profile_identity(profile_payload)
    return {
        "selectedProfileId": selected_profile,
        "selectedAccountId": str(identity.get("accountId") or "").strip(),
        "selectedAccountEmail": str(identity.get("email") or "").strip(),
        "selectedAccountFingerprint": str(identity.get("fingerprint") or "").strip(),
    }


def build_auth_split_status(
    *,
    agents_by_id: dict[str, dict[str, Any]],
    main_agent: str,
    backvoice_agent: str,
    provider: str,
) -> dict[str, Any]:
    main_entry = agents_by_id.get(main_agent) if isinstance(agents_by_id.get(main_agent), dict) else {}
    back_entry = agents_by_id.get(backvoice_agent) if isinstance(agents_by_id.get(backvoice_agent), dict) else {}

    main_agent_dir = Path(str(main_entry.get("agentDir") or "").strip()) if main_entry else Path()
    back_agent_dir = Path(str(back_entry.get("agentDir") or "").strip()) if back_entry else Path()

    main_snapshot = get_agent_auth_snapshot(agent_dir=main_agent_dir, provider=provider) if main_agent_dir else {}
    back_snapshot = get_agent_auth_snapshot(agent_dir=back_agent_dir, provider=provider) if back_agent_dir else {}
    main_profile_id = str(main_snapshot.get("selectedProfileId") or "").strip()
    back_profile_id = str(back_snapshot.get("selectedProfileId") or "").strip()
    main_fingerprint = str(main_snapshot.get("selectedAccountFingerprint") or "").strip()
    back_fingerprint = str(back_snapshot.get("selectedAccountFingerprint") or "").strip()

    has_main = bool(main_entry)
    has_back = bool(back_entry)
    present = has_main and has_back

    is_split = False
    if main_fingerprint and back_fingerprint:
        is_split = main_fingerprint != back_fingerprint
    elif main_profile_id and back_profile_id:
        is_split = main_profile_id != back_profile_id

    return {
        "ok": bool(present and is_split),
        "provider": provider,
        "mainAgent": main_agent,
        "backvoiceAgent": backvoice_agent,
        "mainAuthProfile": main_profile_id,
        "backvoiceAuthProfile": back_profile_id,
        "mainAccountFingerprint": main_fingerprint,
        "backvoiceAccountFingerprint": back_fingerprint,
        "missingMainAgent": not has_main,
        "missingBackvoiceAgent": not has_back,
    }


def build_cross_profile_auth_split_status(
    *,
    openclaw_argv: list[str],
    main_profile: str,
    backvoice_profile: str,
    cwd: Path,
    timeout: int,
    main_agent: str,
    backvoice_agent: str,
    provider: str,
) -> tuple[dict[str, Any], str]:
    main_agents_by_id, main_error = load_agents_by_id(
        openclaw_argv=openclaw_argv,
        profile=main_profile,
        cwd=cwd,
        timeout=timeout,
    )
    if main_error:
        return {}, f"main agents preflight failed: {main_error}"
    if str(main_profile or "").strip().lower() == str(backvoice_profile or "").strip().lower():
        merged_agents = dict(main_agents_by_id)
    else:
        backvoice_agents_by_id, backvoice_error = load_agents_by_id(
            openclaw_argv=openclaw_argv,
            profile=backvoice_profile,
            cwd=cwd,
            timeout=timeout,
        )
        if backvoice_error:
            return {}, f"backvoice agents preflight failed: {backvoice_error}"
        merged_agents = {}
        if isinstance(main_agents_by_id.get(main_agent), dict):
            merged_agents[main_agent] = main_agents_by_id[main_agent]
        if isinstance(backvoice_agents_by_id.get(backvoice_agent), dict):
            merged_agents[backvoice_agent] = backvoice_agents_by_id[backvoice_agent]
    return (
        build_auth_split_status(
            agents_by_id=merged_agents,
            main_agent=main_agent,
            backvoice_agent=backvoice_agent,
            provider=provider,
        ),
        "",
    )


def build_backvoice_prompt(*, mode: str, dispatch: dict[str, Any], source: str) -> str:
    query = dispatch.get("query") if isinstance(dispatch.get("query"), dict) else {}
    paths = dispatch.get("paths") if isinstance(dispatch.get("paths"), dict) else {}
    priority = str(query.get("priority") or "normal").strip().lower()
    interrupt_current = bool(query.get("interrupt_current"))

    user_preview = str(dispatch.get("userIntent") or dispatch.get("userPreview") or "").strip()
    recovery_envelope_path = str(paths.get("recoveryEnvelopePath") or "").strip()
    main_session_file = str(paths.get("mainSessionFile") or "").strip()
    error_events_path = str(paths.get("errorEventsPath") or "").strip()
    runs_log_path = str(paths.get("runsLogPath") or "").strip()
    tool_results_root = str(paths.get("toolResultsRoot") or "").strip()
    gateway_lifecycle_dir = str(paths.get("gatewayLifecycleDir") or "").strip()
    gateway_fastlane_dir = str(paths.get("gatewayFastlaneDir") or "").strip()

    if mode == "query":
        question = str(query.get("question") or "").strip()
        query_id = str(query.get("id") or "").strip()
        prefix = (
            "URGENT NOW from main. Pause any current thought and answer this query first."
            if interrupt_current or priority == "now"
            else "Main requested direct advice."
        )
        return " || ".join(
            [
                "You are the persistent DREAMER context for ME-ANNA.",
                prefix,
                f"source={source}",
                f"dispatch_id={dispatch.get('dispatch_id', '')}",
                f"query_id={query_id}",
                f"question={question}",
                f"user_preview={user_preview}",
                f"recovery_envelope_path={recovery_envelope_path}",
                f"main_session_file={main_session_file}",
                f"error_events_path={error_events_path}",
                f"runs_log_path={runs_log_path}",
                f"tool_results_root={tool_results_root}",
                f"gateway_lifecycle_dir={gateway_lifecycle_dir}",
                f"gateway_fastlane_dir={gateway_fastlane_dir}",
                "If main reports context drift or session amnesia, read recovery_envelope_path first, then verify with session/history/error logs before advising.",
                "Return ONLY plain advisory text (no markdown), <= 700 chars.",
                "Read-only tools are allowed for context (read, sessions_list, sessions_history, session_status, web_search, web_fetch, memory_search, memory_get). Never use write/exec/automation/messaging tools. Never write files.",
            ]
        )

    idle_minutes = dispatch.get("idleMinutes")
    return " || ".join(
        [
            "You are the persistent DREAMER context for ME-ANNA.",
            "Idle-trigger reflection request.",
            f"source={source}",
            f"dispatch_id={dispatch.get('dispatch_id', '')}",
            f"idle_minutes={idle_minutes}",
            f"user_preview={user_preview}",
            f"recovery_envelope_path={recovery_envelope_path}",
            "Return ONLY plain advisory text (no markdown), <= 1000 chars.",
            "Read-only tools are allowed for context (read, sessions_list, sessions_history, session_status, web_search, web_fetch, memory_search, memory_get). Never use write/exec/automation/messaging tools. Never write files.",
        ]
    )


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    tools_dir = workspace / "brain" / "tools"
    headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"
    text_file = headvoice_dir / "dreamer_text_latest.txt"
    router_log = headvoice_dir / "script-router-log.jsonl"
    tool_contract_audit_path = headvoice_dir / "tool_contract_audit.jsonl"

    tick_script = tools_dir / "headvoice_dreamer_tick.py"
    finalize_script = tools_dir / "headvoice_dreamer_finalize.py"

    main_profile = str(args.main_profile or "").strip() or str(args.profile or "").strip() or "fastlane"
    backvoice_profile = str(args.backvoice_profile or "").strip() or "fastlane-backvoice"
    main_agent = str(args.main_agent or "").strip() or "main"
    backvoice_agent = str(args.backvoice_agent or "").strip() or "backvoice"
    openclaw_argv = resolve_openclaw_invocation(str(args.openclaw_cmd))
    policy_path = (
        Path(str(args.policy_path or "").strip()).expanduser()
        if str(args.policy_path or "").strip()
        else (workspace / "brain" / "config" / "headvoice_backvoice_policy.json")
    )

    if not policy_path.exists():
        out = {
            "status": "FAIL",
            "stage": "policy_preflight",
            "error": f"policy file missing: {policy_path}",
            "policyPath": str(policy_path),
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    policy_payload, policy_sha256, policy_load_error = load_policy_payload(policy_path)
    if policy_load_error:
        out = {
            "status": "FAIL",
            "stage": "policy_preflight",
            "error": policy_load_error,
            "policyPath": str(policy_path),
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    policy_ok, policy_errors, policy_details = validate_policy(
        policy_payload,
        main_profile=main_profile,
        backvoice_profile=backvoice_profile,
        main_agent=main_agent,
        backvoice_agent=backvoice_agent,
        allow_auth_profile_match=bool(args.allow_auth_profile_match),
    )
    if not policy_ok:
        out = {
            "status": "FAIL",
            "stage": "policy_preflight",
            "error": "; ".join(policy_errors[:8]),
            "policyErrors": policy_errors,
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "policy": policy_details,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    auth_split, agents_error = build_cross_profile_auth_split_status(
        openclaw_argv=openclaw_argv,
        main_profile=main_profile,
        backvoice_profile=backvoice_profile,
        cwd=workspace,
        timeout=max(10, int(args.tick_timeout)),
        main_agent=main_agent,
        backvoice_agent=backvoice_agent,
        provider=str(policy_details.get("authProvider") or "openai-codex"),
    )
    if agents_error:
        out = {
            "status": "FAIL",
            "stage": "policy_preflight",
            "error": f"agents preflight failed: {agents_error}",
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "policy": policy_details,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    policy_details["authSplit"] = auth_split

    if bool(policy_details.get("requireSeparateAuthProfile", True)) and not bool(auth_split.get("ok")):
        out = {
            "status": "FAIL",
            "stage": "policy_preflight",
            "error": "auth split violation: main and backvoice must use different auth profiles",
            "authSplit": auth_split,
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "policy": policy_details,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    tick_cmd = [
        sys.executable,
        str(tick_script),
        "--workspace",
        str(workspace),
        "--profile",
        str(main_profile),
        "--main-session-key",
        str(args.main_session_key),
        "--preferred-query-id",
        str(args.preferred_query_id),
        "--idle-minutes",
        str(max(1, int(args.idle_minutes))),
        "--cooldown-minutes",
        str(max(1, int(args.cooldown_minutes))),
        "--default-roundtrip-budget",
        str(max(1, int(args.default_roundtrip_budget))),
    ]
    if bool(args.bypass_pending_query):
        tick_cmd.append("--bypass-pending-query")

    tick_run = run_cmd(tick_cmd, cwd=workspace, timeout=max(15, int(args.tick_timeout)))
    tick_json = parse_json_output(tick_run.get("stdout", "")) if tick_run.get("ok") else None

    if not tick_json:
        out = {
            "status": "FAIL",
            "stage": "tick",
            "error": (tick_run.get("stderr") or tick_run.get("stdout") or "tick failed")[:600],
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    mode = str(tick_json.get("mode") or "noop").strip().lower()
    reason = str(tick_json.get("reason") or "")
    dispatch_path = Path(str(tick_json.get("dispatchPath") or "").strip())

    if mode == "noop":
        out = {
            "status": "PASS",
            "mode": mode,
            "reason": reason,
            "dispatchId": str(tick_json.get("dispatchId") or ""),
            "pendingQueryBacklogCount": int(tick_json.get("pendingQueryBacklogCount") or 0),
            "oldestPendingQueryCreatedAt": str(tick_json.get("oldestPendingQueryCreatedAt") or ""),
            "bypassedPendingQueryBacklog": bool(tick_json.get("bypassedPendingQueryBacklog")),
            "note": "no dispatch",
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "policy": policy_details,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 0

    if mode not in {"query", "unsolicited"}:
        out = {"status": "FAIL", "stage": "tick", "error": f"unsupported mode: {mode}"}
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    dispatch = load_json(dispatch_path)
    if str(dispatch.get("kind") or "") != "headvoice_dreamer_dispatch_v1":
        out = {
            "status": "FAIL",
            "stage": "dispatch",
            "error": f"invalid dispatch file: {dispatch_path}",
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    prompt = build_backvoice_prompt(mode=mode, dispatch=dispatch, source=str(args.source))
    dispatch_id = str(dispatch.get("dispatch_id") or "")
    user_preview = str(dispatch.get("userIntent") or dispatch.get("userPreview") or "").strip()
    gateway_payload = {
        "requestId": dispatch_id or f"hdr_{now_iso().replace(':', '').replace('-', '')}",
        "clientProfile": str(args.backvoice_profile),
        "sessionId": str(args.session_id),
        "requestKind": "headvoice_query" if mode == "query" else "headvoice_unsolicited",
        "sessionKey": str(args.session_id),
        "turnId": dispatch_id or str(dispatch.get("id") or ""),
        "turnMode": "interactive_execute",
        "authorityClass": "safe_prepare",
        "consultClass": "headvoice_query" if mode == "query" else "headvoice_unsolicited",
        "consultTarget": "backvoice",
        "prompt": user_preview or prompt,
        "advisoryPrompt": prompt,
        "structuredPayload": {
            "dispatch": dispatch,
            "mode": mode,
            "source": str(args.source),
        },
        "thinkingLevel": me_anna_reasoning_tiers.deep_cognition_reasoning(""),
        "timeoutSeconds": max(30, int(args.agent_timeout)),
        "source": str(args.source),
    }
    gateway_reply, gateway_error, gateway_latency_ms = backvoice_gateway.call_gateway(
        workspace,
        gateway_payload,
        timeout_seconds=max(45, int(args.agent_timeout) + 20),
    )

    if not isinstance(gateway_reply, dict):
        out = {
            "status": "RETRY",
            "stage": "gateway_send",
            "mode": mode,
            "reason": reason,
            "dispatchId": str(dispatch.get("dispatch_id") or ""),
            "pendingQueryBacklogCount": int(tick_json.get("pendingQueryBacklogCount") or 0),
            "oldestPendingQueryCreatedAt": str(tick_json.get("oldestPendingQueryCreatedAt") or ""),
            "bypassedPendingQueryBacklog": bool(tick_json.get("bypassedPendingQueryBacklog")),
            "queuedForRetry": True,
            "error": gateway_error[:700] or "gateway send failed",
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 0

    gateway_tool_contract = gateway_reply.get("toolContract") if isinstance(gateway_reply.get("toolContract"), dict) else {}
    if gateway_tool_contract:
        tool_contract = gateway_tool_contract
    else:
        tool_contract = evaluate_tool_contract(
            visible_tools=list(gateway_reply.get("visibleTools") or []),
            allow_read_tools=list(policy_details.get("allowReadTools") or []),
            deny_write_tools=list(policy_details.get("denyWriteTools") or []),
            strict_allowlist=bool(policy_details.get("strictAllowlist", True)),
            require_tool_visibility=bool(policy_details.get("requireToolVisibility", True)),
        )
    tools_enforcement = normalize_enforcement(
        policy_details.get("toolsEnforcement"),
        default=TOOL_CONTRACT_ENFORCE,
    )

    tool_contract_audit = {
        "at": now_iso(),
        "kind": "headvoice_tool_contract_audit_v1",
        "status": "PASS" if bool(tool_contract.get("ok")) else "FAIL",
        "enforcement": tools_enforcement,
        "mode": mode,
        "dispatchId": str(dispatch.get("dispatch_id") or ""),
        "sessionId": str(args.session_id),
        "mainProfile": main_profile,
        "backvoiceProfile": backvoice_profile,
        "mainAgent": main_agent,
        "backvoiceAgent": backvoice_agent,
        "policyPath": str(policy_path),
        "policySha256": policy_sha256,
        "toolContract": tool_contract,
    }
    append_jsonl(tool_contract_audit_path, tool_contract_audit)

    if tools_enforcement == TOOL_CONTRACT_ENFORCE and not bool(tool_contract.get("ok")):
        out = {
            "status": "FAIL",
            "stage": "tool_contract",
            "mode": mode,
            "reason": reason,
            "dispatchId": str(dispatch.get("dispatch_id") or ""),
            "error": "backvoice tool contract violation",
            "toolContract": tool_contract,
            "toolContractAuditPath": str(tool_contract_audit_path),
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    advisory_text = str(gateway_reply.get("advisoryText") or "").strip()
    if not advisory_text:
        out = {
            "status": "RETRY",
            "stage": "gateway_send",
            "mode": mode,
            "reason": reason,
            "dispatchId": str(dispatch.get("dispatch_id") or ""),
            "pendingQueryBacklogCount": int(tick_json.get("pendingQueryBacklogCount") or 0),
            "oldestPendingQueryCreatedAt": str(tick_json.get("oldestPendingQueryCreatedAt") or ""),
            "bypassedPendingQueryBacklog": bool(tick_json.get("bypassedPendingQueryBacklog")),
            "queuedForRetry": True,
            "error": "empty advisory text",
            "toolContract": tool_contract,
            "toolContractAuditPath": str(tool_contract_audit_path),
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 0

    text_file.parent.mkdir(parents=True, exist_ok=True)
    text_file.write_text(advisory_text.strip() + "\n", encoding="utf-8")

    finalize_cmd = [
        sys.executable,
        str(finalize_script),
        "--workspace",
        str(workspace),
        "--dispatch-path",
        str(dispatch_path),
        "--text-file",
        str(text_file),
        "--source",
        str(args.source),
    ]
    finalize_run = run_cmd(finalize_cmd, cwd=workspace, timeout=max(20, int(args.finalize_timeout)))
    finalize_json = parse_json_output(finalize_run.get("stdout", "")) if finalize_run.get("ok") else None

    if not finalize_json or str(finalize_json.get("status") or "") != "PASS":
        out = {
            "status": "FAIL",
            "stage": "finalize",
            "mode": mode,
            "reason": reason,
            "dispatchId": str(dispatch.get("dispatch_id") or ""),
            "error": (
                (finalize_run.get("stderr") or "")
                or (finalize_run.get("stdout") or "")
                or "finalize failed"
            )[:700],
            "policyPath": str(policy_path),
            "policySha256": policy_sha256,
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    out = {
        "status": "PASS",
        "mode": mode,
        "reason": reason,
        "dispatchId": str(dispatch.get("dispatch_id") or ""),
        "queryId": str(((dispatch.get("query") or {}) if isinstance(dispatch.get("query"), dict) else {}).get("id") or ""),
        "emittedId": str(finalize_json.get("emittedId") or ""),
        "pendingQueryBacklogCount": int(tick_json.get("pendingQueryBacklogCount") or 0),
        "oldestPendingQueryCreatedAt": str(tick_json.get("oldestPendingQueryCreatedAt") or ""),
        "bypassedPendingQueryBacklog": bool(tick_json.get("bypassedPendingQueryBacklog")),
        "sessionId": str(args.session_id),
        "routerLogPath": str(router_log),
        "policyPath": str(policy_path),
        "policySha256": policy_sha256,
        "policy": policy_details,
        "toolContract": tool_contract,
        "toolContractAuditPath": str(tool_contract_audit_path),
        "mainProfile": main_profile,
        "backvoiceProfile": backvoice_profile,
        "mainAgent": main_agent,
        "backvoiceAgent": backvoice_agent,
        "transportRef": str(gateway_reply.get("transportRef") or "backvoice_gateway"),
        "gatewayLatencyMs": int(gateway_latency_ms or 0),
    }
    append_jsonl(router_log, {"at": now_iso(), **out})
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
