#!/usr/bin/env python3
"""Run a local full-turn proof flow through cmd_turn_start + cmd_turn_end."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from typing import Any

import me_anna_ctl_core as core

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
        except Exception:
            pass


def _emit_json(payload: dict[str, Any]) -> None:
    """Keep proof output readable in Windows CP1252 log windows."""
    print(json.dumps(payload, ensure_ascii=True, indent=2))


def _call_with_payload(func, payload: dict[str, Any], *, workspace: pathlib.Path) -> dict[str, Any]:
    original = core.parse_json_stdin
    effective_payload = dict(payload if isinstance(payload, dict) else {})
    core.parse_json_stdin = lambda: effective_payload
    try:
        return func(argparse.Namespace(workspace=str(workspace)))
    finally:
        core.parse_json_stdin = original


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ME-ANNA local full-turn proof harness")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--session-key", required=True)
    parser.add_argument("--turn-id", default="")
    parser.add_argument("--source-surface", default="cli")
    parser.add_argument("--source-message-id", default="")
    parser.add_argument("--source-message-timestamp", default="")
    parser.add_argument("--reply-target", default="")
    parser.add_argument("--assistant-text", default="")
    parser.add_argument("--use-openclaw-main", action="store_true")
    parser.add_argument("--thinking", default="xhigh")
    parser.add_argument("--timeout-seconds", type=int, default=180)
    return parser.parse_args()


def _openclaw_main_answer(
    workspace: pathlib.Path,
    *,
    prompt: str,
    rendered_context: str,
    thinking: str,
    timeout_seconds: int,
) -> tuple[bool, str, str]:
    cli_path = pathlib.Path.home() / "AppData" / "Roaming" / "npm" / "openclaw.cmd"
    if not cli_path.exists():
        return False, "", "openclaw.cmd is missing"
    message_parts = []
    context_text = core.coerce_text(rendered_context)
    if context_text:
        message_parts.append("Controller context:")
        message_parts.append(context_text)
    message_parts.append("Operator prompt:")
    message_parts.append(core.coerce_text(prompt))
    message_parts.append("Answer directly and obey the controller context.")
    message = "\n\n".join(part for part in message_parts if core.coerce_text(part))
    proc = subprocess.run(
        [
            str(cli_path),
            "--profile",
            "fastlane",
            "agent",
            "--agent",
            "main",
            "--message",
            message,
            "--thinking",
            "xhigh",
        ],
        cwd=str(workspace),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=max(30, int(timeout_seconds)),
        check=False,
    )
    stdout = core.coerce_text(proc.stdout)
    stderr = core.coerce_text(proc.stderr)
    if proc.returncode != 0 or not stdout:
        return False, stdout, stderr or f"openclaw main returned code {proc.returncode}"
    return True, stdout, ""


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    turn_id = core.coerce_text(args.turn_id)
    start_result: dict[str, Any]
    if turn_id:
        start_result = {
            "status": "SKIP",
            "reason": "turn_start_skipped_existing_turn_id",
            "turnId": turn_id,
            "sessionKey": core.coerce_text(args.session_key),
            "mainVisibleHandoff": {},
            "mainRequestAttribution": {},
            "transportSessionEvidence": {},
            "transportSessionPolicy": {},
            "context": "",
            "directReplyText": "",
            "controllerReplyOnly": "",
        }
    else:
        start_payload = {
            "prompt": core.coerce_text(args.prompt),
            "sessionKey": core.coerce_text(args.session_key),
            "sourceSurface": core.coerce_text(args.source_surface) or "cli",
            "sourceMessageId": core.coerce_text(args.source_message_id),
            "sourceMessageTimestamp": core.coerce_text(args.source_message_timestamp),
            "replyTarget": core.coerce_text(args.reply_target),
        }
        start_result = _call_with_payload(core.cmd_turn_start, start_payload, workspace=workspace)
        turn_id = core.coerce_text(start_result.get("turnId"))
    committed_contract = (
        start_result.get("finalVisibleOutputSourceContract")
        if isinstance(start_result.get("finalVisibleOutputSourceContract"), dict)
        else {}
    )
    assistant_text = (
        core.coerce_text(args.assistant_text)
        or core.coerce_text(committed_contract.get("text"))
        or core.coerce_text(start_result.get("directReplyText"))
        or core.coerce_text(start_result.get("controllerReplyOnly"))
    )
    assistant_source = "override" if core.coerce_text(args.assistant_text) else "controller_direct" if assistant_text else ""
    main_call: dict[str, Any] = {}
    if not assistant_text and bool(args.use_openclaw_main):
        ok, output_text, error_text = _openclaw_main_answer(
            workspace,
            prompt=core.coerce_text(args.prompt),
            rendered_context=core.coerce_text(start_result.get("context")),
            thinking=core.coerce_text(args.thinking),
            timeout_seconds=max(30, int(args.timeout_seconds)),
        )
        main_call = {
            "used": True,
            "ok": ok,
            "error": error_text,
            "outputPreview": core.normalize_preview(output_text, 400),
        }
        if ok:
            assistant_text = core.coerce_text(output_text)
            assistant_source = "openclaw_main"
    if not turn_id:
        _emit_json(
            {
                "status": "FAIL",
                "reason": "turn_start_missing_turn_id",
                "turnStart": start_result,
            }
        )
        return 1
    if not assistant_text:
        _emit_json(
            {
                "status": "FAIL",
                "reason": "assistant_text_required_for_turn_end",
                "turnStart": start_result,
                "mainCall": main_call,
            }
        )
        return 1
    end_payload = {
        "turnId": turn_id,
        "sessionKey": core.coerce_text(args.session_key),
        "success": True,
        "prompt": core.coerce_text(args.prompt),
        "assistantText": assistant_text,
        "toolNames": [],
        "dispatches": [],
        "callMetadata": {
            "mainVisibleHandoff": start_result.get("mainVisibleHandoff") if isinstance(start_result.get("mainVisibleHandoff"), dict) else {},
            "requestId": core.coerce_text(((start_result.get("mainRequestAttribution") or {}) if isinstance(start_result.get("mainRequestAttribution"), dict) else {}).get("requestId")),
            "traceId": core.coerce_text(((start_result.get("mainRequestAttribution") or {}) if isinstance(start_result.get("mainRequestAttribution"), dict) else {}).get("traceId")),
            "transportSessionId": core.coerce_text(((start_result.get("transportSessionEvidence") or {}) if isinstance(start_result.get("transportSessionEvidence"), dict) else {}).get("transportSessionId")),
            "transportSessionAction": core.coerce_text(((start_result.get("transportSessionPolicy") or {}) if isinstance(start_result.get("transportSessionPolicy"), dict) else {}).get("sessionMode")),
        },
    }
    end_result = _call_with_payload(core.cmd_turn_end, end_payload, workspace=workspace)
    turn_state_result = _call_with_payload(core.cmd_turn_state, {"turnId": turn_id}, workspace=workspace)
    debug_context_result = _call_with_payload(core.cmd_debug_context, {"turnId": turn_id}, workspace=workspace)
    output = {
        "status": "PASS" if core.coerce_text(end_result.get("status")).upper() == "PASS" else "FAIL",
        "turnId": turn_id,
        "assistantTextSource": assistant_source,
        "turnStart": start_result,
        "turnEnd": end_result,
        "turnState": turn_state_result.get("turnState") if isinstance(turn_state_result.get("turnState"), dict) else {},
        "debugContext": debug_context_result.get("debugContext") if isinstance(debug_context_result.get("debugContext"), dict) else {},
        "mainCall": main_call,
    }
    _emit_json(output)
    return 0 if output["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
