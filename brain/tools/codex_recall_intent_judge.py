#!/usr/bin/env python3
"""Structured Codex-backed recall intent judge for ME-ANNA."""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_self_unification

RECALL_QUERY_CLASSES = ("controller_truth_only", "durable_semantic", "history_archive", "none")
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "controller_state_prompt",
    "explicit_forensics_requested",
    "deterministic_hints",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex recall intent judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return me_anna_self_unification.normalize_preview(value, max_chars)


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value or 0.0)))
    except Exception:
        return 0.0


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("recall intent input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"recall intent input contained forbidden keys: {', '.join(extra)}")
    hints = raw.get("deterministic_hints") if isinstance(raw.get("deterministic_hints"), dict) else {}
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "controller_state_prompt": bool(raw.get("controller_state_prompt")),
        "explicit_forensics_requested": bool(raw.get("explicit_forensics_requested")),
        "deterministic_hints": {
            "name_meaning_memory_hint": bool(hints.get("name_meaning_memory_hint")),
            "time_window_hint": coerce_text(hints.get("time_window_hint")),
            "mentions_remember": bool(hints.get("mentions_remember")),
            "mentions_told_you": bool(hints.get("mentions_told_you")),
            "mentions_name_meaning": bool(hints.get("mentions_name_meaning")),
        },
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "recall_query_class": {"type": "string", "enum": list(RECALL_QUERY_CLASSES)},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "rationale_short": {"type": "string"},
        },
        "required": ["recall_query_class", "confidence", "rationale_short"],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned recall intent judge for one operator-visible ME-ANNA turn.",
            "Decide only whether the prompt is asking for current controller truth, durable semantic memory, historical archive recall, or no recall at all.",
            "",
            "Classes:",
            "- controller_truth_only: answer should bind current controller-owned truth, not memory recall.",
            "- durable_semantic: answer should use durable semantic memory, such as operator-taught prior meaning or stored facts.",
            "- history_archive: answer should use historical recall.",
            "- none: no recall family is needed.",
            "",
            "Rules:",
            "- Plain present-tense identity/meaning prompts should stay controller_truth_only unless the prompt explicitly asks what was remembered/taught before.",
            "- 'do you remember', 'what did I tell you', and similar memory cues strongly support durable_semantic or history_archive.",
            "- Prefer controller_truth_only over durable_semantic when the prompt is about present self-meaning rather than remembered instruction.",
            "- Prefer none over guessing when no recall family is actually needed.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def derive_fallback_decision(parse_input: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(parse_input.get("prompt_text")).lower()
    if bool(parse_input.get("controller_state_prompt")):
        recall_query_class = "controller_truth_only"
    elif bool(((parse_input.get("deterministic_hints") or {}) if isinstance(parse_input.get("deterministic_hints"), dict) else {}).get("name_meaning_memory_hint")):
        recall_query_class = "durable_semantic"
    elif "remember" in prompt or "told you" in prompt:
        recall_query_class = "durable_semantic"
    elif any(marker in prompt for marker in ("yesterday", "last week", "earlier", "what happened before")):
        recall_query_class = "history_archive"
    else:
        recall_query_class = "none"
    return {
        "recall_query_class": recall_query_class,
        "confidence": 0.0,
        "rationale_short": "Conservative fallback inferred recall intent because recall-intent semantics were unavailable.",
    }


def finalize_decision(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    recall_query_class = coerce_text(model_payload.get("recall_query_class")).lower()
    if recall_query_class not in RECALL_QUERY_CLASSES:
        return derive_fallback_decision(parse_input)
    return {
        "recall_query_class": recall_query_class,
        "confidence": clamp01(model_payload.get("confidence")),
        "rationale_short": normalize_preview(model_payload.get("rationale_short"), 220) or derive_fallback_decision(parse_input)["rationale_short"],
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    reasoning_effort = me_anna_reasoning_tiers.semantic_gating_reasoning(args.reasoning_effort)
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1
    try:
        parse_input = load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"recall intent input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="recall-intent-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "recall-intent.schema.json"
        output_path = tmp_dir / "recall-intent.output.json"
        schema_path.write_text(json.dumps(build_model_schema(), ensure_ascii=True), encoding="utf-8")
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
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": coerce_text(proc.stderr) or "codex recall intent judge failed", "recallIntentDecision": derive_fallback_decision(parse_input)}, ensure_ascii=True))
            return 0
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": f"recall intent output parse failed: {exc}", "recallIntentDecision": derive_fallback_decision(parse_input)}, ensure_ascii=True))
            return 0
        try:
            decision = finalize_decision(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        except Exception as exc:
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": f"recall intent output validation failed: {exc}", "recallIntentDecision": derive_fallback_decision(parse_input)}, ensure_ascii=True))
            return 0
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": False, "reason": "", "recallIntentDecision": decision}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
