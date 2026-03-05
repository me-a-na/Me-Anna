#!/usr/bin/env python3
"""Rebuild clean human conversation logs from headvoice inbox/outbox history."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except Exception:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def normalize_proposals(raw: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        next_step = item.get("suggested_next_step") if isinstance(item.get("suggested_next_step"), dict) else {}
        out.append(
            {
                "title": str(item.get("title") or "").strip(),
                "why": str(item.get("why") or "").strip(),
                "risk": str(item.get("risk") or "").strip(),
                "next": str(next_step.get("summary") or "").strip(),
            }
        )
    return out


def build_clean_entries(headvoice_dir: Path) -> list[dict[str, Any]]:
    inbox_rows = read_jsonl(headvoice_dir / "inbox.jsonl")
    outbox_rows = read_jsonl(headvoice_dir / "outbox.jsonl")

    query_by_id: dict[str, dict[str, Any]] = {}
    for row in inbox_rows:
        if str(row.get("kind") or "") != "headvoice_query_v1":
            continue
        query_id = str(row.get("id") or "").strip()
        if query_id and query_id not in query_by_id:
            query_by_id[query_id] = row

    entries: list[dict[str, Any]] = []

    for row in outbox_rows:
        kind = str(row.get("kind") or "")
        context = row.get("context") if isinstance(row.get("context"), dict) else {}
        created_at = str(row.get("created_at") or "").strip()
        source = str(row.get("source") or "").strip()
        dispatch_id = str(context.get("dispatch_id") or "").strip()

        if kind == "headvoice_reply_v1":
            query_id = str(row.get("reply_to") or "").strip()
            query = query_by_id.get(query_id, {})
            answer_lines = [str(item).strip() for item in list(row.get("answer") or []) if str(item).strip()]
            entries.append(
                {
                    "kind": "headvoice_conversation_clean_v1",
                    "at": created_at,
                    "mode": "query",
                    "dispatchId": dispatch_id,
                    "source": source,
                    "mainToBackvoice": {
                        "messageKind": "headvoice_query_v1",
                        "id": query_id,
                        "text": str(query.get("question") or "").strip(),
                    },
                    "backvoiceToMain": {
                        "messageKind": "headvoice_reply_v1",
                        "id": str(row.get("id") or "").strip(),
                        "text": "\n".join(answer_lines),
                        "answerLines": answer_lines,
                        "recommendation": str(row.get("recommendation") or "").strip(),
                    },
                }
            )
            continue

        if kind == "headvoice_packet_v1":
            monologue = ""
            internal_monologue = list(row.get("internal_monologue") or [])
            if internal_monologue and isinstance(internal_monologue[0], dict):
                monologue = str(internal_monologue[0].get("a") or "").strip()

            entries.append(
                {
                    "kind": "headvoice_conversation_clean_v1",
                    "at": created_at,
                    "mode": "unsolicited",
                    "dispatchId": dispatch_id,
                    "source": source,
                    "mainToBackvoice": {},
                    "backvoiceToMain": {
                        "messageKind": "headvoice_packet_v1",
                        "id": str(row.get("id") or "").strip(),
                        "monologue": monologue,
                        "proposals": normalize_proposals(list(row.get("proposals") or [])),
                        "questionForMain": str(row.get("question_for_main") or "").strip(),
                    },
                }
            )

    entries = [entry for entry in entries if str(entry.get("at") or "").strip()]
    entries.sort(
        key=lambda entry: (
            str(entry.get("at") or ""),
            str(entry.get("dispatchId") or ""),
            str(((entry.get("backvoiceToMain") or {}) if isinstance(entry.get("backvoiceToMain"), dict) else {}).get("id") or ""),
        )
    )
    return entries


def write_clean_markdown(path: Path, entries: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for entry in entries:
            mode = str(entry.get("mode") or "unknown").strip().lower()
            at = str(entry.get("at") or "").strip()
            dispatch_id = str(entry.get("dispatchId") or "").strip()
            handle.write(f"## {at} | mode={mode} | dispatch={dispatch_id}\n")

            if mode == "query":
                main_msg = entry.get("mainToBackvoice") if isinstance(entry.get("mainToBackvoice"), dict) else {}
                back_msg = entry.get("backvoiceToMain") if isinstance(entry.get("backvoiceToMain"), dict) else {}

                question = str(main_msg.get("text") or "").strip() or "[empty]"
                handle.write(f"Main -> Backvoice: {question}\n")

                answer_lines = [str(item).strip() for item in list(back_msg.get("answerLines") or []) if str(item).strip()]
                if answer_lines:
                    handle.write("Backvoice -> Main:\n")
                    for line in answer_lines:
                        handle.write(f"- {line}\n")
                else:
                    handle.write("Backvoice -> Main: [empty]\n")

                recommendation = str(back_msg.get("recommendation") or "").strip()
                if recommendation:
                    handle.write(f"Backvoice recommendation: {recommendation}\n")
            else:
                back_msg = entry.get("backvoiceToMain") if isinstance(entry.get("backvoiceToMain"), dict) else {}
                handle.write("Backvoice idle/boredom proposal:\n")

                monologue = str(back_msg.get("monologue") or "").strip()
                if monologue:
                    handle.write(f"Context: {monologue}\n")

                proposals = list(back_msg.get("proposals") or [])
                for index, proposal in enumerate(proposals, start=1):
                    if not isinstance(proposal, dict):
                        continue
                    handle.write(f"- Proposal {index}: {str(proposal.get('title') or '').strip() or '[untitled]'}\n")
                    why = str(proposal.get("why") or "").strip()
                    risk = str(proposal.get("risk") or "").strip()
                    nxt = str(proposal.get("next") or "").strip()
                    if why:
                        handle.write(f"  Why: {why}\n")
                    if risk:
                        handle.write(f"  Risk: {risk}\n")
                    if nxt:
                        handle.write(f"  Next: {nxt}\n")

                question_for_main = str(back_msg.get("questionForMain") or "").strip()
                if question_for_main:
                    handle.write(f"Backvoice asks main: {question_for_main}\n")

            handle.write("\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rebuild headvoice conversation_clean logs")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"

    jsonl_path = headvoice_dir / "conversation_clean.jsonl"
    markdown_path = headvoice_dir / "conversation_clean.md"

    entries = build_clean_entries(headvoice_dir)

    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, ensure_ascii=True) + "\n")

    write_clean_markdown(markdown_path, entries)

    print(
        json.dumps(
            {
                "status": "PASS",
                "entries": len(entries),
                "jsonlPath": str(jsonl_path),
                "markdownPath": str(markdown_path),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
