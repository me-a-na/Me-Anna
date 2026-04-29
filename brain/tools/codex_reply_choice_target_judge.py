#!/usr/bin/env python3
"""Structured Codex-backed reply-choice target judge for ME-ANNA."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import tempfile
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_self_unification


INPUT_VERSION = "v1"
RESOLUTION_CLASSES = (
    "preserve_source_surface",
    "proposal_target",
    "defer_to_explicit_prompt_target",
)
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "session_key",
    "selected_options",
    "anchor_source",
    "direct_turn",
    "proposal_frontier",
    "compiled_proposals",
    "previous_focus",
    "current_surface",
    "front_door_routing",
    "recent_context_referent_resolution",
    "operator_sovereignty_decision",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex reply-choice target judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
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


def dedupe_strings(values: Any, *, max_items: int = 8) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    for item in values:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", errors="replace")).hexdigest()


def normalize_option(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "optionNumber": max(0, int(payload.get("optionNumber") or 0)),
        "label": normalize_preview(payload.get("label"), 180),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_anchor_source(value: Any) -> dict[str, str]:
    payload = value if isinstance(value, dict) else {}
    return {
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "sourcePromptPreview": normalize_preview(payload.get("sourcePromptPreview"), 180),
        "sourceConsultClass": coerce_text(payload.get("sourceConsultClass")),
        "sourceConsultTarget": coerce_text(payload.get("sourceConsultTarget")),
        "sourceSelfTurnFacet": coerce_text(payload.get("sourceSelfTurnFacet")),
        "sourceSelfAnswerSurfaceClass": coerce_text(payload.get("sourceSelfAnswerSurfaceClass")),
    }


def normalize_direct_turn(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "interpretationClass": coerce_text(payload.get("interpretationClass")),
        "mainDirectTurnClass": coerce_text(payload.get("mainDirectTurnClass")),
        "controllerTruthFamilyClass": coerce_text(payload.get("controllerTruthFamilyClass")),
        "selfAnswerSurfaceClass": coerce_text(payload.get("selfAnswerSurfaceClass")),
        "activeReferentId": coerce_text(payload.get("activeReferentId")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "needsClarification": bool(payload.get("needsClarification")),
        "clarificationQuestion": normalize_preview(payload.get("clarificationQuestion"), 180),
    }


def normalize_proposal_summary(value: Any) -> dict[str, str]:
    payload = value if isinstance(value, dict) else {}
    return {
        "proposalId": coerce_text(payload.get("proposalId")),
        "proposalInstanceId": coerce_text(payload.get("proposalInstanceId")),
        "gapId": coerce_text(payload.get("gapId")),
        "title": normalize_preview(payload.get("title"), 180),
        "operatorVisibleSummary": normalize_preview(payload.get("operatorVisibleSummary"), 220),
        "boundedIntent": normalize_preview(payload.get("boundedIntent"), 220),
        "expectedBenefit": normalize_preview(payload.get("expectedBenefit"), 220),
        "approvalBoundary": normalize_preview(payload.get("approvalBoundary"), 180),
    }


def normalize_previous_focus(value: Any) -> dict[str, str]:
    payload = value if isinstance(value, dict) else {}
    return {
        "activeReferentLabel": normalize_preview(payload.get("activeReferentLabel"), 180),
        "activeReferentClass": coerce_text(payload.get("activeReferentClass")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "currentTurnAnchor": normalize_preview(payload.get("currentTurnAnchor"), 180),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_current_surface(value: Any) -> dict[str, str]:
    payload = value if isinstance(value, dict) else {}
    return {
        "selfTurnFacet": coerce_text(payload.get("selfTurnFacet")),
        "selfAnswerSurfaceClass": coerce_text(payload.get("selfAnswerSurfaceClass")),
        "selfAnswerSurfaceId": coerce_text(payload.get("selfAnswerSurfaceId")),
        "selfAnswerSurfaceSummary": normalize_preview(payload.get("selfAnswerSurfaceSummary"), 220),
        "selfTopicAnchorSummary": normalize_preview(payload.get("selfTopicAnchorSummary"), 220),
    }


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


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("reply-choice target judge input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"reply-choice target judge input contained forbidden keys: {', '.join(extra)}")
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "session_key": coerce_text(raw.get("session_key")),
        "selected_options": [
            normalize_option(item)
            for item in (raw.get("selected_options") if isinstance(raw.get("selected_options"), list) else [])
            if normalize_option(item).get("optionNumber")
        ][:8],
        "anchor_source": normalize_anchor_source(raw.get("anchor_source")),
        "direct_turn": normalize_direct_turn(raw.get("direct_turn")),
        "proposal_frontier": [
            normalize_proposal_summary(item)
            for item in (raw.get("proposal_frontier") if isinstance(raw.get("proposal_frontier"), list) else [])
            if any(coerce_text((item if isinstance(item, dict) else {}).get(key)) for key in ("proposalId", "proposalInstanceId", "gapId", "title"))
        ][:8],
        "compiled_proposals": [
            normalize_proposal_summary(item)
            for item in (raw.get("compiled_proposals") if isinstance(raw.get("compiled_proposals"), list) else [])
            if any(coerce_text((item if isinstance(item, dict) else {}).get(key)) for key in ("proposalId", "proposalInstanceId", "gapId", "title"))
        ][:12],
        "previous_focus": normalize_previous_focus(raw.get("previous_focus")),
        "current_surface": normalize_current_surface(raw.get("current_surface")),
        "front_door_routing": normalize_front_door_routing(raw.get("front_door_routing")),
        "recent_context_referent_resolution": normalize_recent_context(raw.get("recent_context_referent_resolution")),
        "operator_sovereignty_decision": normalize_operator_sovereignty(raw.get("operator_sovereignty_decision")),
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "resolution_class": {"type": "string", "enum": list(RESOLUTION_CLASSES)},
            "matched_proposal_id": {"type": "string"},
            "matched_proposal_instance_id": {"type": "string"},
            "target_label": {"type": "string"},
            "target_summary": {"type": "string"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "rationale_short": {"type": "string"},
        },
        "required": [
            "resolution_class",
            "matched_proposal_id",
            "matched_proposal_instance_id",
            "target_label",
            "target_summary",
            "confidence",
            "rationale_short",
        ],
    }


def selected_option_summary(payload: dict[str, Any]) -> str:
    labels = [
        coerce_text(item.get("label")) or coerce_text(item.get("summary"))
        for item in (payload.get("selected_options") if isinstance(payload.get("selected_options"), list) else [])
        if isinstance(item, dict)
    ]
    return normalize_preview(" / ".join(item for item in labels if item), 220)


def proposal_ids(payload: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    for collection_key in ("proposal_frontier", "compiled_proposals"):
        for item in (payload.get(collection_key) if isinstance(payload.get(collection_key), list) else []):
            if not isinstance(item, dict):
                continue
            for key in ("proposalId", "proposalInstanceId", "gapId"):
                value = coerce_text(item.get(key))
                if value:
                    out.add(value)
    return out


def proposal_instance_ids(payload: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    for collection_key in ("proposal_frontier", "compiled_proposals"):
        for item in (payload.get(collection_key) if isinstance(payload.get(collection_key), list) else []):
            if not isinstance(item, dict):
                continue
            value = coerce_text(item.get("proposalInstanceId"))
            if value:
                out.add(value)
    return out


def build_prompt(payload: dict[str, Any]) -> str:
    payload_json = json.dumps(payload, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned reply-choice target judge for one operator-visible continuation turn.",
            "Decide only the semantic target of the already-active selected reply choice.",
            "Do not decide general routing, authority, or execution policy.",
            "",
            "Return one of:",
            "- preserve_source_surface: keep the source self surface/facet; the selected option is descriptive, scalar, or explanatory rather than a concrete next task/proposal target.",
            "- proposal_target: the selected option should become a controller-owned proposal-like target for continuation, even if no real compiled proposal object matches yet.",
            "- defer_to_explicit_prompt_target: the current operator prompt already establishes a stronger explicit target than the selected option.",
            "",
            "Rules:",
            "- Do not widen authority.",
            "- Do not infer a proposal target from one token alone.",
            "- If the prompt clearly shifts to a stronger explicit target that is already represented in DIRECT_TURN, return defer_to_explicit_prompt_target.",
            "- FRONT_DOOR_ROUTING decides whether reply-choice is authoritative or only constrained context. Do not widen beyond that contract.",
            "- If the selected option reads like a concrete bounded next step, repair, upgrade, comparison, rollout, or work item, prefer proposal_target.",
            "- If the selected option is descriptive identity/doctrine/runtime exposition, prefer preserve_source_surface.",
            "- RECENT_CONTEXT_REFERENT_RESOLUTION may refine which selected item is active; use it as bounded context, not as a competing owner.",
            "- If OPERATOR_SOVEREIGNTY_DECISION says doctrine is active, keep target semantics narrow and do not reinterpret the whole turn as reply-choice-only continuity.",
            "- If a listed proposal/frontier object clearly matches the selected option, include its proposal id or proposal instance id.",
            "- If no listed proposal clearly matches, you may still return proposal_target with empty matched ids.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            payload_json,
        ]
    ).strip()


def derive_fallback_resolution(parse_input: dict[str, Any]) -> dict[str, Any]:
    selected_summary = selected_option_summary(parse_input)
    return {
        "resolution_class": "preserve_source_surface",
        "matched_proposal_id": "",
        "matched_proposal_instance_id": "",
        "target_label": selected_summary,
        "target_summary": selected_summary,
        "confidence": 0.0,
        "rationale_short": "Conservative fallback preserved the source self surface because reply-choice target semantics were unavailable.",
    }


def finalize_resolution(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    selected_summary = selected_option_summary(parse_input)
    resolution_class = coerce_text(model_payload.get("resolution_class")).lower()
    if resolution_class not in RESOLUTION_CLASSES:
        return derive_fallback_resolution(parse_input)
    matched_proposal_id = coerce_text(model_payload.get("matched_proposal_id"))
    matched_proposal_instance_id = coerce_text(model_payload.get("matched_proposal_instance_id"))
    if matched_proposal_id and matched_proposal_id not in proposal_ids(parse_input):
        matched_proposal_id = ""
    if matched_proposal_instance_id and matched_proposal_instance_id not in proposal_instance_ids(parse_input):
        matched_proposal_instance_id = ""
    if resolution_class != "proposal_target":
        matched_proposal_id = ""
        matched_proposal_instance_id = ""
    target_label = normalize_preview(model_payload.get("target_label"), 180) or selected_summary
    target_summary = normalize_preview(model_payload.get("target_summary"), 220) or selected_summary
    confidence = max(0.0, min(1.0, float(model_payload.get("confidence") or 0.0)))
    rationale_short = normalize_preview(model_payload.get("rationale_short"), 220)
    if not rationale_short:
        rationale_short = derive_fallback_resolution(parse_input)["rationale_short"]
    return {
        "resolution_class": resolution_class,
        "matched_proposal_id": matched_proposal_id,
        "matched_proposal_instance_id": matched_proposal_instance_id,
        "target_label": target_label,
        "target_summary": target_summary,
        "confidence": confidence,
        "rationale_short": rationale_short,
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
        print(json.dumps({"status": "FAIL", "reason": f"reply-choice target input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="reply-choice-target-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "reply-choice-target.schema.json"
        output_path = tmp_dir / "reply-choice-target.output.json"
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
                        "reason": coerce_text(proc.stderr) or "codex reply-choice target judge failed",
                        "replyChoiceTargetResolution": derive_fallback_resolution(parse_input),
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
                        "reason": f"reply-choice target output parse failed: {exc}",
                        "replyChoiceTargetResolution": derive_fallback_resolution(parse_input),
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
                        "reason": f"reply-choice target output validation failed: {exc}",
                        "replyChoiceTargetResolution": derive_fallback_resolution(parse_input),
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
                    "replyChoiceTargetResolution": resolution,
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
