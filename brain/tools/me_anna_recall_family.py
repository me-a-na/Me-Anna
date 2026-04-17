from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_self_unification

RECALL_INTENT_JUDGE_SCRIPT = pathlib.Path(__file__).resolve().with_name("codex_recall_intent_judge.py")
RECALL_QUERY_CLASSES = ("none", "controller_truth_only", "durable_semantic", "history_archive")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalized_recall_prompt_text(prompt_text: Any) -> str:
    normalized = me_anna_self_unification.ordinary_turn_prompt_text(prompt_text)
    return coerce_text(normalized or prompt_text)


def prompt_is_name_meaning_memory_question(prompt_text: Any) -> bool:
    prompt = normalized_recall_prompt_text(prompt_text).lower()
    if not prompt:
        return False
    explicit_taught_name_markers = (
        "what i told you your name means",
        "what i told you your name mean",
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
    if any(marker in prompt for marker in explicit_taught_name_markers):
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
    if "today" in prompt or "so far today" in prompt:
        return "today"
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


def normalize_recall_query_class(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in RECALL_QUERY_CLASSES else "none"


def normalize_recall_intent_judge_decision(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "available": bool(payload.get("available")) or normalize_recall_query_class(payload.get("recallQueryClass") or payload.get("recall_query_class")) != "none",
        "recallQueryClass": normalize_recall_query_class(payload.get("recallQueryClass") or payload.get("recall_query_class")),
        "confidence": max(0.0, min(1.0, float(payload.get("confidence") or 0.0))),
        "rationaleShort": me_anna_self_unification.normalize_preview(
            payload.get("rationaleShort") if "rationaleShort" in payload else payload.get("rationale_short"),
            220,
        ),
        "fallbackUsed": bool(payload.get("fallbackUsed") or payload.get("fallback_used")),
        "judgedAt": coerce_text(payload.get("judgedAt") if "judgedAt" in payload else payload.get("judged_at")),
    }


def derive_recall_family_review_from_prompt(
    *,
    prompt_text: str,
    prompt_flags: dict[str, Any] | None = None,
    recall_query_class_override: str | None = None,
    confidence: float = 0.0,
    rationale_short: str = "",
    fallback_used: bool = False,
    judged_at: str = "",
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

    recall_query_class = normalize_recall_query_class(recall_query_class_override)
    if recall_query_class == "none":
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
    explicit_forensics = recall_query_class == "history_archive" and explicit_forensics_requested(prompt)
    should_bind_recall = recall_query_class in {"history_archive", "durable_semantic"}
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
        "confidence": max(0.0, min(1.0, float(confidence or 0.0))),
        "rationaleShort": me_anna_self_unification.normalize_preview(rationale_short, 220),
        "fallbackUsed": bool(fallback_used),
        "judgedAt": coerce_text(judged_at),
    }


def build_recall_intent_judge_input(
    *,
    prompt_text: str,
    prompt_flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    prompt = normalized_recall_prompt_text(prompt_text)
    flags = prompt_flags if isinstance(prompt_flags, dict) else {}
    return {
        "prompt_text": prompt,
        "controller_state_prompt": bool(flags.get("controllerStatePrompt")),
        "explicit_forensics_requested": explicit_forensics_requested(prompt),
        "deterministic_hints": {
            "name_meaning_memory_hint": prompt_is_name_meaning_memory_question(prompt),
            "time_window_hint": _time_window_class(prompt),
            "mentions_remember": "remember" in prompt.lower(),
            "mentions_told_you": "told you" in prompt.lower(),
            "mentions_name_meaning": "name mean" in prompt.lower() or "me-anna mean" in prompt.lower(),
        },
    }


def run_recall_intent_judge(
    workspace: pathlib.Path,
    parse_input: dict[str, Any],
) -> tuple[dict[str, Any], str, int, bool]:
    script = RECALL_INTENT_JUDGE_SCRIPT
    if not script.exists():
        return {}, f"missing {script.name}", 0, True
    with tempfile.TemporaryDirectory(prefix="recall-intent-input-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        input_path = tmp_dir / "recall_intent.input.json"
        input_path.write_text(json.dumps(parse_input, ensure_ascii=True), encoding="utf-8")
        command = [
            sys.executable,
            str(script),
            "--workspace",
            str(workspace),
            "--input-json",
            str(input_path),
        ]
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                command,
                cwd=str(workspace),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=False,
                **codex_cli_common.windows_no_window_kwargs(),
            )
        except subprocess.TimeoutExpired as exc:
            proc = subprocess.CompletedProcess(command, -1, str(exc.stdout or ""), f"timeout: {exc}")
        latency_ms = int((time.perf_counter() - started) * 1000)
        if proc.returncode != 0:
            return {}, coerce_text(proc.stderr) or "recall intent judge failed", latency_ms, True
        try:
            payload = json.loads(coerce_text(proc.stdout))
        except Exception as exc:
            return {}, f"recall intent judge output parse failed: {exc}", latency_ms, True
        if not isinstance(payload, dict):
            return {}, "recall intent judge returned non-object payload", latency_ms, True
        decision = normalize_recall_intent_judge_decision(payload.get("recallIntentDecision"))
        if not decision.get("available"):
            return {}, "recall intent judge produced empty decision", latency_ms, True
        return decision, coerce_text(payload.get("reason")), latency_ms, bool(payload.get("fallbackUsed"))


def review_recall_family(
    *,
    prompt_text: str,
    prompt_flags: dict[str, Any] | None = None,
    workspace: pathlib.Path | None = None,
) -> dict[str, Any]:
    fallback = derive_recall_family_review_from_prompt(prompt_text=prompt_text, prompt_flags=prompt_flags)
    normalized_workspace = workspace.resolve() if isinstance(workspace, pathlib.Path) else None
    if normalized_workspace is None or not normalized_workspace.exists():
        return fallback
    judge_input = build_recall_intent_judge_input(prompt_text=prompt_text, prompt_flags=prompt_flags)
    decision, reason, _latency_ms, fallback_used = run_recall_intent_judge(normalized_workspace, judge_input)
    if not decision.get("available"):
        return {
            **fallback,
            "fallbackUsed": True,
            "rationaleShort": me_anna_self_unification.normalize_preview(reason or fallback.get("recallIntentSummary"), 220),
        }
    review = derive_recall_family_review_from_prompt(
        prompt_text=prompt_text,
        prompt_flags=prompt_flags,
        recall_query_class_override=decision.get("recallQueryClass"),
        confidence=decision.get("confidence"),
        rationale_short=coerce_text(decision.get("rationaleShort")) or reason,
        fallback_used=bool(fallback_used or decision.get("fallbackUsed")),
        judged_at=decision.get("judgedAt"),
    )
    if bool(review.get("fallbackUsed")) and not coerce_text(review.get("rationaleShort")):
        review["rationaleShort"] = me_anna_self_unification.normalize_preview(reason, 220)
    return review
