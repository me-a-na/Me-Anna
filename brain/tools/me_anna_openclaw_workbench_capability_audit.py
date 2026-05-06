#!/usr/bin/env python3
"""WB-004 OpenClaw-native workbench capability audit.

This helper records the installed OpenClaw/sandbox/tool/worktree state that a
future workbench can rely on. It is read-only by default: no live FastLane config
is edited, no service is restarted, no Telegram/gateway delivery is attempted,
and no model turn is run unless a future caller explicitly adds a probe.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
import argparse
import json
import os
import re
import subprocess


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
STATE_REL = Path("brain") / "_state" / "lifecycle" / "openclaw-workbench-capability-audit-state.json"
EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "openclaw-workbench-capability-audit-events.jsonl"
AUDIT_SCHEMA_VERSION = "wb004.openclaw_workbench_capability_audit.v1"
AUDIT_SURFACE_ID = "openclaw_workbench_capability_audit_surface"

AUTHORITY_BOUNDARY = (
    "WB-004 capability audit is read-only evidence. It may inspect installed "
    "OpenClaw, Docker, Git, GitHub, and workspace policy state, but it may not "
    "edit live FastLane config, restart services, deliver Telegram/gateway "
    "messages, run a live model proof, commit controller truth, train "
    "DreamerV3/CfC, or activate P25."
)

EXPECTED_FILE_TOOLS = (
    "read",
    "write",
    "edit",
    "apply_patch",
    "exec",
    "process",
)

COMMAND_DEFS = {
    "openclawVersion": ["openclaw.cmd", "--version"],
    "openclawSandboxExplain": ["openclaw.cmd", "sandbox", "explain"],
    "openclawSandboxList": ["openclaw.cmd", "sandbox", "list"],
    "dockerVersion": ["docker", "--version"],
    "dockerPs": ["docker", "ps", "--format", "{{.Names}}|{{.Image}}|{{.Status}}"],
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return []


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def payload_size(value: Any) -> dict[str, int]:
    text = canonical_json(value)
    return {"jsonChars": len(text), "jsonBytes": len(text.encode("utf-8"))}


def compact_text(value: Any, limit: int = 900) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}
    return {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def redact_text(text: str) -> str:
    redacted = re.sub(r"gh[pousr]_[A-Za-z0-9_]+", "gh_token_redacted", text or "")
    redacted = re.sub(r"(?im)^(\\s*(?:token|password|secret)\\s*[:=]\\s*).+$", r"\1<redacted>", redacted)
    return redacted


def command_result(
    name: str,
    cmd: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    started = now_iso()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
        timed_out = False
        return_code = proc.returncode
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        return_code = -1
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
    except Exception as exc:  # pragma: no cover - defensive for local host variance
        timed_out = False
        return_code = -1
        stdout = ""
        stderr = f"{type(exc).__name__}: {exc}"
    return {
        "name": name,
        "command": cmd,
        "startedAt": started,
        "completedAt": now_iso(),
        "returnCode": return_code,
        "timedOut": timed_out,
        "stdout": redact_text(stdout),
        "stderr": redact_text(stderr),
        "ok": return_code == 0 and not timed_out,
    }


def split_csv_tools(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_sandbox_explain(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {
        "agentId": "",
        "sessionKey": "",
        "mainSessionKey": "",
        "runtime": "",
        "mode": "",
        "scope": "",
        "perSession": None,
        "workspaceAccess": "",
        "workspaceRoot": "",
        "toolsAllowedDefault": [],
        "toolsDeniedDefault": [],
        "elevatedEnabled": None,
        "elevatedAllowedByConfig": None,
    }
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("agentId:"):
            parsed["agentId"] = line.split(":", 1)[1].strip()
        elif line.startswith("sessionKey:"):
            parsed["sessionKey"] = line.split(":", 1)[1].strip()
        elif line.startswith("mainSessionKey:"):
            parsed["mainSessionKey"] = line.split(":", 1)[1].strip()
        elif line.startswith("runtime:"):
            parsed["runtime"] = line.split(":", 1)[1].strip()
        elif line.startswith("mode:"):
            match = re.search(r"mode:\s+(?P<mode>\S+)\s+scope:\s+(?P<scope>\S+)\s+perSession:\s+(?P<per>\S+)", line)
            if match:
                parsed["mode"] = match.group("mode")
                parsed["scope"] = match.group("scope")
                parsed["perSession"] = match.group("per").lower() == "true"
        elif line.startswith("workspaceAccess:"):
            match = re.search(r"workspaceAccess:\s+(?P<access>\S+)\s+workspaceRoot:\s+(?P<root>.+)$", line)
            if match:
                parsed["workspaceAccess"] = match.group("access")
                parsed["workspaceRoot"] = match.group("root").strip()
        elif line.startswith("allow "):
            parsed["toolsAllowedDefault"] = split_csv_tools(line.split(":", 1)[1] if ":" in line else "")
        elif line.startswith("deny"):
            parsed["toolsDeniedDefault"] = split_csv_tools(line.split(":", 1)[1] if ":" in line else "")
        elif line.startswith("enabled:"):
            parsed["elevatedEnabled"] = line.split(":", 1)[1].strip().lower() == "true"
        elif line.startswith("allowedByConfig:"):
            parsed["elevatedAllowedByConfig"] = line.split(":", 1)[1].strip().lower() == "true"
    allowed = set(parsed.get("toolsAllowedDefault") or [])
    parsed["expectedFileToolsPresent"] = sorted(tool for tool in EXPECTED_FILE_TOOLS if tool in allowed)
    parsed["expectedFileToolsMissing"] = sorted(tool for tool in EXPECTED_FILE_TOOLS if tool not in allowed)
    parsed["isHostExecution"] = parsed.get("mode") == "off" or parsed.get("runtime") == "direct"
    parsed["isSandboxExecutionEnabled"] = parsed.get("mode") in {"all", "non-main"} and parsed.get("runtime") not in {"", "direct"}
    return parsed


def summarize_docker(ps_output: str) -> dict[str, Any]:
    containers: list[dict[str, str]] = []
    for line in (ps_output or "").splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3:
            containers.append({"name": parts[0], "image": parts[1], "status": parts[2]})
    return {"runningContainers": containers, "runningCount": len(containers)}


def git_status(repo: Path) -> dict[str, Any]:
    if not repo.exists():
        return {"repoPath": str(repo), "exists": False, "status": "missing"}
    branch = command_result("gitBranch", ["git", "-C", str(repo), "branch", "--show-current"], cwd=WORKSPACE_ROOT, timeout_seconds=30)
    status = command_result("gitStatus", ["git", "-C", str(repo), "status", "--short", "--branch"], cwd=WORKSPACE_ROOT, timeout_seconds=30)
    remotes = command_result("gitRemotes", ["git", "-C", str(repo), "remote", "-v"], cwd=WORKSPACE_ROOT, timeout_seconds=30)
    return {
        "repoPath": str(repo),
        "exists": True,
        "branch": compact_text(branch.get("stdout"), 120),
        "statusShort": status.get("stdout", ""),
        "remotes": remotes.get("stdout", ""),
        "clean": status.get("ok") and "\n" not in coerce_text(status.get("stdout")),
    }


def default_state() -> dict[str, Any]:
    return {
        "kind": "openclaw_workbench_capability_audit_state_v1",
        "schemaVersion": AUDIT_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "latestAudit": {},
        "recentAudits": [],
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }


def load_state(workspace: Path | str | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    payload = read_json(root / STATE_REL)
    return payload if payload else default_state()


def run_capability_audit(
    *,
    workspace: Path,
    owned_repo: Path,
    gh_config_dir: Path | None = None,
    runner: Callable[..., dict[str, Any]] | None = None,
    run_local_agent_probe: bool = False,
) -> dict[str, Any]:
    cmd_runner = runner or command_result
    commands: dict[str, dict[str, Any]] = {}
    for name, cmd in COMMAND_DEFS.items():
        commands[name] = cmd_runner(name, cmd, cwd=workspace)
    gh_env = os.environ.copy()
    isolated_gh = {"status": "not_configured"}
    if gh_config_dir:
        gh_env["GH_CONFIG_DIR"] = str(gh_config_dir)
        isolated_gh = cmd_runner("ghAuthIsolated", ["gh", "auth", "status"], cwd=workspace, env=gh_env)
    global_gh = cmd_runner("ghAuthGlobal", ["gh", "auth", "status"], cwd=workspace)
    explain_text = coerce_text(commands.get("openclawSandboxExplain", {}).get("stdout"))
    sandbox = parse_sandbox_explain(explain_text)
    audit = {
        "kind": "OpenClawWorkbenchCapabilityAudit",
        "schemaVersion": AUDIT_SCHEMA_VERSION,
        "auditedAt": now_iso(),
        "workspace": str(workspace),
        "ownedRepo": git_status(owned_repo),
        "canonicalWorkspaceGit": git_status(workspace),
        "commands": commands,
        "githubAuth": {
            "global": global_gh,
            "isolatedMeAnna": isolated_gh,
        },
        "openclaw": {
            "version": compact_text(commands.get("openclawVersion", {}).get("stdout"), 160),
            "sandboxExplain": sandbox,
            "sandboxListSummary": compact_text(commands.get("openclawSandboxList", {}).get("stdout"), 400),
            "canUseOpenClawSandboxNow": bool(sandbox.get("isSandboxExecutionEnabled")),
            "hostExecutionNow": bool(sandbox.get("isHostExecution")),
            "nonDeliveryLocalWorkbenchTurn": {
                "status": "not_run",
                "reason": "WB-004 audit avoids live model/controller cost and Telegram/gateway delivery by default.",
                "wouldRequireExplicitProbe": True,
            },
        },
        "docker": {
            "version": compact_text(commands.get("dockerVersion", {}).get("stdout") or commands.get("dockerVersion", {}).get("stderr"), 160),
            "ps": summarize_docker(coerce_text(commands.get("dockerPs", {}).get("stdout"))),
        },
        "sourceGrounding": [
            "https://docs.openclaw.ai/gateway/sandboxing",
            "https://docs.openclaw.ai/tools/multi-agent-sandbox-tools",
            "https://openclaw.cc/en/tools/",
            "https://hermes-agent.nousresearch.com/docs/developer-guide/architecture/",
            "https://hermes-agent.nousresearch.com/docs/developer-guide/trajectory-format",
            "https://raw.githubusercontent.com/ultraworkers/claw-code/main/README.md",
        ],
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "mutationsPerformed": [],
        "serviceRestarted": False,
        "telegramDeliveryAttempted": False,
        "liveModelCallAttempted": bool(run_local_agent_probe),
        "status": "PASS" if commands.get("openclawVersion", {}).get("ok") and commands.get("openclawSandboxExplain", {}).get("ok") else "FAIL",
    }
    return audit


def persist_audit(workspace: Path | str, audit: dict[str, Any]) -> dict[str, Any]:
    root = Path(workspace)
    state = load_state(root)
    updated = now_iso()
    recent = [audit]
    for prior in as_list(state.get("recentAudits")):
        if isinstance(prior, dict) and prior.get("auditedAt") != audit.get("auditedAt"):
            recent.append(prior)
        if len(recent) >= 16:
            break
    new_state = {
        **state,
        "available": True,
        "lastUpdatedAt": updated,
        "latestAudit": audit,
        "recentAudits": recent,
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }
    write_json(root / STATE_REL, new_state)
    append_jsonl(
        root / EVENTS_REL,
        {
            "eventType": "openclaw_workbench_capability_audit_recorded",
            "schemaVersion": AUDIT_SCHEMA_VERSION,
            "recordedAt": updated,
            "audit": audit,
            "authority": "read_only_capability_evidence_no_execution",
        },
    )
    return new_state


def surface_payload(base_deck: dict[str, Any] | None = None) -> dict[str, Any]:
    base = as_dict(base_deck)
    workspace = Path(coerce_text(base.get("workspace") or base.get("workspaceRoot")) or WORKSPACE_ROOT)
    state = load_state(workspace)
    audit = as_dict(state.get("latestAudit"))
    payload = {
        "surfaceId": AUDIT_SURFACE_ID,
        "available": bool(audit),
        "freshnessClass": "latest_openclaw_workbench_capability_audit" if audit else "missing",
        "sourceStateRefs": [str(STATE_REL), str(EVENTS_REL)],
        "summary": (
            f"Latest WB-004 audit status={audit.get('status')} sandboxMode="
            f"{as_dict(as_dict(audit.get('openclaw')).get('sandboxExplain')).get('mode')}."
            if audit
            else "No WB-004 capability audit has been recorded."
        ),
        "latestAudit": audit,
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WB-004 OpenClaw workbench capability audit")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    run.add_argument("--owned-repo", default=r"C:\Users\Ceausexu\ME-ANNA\owned-repo")
    run.add_argument("--gh-config-dir", default=r"C:\Users\Ceausexu\ME-ANNA\gh-config")
    surface = sub.add_parser("surface")
    surface.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    if args.command == "run":
        root = Path(args.workspace)
        audit = run_capability_audit(
            workspace=root,
            owned_repo=Path(args.owned_repo),
            gh_config_dir=Path(args.gh_config_dir) if args.gh_config_dir else None,
        )
        persist_audit(root, audit)
        print(json.dumps({"status": audit.get("status"), "audit": audit, "statePath": str(STATE_REL)}, ensure_ascii=True, indent=2, sort_keys=True))
        return 0 if audit.get("status") == "PASS" else 1
    print(json.dumps(surface_payload({"workspace": args.workspace}), ensure_ascii=True, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
