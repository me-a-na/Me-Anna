#!/usr/bin/env python3
"""Structured Codex-backed recent-context referent judge for ME-ANNA."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import tempfile
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers
import me_anna_self_unification


REFERENT_CLASSES = (
    "none",
    "assistant_list_item",
    "assistant_answer_object_item",
    "active_topic_anchor",
    "active_carry_surface",
    "prior_turn_subject",
)
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "previous_user_turn",
    "recent_turn_window",
    "assistant_answer_frames",
    "candidate_anchors",
    "current_focus_summary",
    "current_surface",
    "active_carry",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex recent-context referent judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return me_anna_self_unification.normalize_preview(value, max_chars)


def normalize_visible_reply_text(value: Any) -> str:
    text = str(value or "")
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    out: list[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if previous_blank:
                continue
            out.append("")
            previous_blank = True
            continue
        out.append(line)
        previous_blank = False
    return "\n".join(out).strip()


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value or 0.0)))
    except Exception:
        return 0.0


def dedupe_strings(values: Any, *, max_items: int = 8) -> list[str]:
    return me_anna_self_unification.dedupe_strings(values, max_items=max_items)


def _normalize_turn_window_item(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "turnId": coerce_text(payload.get("turnId")),
        "speaker": coerce_text(payload.get("speaker")) or "unknown",
        "promptPreview": normalize_preview(payload.get("promptPreview"), 220),
        "assistantText": normalize_visible_reply_text(payload.get("assistantText")),
        "updatedAt": coerce_text(payload.get("updatedAt")),
        "turnRecencyRank": max(0, int(payload.get("turnRecencyRank") or payload.get("sourceTurnRecencyRank") or 0)),
    }


def _normalize_candidate_anchor(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "anchorId": coerce_text(payload.get("anchorId")),
        "anchorClass": coerce_text(payload.get("anchorClass")),
        "anchorLabel": normalize_preview(payload.get("anchorLabel"), 180),
        "anchorText": normalize_preview(payload.get("anchorText"), 240),
        "ordinal": max(0, int(payload.get("ordinal") or 0)),
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "sourceConsultClass": coerce_text(payload.get("sourceConsultClass")),
        "sourceConsultTarget": coerce_text(payload.get("sourceConsultTarget")),
        "sourceSelfTurnFacet": coerce_text(payload.get("sourceSelfTurnFacet")),
        "sourceSelfAnswerSurfaceClass": coerce_text(payload.get("sourceSelfAnswerSurfaceClass")),
        "sourceTurnRecencyRank": max(0, int(payload.get("sourceTurnRecencyRank") or 0)),
        "sourceTurnPromptPreview": normalize_preview(payload.get("sourceTurnPromptPreview"), 220),
        "anchorGroupId": coerce_text(payload.get("anchorGroupId")),
        "anchorGroupIndex": max(0, int(payload.get("anchorGroupIndex") or 0)),
        "anchorLineIndex": max(0, int(payload.get("anchorLineIndex") or 0)),
        "anchorListKind": coerce_text(payload.get("anchorListKind")),
    }


def _normalize_answer_frame_item(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    item_kind = coerce_text(payload.get("itemKind") or payload.get("item_kind")).lower()
    if item_kind not in {"numbered", "bullet", "answer_object"}:
        item_kind = "numbered"
    return {
        "itemId": coerce_text(payload.get("itemId") or payload.get("item_id")),
        "ordinal": max(0, int(payload.get("ordinal") or 0)),
        "itemKind": item_kind,
        "label": normalize_preview(payload.get("label"), 180),
        "text": normalize_preview(payload.get("text"), 240),
        "lineIndex": max(0, int(payload.get("lineIndex") or 0)),
    }


def _normalize_answer_frame(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    frame_scope = coerce_text(payload.get("frameScope") or payload.get("frame_scope")).lower()
    if frame_scope not in {"live_immediate", "quoted_embedded", "older_carry"}:
        frame_scope = "older_carry"
    frame_kind = coerce_text(payload.get("frameKind") or payload.get("frame_kind")).lower()
    if frame_kind not in {"enumerated_items", "answer_object"}:
        frame_kind = "enumerated_items"
    return {
        "frameId": coerce_text(payload.get("frameId") or payload.get("frame_id")),
        "frameScope": frame_scope,
        "frameKind": frame_kind,
        "sourceTurnId": coerce_text(payload.get("sourceTurnId") or payload.get("source_turn_id")),
        "sourcePromptPreview": normalize_preview(payload.get("sourcePromptPreview") or payload.get("source_prompt_preview"), 220),
        "sourceSpeaker": normalize_preview(payload.get("sourceSpeaker") or payload.get("source_speaker"), 80),
        "frameOrder": max(0, int(payload.get("frameOrder") or 0)),
        "sourceTurnRecencyRank": max(0, int(payload.get("sourceTurnRecencyRank") or 999)),
        "items": [
            _normalize_answer_frame_item(item)
            for item in (payload.get("items") if isinstance(payload.get("items"), list) else [])
            if _normalize_answer_frame_item(item).get("itemId") or _normalize_answer_frame_item(item).get("ordinal")
        ][:16],
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("recent-context referent input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"recent-context referent input contained forbidden keys: {', '.join(extra)}")
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "previous_user_turn": normalize_preview(raw.get("previous_user_turn"), 220),
        "recent_turn_window": [
            _normalize_turn_window_item(item)
            for item in (raw.get("recent_turn_window") if isinstance(raw.get("recent_turn_window"), list) else [])
            if _normalize_turn_window_item(item).get("turnId") or _normalize_turn_window_item(item).get("assistantText") or _normalize_turn_window_item(item).get("promptPreview")
        ][:8],
        "assistant_answer_frames": [
            _normalize_answer_frame(item)
            for item in (raw.get("assistant_answer_frames") if isinstance(raw.get("assistant_answer_frames"), list) else [])
            if _normalize_answer_frame(item).get("frameId") or _normalize_answer_frame(item).get("items")
        ][:16],
        "candidate_anchors": [
            _normalize_candidate_anchor(item)
            for item in (raw.get("candidate_anchors") if isinstance(raw.get("candidate_anchors"), list) else [])
            if _normalize_candidate_anchor(item).get("anchorId") or _normalize_candidate_anchor(item).get("anchorText")
        ][:16],
        "current_focus_summary": normalize_preview(raw.get("current_focus_summary"), 220),
        "current_surface": {
            "selfTurnFacet": coerce_text(((raw.get("current_surface") or {}) if isinstance(raw.get("current_surface"), dict) else {}).get("selfTurnFacet")),
            "selfAnswerSurfaceClass": coerce_text(((raw.get("current_surface") or {}) if isinstance(raw.get("current_surface"), dict) else {}).get("selfAnswerSurfaceClass")),
            "selfAnswerSurfaceId": coerce_text(((raw.get("current_surface") or {}) if isinstance(raw.get("current_surface"), dict) else {}).get("selfAnswerSurfaceId")),
            "summary": normalize_preview(((raw.get("current_surface") or {}) if isinstance(raw.get("current_surface"), dict) else {}).get("summary"), 220),
        },
        "active_carry": {
            "family": coerce_text(((raw.get("active_carry") or {}) if isinstance(raw.get("active_carry"), dict) else {}).get("family")),
            "summary": normalize_preview(((raw.get("active_carry") or {}) if isinstance(raw.get("active_carry"), dict) else {}).get("summary"), 220),
        },
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "chosen_referent": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "referent_class": {"type": "string", "enum": list(REFERENT_CLASSES)},
                    "referent_id": {"type": "string"},
                    "referent_label": {"type": "string"},
                    "source_turn_id": {"type": "string"},
                    "matched_text": {"type": "string"},
                },
                "required": ["referent_class", "referent_id", "referent_label", "source_turn_id", "matched_text"],
            },
            "candidate_referents": {
                "type": "array",
                "maxItems": 6,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "referent_class": {"type": "string", "enum": list(REFERENT_CLASSES)},
                        "referent_id": {"type": "string"},
                        "referent_label": {"type": "string"},
                        "source_turn_id": {"type": "string"},
                        "matched_text": {"type": "string"},
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    },
                    "required": ["referent_class", "referent_id", "referent_label", "source_turn_id", "matched_text", "confidence"],
                },
            },
            "chosen_frame_id": {"type": "string"},
            "chosen_frame_scope": {"type": "string", "enum": ["none", "live_immediate", "quoted_embedded", "older_carry"]},
            "chosen_item_ordinal": {"type": "integer", "minimum": 0},
            "frame_candidates": {
                "type": "array",
                "maxItems": 6,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "frame_id": {"type": "string"},
                        "frame_scope": {"type": "string", "enum": ["live_immediate", "quoted_embedded", "older_carry"]},
                        "source_turn_id": {"type": "string"},
                        "frame_summary": {"type": "string"},
                        "item_ordinal": {"type": "integer", "minimum": 0},
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    },
                    "required": ["frame_id", "frame_scope", "source_turn_id", "frame_summary", "item_ordinal", "confidence"],
                },
            },
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "ambiguity_flag": {"type": "boolean"},
            "rationale_short": {"type": "string"},
        },
        "required": ["chosen_referent", "candidate_referents", "chosen_frame_id", "chosen_frame_scope", "chosen_item_ordinal", "frame_candidates", "confidence", "ambiguity_flag", "rationale_short"],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned recent-context referent judge for one operator-visible ME-ANNA turn.",
            "Resolve what the current prompt most likely refers to inside the immediate recent session context.",
            "",
            "Allowed referent classes:",
            "- assistant_list_item",
            "- assistant_answer_object_item",
            "- active_topic_anchor",
            "- active_carry_surface",
            "- prior_turn_subject",
            "- none",
            "",
            "Rules:",
            "- Use the whole current prompt, not only one token.",
            "- Choose scope first, item second.",
            "- Consider surrounding context and whether one clause points back while another adds a new instruction.",
            "- Prefer the immediately previous assistant answer frame when it clearly fits better than stale older context.",
            "- Prefer anchors from sourceTurnRecencyRank=0 when the prompt clearly points to the immediately previous assistant answer.",
            "- If the same ordinal appears multiple times inside one assistant turn, prefer the later list block with the larger anchorGroupIndex / anchorLineIndex unless the prompt explicitly rebinds older context.",
            "- Quoted/pasted older frames may win only on explicit rebind to older context.",
            "- If the prompt is genuinely ambiguous, set ambiguity_flag=true.",
            "- Return candidate_referents with confidence spread, not only a winner.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def _build_candidate_from_anchor(anchor: dict[str, Any], confidence: float, matched_text: str = "") -> dict[str, Any]:
    return {
        "referent_class": "assistant_list_item" if coerce_text(anchor.get("anchorClass")) in {"assistant_numbered_item", "assistant_bullet_item"} else "prior_turn_subject",
        "referent_id": coerce_text(anchor.get("anchorId")),
        "referent_label": coerce_text(anchor.get("anchorLabel")) or coerce_text(anchor.get("anchorText")),
        "source_turn_id": coerce_text(anchor.get("sourceTurnId")),
        "matched_text": normalize_preview(matched_text or anchor.get("anchorText"), 180),
        "confidence": clamp01(confidence),
    }


def _anchor_sort_key(anchor: dict[str, Any]) -> tuple[int, int, int]:
    return (
        max(0, int(anchor.get("sourceTurnRecencyRank") if "sourceTurnRecencyRank" in anchor else 999)),
        -max(0, int(anchor.get("anchorGroupIndex") if "anchorGroupIndex" in anchor else 0)),
        -max(0, int(anchor.get("anchorLineIndex") if "anchorLineIndex" in anchor else 0)),
    )


def _frame_sort_key(frame: dict[str, Any]) -> tuple[int, int]:
    scope = coerce_text(frame.get("frameScope"))
    scope_rank = {"live_immediate": 0, "quoted_embedded": 1, "older_carry": 2}.get(scope, 9)
    return (
        scope_rank,
        -max(0, int(frame.get("frameOrder") or 0)),
    )


def _frame_candidate(frame: dict[str, Any], *, ordinal: int, confidence: float) -> dict[str, Any]:
    return {
        "frame_id": coerce_text(frame.get("frameId")),
        "frame_scope": coerce_text(frame.get("frameScope")),
        "source_turn_id": coerce_text(frame.get("sourceTurnId")),
        "frame_summary": normalize_preview(frame.get("summary"), 220),
        "item_ordinal": max(0, int(ordinal or 0)),
        "confidence": clamp01(confidence),
    }


def prompt_explicitly_rebinds_older_context(prompt_text: str) -> bool:
    normalized = coerce_text(prompt_text).lower()
    if re.search(r"\b\d{1,2}:\d{2}\b", normalized):
        return True
    return any(
        marker in normalized
        for marker in (
            "old answer",
            "older answer",
            "earlier answer",
            "that old answer",
            "quoted answer",
            "quoted transcript",
            "pasted transcript",
            "from the transcript",
        )
    )


def _build_candidate_from_frame_item(frame: dict[str, Any], item: dict[str, Any], confidence: float, matched_text: str = "") -> dict[str, Any]:
    normalized_item = _normalize_answer_frame_item(item)
    return {
        "referent_class": "assistant_list_item" if coerce_text(normalized_item.get("itemKind")) in {"numbered", "bullet"} else "assistant_answer_object_item",
        "referent_id": coerce_text(normalized_item.get("itemId")),
        "referent_label": coerce_text(normalized_item.get("label")) or coerce_text(normalized_item.get("text")),
        "source_turn_id": coerce_text(frame.get("sourceTurnId")),
        "matched_text": normalize_preview(matched_text or normalized_item.get("text"), 180),
        "confidence": clamp01(confidence),
    }


def derive_fallback_resolution(parse_input: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(parse_input.get("prompt_text")).lower()
    frames = parse_input.get("assistant_answer_frames") if isinstance(parse_input.get("assistant_answer_frames"), list) else []
    anchors = parse_input.get("candidate_anchors") if isinstance(parse_input.get("candidate_anchors"), list) else []
    ordinal = 0
    if match := re.search(r"\bnr\s+(\d{1,2})\b", prompt):
        ordinal = max(0, int(match.group(1)))
    if not ordinal and (match := re.search(r"\bpoint\s+(\d{1,2})\b", prompt)):
        ordinal = max(0, int(match.group(1)))
    ordinal_map = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
    if not ordinal:
        for word, value in ordinal_map.items():
            if re.search(rf"\b{word}\b", prompt):
                ordinal = value
                break
    if ordinal:
        explicit_older_rebind = prompt_explicitly_rebinds_older_context(prompt)
        matching_frames = []
        for frame in frames:
            normalized_frame = _normalize_answer_frame(frame)
            normalized_items = normalized_frame.get("items") if isinstance(normalized_frame.get("items"), list) else []
            matching_item = next(
                (
                    _normalize_answer_frame_item(item)
                    for item in normalized_items
                    if max(0, int((item if isinstance(item, dict) else {}).get("ordinal") or 0)) == ordinal
                ),
                {},
            )
            if matching_item:
                matching_frames.append((normalized_frame, matching_item))
        if matching_frames:
            scoped_pairs = [
                pair
                for pair in matching_frames
                if explicit_older_rebind or coerce_text(pair[0].get("frameScope")) != "quoted_embedded"
            ]
            preferred_pairs = [
                pair for pair in scoped_pairs if coerce_text(pair[0].get("frameScope")) == ("quoted_embedded" if explicit_older_rebind else "live_immediate")
            ] or scoped_pairs
            ranked_pairs = sorted(preferred_pairs, key=lambda pair: _frame_sort_key(pair[0]))
            chosen_frame, chosen_item = ranked_pairs[0]
            chosen = _build_candidate_from_frame_item(chosen_frame, chosen_item, 0.0, matched_text=f"ordinal {ordinal}")
            candidates = [
                _build_candidate_from_frame_item(frame, item, 0.0, matched_text=f"ordinal {ordinal}")
                for frame, item in ranked_pairs[:4]
            ]
            return {
                "chosen_referent": {key: chosen[key] for key in ("referent_class", "referent_id", "referent_label", "source_turn_id", "matched_text")},
                "candidate_referents": candidates,
                "chosen_frame_id": coerce_text(chosen_frame.get("frameId")),
                "chosen_frame_scope": coerce_text(chosen_frame.get("frameScope")),
                "chosen_item_ordinal": ordinal,
                "frame_candidates": [_frame_candidate(frame, ordinal=ordinal, confidence=0.0) for frame, _item in ranked_pairs[:4]],
                "confidence": 0.0,
                "ambiguity_flag": False,
                "rationale_short": "Conservative fallback preferred the scoped assistant answer frame before using flat anchors.",
            }
        matches = [item for item in anchors if isinstance(item, dict) and max(0, int(item.get("ordinal") or 0)) == ordinal]
        if len(matches) == 1:
            chosen = _build_candidate_from_anchor(matches[0], 0.0, matched_text=f"ordinal {ordinal}")
            return {
                "chosen_referent": {key: chosen[key] for key in ("referent_class", "referent_id", "referent_label", "source_turn_id", "matched_text")},
                "candidate_referents": [chosen],
                "chosen_frame_id": coerce_text(matches[0].get("anchorGroupId")),
                "chosen_frame_scope": coerce_text(matches[0].get("anchorFrameScope")),
                "chosen_item_ordinal": ordinal,
                "frame_candidates": [
                    {
                        "frame_id": coerce_text(matches[0].get("anchorGroupId")),
                        "frame_scope": coerce_text(matches[0].get("anchorFrameScope")) or "older_carry",
                        "source_turn_id": coerce_text(matches[0].get("sourceTurnId")),
                        "frame_summary": normalize_preview(matches[0].get("anchorText"), 220),
                        "item_ordinal": ordinal,
                        "confidence": 0.0,
                    }
                ],
                "confidence": 0.0,
                "ambiguity_flag": False,
                "rationale_short": "Conservative fallback matched the prompt to one immediate recent ordinal anchor.",
            }
        if len(matches) > 1:
            ranked = sorted(matches, key=_anchor_sort_key)
            best = ranked[0]
            immediate_matches = [
                item
                for item in ranked
                if max(0, int(item.get("sourceTurnRecencyRank") if "sourceTurnRecencyRank" in item else 999))
                == max(0, int(best.get("sourceTurnRecencyRank") if "sourceTurnRecencyRank" in best else 999))
            ]
            if immediate_matches:
                chosen = _build_candidate_from_anchor(sorted(immediate_matches, key=_anchor_sort_key)[0], 0.0, matched_text=f"ordinal {ordinal}")
                candidates = [_build_candidate_from_anchor(item, 0.0, matched_text=f"ordinal {ordinal}") for item in ranked[:4]]
                return {
                    "chosen_referent": {key: chosen[key] for key in ("referent_class", "referent_id", "referent_label", "source_turn_id", "matched_text")},
                    "candidate_referents": candidates,
                    "chosen_frame_id": coerce_text(sorted(immediate_matches, key=_anchor_sort_key)[0].get("anchorGroupId")),
                    "chosen_frame_scope": coerce_text(sorted(immediate_matches, key=_anchor_sort_key)[0].get("anchorFrameScope")) or "older_carry",
                    "chosen_item_ordinal": ordinal,
                    "frame_candidates": [
                        {
                            "frame_id": coerce_text(item.get("anchorGroupId")),
                            "frame_scope": coerce_text(item.get("anchorFrameScope")) or "older_carry",
                            "source_turn_id": coerce_text(item.get("sourceTurnId")),
                            "frame_summary": normalize_preview(item.get("anchorText"), 220),
                            "item_ordinal": ordinal,
                            "confidence": 0.0,
                        }
                        for item in ranked[:4]
                    ],
                    "confidence": 0.0,
                    "ambiguity_flag": False,
                    "rationale_short": "Conservative fallback preferred the most recent matching assistant list block for the requested ordinal.",
                }
            candidates = [_build_candidate_from_anchor(item, 0.0, matched_text=f"ordinal {ordinal}") for item in ranked[:4]]
            return {
                "chosen_referent": {"referent_class": "none", "referent_id": "", "referent_label": "", "source_turn_id": "", "matched_text": ""},
                "candidate_referents": candidates,
                "chosen_frame_id": "",
                "chosen_frame_scope": "none",
                "chosen_item_ordinal": ordinal,
                "frame_candidates": [
                    {
                        "frame_id": coerce_text(item.get("anchorGroupId")),
                        "frame_scope": coerce_text(item.get("anchorFrameScope")) or "older_carry",
                        "source_turn_id": coerce_text(item.get("sourceTurnId")),
                        "frame_summary": normalize_preview(item.get("anchorText"), 220),
                        "item_ordinal": ordinal,
                        "confidence": 0.0,
                    }
                    for item in ranked[:4]
                ],
                "confidence": 0.0,
                "ambiguity_flag": True,
                "rationale_short": "Conservative fallback found multiple immediate ordinal anchors and could not choose one safely.",
            }
    return {
        "chosen_referent": {"referent_class": "none", "referent_id": "", "referent_label": "", "source_turn_id": "", "matched_text": ""},
        "candidate_referents": [],
        "chosen_frame_id": "",
        "chosen_frame_scope": "none",
        "chosen_item_ordinal": 0,
        "frame_candidates": [],
        "confidence": 0.0,
        "ambiguity_flag": False,
        "rationale_short": "Conservative fallback found no stable recent-context referent.",
    }


def _normalize_candidate(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    referent_class = coerce_text(payload.get("referent_class")).lower()
    return {
        "referent_class": referent_class if referent_class in REFERENT_CLASSES else "none",
        "referent_id": coerce_text(payload.get("referent_id")),
        "referent_label": normalize_preview(payload.get("referent_label"), 180),
        "source_turn_id": coerce_text(payload.get("source_turn_id")),
        "matched_text": normalize_preview(payload.get("matched_text"), 180),
        "confidence": clamp01(payload.get("confidence")),
    }


def finalize_resolution(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    chosen = _normalize_candidate(model_payload.get("chosen_referent"))
    candidates = [_normalize_candidate(item) for item in (model_payload.get("candidate_referents") if isinstance(model_payload.get("candidate_referents"), list) else []) if _normalize_candidate(item).get("referent_class") != "none" or _normalize_candidate(item).get("referent_id")]
    if chosen.get("referent_class") == "none" and not candidates:
        return derive_fallback_resolution(parse_input)
    return {
        "chosen_referent": {key: chosen[key] for key in ("referent_class", "referent_id", "referent_label", "source_turn_id", "matched_text")},
        "candidate_referents": candidates[:6],
        "chosen_frame_id": coerce_text(model_payload.get("chosen_frame_id")),
        "chosen_frame_scope": coerce_text(model_payload.get("chosen_frame_scope")) or "none",
        "chosen_item_ordinal": max(0, int(model_payload.get("chosen_item_ordinal") or 0)),
        "frame_candidates": [
            {
                "frame_id": coerce_text(item.get("frame_id")),
                "frame_scope": coerce_text(item.get("frame_scope")) or "older_carry",
                "source_turn_id": coerce_text(item.get("source_turn_id")),
                "frame_summary": normalize_preview(item.get("frame_summary"), 220),
                "item_ordinal": max(0, int(item.get("item_ordinal") or 0)),
                "confidence": clamp01(item.get("confidence")),
            }
            for item in (model_payload.get("frame_candidates") if isinstance(model_payload.get("frame_candidates"), list) else [])
            if isinstance(item, dict) and coerce_text(item.get("frame_id"))
        ][:6],
        "confidence": clamp01(model_payload.get("confidence")),
        "ambiguity_flag": bool(model_payload.get("ambiguity_flag")),
        "rationale_short": normalize_preview(model_payload.get("rationale_short"), 220) or derive_fallback_resolution(parse_input)["rationale_short"],
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    reasoning_effort = me_anna_reasoning_tiers.semantic_gating_reasoning(args.reasoning_effort)
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1
    try:
        parse_input = load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"recent-context referent input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="recent-context-referent-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "recent-context-referent.schema.json"
        output_path = tmp_dir / "recent-context-referent.output.json"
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
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": coerce_text(proc.stderr) or "codex recent-context referent judge failed", "recentContextReferentResolution": derive_fallback_resolution(parse_input)}, ensure_ascii=True))
            return 0
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": f"recent-context referent output parse failed: {exc}", "recentContextReferentResolution": derive_fallback_resolution(parse_input)}, ensure_ascii=True))
            return 0
        resolution = finalize_resolution(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": False, "reason": "", "recentContextReferentResolution": resolution}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
