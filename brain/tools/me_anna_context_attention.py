#!/usr/bin/env python3
"""P20 controller-owned context attention decisions for ME-ANNA.

This is not semantic routing and not model attention. It records why a
controller turn or Imaginarium cycle stayed compact, opened exact anchors, or
deferred heavy context. It cannot speak, commit, mutate, or own meaning.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json


THIS_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = THIS_DIR.parents[1]

CONTEXT_ATTENTION_SCHEMA_VERSION = "p20.context_attention_decision.v1"
CONTEXT_ATTENTION_STATE_REL = Path("brain") / "_state" / "lifecycle" / "context-attention-state.json"
CONTEXT_ATTENTION_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "context-attention-events.jsonl"

LANE_LOCAL_EXACT = "local_exact_window"
LANE_COMPRESSED_GLOBAL = "compressed_global_handles"
LANE_SPARSE_EXACT = "sparse_exact_anchors"
LANE_DEFERRED_HEAVY = "deferred_heavy_surfaces"
VALID_LANES = {LANE_LOCAL_EXACT, LANE_COMPRESSED_GLOBAL, LANE_SPARSE_EXACT, LANE_DEFERRED_HEAVY}

AUTHORITY_BOUNDARY = (
    "ContextAttentionDecision records evidence-depth selection only; it cannot "
    "own semantic meaning, final speech, memory/doctrine writes, actions, or "
    "authority."
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return []


def compact_text(value: Any, limit: int = 520) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def dedupe_strings(values: Any, max_items: int = 24) -> list[str]:
    out: list[str] = []
    for item in as_list(values):
        text = compact_text(item, 500)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any, length: int = 16) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()[:length]


def read_json(path: Path) -> dict[str, Any]:
    try:
        if not path.exists():
            return {}
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        return value if isinstance(value, dict) else {}
    except Exception:
        return {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical_json(payload) + "\n")


def resolve_workspace(workspace: Path | str | None = None) -> Path:
    if workspace:
        return Path(workspace)
    return WORKSPACE_ROOT


def extract_refs(payload: dict[str, Any]) -> dict[str, list[str]]:
    item = payload if isinstance(payload, dict) else {}
    required_surfaces = dedupe_strings(item.get("requiredSurfaces"), max_items=24)
    required_facts = dedupe_strings(item.get("requiredFacts") or item.get("requiredFactRefs"), max_items=32)
    validation_refs = dedupe_strings(item.get("validationRefs") or item.get("missingEvidenceRefs"), max_items=32)
    exact_anchors = dedupe_strings(item.get("exactAnchorRefs") or item.get("sparseExactAnchors"), max_items=32)
    source_refs = dedupe_strings(item.get("sourceRefs"), max_items=32)
    heavy_refs = dedupe_strings(item.get("heavySurfaceRefs") or item.get("deferredHeavySurfaceRefs"), max_items=24)
    return {
        "requiredSurfaces": required_surfaces,
        "requiredFacts": required_facts,
        "validationRefs": validation_refs,
        "exactAnchorRefs": exact_anchors,
        "sourceRefs": source_refs,
        "heavySurfaceRefs": heavy_refs,
    }


def budget_posture(payload: dict[str, Any]) -> dict[str, Any]:
    budget = as_dict(payload.get("budget") or payload.get("budgetPosture"))
    posture = coerce_text(budget.get("posture")) or coerce_text(payload.get("budgetPosture")) or "unknown"
    if posture not in {"under_target", "soft_over_target", "over_hard_cap", "unknown"}:
        posture = "unknown"
    return {
        "posture": posture,
        "tokenCap": budget.get("tokenCap") if isinstance(budget.get("tokenCap"), int) else None,
        "estimatedTokens": budget.get("estimatedTokens") if isinstance(budget.get("estimatedTokens"), int) else None,
        "advisoryOnly": True,
    }


def compile_context_attention_decision(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    refs = extract_refs(item)
    requested_depth = coerce_text(item.get("requestedDepth") or item.get("contextDepth")).lower()
    created_at = now_iso()
    selected = [LANE_LOCAL_EXACT, LANE_COMPRESSED_GLOBAL]
    reasons = {
        LANE_LOCAL_EXACT: "Current prompt/turn, recent visible frames, and temporal anchor stay exact.",
        LANE_COMPRESSED_GLOBAL: "AlwaysCore handles and compact summaries stay available without dumping full inventories.",
    }
    sparse_needed = bool(
        refs["requiredSurfaces"]
        or refs["requiredFacts"]
        or refs["validationRefs"]
        or refs["exactAnchorRefs"]
        or requested_depth in {"exact", "sparse", "source", "evidence"}
    )
    if sparse_needed:
        selected.append(LANE_SPARSE_EXACT)
        reasons[LANE_SPARSE_EXACT] = "Structured required surfaces/facts, validation refs, or exact-anchor refs require sparse exact evidence."
    heavy_requested = bool(refs["heavySurfaceRefs"] or requested_depth in {"full", "heavy", "raw", "all"})
    limitation = ""
    omitted_refs: list[str] = []
    if heavy_requested:
        selected.append(LANE_DEFERRED_HEAVY)
        reasons[LANE_DEFERRED_HEAVY] = "Heavy surfaces are deferred unless explicitly opened with budget and authority proof."
        omitted_refs = refs["heavySurfaceRefs"] or ["full_history", "raw_logs", "full_inventory"]
        limitation = "Heavy context requested; P20 records deferred heavy refs and does not fabricate absent exact evidence."
    budget = budget_posture(item)
    if budget["posture"] == "over_hard_cap" and not limitation:
        limitation = "Budget posture is over hard cap; exact/heavy context must be narrowed or deferred instead of silently truncated."
    basis = {
        "turnId": coerce_text(item.get("turnId")),
        "cycleId": coerce_text(item.get("cycleId")),
        "requestedDepth": requested_depth or "compact",
        "refs": refs,
        "budget": budget,
        "selectedLanes": selected,
    }
    decision_hash = stable_hash(basis)
    return {
        "kind": "ContextAttentionDecision",
        "schemaVersion": CONTEXT_ATTENTION_SCHEMA_VERSION,
        "decisionId": f"ctxatt-{decision_hash}",
        "decisionHash": decision_hash,
        "createdAt": created_at,
        "turnId": basis["turnId"],
        "cycleId": basis["cycleId"],
        "requestedDepth": basis["requestedDepth"],
        "selectedLanes": selected,
        "laneReasons": reasons,
        "requiredSurfaceRefs": refs["requiredSurfaces"],
        "requiredFactRefs": refs["requiredFacts"],
        "validationRefs": refs["validationRefs"],
        "exactAnchorRefs": refs["exactAnchorRefs"],
        "sourceRefs": refs["sourceRefs"],
        "deferredHeavySurfaceRefs": omitted_refs,
        "omittedRefs": omitted_refs,
        "budgetPosture": budget,
        "limitationReason": limitation,
        "authority": "evidence_only",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "semanticOwner": False,
        "maySpeak": False,
        "mayCommit": False,
        "mayMutate": False,
        "activatesCfc": False,
        "activatesNeuralCfC": False,
        "activatesDreamer": False,
    }


def load_state(workspace: Path | str | None = None) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    state = read_json(root / CONTEXT_ATTENTION_STATE_REL)
    if state:
        return state
    return {
        "kind": "ContextAttentionState",
        "schemaVersion": CONTEXT_ATTENTION_SCHEMA_VERSION,
        "available": False,
        "latestDecisionId": "",
        "recentDecisions": [],
        "statePath": str(CONTEXT_ATTENTION_STATE_REL),
        "eventsPath": str(CONTEXT_ATTENTION_EVENTS_REL),
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }


def persist_context_attention_decision(workspace: Path | str | None, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    decision = compile_context_attention_decision(payload)
    state = load_state(root)
    recent = [item for item in as_list(state.get("recentDecisions")) if isinstance(item, dict)]
    summary = {
        "decisionId": decision["decisionId"],
        "turnId": decision.get("turnId"),
        "cycleId": decision.get("cycleId"),
        "selectedLanes": decision.get("selectedLanes"),
        "limitationReason": decision.get("limitationReason"),
        "createdAt": decision.get("createdAt"),
    }
    recent = [summary] + [item for item in recent if item.get("decisionId") != decision["decisionId"]]
    state = {
        "kind": "ContextAttentionState",
        "schemaVersion": CONTEXT_ATTENTION_SCHEMA_VERSION,
        "available": True,
        "latestDecisionId": decision["decisionId"],
        "latestDecision": decision,
        "recentDecisions": recent[:24],
        "statePath": str(CONTEXT_ATTENTION_STATE_REL),
        "eventsPath": str(CONTEXT_ATTENTION_EVENTS_REL),
        "lastUpdatedAt": decision["createdAt"],
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }
    write_json(root / CONTEXT_ATTENTION_STATE_REL, state)
    append_jsonl(root / CONTEXT_ATTENTION_EVENTS_REL, decision)
    return decision


def surface_fact(fact_id: str, summary: str, decision: dict[str, Any]) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "kind": "context_attention",
        "summary": compact_text(summary, 700),
        "sourceRef": str(CONTEXT_ATTENTION_STATE_REL),
        "confidence": 0.88,
        "authority": "evidence_only",
        "evidenceRefs": [decision.get("decisionId", "")],
    }


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    workspace = WORKSPACE_ROOT
    if isinstance(base_deck, dict):
        source_catalog = as_dict(base_deck.get("sourceCatalog"))
        if coerce_text(source_catalog.get("workspace")):
            workspace = Path(coerce_text(source_catalog.get("workspace")))
        elif coerce_text(base_deck.get("workspace")):
            workspace = Path(coerce_text(base_deck.get("workspace")))
    state = load_state(workspace)
    decision = as_dict(state.get("latestDecision"))
    facts: list[dict[str, Any]] = []
    if decision:
        facts = [
            surface_fact("context_attention:latest", f"Latest context decision selected lanes: {', '.join(as_list(decision.get('selectedLanes')))}.", decision),
            surface_fact("context_attention:boundary", AUTHORITY_BOUNDARY, decision),
        ]
        if coerce_text(decision.get("limitationReason")):
            facts.append(surface_fact("context_attention:limitation", decision.get("limitationReason"), decision))
    else:
        facts = [
            {
                "factId": "context_attention:latest",
                "kind": "limitation",
                "summary": "No context attention decision is available.",
                "sourceRef": str(CONTEXT_ATTENTION_STATE_REL),
                "confidence": 0.4,
                "authority": "evidence_only",
            }
        ]
    return {
        "surfaceId": "context_attention_surface",
        "available": bool(decision),
        "freshnessClass": "latest_state" if decision else "missing_state",
        "summary": "Compact context-depth decision evidence.",
        "facts": facts,
        "latestDecision": decision if decision else {},
        "omittedRefs": ["raw_prompts", "full_transcripts", "raw_logs", "full_heavy_surfaces"],
        "payloadSize": {"jsonChars": len(canonical_json(state))},
        "claimBoundary": AUTHORITY_BOUNDARY,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    parser.add_argument("--payload", default="")
    args = parser.parse_args()
    payload = json.loads(args.payload) if args.payload else {}
    result = persist_context_attention_decision(Path(args.workspace), payload)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
