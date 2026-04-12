from __future__ import annotations

import json
import pathlib
import statistics
from typing import Any

MAIN_CALL_BUDGET_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "main-call-budget-state.json"
TOKENIZER_REF = "tiktoken:o200k_base"
NORMAL_TOTAL_INPUT_MAX = 32000
NORMAL_HIDDEN_MAX = 24000
NORMAL_TOOL_MAX = 8000
ELEVATED_TOTAL_INPUT_MAX = 96000
ELEVATED_HIDDEN_MAX = 72000
ELEVATED_TOOL_MAX = 24000
SYNTHETIC_SESSION_EXACT = {"__no_session__", "__idle__"}
SYNTHETIC_SESSION_PREFIXES = (
    "me-anna-regression-",
    "anon:",
    "agent:main:anon:",
    "agent:backvoice:sdk-handshake:",
)


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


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
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def is_synthetic_session_key(session_key: Any) -> bool:
    normalized = coerce_text(session_key)
    if not normalized:
        return False
    if normalized in SYNTHETIC_SESSION_EXACT:
        return True
    return any(normalized.startswith(prefix) for prefix in SYNTHETIC_SESSION_PREFIXES)


def visible_observation(observation: dict[str, Any] | None) -> dict[str, Any]:
    item = observation if isinstance(observation, dict) else {}
    if is_synthetic_session_key(item.get("sessionKey")):
        return {}
    return dict(item)


def count_tokens(text: Any, model_ref: str = "gpt-5.4") -> int:
    payload = coerce_text(text)
    if not payload:
        return 0
    try:
        import tiktoken

        try:
            encoding = tiktoken.encoding_for_model(model_ref)
        except Exception:
            encoding = tiktoken.get_encoding("o200k_base")
        return len(encoding.encode(payload))
    except Exception:
        return max(1, len(payload) // 4)


def default_budget_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_main_call_budget_state_v1",
        "latestMainPreflight": {},
        "latestMainRecordedCall": {},
        "latestOverBudgetDecision": {},
        "recentMainInputTokens": [],
        "recentP50MainInputTokens": 0,
        "recentP95MainInputTokens": 0,
        "summary": "No main call budget decisions recorded yet.",
        "statePath": str(MAIN_CALL_BUDGET_STATE_REL),
        "lastUpdatedAt": "",
    }


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / MAIN_CALL_BUDGET_STATE_REL, {})
    state = default_budget_state()
    if isinstance(payload, dict):
        state.update(payload)
    state["recentMainInputTokens"] = [
        max(0, coerce_int(item))
        for item in (state.get("recentMainInputTokens") if isinstance(state.get("recentMainInputTokens"), list) else [])
    ][-64:]
    return state


def budget_summary(state: dict[str, Any] | None) -> dict[str, Any]:
    item = state if isinstance(state, dict) else default_budget_state()
    latest_preflight = visible_observation(item.get("latestMainPreflight") if isinstance(item.get("latestMainPreflight"), dict) else {})
    latest_recorded = visible_observation(item.get("latestMainRecordedCall") if isinstance(item.get("latestMainRecordedCall"), dict) else {})
    latest_over_budget = visible_observation(item.get("latestOverBudgetDecision") if isinstance(item.get("latestOverBudgetDecision"), dict) else {})
    summary = "No main call budget decisions recorded yet."
    if latest_preflight:
        summary = normalize_preview(
            "latest main preflight %s/%s total=%s hidden=%s tool=%s"
            % (
                coerce_text(latest_preflight.get("budgetClass")) or "unknown",
                coerce_text(latest_preflight.get("policyAction")) or "unknown",
                max(0, coerce_int(latest_preflight.get("totalInputTokens"))),
                max(0, coerce_int(latest_preflight.get("hiddenContextTokens"))),
                max(0, coerce_int(latest_preflight.get("toolOutputTokens"))),
            ),
            220,
        )
    return {
        "latestMainPreflight": latest_preflight,
        "latestMainRecordedCall": latest_recorded,
        "latestOverBudgetDecision": latest_over_budget,
        "recentP50MainInputTokens": max(0, coerce_int(item.get("recentP50MainInputTokens"))),
        "recentP95MainInputTokens": max(0, coerce_int(item.get("recentP95MainInputTokens"))),
        "summary": summary,
        "updatedAt": coerce_text(item.get("lastUpdatedAt")),
    }


def _normalize_sections(sections: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in sections or []:
        if not isinstance(item, dict):
            continue
        text = coerce_text(item.get("text"))
        if not text:
            continue
        out.append(
            {
                "key": coerce_text(item.get("key")) or "section",
                "bucket": coerce_text(item.get("bucket")) or "hidden",
                "text": text,
                "compactText": coerce_text(item.get("compactText")) or text,
            }
        )
    return out


def _sections_text(sections: list[dict[str, Any]]) -> str:
    return "\n".join([coerce_text(item.get("text")) for item in sections if coerce_text(item.get("text"))]).strip()


def _bucket_counts(prompt_text: str, sections: list[dict[str, Any]], model_ref: str) -> dict[str, int]:
    visible = count_tokens(prompt_text, model_ref=model_ref)
    hidden = 0
    tool = 0
    for item in sections:
        bucket = coerce_text(item.get("bucket")) or "hidden"
        tokens = count_tokens(item.get("text"), model_ref=model_ref)
        if bucket == "tool_output":
            tool += tokens
        else:
            hidden += tokens
    total_input = visible + hidden + tool
    return {
        "visiblePromptTokens": visible,
        "hiddenContextTokens": hidden,
        "toolOutputTokens": tool,
        "totalInputTokens": total_input,
    }


def classify_budget(visible_prompt_tokens: int, hidden_context_tokens: int, tool_output_tokens: int, total_input_tokens: int) -> str:
    if (
        total_input_tokens <= NORMAL_TOTAL_INPUT_MAX
        and hidden_context_tokens <= NORMAL_HIDDEN_MAX
        and tool_output_tokens <= NORMAL_TOOL_MAX
    ):
        return "normal"
    if (
        total_input_tokens <= ELEVATED_TOTAL_INPUT_MAX
        and hidden_context_tokens <= ELEVATED_HIDDEN_MAX
        and tool_output_tokens <= ELEVATED_TOOL_MAX
    ):
        return "elevated"
    return "over_budget"


def _compact_sections(
    sections: list[dict[str, Any]],
    *,
    target_keys: set[str],
    replacement_key: str,
    replacement_text: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    removed: list[str] = []
    kept: list[dict[str, Any]] = []
    for item in sections:
        key = coerce_text(item.get("key"))
        if key in target_keys:
            removed.append(key)
            continue
        kept.append(item)
    if removed and replacement_text:
        kept.append(
            {
                "key": replacement_key,
                "bucket": "hidden",
                "text": replacement_text,
                "compactText": replacement_text,
            }
        )
    return kept, removed


def apply_main_turn_budget_policy(
    *,
    prompt_text: str,
    context_sections: list[dict[str, Any]] | None,
    model_ref: str = "gpt-5.4",
) -> dict[str, Any]:
    sections = _normalize_sections(context_sections)
    counts = _bucket_counts(prompt_text, sections, model_ref)
    budget_class = classify_budget(
        counts["visiblePromptTokens"],
        counts["hiddenContextTokens"],
        counts["toolOutputTokens"],
        counts["totalInputTokens"],
    )
    if budget_class != "over_budget":
        return {
            **counts,
            "budgetClass": budget_class,
            "policyAction": "allow",
            "reason": "within ordinary main turn budget",
            "renderedContext": _sections_text(sections),
            "contextSections": sections,
            "trimmedSectionKeys": [],
            "tokenizerRef": TOKENIZER_REF,
        }

    compact_targets = {"dispatches", "contradictions", "memories"}
    compacted_sections, compacted_keys = _compact_sections(
        sections,
        target_keys=compact_targets,
        replacement_key="budget_compaction_notice",
        replacement_text="Controller budget compaction trimmed bulky dispatch/contradiction/recall detail while preserving one bounded summary.",
    )
    compact_counts = _bucket_counts(prompt_text, compacted_sections, model_ref)
    compact_budget_class = classify_budget(
        compact_counts["visiblePromptTokens"],
        compact_counts["hiddenContextTokens"],
        compact_counts["toolOutputTokens"],
        compact_counts["totalInputTokens"],
    )
    if compact_budget_class != "over_budget":
        return {
            **compact_counts,
            "budgetClass": compact_budget_class,
            "policyAction": "compact",
            "reason": "tool and recall detail compacted to bounded controller summaries",
            "renderedContext": _sections_text(compacted_sections),
            "contextSections": compacted_sections,
            "trimmedSectionKeys": compacted_keys,
            "tokenizerRef": TOKENIZER_REF,
        }

    trimmed_tool_sections, trimmed_tool_keys = _compact_sections(
        compacted_sections,
        target_keys={"dispatches", "contradictions", "memories", "budget_compaction_notice"},
        replacement_key="budget_tool_trim_notice",
        replacement_text="Controller budget policy trimmed bulky tool/result sections before ordinary main execution.",
    )
    trimmed_tool_counts = _bucket_counts(prompt_text, trimmed_tool_sections, model_ref)
    trimmed_tool_budget_class = classify_budget(
        trimmed_tool_counts["visiblePromptTokens"],
        trimmed_tool_counts["hiddenContextTokens"],
        trimmed_tool_counts["toolOutputTokens"],
        trimmed_tool_counts["totalInputTokens"],
    )
    if trimmed_tool_budget_class != "over_budget":
        return {
            **trimmed_tool_counts,
            "budgetClass": trimmed_tool_budget_class,
            "policyAction": "trim_tools",
            "reason": "tool-output sections were trimmed before the main call",
            "renderedContext": _sections_text(trimmed_tool_sections),
            "contextSections": trimmed_tool_sections,
            "trimmedSectionKeys": compacted_keys + trimmed_tool_keys,
            "tokenizerRef": TOKENIZER_REF,
        }

    history_targets = {
        "ordinary_turn_consult",
        "outbound_action",
        "mutation_request",
        "operator_directive",
        "operator_reciprocity",
        "self_topology",
        "evolution_need",
        "implementation_truth_review",
        "recovery_anchor",
        "continuity",
        "compaction_restore",
        "stage_resume",
    }
    trimmed_history_sections, trimmed_history_keys = _compact_sections(
        trimmed_tool_sections,
        target_keys=history_targets,
        replacement_key="budget_history_trim_notice",
        replacement_text="Controller budget policy trimmed repeated stale runtime/history residue while keeping one bounded summary block.",
    )
    trimmed_history_counts = _bucket_counts(prompt_text, trimmed_history_sections, model_ref)
    trimmed_history_budget_class = classify_budget(
        trimmed_history_counts["visiblePromptTokens"],
        trimmed_history_counts["hiddenContextTokens"],
        trimmed_history_counts["toolOutputTokens"],
        trimmed_history_counts["totalInputTokens"],
    )
    if trimmed_history_budget_class != "over_budget":
        return {
            **trimmed_history_counts,
            "budgetClass": trimmed_history_budget_class,
            "policyAction": "trim_history",
            "reason": "history/runtime residue was trimmed before the main call",
            "renderedContext": _sections_text(trimmed_history_sections),
            "contextSections": trimmed_history_sections,
            "trimmedSectionKeys": compacted_keys + trimmed_tool_keys + trimmed_history_keys,
            "tokenizerRef": TOKENIZER_REF,
        }

    return {
        **trimmed_history_counts,
        "budgetClass": "over_budget",
        "policyAction": "fail_closed",
        "reason": "ordinary main turn remained over budget after compact/trim stages",
        "renderedContext": _sections_text(trimmed_history_sections),
        "contextSections": trimmed_history_sections,
        "trimmedSectionKeys": compacted_keys + trimmed_tool_keys + trimmed_history_keys,
        "tokenizerRef": TOKENIZER_REF,
    }


def record_budget_observation(workspace: pathlib.Path, payload: dict[str, Any], *, recorded_call: bool = False) -> dict[str, Any]:
    state = load_state(workspace)
    observation = {
        "requestId": coerce_text(payload.get("requestId")),
        "turnId": coerce_text(payload.get("turnId")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "visiblePromptTokens": max(0, coerce_int(payload.get("visiblePromptTokens"))),
        "hiddenContextTokens": max(0, coerce_int(payload.get("hiddenContextTokens"))),
        "toolOutputTokens": max(0, coerce_int(payload.get("toolOutputTokens"))),
        "totalInputTokens": max(0, coerce_int(payload.get("totalInputTokens"))),
        "budgetClass": coerce_text(payload.get("budgetClass")) or "unknown",
        "policyAction": coerce_text(payload.get("policyAction")) or "unknown",
        "reason": normalize_preview(payload.get("reason"), 220),
        "createdAt": coerce_text(payload.get("createdAt")),
    }
    if is_synthetic_session_key(observation.get("sessionKey")):
        return {"recorded": False, "reason": "hidden_synthetic_session", "state": state, "observation": observation}
    state["latestMainPreflight"] = observation
    if recorded_call:
        state["latestMainRecordedCall"] = observation
    if observation["budgetClass"] == "over_budget" or observation["policyAction"] == "fail_closed":
        state["latestOverBudgetDecision"] = observation
    recent = state.get("recentMainInputTokens") if isinstance(state.get("recentMainInputTokens"), list) else []
    recent.append(observation["totalInputTokens"])
    state["recentMainInputTokens"] = recent[-64:]
    if state["recentMainInputTokens"]:
        state["recentP50MainInputTokens"] = int(statistics.median(state["recentMainInputTokens"]))
        ordered = sorted(int(item) for item in state["recentMainInputTokens"])
        index = max(0, min(len(ordered) - 1, round((len(ordered) - 1) * 0.95)))
        state["recentP95MainInputTokens"] = int(ordered[index])
    state["summary"] = normalize_preview(
        "latest main preflight %s/%s total=%s hidden=%s tool=%s"
        % (
            observation["budgetClass"] or "unknown",
            observation["policyAction"] or "unknown",
            observation["totalInputTokens"],
            observation["hiddenContextTokens"],
            observation["toolOutputTokens"],
        ),
        220,
    )
    state["lastUpdatedAt"] = observation["createdAt"]
    write_json(workspace / MAIN_CALL_BUDGET_STATE_REL, state)
    return {"state": state, "observation": observation}
