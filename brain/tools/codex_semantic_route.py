#!/usr/bin/env python3
"""Structured Codex-backed semantic route classifier for ME-ANNA prompts."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from router_context_registry import all_family_ids
from router_policy import CHANGE_TARGETS, REQUESTED_MODES, build_route_frame


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex semantic router")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="high")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def resolve_codex_command() -> list[str]:
    for candidate in [shutil.which("codex.cmd"), shutil.which("codex.exe"), shutil.which("codex.ps1"), shutil.which("codex")]:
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


def build_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "primary_family": {"type": "string", "enum": list(all_family_ids())},
            "modifier_families": {
                "type": "array",
                "items": {"type": "string", "enum": list(all_family_ids())},
            },
            "requested_mode": {"type": "string", "enum": list(REQUESTED_MODES)},
            "change_target": {"type": "string", "enum": list(CHANGE_TARGETS)},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "invocation_class": {"type": "string", "enum": ["semantic_route"]},
            "reasoning": {"type": "string"},
            "suppressed_triggers": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "primary_family",
            "modifier_families",
            "requested_mode",
            "change_target",
            "confidence",
            "invocation_class",
            "reasoning",
            "suppressed_triggers",
        ],
    }


def build_prompt(user_prompt: str) -> str:
    families = ", ".join(all_family_ids())
    return "\n".join(
        [
            "You are the semantic attention router for ME-ANNA.",
            "Classify the prompt by meaning, not by raw keyword triggers.",
            "Use these families exactly:",
            families,
            "Important doctrine:",
            "- report about a condition is not the same as requesting a change",
            "- condition words do not make something a mutation prompt",
            "- mutable artifact targets do",
            "- generic words like write, change, reset, sensor, or plan are weak evidence by themselves",
            "- only classify as mutation_planning_coding when the prompt is actually about changing an artifact such as code, router, prompt file, config, plan, memory structure, or sensor config",
            "- if uncertain, prefer the safest reporting family over mutation_planning_coding",
            "",
            "Return semantic_route as invocation_class.",
            "Return modifier families only when they materially qualify the primary family.",
            "",
            "Prompt to classify:",
            user_prompt.strip(),
        ]
    ).strip()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}))
        return 1

    with tempfile.TemporaryDirectory() as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "route_frame.schema.json"
        output_path = tmp_dir / "route_frame.output.json"
        schema_path.write_text(json.dumps(build_schema(), ensure_ascii=True), encoding="utf-8")

        command = [
            *resolve_codex_command(),
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--json",
            "-C",
            str(workspace),
            "-m",
            args.model,
            "-c",
            f'model_reasoning_effort="{coerce_text(args.reasoning_effort) or "high"}"',
            "-c",
            'model_context_window=1050000',
            "-c",
            'model_auto_compact_token_limit=900000',
            "--output-schema",
            str(schema_path),
            "-o",
            str(output_path),
            build_prompt(args.prompt),
        ]

        started = time.perf_counter()
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)

        if proc.returncode != 0:
            print(
                json.dumps(
                    {
                        "status": "FAIL",
                        "reason": coerce_text(proc.stderr) or "codex semantic route failed",
                        "latencyMs": latency_ms,
                    },
                    ensure_ascii=True,
                )
            )
            return 1

        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"route output parse failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1

        frame = build_route_frame(raw_payload if isinstance(raw_payload, dict) else {})
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "latencyMs": latency_ms,
                    "routeFrame": frame.to_dict(),
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
