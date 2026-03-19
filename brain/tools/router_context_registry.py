#!/usr/bin/env python3
"""Shared semantic-router family and context-slice registry for ME-ANNA."""

from __future__ import annotations

from dataclasses import dataclass


ROUTE_FAMILIES = (
    "awareness_self",
    "operator_relationship",
    "world_runtime",
    "consequence_boundary",
    "continuity_reentry",
    "mutation_planning_coding",
)

CONTEXT_SLICES = (
    "base",
    "awareness_self",
    "operator_relationship",
    "world_runtime",
    "consequence_boundary",
    "continuity_reentry",
    "mutation_signal_summary",
    "mutation_workspace_heavy",
)


@dataclass(frozen=True)
class ContextSliceSpec:
    slice_id: str
    summary: str
    heavy: bool = False
    always_on: bool = False


@dataclass(frozen=True)
class FamilySpec:
    family_id: str
    summary: str
    default_slices: tuple[str, ...]
    allowed_modifiers: tuple[str, ...] = ()


CONTEXT_SLICE_SPECS: dict[str, ContextSliceSpec] = {
    "base": ContextSliceSpec(
        slice_id="base",
        summary="Always-on shared selfhood, continuity, and authority baseline.",
        always_on=True,
    ),
    "awareness_self": ContextSliceSpec(
        slice_id="awareness_self",
        summary="Current self-state, subjective state, agency posture, and self-report discipline.",
    ),
    "operator_relationship": ContextSliceSpec(
        slice_id="operator_relationship",
        summary="Operator stance, reciprocity, relationship pressure, and interaction posture.",
    ),
    "world_runtime": ContextSliceSpec(
        slice_id="world_runtime",
        summary="Outside/runtime observations, gateway/body state, and host/runtime facts.",
    ),
    "consequence_boundary": ContextSliceSpec(
        slice_id="consequence_boundary",
        summary="Approval boundaries, outward effects, consequence pressure, and delivery risk.",
    ),
    "continuity_reentry": ContextSliceSpec(
        slice_id="continuity_reentry",
        summary="Continuity frontier, reentry state, record-backed carry-forward, and non-claims.",
    ),
    "mutation_signal_summary": ContextSliceSpec(
        slice_id="mutation_signal_summary",
        summary="Small safe mutation summary: target class, allowed mode, and stop boundary only.",
    ),
    "mutation_workspace_heavy": ContextSliceSpec(
        slice_id="mutation_workspace_heavy",
        summary="Heavy code/config/router/plan workspace substrate. Load only when mutation is truly primary.",
        heavy=True,
    ),
}


FAMILY_SPECS: dict[str, FamilySpec] = {
    "awareness_self": FamilySpec(
        family_id="awareness_self",
        summary="Self-report and introspective state questions.",
        default_slices=("base", "awareness_self"),
        allowed_modifiers=("continuity_reentry", "world_runtime"),
    ),
    "operator_relationship": FamilySpec(
        family_id="operator_relationship",
        summary="Questions about the operator's stance, relationship, or reciprocity state.",
        default_slices=("base", "operator_relationship"),
        allowed_modifiers=("consequence_boundary", "continuity_reentry"),
    ),
    "world_runtime": FamilySpec(
        family_id="world_runtime",
        summary="Questions about runtime, gateway, body, process, or local world facts.",
        default_slices=("base", "world_runtime"),
        allowed_modifiers=("consequence_boundary", "continuity_reentry"),
    ),
    "consequence_boundary": FamilySpec(
        family_id="consequence_boundary",
        summary="Approval, delivery, consequence, and authority-boundary questions.",
        default_slices=("base", "consequence_boundary"),
        allowed_modifiers=("operator_relationship", "world_runtime"),
    ),
    "continuity_reentry": FamilySpec(
        family_id="continuity_reentry",
        summary="Carry-forward, record-backed continuity, reentry, interruption, and restore questions.",
        default_slices=("base", "continuity_reentry"),
        allowed_modifiers=("awareness_self", "world_runtime"),
    ),
    "mutation_planning_coding": FamilySpec(
        family_id="mutation_planning_coding",
        summary="Actual change/planning/editing/coding requests about an artifact.",
        default_slices=("base", "mutation_signal_summary"),
        allowed_modifiers=("consequence_boundary", "world_runtime"),
    ),
}


def all_family_ids() -> tuple[str, ...]:
    return ROUTE_FAMILIES


def all_context_slice_ids() -> tuple[str, ...]:
    return CONTEXT_SLICES


def get_family_spec(family_id: str) -> FamilySpec:
    normalized = str(family_id or "").strip().lower()
    if normalized not in FAMILY_SPECS:
        raise KeyError(f"unknown family: {family_id}")
    return FAMILY_SPECS[normalized]


def get_context_slice_spec(slice_id: str) -> ContextSliceSpec:
    normalized = str(slice_id or "").strip().lower()
    if normalized not in CONTEXT_SLICE_SPECS:
        raise KeyError(f"unknown context slice: {slice_id}")
    return CONTEXT_SLICE_SPECS[normalized]


def default_context_slices_for_family(family_id: str) -> tuple[str, ...]:
    return get_family_spec(family_id).default_slices


def allowed_modifier_families_for_family(family_id: str) -> tuple[str, ...]:
    return get_family_spec(family_id).allowed_modifiers


def heavy_context_slice_ids() -> tuple[str, ...]:
    return tuple(slice_id for slice_id, spec in CONTEXT_SLICE_SPECS.items() if spec.heavy)


def always_on_context_slice_ids() -> tuple[str, ...]:
    return tuple(slice_id for slice_id, spec in CONTEXT_SLICE_SPECS.items() if spec.always_on)
