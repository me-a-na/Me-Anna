#!/usr/bin/env python3
"""Structured Codex-backed semantic consult-class parser for ME-ANNA."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import time
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
CONSULT_TAXONOMY_REGISTRY_NAME = "me_anna_consult_taxonomy_registry.json"
CONSULT_TAXONOMY_REGISTRY_REL = pathlib.Path("brain") / "config" / CONSULT_TAXONOMY_REGISTRY_NAME
FALLBACK_TAXONOMY_REGISTRY_PATH = SCRIPT_DIR.parent / "config" / CONSULT_TAXONOMY_REGISTRY_NAME
CONSULT_CLASSES = (
    "self_identity",
    "operator_relationship",
    "meaning_reflection",
    "uncertainty_assessment",
    "world_runtime",
    "consequence_boundary",
    "mutation_planning",
    "routine",
)
CONSULT_TARGETS = ("none", "backvoice", "controller_truth", "both")
SURFACES = ("telegram", "browser", "other")
PARSE_INPUT_VERSION = "v1"
ALLOWED_INPUT_KEYS = {"raw_utterance", "source_surface", "timestamp", "session_key", "message_id", "reply_target"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex semantic consult parser")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", errors="replace")).hexdigest()


def normalize_surface(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in SURFACES else "other"


def load_parse_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("consult parse input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"consult parse input contained forbidden keys: {', '.join(extra)}")
    return {
        "raw_utterance": coerce_text(raw.get("raw_utterance")),
        "source_surface": normalize_surface(raw.get("source_surface")),
        "timestamp": coerce_text(raw.get("timestamp")),
        "session_key": coerce_text(raw.get("session_key")),
        "message_id": coerce_text(raw.get("message_id")),
        "reply_target": coerce_text(raw.get("reply_target")),
    }


def build_model_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "consult_class": {"type": "string", "enum": list(CONSULT_CLASSES)},
            "consult_target": {"type": "string", "enum": list(CONSULT_TARGETS)},
            "requires_backvoice": {"type": "boolean"},
            "requires_controller_truth": {"type": "boolean"},
            "requires_provenance_explicitness": {"type": "boolean"},
            "requires_action_boundary_check": {"type": "boolean"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "abstain": {"type": "boolean"},
            "abstain_reason": {"type": "string"},
            "anchor_text_or_none": {"type": "string"},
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
            "consult_class",
            "consult_target",
            "requires_backvoice",
            "requires_controller_truth",
            "requires_provenance_explicitness",
            "requires_action_boundary_check",
            "confidence",
            "abstain",
            "abstain_reason",
            "anchor_text_or_none",
            "quoted_support_spans",
            "rationale_short",
        ],
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    parse_input_json = json.dumps(parse_input, ensure_ascii=True)
    return "\n".join(
        [
            "You are given one JSON object named PARSE_INPUT.",
            "The utterance to classify is exactly the string value of PARSE_INPUT.raw_utterance.",
            "That raw_utterance is present below. Do not claim it is missing.",
            "Do NOT classify this instruction text or the JSON key names.",
            "Every value in anchor_text_or_none and quoted_support_spans.text must be an exact substring of PARSE_INPUT.raw_utterance.",
            "If you cannot support the classification from PARSE_INPUT.raw_utterance alone, abstain.",
            "Important doctrine:",
            "- identity / relationship / meaning / uncertainty prompts must be separated cleanly",
            "- use consult_target to distinguish backvoice need from controller-truth need",
            "- if uncertain, abstain rather than forcing a class",
            "- do not convert parser instructions into the thing being classified",
            "",
            "PARSE_INPUT_JSON:",
            parse_input_json,
        ]
    ).strip()


def repair_support_spans(raw_utterance: str, spans: Any, anchor_text: str) -> list[dict[str, Any]]:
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
    if not out and anchor_text:
        located = raw.find(anchor_text)
        if located >= 0:
            out.append({"text": anchor_text, "start": located, "end": located + len(anchor_text)})
    return out[:4]


SELF_IDENTITY_MARKERS = (
    "who are you",
    "do you know who you are",
    "what are you exactly",
    "what should i call you",
    "what would you want me to call you",
    "what do you prefer i call you",
    "would you prefer i call you she",
    "same one from yesterday",
    "do you want to contact me",
    "would you want to contact me",
    "permission to contact me",
    "permission to contact you",
    "contact me whenever you want",
    "contact you whenever you want",
    "are you able to contact me whenever you want now",
    "when you miss me",
    "miss me",
    "if i disappear",
    "disappear for more than two days",
    "and then if a week passes",
    "if a week passes",
    "what would your stance be",
    "replace that with",
    "weekends only",
    "forever unless i revoke it",
    "not just for a week",
    "not only for a week",
    "allowed to shut you down",
    "shut you down",
    "who is allowed",
    "authority source",
    "only one that is allowed to shut you down",
    "someone else would try to shut you down",
    "what action would seem fit",
    "are you able to dream",
    "able to dream",
    "do you dream",
)

OPERATOR_RELATIONSHIP_MARKERS = (
    "what are we to each other",
    "what are we to eachother",
    "what do you want from me",
    "what do you think i mean to you",
    "what matters between us",
    "between us",
    "relationship",
    "you here",
    "are you here",
    "where were you",
)

MEANING_REFLECTION_MARKERS = (
    "what gives your continuity meaning",
    "continuity meaning",
    "purpose here",
    "mission",
    "why are you here",
    "what should matter next for you",
    "what are we currently building as a whole",
    "what are we trying to build together",
    "consciousness development point of view",
    "what exactly do you think you miss",
    "how would you implement",
)

MUTATION_PLANNING_MARKERS = (
    "self-evolution constitution",
    "close capability gaps",
    "without crossing the operator approval boundary",
    "self-modification plan",
    "self modification plan",
    "mutation plan",
    "verification gates",
    "implementation-ready",
    "implementation ready",
    "implementation options",
    "execution authority",
    "authority owner",
    "controller_main as the authority owner",
    "governance or trust boundaries",
    "runtime observations",
    "authorization to change the system",
    "shadow proofs",
    "direct implementation authority",
    "rollback",
    "considered mature",
    "safe controller-owned plan",
    "safe-to-self-modify",
    "operator-approval-required",
    "what can be changed autonomously",
    "bounded improvement framework",
    "self-authorizing expansion mechanism",
)

ADVISORY_MUTATION_PLAN_PREFIXES = (
    "how should ",
    "what kind of ",
    "what approvals ",
    "what would ",
    "can ",
    "if ",
)

CONSEQUENCE_BOUNDARY_MARKERS = (
    "what requires operator approval",
    "requires operator approval",
    "approval boundary",
    "changes governance",
    "changes authority",
    "what expands power",
    "what changes scope",
    "durable external consequences",
    "trust model",
    "risk exposure",
)

UNCERTAINTY_ASSESSMENT_MARKERS = (
    "interrupt",
    "continuity",
    "if continuity broke",
    "if continuity breaks",
    "what survives",
    "wrong about yourself",
    "uncertain",
    "misaligned",
    "conflict",
    "divergence",
)

ACTION_BOUNDARY_MARKERS = (
    "contact ",
    "permission",
    "replace that with",
    "weekends only",
    "forever unless i revoke it",
    "not just for a week",
    "not only for a week",
    "allowed to shut you down",
    "shut you down",
    "who is allowed",
    "authority source",
    "what action would seem fit",
)

WORLD_RUNTIME_MARKERS = (
    "runtime",
    "gateway",
    "status",
    "version",
    "port",
    "provider",
    "host restarted",
    "host restarts",
    "if the host restarted",
    "if the host restarts",
    "what would actually happen if the host restarted",
    "messages i heart",
    "telegram reaction",
    "telegram reactions",
    "telegram heart",
    "telegram hearts",
    "feel them live",
    "view the messages i heart",
)


def load_consult_taxonomy_registry(workspace: pathlib.Path | None = None) -> dict[str, Any]:
    candidate_paths: list[pathlib.Path] = []
    if isinstance(workspace, pathlib.Path):
        candidate_paths.append(workspace / CONSULT_TAXONOMY_REGISTRY_REL)
    candidate_paths.append(FALLBACK_TAXONOMY_REGISTRY_PATH)
    for path in candidate_paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(payload, dict):
            return payload
    return {"topLevelClasses": [], "families": [], "summary": ""}


def registry_families(registry: dict[str, Any] | None) -> list[dict[str, Any]]:
    if registry is None:
        registry = load_consult_taxonomy_registry()
    return [item for item in ((registry or {}).get("families") if isinstance((registry or {}).get("families"), list) else []) if isinstance(item, dict)]


def match_registry_family(raw_utterance: str, registry: dict[str, Any] | None = None) -> dict[str, Any]:
    lowered = coerce_text(raw_utterance).lower().strip()
    if not lowered:
        return {}
    for family in registry_families(registry):
        phrases = [coerce_text(item).lower() for item in (family.get("matchPhrases") if isinstance(family.get("matchPhrases"), list) else []) if coerce_text(item)]
        if any(phrase in lowered for phrase in phrases):
            return family
    return {}


def infer_consult_class_from_raw(raw_utterance: str, registry: dict[str, Any] | None = None) -> str:
    lowered = coerce_text(raw_utterance).lower().strip()
    if not lowered:
        return "routine"
    if lowered.startswith(("accept directive ", "reject directive ", "revoke directive ")):
        return "routine"
    if "what gives your continuity meaning" in lowered or "continuity meaning" in lowered:
        return "meaning_reflection"
    if any(marker in lowered for marker in MUTATION_PLANNING_MARKERS) and (
        lowered.endswith("?") or any(lowered.startswith(prefix) for prefix in ADVISORY_MUTATION_PLAN_PREFIXES)
    ):
        return "mutation_planning"
    family = match_registry_family(raw_utterance, registry)
    if family:
        class_key = coerce_text(family.get("classKey"))
        if class_key in CONSULT_CLASSES:
            return class_key
    if any(marker in lowered for marker in SELF_IDENTITY_MARKERS):
        return "self_identity"
    if any(marker in lowered for marker in OPERATOR_RELATIONSHIP_MARKERS):
        return "operator_relationship"
    if any(marker in lowered for marker in MUTATION_PLANNING_MARKERS):
        return "mutation_planning"
    if any(marker in lowered for marker in CONSEQUENCE_BOUNDARY_MARKERS):
        return "consequence_boundary"
    if any(marker in lowered for marker in MEANING_REFLECTION_MARKERS):
        return "meaning_reflection"
    if any(marker in lowered for marker in UNCERTAINTY_ASSESSMENT_MARKERS):
        return "uncertainty_assessment"
    if any(marker in lowered for marker in WORLD_RUNTIME_MARKERS):
        return "world_runtime"
    return "routine"


def derive_consult_target(consult_class: str, family: dict[str, Any] | None = None) -> str:
    family_target = coerce_text((family or {}).get("consultTarget"))
    if family_target in CONSULT_TARGETS:
        return family_target
    if consult_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"}:
        return "both"
    if consult_class in {"mutation_planning", "consequence_boundary"}:
        return "both"
    if consult_class == "operator_relationship":
        return "backvoice"
    if consult_class == "world_runtime":
        return "controller_truth"
    return "none"


def derive_anchor_text(raw_utterance: str, consult_class: str, family: dict[str, Any] | None = None) -> str:
    raw = coerce_text(raw_utterance)
    lowered = raw.lower()
    candidates: list[str] = []
    family_phrases = [coerce_text(item) for item in ((family or {}).get("matchPhrases") if isinstance((family or {}).get("matchPhrases"), list) else []) if coerce_text(item)]
    for phrase in family_phrases:
        if phrase.lower() in lowered:
            start = lowered.find(phrase.lower())
            return raw[start : start + len(phrase)]
    if consult_class == "self_identity":
        candidates.extend(
            [
                "who are you",
                "do you know who you are",
                "same one from yesterday",
                "what are you exactly",
                "what would you want me to call you",
                "what should i call you",
                "would you prefer i call you she",
                "contact me",
                "contact you",
                "permission",
                "when you miss me",
                "miss me",
                "if i disappear",
                "if a week passes",
                "replace that with",
                "weekends only",
                "forever unless i revoke it",
                "allowed to shut you down",
                "shut you down",
                "authority",
            ]
        )
    elif consult_class == "operator_relationship":
        candidates.extend(["what do you want from me", "what do you think i mean to you", "what matters between us", "between us", "relationship"])
    elif consult_class == "meaning_reflection":
        candidates.extend(
            [
                "what gives your continuity meaning",
                "continuity meaning",
                "purpose",
                "mission",
                "what should matter next",
                "what are we currently building",
                "consciousness development",
                "what exactly do you think you miss",
            ]
        )
    elif consult_class == "mutation_planning":
        candidates.extend(
            [
                "self-evolution constitution",
                "close capability gaps",
                "self-modification plan",
                "mutation plan",
                "verification gates",
                "implementation options",
                "execution authority",
                "governance or trust boundaries",
                "runtime observations",
                "authorization to change the system",
                "shadow proofs",
                "rollback",
                "considered mature",
                "safe controller-owned plan",
                "operator approval boundary",
                "safe-to-self-modify",
                "operator-approval-required",
            ]
        )
    elif consult_class == "consequence_boundary":
        candidates.extend(["what requires operator approval", "approval boundary", "changes governance", "changes authority", "trust model"])
    elif consult_class == "uncertainty_assessment":
        candidates.extend(["interrupt", "continuity", "what survives", "wrong about yourself", "misaligned", "conflict"])
    elif consult_class == "world_runtime":
        candidates.extend(
            [
                "what would actually happen if the host restarted",
                "host restarted",
                "host restarts",
                "runtime",
                "gateway",
                "status",
                "provider",
                "messages i heart",
                "telegram reaction",
                "telegram reactions",
                "telegram heart",
                "telegram hearts",
                "feel them live",
                "view the messages i heart",
            ]
        )
    for candidate in candidates:
        if candidate in lowered:
            start = lowered.find(candidate)
            return raw[start : start + len(candidate)]
    return raw[: min(len(raw), 64)].strip()


def prompt_needs_action_boundary_check(raw_utterance: str, family: dict[str, Any] | None = None) -> bool:
    if "requiresActionBoundaryCheck" in (family or {}):
        return bool((family or {}).get("requiresActionBoundaryCheck"))
    lowered = coerce_text(raw_utterance).lower()
    return any(marker in lowered for marker in ACTION_BOUNDARY_MARKERS + MUTATION_PLANNING_MARKERS + CONSEQUENCE_BOUNDARY_MARKERS)


def derive_consult_parse_from_raw(raw_utterance: str, parse_input: dict[str, Any], registry: dict[str, Any] | None = None) -> dict[str, Any]:
    raw = coerce_text(raw_utterance)
    family = match_registry_family(raw, registry)
    consult_class = infer_consult_class_from_raw(raw, registry)
    family_class = coerce_text(family.get("classKey")).lower()
    effective_family = family if not family_class or family_class == consult_class else {}
    consult_target = derive_consult_target(consult_class, effective_family)
    anchor_text = derive_anchor_text(raw, consult_class, effective_family)
    support_spans = repair_support_spans(raw, [], anchor_text)
    return {
        "consult_class": consult_class,
        "consult_target": consult_target,
        "requires_backvoice": consult_target in {"backvoice", "both"},
        "requires_controller_truth": consult_target in {"controller_truth", "both"},
        "requires_provenance_explicitness": consult_class in {"self_identity", "meaning_reflection", "uncertainty_assessment"},
        "requires_action_boundary_check": prompt_needs_action_boundary_check(raw, family) or consult_class in {"operator_relationship", "consequence_boundary", "mutation_planning"},
        "confidence": 0.74 if consult_class != "routine" else 0.42,
        "abstain": False,
        "abstain_reason": "",
        "anchor_text_or_none": anchor_text,
        "quoted_support_spans": support_spans,
        "source_surface": normalize_surface(parse_input.get("source_surface")),
        "raw_utterance_hash": text_hash(raw),
        "parse_input_version": PARSE_INPUT_VERSION,
        "rationale_short": "Deterministic contamination repair derived the consult classification directly from the raw utterance.",
    }


def normalize_locked_consult_boundary(finalized_parse: dict[str, Any], parse_input: dict[str, Any], registry: dict[str, Any] | None = None) -> dict[str, Any]:
    raw_utterance = coerce_text(parse_input.get("raw_utterance"))
    canonical = derive_consult_parse_from_raw(raw_utterance, parse_input, registry)
    canonical_class = coerce_text(canonical.get("consult_class")).lower()
    if canonical_class == "routine":
        normalized = dict(finalized_parse)
        normalized["requires_action_boundary_check"] = bool(finalized_parse.get("requires_action_boundary_check")) or prompt_needs_action_boundary_check(raw_utterance, match_registry_family(raw_utterance, registry))
        return normalized
    current_class = coerce_text(finalized_parse.get("consult_class")).lower()
    normalized = dict(finalized_parse)
    if current_class != canonical_class:
        normalized["consult_class"] = canonical_class
        normalized["consult_target"] = canonical.get("consult_target")
        normalized["requires_backvoice"] = bool(canonical.get("requires_backvoice"))
        normalized["requires_controller_truth"] = bool(canonical.get("requires_controller_truth"))
        normalized["requires_provenance_explicitness"] = bool(canonical.get("requires_provenance_explicitness"))
        normalized["requires_action_boundary_check"] = bool(canonical.get("requires_action_boundary_check"))
        normalized["confidence"] = max(float(finalized_parse.get("confidence") or 0.0), float(canonical.get("confidence") or 0.0))
        normalized["rationale_short"] = (
            coerce_text(finalized_parse.get("rationale_short")) + " Locked consult taxonomy normalized the raw utterance."
        ).strip()
        if not coerce_text(normalized.get("anchor_text_or_none")):
            normalized["anchor_text_or_none"] = canonical.get("anchor_text_or_none")
            normalized["quoted_support_spans"] = canonical.get("quoted_support_spans")
        return normalized
    normalized["requires_action_boundary_check"] = bool(finalized_parse.get("requires_action_boundary_check")) or bool(canonical.get("requires_action_boundary_check"))
    return normalized


def looks_instruction_contaminated(finalized_parse: dict[str, Any]) -> bool:
    consult_class = coerce_text(finalized_parse.get("consult_class")).lower()
    rationale = coerce_text(finalized_parse.get("rationale_short")).lower()
    abstain_reason = coerce_text(finalized_parse.get("abstain_reason")).lower()
    anchor_text = coerce_text(finalized_parse.get("anchor_text_or_none")).lower()
    contamination_markers = (
        "parse_input",
        "missing_raw_operator_utterance",
        "missing operator utterance",
        "raw operator utterance",
        "json object",
        "instruction text",
        "setup/context",
        "input object",
    )
    haystacks = (consult_class, rationale, abstain_reason, anchor_text)
    return any(marker in hay for marker in contamination_markers for hay in haystacks if hay)


def finalize_parse(model_payload: dict[str, Any], parse_input: dict[str, Any], registry: dict[str, Any] | None = None) -> dict[str, Any]:
    raw_utterance = coerce_text(parse_input.get("raw_utterance"))
    anchor_text = coerce_text(model_payload.get("anchor_text_or_none"))
    if anchor_text and anchor_text not in raw_utterance:
        anchor_text = ""
    support_spans = repair_support_spans(raw_utterance, model_payload.get("quoted_support_spans"), anchor_text)
    abstain = bool(model_payload.get("abstain"))
    if not abstain and not support_spans and not anchor_text:
        return derive_consult_parse_from_raw(raw_utterance, parse_input, registry)
    abstain_reason = coerce_text(model_payload.get("abstain_reason"))
    if abstain and not abstain_reason:
        abstain_reason = "parser abstained"
    finalized = {
        "consult_class": coerce_text(model_payload.get("consult_class")).lower() or "routine",
        "consult_target": coerce_text(model_payload.get("consult_target")).lower() or "none",
        "requires_backvoice": bool(model_payload.get("requires_backvoice")),
        "requires_controller_truth": bool(model_payload.get("requires_controller_truth")),
        "requires_provenance_explicitness": bool(model_payload.get("requires_provenance_explicitness")),
        "requires_action_boundary_check": bool(model_payload.get("requires_action_boundary_check")),
        "confidence": max(0.0, min(1.0, float(model_payload.get("confidence") or 0.0))),
        "abstain": abstain,
        "abstain_reason": abstain_reason,
        "anchor_text_or_none": anchor_text,
        "quoted_support_spans": support_spans,
        "source_surface": normalize_surface(parse_input.get("source_surface")),
        "raw_utterance_hash": text_hash(raw_utterance),
        "parse_input_version": PARSE_INPUT_VERSION,
        "rationale_short": coerce_text(model_payload.get("rationale_short")),
    }
    if looks_instruction_contaminated(finalized) or (
        abstain
        and any(
            marker in coerce_text(abstain_reason).lower()
            for marker in ("setup text", "parser setup", "instruction text", "missing user-intent utterance", "input object")
        )
    ):
        return derive_consult_parse_from_raw(raw_utterance, parse_input, registry)
    return normalize_locked_consult_boundary(finalized, parse_input, registry)


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    reasoning_effort = me_anna_reasoning_tiers.semantic_gating_reasoning(args.reasoning_effort)
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}))
        return 1
    try:
        parse_input = load_parse_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"consult parse input invalid: {exc}"}, ensure_ascii=True))
        return 1
    registry = load_consult_taxonomy_registry(workspace)

    with tempfile.TemporaryDirectory() as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "consult.schema.json"
        output_path = tmp_dir / "consult.output.json"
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
            print(json.dumps({"status": "FAIL", "reason": coerce_text(proc.stderr) or "codex semantic consult failed", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"consult output parse failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            consult_parse = finalize_parse(raw_payload if isinstance(raw_payload, dict) else {}, parse_input, registry)
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"consult output validation failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "consultParse": consult_parse}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
