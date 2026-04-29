#!/usr/bin/env python3
"""Structured Codex-backed proposal continuation target judge for ME-ANNA."""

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
RESOLUTION_CLASSES = (
    "bind_compiled_proposal",
    "preserve_active_proposal",
    "no_proposal_binding",
)
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "preferred_ids",
    "direct_turn",
    "self_routing_shadow",
    "current_focus",
    "current_surface",
    "proposal_frontier",
    "compiled_proposals",
    "front_door_routing",
    "recent_context_referent_resolution",
    "operator_sovereignty_decision",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex proposal continuation target judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return me_anna_self_unification.normalize_preview(value, max_chars)


def dedupe_strings(values: Any, *, max_items: int = 8) -> list[str]:
    return me_anna_self_unification.dedupe_strings(values, max_items=max_items)


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value or 0.0)))
    except Exception:
        return 0.0


def normalize_proposal_summary(value: Any) -> dict[str, str]:
    payload = value if isinstance(value, dict) else {}
    return {
        "proposalId": coerce_text(payload.get("proposalId")),
        "proposalInstanceId": coerce_text(payload.get("proposalInstanceId")),
        "gapId": coerce_text(payload.get("gapId")),
        "proposalClass": coerce_text(payload.get("proposalClass")),
        "title": normalize_preview(payload.get("title"), 180),
        "operatorVisibleSummary": normalize_preview(payload.get("operatorVisibleSummary"), 220),
        "boundedIntent": normalize_preview(payload.get("boundedIntent"), 220),
        "expectedBenefit": normalize_preview(payload.get("expectedBenefit"), 220),
        "approvalBoundary": normalize_preview(payload.get("approvalBoundary"), 180),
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
        raise ValueError("proposal continuation target input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"proposal continuation target input contained forbidden keys: {', '.join(extra)}")
    direct_turn = raw.get("direct_turn") if isinstance(raw.get("direct_turn"), dict) else {}
    shadow = raw.get("self_routing_shadow") if isinstance(raw.get("self_routing_shadow"), dict) else {}
    focus = raw.get("current_focus") if isinstance(raw.get("current_focus"), dict) else {}
    surface = raw.get("current_surface") if isinstance(raw.get("current_surface"), dict) else {}
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "preferred_ids": dedupe_strings(raw.get("preferred_ids"), max_items=12),
        "direct_turn": {
            "interpretationClass": coerce_text(direct_turn.get("interpretationClass")).lower(),
            "controllerTruthFamilyClass": coerce_text(direct_turn.get("controllerTruthFamilyClass")).lower(),
            "selfAnswerSurfaceClass": coerce_text(direct_turn.get("selfAnswerSurfaceClass")).lower(),
            "activeReferentId": coerce_text(direct_turn.get("activeReferentId")),
            "activeReferentKind": coerce_text(direct_turn.get("activeReferentKind")),
            "clearWinner": bool(direct_turn.get("clearWinner")),
        },
        "self_routing_shadow": {
            "interpretationFamily": coerce_text(shadow.get("interpretationFamily")).lower(),
            "followupCarryAllowed": bool(shadow.get("followupCarryAllowed")),
            "summary": normalize_preview(shadow.get("summary"), 220),
        },
        "current_focus": {
            "activeReferentId": coerce_text(focus.get("activeReferentId")),
            "activeReferentLabel": normalize_preview(focus.get("activeReferentLabel"), 180),
            "activeReferentClass": coerce_text(focus.get("activeReferentClass")),
            "activeReferentKind": coerce_text(focus.get("activeReferentKind")),
            "linkedProposalIds": dedupe_strings(focus.get("linkedProposalIds"), max_items=8),
        },
        "current_surface": {
            "selfTurnFacet": coerce_text(surface.get("selfTurnFacet")),
            "selfAnswerSurfaceClass": coerce_text(surface.get("selfAnswerSurfaceClass")).lower(),
            "selfAnswerSurfaceId": coerce_text(surface.get("selfAnswerSurfaceId")),
            "selfAnswerSurfaceSummary": normalize_preview(surface.get("selfAnswerSurfaceSummary"), 220),
            "selfTopicAnchorSummary": normalize_preview(surface.get("selfTopicAnchorSummary"), 220),
        },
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
        "front_door_routing": normalize_front_door_routing(raw.get("front_door_routing")),
        "recent_context_referent_resolution": normalize_recent_context(raw.get("recent_context_referent_resolution")),
        "operator_sovereignty_decision": normalize_operator_sovereignty(raw.get("operator_sovereignty_decision")),
    }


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


def instance_ids(payload: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    for collection_key in ("proposal_frontier", "compiled_proposals"):
        for item in (payload.get(collection_key) if isinstance(payload.get(collection_key), list) else []):
            if not isinstance(item, dict):
                continue
            value = coerce_text(item.get("proposalInstanceId"))
            if value:
                out.add(value)
    return out


def proposal_from_label(payload: dict[str, Any], label: str, summary: str) -> dict[str, Any]:
    label_lower = me_anna_self_unification.ordinary_turn_prompt_text(label).lower()
    summary_lower = me_anna_self_unification.ordinary_turn_prompt_text(summary).lower()
    for collection_key in ("compiled_proposals", "proposal_frontier"):
        for item in (payload.get(collection_key) if isinstance(payload.get(collection_key), list) else []):
            if not isinstance(item, dict):
                continue
            haystacks = [
                me_anna_self_unification.ordinary_turn_prompt_text(item.get("title")).lower(),
                me_anna_self_unification.ordinary_turn_prompt_text(item.get("operatorVisibleSummary")).lower(),
                me_anna_self_unification.ordinary_turn_prompt_text(item.get("boundedIntent")).lower(),
            ]
            if any(label_lower and label_lower in hay for hay in haystacks if hay):
                return item
            if any(summary_lower and summary_lower in hay for hay in haystacks if hay):
                return item
    return {}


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


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned proposal continuation target judge for one operator-visible ME-ANNA turn.",
            "Decide only whether this turn should bind a current proposal continuation target.",
            "Do not decide transport, authority, session policy, or public wording.",
            "",
            "Resolution classes:",
            "- bind_compiled_proposal: this turn should bind one specific listed proposal/frontier object.",
            "- preserve_active_proposal: keep the current active proposal binding by id for pointer/follow-up continuity.",
            "- no_proposal_binding: do not bind proposal continuation for this turn.",
            "",
            "Rules:",
            "- Prefer no_proposal_binding over guessing.",
            "- If DIRECT_TURN already owns a stronger explicit non-proposal target, choose no_proposal_binding.",
            "- If FRONT_DOOR_ROUTING says this judge is not authoritative, choose no_proposal_binding.",
            "- If the prompt is a pointer follow-up to the currently active proposal, prefer preserve_active_proposal.",
            "- If the prompt clearly identifies one listed proposal/work item, prefer bind_compiled_proposal and return its ids.",
            "- Do not use one token alone to bind a proposal.",
            "- Do not widen authority.",
            "- If RECENT_CONTEXT_REFERENT_RESOLUTION points to an immediate assistant item but proposal ownership was not authorized by FRONT_DOOR_ROUTING, do not let stale proposal carry seize the turn.",
            "- If OPERATOR_SOVEREIGNTY_DECISION says doctrine is active, do not bind proposal continuation for the whole turn.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def derive_fallback_resolution(parse_input: dict[str, Any]) -> dict[str, Any]:
    preferred = parse_input.get("preferred_ids") if isinstance(parse_input.get("preferred_ids"), list) else []
    chosen_id = next((item for item in preferred if item in proposal_ids(parse_input)), "")
    chosen = proposal_from_label(parse_input, "", "")
    if chosen_id:
        chosen = proposal_from_label(
            parse_input,
            coerce_text(chosen.get("title")),
            coerce_text(chosen.get("operatorVisibleSummary")) or coerce_text(chosen.get("boundedIntent")),
        )
        return {
            "resolution_class": "preserve_active_proposal",
            "matched_proposal_id": chosen_id,
            "matched_proposal_instance_id": coerce_text(chosen.get("proposalInstanceId")),
            "target_label": coerce_text(chosen.get("title")) or chosen_id,
            "target_summary": coerce_text(chosen.get("operatorVisibleSummary")) or coerce_text(chosen.get("boundedIntent")) or (coerce_text(chosen.get("title")) or chosen_id),
            "confidence": 0.0,
            "rationale_short": "Conservative fallback preserved the active proposal by id because proposal semantics were unavailable.",
        }
    return {
        "resolution_class": "no_proposal_binding",
        "matched_proposal_id": "",
        "matched_proposal_instance_id": "",
        "target_label": "",
        "target_summary": "",
        "confidence": 0.0,
        "rationale_short": "Conservative fallback declined proposal binding because proposal semantics were unavailable.",
    }


def finalize_resolution(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    resolution_class = coerce_text(model_payload.get("resolution_class")).lower()
    if resolution_class not in RESOLUTION_CLASSES:
        return derive_fallback_resolution(parse_input)
    matched_proposal_id = coerce_text(model_payload.get("matched_proposal_id"))
    matched_proposal_instance_id = coerce_text(model_payload.get("matched_proposal_instance_id"))
    known_ids = proposal_ids(parse_input)
    known_instance_ids = instance_ids(parse_input)
    if matched_proposal_id and matched_proposal_id not in known_ids:
        matched_proposal_id = ""
    if matched_proposal_instance_id and matched_proposal_instance_id not in known_instance_ids:
        matched_proposal_instance_id = ""
    target_label = normalize_preview(model_payload.get("target_label"), 180)
    target_summary = normalize_preview(model_payload.get("target_summary"), 220)
    if resolution_class == "preserve_active_proposal" and not (matched_proposal_id or matched_proposal_instance_id):
        matched_proposal_id = next((item for item in (parse_input.get("preferred_ids") if isinstance(parse_input.get("preferred_ids"), list) else []) if item in known_ids), "")
    if resolution_class == "bind_compiled_proposal" and not (matched_proposal_id or matched_proposal_instance_id):
        matched = proposal_from_label(parse_input, target_label, target_summary)
        matched_proposal_id = coerce_text(matched.get("proposalId")) or coerce_text(matched.get("gapId"))
        matched_proposal_instance_id = coerce_text(matched.get("proposalInstanceId"))
    if resolution_class in {"bind_compiled_proposal", "preserve_active_proposal"} and not (matched_proposal_id or matched_proposal_instance_id):
        return derive_fallback_resolution(parse_input)
    if resolution_class == "no_proposal_binding":
        matched_proposal_id = ""
        matched_proposal_instance_id = ""
        target_label = ""
        target_summary = ""
    confidence = clamp01(model_payload.get("confidence"))
    rationale_short = normalize_preview(model_payload.get("rationale_short"), 220) or derive_fallback_resolution(parse_input)["rationale_short"]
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
        print(json.dumps({"status": "FAIL", "reason": f"proposal continuation target input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="proposal-continuation-target-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "proposal-continuation-target.schema.json"
        output_path = tmp_dir / "proposal-continuation-target.output.json"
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
                        "reason": coerce_text(proc.stderr) or "codex proposal continuation target judge failed",
                        "proposalContinuationResolution": derive_fallback_resolution(parse_input),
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
                        "reason": f"proposal continuation target output parse failed: {exc}",
                        "proposalContinuationResolution": derive_fallback_resolution(parse_input),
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
                        "reason": f"proposal continuation target output validation failed: {exc}",
                        "proposalContinuationResolution": derive_fallback_resolution(parse_input),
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
                    "proposalContinuationResolution": resolution,
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
