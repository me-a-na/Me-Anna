from __future__ import annotations

import re
from typing import Any

import me_anna_self_unification


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalized_recall_prompt_text(prompt_text: Any) -> str:
    normalized = me_anna_self_unification.ordinary_turn_prompt_text(prompt_text)
    return coerce_text(normalized or prompt_text)


def prompt_is_name_meaning_memory_question(prompt_text: Any) -> bool:
    prompt = normalized_recall_prompt_text(prompt_text).lower()
    if not prompt:
        return False
    name_meaning_markers = (
        "what i told you your name means",
        "what i told you your name mean",
        "what your name means",
        "your name means",
        "what does your name mean",
        "what did i tell you your name means",
        "what did i tell you your name mean",
    )
    memory_markers = (
        "do you remember",
        "what do you remember",
        "what did i tell you",
        "told you",
        "remember what i told you",
    )
    if any(marker in prompt for marker in name_meaning_markers):
        return True
    return "name means" in prompt and any(marker in prompt for marker in memory_markers)


def _query_namespaces(recall_query_class: str) -> list[str]:
    if recall_query_class == "history_archive":
        return ["continuity_frontier", "episodic_sessions", "semantic_memory"]
    if recall_query_class == "durable_semantic":
        return ["semantic_memory", "operator_profile", "procedural_memory", "project_lessons"]
    if recall_query_class == "controller_truth_only":
        return ["identity_doctrine", "continuity_frontier"]
    return []


def _time_window_class(prompt: str) -> str:
    if re.search(r"\b20\d{2}-\d{2}-\d{2}\b", prompt):
        return "explicit_date"
    if "oldest memory" in prompt or "oldest thing you remember" in prompt:
        return "oldest_available"
    if "two days ago" in prompt:
        return "two_days_ago"
    if "yesterday" in prompt:
        return "yesterday"
    if "last week" in prompt:
        return "last_week"
    if "earlier this week" in prompt:
        return "earlier_this_week"
    return "recent_history_unspecified"


def _intent_summary(recall_query_class: str, prompt: str, time_window_class: str) -> str:
    if recall_query_class == "history_archive":
        if time_window_class == "oldest_available":
            return "Oldest available memory recall may be needed."
        return f"History/date recall may be needed for {time_window_class or 'recent_history_unspecified'}."
    if recall_query_class == "durable_semantic":
        if prompt_is_name_meaning_memory_question(prompt):
            return "Durable semantic recall may be needed for operator-taught name meaning."
        if "preference" in prompt:
            return "Durable semantic recall may be needed for operator preferences."
        if "decision" in prompt:
            return "Durable semantic recall may be needed for operator decisions."
        return "Durable semantic recall may be needed for known-about-X memory."
    if recall_query_class == "controller_truth_only":
        return "Prompt should stay on controller truth surfaces."
    return "No recall work is needed."


def explicit_forensics_requested(prompt: str) -> bool:
    lowered = coerce_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "inspect logs",
            "inspect files",
            "inspect the logs",
            "inspect the files",
            "inspect workspace",
            "inspect the workspace",
            "search logs",
            "search files",
            "search the repo",
            "search repo",
            "read the logs",
            "read logs",
            "read the files",
            "read files",
            "read the workspace",
            "look in the logs",
            "look in logs",
            "look in the files",
            "look in files",
            "inspect repo",
        )
    )


def review_recall_family(
    *,
    prompt_text: str,
    prompt_flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    prompt = normalized_recall_prompt_text(prompt_text).lower()
    name_meaning_memory = prompt_is_name_meaning_memory_question(prompt)
    flags = prompt_flags if isinstance(prompt_flags, dict) else {}
    controller_truth_markers = (
        "who are you",
        "what are you",
        "what are you capable of",
        "what can you do",
        "do you know what temporal is currently doing for you",
        "what do you mean by dream mode",
    )
    durable_markers = (
        "what preferences",
        "what preference",
        "what decisions",
        "what decision",
        "what do you know about",
        "what do you remember about",
        "what preferences of mine",
        "what decisions of mine",
        "what do you remember of mine",
    )
    history_markers = (
        "what did i say",
        "what were we talking about",
        "what happened before",
        "earlier",
        "earlier this week",
        "two days ago",
        "last week",
        "yesterday",
        "previous",
        "history",
        "can you recall",
        "do you recall",
        "do you remember",
        "remember when",
        "recover continuity",
        "restore context",
        "oldest memory",
        "oldest thing you remember",
    )

    recall_query_class = "none"
    if bool(flags.get("controllerStatePrompt")):
        recall_query_class = "controller_truth_only"
    elif any(marker in prompt for marker in controller_truth_markers):
        recall_query_class = "controller_truth_only"
    elif name_meaning_memory:
        recall_query_class = "durable_semantic"
    elif any(marker in prompt for marker in durable_markers):
        recall_query_class = "durable_semantic"
    elif any(marker in prompt for marker in history_markers) or re.search(r"\b\d+\s+days?\s+ago\b", prompt) or re.search(r"\b20\d{2}-\d{2}-\d{2}\b", prompt):
        recall_query_class = "history_archive"

    time_window_class = _time_window_class(prompt) if recall_query_class == "history_archive" else ""
    should_bind_recall = recall_query_class in {"history_archive", "durable_semantic"}
    explicit_forensics = recall_query_class == "history_archive" and explicit_forensics_requested(prompt)
    return {
        "recallCandidate": recall_query_class != "none",
        "recallQueryClass": recall_query_class,
        "memoryQueryClass": recall_query_class,
        "shouldBindRecall": should_bind_recall,
        "recallIntentSummary": _intent_summary(recall_query_class, prompt, time_window_class),
        "timeWindowClass": time_window_class,
        "queryNamespaces": _query_namespaces(recall_query_class),
        "explicitForensicsRequested": explicit_forensics,
        "historyRecallFallbackAllowed": explicit_forensics,
    }
