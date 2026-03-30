#!/usr/bin/env python3
"""Shared origin / visibility contract for production vs synthetic traffic."""

from __future__ import annotations

from typing import Any


ORIGIN_CLASSES = (
    "operator",
    "system",
    "synthetic_acceptance",
    "synthetic_selftest",
    "synthetic_probe",
)
VISIBILITY_CLASSES = (
    "operator_visible",
    "internal_only",
    "hidden_synthetic",
)
SYNTHETIC_ORIGIN_CLASSES = {
    "synthetic_acceptance",
    "synthetic_selftest",
    "synthetic_probe",
}


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_origin_class(value: Any, default: str = "operator") -> str:
    normalized = coerce_text(value).lower()
    if normalized in ORIGIN_CLASSES:
        return normalized
    return default if default in ORIGIN_CLASSES else "operator"


def normalize_visibility_class(value: Any, default: str = "operator_visible") -> str:
    normalized = coerce_text(value).lower()
    if normalized in VISIBILITY_CLASSES:
        return normalized
    return default if default in VISIBILITY_CLASSES else "operator_visible"


def normalize_origin_ref(value: Any) -> str:
    return coerce_text(value)


def normalize_contract(
    origin_class: Any,
    visibility_class: Any,
    origin_ref: Any = "",
    *,
    default_origin_class: str = "operator",
    default_visibility_class: str = "operator_visible",
) -> dict[str, str]:
    return {
        "origin_class": normalize_origin_class(origin_class, default_origin_class),
        "visibility_class": normalize_visibility_class(visibility_class, default_visibility_class),
        "origin_ref": normalize_origin_ref(origin_ref),
    }


def is_hidden_synthetic_visibility(value: Any) -> bool:
    return normalize_visibility_class(value) == "hidden_synthetic"


def is_synthetic_origin(value: Any) -> bool:
    return normalize_origin_class(value) in SYNTHETIC_ORIGIN_CLASSES


def visible_in_normal_surfaces(
    origin_class: Any,
    visibility_class: Any,
    *,
    include_synthetic: bool = False,
) -> bool:
    if include_synthetic:
        return True
    return not is_hidden_synthetic_visibility(visibility_class)


def default_hidden_synthetic(origin_class: Any = "synthetic_selftest", origin_ref: Any = "") -> dict[str, str]:
    return normalize_contract(
        origin_class,
        "hidden_synthetic",
        origin_ref,
        default_origin_class="synthetic_selftest",
        default_visibility_class="hidden_synthetic",
    )
