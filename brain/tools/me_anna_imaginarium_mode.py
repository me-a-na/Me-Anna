"""Main/CTL-owned Imaginarium mode traces for ME-ANNA.

This is not a new organ or speaker. It records bounded internal idea-formation
traces so Main/CTL can later decide whether to discard, keep internal, ask the
operator, or route a normal write/proposal through existing controls.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json


IMAGINARIUM_STATE_REL = Path("brain") / "_state" / "lifecycle" / "imaginarium-mode-state.json"
IMAGINARIUM_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "imaginarium-mode-events.jsonl"
TRACE_KINDS = ("seed", "scene", "critique", "finding", "proposal")
PROPOSAL_ACTIONS = {"discard", "keep_internal", "ask_operator", "propose_memory", "propose_doctrine", "propose_code", "schedule_review"}


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_preview(value: Any, max_chars: int = 520) -> str:
    text = coerce_text(value)
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 3)].rstrip() + "..."


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True), encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + "\n")


def coerce_string_list(value: Any, max_items: int = 16) -> list[str]:
    out: list[str] = []
    for item in value if isinstance(value, list) else []:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def trace_id(kind: str, seed: str) -> str:
    digest = hashlib.sha1(seed.encode("utf-8", errors="replace")).hexdigest()[:12]
    return f"imag-{kind}-{digest}"


def normalize_seed(payload: dict[str, Any], created_at: str) -> dict[str, Any]:
    source = coerce_text(payload.get("source")) or "idle"
    why_now = normalize_preview(payload.get("whyNow") or payload.get("why_now") or payload.get("summary"), 520)
    linked_surfaces = coerce_string_list(payload.get("linkedSurfaces") or payload.get("linked_surfaces"), max_items=12)
    curiosity = max(0.0, min(1.0, float(payload.get("curiosityScore") or payload.get("curiosity_score") or 0.0)))
    boredom = max(0.0, min(1.0, float(payload.get("boredomPressure") or payload.get("boredom_pressure") or 0.0)))
    risk_class = coerce_text(payload.get("riskClass") or payload.get("risk_class")) or "low"
    return {
        "kind": "ImaginariumSeed",
        "traceKind": "seed",
        "traceId": trace_id("seed", "|".join([source, why_now, created_at])),
        "source": source,
        "whyNow": why_now,
        "linkedSurfaces": linked_surfaces,
        "curiosityScore": curiosity,
        "boredomPressure": boredom,
        "riskClass": risk_class,
        "authority": "evidence_only",
        "createdAt": created_at,
    }


def build_scene(seed: dict[str, Any], payload: dict[str, Any], created_at: str) -> dict[str, Any]:
    scene_text = normalize_preview(payload.get("scene") or payload.get("generatedPossibility") or seed.get("whyNow"), 1000)
    if not scene_text:
        scene_text = "Explore the unresolved seed without committing it as truth."
    return {
        "kind": "ImaginariumScene",
        "traceKind": "scene",
        "traceId": trace_id("scene", "|".join([seed.get("traceId", ""), scene_text, created_at])),
        "seedId": seed.get("traceId"),
        "generatedPossibility": scene_text,
        "selfDomain": coerce_text(payload.get("selfDomain") or payload.get("self_domain")) or "unknown",
        "supportingRefs": coerce_string_list(payload.get("supportingRefs") or payload.get("supporting_refs"), max_items=12),
        "speculativeBoundary": "Speculative internal mode output; not truth, memory, doctrine, code, action, or visible speech.",
        "authority": "evidence_only",
        "createdAt": created_at,
    }


def build_critique(scene: dict[str, Any], payload: dict[str, Any], created_at: str) -> dict[str, Any]:
    critique = normalize_preview(payload.get("critique") or payload.get("backvoiceCritique"), 1000)
    if not critique:
        critique = "Backvoice-style critique pending; keep as internal speculation until Main/CTL reviews evidence and authority."
    risk_text = " ".join([critique, coerce_text(scene.get("speculativeBoundary"))]).lower()
    provenance_risk = "medium" if "unproven" in risk_text or "speculative" in risk_text else "low"
    return {
        "kind": "ImaginariumCritique",
        "traceKind": "critique",
        "traceId": trace_id("critique", "|".join([scene.get("traceId", ""), critique, created_at])),
        "sceneId": scene.get("traceId"),
        "backvoiceCritique": critique,
        "coherenceScore": max(0.0, min(1.0, float(payload.get("coherenceScore") or 0.5))),
        "hallucinationRisk": coerce_text(payload.get("hallucinationRisk")) or provenance_risk,
        "authorityRisk": "blocked_from_direct_commit",
        "authority": "evidence_only",
        "createdAt": created_at,
    }


def build_finding(scene: dict[str, Any], critique: dict[str, Any], payload: dict[str, Any], created_at: str) -> dict[str, Any]:
    learned = normalize_preview(payload.get("whatWasLearned") or payload.get("finding") or scene.get("generatedPossibility"), 1000)
    if not learned:
        learned = "No durable finding yet."
    return {
        "kind": "ImaginariumFinding",
        "traceKind": "finding",
        "traceId": trace_id("finding", "|".join([scene.get("traceId", ""), critique.get("traceId", ""), learned, created_at])),
        "sceneId": scene.get("traceId"),
        "critiqueId": critique.get("traceId"),
        "reflectionSummary": learned,
        "evidenceRefs": coerce_string_list(payload.get("evidenceRefs") or payload.get("supportingRefs"), max_items=12),
        "unprovenBoundary": "Finding is internal and uncommitted until Main/CTL routes it through an approved write/proposal path.",
        "authority": "evidence_only",
        "createdAt": created_at,
    }


def build_proposal(finding: dict[str, Any], payload: dict[str, Any], created_at: str) -> dict[str, Any]:
    action = coerce_text(payload.get("proposalAction") or payload.get("action")) or "keep_internal"
    if action not in PROPOSAL_ACTIONS:
        action = "keep_internal"
    return {
        "kind": "ImaginariumProposal",
        "traceKind": "proposal",
        "traceId": trace_id("proposal", "|".join([finding.get("traceId", ""), action, created_at])),
        "findingId": finding.get("traceId"),
        "proposalAction": action,
        "proposalSummary": normalize_preview(payload.get("proposalSummary") or finding.get("reflectionSummary"), 1000),
        "requiresMainCtlCommit": action not in {"discard", "keep_internal"},
        "allowedDirectMutation": False,
        "authority": "evidence_only",
        "createdAt": created_at,
    }


def load_state(workspace: Path) -> dict[str, Any]:
    state = read_json(workspace / IMAGINARIUM_STATE_REL, {})
    return state if isinstance(state, dict) else {}


def run_cycle(workspace: Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    created_at = now_iso()
    seed = normalize_seed(item.get("seed") if isinstance(item.get("seed"), dict) else item, created_at)
    scene = build_scene(seed, item.get("scene") if isinstance(item.get("scene"), dict) else item, created_at)
    critique = build_critique(scene, item.get("critique") if isinstance(item.get("critique"), dict) else item, created_at)
    finding = build_finding(scene, critique, item.get("finding") if isinstance(item.get("finding"), dict) else item, created_at)
    proposal = build_proposal(finding, item.get("proposal") if isinstance(item.get("proposal"), dict) else item, created_at)
    traces = [seed, scene, critique, finding, proposal]
    for trace in traces:
        append_jsonl(workspace / IMAGINARIUM_EVENTS_REL, trace)
    state = {
        "kind": "me_anna_imaginarium_mode_state_v1",
        "available": True,
        "modeOwner": "main_ctl",
        "notAnOrgan": True,
        "authority": "evidence_only",
        "latestTraceIds": [coerce_text(trace.get("traceId")) for trace in traces],
        "latestSeed": seed,
        "latestProposal": proposal,
        "summary": normalize_preview(f"Imaginarium mode produced internal {proposal['proposalAction']} proposal from seed {seed['source']}.", 320),
        "statePath": str(IMAGINARIUM_STATE_REL),
        "eventsPath": str(IMAGINARIUM_EVENTS_REL),
        "lastUpdatedAt": created_at,
    }
    write_json(workspace / IMAGINARIUM_STATE_REL, state)
    return {
        "status": "PASS",
        "reason": "imaginarium mode trace recorded",
        "imaginariumModeState": state,
        "traces": traces,
        "mutatedDurableTruth": False,
        "spokeDirectly": False,
        "evidencePaths": [str(IMAGINARIUM_STATE_REL), str(IMAGINARIUM_EVENTS_REL)],
    }
