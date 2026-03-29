#!/usr/bin/env python3
"""Deterministic policy layer for the ME-ANNA semantic router."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from router_context_registry import (
    all_context_slice_ids,
    all_family_ids,
    allowed_modifier_families_for_family,
    always_on_context_slice_ids,
    default_context_slices_for_family,
)


REQUESTED_MODES = (
    "report",
    "inspect",
    "propose",
    "plan",
    "implement",
    "confirm_execute",
    "unknown",
)

CHANGE_TARGETS = (
    "none",
    "code",
    "router",
    "prompt",
    "config",
    "plan",
    "memory_structure",
    "sensor_config",
)

INVOCATION_CLASSES = (
    "deterministic_bypass",
    "declared_family",
    "semantic_route",
)


@dataclass(frozen=True)
class RouteFrame:
    primary_family: str
    modifier_families: tuple[str, ...]
    requested_mode: str
    change_target: str
    confidence: float
    context_slices: tuple[str, ...]
    heavy_mutation_unlocked: bool
    invocation_class: str
    reasoning: str = ""
    suppressed_triggers: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_family(value: Any) -> str:
    normalized = str(value or "").strip().lower()
    if normalized not in all_family_ids():
        return "awareness_self"
    return normalized


def _normalize_modifier_families(values: Any, primary_family: str) -> tuple[str, ...]:
    if isinstance(values, list):
        raw = [str(item or "").strip().lower() for item in values]
    else:
        raw = [str(values or "").strip().lower()] if str(values or "").strip() else []
    allowed = set(allowed_modifier_families_for_family(primary_family))
    out: list[str] = []
    for item in raw:
        if not item or item == primary_family or item not in allowed or item in out:
            continue
        out.append(item)
    return tuple(out)


def _normalize_requested_mode(value: Any) -> str:
    normalized = str(value or "").strip().lower()
    if normalized not in REQUESTED_MODES:
        return "unknown"
    return normalized


def _normalize_change_target(value: Any) -> str:
    normalized = str(value or "").strip().lower()
    if normalized not in CHANGE_TARGETS:
        return "none"
    return normalized


def _normalize_confidence(value: Any) -> float:
    try:
        confidence = float(value)
    except Exception:
        confidence = 0.0
    return max(0.0, min(1.0, confidence))


def _normalize_invocation_class(value: Any) -> str:
    normalized = str(value or "").strip().lower()
    if normalized not in INVOCATION_CLASSES:
        return "semantic_route"
    return normalized


def heavy_mutation_should_unlock(primary_family: str, requested_mode: str, change_target: str, confidence: float) -> bool:
    if primary_family != "mutation_planning_coding":
        return False
    if requested_mode not in {"propose", "plan", "implement", "confirm_execute"}:
        return False
    if change_target == "none":
        return False
    return confidence >= 0.8


def resolve_context_slices(
    *,
    primary_family: str,
    modifier_families: tuple[str, ...],
    requested_mode: str,
    change_target: str,
    confidence: float,
) -> tuple[str, ...]:
    ordered: list[str] = list(always_on_context_slice_ids())
    for slice_id in default_context_slices_for_family(primary_family):
        if slice_id not in ordered:
            ordered.append(slice_id)
    for modifier_family in modifier_families:
        for slice_id in default_context_slices_for_family(modifier_family):
            if slice_id not in ordered and slice_id != "mutation_workspace_heavy":
                ordered.append(slice_id)
    if primary_family == "mutation_planning_coding" and "mutation_signal_summary" not in ordered:
        ordered.append("mutation_signal_summary")
    if heavy_mutation_should_unlock(primary_family, requested_mode, change_target, confidence):
        ordered.append("mutation_workspace_heavy")
    legal = set(all_context_slice_ids())
    return tuple(item for item in ordered if item in legal)


def build_route_frame(payload: dict[str, Any]) -> RouteFrame:
    primary_family = _normalize_family(payload.get("primary_family"))
    requested_mode = _normalize_requested_mode(payload.get("requested_mode"))
    change_target = _normalize_change_target(payload.get("change_target"))
    confidence = _normalize_confidence(payload.get("confidence"))
    modifier_families = _normalize_modifier_families(payload.get("modifier_families"), primary_family)
    invocation_class = _normalize_invocation_class(payload.get("invocation_class"))
    context_slices = resolve_context_slices(
        primary_family=primary_family,
        modifier_families=modifier_families,
        requested_mode=requested_mode,
        change_target=change_target,
        confidence=confidence,
    )
    heavy_mutation_unlocked = "mutation_workspace_heavy" in context_slices
    reasoning = str(payload.get("reasoning") or "").strip()
    suppressed_triggers = tuple(
        item
        for item in [str(token or "").strip() for token in list(payload.get("suppressed_triggers") or [])]
        if item
    )
    return RouteFrame(
        primary_family=primary_family,
        modifier_families=modifier_families,
        requested_mode=requested_mode,
        change_target=change_target,
        confidence=confidence,
        context_slices=context_slices,
        heavy_mutation_unlocked=heavy_mutation_unlocked,
        invocation_class=invocation_class,
        reasoning=reasoning,
        suppressed_triggers=suppressed_triggers,
    )


def declared_family_frame(family_id: str, *, requested_mode: str = "report") -> RouteFrame:
    return build_route_frame(
        {
            "primary_family": family_id,
            "modifier_families": [],
            "requested_mode": requested_mode,
            "change_target": "none",
            "confidence": 0.99,
            "invocation_class": "declared_family",
            "reasoning": "Declared-family invocation bypassed open-ended semantic classification.",
            "suppressed_triggers": [],
        }
    )


def deterministic_bypass_frame(reasoning: str = "") -> RouteFrame:
    return build_route_frame(
        {
            "primary_family": "world_runtime",
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 1.0,
            "invocation_class": "deterministic_bypass",
            "reasoning": reasoning or "Deterministic controller/body path: no semantic routing required.",
            "suppressed_triggers": [],
        }
    )
