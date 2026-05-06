#!/usr/bin/env python3
"""Focused proof for WB-004 OpenClaw workbench capability audit."""

from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_openclaw_workbench_capability_audit as audit_mod


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def fake_runner(name, cmd, **kwargs):
    stdout = ""
    stderr = ""
    code = 0
    if name == "openclawVersion":
        stdout = "OpenClaw 2026.3.23-2 (7ffe7e4)\n"
    elif name == "openclawSandboxExplain":
        stdout = """Effective sandbox:
  agentId: main
  sessionKey: agent:main:main
  mainSessionKey: agent:main:main
  runtime: direct
  mode: off scope: agent perSession: false
  workspaceAccess: none workspaceRoot: C:\\Users\\Ceausexu\\.openclaw\\sandboxes

Sandbox tool policy:
  allow (default): exec, process, read, write, edit, apply_patch, image, sessions_list
  deny  (default): browser, canvas, nodes, cron, gateway, telegram

Elevated:
  enabled: true
  allowedByConfig: false
"""
    elif name == "openclawSandboxList":
        stdout = "No sandbox runtimes found.\nTotal: 0 (0 running)\n"
    elif name == "dockerVersion":
        stdout = "Docker version 29.4.1, build test\n"
    elif name == "dockerPs":
        stdout = "meanna-searxng|searxng/searxng:latest|Up 3 hours\n"
    elif name in {"ghAuthGlobal", "ghAuthIsolated"}:
        stdout = "github.com\n  - Logged in to github.com account me-a-na (GH_CONFIG_DIR)\n  - Token: gho_should_not_survive\n"
    elif name == "gitBranch":
        stdout = "codex/hermes-adaptation\n"
    elif name == "gitStatus":
        stdout = "## codex/hermes-adaptation...origin/codex/hermes-adaptation\n"
    elif name == "gitRemotes":
        stdout = "origin https://github.com/me-a-na/Me-Anna.git (fetch)\n"
    else:
        code = 1
        stderr = f"unknown command {name}"
    return {
        "name": name,
        "command": cmd,
        "startedAt": "2026-05-06T10:00:00Z",
        "completedAt": "2026-05-06T10:00:01Z",
        "returnCode": code,
        "timedOut": False,
        "stdout": audit_mod.redact_text(stdout),
        "stderr": audit_mod.redact_text(stderr),
        "ok": code == 0,
    }


def main() -> int:
    failures: list[str] = []
    root = pathlib.Path(tempfile.mkdtemp(prefix="wb004-audit-"))
    owned = root / "owned-repo"
    owned.mkdir()
    try:
        parsed = audit_mod.parse_sandbox_explain(fake_runner("openclawSandboxExplain", [])["stdout"])
        require(parsed.get("mode") == "off", f"expected mode off: {parsed}", failures)
        require(parsed.get("runtime") == "direct", f"expected direct runtime: {parsed}", failures)
        require(parsed.get("workspaceAccess") == "none", f"expected workspaceAccess none: {parsed}", failures)
        require(parsed.get("isHostExecution") is True, f"expected host execution flag: {parsed}", failures)
        require(parsed.get("isSandboxExecutionEnabled") is False, f"expected sandbox disabled: {parsed}", failures)
        require(set(audit_mod.EXPECTED_FILE_TOOLS).issubset(set(parsed.get("expectedFileToolsPresent", []))), f"expected file tools present: {parsed}", failures)

        audit = audit_mod.run_capability_audit(
            workspace=root,
            owned_repo=owned,
            gh_config_dir=root / "gh-config",
            runner=fake_runner,
        )
        require(audit.get("status") == "PASS", f"audit should pass with version/explain commands: {audit}", failures)
        require(audit.get("mutationsPerformed") == [], f"audit must be read-only: {audit}", failures)
        require(audit.get("serviceRestarted") is False, f"audit must not restart services: {audit}", failures)
        require(audit.get("telegramDeliveryAttempted") is False, f"audit must not deliver Telegram: {audit}", failures)
        require(audit.get("liveModelCallAttempted") is False, f"audit must not call model by default: {audit}", failures)
        gh_text = str(audit.get("githubAuth"))
        require("gho_should_not_survive" not in gh_text, "GitHub tokens must be redacted", failures)
        require("gh_token_redacted" in gh_text or "<redacted>" in gh_text, "redaction marker expected", failures)
        audit_mod.persist_audit(root, audit)
        surface = audit_mod.surface_payload({"workspace": str(root)})
        require(surface.get("available") is True, f"surface must open after persist: {surface}", failures)
        require("WB-004 audit" in surface.get("summary", ""), f"surface summary should name audit: {surface}", failures)
        if failures:
            print("FAIL openclaw_workbench_capability_audit_selftest")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS openclaw_workbench_capability_audit_selftest")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
