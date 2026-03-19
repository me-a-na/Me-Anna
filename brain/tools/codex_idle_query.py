#!/usr/bin/env python3
"""Run Codex as a read-only idle cognition provider for dream and curiosity cycles."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import time
import uuid
from typing import Any


HEADVOICE_PROVIDERS_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "providers"
SCHEMA_REL = pathlib.Path("brain") / "config" / "codex_idle_output.schema.json"
MUTATING_TOOL_NAMES = {"write", "edit", "apply_patch", "git", "exec", "bash", "process", "gateway", "cron"}
MODES = {"dream", "curiosity"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex idle cognition bridge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--mode", choices=sorted(MODES), required=True)
    parser.add_argument("--brief", required=True)
    parser.add_argument("--source", default="codex-idle")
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


def validate_payload(payload: dict[str, Any], mode: str) -> list[str]:
    errors: list[str] = []
    if coerce_text(payload.get("mode")).lower() != mode:
        errors.append("mode does not match request")
    if not coerce_text(payload.get("title")):
        errors.append("title is required")
    if not coerce_text(payload.get("summary")):
        errors.append("summary is required")
    if not isinstance(payload.get("questions"), list):
        errors.append("questions must be an array")
    if not isinstance(payload.get("insights"), list):
        errors.append("insights must be an array")
    if not isinstance(payload.get("suggestedCommitments"), list):
        errors.append("suggestedCommitments must be an array")
    if not coerce_text(payload.get("suggestedNextAction")):
        errors.append("suggestedNextAction is required")
    if not isinstance(payload.get("needsFreshVerification"), bool):
        errors.append("needsFreshVerification must be boolean")
    if not isinstance(payload.get("citations"), list):
        errors.append("citations must be an array")
    try:
        significance = float(payload.get("significance"))
    except Exception:
        significance = -1.0
    if significance < 0 or significance > 1:
        errors.append("significance must be between 0 and 1")
    origin_class = coerce_text(payload.get("originClass")).lower()
    if origin_class and origin_class not in {"blind_spot", "uncertainty", "contradiction", "novelty"}:
        errors.append("originClass must be blind_spot, uncertainty, contradiction, or novelty")
    target_domain = coerce_text(payload.get("targetDomain")).lower()
    if target_domain and target_domain not in {"self", "runtime", "workspace", "operator", "world_local"}:
        errors.append("targetDomain must be self, runtime, workspace, operator, or world_local")
    outward_facing = payload.get("outwardFacing")
    if outward_facing is not None and not isinstance(outward_facing, bool):
        errors.append("outwardFacing must be boolean when provided")
    return errors


def build_prompt(mode: str, brief: str) -> str:
    mode_line = "Dream mode: connect distant themes, reflect on operator + ME-ANNA trajectory, and surface meaningful tensions or possibilities." if mode == "dream" else "Curiosity mode: identify missing questions, unknowns, or next probes that would improve coherence."
    return "\n".join(
        [
            f"You are ME-ANNA's Codex idle cognition organ in {mode} mode.",
            "Use $me-anna-idle-cognition if it is available in the workspace or CODEX_HOME.",
            "Role: read-only reflective advisor only. Never execute, edit files, write durable memory, or take authority.",
            mode_line,
            "Stay local-first unless the brief explicitly requires current or latest verification.",
            "Return structured output only; do not spend the response talking about startup, skills, or session state.",
            "",
            "Cycle brief:",
            brief.strip(),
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
            build_prompt(args.mode, args.brief),
        ]
    )
    started = time.perf_counter()
    proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    latency_ms = int((time.perf_counter() - started) * 1000)
    return proc.returncode, proc.stdout, proc.stderr, latency_ms


def write_provider_artifacts(
    workspace: pathlib.Path,
    mode: str,
    payload: dict[str, Any],
    source: str,
    events_path: pathlib.Path,
    message_path: pathlib.Path,
) -> list[str]:
    provider_dir = workspace / HEADVOICE_PROVIDERS_REL / "codex-idle" / mode
    ensure_parent(provider_dir / "latest.json")
    latest_path = provider_dir / "latest.json"
    raw_path = provider_dir / "raw_output.json"
    text_path = provider_dir / "reflection_latest.md"
    latest_payload = {
        "kind": f"codex_idle_{mode}_v1",
        "id": f"ci_{uuid.uuid4().hex[:12]}",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mode": mode,
        "title": coerce_text(payload.get("title")),
        "summary": coerce_text(payload.get("summary")),
        "significance": float(payload.get("significance") or 0.0),
        "source": source,
    }
    reflection_text = "\n".join(
        [
            f"# {coerce_text(payload.get('title')) or mode.title()}",
            "",
            coerce_text(payload.get("summary")) or "No summary.",
            "",
            "## Questions",
            *([f"- {coerce_text(item)}" for item in list(payload.get("questions") or []) if coerce_text(item)] or ["- none"]),
            "",
            "## Insights",
            *([f"- {coerce_text(item)}" for item in list(payload.get("insights") or []) if coerce_text(item)] or ["- none"]),
            "",
        ]
    )
    latest_path.write_text(json.dumps(latest_payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    raw_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    text_path.write_text(reflection_text, encoding="utf-8")
    paths = [
        str(latest_path.relative_to(workspace)),
        str(raw_path.relative_to(workspace)),
        str(text_path.relative_to(workspace)),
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
    provider_dir = workspace / HEADVOICE_PROVIDERS_REL / "codex-idle" / args.mode
    ensure_parent(provider_dir / "latest.json")
    if not any(shutil.which(name) for name in ["codex.exe", "codex.cmd", "codex.ps1", "codex"]):
        result = {
            "status": "FAIL",
            "provider": "codex-idle",
            "mode": args.mode,
            "reason": "codex executable not found on PATH",
            "summary": "codex executable not found on PATH",
            "schemaValid": False,
            "title": "",
            "questions": [],
            "insights": [],
            "suggestedCommitments": [],
            "suggestedNextAction": "",
            "significance": 0.0,
            "needsFreshVerification": bool(args.search),
            "freshSearchUsed": bool(args.search),
            "citations": [],
            "latencyMs": 0,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "evidencePaths": [],
            "originClass": "",
            "targetDomain": "",
            "outwardFacing": False,
            "suggestedProbe": "",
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
    errors = validate_payload(payload, args.mode) if payload else ["missing structured final response"]
    schema_valid = len(errors) == 0
    summary = normalize_preview(payload.get("summary") if payload else "", 220) or normalize_preview(stderr or "codex idle query failed", 220)
    status = "PASS" if returncode == 0 and schema_valid else "WARN" if returncode == 0 and payload else "FAIL"
    artifact_paths = write_provider_artifacts(
        workspace,
        args.mode,
        payload if payload else {
            "mode": args.mode,
            "title": args.mode.title(),
            "summary": summary,
            "questions": [],
            "insights": [],
            "suggestedCommitments": [],
            "suggestedNextAction": "",
            "significance": 0.0,
            "needsFreshVerification": bool(args.search),
            "citations": [],
        },
        args.source,
        events_path,
        message_path,
    )
    result = {
        "status": status,
        "provider": "codex-idle",
        "mode": args.mode,
        "reason": summary if status != "FAIL" else normalize_preview(stderr or summary, 220),
        "title": coerce_text(payload.get("title")) if payload else "",
        "summary": summary,
        "schemaValid": schema_valid,
        "questions": [coerce_text(item) for item in list(payload.get("questions") or []) if coerce_text(item)],
        "insights": [coerce_text(item) for item in list(payload.get("insights") or []) if coerce_text(item)],
        "suggestedCommitments": payload.get("suggestedCommitments") if isinstance(payload.get("suggestedCommitments"), list) else [],
        "suggestedNextAction": coerce_text(payload.get("suggestedNextAction")) if payload else "",
        "significance": float(payload.get("significance") or 0.0) if payload else 0.0,
        "needsFreshVerification": bool(payload.get("needsFreshVerification")) if payload else bool(args.search),
        "freshSearchUsed": bool(args.search),
        "citations": [coerce_text(item) for item in list(payload.get("citations") or []) if coerce_text(item)],
        "latencyMs": latency_ms,
        "mutationAttempts": mutation_attempts,
        "artifactPaths": artifact_paths,
        "evidencePaths": artifact_paths,
        "originClass": coerce_text(payload.get("originClass")) if payload else "",
        "targetDomain": coerce_text(payload.get("targetDomain")) if payload else "",
        "outwardFacing": bool(payload.get("outwardFacing")) if payload else False,
        "suggestedProbe": coerce_text(payload.get("suggestedProbe")) if payload else "",
        "detailLines": [f"mode: {args.mode}", f"schema: {schema_valid}", f"search: {bool(args.search)}", *errors][:4],
    }
    print(json.dumps(result, ensure_ascii=True))
    return 0 if status in {"PASS", "WARN"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
