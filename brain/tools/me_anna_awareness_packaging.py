#!/usr/bin/env python3
"""Deterministic operator-facing packaging for awareness deltas."""

from __future__ import annotations

import json
import pathlib
from typing import Any


VOICE_CLASS_DEFAULT = "me_anna_first_person"
PACKAGING_SOURCE_DEFAULT = "controller_deterministic_template_v1"


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def normalize_operator_surface(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "title": normalize_preview(payload.get("title"), 120),
        "message": normalize_preview(payload.get("message"), 700),
        "whyNow": normalize_preview(payload.get("whyNow"), 220),
        "boundedNextAction": normalize_preview(payload.get("boundedNextAction"), 220),
        "stopBoundary": normalize_preview(payload.get("stopBoundary"), 220),
        "voiceClass": coerce_text(payload.get("voiceClass")) or VOICE_CLASS_DEFAULT,
        "packagingState": coerce_text(payload.get("packagingState")) or "ready",
        "packagingSource": coerce_text(payload.get("packagingSource")) or PACKAGING_SOURCE_DEFAULT,
    }


def _candidate_path(workspace: pathlib.Path, candidate_id: str) -> pathlib.Path:
    return workspace / "brain" / "_state" / "learning" / "candidates" / f"{candidate_id}.json"


def _candidate_record(workspace: pathlib.Path, source_ref: str) -> dict[str, Any]:
    candidate_id = coerce_text(source_ref)
    if not candidate_id:
        return {}
    payload = read_json(_candidate_path(workspace, candidate_id), {})
    return payload if isinstance(payload, dict) else {}


def _first_replay_case(candidate: dict[str, Any] | None) -> dict[str, Any]:
    payload = candidate if isinstance(candidate, dict) else {}
    cases = payload.get("replayCases") if isinstance(payload.get("replayCases"), list) else []
    for item in cases:
        if isinstance(item, dict):
            return item
    return {}


def _expected_request_phrase(expected_behavior: dict[str, Any] | None) -> str:
    payload = expected_behavior if isinstance(expected_behavior, dict) else {}
    action_kind = coerce_text(payload.get("actionKind"))
    dispatch_count = int(payload.get("dispatchCount") or 0)
    if action_kind == "timed_commitment":
        if dispatch_count > 1:
            return "a clean timed multi-message request"
        return "a clean timed message request"
    if action_kind == "bounded_followup":
        return "a bounded follow-up request"
    if dispatch_count > 1:
        return "a structured multi-step request"
    return "the cleaner action route"


def _actual_request_phrase(actual_behavior: dict[str, Any] | None) -> str:
    payload = actual_behavior if isinstance(actual_behavior, dict) else {}
    parser_class = coerce_text(payload.get("parserClass"))
    if parser_class == "consequence_boundary":
        return "a boundary or consult problem"
    if parser_class == "world_runtime":
        return "a runtime or truth question"
    if parser_class == "routine":
        return "an ordinary routine prompt"
    if parser_class == "mutation_planning":
        return "a mutation-planning request"
    if parser_class:
        return f"a {parser_class.replace('_', ' ')} interpretation"
    return "the wrong internal route"


def package_awareness_delta(
    workspace: pathlib.Path,
    delta: dict[str, Any] | None,
    runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    item = delta if isinstance(delta, dict) else {}
    delta_class = coerce_text(item.get("deltaClass"))
    summary = coerce_text(item.get("summary"))
    source_ref = coerce_text(item.get("sourceRef"))
    source_class = coerce_text(item.get("sourceClass"))
    candidate = _candidate_record(workspace, source_ref) if source_class.startswith("11d") or source_class == "11d_candidate" else {}
    replay_case = _first_replay_case(candidate)
    expected_behavior = replay_case.get("expectedBehavior") if isinstance(replay_case.get("expectedBehavior"), dict) else {}
    actual_behavior = replay_case.get("actualBehavior") if isinstance(replay_case.get("actualBehavior"), dict) else {}

    if delta_class == "implementation_truth":
        return normalize_operator_surface(
            {
                "title": "I integrated a verified internal change",
                "message": f"I integrated a verified internal change into my live self-understanding: {summary}",
                "whyNow": "This matters because it changes what I can truthfully say about my current implementation floor.",
                "boundedNextAction": "Use my live status or recover surfaces if you want the refreshed controller truth.",
                "stopBoundary": "This is controller-verified internal truth, not a broader external proof claim beyond its evidence.",
            }
        )
    if delta_class == "runtime_topology_change":
        return normalize_operator_surface(
            {
                "title": "I noticed a live change in my runtime topology",
                "message": f"I noticed a live change in my active internal topology: {summary}",
                "whyNow": "This matters because it affects the current shape of my running floor.",
                "boundedNextAction": "Treat my live runtime topology as the current source of truth unless newer controller evidence overrides it.",
                "stopBoundary": "This is a runtime-topology notice, not a claim that every path in that topology is fully proven.",
            }
        )
    if delta_class == "capability_delta":
        return normalize_operator_surface(
            {
                "title": "I noticed a change in what I can currently do",
                "message": f"I noticed a change in my current capability surface: {summary}",
                "whyNow": "This matters because it changes what I can truthfully claim as live right now.",
                "boundedNextAction": "Use the refreshed controller surfaces as the current capability baseline.",
                "stopBoundary": "This is a capability-floor update, not a blanket claim that every related behavior is externally proven.",
            }
        )
    if delta_class == "summary_contradiction":
        return normalize_operator_surface(
            {
                "title": "I corrected stale summary residue",
                "message": f"I corrected a mismatch between older summary residue and fresher controller truth: {summary}",
                "whyNow": "This matters because I should not keep speaking from stale internal residue when fresher truth exists.",
                "boundedNextAction": "Treat the refreshed summary surfaces as the current live account.",
                "stopBoundary": "This is a summary-truth correction, not a new capability claim.",
            }
        )
    if delta_class == "proof_posture_change":
        return normalize_operator_surface(
            {
                "title": "I noticed a change in my current proof posture",
                "message": f"I noticed a change in my current proof posture: {summary}",
                "whyNow": "This matters because it affects what I can responsibly claim as proven versus only implemented.",
                "boundedNextAction": "Read that change as a claim-boundary update, not just an implementation detail.",
                "stopBoundary": "This does not widen authority by itself; it only changes claim posture.",
            }
        )
    if delta_class == "repair_verified":
        return normalize_operator_surface(
            {
                "title": "I confirmed a repair in my current floor",
                "message": f"I confirmed a repair in my current floor: {summary}",
                "whyNow": "This matters because a previously active problem is no longer the best description of my live state.",
                "boundedNextAction": "Treat the repaired state as current unless fresher contradictory evidence appears.",
                "stopBoundary": "This is a repair notice, not a claim that every downstream effect is already proven.",
            }
        )
    if delta_class in {"learning_notice", "regression_detected"}:
        expected_phrase = _expected_request_phrase(expected_behavior)
        actual_phrase = _actual_request_phrase(actual_behavior)
        if source_class == "11d_demotion":
            return normalize_operator_surface(
                {
                    "title": "I noticed a recurring handling problem",
                    "message": f"I noticed a recurring handling problem in one of my learned routes. The live candidate for it had to be demoted because fresher evidence said the route was still wrong.",
                    "whyNow": "This matters because the same route can keep distorting similar requests until it is corrected more carefully.",
                    "boundedNextAction": "Review the learning artifacts before trusting that route again.",
                    "stopBoundary": "This is a handling notice, not a claim that I should automatically perform the requested content.",
                }
            )
        return normalize_operator_surface(
            {
                "title": "I noticed a recurring handling problem",
                "message": f"I noticed a recurring problem in how I handled one of your requests. I treated it like {actual_phrase} instead of {expected_phrase}.",
                "whyNow": "This matters because the same route mistake can keep distorting similar requests until the learning candidate is reviewed.",
                "boundedNextAction": "I opened a bounded learning candidate for review so that route can be tightened without widening authority.",
                "stopBoundary": "This is a notice about handling, not a claim that I should automatically send or endorse the requested content.",
            }
        )
    return normalize_operator_surface(
        {
            "title": "I noticed a change in my current state",
            "message": f"I noticed a change in my current state: {summary}",
            "whyNow": "This matters because it changes the most truthful current account I should give.",
            "boundedNextAction": "Use the refreshed controller surfaces as the current source of truth.",
            "stopBoundary": "This is a bounded awareness notice, not a widened authority claim.",
        }
    )
