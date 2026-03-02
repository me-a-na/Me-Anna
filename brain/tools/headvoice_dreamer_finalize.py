#!/usr/bin/env python3
"""Finalize distinct DREAMER output into headvoice mailbox artifacts."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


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

    now_iso = to_iso(now_utc())
    dispatch_id = str(dispatch.get("dispatch_id") or "")
    recommendation = str(args.recommendation or "").strip()
    confidence = clamp_confidence(args.confidence, 0.74)

    bridge_meta = normalize_bridge_meta(load_json(bridge_meta_path, default={}))

    query_id = ""
    emitted: dict[str, Any]

    if mode == "query":
        query = dispatch.get("query") if isinstance(dispatch.get("query"), dict) else {}
        query_id = str(query.get("id") or "").strip()
        if not query_id:
            print(json.dumps({"status": "FAIL", "error": "query mode without query id"}, ensure_ascii=True))
            return 2

        emitted = {
            "kind": "headvoice_reply_v1",
            "id": build_packet_id("hr"),
            "created_at": now_iso,
            "reply_to": query_id,
            "answer": split_text_lines(dreamer_text, max_lines=8, max_chars=320),
            "recommendation": recommendation or "Main decides now: accept / reject / defer.",
            "confidence": confidence,
            "source": str(args.source or "dreamer-lane"),
            "context": {
                "dispatch_id": dispatch_id,
                "distinct_context": True,
            },
        }

        processed = list(bridge_meta.get("processedQueryIds") or [])
        processed.append(query_id)
        bridge_meta["processedQueryIds"] = dedupe_strings([str(item) for item in processed])[-400:]
    else:
        idle_minutes = max(0, safe_int(dispatch.get("idleMinutes"), 0))
        budget = max(1, safe_int(dispatch.get("defaultRoundtripBudget"), 2))
        topic = "distinct-dreamer-reflection"
        summary_line = first_sentence(dreamer_text, max_chars=110)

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
            "context": {
                "dispatch_id": dispatch_id,
                "distinct_context": True,
            },
        }

        bridge_meta["last_unsolicited_ts"] = now_iso

    append_jsonl(outbox_path, emitted)
    write_json(latest_path, emitted)

    bridge_meta["lastDreamerWriteAt"] = now_iso
    bridge_meta["lastDreamerMode"] = mode
    bridge_meta["lastDreamerDispatchId"] = dispatch_id
    bridge_meta["lastDreamerEmittedId"] = str(emitted.get("id") or "")
    write_json(bridge_meta_path, bridge_meta)

    append_jsonl(
        runlog_path,
        {
            "at": now_iso,
            "mode": mode,
            "dispatchId": dispatch_id,
            "queryId": query_id,
            "emittedId": str(emitted.get("id") or ""),
            "status": "PASS",
            "source": str(args.source or "dreamer-lane"),
            "textFile": str(text_path),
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
    }
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
