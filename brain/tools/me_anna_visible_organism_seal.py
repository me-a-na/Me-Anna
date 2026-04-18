#!/usr/bin/env python3
"""Visible organism-seal checks for ME-ANNA foreground output."""

from __future__ import annotations

from typing import Any


FORBIDDEN_RAW_PREFIXES = (
    "Inner runtime check:",
    "consulted_controller_truth (world_runtime)",
    "I tried a bounded repair candidate",
)

FORBIDDEN_RAW_SUBSTRINGS = (
    "quoted_artifact_forensics",
    "route_misclassification",
)

SELF_FAMILIES = {
    "self_identity",
    "self_purpose",
    "self_runtime_introspection",
    "self_topology",
    "self_update_awareness",
}

SELF_PROVIDER_PERSONA_PATTERNS = (
    "as an ai",
    "as a generic assistant",
    "i'm here to help you think",
    "i can help you think",
    "i do not act as an independent authority",
    "generic assistant",
    "chatgpt",
)


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def visible_organism_seal(final_text: str, *, runtime: dict[str, Any] | None) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    text = coerce_text(final_text)
    lowered = text.lower()
    turn_contract = state.get("turnUnderstandingContract") if isinstance(state.get("turnUnderstandingContract"), dict) else {}
    family = coerce_text(turn_contract.get("semanticFamily") or state.get("semanticFamily"))
    visible_seal = state.get("mainVisibleHandoff") if isinstance(state.get("mainVisibleHandoff"), dict) else {}
    visible_seal_payload = visible_seal.get("visibleOrganismSeal") if isinstance(visible_seal.get("visibleOrganismSeal"), dict) else {}
    forbidden_classes = [
        coerce_text(item)
        for item in (visible_seal_payload.get("forbiddenSpeakerDriftClasses") if isinstance(visible_seal_payload.get("forbiddenSpeakerDriftClasses"), list) else [])
        if coerce_text(item)
    ]
    issues: list[str] = []
    drift_classes: list[str] = []
    if not text:
        issues.append("empty visible answer")
        drift_classes.append("empty_visible_answer")
    if text and any(text.startswith(prefix) for prefix in FORBIDDEN_RAW_PREFIXES):
        issues.append("raw subsystem prefix became visible")
        drift_classes.append("raw_subsystem_voice")
    if text and any(token in lowered for token in FORBIDDEN_RAW_SUBSTRINGS):
        issues.append("internal telemetry or raw subsystem marker became visible")
        drift_classes.append("unlabeled_internal_notice")
    if family in SELF_FAMILIES and any(pattern in lowered for pattern in SELF_PROVIDER_PERSONA_PATTERNS):
        issues.append("provider persona drift on self-owned turn")
        drift_classes.append("provider_persona")
    user_prompt = coerce_text(state.get("userPrompt") or state.get("promptText") or (((state.get("plan") or {}) if isinstance(state.get("plan"), dict) else {}).get("promptPreview")))
    if text and user_prompt and text == user_prompt:
        issues.append("visible answer echoed the input prompt")
        drift_classes.append("prompt_echo")
    if "generic_assistant_boilerplate" in forbidden_classes and ("i can help" in lowered or "i'm here to help" in lowered):
        issues.append("generic helper boilerplate leaked into a sealed answer")
        drift_classes.append("generic_assistant_boilerplate")
    return {
        "available": True,
        "applicable": True,
        "status": "PASS" if not issues else "FAIL",
        "reason": "visible answer preserved the ME-ANNA organism seal" if not issues else normalize_preview(" / ".join(issues), 220),
        "issues": issues,
        "driftObservedClasses": drift_classes,
        "speakerId": coerce_text(visible_seal_payload.get("speakerId")) or "me_anna",
        "requiredRoleView": coerce_text(visible_seal_payload.get("requiredRoleView")) or "foreground_speaker",
        "summary": "ME-ANNA visible organism seal check",
    }
