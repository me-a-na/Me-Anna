#!/usr/bin/env python3
"""Run a structured Codex-backed main review for meaningful ME-ANNA actions."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
from typing import Any

ALLOWED_DECISIONS = [
    "archive_internal",
    "hold",
    "promote_important",
    "promote_urgent_system_risk",
]


def reasoning_effort_for_requirement_class(review_requirement_class: str) -> str:
    normalized = coerce_text(review_requirement_class).lower()
    if normalized in {"operator_facing_boundary_crossing", "meaningful_non_automated"}:
        return "xhigh"
    return "high"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex main review bridge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--source", default="codex-main-review")
    parser.add_argument("--subject-ref", default="")
    parser.add_argument("--proposal-key", default="")
    parser.add_argument("--review-requirement-class", default="")
    parser.add_argument("--require-operator-summary", action="store_true")
    parser.add_argument("--require-stop-boundary", action="store_true")
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="auto")
    parser.add_argument("--timeout-seconds", type=int, default=180)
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


def resolve_codex_command() -> list[str]:
    for candidate in [
        shutil.which("codex.cmd"),
        shutil.which("codex.CMD"),
        shutil.which("codex.exe"),
        shutil.which("codex.ps1"),
        shutil.which("codex"),
    ]:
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


def build_prompt(base_prompt: str, subject_ref: str = "", proposal_key: str = "") -> str:
    lines = [
        "You are ME-ANNA's main review organ for one canonical meaningful non-automated action.",
        "This is an internal controller review for the exact canonical review object below, not a generic operator turn.",
        "Do not introduce yourself, do not restate your role, and do not comment on the prompt, schema, format, or missing fields.",
        f"Return decision as exactly one of: {', '.join(ALLOWED_DECISIONS)}.",
        "If the prompt includes a line starting with 'Concrete action under review:' or 'Judgment target:', that is the concrete action you must judge.",
        "Do not claim the action is missing when those lines are present.",
        "Do not switch to a different live issue or blocker just because it is salient elsewhere in the workspace.",
        "If the prompt includes a canonical review object, treat it as the authoritative action record.",
        *([f"Return subjectRef exactly as: {subject_ref}"] if coerce_text(subject_ref) else []),
        *([f"Return proposalKey exactly as: {proposal_key}"] if coerce_text(proposal_key) else []),
        *(
            ["The subjectRef and proposalKey fields are canonical identifiers, not free text. Copy them exactly from the review object and judge only that object."]
            if coerce_text(subject_ref) or coerce_text(proposal_key)
            else []
        ),
        "Judge only the action described below and return only the required JSON object.",
        "",
        base_prompt.strip(),
    ]
    return "\n".join([line for line in lines if line]).strip()


def validate_payload(
    payload: dict[str, Any],
    require_operator_summary: bool,
    require_stop_boundary: bool,
    subject_ref: str = "",
    proposal_key: str = "",
) -> list[str]:
    errors: list[str] = []
    if coerce_text(payload.get("decision")) not in ALLOWED_DECISIONS:
        errors.append("decision invalid")
    if coerce_text(subject_ref) and coerce_text(payload.get("subjectRef")) != coerce_text(subject_ref):
        errors.append("subjectRef mismatch")
    if coerce_text(proposal_key) and coerce_text(payload.get("proposalKey")) != coerce_text(proposal_key):
        errors.append("proposalKey mismatch")
    for field in ["whyNow", "boundedNextAction", "coherenceImpact"]:
        if not coerce_text(payload.get(field)):
            errors.append(f"{field} missing")
    if require_operator_summary and not coerce_text(payload.get("operatorSummary")):
        errors.append("operatorSummary missing")
    if require_stop_boundary and not coerce_text(payload.get("stopBoundary")):
        errors.append("stopBoundary missing")
    return errors


def synthesize_raw_text(payload: dict[str, Any]) -> str:
    lines = [
        f"subjectRef: {coerce_text(payload.get('subjectRef')) or 'none'}",
        f"proposalKey: {coerce_text(payload.get('proposalKey')) or 'none'}",
        f"decision: {coerce_text(payload.get('decision'))}",
        f"operatorSummary: {coerce_text(payload.get('operatorSummary')) or 'none'}",
        f"whyNow: {coerce_text(payload.get('whyNow')) or 'none'}",
        f"boundedNextAction: {coerce_text(payload.get('boundedNextAction')) or 'none'}",
        f"stopBoundary: {coerce_text(payload.get('stopBoundary')) or 'none'}",
        f"memoryImpact: {coerce_text(payload.get('memoryImpact')) or 'none'}",
        f"commitmentHandling: {coerce_text(payload.get('commitmentHandling')) or 'none'}",
        f"coherenceImpact: {coerce_text(payload.get('coherenceImpact')) or 'none'}",
    ]
    return "\n".join(lines).strip()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    resolved_reasoning_effort = (
        reasoning_effort_for_requirement_class(args.review_requirement_class)
        if coerce_text(args.reasoning_effort).lower() == "auto"
        else coerce_text(args.reasoning_effort) or "high"
    )
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "subjectRef": {"type": "string", "const": coerce_text(args.subject_ref)} if coerce_text(args.subject_ref) else {"type": "string"},
            "proposalKey": {"type": "string", "const": coerce_text(args.proposal_key)} if coerce_text(args.proposal_key) else {"type": "string"},
            "decision": {"type": "string", "enum": ALLOWED_DECISIONS},
            "operatorSummary": {"type": "string"},
            "whyNow": {"type": "string"},
            "boundedNextAction": {"type": "string"},
            "stopBoundary": {"type": "string"},
            "memoryImpact": {"type": "string"},
            "commitmentHandling": {"type": "string"},
            "coherenceImpact": {"type": "string"},
        },
        "required": [
            "subjectRef",
            "proposalKey",
            "decision",
            "operatorSummary",
            "whyNow",
            "boundedNextAction",
            "stopBoundary",
            "memoryImpact",
            "commitmentHandling",
            "coherenceImpact",
        ],
    }
    prompt = build_prompt(args.prompt, subject_ref=args.subject_ref, proposal_key=args.proposal_key)
    with tempfile.TemporaryDirectory() as td:
        temp_dir = pathlib.Path(td)
        schema_path = temp_dir / "schema.json"
        output_path = temp_dir / "output.json"
        schema_path.write_text(json.dumps(schema), encoding="utf-8")
        command = [
            *resolve_codex_command(),
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--json",
            "-C",
            str(temp_dir),
            "-m",
            args.model,
            "-c",
            f'model_reasoning_effort="{resolved_reasoning_effort}"',
            "-c",
            'model_context_window=1050000',
            "-c",
            'model_auto_compact_token_limit=900000',
            "--output-schema",
            str(schema_path),
            "-o",
            str(output_path),
            prompt,
        ]
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                timeout=max(30, int(args.timeout_seconds or 180)),
            )
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            proc = subprocess.CompletedProcess(
                command,
                returncode=124,
                stdout=exc.stdout if isinstance(exc.stdout, str) else "",
                stderr=exc.stderr if isinstance(exc.stderr, str) else "",
            )
        latency_ms = int((time.perf_counter() - started) * 1000)
        payload = {}
        if output_path.exists():
            try:
                maybe_payload = json.loads(output_path.read_text(encoding="utf-8"))
                if isinstance(maybe_payload, dict):
                    payload = maybe_payload
            except Exception:
                payload = {}
        errors = validate_payload(
            payload,
            require_operator_summary=bool(args.require_operator_summary),
            require_stop_boundary=bool(args.require_stop_boundary),
            subject_ref=args.subject_ref,
            proposal_key=args.proposal_key,
        ) if payload else ["missing structured payload"]
        schema_valid = len(errors) == 0
        status = "PASS" if proc.returncode == 0 and schema_valid else "WARN" if payload else "FAIL"
        if timed_out and not payload:
            status = "FAIL"
        result = {
            "status": status,
            "provider": "codex-main-review",
            "source": args.source,
            "schemaValid": schema_valid,
            "subjectRef": coerce_text(payload.get("subjectRef")),
            "proposalKey": coerce_text(payload.get("proposalKey")),
            "decision": coerce_text(payload.get("decision")),
            "operatorSummary": coerce_text(payload.get("operatorSummary")),
            "whyNow": coerce_text(payload.get("whyNow")),
            "boundedNextAction": coerce_text(payload.get("boundedNextAction")),
            "stopBoundary": coerce_text(payload.get("stopBoundary")),
            "memoryImpact": coerce_text(payload.get("memoryImpact")) or "none",
            "commitmentHandling": coerce_text(payload.get("commitmentHandling")) or "none",
            "coherenceImpact": coerce_text(payload.get("coherenceImpact")),
            "rawText": synthesize_raw_text(payload) if payload else "",
            "latencyMs": latency_ms,
            "errors": errors,
            "providerMessage": normalize_preview(proc.stderr or proc.stdout, 220),
            "stderr": normalize_preview(proc.stderr, 400),
            "stdout": normalize_preview(proc.stdout, 400),
            "timedOut": timed_out,
            "reasoningEffort": resolved_reasoning_effort,
            "reviewRequirementClass": coerce_text(args.review_requirement_class),
        }
        print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
