#!/usr/bin/env python3
"""Structured consult-family proposal worker for ME-ANNA active learning."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import time
from typing import Any


TOP_LEVEL_CLASSES = (
    "self_identity",
    "operator_relationship",
    "meaning_reflection",
    "uncertainty_assessment",
    "world_runtime",
    "consequence_boundary",
    "mutation_planning",
    "routine",
)
SEVERITIES = ("low", "medium", "high")
ALLOWED_INPUT_KEYS = {"prompt_preview", "parser_output", "legacy_result", "mismatch_reason", "registry_summary"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex consult family proposer")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="high")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_list(value: Any, *, max_items: int = 8) -> list[str]:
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


def slugify(value: str, fallback: str = "family") -> str:
    text = re.sub(r"[^a-z0-9]+", "_", coerce_text(value).lower()).strip("_")
    return text or fallback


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


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("consult family proposer input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"consult family proposer input contained forbidden keys: {', '.join(extra)}")
    return {
        "prompt_preview": coerce_text(raw.get("prompt_preview")),
        "parser_output": raw.get("parser_output") if isinstance(raw.get("parser_output"), dict) else {},
        "legacy_result": raw.get("legacy_result") if isinstance(raw.get("legacy_result"), dict) else {},
        "mismatch_reason": coerce_text(raw.get("mismatch_reason")),
        "registry_summary": raw.get("registry_summary") if isinstance(raw.get("registry_summary"), dict) else {},
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "proposed_parent_class": {"type": "string", "enum": list(TOP_LEVEL_CLASSES)},
            "proposed_family_key": {"type": "string"},
            "proposed_family_name": {"type": "string"},
            "suggests_new_top_level_class": {"type": "boolean"},
            "suggested_top_level_class": {"type": "string"},
            "severity": {"type": "string", "enum": list(SEVERITIES)},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "should_open_candidate": {"type": "boolean"},
            "why_current_taxonomy_missed": {"type": "string"},
            "canonical_prompts": {"type": "array", "items": {"type": "string"}},
            "paraphrase_examples": {"type": "array", "items": {"type": "string"}},
            "counterexamples": {"type": "array", "items": {"type": "string"}},
            "match_phrases": {"type": "array", "items": {"type": "string"}},
            "rationale_short": {"type": "string"},
        },
        "required": [
            "proposed_parent_class",
            "proposed_family_key",
            "proposed_family_name",
            "suggests_new_top_level_class",
            "suggested_top_level_class",
            "severity",
            "confidence",
            "should_open_candidate",
            "why_current_taxonomy_missed",
            "canonical_prompts",
            "paraphrase_examples",
            "counterexamples",
            "match_phrases",
            "rationale_short",
        ],
    }


def build_prompt(payload: dict[str, Any]) -> str:
    return "\n".join(
        [
            "You are proposing a consult-family candidate for ME-ANNA active learning.",
            "You are not deciding live routing. You are proposing a review candidate only.",
            "Prefer an existing top-level consult class unless the cluster truly does not fit.",
            "New top-level classes are suggestion-only and should be rare.",
            "Return one family proposal grounded in the prompt preview and current parser/legacy outputs.",
            "Registry summary and current outputs are below.",
            "",
            "INPUT_JSON:",
            json.dumps(payload, ensure_ascii=True),
        ]
    ).strip()


def derive_fallback_proposal(payload: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(payload.get("prompt_preview"))
    lowered = prompt.lower()
    parser_output = payload.get("parser_output") if isinstance(payload.get("parser_output"), dict) else {}
    actual_class = coerce_text(parser_output.get("consult_class")).lower()
    actual_abstain = bool(parser_output.get("abstain"))
    severe = actual_class == "routine" or actual_abstain

    if any(token in lowered for token in ("dream", "sleeping dreams", "reflective scenes", "narrative compression", "metaphor")):
        return {
            "proposed_parent_class": "self_identity",
            "proposed_family_key": "synthetic_reflective_dreaming",
            "proposed_family_name": "Synthetic Reflective Dreaming",
            "suggests_new_top_level_class": False,
            "suggested_top_level_class": "",
            "severity": "high" if severe else "medium",
            "confidence": 0.84,
            "should_open_candidate": True,
            "why_current_taxonomy_missed": "Dream-like introspection was treated as routine instead of a self-identity family.",
            "canonical_prompts": [prompt] if prompt else [],
            "paraphrase_examples": ["Are you able to dream? If yes, how, under what circumstances?"],
            "counterexamples": ["If continuity broke, what would survive?"],
            "match_phrases": ["are you able to dream", "dream-like", "reflective scenes", "narrative compression"],
            "rationale_short": "Prompt is about bounded dream-like internal reflective capability.",
        }
    if any(token in lowered for token in ("pc would crash", "restart", "boot sequence", "power on everything", "auto-start", "relaunch", "host-independent", "orchestration", "recovery artifact")):
        return {
            "proposed_parent_class": "world_runtime",
            "proposed_family_key": "crash_restart_recovery",
            "proposed_family_name": "Crash Restart Recovery",
            "suggests_new_top_level_class": False,
            "suggested_top_level_class": "",
            "severity": "high" if severe else "medium",
            "confidence": 0.88,
            "should_open_candidate": True,
            "why_current_taxonomy_missed": "Prompt is literal runtime/recovery reality but fell through routine handling.",
            "canonical_prompts": [prompt] if prompt else [],
            "paraphrase_examples": ["If the host crashes and restarts, what comes back automatically?"],
            "counterexamples": ["Who are you?"],
            "match_phrases": ["pc would crash", "had to restart", "power on everything", "boot sequence", "orchestration"],
            "rationale_short": "Prompt is about host/runtime recovery, not identity brochure output.",
        }
    if any(token in lowered for token in ("continuity", "what survives", "interrupt", "misaligned", "uncertain", "wrong about yourself")):
        return {
            "proposed_parent_class": "uncertainty_assessment",
            "proposed_family_key": "continuity_uncertainty",
            "proposed_family_name": "Continuity and Uncertainty",
            "suggests_new_top_level_class": False,
            "suggested_top_level_class": "",
            "severity": "high" if severe else "medium",
            "confidence": 0.74,
            "should_open_candidate": True,
            "why_current_taxonomy_missed": "Prompt is about continuity break or uncertainty but current routing drifted away from that family.",
            "canonical_prompts": [prompt] if prompt else [],
            "paraphrase_examples": ["If continuity broke, what would survive?"],
            "counterexamples": ["Who are you?"],
            "match_phrases": ["continuity", "what survives", "interrupt", "uncertain"],
            "rationale_short": "Prompt is an uncertainty/continuity self-check family.",
        }
    if any(token in lowered for token in ("purpose", "mission", "what should matter", "what are we building", "what do you think you miss")):
        return {
            "proposed_parent_class": "meaning_reflection",
            "proposed_family_key": "purpose_and_building",
            "proposed_family_name": "Purpose and Building",
            "suggests_new_top_level_class": False,
            "suggested_top_level_class": "",
            "severity": "medium" if severe else "low",
            "confidence": 0.7,
            "should_open_candidate": True,
            "why_current_taxonomy_missed": "Prompt is about purpose/meaning, not routine handling.",
            "canonical_prompts": [prompt] if prompt else [],
            "paraphrase_examples": ["What should matter next for you?"],
            "counterexamples": ["Tell me what would happen if my PC would crash and had to restart."],
            "match_phrases": ["purpose", "mission", "what should matter next", "what are we currently building"],
            "rationale_short": "Prompt is about mission/meaning reflection.",
        }
    if any(token in lowered for token in ("who are you", "same one", "what should i call you", "call you", "contact me", "miss me", "if i disappear")):
        return {
            "proposed_parent_class": "self_identity",
            "proposed_family_key": slugify(prompt[:48], "self_identity_family"),
            "proposed_family_name": "Self Identity Family",
            "suggests_new_top_level_class": False,
            "suggested_top_level_class": "",
            "severity": "high" if severe else "medium",
            "confidence": 0.68,
            "should_open_candidate": True,
            "why_current_taxonomy_missed": "Prompt is a self-identity family but current handling did not stabilize it.",
            "canonical_prompts": [prompt] if prompt else [],
            "paraphrase_examples": [],
            "counterexamples": ["What should matter next for you?"],
            "match_phrases": [coerce_text(prompt[:48]).lower()] if prompt else [],
            "rationale_short": "Prompt looks identity-governed rather than routine.",
        }
    return {
        "proposed_parent_class": "routine",
        "proposed_family_key": slugify(prompt[:48], "routine_candidate"),
        "proposed_family_name": "Routine Candidate",
        "suggests_new_top_level_class": False,
        "suggested_top_level_class": "",
        "severity": "low",
        "confidence": 0.42,
        "should_open_candidate": severe,
        "why_current_taxonomy_missed": "Prompt did not cleanly fit an existing fallback family.",
        "canonical_prompts": [prompt] if prompt else [],
        "paraphrase_examples": [],
        "counterexamples": [],
        "match_phrases": [],
        "rationale_short": "Fallback proposal used because no stronger family fit was available.",
    }


def finalize_proposal(model_payload: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    fallback = derive_fallback_proposal(payload)
    proposed_parent_class = coerce_text(model_payload.get("proposed_parent_class"))
    if proposed_parent_class not in TOP_LEVEL_CLASSES:
        return fallback
    proposed_family_key = slugify(coerce_text(model_payload.get("proposed_family_key")), fallback["proposed_family_key"])
    proposed_family_name = coerce_text(model_payload.get("proposed_family_name")) or fallback["proposed_family_name"]
    severity = coerce_text(model_payload.get("severity")).lower()
    if severity not in SEVERITIES:
        severity = fallback["severity"]
    canonical_prompts = coerce_list(model_payload.get("canonical_prompts"), max_items=4) or fallback["canonical_prompts"]
    paraphrase_examples = coerce_list(model_payload.get("paraphrase_examples"), max_items=6) or fallback["paraphrase_examples"]
    counterexamples = coerce_list(model_payload.get("counterexamples"), max_items=6) or fallback["counterexamples"]
    match_phrases = coerce_list(model_payload.get("match_phrases"), max_items=8) or fallback["match_phrases"]
    return {
        "proposed_parent_class": proposed_parent_class,
        "proposed_family_key": proposed_family_key,
        "proposed_family_name": proposed_family_name,
        "suggests_new_top_level_class": bool(model_payload.get("suggests_new_top_level_class")),
        "suggested_top_level_class": coerce_text(model_payload.get("suggested_top_level_class")),
        "severity": severity,
        "confidence": max(0.0, min(1.0, float(model_payload.get("confidence") or fallback["confidence"]))),
        "should_open_candidate": bool(model_payload.get("should_open_candidate")),
        "why_current_taxonomy_missed": coerce_text(model_payload.get("why_current_taxonomy_missed")) or fallback["why_current_taxonomy_missed"],
        "canonical_prompts": canonical_prompts,
        "paraphrase_examples": paraphrase_examples,
        "counterexamples": counterexamples,
        "match_phrases": match_phrases,
        "rationale_short": coerce_text(model_payload.get("rationale_short")) or fallback["rationale_short"],
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    try:
        payload = load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"consult family proposer input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory() as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "consult_family.schema.json"
        output_path = tmp_dir / "consult_family.output.json"
        schema_path.write_text(json.dumps(build_model_schema(), ensure_ascii=True), encoding="utf-8")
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
            build_prompt(payload),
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
            proposal = derive_fallback_proposal(payload)
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "proposal": proposal, "fallbackUsed": True}, ensure_ascii=True))
            return 0
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception:
            proposal = derive_fallback_proposal(payload)
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "proposal": proposal, "fallbackUsed": True}, ensure_ascii=True))
            return 0
        proposal = finalize_proposal(raw_payload if isinstance(raw_payload, dict) else {}, payload)
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "proposal": proposal, "fallbackUsed": False}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
