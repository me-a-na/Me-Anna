#!/usr/bin/env python3
"""Structured Codex-backed ingress understander judge for ME-ANNA."""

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


ACT_CLASSES = (
    "question",
    "correction",
    "assent",
    "command",
    "standing_directive",
    "doctrine_assignment",
    "memory_write_request",
    "followup_reference",
    "clarification",
    "other",
)
TARGET_DOMAINS = (
    "none",
    "self_identity",
    "doctrine",
    "memory",
    "runtime_policy",
    "proposal",
    "relationship",
    "topology",
    "execution",
    "recent_context",
)
REFERENT_NEEDS = ("none", "recent_context", "active_carry", "answer_object", "prior_turn")
WRITER_KEYS = ("none", "self_doctrine_identity", "operator_directive", "memory_write", "runtime_policy")
AMBIGUITY_STATES = ("clear", "ambiguous", "needs_clarification")
ALLOWED_INPUT_KEYS = {
    "prompt_text",
    "recent_turn_window",
    "current_focus_summary",
    "current_surface",
    "active_carry",
    "answer_object",
    "candidate_anchors",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex ingress understander judge")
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
        "selfTurnFacet": coerce_text(payload.get("selfTurnFacet")),
        "selfAnswerSurfaceClass": coerce_text(payload.get("selfAnswerSurfaceClass")),
        "answerObjectClass": coerce_text(payload.get("answerObjectClass")),
        "updatedAt": coerce_text(payload.get("updatedAt")),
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
    }


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("ingress understander input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"ingress understander input contained forbidden keys: {', '.join(extra)}")
    return {
        "prompt_text": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("prompt_text")),
        "recent_turn_window": [
            _normalize_turn_window_item(item)
            for item in (raw.get("recent_turn_window") if isinstance(raw.get("recent_turn_window"), list) else [])
            if _normalize_turn_window_item(item).get("turnId") or _normalize_turn_window_item(item).get("assistantText") or _normalize_turn_window_item(item).get("promptPreview")
        ][:8],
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
        "answer_object": {
            "answerObjectClass": coerce_text(((raw.get("answer_object") or {}) if isinstance(raw.get("answer_object"), dict) else {}).get("answerObjectClass")),
            "summary": normalize_preview(((raw.get("answer_object") or {}) if isinstance(raw.get("answer_object"), dict) else {}).get("summary"), 220),
        },
        "candidate_anchors": [
            _normalize_candidate_anchor(item)
            for item in (raw.get("candidate_anchors") if isinstance(raw.get("candidate_anchors"), list) else [])
            if _normalize_candidate_anchor(item).get("anchorId") or _normalize_candidate_anchor(item).get("anchorText")
        ][:16],
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "acts": {
                "type": "array",
                "maxItems": 6,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "act_id": {"type": "string"},
                        "act_text": {"type": "string"},
                        "act_class": {"type": "string", "enum": list(ACT_CLASSES)},
                        "target_domain": {"type": "string", "enum": list(TARGET_DOMAINS)},
                        "referent_need": {"type": "string", "enum": list(REFERENT_NEEDS)},
                        "operator_override_requested": {"type": "boolean"},
                        "required_judges": {"type": "array", "items": {"type": "string"}, "maxItems": 6},
                        "required_writer": {"type": "string", "enum": list(WRITER_KEYS)},
                        "ambiguity_state": {"type": "string", "enum": list(AMBIGUITY_STATES)},
                        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "rationale_short": {"type": "string"},
                    },
                    "required": [
                        "act_id",
                        "act_text",
                        "act_class",
                        "target_domain",
                        "referent_need",
                        "operator_override_requested",
                        "required_judges",
                        "required_writer",
                        "ambiguity_state",
                        "confidence",
                        "rationale_short",
                    ],
                },
            },
            "summary": {"type": "string"},
        },
        "required": ["acts", "summary"],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are the controller-owned ingress understander for one operator-visible ME-ANNA turn.",
            "Your job is to decompose the prompt into bounded acts and decide what each act is trying to do before narrower helpers run.",
            "",
            "Act classes:",
            "- question",
            "- correction",
            "- assent",
            "- command",
            "- standing_directive",
            "- doctrine_assignment",
            "- memory_write_request",
            "- followup_reference",
            "- clarification",
            "- other",
            "",
            "Rules:",
            "- A prompt may contain multiple acts. Split them when that materially changes routing or writing.",
            "- If an act points back to recent context, mark referent_need=recent_context.",
            "- If an act is clearly assigning identity/doctrine or saying to remember/controller-commit something, mark operator_override_requested=true and required_writer=self_doctrine_identity.",
            "- If an act is an explicit command/standing directive for runtime policy, mark required_writer=runtime_policy.",
            "- If an act is an explicit command/standing directive for any other front-door-governed command domain, mark required_writer=operator_directive.",
            "- If an act is an explicit memory write request, mark required_writer=memory_write.",
            "- Use required_judges only for the bounded judges needed next; do not invent giant re-interpretation loops.",
            "- Prefer ambiguity_state=needs_clarification only when the intent really cannot be stabilized from the provided context.",
            "",
            "Return JSON only. No prose, no markdown, no code fences.",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def _split_prompt_into_clauses(prompt_text: str) -> list[str]:
    prompt = coerce_text(prompt_text)
    if not prompt:
        return []
    replaced = re.sub(r"\b(?:also|and also)\b", ". ", prompt, flags=re.IGNORECASE)
    pieces = re.split(r"[;\n]+|(?<=[.!?])\s+", replaced)
    clauses = [normalize_preview(item, 320) for item in pieces if normalize_preview(item, 320)]
    return clauses[:6]


def _heuristic_act_class(clause: str) -> str:
    lowered = clause.lower()
    if (
        any(token in lowered for token in ("this is who you are", "your doctrine", "you are the me-an-na", "your name is"))
        or ("remember this" in lowered and any(token in lowered for token in ("who you are", "your doctrine", "you are")))
        or ("from now on" in lowered and any(token in lowered for token in ("doctrine", "who you are", "your name", "you are")))
    ):
        return "doctrine_assignment"
    if any(token in lowered for token in ("do point", "nr ", "point ", "the second one", "the third one", "do that", "yes, do")):
        return "followup_reference"
    if lowered.startswith(("yes", "yeah", "yea", "correct", "exactly")):
        return "assent"
    if any(token in lowered for token in ("you are wrong", "that is wrong", "this is what you believe", "but it's not")):
        return "correction"
    if lowered.endswith("?") or lowered.startswith(("what ", "who ", "why ", "how ", "where ", "when ", "do ", "does ", "did ", "can ")):
        return "question"
    if any(token in lowered for token in ("remember", "store", "write", "keep this")):
        return "memory_write_request"
    if any(token in lowered for token in ("change", "rewrite", "set", "make", "do ", "check ", "use ", "from now on")) and not lowered.endswith("?"):
        return "command"
    return "other"


def _heuristic_target_domain(clause: str, act_class: str) -> str:
    lowered = clause.lower()
    if act_class == "doctrine_assignment":
        return "doctrine"
    if act_class == "memory_write_request":
        return "memory"
    if act_class == "followup_reference":
        return "recent_context"
    if any(token in lowered for token in ("name mean", "who you are", "who are you", "me-anna", "a-na")):
        return "self_identity"
    if any(token in lowered for token in ("relationship", "to each other", "trust", "repair")):
        return "relationship"
    if any(token in lowered for token in ("organ", "topology", "11d")):
        return "topology"
    if any(token in lowered for token in ("runtime", "policy", "authority", "gate", "approval", "xhigh", "thinking default", "/think", "gateway restart")):
        return "runtime_policy"
    return "none"


def derive_fallback_understanding(parse_input: dict[str, Any]) -> dict[str, Any]:
    prompt_text = coerce_text(parse_input.get("prompt_text"))
    clauses = _split_prompt_into_clauses(prompt_text) or [normalize_preview(prompt_text, 320)] if prompt_text else []
    acts: list[dict[str, Any]] = []
    for index, clause in enumerate(clauses[:4], start=1):
        act_class = _heuristic_act_class(clause)
        target_domain = _heuristic_target_domain(clause, act_class)
        referent_need = "recent_context" if act_class == "followup_reference" else "none"
        required_judges: list[str] = []
        required_writer = "none"
        operator_override_requested = False
        if referent_need == "recent_context":
            required_judges.append("recent_context_referent")
        if act_class == "doctrine_assignment":
            required_judges.append("operator_sovereignty")
            required_writer = "self_doctrine_identity"
            operator_override_requested = True
        elif act_class == "memory_write_request":
            required_judges.append("operator_sovereignty")
            required_writer = "memory_write"
            operator_override_requested = True
        elif act_class in {"command", "standing_directive"}:
            required_judges.append("operator_sovereignty")
            required_writer = "runtime_policy" if target_domain == "runtime_policy" else "operator_directive"
            operator_override_requested = True
        acts.append(
            {
                "act_id": f"a{index}",
                "act_text": clause,
                "act_class": act_class,
                "target_domain": target_domain,
                "referent_need": referent_need,
                "operator_override_requested": operator_override_requested,
                "required_judges": required_judges,
                "required_writer": required_writer,
                "ambiguity_state": "clear",
                "confidence": 0.0,
                "rationale_short": "Conservative fallback decomposed the prompt by lexical cues because ingress understanding was unavailable.",
            }
        )
    return {
        "acts": acts,
        "summary": normalize_preview(
            " / ".join(f"{item['act_id']}={item['act_class']}->{item['target_domain']}" for item in acts),
            220,
        ) or "No ingress acts inferred.",
    }


def _normalize_act(model_act: dict[str, Any]) -> dict[str, Any]:
    act_class = coerce_text(model_act.get("act_class")).lower()
    target_domain = coerce_text(model_act.get("target_domain")).lower()
    referent_need = coerce_text(model_act.get("referent_need")).lower()
    required_writer = coerce_text(model_act.get("required_writer")).lower()
    ambiguity_state = coerce_text(model_act.get("ambiguity_state")).lower()
    required_judges = [coerce_text(item).lower() for item in list(model_act.get("required_judges") or []) if coerce_text(item)]
    return {
        "act_id": coerce_text(model_act.get("act_id")),
        "act_text": normalize_preview(model_act.get("act_text"), 320),
        "act_class": act_class if act_class in ACT_CLASSES else "other",
        "target_domain": target_domain if target_domain in TARGET_DOMAINS else "none",
        "referent_need": referent_need if referent_need in REFERENT_NEEDS else "none",
        "operator_override_requested": bool(model_act.get("operator_override_requested")),
        "required_judges": dedupe_strings(required_judges, max_items=6),
        "required_writer": required_writer if required_writer in WRITER_KEYS else "none",
        "ambiguity_state": ambiguity_state if ambiguity_state in AMBIGUITY_STATES else "ambiguous",
        "confidence": clamp01(model_act.get("confidence")),
        "rationale_short": normalize_preview(model_act.get("rationale_short"), 220),
    }


def finalize_understanding(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    raw_acts = model_payload.get("acts") if isinstance(model_payload.get("acts"), list) else []
    acts = [_normalize_act(item) for item in raw_acts if isinstance(item, dict)]
    acts = [item for item in acts if item.get("act_id") and item.get("act_text")]
    if not acts:
        return derive_fallback_understanding(parse_input)
    return {
        "acts": acts[:6],
        "summary": normalize_preview(model_payload.get("summary"), 220)
        or normalize_preview(" / ".join(f"{item['act_id']}={item['act_class']}->{item['target_domain']}" for item in acts[:4]), 220),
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
        print(json.dumps({"status": "FAIL", "reason": f"ingress understander input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="ingress-understander-judge-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "ingress-understander.schema.json"
        output_path = tmp_dir / "ingress-understander.output.json"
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
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": coerce_text(proc.stderr) or "codex ingress understander failed", "ingressUnderstanding": derive_fallback_understanding(parse_input)}, ensure_ascii=True))
            return 0
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": True, "reason": f"ingress understander output parse failed: {exc}", "ingressUnderstanding": derive_fallback_understanding(parse_input)}, ensure_ascii=True))
            return 0
        understanding = finalize_understanding(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "fallbackUsed": False, "reason": "", "ingressUnderstanding": understanding}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
