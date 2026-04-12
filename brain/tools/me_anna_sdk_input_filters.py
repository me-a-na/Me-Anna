from __future__ import annotations

from typing import Any

import me_anna_recall_family


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def classify_memory_query(
    *,
    prompt_text: str,
    prompt_flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    review = me_anna_recall_family.review_recall_family(
        prompt_text=prompt_text,
        prompt_flags=prompt_flags,
    )
    return {
        "memoryQueryClass": coerce_text(review.get("memoryQueryClass")) or "none",
        "timeWindowClass": coerce_text(review.get("timeWindowClass")),
        "queryNamespaces": [
            coerce_text(item)
            for item in (review.get("queryNamespaces") if isinstance(review.get("queryNamespaces"), list) else [])
            if coerce_text(item)
        ],
    }


def classify_context_profile(
    *,
    prompt_text: str,
    turn_mode: str = "",
    prompt_flags: dict[str, Any] | None = None,
) -> str:
    mode = coerce_text(turn_mode).lower()
    flags = prompt_flags if isinstance(prompt_flags, dict) else {}
    if mode in {"recovery", "maintenance"} or bool(flags.get("controllerStatePrompt")):
        return "recovery_debug"
    return "ordinary_hot"


def profile_flags(profile: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
    item = config if isinstance(config, dict) else {}
    normalized_input = coerce_text(profile) or "ordinary_hot"
    normalized = "recovery_debug" if normalized_input == "recovery_debug" else "ordinary_hot"
    if normalized == "recovery_debug":
        return {
            "contextProfile": normalized,
            "allowRecallInjection": True,
            "allowStartupContinuityInjection": True,
            "allowPolicyInjection": True,
        }
    return {
        "contextProfile": "ordinary_hot",
        "allowRecallInjection": True,
        "allowStartupContinuityInjection": bool(item.get("ordinaryMainIncludeStartupContinuityByDefault")),
        "allowPolicyInjection": bool(item.get("ordinaryMainIncludePolicyContextByDefault")),
    }
