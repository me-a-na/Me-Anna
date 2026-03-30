#!/usr/bin/env python3
"""Finalize distinct DREAMER output into headvoice mailbox artifacts."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import me_anna_headvoice_queries


MODE_PLAN = "PLAN"
MODE_EXECUTE = "EXECUTE"
SURFACE_MAIN = "main"
SURFACE_INTERNAL_VOICE = "internal_voice"
THREAD_INTERNAL_VOICE = "internal_voice"
GUARD_ENFORCEMENT_AUDIT = "audit"

EXECUTE_INTENT_HINTS = (
    "execute",
    "run this",
    "apply now",
    "do it now",
    "ship it",
    "deploy",
    "restart",
    "delete",
    "remove",
    "kill process",
    "write files",
    "commit this",
)


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def normalize_mode(value: Any, *, default: str = MODE_PLAN) -> str:
    raw = str(value or "").strip().upper()
    if raw == MODE_EXECUTE:
        return MODE_EXECUTE
    if raw == MODE_PLAN:
        return MODE_PLAN
    return normalize_mode(default, default=MODE_PLAN) if default != MODE_PLAN else MODE_PLAN


def normalize_slug(value: Any, fallback: str) -> str:
    text = str(value or "").strip().lower()
    if not text:
        return fallback
    allowed = [ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in text]
    cleaned = "".join(allowed).strip("_")
    return cleaned or fallback


def text_has_execute_intent(text: Any) -> bool:
    normalized = " ".join(str(text or "").lower().split())
    if not normalized:
        return False
    if f" {MODE_EXECUTE.lower()} " in f" {normalized} ":
        return True
    return any(hint in normalized for hint in EXECUTE_INTENT_HINTS)


def build_execution_authority(
    *,
    internal_surface: str,
    thread_id: str,
    execute_request_detected: bool,
) -> dict[str, Any]:
    return {
        "kind": "headvoice_execution_authority_v1",
        "surface": internal_surface,
        "thread_id": thread_id,
        "interaction_mode": MODE_PLAN,
        "execute_allowed": False,
        "allowed_execute_surfaces": [SURFACE_MAIN],
        "enforcement": GUARD_ENFORCEMENT_AUDIT,
        "execute_request_detected": bool(execute_request_detected),
    }


def clamp_confidence(value: Any, default: float = 0.72) -> float:
    raw = safe_float(value, default)
    return max(0.0, min(1.0, raw))


def load_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.exists():
        return dict(default or {})
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return dict(default or {})
    return dict(data) if isinstance(data, dict) else dict(default or {})


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def ensure_file(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")


def dedupe_strings(values: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw in values:
        item = str(raw or "").strip()
        if not item or item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def normalize_bridge_meta(raw: dict[str, Any] | None = None) -> dict[str, Any]:
    meta = dict(raw or {})
    processed = [str(item).strip() for item in list(meta.get("processedQueryIds") or [])]
    meta["kind"] = "headvoice_dreamer_bridge_meta_v1"
    meta["processedQueryIds"] = [item for item in processed if item][-400:]
    meta["last_unsolicited_ts"] = str(meta.get("last_unsolicited_ts") or "")
    return meta


def build_packet_id(prefix: str) -> str:
    return f"{prefix}_{now_utc().strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"


def split_text_lines(text: str, max_lines: int = 8, max_chars: int = 260) -> list[str]:
    cleaned = [line.strip() for line in str(text or "").replace("\r", "\n").split("\n") if line.strip()]
    if not cleaned:
        cleaned = ["No advisory details provided."]
    out: list[str] = []
    for line in cleaned[:max_lines]:
        if len(line) > max_chars:
            out.append(line[: max_chars - 3] + "...")
        else:
            out.append(line)
    return out


def first_sentence(text: str, max_chars: int = 96) -> str:
    source = str(text or "").strip()
    if not source:
        return "Distinct dreamer reflection"
    sentence = source.split(".", 1)[0].strip()
    if not sentence:
        sentence = source
    if len(sentence) <= max_chars:
        return sentence
    return sentence[: max_chars - 3] + "..."


def build_clean_conversation_entry(
    *,
    now_iso: str,
    mode: str,
    dispatch_id: str,
    emitted: dict[str, Any],
    query: dict[str, Any],
    source: str,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "kind": "headvoice_conversation_clean_v1",
        "at": now_iso,
        "mode": mode,
        "dispatchId": dispatch_id,
        "source": source,
        "mainToBackvoice": {},
        "backvoiceToMain": {},
    }

    if mode == "query":
        question = str(query.get("question") or "").strip()
        answer_lines = [str(item).strip() for item in list(emitted.get("answer") or []) if str(item).strip()]
        recommendation = str(emitted.get("recommendation") or "").strip()

        entry["mainToBackvoice"] = {
            "messageKind": "headvoice_query_v1",
            "id": str(query.get("id") or ""),
            "text": question,
        }
        entry["backvoiceToMain"] = {
            "messageKind": "headvoice_reply_v1",
            "id": str(emitted.get("id") or ""),
            "text": "\n".join(answer_lines),
            "answerLines": answer_lines,
            "recommendation": recommendation,
        }
        return entry

    proposals_raw = list(emitted.get("proposals") or [])
    proposals: list[dict[str, Any]] = []
    for proposal in proposals_raw:
        if not isinstance(proposal, dict):
            continue
        next_step = proposal.get("suggested_next_step") if isinstance(proposal.get("suggested_next_step"), dict) else {}
        proposals.append(
            {
                "title": str(proposal.get("title") or "").strip(),
                "why": str(proposal.get("why") or "").strip(),
                "risk": str(proposal.get("risk") or "").strip(),
                "next": str(next_step.get("summary") or "").strip(),
            }
        )

    monologue_items = list(emitted.get("internal_monologue") or [])
    monologue = ""
    if monologue_items and isinstance(monologue_items[0], dict):
        monologue = str(monologue_items[0].get("a") or "").strip()

    entry["backvoiceToMain"] = {
        "messageKind": "headvoice_packet_v1",
        "id": str(emitted.get("id") or ""),
        "monologue": monologue,
        "proposals": proposals,
        "questionForMain": str(emitted.get("question_for_main") or "").strip(),
    }
    return entry


def append_clean_conversation_markdown(path: Path, entry: dict[str, Any]) -> None:
    mode = str(entry.get("mode") or "").strip().lower() or "unknown"
    at = str(entry.get("at") or "")
    dispatch_id = str(entry.get("dispatchId") or "")

    lines: list[str] = [
        f"## {at} | mode={mode} | dispatch={dispatch_id}",
    ]

    if mode == "query":
        main_msg = entry.get("mainToBackvoice") if isinstance(entry.get("mainToBackvoice"), dict) else {}
        back_msg = entry.get("backvoiceToMain") if isinstance(entry.get("backvoiceToMain"), dict) else {}
        question = str(main_msg.get("text") or "").strip()
        answer_lines = [str(item).strip() for item in list(back_msg.get("answerLines") or []) if str(item).strip()]
        recommendation = str(back_msg.get("recommendation") or "").strip()

        lines.append(f"Main -> Backvoice: {question or '[empty]'}")
        if answer_lines:
            lines.append("Backvoice -> Main:")
            lines.extend([f"- {line}" for line in answer_lines])
        else:
            lines.append("Backvoice -> Main: [empty]")
        if recommendation:
            lines.append(f"Backvoice recommendation: {recommendation}")
    else:
        back_msg = entry.get("backvoiceToMain") if isinstance(entry.get("backvoiceToMain"), dict) else {}
        monologue = str(back_msg.get("monologue") or "").strip()
        proposals = list(back_msg.get("proposals") or [])
        question_for_main = str(back_msg.get("questionForMain") or "").strip()

        lines.append("Backvoice idle/boredom proposal:")
        if monologue:
            lines.append(f"Context: {monologue}")
        if proposals:
            for idx, proposal in enumerate(proposals, start=1):
                if not isinstance(proposal, dict):
                    continue
                title = str(proposal.get("title") or "").strip()
                why = str(proposal.get("why") or "").strip()
                risk = str(proposal.get("risk") or "").strip()
                nxt = str(proposal.get("next") or "").strip()
                lines.append(f"- Proposal {idx}: {title or '[untitled]'}")
                if why:
                    lines.append(f"  Why: {why}")
                if risk:
                    lines.append(f"  Risk: {risk}")
                if nxt:
                    lines.append(f"  Next: {nxt}")
        if question_for_main:
            lines.append(f"Backvoice asks main: {question_for_main}")

    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Finalize DREAMER dispatch into headvoice artifacts")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--dispatch-path", default="")
    parser.add_argument("--text-file", required=True)
    parser.add_argument("--recommendation", default="")
    parser.add_argument("--confidence", type=float, default=0.74)
    parser.add_argument("--source", default="headvoice_dreamer_finalize")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"

    dispatch_path = Path(args.dispatch_path).expanduser() if str(args.dispatch_path or "").strip() else (
        headvoice_dir / "dreamer_dispatch_latest.json"
    )
    text_path = Path(args.text_file).expanduser()

    dispatch = load_json(dispatch_path)
    if str(dispatch.get("kind") or "") != "headvoice_dreamer_dispatch_v1":
        print(json.dumps({"status": "FAIL", "error": f"invalid dispatch: {dispatch_path}"}, ensure_ascii=True))
        return 2

    if not text_path.exists():
        print(json.dumps({"status": "FAIL", "error": f"text file missing: {text_path}"}, ensure_ascii=True))
        return 2

    dreamer_text = text_path.read_text(encoding="utf-8-sig", errors="replace").strip()
    if not dreamer_text:
        print(json.dumps({"status": "FAIL", "error": "dreamer text is empty"}, ensure_ascii=True))
        return 2

    mode = str(dispatch.get("mode") or "").strip().lower()
    if mode not in {"query", "unsolicited"}:
        print(json.dumps({"status": "FAIL", "error": f"unsupported dispatch mode: {mode}"}, ensure_ascii=True))
        return 2

    outbox_path = headvoice_dir / "outbox.jsonl"
    latest_path = headvoice_dir / "latest.json"
    runlog_path = headvoice_dir / "dreamer_runlog.jsonl"
    bridge_meta_path = headvoice_dir / "dreamer_bridge_meta.json"
    thread_log_path = headvoice_dir / "internal_voice_thread.jsonl"
    policy_audit_path = headvoice_dir / "policy_audit.jsonl"
    conversation_clean_jsonl_path = headvoice_dir / "conversation_clean.jsonl"
    conversation_clean_md_path = headvoice_dir / "conversation_clean.md"

    ensure_file(outbox_path)
    ensure_file(thread_log_path)
    ensure_file(policy_audit_path)
    ensure_file(conversation_clean_jsonl_path)
    ensure_file(conversation_clean_md_path)

    now_iso = to_iso(now_utc())
    dispatch_id = str(dispatch.get("dispatch_id") or "")
    recommendation = str(args.recommendation or "").strip()
    confidence = clamp_confidence(args.confidence, 0.74)

    internal_surface = normalize_slug(dispatch.get("surface"), SURFACE_INTERNAL_VOICE)
    internal_thread_id = normalize_slug(dispatch.get("thread_id"), THREAD_INTERNAL_VOICE)

    bridge_meta = normalize_bridge_meta(load_json(bridge_meta_path, default={}))

    query_id = ""
    query: dict[str, Any] = {}
    requested_mode = MODE_PLAN
    execute_requested = False
    policy_guard_event: dict[str, Any] = {}

    execution_authority: dict[str, Any] = build_execution_authority(
        internal_surface=internal_surface,
        thread_id=internal_thread_id,
        execute_request_detected=False,
    )

    emitted: dict[str, Any]

    if mode == "query":
        query = dispatch.get("query") if isinstance(dispatch.get("query"), dict) else {}
        query_id = str(query.get("id") or "").strip()
        if not query_id:
            print(json.dumps({"status": "FAIL", "error": "query mode without query id"}, ensure_ascii=True))
            return 2

        query_surface = normalize_slug(query.get("surface"), SURFACE_MAIN)
        query_thread_id = normalize_slug(query.get("thread_id"), internal_thread_id)
        question = str(query.get("question") or "").strip()
        requested_mode = normalize_mode(query.get("requested_mode"), default=MODE_PLAN)
        execute_requested = requested_mode == MODE_EXECUTE or text_has_execute_intent(question)

        execution_authority = build_execution_authority(
            internal_surface=internal_surface,
            thread_id=internal_thread_id,
            execute_request_detected=execute_requested,
        )

        append_jsonl(
            thread_log_path,
            {
                "at": now_iso,
                "kind": "headvoice_thread_event_v1",
                "direction": "main_to_internal_voice",
                "surface": query_surface,
                "thread_id": query_thread_id,
                "messageKind": "headvoice_query_v1",
                "messageId": query_id,
                "requestedMode": requested_mode,
                "effectiveMode": MODE_PLAN,
                "executeRequested": execute_requested,
            },
        )

        if execute_requested:
            policy_guard_event = {
                "at": now_iso,
                "kind": "headvoice_guard_event_v1",
                "event": "execute_request_clamped",
                "enforcement": GUARD_ENFORCEMENT_AUDIT,
                "source": "headvoice_query_v1",
                "queryId": query_id,
                "requestedMode": requested_mode,
                "effectiveMode": MODE_PLAN,
                "requestedSurface": query_surface,
                "threadId": query_thread_id,
                "allowedExecuteSurfaces": [SURFACE_MAIN],
            }
            append_jsonl(policy_audit_path, policy_guard_event)

        reply_lines = split_text_lines(dreamer_text, max_lines=8, max_chars=320)
        if execute_requested:
            reply_lines.insert(0, "Execute-mode request detected; clamped to PLAN because internal voice has no execute authority.")

        response_recommendation = recommendation or "Main decides now: accept / reject / defer."
        if execute_requested:
            response_recommendation += " If execution is needed, ask main in EXECUTE mode."

        emitted = {
            "kind": "headvoice_reply_v1",
            "id": build_packet_id("hr"),
            "created_at": now_iso,
            "reply_to": query_id,
            "answer": reply_lines,
            "recommendation": response_recommendation,
            "confidence": confidence,
            "source": str(args.source or "dreamer-lane"),
            "surface": internal_surface,
            "thread_id": internal_thread_id,
            "requested_mode": requested_mode,
            "effective_mode": MODE_PLAN,
            "interaction_mode": MODE_PLAN,
            "execution_authority": execution_authority,
            "context": {
                "dispatch_id": dispatch_id,
                "distinct_context": True,
            },
        }

        canonical_target_state = "blocked" if execute_requested else "resolved"
        canonical_resolution_class = "rejected_by_guard" if execute_requested else "answered"
        canonical_resolution = me_anna_headvoice_queries.resolve_query(
            workspace,
            query_id=query_id,
            state=canonical_target_state,
            resolution_class=canonical_resolution_class,
            resolution_ref=str(emitted.get("id") or ""),
            source_ref=str(args.source or "dreamer-lane"),
            payload_patch={
                "answer": reply_lines,
                "recommendation": response_recommendation,
                "confidence": confidence,
                "guardRejected": bool(execute_requested),
            },
            evidence_paths=[
                str(outbox_path),
                str(latest_path),
                str(thread_log_path),
                str(conversation_clean_jsonl_path),
                str(conversation_clean_md_path),
            ],
        )
        if str(canonical_resolution.get("status") or "").upper() != "PASS":
            print(
                json.dumps(
                    {
                        "status": "FAIL",
                        "error": str(canonical_resolution.get("reason") or "canonical query resolution failed"),
                        "queryId": query_id,
                    },
                    ensure_ascii=True,
                )
            )
            return 2

        processed = list(bridge_meta.get("processedQueryIds") or [])
        processed.append(query_id)
        bridge_meta["processedQueryIds"] = dedupe_strings([str(item) for item in processed])[-400:]
    else:
        idle_minutes = max(0, safe_int(dispatch.get("idleMinutes"), 0))
        budget = max(1, safe_int(dispatch.get("defaultRoundtripBudget"), 2))
        topic = "distinct-dreamer-reflection"
        summary_line = first_sentence(dreamer_text, max_chars=110)

        execution_authority = build_execution_authority(
            internal_surface=internal_surface,
            thread_id=internal_thread_id,
            execute_request_detected=False,
        )

        emitted = {
            "kind": "headvoice_packet_v1",
            "id": build_packet_id("hv"),
            "created_at": now_iso,
            "idle_minutes": idle_minutes,
            "topic": topic,
            "tone": "artistic_exploratory",
            "internal_monologue": [
                {
                    "q": "What emerged from the distinct dreamer lane?",
                    "a": dreamer_text[:700],
                }
            ],
            "proposals": [
                {
                    "title": summary_line,
                    "why": "Generated by persistent isolated DREAMER context.",
                    "risk": "low",
                    "requires_user_ok": True,
                    "evidence_paths": [
                        "brain/_state/body/headvoice/dreamer_dispatch_latest.json",
                        "brain/_state/body/headvoice/dreamer_runlog.jsonl",
                    ],
                    "suggested_next_step": {
                        "kind": "review",
                        "summary": "Main decides accept/reject/defer and may append one bounded follow-up query.",
                    },
                }
            ],
            "question_for_main": recommendation or "Choose one: accept / reject / defer / query deeper.",
            "confidence": confidence,
            "max_roundtrip_budget": budget,
            "source": str(args.source or "dreamer-lane"),
            "surface": internal_surface,
            "thread_id": internal_thread_id,
            "interaction_mode": MODE_PLAN,
            "execution_authority": execution_authority,
            "context": {
                "dispatch_id": dispatch_id,
                "distinct_context": True,
            },
        }

        bridge_meta["last_unsolicited_ts"] = now_iso

    append_jsonl(outbox_path, emitted)
    write_json(latest_path, emitted)

    append_jsonl(
        thread_log_path,
        {
            "at": now_iso,
            "kind": "headvoice_thread_event_v1",
            "direction": "internal_voice_to_main",
            "surface": internal_surface,
            "thread_id": internal_thread_id,
            "messageKind": str(emitted.get("kind") or ""),
            "messageId": str(emitted.get("id") or ""),
            "replyTo": str(emitted.get("reply_to") or ""),
            "requestedMode": str(emitted.get("requested_mode") or MODE_PLAN),
            "effectiveMode": str(emitted.get("effective_mode") or MODE_PLAN),
            "interactionMode": MODE_PLAN,
        },
    )

    conversation_clean_entry = build_clean_conversation_entry(
        now_iso=now_iso,
        mode=mode,
        dispatch_id=dispatch_id,
        emitted=emitted,
        query=query,
        source=str(args.source or "dreamer-lane"),
    )
    append_jsonl(conversation_clean_jsonl_path, conversation_clean_entry)
    append_clean_conversation_markdown(conversation_clean_md_path, conversation_clean_entry)

    bridge_meta["lastDreamerWriteAt"] = now_iso
    bridge_meta["lastDreamerMode"] = mode
    bridge_meta["lastDreamerDispatchId"] = dispatch_id
    bridge_meta["lastDreamerEmittedId"] = str(emitted.get("id") or "")
    bridge_meta["internalVoiceSurface"] = internal_surface
    bridge_meta["internalVoiceThreadId"] = internal_thread_id
    write_json(bridge_meta_path, bridge_meta)

    append_jsonl(
        runlog_path,
        {
            "at": now_iso,
            "mode": mode,
            "dispatchId": dispatch_id,
            "queryId": query_id,
            "requestedMode": requested_mode,
            "executeRequested": execute_requested,
            "policyGuardEvent": policy_guard_event,
            "emittedId": str(emitted.get("id") or ""),
            "status": "PASS",
            "source": str(args.source or "dreamer-lane"),
            "textFile": str(text_path),
            "threadLogPath": str(thread_log_path),
            "policyAuditPath": str(policy_audit_path),
            "conversationCleanJsonlPath": str(conversation_clean_jsonl_path),
            "conversationCleanMarkdownPath": str(conversation_clean_md_path),
        },
    )

    result = {
        "status": "PASS",
        "mode": mode,
        "dispatchId": dispatch_id,
        "queryId": query_id,
        "emittedId": str(emitted.get("id") or ""),
        "outboxPath": str(outbox_path),
        "latestPath": str(latest_path),
        "runlogPath": str(runlog_path),
        "bridgeMetaPath": str(bridge_meta_path),
        "threadLogPath": str(thread_log_path),
        "policyAuditPath": str(policy_audit_path),
        "conversationCleanJsonlPath": str(conversation_clean_jsonl_path),
        "conversationCleanMarkdownPath": str(conversation_clean_md_path),
        "executionAuthority": execution_authority,
        "policyGuardEvent": policy_guard_event,
    }
    if mode == "query":
        result["headvoiceQueryResolution"] = canonical_resolution if isinstance(canonical_resolution, dict) else {}
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
