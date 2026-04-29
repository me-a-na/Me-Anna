#!/usr/bin/env python3
"""Structured Codex-backed operator sovereignty / doctrine judge for ME-ANNA."""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_self_unification


OVERRIDE_TYPES = ("none", "operator_sovereign_doctrine", "operator_command", "operator_memory_write")
TARGET_DOMAINS = ("none", "self_identity", "doctrine", "memory", "runtime_policy", "proposal", "relationship", "topology", "execution")
WRITER_KEYS = ("none", "self_doctrine_identity", "operator_directive", "memory_write", "runtime_policy")
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "acts",
    "recent_turn_window",
    "current_surface",
    "recent_context_referent_resolution",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex operator sovereignty judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return me_anna_self_unification.normalize_preview(value, max_chars)


def normalize_visible_reply_text(value: Any) -> str:
    text = str(value or "")
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    out: list[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if previous_blank:
                continue
            out.append("")
            previous_blank = True
            continue
        out.append(line)
        previous_blank = False
    return "\n".join(out).strip()


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value or 0.0)))
    except Exception:
        return 0.0


def dedupe_strings(values: Any, *, max_items: int = 8) -> list[str]:
    return me_anna_self_unification.dedupe_strings(values, max_items=max_items)


def _normalize_act(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "act_id": coerce_text(payload.get("act_id") or payload.get("actId")),
        "act_text": normalize_preview(payload.get("act_text") or payload.get("actText"), 320),
        "act_class": coerce_text(payload.get("act_class") or payload.get("actClass")),
        "target_domain": coerce_text(payload.get("target_domain") or payload.get("targetDomain")),
        "referent_need": coerce_text(payload.get("referent_need") or payload.get("referentNeed")),
        "operator_override_requested": bool(payload.get("operator_override_requested") or payload.get("operatorOverrideRequested")),
        "required_writer": coerce_text(payload.get("required_writer") or payload.get("requiredWriter")),
    }


def _normalize_recent_turn_item(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "turnId": coerce_text(payload.get("turnId")),
        "speaker": coerce_text(payload.get("speaker")),
        "promptPreview": normalize_preview(payload.get("promptPreview"), 220),
        "assistantText": normalize_visible_reply_text(payload.get("assistantText")),
    }


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("operator sovereignty input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"operator sovereignty input contained forbidden keys: {', '.join(extra)}")
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "acts": [
            _normalize_act(item)
            for item in (raw.get("acts") if isinstance(raw.get("acts"), list) else [])
            if _normalize_act(item).get("act_id") or _normalize_act(item).get("act_text")
        ][:6],
        "recent_turn_window": [
            _normalize_recent_turn_item(item)
            for item in (raw.get("recent_turn_window") if isinstance(raw.get("recent_turn_window"), list) else [])
            if _normalize_recent_turn_item(item).get("turnId") or _normalize_recent_turn_item(item).get("assistantText")
        ][:8],
        "current_surface": {
            "selfTurnFacet": coerce_text(((raw.get("current_surface") or {}) if isinstance(raw.get("current_surface"), dict) else {}).get("selfTurnFacet")),
            "selfAnswerSurfaceClass": coerce_text(((raw.get("current_surface") or {}) if isinstance(raw.get("current_surface"), dict) else {}).get("selfAnswerSurfaceClass")),
            "summary": normalize_preview(((raw.get("current_surface") or {}) if isinstance(raw.get("current_surface"), dict) else {}).get("summary"), 220),
        },
        "recent_context_referent_resolution": raw.get("recent_context_referent_resolution") if isinstance(raw.get("recent_context_referent_resolution"), dict) else {},
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "operator_override_contract": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "override_type": {"type": "string", "enum": list(OVERRIDE_TYPES)},
                    "target_domain": {"type": "string", "enum": list(TARGET_DOMAINS)},
                    "must_execute": {"type": "boolean"},
                    "writer_key": {"type": "string", "enum": list(WRITER_KEYS)},
                    "normalized_statements": {"type": "array", "items": {"type": "string"}, "maxItems": 8},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "rationale_short": {"type": "string"},
                },
                "required": ["override_type", "target_domain", "must_execute", "writer_key", "normalized_statements", "confidence", "rationale_short"],
            },
            "summary": {"type": "string"},
        },
        "required": ["operator_override_contract", "summary"],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned operator sovereignty judge for one operator-visible ME-ANNA turn.",
            "Decide whether this prompt contains a real operator command or doctrine/identity assignment that should become a controller-owned write, rather than ordinary chat.",
            "",
            "Override types:",
            "- operator_sovereign_doctrine: the operator is assigning self-identity/doctrine law.",
            "- operator_command: the operator is issuing a command for another domain, but not doctrine.",
            "- operator_memory_write: explicit memory write request without doctrine assignment.",
            "- none: ordinary chat / no sovereign write contract.",
            "",
            "Rules:",
            "- Doctrine assignment phrases like 'remember this', 'this is who you are', 'your doctrine is', or 'from now on' can justify operator_sovereign_doctrine when they clearly target identity/doctrine.",
            "- If the acts already indicate required_writer=runtime_policy, treat that as operator_command targeting runtime_policy unless there is a stronger doctrine write.",
            "- If the acts already indicate required_writer=operator_directive, treat that as operator_command unless there is a stronger doctrine write.",
            "- If the acts already indicate required_writer=memory_write, treat that as operator_memory_write unless there is a stronger doctrine write.",
            "- Do not confuse quotes, hypotheticals, or exploratory discussion with a durable write command.",
            "- The result should decide only whether a write contract exists and which writer it needs, not perform the write.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def derive_fallback_contract(parse_input: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(parse_input.get("prompt_text")).lower()
    statements: list[str] = []
    acts = parse_input.get("acts") if isinstance(parse_input.get("acts"), list) else []
    for act in acts:
        if not isinstance(act, dict) or not bool(act.get("operator_override_requested")):
            continue
        writer_key = coerce_text(act.get("required_writer")).lower()
        act_text = normalize_preview(act.get("act_text"), 320)
        if writer_key == "self_doctrine_identity":
            statements = [act_text] if act_text else [normalize_preview(parse_input.get("prompt_text"), 320)]
            return {
                "operator_override_contract": {
                    "override_type": "operator_sovereign_doctrine",
                    "target_domain": "doctrine",
                    "must_execute": True,
                    "writer_key": "self_doctrine_identity",
                    "normalized_statements": statements,
                    "confidence": 0.0,
                    "rationale_short": "Conservative fallback treated the prompt as an explicit doctrine assignment.",
                },
                "summary": "Fallback recognized an explicit operator doctrine assignment.",
            }
        if writer_key == "memory_write":
            return {
                "operator_override_contract": {
                    "override_type": "operator_memory_write",
                    "target_domain": "memory",
                    "must_execute": True,
                    "writer_key": "memory_write",
                    "normalized_statements": [act_text] if act_text else [],
                    "confidence": 0.0,
                    "rationale_short": "Conservative fallback treated the prompt as an explicit operator memory write.",
                },
                "summary": "Fallback recognized an explicit operator memory write.",
            }
        if writer_key == "runtime_policy":
            return {
                "operator_override_contract": {
                    "override_type": "operator_command",
                    "target_domain": "runtime_policy",
                    "must_execute": True,
                    "writer_key": "runtime_policy",
                    "normalized_statements": [act_text] if act_text else [],
                    "confidence": 0.0,
                    "rationale_short": "Conservative fallback treated the prompt as an explicit runtime policy command.",
                },
                "summary": "Fallback recognized an explicit operator runtime policy command.",
            }
        if writer_key == "operator_directive":
            return {
                "operator_override_contract": {
                    "override_type": "operator_command",
                    "target_domain": coerce_text(act.get("target_domain")) or "execution",
                    "must_execute": True,
                    "writer_key": "operator_directive",
                    "normalized_statements": [act_text] if act_text else [],
                    "confidence": 0.0,
                    "rationale_short": "Conservative fallback treated the prompt as an explicit operator command.",
                },
                "summary": "Fallback recognized an explicit operator command.",
            }
    if (
        any(token in prompt for token in ("this is who you are", "your doctrine is", "you are the me-an-na"))
        or ("remember this" in prompt and any(token in prompt for token in ("who you are", "your doctrine", "you are")))
        or ("from now on" in prompt and any(token in prompt for token in ("doctrine", "who you are", "your name", "you are")))
    ):
        statements.append(normalize_preview(parse_input.get("prompt_text"), 320))
        return {
            "operator_override_contract": {
                "override_type": "operator_sovereign_doctrine",
                "target_domain": "doctrine",
                "must_execute": True,
                "writer_key": "self_doctrine_identity",
                "normalized_statements": statements,
                "confidence": 0.0,
                "rationale_short": "Conservative fallback treated the prompt as an explicit doctrine assignment.",
            },
            "summary": "Fallback recognized an explicit operator doctrine assignment.",
        }
    return {
        "operator_override_contract": {
            "override_type": "none",
            "target_domain": "none",
            "must_execute": False,
            "writer_key": "none",
            "normalized_statements": [],
            "confidence": 0.0,
            "rationale_short": "Conservative fallback found no operator-sovereign write contract.",
        },
        "summary": "No operator-sovereign write contract inferred.",
    }


def finalize_contract(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    contract = model_payload.get("operator_override_contract") if isinstance(model_payload.get("operator_override_contract"), dict) else {}
    override_type = coerce_text(contract.get("override_type")).lower()
    target_domain = coerce_text(contract.get("target_domain")).lower()
    writer_key = coerce_text(contract.get("writer_key")).lower()
    if override_type not in OVERRIDE_TYPES or target_domain not in TARGET_DOMAINS or writer_key not in WRITER_KEYS:
        return derive_fallback_contract(parse_input)
    if override_type == "operator_sovereign_doctrine":
        writer_key = "self_doctrine_identity"
        if target_domain == "none":
            target_domain = "doctrine"
    normalized_statements = [normalize_preview(item, 320) for item in list(contract.get("normalized_statements") or []) if normalize_preview(item, 320)]
    result = {
        "operator_override_contract": {
            "override_type": override_type,
            "target_domain": target_domain,
            "must_execute": bool(contract.get("must_execute")) and writer_key != "none",
            "writer_key": writer_key,
            "normalized_statements": normalized_statements[:8],
            "confidence": clamp01(contract.get("confidence")),
            "rationale_short": normalize_preview(contract.get("rationale_short"), 220) or derive_fallback_contract(parse_input)["operator_override_contract"]["rationale_short"],
        },
        "summary": normalize_preview(model_payload.get("summary"), 220) or normalize_preview(contract.get("rationale_short"), 220),
    }
    return result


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
        print(json.dumps({"status": "FAIL", "reason": f"operator sovereignty input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="operator-sovereignty-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "operator-sovereignty.schema.json"
        output_path = tmp_dir / "operator-sovereignty.output.json"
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
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": coerce_text(proc.stderr) or "codex operator sovereignty judge failed", "operatorSovereigntyDecision": derive_fallback_contract(parse_input)}, ensure_ascii=True))
            return 0
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": f"operator sovereignty output parse failed: {exc}", "operatorSovereigntyDecision": derive_fallback_contract(parse_input)}, ensure_ascii=True))
            return 0
        decision = finalize_contract(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": False, "reason": "", "operatorSovereigntyDecision": decision}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
