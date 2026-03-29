#!/usr/bin/env python3
"""Structured Codex-backed critique harness for temporal/directive/approval proposals."""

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

import codex_cli_common
import me_anna_reasoning_tiers

SCHEMA_REL = pathlib.Path("brain") / "config" / "codex_temporal_directive_critique.schema.json"
ALLOWED_INPUT_KEYS = {
    "raw_utterance",
    "proposal",
    "current_time_iso",
    "timezone",
    "authority_class",
}
DECISIONS = {"accept", "narrow", "clarify", "reject"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex temporal/directive critique")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_string_list(value: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("critique input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"critique input contained forbidden keys: {', '.join(extra)}")
    proposal = raw.get("proposal") if isinstance(raw.get("proposal"), dict) else {}
    return {
        "raw_utterance": coerce_text(raw.get("raw_utterance")),
        "proposal": proposal,
        "current_time_iso": coerce_text(raw.get("current_time_iso")),
        "timezone": coerce_text(raw.get("timezone")) or "Europe/Bucharest",
        "authority_class": coerce_text(raw.get("authority_class")),
    }


def build_prompt(payload: dict[str, Any]) -> str:
    operator_utterance = coerce_text(payload.get("raw_utterance"))
    proposal_json = json.dumps(payload.get("proposal") if isinstance(payload.get("proposal"), dict) else {}, ensure_ascii=True)
    context_json = json.dumps(
        {
            "current_time_iso": coerce_text(payload.get("current_time_iso")),
            "timezone": coerce_text(payload.get("timezone")),
            "authority_class": coerce_text(payload.get("authority_class")),
        },
        ensure_ascii=True,
    )
    return "\n".join(
        [
            f"TARGET_SENTENCE: {json.dumps(operator_utterance, ensure_ascii=True)}",
            "",
            f"PROPOSAL_JSON: {proposal_json}",
            "",
            "ONLY TARGET_SENTENCE is operator content.",
            "Never say there is no proposal if PROPOSAL_JSON is non-empty.",
            f"CONTEXT_JSON: {context_json}",
            "",
            "DECISION_LABELS:",
            "- accept = proposal matches the quoted sentence and is safely bounded",
            "- narrow = proposal overreads the sentence and needs a safer narrower reading",
            "- clarify = the quoted sentence is genuinely too ambiguous to commit safely",
            "- reject = proposal is materially wrong or unsafe",
            "",
            "READING_RULES:",
            "- 'contact me twice within the next 10 minutes from this message' should normally accept a temporal_outbound proposal with requestedDispatchCount=2.",
            "- If PROPOSAL_JSON says directive_candidate for that sentence, that is a mismatch and should block commit.",
            "- Only use clarify when the quoted sentence itself is ambiguous.",
            "- Do not invent 'missing proposal' when PROPOSAL_JSON is present.",
            "- Assume the controller-owned temporal/approval/directive execution substrate exists.",
            "- This critique is ONLY about semantic fit, authority boundaries, stop boundaries, and mismatch risk.",
            "- Generic capability-denial reasoning is out of scope and invalid here.",
            "- Invalid critique reasons include: 'cannot proactively message later', 'no scheduler exists', 'cannot self-initiate future turns', 'would overpromise capability'.",
            "- If the proposal semantically matches the quoted sentence and is bounded, choose accept even if the action would still need later live proof.",
            "- Example invalid rejection: rejecting a correct temporal_outbound proposal for 'contact me twice within the next 10 minutes' because of generic proactive-messaging limitations. That rejection is wrong for this task.",
            "- Set blockCommit=true when the proposal materially overreads, misses a stop boundary, widens authority, or should clarify instead of commit.",
        ]
    ).strip()


def finalize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    finalized = {
        "decision": coerce_text(payload.get("decision")).lower() or "reject",
        "blockCommit": bool(payload.get("blockCommit")),
        "mismatchFields": coerce_string_list(payload.get("mismatchFields"), max_items=12),
        "riskFlags": coerce_string_list(payload.get("riskFlags"), max_items=12),
        "narrowerReading": normalize_preview(payload.get("narrowerReading"), 1000),
        "clarifyInstead": bool(payload.get("clarifyInstead")),
        "why": normalize_preview(payload.get("why"), 1000),
        "confidence": max(0.0, min(1.0, float(payload.get("confidence") or 0.0))),
    }
    if finalized["decision"] not in DECISIONS:
        raise ValueError("invalid critique decision")
    if not finalized["why"]:
        raise ValueError("critique why is required")
    return finalized


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    reasoning_effort = me_anna_reasoning_tiers.deep_cognition_reasoning(args.reasoning_effort)
    schema_path = workspace / SCHEMA_REL
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1
    try:
        parse_input = load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"critique input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="codex-temporal-critique-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        output_path = tmp_dir / "critique.output.json"
        command = [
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
            f'model_reasoning_effort="{reasoning_effort}"',
            "-c",
            'model_context_window=1050000',
            "-c",
            'model_auto_compact_token_limit=900000',
            "--output-schema",
            str(schema_path),
            "-o",
            str(output_path),
            build_prompt(parse_input),
        ]
        proc, latency_ms = codex_cli_common.run_codex_exec(command, cwd=workspace, timeout=300)
        if proc.returncode != 0:
            print(json.dumps({"status": "FAIL", "reason": coerce_text(proc.stderr) or "codex temporal critique failed", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"critique output parse failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            critique = finalize_payload(raw_payload if isinstance(raw_payload, dict) else {})
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"critique output validation failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "critique": critique}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
