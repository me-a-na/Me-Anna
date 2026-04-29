#!/usr/bin/env python3
"""Structured Codex-backed bound-term container ownership judge for ME-ANNA."""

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
    "preserve_active_owner",
    "bind_candidate_container",
    "no_bound_term_override",
    "needs_clarification",
)
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "requested_terms",
    "active_owner",
    "self_routing_shadow",
    "current_focus",
    "current_bound_surface",
    "proposal_continuation_resolution",
    "candidate_containers",
    "front_door_routing",
    "recent_context_referent_resolution",
    "operator_sovereignty_decision",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex bound-term container ownership judge")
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


def normalize_candidate_match(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "requestedTerm": normalize_preview(payload.get("requestedTerm"), 160),
        "matchedToken": normalize_preview(payload.get("matchedToken"), 160),
        "matchedLabel": normalize_preview(payload.get("matchedLabel"), 160),
        "matchedValuePreview": normalize_preview(payload.get("matchedValuePreview"), 220),
        "score": max(0, int(payload.get("score") or 0)),
    }


def normalize_candidate(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "ownerClass": coerce_text(payload.get("ownerClass")),
        "containerSurfaceClass": coerce_text(payload.get("containerSurfaceClass")),
        "containerSurfaceId": coerce_text(payload.get("containerSurfaceId")),
        "containerFacet": coerce_text(payload.get("containerFacet")),
        "containerTopicClass": coerce_text(payload.get("containerTopicClass")),
        "containerTopicId": coerce_text(payload.get("containerTopicId")),
        "containerTopicLabel": normalize_preview(payload.get("containerTopicLabel"), 180),
        "referentId": coerce_text(payload.get("referentId")),
        "referentKind": coerce_text(payload.get("referentKind")),
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "matchedTerms": [
            normalize_candidate_match(item)
            for item in (payload.get("matchedTerms") if isinstance(payload.get("matchedTerms"), list) else [])
            if normalize_candidate_match(item).get("matchedToken") or normalize_candidate_match(item).get("requestedTerm")
        ][:4],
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
        raise ValueError("bound-term container input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"bound-term container input contained forbidden keys: {', '.join(extra)}")
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "requested_terms": dedupe_strings(raw.get("requested_terms"), max_items=6),
        "active_owner": normalize_candidate(raw.get("active_owner")),
        "self_routing_shadow": {
            "interpretationFamily": coerce_text(((raw.get("self_routing_shadow") or {}) if isinstance(raw.get("self_routing_shadow"), dict) else {}).get("interpretationFamily")),
            "summary": normalize_preview(((raw.get("self_routing_shadow") or {}) if isinstance(raw.get("self_routing_shadow"), dict) else {}).get("summary"), 220),
            "winningOwner": coerce_text(((raw.get("self_routing_shadow") or {}) if isinstance(raw.get("self_routing_shadow"), dict) else {}).get("winningOwner")),
        },
        "current_focus": {
            "activeReferentId": coerce_text(((raw.get("current_focus") or {}) if isinstance(raw.get("current_focus"), dict) else {}).get("activeReferentId")),
            "activeReferentLabel": normalize_preview(((raw.get("current_focus") or {}) if isinstance(raw.get("current_focus"), dict) else {}).get("activeReferentLabel"), 180),
            "activeReferentClass": coerce_text(((raw.get("current_focus") or {}) if isinstance(raw.get("current_focus"), dict) else {}).get("activeReferentClass")),
            "activeReferentKind": coerce_text(((raw.get("current_focus") or {}) if isinstance(raw.get("current_focus"), dict) else {}).get("activeReferentKind")),
            "summary": normalize_preview(((raw.get("current_focus") or {}) if isinstance(raw.get("current_focus"), dict) else {}).get("summary"), 220),
        },
        "current_bound_surface": {
            "selfTurnFacet": coerce_text(((raw.get("current_bound_surface") or {}) if isinstance(raw.get("current_bound_surface"), dict) else {}).get("selfTurnFacet")),
            "selfAnswerSurfaceClass": coerce_text(((raw.get("current_bound_surface") or {}) if isinstance(raw.get("current_bound_surface"), dict) else {}).get("selfAnswerSurfaceClass")),
            "selfAnswerSurfaceId": coerce_text(((raw.get("current_bound_surface") or {}) if isinstance(raw.get("current_bound_surface"), dict) else {}).get("selfAnswerSurfaceId")),
            "selfAnswerSurfaceSummary": normalize_preview(((raw.get("current_bound_surface") or {}) if isinstance(raw.get("current_bound_surface"), dict) else {}).get("selfAnswerSurfaceSummary"), 220),
            "selfTopicAnchorSummary": normalize_preview(((raw.get("current_bound_surface") or {}) if isinstance(raw.get("current_bound_surface"), dict) else {}).get("selfTopicAnchorSummary"), 220),
        },
        "proposal_continuation_resolution": {
            "resolutionClass": coerce_text(((raw.get("proposal_continuation_resolution") or {}) if isinstance(raw.get("proposal_continuation_resolution"), dict) else {}).get("resolutionClass")),
            "matchedProposalId": coerce_text(((raw.get("proposal_continuation_resolution") or {}) if isinstance(raw.get("proposal_continuation_resolution"), dict) else {}).get("matchedProposalId")),
            "matchedProposalInstanceId": coerce_text(((raw.get("proposal_continuation_resolution") or {}) if isinstance(raw.get("proposal_continuation_resolution"), dict) else {}).get("matchedProposalInstanceId")),
            "targetSummary": normalize_preview(((raw.get("proposal_continuation_resolution") or {}) if isinstance(raw.get("proposal_continuation_resolution"), dict) else {}).get("targetSummary"), 220),
        },
        "candidate_containers": [
            normalize_candidate(item)
            for item in (raw.get("candidate_containers") if isinstance(raw.get("candidate_containers"), list) else [])
            if normalize_candidate(item).get("containerSurfaceClass")
        ][:4],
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
            "container_surface_class": {"type": "string"},
            "container_surface_id": {"type": "string"},
            "container_facet": {"type": "string"},
            "matched_term": {"type": "string"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "rationale_short": {"type": "string"},
        },
        "required": [
            "resolution_class",
            "container_surface_class",
            "container_surface_id",
            "container_facet",
            "matched_term",
            "confidence",
            "rationale_short",
        ],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned bound-term container ownership judge for one operator-visible ME-ANNA turn.",
            "Decide only which currently plausible container owns the requested term or phrase.",
            "Do not decide general routing, authority, transport, or delivery.",
            "",
            "Resolution classes:",
            "- preserve_active_owner: keep the stronger active owner container; the phrase should be interpreted inside that active proposal/runtime/update/topology owner.",
            "- bind_candidate_container: explicitly bind one listed candidate container that is not the active owner.",
            "- no_bound_term_override: do not perform a bound-term override for this turn.",
            "- needs_clarification: the phrase could reasonably refer to multiple listed containers and should be clarified.",
            "",
            "Rules:",
            "- Prefer preserve_active_owner over stale lexical echo reuse.",
            "- Only choose bind_candidate_container when the prompt clearly refers to that other container strongly enough to justify rebinding.",
            "- Prefer no_bound_term_override over guessing.",
            "- Do not widen authority.",
            "- Do not treat one repeated token alone as proof that an older container owns the turn.",
            "- If FRONT_DOOR_ROUTING says bound-term is not authoritative, prefer no_bound_term_override.",
            "- If RECENT_CONTEXT_REFERENT_RESOLUTION points to an immediate assistant item, do not let stale bound-term residue steal the turn.",
            "- If OPERATOR_SOVEREIGNTY_DECISION says doctrine is active, bound-term may only narrow inside that stronger owner, not replace it.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def candidate_key(item: dict[str, Any]) -> tuple[str, str]:
    return (coerce_text(item.get("containerSurfaceClass")), coerce_text(item.get("containerSurfaceId")))


def find_candidate(parse_input: dict[str, Any], surface_class: str, surface_id: str) -> dict[str, Any]:
    desired_class = coerce_text(surface_class)
    desired_id = coerce_text(surface_id)
    for item in (parse_input.get("candidate_containers") if isinstance(parse_input.get("candidate_containers"), list) else []):
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("containerSurfaceClass")) != desired_class:
            continue
        if desired_id and coerce_text(item.get("containerSurfaceId")) != desired_id:
            continue
        return item
    return {}


def derive_fallback_resolution(parse_input: dict[str, Any]) -> dict[str, Any]:
    active_owner = parse_input.get("active_owner") if isinstance(parse_input.get("active_owner"), dict) else {}
    if coerce_text(active_owner.get("containerSurfaceClass")):
        return {
            "resolution_class": "preserve_active_owner",
            "container_surface_class": coerce_text(active_owner.get("containerSurfaceClass")),
            "container_surface_id": coerce_text(active_owner.get("containerSurfaceId")),
            "container_facet": coerce_text(active_owner.get("containerFacet")),
            "matched_term": coerce_text(((active_owner.get("matchedTerms") or []) if isinstance(active_owner.get("matchedTerms"), list) else [{}])[0].get("requestedTerm") if (active_owner.get("matchedTerms") if isinstance(active_owner.get("matchedTerms"), list) else []) else ""),
            "confidence": 0.0,
            "rationale_short": "Conservative fallback preserved the stronger active owner because bound-term container semantics were unavailable.",
        }
    return {
        "resolution_class": "no_bound_term_override",
        "container_surface_class": "",
        "container_surface_id": "",
        "container_facet": "",
        "matched_term": "",
        "confidence": 0.0,
        "rationale_short": "Conservative fallback declined a bound-term override because bound-term container semantics were unavailable.",
    }


def finalize_resolution(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    resolution_class = coerce_text(model_payload.get("resolution_class")).lower()
    if resolution_class not in RESOLUTION_CLASSES:
        return derive_fallback_resolution(parse_input)
    active_owner = parse_input.get("active_owner") if isinstance(parse_input.get("active_owner"), dict) else {}
    container_surface_class = coerce_text(model_payload.get("container_surface_class"))
    container_surface_id = coerce_text(model_payload.get("container_surface_id"))
    container_facet = coerce_text(model_payload.get("container_facet"))
    matched_term = normalize_preview(model_payload.get("matched_term"), 160)
    if resolution_class == "preserve_active_owner":
        if not coerce_text(active_owner.get("containerSurfaceClass")):
            return derive_fallback_resolution(parse_input)
        container_surface_class = coerce_text(active_owner.get("containerSurfaceClass"))
        container_surface_id = coerce_text(active_owner.get("containerSurfaceId"))
        container_facet = coerce_text(active_owner.get("containerFacet"))
        if not matched_term:
            matched_terms = active_owner.get("matchedTerms") if isinstance(active_owner.get("matchedTerms"), list) else []
            matched_term = coerce_text((matched_terms[0] if matched_terms and isinstance(matched_terms[0], dict) else {}).get("requestedTerm"))
    elif resolution_class == "bind_candidate_container":
        candidate = find_candidate(parse_input, container_surface_class, container_surface_id)
        if not candidate:
            return derive_fallback_resolution(parse_input)
        container_surface_class = coerce_text(candidate.get("containerSurfaceClass"))
        container_surface_id = coerce_text(candidate.get("containerSurfaceId"))
        container_facet = coerce_text(candidate.get("containerFacet"))
        if not matched_term:
            matched_terms = candidate.get("matchedTerms") if isinstance(candidate.get("matchedTerms"), list) else []
            matched_term = coerce_text((matched_terms[0] if matched_terms and isinstance(matched_terms[0], dict) else {}).get("requestedTerm"))
    elif resolution_class in {"no_bound_term_override", "needs_clarification"}:
        if resolution_class == "no_bound_term_override":
            container_surface_class = ""
            container_surface_id = ""
            container_facet = ""
            matched_term = ""
    confidence = clamp01(model_payload.get("confidence"))
    rationale_short = normalize_preview(model_payload.get("rationale_short"), 220) or derive_fallback_resolution(parse_input)["rationale_short"]
    return {
        "resolution_class": resolution_class,
        "container_surface_class": container_surface_class,
        "container_surface_id": container_surface_id,
        "container_facet": container_facet,
        "matched_term": matched_term,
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
        print(json.dumps({"status": "FAIL", "reason": f"bound-term container input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="bound-term-container-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "bound-term-container.schema.json"
        output_path = tmp_dir / "bound-term-container.output.json"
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
                        "reason": coerce_text(proc.stderr) or "codex bound-term container judge failed",
                        "boundTermContainerResolution": derive_fallback_resolution(parse_input),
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
                        "reason": f"bound-term container output parse failed: {exc}",
                        "boundTermContainerResolution": derive_fallback_resolution(parse_input),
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
                        "reason": f"bound-term container output validation failed: {exc}",
                        "boundTermContainerResolution": derive_fallback_resolution(parse_input),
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
                    "boundTermContainerResolution": resolution,
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
