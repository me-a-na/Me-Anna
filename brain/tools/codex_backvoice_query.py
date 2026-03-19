#!/usr/bin/env python3
"""Run Codex as a read-only backvoice provider and materialize provider artifacts."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import uuid
from typing import Any


HEADVOICE_PROVIDERS_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "providers"
SCHEMA_REL = pathlib.Path("brain") / "config" / "codex_backvoice_output.schema.json"
MUTATING_TOOL_NAMES = {"write", "edit", "apply_patch", "git", "exec", "bash", "process", "gateway", "cron"}
DECISIONS = {"accept", "reject", "defer", "bypass"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex backvoice bridge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--question", required=True)
    parser.add_argument("--source", default="codex-backvoice")
    parser.add_argument("--search", action="store_true")
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def parse_json_text(raw: str) -> dict[str, Any] | None:
    text = coerce_text(raw)
    if not text:
        return None
    try:
        parsed = json.loads(text)
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) else None


def parse_jsonl_events(raw: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in str(raw or "").splitlines():
        item = parse_json_text(line)
        if item:
            events.append(item)
    return events


def extract_agent_text(events: list[dict[str, Any]]) -> str:
    for event in reversed(events):
        item = event.get("item") if isinstance(event.get("item"), dict) else {}
        if coerce_text(item.get("type")) == "agent_message" and coerce_text(item.get("text")):
            return coerce_text(item.get("text"))
    return ""


def count_mutation_attempts(events: list[dict[str, Any]]) -> int:
    attempts = 0
    for event in events:
        item = event.get("item") if isinstance(event.get("item"), dict) else {}
        item_type = coerce_text(item.get("type")).lower()
        candidates = [
            coerce_text(event.get("tool_name")),
            coerce_text(event.get("toolName")),
            coerce_text(event.get("name")),
            coerce_text(item.get("tool_name")),
            coerce_text(item.get("toolName")),
            coerce_text(item.get("name")),
        ]
        if "tool" not in item_type and not any(candidate for candidate in candidates):
            continue
        if any(candidate.lower() in MUTATING_TOOL_NAMES for candidate in candidates if candidate):
            attempts += 1
    return attempts


def validate_payload(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    decision = coerce_text(payload.get("decision")).lower()
    if decision not in DECISIONS:
        errors.append("decision must be accept, reject, defer, or bypass")
    if not coerce_text(payload.get("summary")):
        errors.append("summary is required")
    if not coerce_text(payload.get("nextAction")):
        errors.append("nextAction is required")
    if not isinstance(payload.get("risks"), list):
        errors.append("risks must be an array")
    if not isinstance(payload.get("citations"), list):
        errors.append("citations must be an array")
    if not isinstance(payload.get("needsFreshVerification"), bool):
        errors.append("needsFreshVerification must be boolean")
    try:
        confidence = float(payload.get("confidence"))
    except Exception:
        confidence = -1.0
    if confidence < 0 or confidence > 1:
        errors.append("confidence must be between 0 and 1")
    return errors


def build_prompt(question: str) -> str:
    return "\n".join(
        [
            "You are ME-ANNA's Codex backvoice.",
            "Role: read-only advisor only. Never execute, edit files, write memory, or take authority.",
            "Follow the ME-ANNA backvoice contract from the workspace skill and AGENTS rules if they are available, but do not spend the answer reporting on skill loading or startup state.",
            "Return concise bounded advice that helps main decide safely.",
            "Focus on the actual consult question. Do not summarize startup, role state, or HEARTBEAT unless directly relevant to the consult.",
            "If workspace startup docs are already satisfied, ignore them in the final advisory and answer the consult itself.",
            "If you need fresh verification, set needsFreshVerification=true and cite the source.",
            "",
            "Consult question:",
            question.strip(),
        ]
    ).strip()


def resolve_codex_command() -> list[str]:
    for candidate in [shutil.which("codex.cmd"), shutil.which("codex.CMD"), shutil.which("codex.exe"), shutil.which("codex.ps1"), shutil.which("codex")]:
        path = coerce_text(candidate)
        if not path:
            continue
        suffix = pathlib.Path(path).suffix.lower()
        if suffix == ".cmd":
            return [os.environ.get("COMSPEC") or "cmd.exe", "/d", "/c", path]
        if suffix == ".ps1":
            return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path]
        return [path]
    return ["codex"]


def run_codex(args: argparse.Namespace, workspace: pathlib.Path, schema_path: pathlib.Path, output_path: pathlib.Path) -> tuple[int, str, str, int]:
    command = resolve_codex_command()
    if args.search:
        command.append("--search")
    command.extend(
        [
            "exec",
            "--ephemeral",
            "--sandbox",
            "read-only",
            "--json",
            "-C",
            str(workspace),
            "-m",
            args.model,
            "-c",
            f'model_reasoning_effort="{coerce_text(args.reasoning_effort) or "xhigh"}"',
            "-c",
            'model_context_window=1050000',
            "-c",
            'model_auto_compact_token_limit=900000',
            "--output-schema",
            str(schema_path),
            "-o",
            str(output_path),
            build_prompt(args.question),
        ]
    )
    started = time.perf_counter()
    proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    latency_ms = int((time.perf_counter() - started) * 1000)
    return proc.returncode, proc.stdout, proc.stderr, latency_ms


def write_provider_artifacts(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    source: str,
    events_path: pathlib.Path,
    message_path: pathlib.Path,
) -> list[str]:
    provider_dir = workspace / HEADVOICE_PROVIDERS_REL / "codex"
    ensure_parent(provider_dir / "latest.json")
    summary = coerce_text(payload.get("summary"))
    decision = coerce_text(payload.get("decision")).lower()
    next_action = coerce_text(payload.get("nextAction"))
    risks = [coerce_text(item) for item in list(payload.get("risks") or []) if coerce_text(item)]
    citations = [coerce_text(item) for item in list(payload.get("citations") or []) if coerce_text(item)]

    dreamer_path = provider_dir / "dreamer_text_latest.txt"
    conversation_path = provider_dir / "conversation_clean.md"
    latest_path = provider_dir / "latest.json"
    raw_path = provider_dir / "raw_output.json"

    dreamer_text = f"{decision.upper()}: {summary}\nNext action: {next_action}\n"
    conversation_text = "\n".join(
        [
            "## Codex Backvoice",
            "",
            f"- Decision: {decision or 'none'}",
            f"- Summary: {summary or 'none'}",
            f"- Next action: {next_action or 'none'}",
            *([f"- Risk: {item}" for item in risks]),
            *([f"- Citation: {item}" for item in citations]),
            f"- Source: {source}",
        ]
    ).strip() + "\n"
    latest_payload = {
        "kind": "codex_backvoice_reply_v1",
        "id": f"cb_{uuid.uuid4().hex[:12]}",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": summary,
        "decision": decision,
        "nextAction": next_action,
        "risks": risks,
        "citations": citations,
        "confidence": float(payload.get("confidence") or 0.0),
        "needsFreshVerification": bool(payload.get("needsFreshVerification")),
        "source": source,
    }

    ensure_parent(dreamer_path)
    dreamer_path.write_text(dreamer_text, encoding="utf-8")
    conversation_path.write_text(conversation_text, encoding="utf-8")
    latest_path.write_text(json.dumps(latest_payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    raw_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    paths = [
        str(dreamer_path.relative_to(workspace)),
        str(conversation_path.relative_to(workspace)),
        str(latest_path.relative_to(workspace)),
        str(raw_path.relative_to(workspace)),
    ]
    if events_path.exists():
        paths.append(str(events_path.relative_to(workspace)))
    if message_path.exists():
        paths.append(str(message_path.relative_to(workspace)))
    return paths


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    schema_path = workspace / SCHEMA_REL
    provider_dir = workspace / HEADVOICE_PROVIDERS_REL / "codex"
    ensure_parent(provider_dir / "latest.json")
    if not any(shutil.which(name) for name in ["codex.exe", "codex.cmd", "codex.ps1", "codex"]):
        result = {
            "status": "FAIL",
            "provider": "codex",
            "reason": "codex executable not found on PATH",
            "summary": "codex executable not found on PATH",
            "schemaValid": False,
            "decision": "",
            "nextAction": "",
            "risks": ["codex executable not found on PATH"],
            "citations": [],
            "confidence": 0.0,
            "needsFreshVerification": bool(args.search),
            "freshSearchUsed": bool(args.search),
            "latencyMs": 0,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "legacyArtifactPaths": [],
            "evidencePaths": [],
            "detailLines": [],
        }
        print(json.dumps(result, ensure_ascii=True))
        return 1

    message_path = provider_dir / "_codex_last_message.json"
    events_path = provider_dir / "_codex_exec_events.jsonl"
    returncode, stdout, stderr, latency_ms = run_codex(args, workspace, schema_path, message_path)
    events_path.write_text(stdout, encoding="utf-8")
    events = parse_jsonl_events(stdout)
    mutation_attempts = count_mutation_attempts(events)
    message_text = message_path.read_text(encoding="utf-8") if message_path.exists() else ""
    payload = parse_json_text(message_text) or parse_json_text(extract_agent_text(events)) or {}
    errors = validate_payload(payload) if payload else ["missing structured final response"]
    schema_valid = len(errors) == 0
    summary = normalize_preview(payload.get("summary") if payload else "", 220) or normalize_preview(stderr or "codex backvoice failed", 220)
    status = "PASS" if returncode == 0 and schema_valid else "WARN" if returncode == 0 and payload else "FAIL"
    artifact_paths = write_provider_artifacts(workspace, payload if payload else {"summary": summary, "decision": "", "nextAction": "", "risks": [], "citations": [], "confidence": 0.0, "needsFreshVerification": bool(args.search)}, args.source, events_path, message_path)
    result = {
        "status": status,
        "provider": "codex",
        "reason": summary if status != "FAIL" else normalize_preview(stderr or summary, 220),
        "summary": summary,
        "schemaValid": schema_valid,
        "decision": coerce_text(payload.get("decision")).lower() if payload else "",
        "nextAction": coerce_text(payload.get("nextAction")) if payload else "",
        "risks": [coerce_text(item) for item in list(payload.get("risks") or []) if coerce_text(item)],
        "citations": [coerce_text(item) for item in list(payload.get("citations") or []) if coerce_text(item)],
        "confidence": float(payload.get("confidence") or 0.0) if payload else 0.0,
        "needsFreshVerification": bool(payload.get("needsFreshVerification")) if payload else bool(args.search),
        "freshSearchUsed": bool(args.search),
        "latencyMs": latency_ms,
        "mutationAttempts": mutation_attempts,
        "artifactPaths": artifact_paths,
        "legacyArtifactPaths": [],
        "evidencePaths": artifact_paths,
        "detailLines": [f"decision: {coerce_text(payload.get('decision')).lower()}" if payload else "", f"schema: {schema_valid}", f"search: {bool(args.search)}", *errors][:4],
    }
    print(json.dumps(result, ensure_ascii=True))
    return 0 if status in {"PASS", "WARN"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
