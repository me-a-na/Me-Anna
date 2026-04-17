from __future__ import annotations

from typing import Any


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def apply_controller_context_profile(
    context_sections: list[dict[str, Any]] | None,
    *,
    profile: str,
) -> dict[str, Any]:
    sections = [dict(item) for item in (context_sections or []) if isinstance(item, dict)]
    normalized_profile = coerce_text(profile) or "ordinary_hot"
    if normalized_profile != "ordinary_hot":
        rendered = "\n\n".join([coerce_text(item.get("text")) for item in sections if coerce_text(item.get("text"))]).strip()
        return {
            "contextSections": sections,
            "renderedContext": rendered,
            "trimmedSectionKeys": [],
        }
    trimmed_keys: list[str] = []
    trimmed_sections: list[dict[str, Any]] = []
    for item in sections:
        key = coerce_text(item.get("key")) or "section"
        bucket = coerce_text(item.get("bucket")) or "hidden"
        text = coerce_text(item.get("text"))
        compact = coerce_text(item.get("compactText")) or text
        next_text = text
        if bucket == "handoff" and compact:
            next_text = compact
        elif bucket == "tool_output" and compact:
            next_text = compact
        elif len(text) > 1200 and compact:
            next_text = compact
        elif key in {"continuity", "compaction_restore", "stage_resume"} and len(text) > 600 and compact:
            next_text = compact
        if next_text != text:
            trimmed_keys.append(key)
        trimmed_sections.append({**item, "text": next_text, "compactText": compact})
    rendered = "\n\n".join([coerce_text(item.get("text")) for item in trimmed_sections if coerce_text(item.get("text"))]).strip()
    return {
        "contextSections": trimmed_sections,
        "renderedContext": rendered,
        "trimmedSectionKeys": trimmed_keys,
    }
