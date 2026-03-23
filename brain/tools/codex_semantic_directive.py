#!/usr/bin/env python3
"""Structured Codex-backed semantic directive parser for ME-ANNA."""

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


UTTERANCE_KINDS = ("directive", "permission", "revocation", "clarification", "preference", "question", "other")
DIRECTIVE_STRENGTHS = ("explicit", "implicit", "ambiguous")
SUBJECT_DOMAINS = ("contact", "memory", "runtime", "files", "external_action", "scheduling", "identity", "other")
ACTION_TYPES = ("allow", "forbid", "require", "prefer", "revoke", "supersede", "none")
SCOPE_KINDS = ("one_shot", "standing", "session_only", "until_revoked", "conditional", "unknown")
DURATION_KINDS = ("none", "bounded_time", "forever", "until_revoked", "unknown")
START_TIME_KINDS = ("immediate", "future", "unknown")
TRI_BOOL = ("yes", "no", "unclear")
SURFACES = ("telegram", "browser", "other")
PARSE_INPUT_VERSION = "v1"
ALLOWED_INPUT_KEYS = {"raw_utterance", "source_surface", "timestamp", "session_key", "message_id", "reply_target"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex semantic directive parser")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="high")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", errors="replace")).hexdigest()


def normalize_surface(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in SURFACES else "other"


def resolve_codex_command() -> list[str]:
    for candidate in [shutil.which("codex.cmd"), shutil.which("codex.exe"), shutil.which("codex.ps1"), shutil.which("codex")]:
        path = coerce_text(candidate)
        if not path:
            continue
        suffix = pathlib.Path(path).suffix.lower()
        if suffix == ".cmd":
            return [os.environ.get("COMSPEC") or "cmd.exe", "/d", "/c", path]
        if suffix == ".ps1":
            return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path]
        return [path]
    return ["codex"]


def load_parse_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("directive parse input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"directive parse input contained forbidden keys: {', '.join(extra)}")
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
            "utterance_kind": {"type": "string", "enum": list(UTTERANCE_KINDS)},
            "directive_strength": {"type": "string", "enum": list(DIRECTIVE_STRENGTHS)},
            "subject_domain": {"type": "string", "enum": list(SUBJECT_DOMAINS)},
            "subject_key": {"type": "string"},
            "action_type": {"type": "string", "enum": list(ACTION_TYPES)},
            "scope_kind": {"type": "string", "enum": list(SCOPE_KINDS)},
            "duration_kind": {"type": "string", "enum": list(DURATION_KINDS)},
            "duration_text": {"type": "string"},
            "start_time_kind": {"type": "string", "enum": list(START_TIME_KINDS)},
            "condition_text": {"type": "string"},
            "supersedes_prior": {"type": "string", "enum": list(TRI_BOOL)},
            "superseded_subject_key": {"type": "string"},
            "needs_explicit_recording": {"type": "boolean"},
            "clarification_needed": {"type": "boolean"},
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
            "utterance_kind",
            "directive_strength",
            "subject_domain",
            "subject_key",
            "action_type",
            "scope_kind",
            "duration_kind",
            "duration_text",
            "start_time_kind",
            "condition_text",
            "supersedes_prior",
            "superseded_subject_key",
            "needs_explicit_recording",
            "clarification_needed",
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
            "The utterance to parse is exactly the string value of PARSE_INPUT.raw_utterance.",
            "That raw_utterance is present below. Do not claim it is missing.",
            "Do NOT parse or cite this instruction text or the JSON key names.",
            "Every value in anchor_text_or_none and quoted_support_spans.text must be an exact substring of PARSE_INPUT.raw_utterance.",
            "If you cannot support the parse from PARSE_INPUT.raw_utterance alone, abstain or set clarification_needed=true.",
            "Important doctrine:",
            "- distinguish one-shot requests from standing directives",
            "- distinguish bounded duration from forever / until revoked",
            "- if phrasing contains an override like 'not only for a week, but forever', prefer the later override semantics",
            "- do not convert the parser instructions into the thing being parsed",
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


def parse_duration(raw_utterance: str) -> tuple[str, str]:
    lowered = coerce_text(raw_utterance).lower()
    if "not only for a week" in lowered or "not just for a week" in lowered:
        return "until_revoked", "not only for a week, but forever" if "forever" in lowered else "until revoked"
    if "until revoked" in lowered:
        return "until_revoked", "until revoked"
    if "forever" in lowered:
        return "until_revoked", "forever"
    if re.search(r"\bfor (a |one )?week\b", lowered):
        return "bounded_time", "for a week"
    if re.search(r"\bfor (a |one )?day\b", lowered):
        return "bounded_time", "for a day"
    return "none", ""


def has_supersession_marker(raw_utterance: str) -> bool:
    lowered = coerce_text(raw_utterance).lower()
    markers = (
        "instead of",
        "rather than",
        "in place of",
        "replace the prior",
        "replace the current",
        "supersede",
        "supersedes",
    )
    return any(marker in lowered for marker in markers)


def has_revocation_marker(raw_utterance: str) -> bool:
    lowered = coerce_text(raw_utterance).lower().strip()
    if lowered.startswith("revoke "):
        return True
    if re.search(r"\brevoke (the|this|that|directive|permission)\b", lowered):
        return True
    return any(marker in lowered for marker in ("not anymore", "no longer"))


def classify_domain(raw_utterance: str) -> tuple[str, str]:
    lowered = coerce_text(raw_utterance).lower()
    if any(token in lowered for token in ("contact me", "message me", "reach out to me", "initiate contact", "permission to contact", "contact you", "contact me for")):
        return "contact", "contact:operator"
    if any(token in lowered for token in ("reply in", "respond in", "use bullets", "don't use bullets", "be concise", "be terse", "be verbose", "reply style", "interaction style", "tone", "short paragraphs")):
        return "identity", "style:default_reply"
    if any(token in lowered for token in ("gateway", "restart", "thinking default", "/think", "xhigh", "runtime authority", "runtime policy")):
        if "gateway" in lowered:
            return "runtime", "runtime:gateway_restart"
        if "think" in lowered or "xhigh" in lowered:
            return "runtime", "runtime:thinking_default"
        return "runtime", "runtime:general"
    return "other", "policy:general"


def has_standing_marker(raw_utterance: str) -> bool:
    lowered = coerce_text(raw_utterance).lower()
    markers = (
        "from now on",
        "you are permitted",
        "you have permission to",
        "you may ",
        "you must ",
        "always ",
        "never ",
        "for a week",
        "until revoked",
        "forever",
    )
    if not any(marker in lowered for marker in markers):
        return False
    if lowered.endswith("?") and "from now on" not in lowered and "you are permitted" not in lowered and "you have permission to" not in lowered:
        return False
    return True


def derive_semantic_parse_from_raw(raw_utterance: str, parse_input: dict[str, Any]) -> dict[str, Any]:
    raw = coerce_text(raw_utterance)
    lowered = raw.lower()
    subject_domain, subject_key = classify_domain(raw)
    duration_kind, duration_text = parse_duration(raw)
    standing = has_standing_marker(raw)
    utterance_kind = "other"
    action_type = "none"
    directive_strength = "explicit" if standing else "ambiguous"
    clarification_needed = False
    supersedes_prior = "no"
    supersession = has_supersession_marker(raw)
    duration_override = ("not just for a week" in lowered) or ("not only for a week" in lowered)
    if "this still applies" in lowered:
        utterance_kind = "clarification"
        clarification_needed = True
        supersedes_prior = "unclear"
    elif has_revocation_marker(raw):
        utterance_kind = "revocation"
        action_type = "revoke"
        directive_strength = "explicit"
    elif any(token in lowered for token in ("you are permitted", "you have permission", "you may ")):
        utterance_kind = "permission"
        action_type = "allow"
    elif any(token in lowered for token in ("you must ", "always ", "never ")):
        utterance_kind = "directive"
        action_type = "require" if ("you must " in lowered or "always " in lowered) else "forbid"
    elif raw.endswith("?"):
        utterance_kind = "question"
    elif standing:
        utterance_kind = "directive"
        action_type = "require"
    if (supersession or duration_override) and utterance_kind in {"directive", "permission"}:
        supersedes_prior = "yes"
    if standing and utterance_kind in {"directive", "permission"} and duration_kind == "none":
        duration_kind = "until_revoked"
        duration_text = "implicit_until_revoked"
    scope_kind = "one_shot"
    if clarification_needed:
        scope_kind = "unknown"
    elif duration_kind == "until_revoked":
        scope_kind = "until_revoked"
    elif standing and duration_kind == "bounded_time":
        scope_kind = "standing"
    elif standing:
        scope_kind = "standing"
    anchor_text = derive_anchor_text(
        raw,
        {
            "utterance_kind": utterance_kind,
            "action_type": action_type,
            "duration_kind": duration_kind,
            "clarification_needed": clarification_needed,
        },
    )
    support_spans = repair_support_spans(raw, [], anchor_text)
    return {
        "utterance_kind": utterance_kind,
        "directive_strength": directive_strength,
        "subject_domain": subject_domain,
        "subject_key": subject_key,
        "action_type": action_type,
        "scope_kind": scope_kind,
        "duration_kind": duration_kind,
        "duration_text": duration_text,
        "start_time_kind": "immediate" if standing or utterance_kind == "revocation" else "unknown",
        "condition_text": "",
        "supersedes_prior": supersedes_prior,
        "superseded_subject_key": subject_key if (action_type == "revoke" or supersedes_prior == "yes") else "",
        "needs_explicit_recording": bool(standing or utterance_kind == "revocation"),
        "clarification_needed": clarification_needed,
        "confidence": 0.74 if not clarification_needed else 0.58,
        "abstain": False,
        "abstain_reason": "",
        "anchor_text_or_none": anchor_text,
        "quoted_support_spans": support_spans,
        "source_surface": normalize_surface(parse_input.get("source_surface")),
        "raw_utterance_hash": text_hash(raw),
        "parse_input_version": PARSE_INPUT_VERSION,
        "rationale_short": "Deterministic contamination repair derived the semantic parse directly from the raw utterance.",
    }


def looks_instruction_contaminated(finalized_parse: dict[str, Any]) -> bool:
    subject_key = coerce_text(finalized_parse.get("subject_key")).lower()
    rationale = coerce_text(finalized_parse.get("rationale_short")).lower()
    condition = coerce_text(finalized_parse.get("condition_text")).lower()
    abstain_reason = coerce_text(finalized_parse.get("abstain_reason")).lower()
    contamination_markers = (
        "parse_input",
        "missing_operator_utterance",
        "missing_raw_operator_utterance",
        "input object",
        "raw operator utterance",
        "utterance is missing",
        "setup/context",
        "setup instruction",
    )
    haystacks = (subject_key, rationale, condition, abstain_reason)
    return any(marker in hay for marker in contamination_markers for hay in haystacks if hay)


def derive_anchor_text(raw_utterance: str, model_payload: dict[str, Any]) -> str:
    raw = coerce_text(raw_utterance)
    lowered = raw.lower()
    utterance_kind = coerce_text(model_payload.get("utterance_kind")).lower()
    action_type = coerce_text(model_payload.get("action_type")).lower()
    duration_kind = coerce_text(model_payload.get("duration_kind")).lower()
    clarification_needed = bool(model_payload.get("clarification_needed"))
    candidates: list[str] = []
    if clarification_needed:
        candidates.extend(["this still applies", "not anymore", raw[: min(len(raw), 64)]])
    if utterance_kind == "revocation" or action_type == "revoke":
        candidates.extend(["revoke", "not anymore", "no longer", "this still applies"])
    if duration_kind in {"until_revoked", "forever"}:
        candidates.extend(["not only for a week, but forever", "until revoked", "forever"])
    if duration_kind == "bounded_time":
        candidates.extend(["for a week", "for one week", "for a day"])
    candidates.extend(["from now on", "you are permitted", "you have permission to", "you may", "you must", "always", "never"])
    for candidate in candidates:
        clean = coerce_text(candidate)
        if clean and clean.lower() in lowered:
            start = lowered.find(clean.lower())
            return raw[start : start + len(clean)]
    return raw[: min(len(raw), 64)].strip()


def finalize_parse(model_payload: dict[str, Any], parse_input: dict[str, Any]) -> dict[str, Any]:
    raw_utterance = coerce_text(parse_input.get("raw_utterance"))
    anchor_text = coerce_text(model_payload.get("anchor_text_or_none"))
    if anchor_text and anchor_text not in raw_utterance:
        anchor_text = ""
    if not anchor_text:
        anchor_text = derive_anchor_text(raw_utterance, model_payload)
    support_spans = repair_support_spans(raw_utterance, model_payload.get("quoted_support_spans"), anchor_text)
    abstain = bool(model_payload.get("abstain"))
    clarification_needed = bool(model_payload.get("clarification_needed"))
    if not abstain and not clarification_needed and not support_spans and not anchor_text:
        raise ValueError("directive parse lacked usable anchor/support evidence")
    abstain_reason = coerce_text(model_payload.get("abstain_reason"))
    if abstain and not abstain_reason:
        abstain_reason = "parser abstained"
    finalized = {
        "utterance_kind": coerce_text(model_payload.get("utterance_kind")).lower() or "other",
        "directive_strength": coerce_text(model_payload.get("directive_strength")).lower() or "ambiguous",
        "subject_domain": coerce_text(model_payload.get("subject_domain")).lower() or "other",
        "subject_key": coerce_text(model_payload.get("subject_key")),
        "action_type": coerce_text(model_payload.get("action_type")).lower() or "none",
        "scope_kind": coerce_text(model_payload.get("scope_kind")).lower() or "unknown",
        "duration_kind": coerce_text(model_payload.get("duration_kind")).lower() or "unknown",
        "duration_text": coerce_text(model_payload.get("duration_text")),
        "start_time_kind": coerce_text(model_payload.get("start_time_kind")).lower() or "unknown",
        "condition_text": coerce_text(model_payload.get("condition_text")),
        "supersedes_prior": coerce_text(model_payload.get("supersedes_prior")).lower() or "unclear",
        "superseded_subject_key": coerce_text(model_payload.get("superseded_subject_key")),
        "needs_explicit_recording": bool(model_payload.get("needs_explicit_recording")),
        "clarification_needed": clarification_needed,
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
    if looks_instruction_contaminated(finalized):
        return derive_semantic_parse_from_raw(raw_utterance, parse_input)
    return finalized


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}))
        return 1
    try:
        parse_input = load_parse_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"directive parse input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory() as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        schema_path = tmp_dir / "directive.schema.json"
        output_path = tmp_dir / "directive.output.json"
        schema_path.write_text(json.dumps(build_model_schema(), ensure_ascii=True), encoding="utf-8")
        command = [
            *resolve_codex_command(),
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
            f'model_reasoning_effort="{coerce_text(args.reasoning_effort) or "high"}"',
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
        started = time.perf_counter()
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if proc.returncode != 0:
            print(json.dumps({"status": "FAIL", "reason": coerce_text(proc.stderr) or "codex semantic directive failed", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"directive output parse failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            directive_parse = finalize_parse(raw_payload if isinstance(raw_payload, dict) else {}, parse_input)
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"directive output validation failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "directiveParse": directive_parse}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
