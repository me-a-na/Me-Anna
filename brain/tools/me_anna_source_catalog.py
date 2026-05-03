#!/usr/bin/env python3
"""Resolve current reality-grounded source paths for ME-ANNA controller truth."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import hashlib
import json
import re
import time


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class SourceCandidate:
    name: str
    kind: str
    candidates: tuple[Path, ...]
    required: bool = False
    loader: str = "json"


SOURCE_CANDIDATES: tuple[SourceCandidate, ...] = (
    SourceCandidate(
        "project_plans",
        "project_roadmap",
        (Path("PLANS.md"),),
        required=True,
        loader="text",
    ),
    SourceCandidate(
        "project_phase_ledger",
        "project_ledger",
        (Path("docs") / "ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md",),
        required=True,
        loader="text",
    ),
    SourceCandidate(
        "repo_contract",
        "project_law",
        (Path("AGENTS.md"),),
        required=True,
        loader="text",
    ),
    SourceCandidate(
        "organism_identity_state",
        "identity",
        (Path("brain") / "_state" / "lifecycle" / "organism-identity-state.json",),
        required=True,
    ),
    SourceCandidate(
        "organism_contract",
        "identity",
        (Path("brain") / "config" / "me_anna_organism_contract.json",),
        required=True,
    ),
    SourceCandidate(
        "self_shape_state",
        "self_shape",
        (Path("brain") / "_state" / "lifecycle" / "self-shape-state.json",),
        required=True,
    ),
    SourceCandidate(
        "canonical_self_inventory",
        "self_shape",
        (Path("brain") / "_state" / "lifecycle" / "canonical-self-inventory.json",),
        required=False,
    ),
    SourceCandidate(
        "doctrine_registry",
        "doctrine",
        (Path("brain") / "config" / "me_anna_self_doctrine_registry.json",),
        required=True,
    ),
    SourceCandidate(
        "topology_registry",
        "topology",
        (Path("brain") / "config" / "me_anna_self_topology_registry.json",),
        required=True,
    ),
    SourceCandidate(
        "claim_ledger",
        "claim",
        (Path("brain") / "_state" / "lifecycle" / "claim-ledger.jsonl",),
        required=True,
        loader="jsonl",
    ),
    SourceCandidate(
        "operator_memory_write_state",
        "memory",
        (Path("brain") / "_state" / "lifecycle" / "operator-memory-write-state.json",),
        required=False,
    ),
    SourceCandidate(
        "promoted_fact_state",
        "memory",
        (Path("brain") / "_state" / "lifecycle" / "identity-doctrine-promoted-facts-state.json",),
        required=False,
    ),
    SourceCandidate(
        "active_self_workspace",
        "runtime",
        (Path("brain") / "_state" / "lifecycle" / "active-self-workspace.json",),
        required=False,
    ),
    SourceCandidate(
        "self_constitution_packet",
        "doctrine",
        (Path("docs") / "ME_ANNA_SELF_EVOLUTION_CONSTITUTION_PACKET_2026-03-12.md",),
        required=False,
        loader="text",
    ),
    SourceCandidate(
        "self_constitution_checkpoint",
        "doctrine",
        (Path("docs") / "ME_ANNA_SELF_EVOLUTION_CONSTITUTION_IMPLEMENTATION_CHECKPOINT_2026-03-12.md",),
        required=False,
        loader="text",
    ),
    SourceCandidate(
        "memory_identity_file",
        "memory",
        (Path("memory") / "2026-03-17-1752.md",),
        required=False,
        loader="text",
    ),
)

PHASE_ID_RE = re.compile(r"\bP\d{2}-\d{3}\b")


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def normalize_preview(value: Any, limit: int = 220) -> str:
    text = coerce_text(value)
    if len(text) <= limit:
        return text
    if limit <= 3:
        return text[:limit]
    return text[: limit - 3].rstrip() + "..."


def read_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default


def read_jsonl(path: Path, *, limit: int = 128) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]:
        line = raw_line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
        except Exception:
            continue
        if isinstance(parsed, dict):
            rows.append(parsed)
    return rows


def read_text(path: Path) -> str:
    try:
        if path.exists():
            return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        pass
    return ""


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def summarize_payload(loader: str, payload: Any) -> str:
    if loader == "jsonl":
        return f"{len(payload) if isinstance(payload, list) else 0} rows"
    if loader == "text":
        return normalize_preview(payload, 140)
    if isinstance(payload, dict):
        keys = sorted(str(item) for item in payload.keys())[:8]
        return ", ".join(keys)
    if isinstance(payload, list):
        return f"{len(payload)} items"
    return normalize_preview(payload, 140)


def resolve_source_catalog(
    workspace: Path | None = None,
    *,
    include_payload: bool = True,
    max_jsonl_rows: int = 128,
) -> dict[str, Any]:
    root = workspace if isinstance(workspace, Path) else WORKSPACE_ROOT
    sources: dict[str, Any] = {}
    source_digests: dict[str, str] = {}
    missing_required: list[str] = []
    warnings: list[str] = []

    for item in SOURCE_CANDIDATES:
        resolved_path: Path | None = None
        for rel in item.candidates:
            candidate = root / rel
            if candidate.exists():
                resolved_path = candidate
                break
        if resolved_path is None:
            sources[item.name] = {
                "present": False,
                "kind": item.kind,
                "path": "",
                "digest": "",
                "loader": item.loader,
                "summary": "",
            }
            if item.required:
                missing_required.append(item.name)
            else:
                warnings.append(f"optional source missing: {item.name}")
            continue

        if item.loader == "jsonl":
            payload = read_jsonl(resolved_path, limit=max_jsonl_rows)
        elif item.loader == "text":
            payload = read_text(resolved_path)
        else:
            payload = read_json(resolved_path, {})
        digest = file_digest(resolved_path)
        source_digests[item.name] = digest
        record = {
            "present": True,
            "kind": item.kind,
            "path": str(resolved_path),
            "digest": digest,
            "loader": item.loader,
            "summary": summarize_payload(item.loader, payload),
        }
        if include_payload:
            record["data"] = payload
        sources[item.name] = record

    return {
        "catalogVersion": 1,
        "discoveredAt": now_iso(),
        "workspace": str(root),
        "sources": sources,
        "sourceDigests": source_digests,
        "truthRefs": [
            item.get("path")
            for item in sources.values()
            if isinstance(item, dict) and bool(item.get("present")) and coerce_text(item.get("path"))
        ],
        "missingRequired": missing_required,
        "warnings": warnings,
    }


def source_catalog_summary(catalog: dict[str, Any] | None) -> str:
    item = catalog if isinstance(catalog, dict) else {}
    present = 0
    total = 0
    for value in item.get("sources", {}).values() if isinstance(item.get("sources"), dict) else []:
        if not isinstance(value, dict):
            continue
        total += 1
        if bool(value.get("present")):
            present += 1
    warnings = item.get("warnings") if isinstance(item.get("warnings"), list) else []
    missing = item.get("missingRequired") if isinstance(item.get("missingRequired"), list) else []
    parts = [f"{present}/{total} sources present" if total else "no sources"]
    if missing:
        parts.append(f"missing required: {', '.join(str(name) for name in missing[:4])}")
    if warnings and not missing:
        parts.append(f"warnings: {len(warnings)}")
    return " / ".join(parts)


def source_ref(source: dict[str, Any], line_number: int | None = None) -> str:
    path = coerce_text((source if isinstance(source, dict) else {}).get("path"))
    if line_number and path:
        return f"{path}:{line_number}"
    return path


def compact_source_record(source_id: str, source: dict[str, Any]) -> dict[str, Any]:
    item = source if isinstance(source, dict) else {}
    return {
        "sourceId": source_id,
        "kind": coerce_text(item.get("kind")),
        "present": bool(item.get("present")),
        "path": coerce_text(item.get("path")),
        "digest": coerce_text(item.get("digest"))[:16],
        "summary": normalize_preview(item.get("summary"), 180),
    }


def make_surface_fact(
    fact_id: str,
    fact_kind: str,
    text: Any,
    *,
    source: dict[str, Any],
    line_number: int | None = None,
    confidence: float = 0.9,
    max_chars: int = 420,
) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "factKind": fact_kind,
        "sourceRole": "controller",
        "sourceSurface": "source_catalog_surface",
        "sourceRef": source_ref(source, line_number),
        "text": normalize_preview(text, max_chars),
        "freshnessClass": "current_file",
        "confidence": max(0.0, min(1.0, confidence)),
        "answerAllowed": True,
    }


def extract_phase_lines(source_id: str, source: dict[str, Any], *, max_items: int = 24) -> list[dict[str, Any]]:
    text = source.get("data") if isinstance(source, dict) else ""
    if not isinstance(text, str) or not text:
        return []
    entries: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        line = " ".join(raw_line.strip(" -#\t").split())
        if not line:
            continue
        phase_ids = PHASE_ID_RE.findall(line)
        if not phase_ids:
            continue
        for phase_id in phase_ids:
            key = (phase_id, line)
            if key in seen:
                continue
            seen.add(key)
            entries.append(
                {
                    "phaseId": phase_id,
                    "sourceId": source_id,
                    "lineNumber": idx,
                    "sourceRef": source_ref(source, idx),
                    "text": normalize_preview(line, 360),
                }
            )
            if len(entries) >= max_items:
                return entries
    return entries


def selected_roadmap_facts(catalog: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sources = catalog.get("sources") if isinstance(catalog.get("sources"), dict) else {}
    phase_entries: list[dict[str, Any]] = []
    for source_id in ("project_plans", "project_phase_ledger", "repo_contract"):
        source = sources.get(source_id) if isinstance(sources.get(source_id), dict) else {}
        phase_entries.extend(extract_phase_lines(source_id, source, max_items=64))

    facts: list[dict[str, Any]] = []
    present_sources = [
        compact_source_record(source_id, source)
        for source_id, source in sources.items()
        if isinstance(source, dict) and source_id in {"project_plans", "project_phase_ledger", "repo_contract"}
    ]
    facts.append(
        {
            "factId": "source_catalog:local_truth_refs",
            "factKind": "local_truth_source_refs",
            "sourceRole": "controller",
            "sourceSurface": "source_catalog_surface",
            "sourceRef": "source_catalog:project_sources",
            "text": normalize_preview(
                "Local controller/project truth refs: "
                + ", ".join(item["sourceId"] for item in present_sources if item.get("present")),
                420,
            ),
            "freshnessClass": "current_files",
            "confidence": 0.95,
            "answerAllowed": True,
        }
    )
    for phase_id, fact_id, fact_kind in (
        ("P21-001", "source_catalog:p21_current_label", "project_roadmap_phase_status"),
        ("P23-001", "source_catalog:p23_current_label", "project_roadmap_phase_status"),
        ("P24-001", "source_catalog:p24_current_label", "project_roadmap_phase_status"),
        ("P24-001", "source_catalog:p24_dreamerv3_candidate", "project_roadmap_candidate_status"),
        ("P25-001", "source_catalog:p25_neural_cfc_candidate", "project_roadmap_future_candidate"),
    ):
        match = next(
            (
                entry
                for entry in phase_entries
                if entry.get("phaseId") == phase_id and (
                    (phase_id == "P21-001" and "Temporal Prior Compiler" in coerce_text(entry.get("text")))
                    or (phase_id == "P23-001" and ("Dreamer-Lite" in coerce_text(entry.get("text")) or "WorldModelRolloutTrace" in coerce_text(entry.get("text"))))
                    or (phase_id == "P24-001" and ("DreamerV3" in coerce_text(entry.get("text")) or "World Model Candidate" in coerce_text(entry.get("text"))))
                    or (phase_id == "P25-001" and "Neural CfC" in coerce_text(entry.get("text")))
                )
            ),
            {},
        )
        if match:
            source = sources.get(match.get("sourceId")) if isinstance(sources.get(match.get("sourceId")), dict) else {}
            facts.append(
                make_surface_fact(
                    fact_id,
                    fact_kind,
                    match.get("text"),
                    source=source,
                    line_number=int(match.get("lineNumber") or 0) or None,
                    confidence=0.94,
                )
            )
    return facts, phase_entries[:32]


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    catalog = base.get("sourceCatalog") if isinstance(base.get("sourceCatalog"), dict) else {}
    workspace_text = coerce_text(catalog.get("workspace")) or coerce_text(base.get("workspace"))
    workspace = Path(workspace_text) if workspace_text else WORKSPACE_ROOT
    resolved = resolve_source_catalog(workspace, include_payload=True, max_jsonl_rows=16)
    sources = resolved.get("sources") if isinstance(resolved.get("sources"), dict) else {}
    facts, phase_entries = selected_roadmap_facts(resolved)
    compact_sources = [
        compact_source_record(source_id, source)
        for source_id, source in sources.items()
        if isinstance(source, dict)
    ]
    omitted = [
        "source_catalog:full_source_payloads",
        "source_catalog:full_PLANS.md",
        "source_catalog:full_phase_ledger",
        "source_catalog:full_AGENTS.md",
    ]
    payload = {
        "surfaceId": "source_catalog_surface",
        "available": bool(facts and not resolved.get("missingRequired")),
        "freshnessClass": "current_files" if not resolved.get("missingRequired") else "missing_required",
        "sourceStateRefs": [
            "PLANS.md",
            "AGENTS.md",
            "docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md",
        ],
        "summary": source_catalog_summary(resolved),
        "facts": facts,
        "roadmapEntries": phase_entries,
        "sources": compact_sources[:24],
        "missingRequired": resolved.get("missingRequired") if isinstance(resolved.get("missingRequired"), list) else [],
        "warnings": resolved.get("warnings") if isinstance(resolved.get("warnings"), list) else [],
        "omittedRefs": omitted,
        "payloadSize": {},
        "claimBoundary": (
            "Source catalog supports local project/controller truth from repo docs and state refs. "
            "It does not verify public web facts and cannot override opened external source receipts for external claims."
        ),
    }
    payload["payloadSize"] = {
        "chars": len(json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))),
    }
    payload["payloadSize"]["approxTokens"] = max(1, payload["payloadSize"]["chars"] // 4)
    return payload
