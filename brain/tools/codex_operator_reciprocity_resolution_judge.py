#!/usr/bin/env python3
"""Structured Codex-backed operator reciprocity resolution judge for ME-ANNA."""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_self_unification


INPUT_VERSION = "v1"
RESOLUTION_CLASSES = ("resolve", "partially_resolve", "contest", "not_resolve")
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "active_wait",
    "transcript_evidence",
    "policy_adjustments",
    "memory_summary",
    "front_door_routing",
    "ingress_understanding",
    "recent_context_referent_resolution",
    "operator_sovereignty_decision",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex operator reciprocity resolution judge")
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


def dedupe_strings(values: Any, *, max_items: int = 8) -> list[str]:
    return me_anna_self_unification.dedupe_strings(values, max_items=max_items)


def normalize_front_door_routing(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    route = payload.get("judgeRoute") if isinstance(payload.get("judgeRoute"), dict) else {}
    return {
        "primaryPathClass": coerce_text(payload.get("primaryPathClass")),
        "judgeRoute": {
            "required": bool(route.get("required")),
            "mode": coerce_text(route.get("mode")) or "disabled",
            "reason": normalize_preview(route.get("reason"), 220),
        },
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_recent_context(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "referentClass": coerce_text(payload.get("referentClass")),
        "referentId": coerce_text(payload.get("referentId")),
        "referentLabel": normalize_preview(payload.get("referentLabel"), 180),
        "matchedText": normalize_preview(payload.get("matchedText"), 180),
        "rationaleShort": normalize_preview(payload.get("rationaleShort"), 220),
    }


def normalize_operator_sovereignty(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "overrideType": coerce_text(payload.get("overrideType")),
        "targetDomain": coerce_text(payload.get("targetDomain")),
        "writerKey": coerce_text(payload.get("writerKey")),
        "mustExecute": bool(payload.get("mustExecute")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "rationaleShort": normalize_preview(payload.get("rationaleShort"), 220),
    }


def normalize_ingress(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "summary": normalize_preview(payload.get("summary"), 220),
        "acts": [
            {
                "actId": coerce_text(item.get("actId")),
                "actClass": coerce_text(item.get("actClass")),
                "targetDomain": coerce_text(item.get("targetDomain")),
            }
            for item in (payload.get("acts") if isinstance(payload.get("acts"), list) else [])[:4]
            if isinstance(item, dict)
        ],
    }


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("operator reciprocity resolution input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"operator reciprocity resolution input contained forbidden keys: {', '.join(extra)}")
    active_wait = raw.get("active_wait") if isinstance(raw.get("active_wait"), dict) else {}
    transcript_evidence = raw.get("transcript_evidence") if isinstance(raw.get("transcript_evidence"), dict) else {}
    policy_adjustments = raw.get("policy_adjustments") if isinstance(raw.get("policy_adjustments"), dict) else {}
    memory_summary = raw.get("memory_summary") if isinstance(raw.get("memory_summary"), dict) else {}
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "active_wait": {
            "questionKey": coerce_text(active_wait.get("questionKey")),
            "initiativeClass": coerce_text(active_wait.get("initiativeClass")),
            "reasonClass": coerce_text(active_wait.get("reasonClass")),
            "title": normalize_preview(active_wait.get("title"), 180),
            "summary": normalize_preview(active_wait.get("summary"), 220),
            "boundedQuestions": dedupe_strings(active_wait.get("boundedQuestions"), max_items=6),
            "riskClass": coerce_text(active_wait.get("riskClass")),
            "shouldPause": bool(active_wait.get("shouldPause")),
            "followupLevel": max(0, int(active_wait.get("followupLevel") or 0)),
        },
        "transcript_evidence": {
            "summary": normalize_preview(transcript_evidence.get("summary"), 220),
            "matchedPaths": dedupe_strings(transcript_evidence.get("matchedPaths"), max_items=6),
            "transcriptPaths": dedupe_strings(transcript_evidence.get("transcriptPaths"), max_items=6),
            "promptOverlapScore": clamp01(transcript_evidence.get("promptOverlapScore")),
            "transcriptOverlapScore": clamp01(transcript_evidence.get("transcriptOverlapScore")),
        },
        "policy_adjustments": {
            "replyResolutionThreshold": clamp01(policy_adjustments.get("replyResolutionThreshold")),
            "challengePersistence": coerce_text(policy_adjustments.get("challengePersistence")) or "standard",
            "summary": normalize_preview(policy_adjustments.get("summary"), 220),
        },
        "memory_summary": {
            "summary": normalize_preview(memory_summary.get("summary"), 220),
            "longHorizonSummary": normalize_preview(memory_summary.get("longHorizonSummary"), 220),
            "disagreementItems": [
                {
                    "memoryKey": coerce_text(item.get("memoryKey")),
                    "summary": normalize_preview(item.get("summary"), 220),
                    "disagreementClass": coerce_text(item.get("disagreementClass")),
                    "proposalPressure": coerce_text(item.get("proposalPressure")),
                }
                for item in (memory_summary.get("disagreementItems") if isinstance(memory_summary.get("disagreementItems"), list) else [])[:6]
                if isinstance(item, dict)
            ],
            "relationshipPatternSummaries": {
                str(key): normalize_preview(value, 220)
                for key, value in (((memory_summary.get("relationshipPatternSummaries") or {}) if isinstance(memory_summary.get("relationshipPatternSummaries"), dict) else {}).items())
                if str(key)
            },
        },
        "front_door_routing": normalize_front_door_routing(raw.get("front_door_routing")),
        "ingress_understanding": normalize_ingress(raw.get("ingress_understanding")),
        "recent_context_referent_resolution": normalize_recent_context(raw.get("recent_context_referent_resolution")),
        "operator_sovereignty_decision": normalize_operator_sovereignty(raw.get("operator_sovereignty_decision")),
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "status": {"type": "string", "enum": list(RESOLUTION_CLASSES)},
            "reply_targeted": {"type": "boolean"},
            "clear_wait": {"type": "boolean"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "summary": {"type": "string"},
            "signals": {"type": "array", "items": {"type": "string"}},
            "reply_source": {"type": "string"},
        },
        "required": [
            "status",
            "reply_targeted",
            "clear_wait",
            "confidence",
            "summary",
            "signals",
            "reply_source",
        ],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned operator reciprocity semantic resolution judge for one operator-visible turn.",
            "Decide only whether the current operator reply semantically addresses the active operator reciprocity wait.",
            "Do not mutate wait state, policy timing, approval law, or message delivery.",
            "",
            "Statuses:",
            "- resolve: the reply clearly addresses and settles the active wait strongly enough to clear it now.",
            "- partially_resolve: the reply materially addresses the wait but leaves bounded follow-up open.",
            "- contest: the reply explicitly pushes back, disagrees, or narrows against the active wait while keeping it open.",
            "- not_resolve: the reply is unrelated or does not materially address the active wait yet.",
            "",
            "Rules:",
            "- Never widen authority.",
            "- Never decide delivery or policy timing.",
            "- Do not rely on one token alone.",
            "- Use transcript evidence and memory only as bounded context, not as proof that the reply is targeted.",
            "- If FRONT_DOOR_ROUTING says reciprocity is not authoritative, prefer not_resolve with reply_targeted=false.",
            "- If RECENT_CONTEXT_REFERENT_RESOLUTION points to an immediate assistant item, do not treat that as a reciprocity reply unless the current reply still clearly answers ACTIVE_WAIT.",
            "- If OPERATOR_SOVEREIGNTY_DECISION says doctrine is active, do not steal the turn for reciprocity.",
            "- clear_wait can only be true for resolve.",
            "- resolve, partially_resolve, and contest normally imply reply_targeted=true.",
            "- If the reply is unrelated, use not_resolve with reply_targeted=false.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def derive_fallback_resolution(parse_input: dict[str, Any]) -> dict[str, Any]:
    wait = parse_input.get("active_wait") if isinstance(parse_input.get("active_wait"), dict) else {}
    return {
        "available": True,
        "status": "not_resolve",
        "reply_targeted": False,
        "clear_wait": False,
        "confidence": 0.0,
        "summary": (
            f"Conservative fallback kept not_resolve for {coerce_text(wait.get('questionKey')) or 'the active reciprocity wait'} because semantic judgment was unavailable."
        ),
        "signals": ["judge_unavailable"],
        "reply_source": "semantic_judge_fallback",
    }


def finalize_resolution(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    status = coerce_text(model_payload.get("status")).lower()
    if status not in RESOLUTION_CLASSES:
        return derive_fallback_resolution(parse_input)
    reply_targeted = bool(model_payload.get("reply_targeted"))
    clear_wait = bool(model_payload.get("clear_wait"))
    if clear_wait:
        status = "resolve"
        reply_targeted = True
    if status in {"resolve", "partially_resolve", "contest"} and not reply_targeted:
        reply_targeted = True
    confidence = clamp01(model_payload.get("confidence"))
    summary = normalize_preview(model_payload.get("summary"), 220)
    if not summary:
        summary = {
            "resolve": "Operator reply semantically resolves the active reciprocity wait.",
            "partially_resolve": "Operator reply partially addresses the active reciprocity wait but does not clear it yet.",
            "contest": "Operator reply contests the active reciprocity wait and keeps it open for bounded follow-up.",
            "not_resolve": "Current operator prompt does not materially address the active reciprocity wait.",
        }[status]
    signals = dedupe_strings(model_payload.get("signals"), max_items=8)
    reply_source = coerce_text(model_payload.get("reply_source")) or "semantic_judge"
    return {
        "available": True,
        "status": status,
        "reply_targeted": reply_targeted,
        "clear_wait": clear_wait,
        "confidence": confidence,
        "summary": summary,
        "signals": signals,
        "reply_source": reply_source,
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
        print(json.dumps({"status": "FAIL", "reason": f"operator reciprocity resolution input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="operator-reciprocity-resolution-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "operator-reciprocity-resolution.schema.json"
        output_path = tmp_dir / "operator-reciprocity-resolution.output.json"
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
            print(
                json.dumps(
                    {
                        "status": "PASS",
                        "latencyMs": latency_ms,
                        "fallbackUsed": True,
                        "reason": coerce_text(proc.stderr) or "codex operator reciprocity resolution judge failed",
                        "semanticResolutionState": derive_fallback_resolution(parse_input),
                    },
                    ensure_ascii=True,
                )
            )
            return 0
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(
                json.dumps(
                    {
                        "status": "PASS",
                        "latencyMs": latency_ms,
                        "fallbackUsed": True,
                        "reason": f"operator reciprocity resolution output parse failed: {exc}",
                        "semanticResolutionState": derive_fallback_resolution(parse_input),
                    },
                    ensure_ascii=True,
                )
            )
            return 0
        try:
            resolution = finalize_resolution(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        except Exception as exc:
            print(
                json.dumps(
                    {
                        "status": "PASS",
                        "latencyMs": latency_ms,
                        "fallbackUsed": True,
                        "reason": f"operator reciprocity resolution output validation failed: {exc}",
                        "semanticResolutionState": derive_fallback_resolution(parse_input),
                    },
                    ensure_ascii=True,
                )
            )
            return 0
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "latencyMs": latency_ms,
                    "fallbackUsed": False,
                    "reason": "",
                    "semanticResolutionState": resolution,
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
