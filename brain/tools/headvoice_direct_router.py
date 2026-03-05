#!/usr/bin/env python3
"""Script-only headvoice router: tick -> direct-send backvoice -> finalize.

Designed to run from Windows Task Scheduler every N minutes without using cron agentTurn.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headvoice direct router")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--profile", default="fastlane")
    parser.add_argument("--session-id", default="dreamer-headvoice")
    parser.add_argument("--idle-minutes", type=int, default=60)
    parser.add_argument("--cooldown-minutes", type=int, default=60)
    parser.add_argument("--default-roundtrip-budget", type=int, default=2)
    parser.add_argument("--agent-timeout", type=int, default=240)
    parser.add_argument("--tick-timeout", type=int, default=90)
    parser.add_argument("--finalize-timeout", type=int, default=90)
    parser.add_argument("--openclaw-cmd", default="openclaw.cmd")
    parser.add_argument("--source", default="headvoice-direct-router")
    return parser.parse_args()


def parse_json_output(raw: str) -> dict[str, Any] | None:
    text = str(raw or "").strip()
    if not text:
        return None

    candidates: list[str] = [text]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    candidates.extend(reversed(lines))

    for candidate in candidates:
        if not candidate.startswith("{"):
            continue
        try:
            parsed = json.loads(candidate)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def run_cmd(command: list[str], *, cwd: Path, timeout: int) -> dict[str, Any]:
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


def build_backvoice_prompt(*, mode: str, dispatch: dict[str, Any], source: str) -> str:
    query = dispatch.get("query") if isinstance(dispatch.get("query"), dict) else {}
    priority = str(query.get("priority") or "normal").strip().lower()
    interrupt_current = bool(query.get("interrupt_current"))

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
                "Return ONLY plain advisory text (no markdown), <= 700 chars.",
                "No tool calls. No file writes.",
            ]
        )

    idle_minutes = dispatch.get("idleMinutes")
    user_preview = str(dispatch.get("userPreview") or "").strip()
    return " || ".join(
        [
            "You are the persistent DREAMER context for ME-ANNA.",
            "Idle-trigger reflection request.",
            f"source={source}",
            f"dispatch_id={dispatch.get('dispatch_id', '')}",
            f"idle_minutes={idle_minutes}",
            f"user_preview={user_preview}",
            "Return ONLY plain advisory text (no markdown), <= 1000 chars.",
            "No tool calls. No file writes.",
        ]
    )


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    tools_dir = workspace / "brain" / "tools"
    headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"
    text_file = headvoice_dir / "dreamer_text_latest.txt"
    router_log = headvoice_dir / "script-router-log.jsonl"

    tick_script = tools_dir / "headvoice_dreamer_tick.py"
    finalize_script = tools_dir / "headvoice_dreamer_finalize.py"

    tick_cmd = [
        sys.executable,
        str(tick_script),
        "--workspace",
        str(workspace),
        "--profile",
        str(args.profile),
        "--idle-minutes",
        str(max(1, int(args.idle_minutes))),
        "--cooldown-minutes",
        str(max(1, int(args.cooldown_minutes))),
        "--default-roundtrip-budget",
        str(max(1, int(args.default_roundtrip_budget))),
    ]

    tick_run = run_cmd(tick_cmd, cwd=workspace, timeout=max(15, int(args.tick_timeout)))
    tick_json = parse_json_output(tick_run.get("stdout", "")) if tick_run.get("ok") else None

    if not tick_json:
        out = {
            "status": "FAIL",
            "stage": "tick",
            "error": (tick_run.get("stderr") or tick_run.get("stdout") or "tick failed")[:600],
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
            "note": "no dispatch",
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
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 2

    prompt = build_backvoice_prompt(mode=mode, dispatch=dispatch, source=str(args.source))
    agent_cmd = [
        str(args.openclaw_cmd),
        "--profile",
        str(args.profile),
        "agent",
        "--session-id",
        str(args.session_id),
        "--message",
        prompt,
        "--timeout",
        str(max(30, int(args.agent_timeout))),
        "--json",
    ]

    agent_run = run_cmd(agent_cmd, cwd=workspace, timeout=max(45, int(args.agent_timeout) + 20))
    agent_json = parse_json_output(agent_run.get("stdout", "")) if agent_run.get("ok") else None

    if not agent_json:
        out = {
            "status": "RETRY",
            "stage": "direct_send",
            "mode": mode,
            "reason": reason,
            "dispatchId": str(dispatch.get("dispatch_id") or ""),
            "queuedForRetry": True,
            "error": (agent_run.get("stderr") or agent_run.get("stdout") or "direct send failed")[:700],
        }
        append_jsonl(router_log, {"at": now_iso(), **out})
        print(json.dumps(out, ensure_ascii=True))
        return 0

    advisory_text = extract_agent_text(agent_json)
    if not advisory_text:
        out = {
            "status": "RETRY",
            "stage": "direct_send",
            "mode": mode,
            "reason": reason,
            "dispatchId": str(dispatch.get("dispatch_id") or ""),
            "queuedForRetry": True,
            "error": "empty advisory text",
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
        "sessionId": str(args.session_id),
        "routerLogPath": str(router_log),
    }
    append_jsonl(router_log, {"at": now_iso(), **out})
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
