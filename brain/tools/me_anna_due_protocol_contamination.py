#!/usr/bin/env python3
"""Audit and quarantine deferred due-task protocol-envelope contamination."""

from __future__ import annotations

import argparse
import json
import pathlib
from datetime import datetime, timezone
from typing import Any

import me_anna_visible_transcript_ledger


REPORT_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "due-protocol-contamination-quarantine-state.json"
PROTOCOL_MARKER = "Due-time execution context:"
QUARANTINE_PLACEHOLDER_PREFIX = "[deferred_due_task_protocol_envelope_quarantined"
QUARANTINE_REPLACEMENT_PREFIX = "[deferred_due_task_protocol_envelope_omitted"
ARTIFACT_MARKERS = (PROTOCOL_MARKER, QUARANTINE_PLACEHOLDER_PREFIX, QUARANTINE_REPLACEMENT_PREFIX)

CURRENT_STATE_REL_PATHS = (
    pathlib.Path("brain") / "_state" / "lifecycle" / "active-self-workspace.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "architect-mind-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "canonical-self-inventory.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "compact-self-map.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "continuity-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "ctl-internal-self-introspection-selection.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "decision-canonical-baseline.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "decision-continuity-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "decision-sameness-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "deferred-due-task-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "foreground-focus-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "main-lifecycle-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "memory-compression-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "outcome-awareness-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "self-routing-shadow-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "semantic-control-rollout-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-intents.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "turn-experience-trace-state.json",
    pathlib.Path("brain") / "_state" / "lifecycle" / "visible-transcript-state.json",
    pathlib.Path("brain") / "nodes" / "me-anna" / "memory" / "episodic" / "live-continuity-frontier.md",
)

APPEND_ONLY_REL_PATHS = (
    pathlib.Path("brain") / "_state" / "lifecycle" / "consult-class-shadow-audits.jsonl",
    pathlib.Path("brain") / "_state" / "lifecycle" / "decision-continuity-events.jsonl",
    pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-events.jsonl",
    pathlib.Path("brain") / "_state" / "lifecycle" / "turn-experience-traces.jsonl",
    pathlib.Path("brain") / "_state" / "lifecycle" / "visible-transcript-ledger.jsonl",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 260) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def text_has_deferred_due_protocol_artifact(value: Any) -> bool:
    text = coerce_text(value)
    return bool(text) and any(marker in text for marker in ARTIFACT_MARKERS)


def read_text(path: pathlib.Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except Exception:
        return ""


def scan_path(workspace: pathlib.Path, rel_path: pathlib.Path, *, append_only: bool) -> list[dict[str, Any]]:
    path = workspace / rel_path
    text = read_text(path)
    if not text:
        return []
    matches: list[dict[str, Any]] = []
    for index, line in enumerate(text.splitlines(), start=1):
        if not text_has_deferred_due_protocol_artifact(line):
            continue
        matches.append(
            {
                "path": str(rel_path),
                "line": index,
                "appendOnly": append_only,
                "preview": normalize_preview(line, 260),
            }
        )
    return matches


def quarantine_placeholder(rel_path: pathlib.Path) -> str:
    return ""


def quarantine_json_value(value: Any, *, rel_path: pathlib.Path) -> tuple[Any, int]:
    if isinstance(value, str):
        if not text_has_deferred_due_protocol_artifact(value):
            return value, 0
        return quarantine_placeholder(rel_path), 1
    if isinstance(value, list):
        replacements = 0
        quarantined_items: list[Any] = []
        for item in value:
            quarantined_item, item_replacements = quarantine_json_value(item, rel_path=rel_path)
            replacements += item_replacements
            quarantined_items.append(quarantined_item)
        return quarantined_items, replacements
    if isinstance(value, dict):
        replacements = 0
        quarantined_dict: dict[str, Any] = {}
        for key, item in value.items():
            quarantined_item, item_replacements = quarantine_json_value(item, rel_path=rel_path)
            replacements += item_replacements
            quarantined_dict[key] = quarantined_item
        return quarantined_dict, replacements
    return value, 0


def quarantine_json_current_state(path: pathlib.Path, rel_path: pathlib.Path) -> dict[str, Any]:
    text = read_text(path)
    if not text:
        return {"path": str(rel_path), "status": "missing_or_empty", "replacementCount": 0}
    try:
        data = json.loads(text)
    except Exception as exc:
        return {
            "path": str(rel_path),
            "status": "json_parse_failed",
            "replacementCount": 0,
            "error": f"{exc.__class__.__name__}: {exc}",
        }
    quarantined_data, replacement_count = quarantine_json_value(data, rel_path=rel_path)
    if replacement_count <= 0:
        return {"path": str(rel_path), "status": "no_match", "replacementCount": 0}
    path.write_text(json.dumps(quarantined_data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return {"path": str(rel_path), "status": "rewritten", "replacementCount": replacement_count}


def quarantine_markdown_current_state(path: pathlib.Path, rel_path: pathlib.Path) -> dict[str, Any]:
    text = read_text(path)
    if not text:
        return {"path": str(rel_path), "status": "missing_or_empty", "replacementCount": 0}
    replacement_count = 0
    placeholder = quarantine_placeholder(rel_path)
    replaced_lines: list[str] = []
    for line in text.splitlines():
        if not text_has_deferred_due_protocol_artifact(line):
            replaced_lines.append(line)
            continue
        replacement_count += 1
        prefix = "- " if line.lstrip().startswith("- ") else ""
        if placeholder:
            replaced_lines.append(prefix + placeholder)
    if replacement_count <= 0:
        return {"path": str(rel_path), "status": "no_match", "replacementCount": 0}
    trailing_newline = "\n" if text.endswith(("\n", "\r\n")) else ""
    path.write_text("\n".join(replaced_lines) + trailing_newline, encoding="utf-8")
    return {"path": str(rel_path), "status": "rewritten", "replacementCount": replacement_count}


def quarantine_current_state_files(workspace: pathlib.Path) -> dict[str, Any]:
    file_results: list[dict[str, Any]] = []
    replacement_count = 0
    rewritten_paths: list[str] = []
    for rel_path in CURRENT_STATE_REL_PATHS:
        path = workspace / rel_path
        if not path.exists():
            continue
        if rel_path.suffix.lower() == ".json":
            result = quarantine_json_current_state(path, rel_path)
        else:
            result = quarantine_markdown_current_state(path, rel_path)
        file_results.append(result)
        count = int(result.get("replacementCount") or 0)
        replacement_count += count
        if result.get("status") == "rewritten":
            rewritten_paths.append(str(rel_path))
    return {
        "status": "applied" if replacement_count else "no_current_state_matches",
        "replacementCount": replacement_count,
        "rewrittenFileCount": len(rewritten_paths),
        "rewrittenPaths": rewritten_paths,
        "files": file_results,
        "boundary": (
            "Only selected generated current-state files are rewritten. Append-only event logs remain unchanged "
            "as historical evidence."
        ),
    }


def audit(workspace: pathlib.Path) -> dict[str, Any]:
    current_state_matches: list[dict[str, Any]] = []
    append_only_matches: list[dict[str, Any]] = []
    for rel_path in CURRENT_STATE_REL_PATHS:
        current_state_matches.extend(scan_path(workspace, rel_path, append_only=False))
    for rel_path in APPEND_ONLY_REL_PATHS:
        append_only_matches.extend(scan_path(workspace, rel_path, append_only=True))
    return {
        "kind": "me_anna_due_protocol_contamination_quarantine_state_v1",
        "available": True,
        "protocolMarker": PROTOCOL_MARKER,
        "artifactMarkers": list(ARTIFACT_MARKERS),
        "currentStateMatchCount": len(current_state_matches),
        "appendOnlyMatchCount": len(append_only_matches),
        "currentStateMatches": current_state_matches[:80],
        "appendOnlyMatches": append_only_matches[:80],
        "appendOnlyInvalidation": build_append_only_invalidation(append_only_matches),
        "boundary": (
            "The protocol marker is used only to identify internal due-task envelopes that leaked into state. "
            "It is not a semantic owner or answer classifier."
        ),
        "statePath": str(REPORT_REL),
        "generatedAt": now_iso(),
    }


def build_append_only_invalidation(matches: list[dict[str, Any]]) -> dict[str, Any]:
    paths: list[str] = []
    refs: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    for match in matches:
        path = coerce_text(match.get("path"))
        if path and path not in seen_paths:
            seen_paths.add(path)
            paths.append(path)
        refs.append(
            {
                "path": path,
                "line": int(match.get("line") or 0),
                "appendOnly": bool(match.get("appendOnly")),
                "invalidationClass": "deferred_due_task_protocol_envelope_append_only_artifact",
                "blockedFromLearningUse": True,
            }
        )
    return {
        "status": "recorded" if matches else "no_append_only_matches",
        "invalidatedAppendOnlyMatchCount": len(matches),
        "invalidatedAppendOnlyPaths": paths,
        "invalidatedAppendOnlyRefs": refs[:120],
        "blockedFromLearningUse": bool(matches),
        "invalidationClass": "deferred_due_task_protocol_envelope_append_only_artifact",
        "readerPolicy": (
            "Append-only matches are historical audit artifacts only. They must not be promoted into "
            "active self, recall, learning, scheduled-action, or operator-visible truth."
        ),
    }


def write_report(workspace: pathlib.Path, report: dict[str, Any]) -> None:
    path = workspace / REPORT_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def apply_quarantine(workspace: pathlib.Path) -> dict[str, Any]:
    before = audit(workspace)
    visible_quarantine = me_anna_visible_transcript_ledger.quarantine_deferred_due_protocol_envelope_frames(workspace)
    proof_context_quarantine = me_anna_visible_transcript_ledger.quarantine_openclaw_proof_context_frames(workspace)
    current_state_quarantine = quarantine_current_state_files(workspace)
    report = audit(workspace)
    report["currentStateBeforeMatchCount"] = int(before.get("currentStateMatchCount") or 0)
    report["appendOnlyBeforeMatchCount"] = int(before.get("appendOnlyMatchCount") or 0)
    report["visibleTranscriptQuarantine"] = {
        "status": coerce_text(visible_quarantine.get("status")),
        "quarantinedCount": int(visible_quarantine.get("quarantinedCount") or 0),
        "quarantinedFrames": visible_quarantine.get("quarantinedFrames")
        if isinstance(visible_quarantine.get("quarantinedFrames"), list)
        else [],
    }
    report["openclawProofContextQuarantine"] = {
        "status": coerce_text(proof_context_quarantine.get("status")),
        "quarantinedCount": int(proof_context_quarantine.get("quarantinedCount") or 0),
        "quarantinedFrames": proof_context_quarantine.get("quarantinedFrames")
        if isinstance(proof_context_quarantine.get("quarantinedFrames"), list)
        else [],
    }
    report["currentStateQuarantine"] = current_state_quarantine
    write_report(workspace, report)
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit due protocol-envelope contamination.")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--apply", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    result = apply_quarantine(workspace) if args.apply else audit(workspace)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result.get("available") else 1


if __name__ == "__main__":
    raise SystemExit(main())
