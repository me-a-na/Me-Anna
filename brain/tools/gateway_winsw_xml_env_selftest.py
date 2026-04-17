#!/usr/bin/env python3
"""WinSW gateway XML env-hygiene regression selftest."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_text(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def ps_single_quote(value: pathlib.Path | str) -> str:
    return str(value).replace("'", "''")


def run_render(script_path: pathlib.Path, workspace: pathlib.Path, env_var_name: str, gateway_cmd_path: pathlib.Path, xml_path: pathlib.Path) -> str:
    env_command = f"$env:{env_var_name}='{ps_single_quote(gateway_cmd_path)}'; "
    command = (
        "& { "
        + env_command
        + f". '{ps_single_quote(script_path)}' -Action status -WorkspaceRoot '{ps_single_quote(workspace)}' | Out-Null; "
        + "Render-WinSWConfig | Out-Null; "
        + f"Get-Content -LiteralPath '{ps_single_quote(xml_path)}' -Raw "
        + "}"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr or proc.stdout or f"powershell failed: {proc.returncode}")
    return proc.stdout


def main() -> int:
    failures: list[str] = []
    workspace_root = pathlib.Path(__file__).resolve().parents[2]
    tools_dir = workspace_root / "brain" / "tools"
    temp_root = pathlib.Path(tempfile.mkdtemp(prefix="gateway-winsw-xml-"))
    try:
        main_workspace = temp_root / "main-workspace"
        backvoice_workspace = temp_root / "backvoice-workspace"

        main_gateway_cmd = temp_root / "main-home" / "gateway.cmd"
        write_text(
            main_gateway_cmd,
            "\n".join(
                [
                    "@echo off",
                    'set "OPENCLAW_PROFILE=fastlane"',
                    'set "OPENCLAW_GATEWAY_PORT=18790"',
                    'set "OPENCLAW_WINDOWS_TASK_NAME=OpenClaw Gateway (fastlane)"',
                    'set "OPENCLAW_SERVICE_MARKER=openclaw"',
                    'set "OPENCLAW_SYSTEMD_UNIT=openclaw-gateway-fastlane.service"',
                    '"C:\\Program Files\\nodejs\\node.exe" C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18790',
                ]
            )
            + "\n",
        )
        write_text(
            main_workspace / "brain" / "config" / "windows_service_templates" / "me-anna-main-gateway-winsw.xml.template",
            "\n".join(
                [
                    "<service>",
                    "  <id>{{SERVICE_ID}}</id>",
                    "  <name>{{SERVICE_NAME}}</name>",
                    "  <serviceaccount>",
                    "    <domain>{{SERVICE_DOMAIN}}</domain>",
                    "    <user>{{SERVICE_USER}}</user>",
                    "    {{SERVICE_PASSWORD_BLOCK}}",
                    "  </serviceaccount>",
                    "  <executable>{{GATEWAY_EXE}}</executable>",
                    "  <arguments>{{GATEWAY_ARGS}}</arguments>",
                    "  <workingdirectory>{{WORKSPACE_ROOT}}</workingdirectory>",
                    "  <logpath>{{LOG_DIR}}</logpath>",
                    "  <env name=\"MAIN_RUNTIME_ROOT\" value=\"{{MAIN_RUNTIME_ROOT}}\" />",
                    "{{GATEWAY_ENV_BLOCKS}}",
                    "</service>",
                ]
            )
            + "\n",
        )
        main_xml = main_workspace / "brain" / "_state" / "lifecycle" / "winsw" / "main-gateway" / "MEAnnaMainGateway.xml"
        main_rendered = run_render(
            tools_dir / "main-gateway-winsw.ps1",
            main_workspace,
            "ME_ANNA_MAIN_GATEWAY_CMD_PATH",
            main_gateway_cmd,
            main_xml,
        )
        expect("OPENCLAW_WINDOWS_TASK_NAME" not in main_rendered, "main WinSW XML must not carry OPENCLAW_WINDOWS_TASK_NAME", failures)
        expect("OPENCLAW_SERVICE_MARKER" not in main_rendered, "main WinSW XML must not carry OPENCLAW_SERVICE_MARKER", failures)
        expect("OPENCLAW_SYSTEMD_UNIT" not in main_rendered, "main WinSW XML must not carry OPENCLAW_SYSTEMD_UNIT", failures)
        expect("node.exe" in main_rendered and "index.js gateway --port 18790" in main_rendered, "main WinSW XML must preserve direct node launch", failures)

        backvoice_gateway_cmd = temp_root / "backvoice-home" / "gateway.cmd"
        write_text(
            backvoice_gateway_cmd,
            "\n".join(
                [
                    "@echo off",
                    'set "OPENCLAW_PROFILE=fastlane-backvoice"',
                    'set "OPENCLAW_GATEWAY_PORT=18789"',
                    'set "OPENCLAW_WINDOWS_TASK_NAME=OpenClaw Backvoice Gateway (fastlane)"',
                    'set "OPENCLAW_SERVICE_MARKER=openclaw"',
                    'set "OPENCLAW_SYSTEMD_UNIT=openclaw-backvoice-gateway-fastlane.service"',
                    '"C:\\Program Files\\nodejs\\node.exe" C:\\Users\\Ceausexu\\AppData\\Roaming\\npm\\node_modules\\openclaw\\dist\\index.js gateway --port 18789',
                ]
            )
            + "\n",
        )
        write_text(
            backvoice_workspace / "brain" / "config" / "windows_service_templates" / "me-anna-backvoice-gateway-winsw.xml.template",
            "\n".join(
                [
                    "<service>",
                    "  <id>{{SERVICE_ID}}</id>",
                    "  <name>{{SERVICE_NAME}}</name>",
                    "  <serviceaccount>",
                    "    <domain>{{SERVICE_DOMAIN}}</domain>",
                    "    <user>{{SERVICE_USER}}</user>",
                    "    {{SERVICE_PASSWORD_BLOCK}}",
                    "  </serviceaccount>",
                    "  <executable>{{GATEWAY_EXE}}</executable>",
                    "  <arguments>{{GATEWAY_ARGS}}</arguments>",
                    "  <workingdirectory>{{WORKSPACE_ROOT}}</workingdirectory>",
                    "  <logpath>{{LOG_DIR}}</logpath>",
                    "  <env name=\"BACKVOICE_RUNTIME_ROOT\" value=\"{{BACKVOICE_RUNTIME_ROOT}}\" />",
                    "{{GATEWAY_ENV_BLOCKS}}",
                    "</service>",
                ]
            )
            + "\n",
        )
        backvoice_xml = backvoice_workspace / "brain" / "_state" / "lifecycle" / "winsw" / "backvoice-gateway" / "MEAnnaBackvoiceGateway.xml"
        backvoice_rendered = run_render(
            tools_dir / "backvoice-gateway-winsw.ps1",
            backvoice_workspace,
            "ME_ANNA_BACKVOICE_GATEWAY_CMD_PATH",
            backvoice_gateway_cmd,
            backvoice_xml,
        )
        expect("OPENCLAW_WINDOWS_TASK_NAME" not in backvoice_rendered, "backvoice WinSW XML must not carry OPENCLAW_WINDOWS_TASK_NAME", failures)
        expect("OPENCLAW_SERVICE_MARKER" not in backvoice_rendered, "backvoice WinSW XML must not carry OPENCLAW_SERVICE_MARKER", failures)
        expect("OPENCLAW_SYSTEMD_UNIT" not in backvoice_rendered, "backvoice WinSW XML must not carry OPENCLAW_SYSTEMD_UNIT", failures)
        expect("node.exe" in backvoice_rendered and "index.js gateway --port 18789" in backvoice_rendered, "backvoice WinSW XML must preserve direct node launch", failures)
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS gateway_winsw_xml_env_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
