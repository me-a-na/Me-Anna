#!/usr/bin/env python3
"""Resolve current reality-grounded source paths for ME-ANNA controller truth."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import hashlib
import json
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

