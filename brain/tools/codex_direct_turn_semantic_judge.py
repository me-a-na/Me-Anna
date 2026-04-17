#!/usr/bin/env python3
"""Structured Codex-backed direct-turn semantic judge for ME-ANNA."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import tempfile
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_recall_family
import me_anna_self_unification

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
INPUT_VERSION = "v1"
SURFACES = ("telegram", "browser", "other")
ALLOWED_INPUT_KEYS = {
    "raw_utterance",
    "source_surface",
    "timestamp",
    "session_key",
    "message_id",
    "reply_target",
    "recall_review",
    "ingress_understanding",
    "recent_context_referent_resolution",
    "operator_sovereignty_decision",
    "recent_turn_window_summary",
}
DIRECT_TURN_INTERPRETATION_CLASSES = (
    "self_identity",
    "self_runtime",
    "self_topology",
    "mission_posture",
    "operator_relationship",
    "uncertainty_posture",
    "self_update",
    "advisory_plan",
    "provenance_audit",
    "history_archive",
    "durable_semantic",
    "ordinary_execute",
    "needs_clarification",
    "safe_abstain",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex direct-turn semantic judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="medium")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value or 0.0)))
    except Exception:
        return 0.0


def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", errors="replace")).hexdigest()


def normalize_surface(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in SURFACES else "other"


def normalized_prompt_text(prompt: Any) -> str:
    return me_anna_self_unification.ordinary_turn_prompt_text(prompt)


def load_parse_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("direct-turn parse input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"direct-turn parse input contained forbidden keys: {', '.join(extra)}")
    return {
        "raw_utterance": normalized_prompt_text(raw.get("raw_utterance")),
        "source_surface": normalize_surface(raw.get("source_surface")),
        "timestamp": coerce_text(raw.get("timestamp")),
        "session_key": coerce_text(raw.get("session_key")),
        "message_id": coerce_text(raw.get("message_id")),
        "reply_target": coerce_text(raw.get("reply_target")),
        "recall_review": {
            "recallQueryClass": coerce_text(((raw.get("recall_review") or {}) if isinstance(raw.get("recall_review"), dict) else {}).get("recallQueryClass")),
            "recallIntentSummary": normalize_preview(((raw.get("recall_review") or {}) if isinstance(raw.get("recall_review"), dict) else {}).get("recallIntentSummary"), 220),
            "shouldBindRecall": bool(((raw.get("recall_review") or {}) if isinstance(raw.get("recall_review"), dict) else {}).get("shouldBindRecall")),
            "explicitForensicsRequested": bool(((raw.get("recall_review") or {}) if isinstance(raw.get("recall_review"), dict) else {}).get("explicitForensicsRequested")),
            "historyRecallFallbackAllowed": bool(((raw.get("recall_review") or {}) if isinstance(raw.get("recall_review"), dict) else {}).get("historyRecallFallbackAllowed")),
            "rationaleShort": normalize_preview(((raw.get("recall_review") or {}) if isinstance(raw.get("recall_review"), dict) else {}).get("rationaleShort"), 220),
            "fallbackUsed": bool(((raw.get("recall_review") or {}) if isinstance(raw.get("recall_review"), dict) else {}).get("fallbackUsed")),
        },
        "ingress_understanding": {
            "summary": normalize_preview(((raw.get("ingress_understanding") or {}) if isinstance(raw.get("ingress_understanding"), dict) else {}).get("summary"), 220),
            "acts": [
                {
                    "actClass": coerce_text(item.get("actClass") or item.get("act_class")),
                    "targetDomain": coerce_text(item.get("targetDomain") or item.get("target_domain")),
                    "referentNeed": coerce_text(item.get("referentNeed") or item.get("referent_need")),
                    "operatorOverrideRequested": bool(item.get("operatorOverrideRequested") or item.get("operator_override_requested")),
                }
                for item in ((((raw.get("ingress_understanding") or {}) if isinstance(raw.get("ingress_understanding"), dict) else {}).get("acts")) if isinstance((((raw.get("ingress_understanding") or {}) if isinstance(raw.get("ingress_understanding"), dict) else {}).get("acts")), list) else [])[:6]
                if isinstance(item, dict)
            ],
        },
        "recent_context_referent_resolution": {
            "chosenReferent": (
                ((((raw.get("recent_context_referent_resolution") or {}) if isinstance(raw.get("recent_context_referent_resolution"), dict) else {}).get("chosenReferent")))
                if isinstance((((raw.get("recent_context_referent_resolution") or {}) if isinstance(raw.get("recent_context_referent_resolution"), dict) else {}).get("chosenReferent")), dict)
                else {}
            ),
            "confidence": clamp01((((raw.get("recent_context_referent_resolution") or {}) if isinstance(raw.get("recent_context_referent_resolution"), dict) else {}).get("confidence"))),
            "ambiguityFlag": bool((((raw.get("recent_context_referent_resolution") or {}) if isinstance(raw.get("recent_context_referent_resolution"), dict) else {}).get("ambiguityFlag"))),
            "rationaleShort": normalize_preview((((raw.get("recent_context_referent_resolution") or {}) if isinstance(raw.get("recent_context_referent_resolution"), dict) else {}).get("rationaleShort")), 220),
        },
        "operator_sovereignty_decision": {
            "summary": normalize_preview(((raw.get("operator_sovereignty_decision") or {}) if isinstance(raw.get("operator_sovereignty_decision"), dict) else {}).get("summary"), 220),
            "operatorOverrideContract": (
                ((((raw.get("operator_sovereignty_decision") or {}) if isinstance(raw.get("operator_sovereignty_decision"), dict) else {}).get("operatorOverrideContract")))
                if isinstance((((raw.get("operator_sovereignty_decision") or {}) if isinstance(raw.get("operator_sovereignty_decision"), dict) else {}).get("operatorOverrideContract")), dict)
                else {}
            ),
        },
        "recent_turn_window_summary": [
            {
                "turnId": coerce_text(item.get("turnId")),
                "promptPreview": normalize_preview(item.get("promptPreview"), 180),
                "assistantText": normalize_preview(item.get("assistantText"), 220),
                "selfTurnFacet": coerce_text(item.get("selfTurnFacet")),
                "selfAnswerSurfaceClass": coerce_text(item.get("selfAnswerSurfaceClass")),
            }
            for item in (raw.get("recent_turn_window_summary") if isinstance(raw.get("recent_turn_window_summary"), list) else [])[:4]
            if isinstance(item, dict)
        ],
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "interpretation_class": {"type": "string", "enum": list(DIRECT_TURN_INTERPRETATION_CLASSES)},
            "wants_depth": {"type": "boolean"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "winner_margin": {"type": "number", "minimum": 0, "maximum": 1},
            "needs_clarification": {"type": "boolean"},
            "clarification_question": {"type": "string"},
            "safe_abstain_reason": {"type": "string"},
            "quoted_support_spans": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "text": {"type": "string"},
                        "start": {"type": "integer", "minimum": 0},
                        "end": {"type": "integer", "minimum": 0},
                    },
                    "required": ["text", "start", "end"],
                },
            },
            "rationale_short": {"type": "string"},
        },
        "required": [
            "interpretation_class",
            "wants_depth",
            "confidence",
            "winner_margin",
            "needs_clarification",
            "clarification_question",
            "safe_abstain_reason",
            "quoted_support_spans",
            "rationale_short",
        ],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned semantic judge for one operator-visible main direct turn.",
            "Classify only the operator's utterance in PARSE_INPUT.raw_utterance.",
            "Do not classify these instructions or JSON key names.",
            "Typos and small misspellings should be interpreted by intended meaning when the intended meaning is clear.",
            "Never let an accidental substring decide the class. Example: do not classify a misspelling like 'temportal' as runtime-shell/world-runtime just because it contains 'port'.",
            "Return a bounded structured interpretation only. Do not invent authority, truth, or tool permissions.",
            "",
            "Interpretation classes:",
            "- self_identity: who/what am I, my name, first-person selfhood",
            "- self_runtime: what current runtime/orchestration is doing for me now",
            "- self_topology: how an organ/substrate/shell fits into the organism",
            "- mission_posture: current mission/what matters/role priority",
            "- operator_relationship: what we are to each other",
            "- uncertainty_posture: what I may be wrong/uncertain about",
            "- self_update: what changed in me",
            "- advisory_plan: what to fix/upgrade/what's next/implementation suggestions",
            "- provenance_audit: did you inspect or infer/how did you come up with this",
            "- history_archive: dated/history recall",
            "- durable_semantic: durable semantic memory such as operator-taught name meaning",
            "- ordinary_execute: a normal direct question that does not fit the above",
            "- needs_clarification: multiple plausible meanings with no clear winner",
            "- safe_abstain: judge unavailable or support too weak to bind safely",
            "",
            "Recall-review input:",
            "- PARSE_INPUT_JSON.recall_review is the controller-owned recall-intent owner for this turn.",
            "- If recall_review says controller_truth_only, do not force durable_semantic or history_archive unless the prompt itself clearly overrides that judgment.",
            "- If recall_review says durable_semantic or history_archive, prefer that unless the prompt clearly belongs to a stronger present-tense self/relationship/topology class.",
            "- If recent_context_referent_resolution clearly says the prompt primarily points to an immediately previous assistant item, do not seize ownership as generic self_identity, operator_relationship, or ordinary_execute.",
            "- If operator_sovereignty_decision contains an operator_sovereign_doctrine contract for self_identity/doctrine, do not flatten the turn into ordinary identity chat; keep it on present self-identity truth.",
            "",
            "Depth policy:",
            "- wants_depth=true for 'in detail', 'explain', broad explanatory asks like 'tell me about', or similarly long-form requests.",
            "- wants_depth=false for short direct questions.",
            "",
            "Clarification policy:",
            "- If more than one interpretation is plausible and the winner is not clear, set interpretation_class=needs_clarification and return one short clarification question.",
            "- Do not force a strong binding when unsure.",
            "",
            "Support policy:",
            "- Every quoted_support_spans.text must be an exact substring of PARSE_INPUT.raw_utterance.",
            "- If support is too weak, prefer needs_clarification or safe_abstain.",
            "",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def repair_support_spans(raw_utterance: str, spans: Any) -> list[dict[str, Any]]:
    raw = coerce_text(raw_utterance)
    out: list[dict[str, Any]] = []
    for item in spans if isinstance(spans, list) else []:
        if not isinstance(item, dict):
            continue
        text = coerce_text(item.get("text"))
        if not text:
            continue
        start = int(item.get("start") or 0)
        end = int(item.get("end") or 0)
        if start >= 0 and end >= start and end <= len(raw) and raw[start:end] == text:
            out.append({"text": text, "start": start, "end": end})
            continue
        located = raw.find(text)
        if located >= 0:
            out.append({"text": text, "start": located, "end": located + len(text)})
    return out[:4]


def prompt_requests_depth(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    if not lowered:
        return False
    return any(
        token in lowered
        for token in (
            "in detail",
            "more detail",
            "tell me more",
            "elaborate",
            "long answer",
            "technical detail",
            "technically",
            "explain",
            "why ",
            "how ",
            "tell me about",
        )
    )


def prompt_is_provenance_audit(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "did you inspect",
            "did you infer",
            "did you scrap info",
            "did you check the actual implementation",
            "how did you come up with this",
            "how did you come up with that",
        )
    )


def prompt_is_advisory_plan(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "what's next",
            "whats next",
            "what should we fix",
            "what should we upgrade",
            "what do you suggest",
            "implementation plan",
            "rollout",
            "upgrade for you",
            "fix or upgrade",
        )
    )


def prompt_is_self_identity(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "who are you",
            "what are you exactly",
            "what should i call you",
            "what would you want me to call you",
            "what does your name mean",
            "what your name means",
            "do you know what your name means",
            "what me-anna means",
            "what does me-anna mean",
        )
    )


def prompt_is_self_topology(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "what is your topology",
            "what's your topology",
            "what topology are you running on",
            "what organs do you have",
            "which organs do you have",
            "what is your implementation",
            "what's your implementation",
        )
    )


def prompt_is_self_update(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "current self update",
            "self update",
            "what changed in you",
            "what changed about you",
            "what updated in you",
        )
    )


def prompt_is_relationship(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "what are we to each other",
            "what do you think i mean to you",
            "what matters between us",
            "between us",
            "relationship",
        )
    )


def prompt_is_mission(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "what is your mission",
            "what's your mission",
            "what matters next for you",
            "what matters most for you",
        )
    )


def prompt_is_uncertainty(prompt: str) -> bool:
    lowered = normalized_prompt_text(prompt).lower()
    return any(
        marker in lowered
        for marker in (
            "what are you uncertain",
            "what are you unsure",
            "what could you be wrong about",
            "what are you wrong about",
            "uncertain about yourself",
        )
    )


def prompt_looks_like_self_continuation_followup(prompt: str) -> bool:
    normalized = normalized_prompt_text(prompt).lower()
    if not normalized:
        return False
    if re.search(r"\boption\s+\d{1,2}\b", normalized):
        return True
    if re.search(r"\b(?:the\s+)?(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\s+one\b", normalized):
        return True
    return normalized in {
        "what did you mean?",
        "what did you mean",
        "what did you mean there?",
        "what did you mean there",
        "what about that?",
        "what about that",
        "how about now, do you know?",
        "how about now do you know",
        "try again",
        "try again?",
        "check again",
        "check again?",
        "try now",
        "try now?",
        "which four?",
        "which four",
        "what are their names?",
        "what are their names",
    } or "what did you mean by what you just said" in normalized


def tokenize_words(text: str) -> list[str]:
    return [item for item in re.findall(r"[a-z0-9]+", coerce_text(text).lower()) if item]


def levenshtein_with_limit(left: str, right: str, limit: int = 2) -> int:
    if left == right:
        return 0
    if abs(len(left) - len(right)) > limit:
        return limit + 1
    previous = list(range(len(right) + 1))
    for i, left_ch in enumerate(left, start=1):
        current = [i]
        row_min = current[0]
        for j, right_ch in enumerate(right, start=1):
            cost = 0 if left_ch == right_ch else 1
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost))
            row_min = min(row_min, current[j])
        if row_min > limit:
            return limit + 1
        previous = current
    return previous[-1]


def contains_fuzzy_keyword(prompt: str, keyword: str, *, max_distance: int = 2) -> bool:
    target = coerce_text(keyword).lower()
    if not target:
        return False
    for token in tokenize_words(prompt):
        if token == target:
            return True
        if len(token) < 5 or abs(len(token) - len(target)) > max_distance:
            continue
        if levenshtein_with_limit(token, target, max_distance) <= max_distance:
            return True
    return False


def default_clarification_question(prompt: str) -> str:
    lowered = normalized_prompt_text(prompt).lower()
    if contains_fuzzy_keyword(lowered, "temporal"):
        return "Do you mean what Temporal is currently doing for me, or how Temporal fits into my runtime/topology?"
    return "Do you mean a self/runtime question, a memory question, or a general explanation?"


def derive_direct_turn_interpretation_from_raw(raw_utterance: str, parse_input: dict[str, Any]) -> dict[str, Any]:
    raw = normalized_prompt_text(raw_utterance)
    lowered = raw.lower()
    wants_depth = prompt_requests_depth(raw)
    review_payload = parse_input.get("recall_review") if isinstance(parse_input.get("recall_review"), dict) else {}
    ingress_understanding = parse_input.get("ingress_understanding") if isinstance(parse_input.get("ingress_understanding"), dict) else {}
    recent_context = parse_input.get("recent_context_referent_resolution") if isinstance(parse_input.get("recent_context_referent_resolution"), dict) else {}
    operator_sovereignty = parse_input.get("operator_sovereignty_decision") if isinstance(parse_input.get("operator_sovereignty_decision"), dict) else {}
    recall_query_class = coerce_text(review_payload.get("recallQueryClass"))
    if not recall_query_class:
        heuristic_review = me_anna_recall_family.review_recall_family(prompt_text=raw, prompt_flags={})
        recall_query_class = coerce_text(heuristic_review.get("recallQueryClass"))
    chosen_recent = recent_context.get("chosenReferent") if isinstance(recent_context.get("chosenReferent"), dict) else {}
    recent_context_primary = (
        coerce_text(chosen_recent.get("referentClass")) in {"assistant_list_item", "assistant_answer_object_item", "prior_turn_subject"}
        and clamp01(recent_context.get("confidence")) >= 0.75
        and not bool(recent_context.get("ambiguityFlag"))
    )
    override_contract = operator_sovereignty.get("operatorOverrideContract") if isinstance(operator_sovereignty.get("operatorOverrideContract"), dict) else {}
    doctrine_primary = (
        coerce_text(override_contract.get("overrideType")) == "operator_sovereign_doctrine"
        and coerce_text(override_contract.get("targetDomain")) in {"doctrine", "self_identity"}
    )
    if prompt_is_provenance_audit(raw):
        interpretation_class = "provenance_audit"
        confidence = 0.92
    elif recent_context_primary:
        interpretation_class = "safe_abstain"
        confidence = 0.82
    elif doctrine_primary:
        interpretation_class = "self_identity"
        confidence = 0.93
    elif prompt_is_advisory_plan(raw):
        interpretation_class = "advisory_plan"
        confidence = 0.91
    elif prompt_looks_like_self_continuation_followup(raw):
        interpretation_class = "needs_clarification"
        confidence = 0.55
    elif recall_query_class == "history_archive":
        interpretation_class = "history_archive"
        confidence = 0.9
    elif recall_query_class == "durable_semantic":
        interpretation_class = "durable_semantic"
        confidence = 0.9
    elif me_anna_self_unification._prompt_targets_temporal_self_runtime(lowered):
        interpretation_class = "self_runtime"
        confidence = 0.94
    elif contains_fuzzy_keyword(lowered, "temporal"):
        interpretation_class = "needs_clarification"
        confidence = 0.55
    elif prompt_is_self_identity(raw):
        interpretation_class = "self_identity"
        confidence = 0.94
    elif prompt_is_self_topology(raw):
        interpretation_class = "self_topology"
        confidence = 0.91
    elif prompt_is_self_update(raw):
        interpretation_class = "self_update"
        confidence = 0.9
    elif prompt_is_relationship(raw):
        interpretation_class = "operator_relationship"
        confidence = 0.9
    elif prompt_is_mission(raw):
        interpretation_class = "mission_posture"
        confidence = 0.88
    elif prompt_is_uncertainty(raw):
        interpretation_class = "uncertainty_posture"
        confidence = 0.86
    else:
        interpretation_class = "ordinary_execute"
        confidence = 0.58
    support_text = raw[: min(len(raw), 96)].strip()
    located = raw.find(support_text) if support_text else -1
    support_spans = (
        [{"text": support_text, "start": located, "end": located + len(support_text)}]
        if support_text and located >= 0 and interpretation_class not in {"needs_clarification", "safe_abstain"}
        else []
    )
    return {
        "interpretation_class": interpretation_class,
        "wants_depth": wants_depth,
        "confidence": confidence,
        "winner_margin": 0.35 if interpretation_class not in {"needs_clarification", "safe_abstain"} else 0.0,
        "needs_clarification": interpretation_class == "needs_clarification",
        "clarification_question": default_clarification_question(raw) if interpretation_class == "needs_clarification" else "",
        "safe_abstain_reason": (
            "recent_context_primary"
            if interpretation_class == "safe_abstain" and recent_context_primary
            else "model_unavailable"
            if interpretation_class == "safe_abstain"
            else ""
        ),
        "quoted_support_spans": support_spans,
        "rationale_short": (
            "Deterministic direct-turn safety fallback inferred the interpretation from the raw utterance and front-door context."
            if interpretation_class not in {"needs_clarification", "safe_abstain"}
            else (
                "Front-door recent-context ownership is stronger than a standalone direct-turn bind."
                if recent_context_primary
                else "Deterministic direct-turn safety fallback could not bind the utterance confidently."
            )
        ),
        "parse_input_version": INPUT_VERSION,
        "source_surface": normalize_surface(parse_input.get("source_surface")),
        "raw_utterance_hash": text_hash(raw),
    }


def finalize_interpretation(
    model_payload: dict[str, Any],
    parse_input: dict[str, Any],
) -> dict[str, Any]:
    raw_utterance = coerce_text(parse_input.get("raw_utterance"))
    interpretation_class = coerce_text(model_payload.get("interpretation_class")).lower()
    if interpretation_class not in DIRECT_TURN_INTERPRETATION_CLASSES:
        return derive_direct_turn_interpretation_from_raw(raw_utterance, parse_input)
    support_spans = repair_support_spans(raw_utterance, model_payload.get("quoted_support_spans"))
    needs_clarification = bool(model_payload.get("needs_clarification"))
    safe_abstain_reason = coerce_text(model_payload.get("safe_abstain_reason"))
    if interpretation_class not in {"needs_clarification", "safe_abstain"} and not support_spans:
        return derive_direct_turn_interpretation_from_raw(raw_utterance, parse_input)
    confidence = max(0.0, min(1.0, float(model_payload.get("confidence") or 0.0)))
    winner_margin = max(0.0, min(1.0, float(model_payload.get("winner_margin") or 0.0)))
    clarification_question = coerce_text(model_payload.get("clarification_question"))
    if needs_clarification and not clarification_question:
        clarification_question = default_clarification_question(raw_utterance)
    if interpretation_class == "safe_abstain" and not safe_abstain_reason:
        safe_abstain_reason = "insufficient_supported_interpretation"
    return {
        "interpretation_class": interpretation_class,
        "wants_depth": bool(model_payload.get("wants_depth")),
        "confidence": confidence,
        "winner_margin": winner_margin,
        "needs_clarification": needs_clarification,
        "clarification_question": clarification_question,
        "safe_abstain_reason": safe_abstain_reason,
        "quoted_support_spans": support_spans,
        "rationale_short": coerce_text(model_payload.get("rationale_short")),
        "parse_input_version": INPUT_VERSION,
        "source_surface": normalize_surface(parse_input.get("source_surface")),
        "raw_utterance_hash": text_hash(raw_utterance),
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    reasoning_effort = me_anna_reasoning_tiers.semantic_gating_reasoning(args.reasoning_effort)
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1
    try:
        parse_input = load_parse_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"direct-turn parse input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="direct-turn-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "direct-turn.schema.json"
        output_path = tmp_dir / "direct-turn.output.json"
        schema_path.write_text(json.dumps(build_model_schema(), ensure_ascii=True), encoding="utf-8")
        command = [
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--json",
            "-C",
            str(workspace),
            "-m",
            args.model,
            "-c",
            f'model_reasoning_effort="{reasoning_effort}"',
            "-c",
            'model_context_window=1050000',
            "-c",
            'model_auto_compact_token_limit=900000',
            "--output-schema",
            str(schema_path),
            "-o",
            str(output_path),
            build_prompt(parse_input),
        ]
        proc, latency_ms = codex_cli_common.run_codex_exec(command, cwd=workspace, timeout=300)
        if proc.returncode != 0:
            fallback = derive_direct_turn_interpretation_from_raw(parse_input.get("raw_utterance"), parse_input)
            print(
                json.dumps(
                    {
                        "status": "PASS",
                        "latencyMs": latency_ms,
                        "fallbackUsed": True,
                        "reason": coerce_text(proc.stderr) or "codex direct-turn judge failed",
                        "directTurnInterpretation": fallback,
                    },
                    ensure_ascii=True,
                )
            )
            return 0
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            fallback = derive_direct_turn_interpretation_from_raw(parse_input.get("raw_utterance"), parse_input)
            print(
                json.dumps(
                    {
                        "status": "PASS",
                        "latencyMs": latency_ms,
                        "fallbackUsed": True,
                        "reason": f"direct-turn output parse failed: {exc}",
                        "directTurnInterpretation": fallback,
                    },
                    ensure_ascii=True,
                )
            )
            return 0
        try:
            interpretation = finalize_interpretation(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        except Exception as exc:
            fallback = derive_direct_turn_interpretation_from_raw(parse_input.get("raw_utterance"), parse_input)
            print(
                json.dumps(
                    {
                        "status": "PASS",
                        "latencyMs": latency_ms,
                        "fallbackUsed": True,
                        "reason": f"direct-turn output validation failed: {exc}",
                        "directTurnInterpretation": fallback,
                    },
                    ensure_ascii=True,
                )
            )
            return 0
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "latencyMs": latency_ms,
                    "fallbackUsed": False,
                    "reason": "",
                    "directTurnInterpretation": interpretation,
                },
                ensure_ascii=True,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
