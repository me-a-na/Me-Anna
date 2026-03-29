#!/usr/bin/env python3
"""Shared reasoning-tier policy for ME-ANNA helper organs."""

from __future__ import annotations

from typing import Any


REASONING_LEVELS = ("low", "medium", "high", "xhigh")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_reasoning_level(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in REASONING_LEVELS else ""


def semantic_gating_reasoning(value: Any) -> str:
    """Fast semantic gates must not drift below high."""
    normalized = normalize_reasoning_level(value)
    if normalized == "xhigh":
        return "xhigh"
    return "high"


def deep_cognition_reasoning(value: Any) -> str:
    """Deep reflective organs should stay at xhigh."""
    normalized = normalize_reasoning_level(value)
    return "xhigh" if normalized != "xhigh" else normalized


def cognition_lane_reasoning(target_lane: Any, value: Any) -> str:
    """Main/backvoice cognition lanes default to deep-cognition floors."""
    lane = coerce_text(target_lane).lower()
    if lane in {"main", "backvoice"}:
        return deep_cognition_reasoning(value)
    return normalize_reasoning_level(value)


def transport_passthrough_reasoning(value: Any) -> str:
    """Deterministic transport should not invent a cognition tier."""
    return normalize_reasoning_level(value)
