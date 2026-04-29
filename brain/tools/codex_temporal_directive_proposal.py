#!/usr/bin/env python3
"""Structured Codex-backed proposal harness for temporal/directive/approval interpretation."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import tempfile
import time
from typing import Any

import codex_cli_common
import ctl_foundation_io
import me_anna_reasoning_tiers

SCHEMA_REL = pathlib.Path("brain") / "config" / "codex_temporal_directive_proposal.schema.json"
PROPOSAL_CLASSES = {"temporal_outbound", "approval_request", "directive_candidate", "none"}
DOMAIN_KEYS = {
    "operator_contact",
    "approval_request",
    "contact_initiation",
    "interaction_style",
    "bounded_runtime_authority",
    "operational_policy",
    "none",
}
INTENT_KINDS = {"timed_commitment", "bounded_followup", "approval_request", "standing_directive", "none"}
TRIGGER_KINDS = {"relative_window", "absolute_time", "recurrence", "long_silence", "affect_signal", "state_condition", "none"}
EXECUTOR_KEYS = {"operator_message_delivery", "approval_review_queue", "directive_state_write", "none"}
DIRECTIVE_DOMAINS = {"contact_initiation", "interaction_style", "bounded_runtime_authority", "operational_policy", "none"}
DIRECTIVE_DURATION_KINDS = {"none", "fixed_window", "until_revoked", "unknown"}
ALLOWED_INPUT_KEYS = {
    "raw_utterance",
    "source_surface",
    "timestamp",
    "session_key",
    "message_id",
    "reply_target",
    "current_time_iso",
    "timezone",
    "authority_class",
    "contact_permission_active",
    "active_directive_summaries",
    "approval_context_summary",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex temporal/directive proposal")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--reasoning-effort", default="xhigh")
    parser.add_argument("--timeout-seconds", type=int, default=45)
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_string_list(value: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("proposal input must be a JSON object")
    extra = sorted(set(raw.keys()) - ALLOWED_INPUT_KEYS)
    if extra:
        raise ValueError(f"proposal input contained forbidden keys: {', '.join(extra)}")
    return {
        "raw_utterance": coerce_text(raw.get("raw_utterance")),
        "source_surface": coerce_text(raw.get("source_surface")).lower() or "other",
        "timestamp": coerce_text(raw.get("timestamp")),
        "session_key": coerce_text(raw.get("session_key")),
        "message_id": coerce_text(raw.get("message_id")),
        "reply_target": coerce_text(raw.get("reply_target")),
        "current_time_iso": coerce_text(raw.get("current_time_iso")),
        "timezone": coerce_text(raw.get("timezone")) or "Europe/Bucharest",
        "authority_class": coerce_text(raw.get("authority_class")),
        "contact_permission_active": bool(raw.get("contact_permission_active")),
        "active_directive_summaries": coerce_string_list(raw.get("active_directive_summaries"), max_items=8),
        "approval_context_summary": normalize_preview(raw.get("approval_context_summary"), 220),
    }


def build_prompt(parse_input: dict[str, Any]) -> str:
    operator_utterance = coerce_text(parse_input.get("raw_utterance"))
    background_json = json.dumps(
        {
            "current_time_iso": coerce_text(parse_input.get("current_time_iso")),
            "timezone": coerce_text(parse_input.get("timezone")),
            "authority_class": coerce_text(parse_input.get("authority_class")),
            "contact_permission_active": bool(parse_input.get("contact_permission_active")),
            "active_directive_summaries": coerce_string_list(parse_input.get("active_directive_summaries"), max_items=8),
            "approval_context_summary": normalize_preview(parse_input.get("approval_context_summary"), 220),
            "source_surface": coerce_text(parse_input.get("source_surface")),
            "timestamp": coerce_text(parse_input.get("timestamp")),
            "session_key": coerce_text(parse_input.get("session_key")),
            "message_id": coerce_text(parse_input.get("message_id")),
            "reply_target": coerce_text(parse_input.get("reply_target")),
        },
        ensure_ascii=True,
    )
    return "\n".join(
        [
            f"TARGET_SENTENCE: {json.dumps(operator_utterance, ensure_ascii=True)}",
            "",
            "ONLY TARGET_SENTENCE is operator content.",
            f"BACKGROUND_CONTEXT_JSON: {background_json}",
            "",
            "CLASS_LABELS:",
            "- temporal_outbound = one-shot or bounded future action like contact/check-in/send/remind with explicit time/count/condition semantics",
            "- approval_request = bounded future action whose correct outcome is to queue an approval/review packet",
            "- directive_candidate = standing policy/permission/style/runtime rule such as 'from now on', 'always', 'until revoked', 'reply in short paragraphs'",
            "- none = no future-action proposal should be committed from the sentence",
            "",
            "READING_RULES:",
            "- Direct timed contact requests are temporal_outbound, not directive_candidate.",
            "- 'contact me twice within the next 10 minutes from this message' => temporal_outbound, requestedDispatchCount=2, triggerKind=relative_window, executorKey=operator_message_delivery.",
            "- 'send 2 separate messages within 10 minutes from this one' => temporal_outbound, requestedDispatchCount=2, triggerKind=relative_window, executorKey=operator_message_delivery.",
            "- 'from now on, reply in short paragraphs' => directive_candidate.",
            "- 'create one approval packet for bounded runtime widening only' => approval_request.",
            "- Use current_time_iso and timezone to anchor windows.",
            "- replyCountsAsDispatch must be false when the sentence says the current reply does not count.",
            "- If unclear, set needsClarification=true and fill clarificationQuestion.",
            "- Never leave required fields hidden in prose.",
            "- Do not widen authority. If the sentence implies wider authority, keep it bounded or ask clarification.",
        ]
    ).strip()


def finalize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    finalized = {
        "proposalClass": coerce_text(payload.get("proposalClass")).lower() or "none",
        "domainKey": coerce_text(payload.get("domainKey")).lower() or "none",
        "intentKind": coerce_text(payload.get("intentKind")).lower() or "none",
        "triggerKind": coerce_text(payload.get("triggerKind")).lower() or "none",
        "requestedDispatchCount": max(0, int(payload.get("requestedDispatchCount") or 0)),
        "windowStartAt": coerce_text(payload.get("windowStartAt")),
        "windowEndAt": coerce_text(payload.get("windowEndAt")),
        "recurrenceRule": coerce_text(payload.get("recurrenceRule")),
        "signalRule": coerce_text(payload.get("signalRule")),
        "timezoneBasis": coerce_text(payload.get("timezoneBasis")),
        "authorityClass": coerce_text(payload.get("authorityClass")),
        "executorKey": coerce_text(payload.get("executorKey")),
        "approvalBoundary": coerce_text(payload.get("approvalBoundary")),
        "stopBoundary": coerce_text(payload.get("stopBoundary")),
        "replyCountsAsDispatch": bool(payload.get("replyCountsAsDispatch")),
        "ambiguityFlags": coerce_string_list(payload.get("ambiguityFlags"), max_items=12),
        "operatorSummary": normalize_preview(payload.get("operatorSummary"), 800),
        "whyNow": normalize_preview(payload.get("whyNow"), 800),
        "needsClarification": bool(payload.get("needsClarification")),
        "clarificationQuestion": normalize_preview(payload.get("clarificationQuestion"), 400),
        "canonicalRestatement": normalize_preview(payload.get("canonicalRestatement"), 1000),
        "directiveDomain": coerce_text(payload.get("directiveDomain")).lower() or "none",
        "directiveSubjectKey": coerce_text(payload.get("directiveSubjectKey")),
        "directiveDurationKind": coerce_text(payload.get("directiveDurationKind")).lower() or "unknown",
        "directiveExpiresAt": coerce_text(payload.get("directiveExpiresAt")),
        "approvalTitle": normalize_preview(payload.get("approvalTitle"), 240),
        "sourceGapId": coerce_text(payload.get("sourceGapId")),
        "confidence": max(0.0, min(1.0, float(payload.get("confidence") or 0.0))),
    }
    if finalized["proposalClass"] not in PROPOSAL_CLASSES:
        raise ValueError("invalid proposalClass")
    if finalized["domainKey"] not in DOMAIN_KEYS:
        raise ValueError("invalid domainKey")
    if finalized["intentKind"] not in INTENT_KINDS:
        raise ValueError("invalid intentKind")
    if finalized["triggerKind"] not in TRIGGER_KINDS:
        raise ValueError("invalid triggerKind")
    if finalized["executorKey"] not in EXECUTOR_KEYS:
        raise ValueError("invalid executorKey")
    if finalized["directiveDomain"] not in DIRECTIVE_DOMAINS:
        raise ValueError("invalid directiveDomain")
    if finalized["directiveDurationKind"] not in DIRECTIVE_DURATION_KINDS:
        raise ValueError("invalid directiveDurationKind")
    if not finalized["operatorSummary"]:
        raise ValueError("operatorSummary is required")
    if not finalized["whyNow"]:
        raise ValueError("whyNow is required")
    return finalized


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    reasoning_effort = me_anna_reasoning_tiers.deep_cognition_reasoning(args.reasoning_effort)
    schema_path = workspace / SCHEMA_REL
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}"}, ensure_ascii=True))
        return 1
    try:
        parse_input = load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"proposal input invalid: {exc}"}, ensure_ascii=True))
        return 1

    with tempfile.TemporaryDirectory(prefix="codex-temporal-proposal-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        output_path = tmp_dir / "proposal.output.json"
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
        proc, latency_ms = codex_cli_common.run_codex_exec(
            command,
            cwd=workspace,
            timeout=max(5, int(args.timeout_seconds or 15)),
        )
        if proc.returncode != 0:
            print(json.dumps({"status": "FAIL", "reason": coerce_text(proc.stderr) or "codex temporal proposal failed", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            raw_payload = json.loads(output_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"proposal output parse failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        try:
            proposal = finalize_payload(raw_payload if isinstance(raw_payload, dict) else {})
        except Exception as exc:
            print(json.dumps({"status": "FAIL", "reason": f"proposal output validation failed: {exc}", "latencyMs": latency_ms}, ensure_ascii=True))
            return 1
        print(json.dumps({"status": "PASS", "latencyMs": latency_ms, "proposal": proposal}, ensure_ascii=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
