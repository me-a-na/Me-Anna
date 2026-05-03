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

import me_anna_context_attention
import me_anna_operator_evolution_contract


IMAGINARIUM_STATE_REL = Path("brain") / "_state" / "lifecycle" / "imaginarium-mode-state.json"
IMAGINARIUM_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "imaginarium-mode-events.jsonl"
TRACE_KINDS = ("seed", "scene", "critique", "finding", "proposal")
PROPOSAL_ACTIONS = {
    "discard",
    "keep_internal",
    "ask_operator",
    "evaluate",
    "propose_memory",
    "propose_doctrine",
    "propose_code",
    "propose_action",
    "defer",
}
ACTION_REQUIRING_DISPOSITIONS = {"evaluate", "ask_operator", "propose_memory", "propose_doctrine", "propose_code", "propose_action", "defer"}
AUTHORITY_BOUNDARY = (
    "Imaginarium mode is Main/CTL-owned internal evidence. It cannot speak, "
    "commit memory/doctrine/code, schedule, execute browser/GitHub/external "
    "actions, or widen authority."
)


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


def normalize_contributors(value: Any) -> list[dict[str, Any]]:
    raw_items = value if isinstance(value, list) else []
    out: list[dict[str, Any]] = []
    allowed_roles = {
        "dream",
        "backvoice",
        "reflection",
        "11d",
        "temporal_cfc",
        "memory",
        "self_graph",
        "external_reference",
        "browser_action_outcome",
        "main_ctl",
    }
    for item in raw_items:
        if isinstance(item, dict):
            role = coerce_text(item.get("role") or item.get("organ") or item.get("contributor"))
            summary = normalize_preview(item.get("summary") or item.get("contribution"), 420)
            refs = coerce_string_list(item.get("refs") or item.get("sourceRefs"), max_items=8)
        else:
            role = coerce_text(item)
            summary = ""
            refs = []
        if role not in allowed_roles:
            role = "main_ctl" if not role else role
        contribution = {
            "role": role,
            "summary": summary or f"{role} contributed bounded internal evidence.",
            "sourceRefs": refs,
            "authority": "contributor_evidence_only",
            "maySpeak": False,
            "mayCommit": False,
            "mayMutate": False,
        }
        if contribution not in out:
            out.append(contribution)
        if len(out) >= 12:
            break
    if not out:
        out.append(
            {
                "role": "main_ctl",
                "summary": "Main/CTL owns this internal mode cycle and reviews contributor material.",
                "sourceRefs": [],
                "authority": "mode_owner_evidence_only",
                "maySpeak": False,
                "mayCommit": False,
                "mayMutate": False,
            }
        )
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
        "contributors": normalize_contributors(payload.get("contributors")),
        "authority": "evidence_only",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "semanticOwner": False,
        "maySpeak": False,
        "mayCommit": False,
        "mayMutate": False,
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
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "semanticOwner": False,
        "maySpeak": False,
        "mayCommit": False,
        "mayMutate": False,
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
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "semanticOwner": False,
        "maySpeak": False,
        "mayCommit": False,
        "mayMutate": False,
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
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "semanticOwner": False,
        "maySpeak": False,
        "mayCommit": False,
        "mayMutate": False,
        "createdAt": created_at,
    }


def build_proposal(finding: dict[str, Any], payload: dict[str, Any], created_at: str) -> dict[str, Any]:
    action = coerce_text(payload.get("proposalAction") or payload.get("action")) or "keep_internal"
    if action == "schedule_review":
        action = "defer"
    if action not in PROPOSAL_ACTIONS:
        action = "keep_internal"
    return {
        "kind": "ImaginariumProposal",
        "traceKind": "proposal",
        "traceId": trace_id("proposal", "|".join([finding.get("traceId", ""), action, created_at])),
        "findingId": finding.get("traceId"),
        "proposalAction": action,
        "proposalSummary": normalize_preview(payload.get("proposalSummary") or finding.get("reflectionSummary"), 1000),
        "requiresMainCtlCommit": action in ACTION_REQUIRING_DISPOSITIONS,
        "requiresP19Contract": action in {"evaluate", "propose_memory", "propose_doctrine", "propose_code", "propose_action", "defer"},
        "requiresP18Decision": action in {"propose_memory", "propose_doctrine", "propose_code", "propose_action"},
        "allowedDirectMutation": False,
        "authority": "evidence_only",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "semanticOwner": False,
        "maySpeak": False,
        "mayCommit": False,
        "mayMutate": False,
        "createdAt": created_at,
    }


def load_state(workspace: Path) -> dict[str, Any]:
    state = read_json(workspace / IMAGINARIUM_STATE_REL, {})
    return state if isinstance(state, dict) else {}


def build_context_attention_payload(item: dict[str, Any], seed: dict[str, Any]) -> dict[str, Any]:
    context = item.get("contextAttention") if isinstance(item.get("contextAttention"), dict) else {}
    if not context:
        context = {}
    return {
        "cycleId": seed.get("traceId"),
        "turnId": item.get("turnId"),
        "requestedDepth": context.get("requestedDepth") or item.get("requestedDepth") or "compact",
        "requiredSurfaces": context.get("requiredSurfaces") or item.get("requiredSurfaces") or seed.get("linkedSurfaces"),
        "requiredFacts": context.get("requiredFacts") or item.get("requiredFacts"),
        "validationRefs": context.get("validationRefs") or item.get("validationRefs"),
        "exactAnchorRefs": context.get("exactAnchorRefs") or item.get("exactAnchorRefs"),
        "sourceRefs": context.get("sourceRefs") or item.get("sourceRefs") or seed.get("linkedSurfaces"),
        "heavySurfaceRefs": context.get("heavySurfaceRefs") or item.get("heavySurfaceRefs"),
        "budget": context.get("budget") or item.get("budget") or {},
    }


def maybe_create_p19_contract(workspace: Path, proposal: dict[str, Any], finding: dict[str, Any], seed: dict[str, Any], context_decision: dict[str, Any]) -> dict[str, Any]:
    if not proposal.get("requiresP19Contract"):
        return {
            "status": "SKIP",
            "reason": "proposal_disposition_does_not_require_p19_contract",
            "authority": "handoff_only",
        }
    contract = me_anna_operator_evolution_contract.create_contract(
        workspace,
        operator_request_refs=[proposal.get("traceId"), seed.get("traceId")],
        hypothesis=proposal.get("proposalSummary") or finding.get("reflectionSummary") or "Review Imaginarium proposal.",
        experiment_kind="imaginarium_seed_review",
        target_refs={
            "owners": ["imaginarium_mode", "main_ctl"],
            "surfaces": ["imaginarium_trace_surface"],
            "sourceRefs": [seed.get("traceId"), finding.get("traceId"), proposal.get("traceId"), context_decision.get("decisionId")],
        },
        approval_state="none",
        allowed_actions=["discard", "keep_internal", "ask_operator", "evaluate", "propose_only"],
        forbidden_actions=[
            "no_direct_mutation_by_imaginarium",
            "no_direct_speech_by_imaginarium",
            "no_memory_or_doctrine_write_by_imaginarium",
            "no_browser_github_external_action_by_imaginarium",
            "no_prompt_word_semantic_ownership",
        ],
        source_refs=[f"imaginarium_proposal:{proposal.get('traceId')}", f"context_attention:{context_decision.get('decisionId')}"],
        rollback_plan="No mutation is executed by this handoff; discard the contract if the proposal is rejected.",
    )
    return {
        "status": "PASS",
        "reason": "p19_contract_recorded_for_imaginarium_proposal",
        "contractId": contract.get("contractId"),
        "contractStatus": contract.get("status"),
        "contractRef": f"operator_evolution_contract:{contract.get('contractId')}",
        "authority": "handoff_only",
        "executedMutation": False,
    }


def run_cycle(workspace: Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    created_at = now_iso()
    seed = normalize_seed(item.get("seed") if isinstance(item.get("seed"), dict) else item, created_at)
    context_decision = me_anna_context_attention.persist_context_attention_decision(workspace, build_context_attention_payload(item, seed))
    scene = build_scene(seed, item.get("scene") if isinstance(item.get("scene"), dict) else item, created_at)
    critique = build_critique(scene, item.get("critique") if isinstance(item.get("critique"), dict) else item, created_at)
    finding = build_finding(scene, critique, item.get("finding") if isinstance(item.get("finding"), dict) else item, created_at)
    proposal = build_proposal(finding, item.get("proposal") if isinstance(item.get("proposal"), dict) else item, created_at)
    proposal["contextAttentionDecisionId"] = context_decision.get("decisionId")
    proposal["contextAttentionRefs"] = [context_decision.get("decisionId")]
    p21_temporal_prior = {
            "recurrenceKey": seed.get("source") or seed.get("traceId"),
            "salience": round(max(float(seed.get("curiosityScore") or 0.0), float(seed.get("boredomPressure") or 0.0)), 3),
            "curiosityPressure": seed.get("curiosityScore"),
            "boredomExplorationPressure": seed.get("boredomPressure"),
            "timingFreshnessRef": created_at,
            "unresolvedInterestRefs": [finding.get("traceId")],
    }
    proposal["futureBacktraceSlots"] = {
        "p21TemporalPrior": p21_temporal_prior,
        "p21Cfc": p21_temporal_prior,
        "p22Hermes": {
            "contributorSourceRefs": [ref for contributor in seed.get("contributors", []) for ref in contributor.get("sourceRefs", [])],
            "allowedScope": "evidence_only_until_p19_p18_approval",
            "proofNeeds": ["p19_contract", "p18_decision_before_mutation"],
            "rollbackHint": "discard_trace_or_reject_contract_no_mutation_to_rollback",
        },
        "p23DreamerLite": {
            "candidateStateRefs": [seed.get("traceId"), context_decision.get("decisionId")],
            "candidateAction": proposal.get("proposalAction"),
            "predictedDisposition": proposal.get("proposalAction"),
            "runsRollout": False,
        },
        "p24DreamerV3": {
            "tupleRefs": [seed.get("traceId"), finding.get("traceId"), proposal.get("traceId")],
            "activatesLearnedWorldModel": False,
            "policyTrainingActive": False,
        },
    }
    p19_handoff = maybe_create_p19_contract(workspace, proposal, finding, seed, context_decision)
    proposal["p19Handoff"] = p19_handoff
    traces = [seed, scene, critique, finding, proposal]
    for trace in traces:
        append_jsonl(workspace / IMAGINARIUM_EVENTS_REL, trace)
    state = {
        "kind": "me_anna_imaginarium_mode_state_v1",
        "available": True,
        "modeOwner": "main_ctl",
        "notAnOrgan": True,
        "authority": "evidence_only",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "latestTraceIds": [coerce_text(trace.get("traceId")) for trace in traces],
        "latestSeed": seed,
        "latestProposal": proposal,
        "latestContextAttentionDecision": context_decision,
        "latestP19Handoff": p19_handoff,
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
        "contextAttentionDecision": context_decision,
        "p19Handoff": p19_handoff,
        "mutatedDurableTruth": False,
        "spokeDirectly": False,
        "evidencePaths": [str(IMAGINARIUM_STATE_REL), str(IMAGINARIUM_EVENTS_REL)],
    }


def surface_fact(fact_id: str, summary: str, state: dict[str, Any]) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "kind": "imaginarium_trace",
        "summary": normalize_preview(summary, 700),
        "sourceRef": str(IMAGINARIUM_STATE_REL),
        "confidence": 0.86,
        "authority": "evidence_only",
        "evidenceRefs": coerce_string_list(state.get("latestTraceIds"), max_items=8),
    }


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    workspace = Path(coerce_text((base_deck or {}).get("workspace") if isinstance(base_deck, dict) else "")) if isinstance(base_deck, dict) and coerce_text(base_deck.get("workspace")) else Path(__file__).resolve().parents[2]
    source_catalog = (base_deck or {}).get("sourceCatalog") if isinstance(base_deck, dict) and isinstance((base_deck or {}).get("sourceCatalog"), dict) else {}
    if coerce_text(source_catalog.get("workspace")):
        workspace = Path(coerce_text(source_catalog.get("workspace")))
    state = load_state(workspace)
    proposal = state.get("latestProposal") if isinstance(state.get("latestProposal"), dict) else {}
    seed = state.get("latestSeed") if isinstance(state.get("latestSeed"), dict) else {}
    facts: list[dict[str, Any]]
    if state:
        facts = [
            surface_fact("imaginarium_trace:latest", state.get("summary") or "Latest Imaginarium trace is available.", state),
            surface_fact("imaginarium_trace:authority_boundary", AUTHORITY_BOUNDARY, state),
            surface_fact("imaginarium_trace:proposal", f"Latest proposal action={proposal.get('proposalAction') or 'unknown'} requiresP19={proposal.get('requiresP19Contract') is True}; directMutation=false.", state),
            surface_fact("imaginarium_trace:context_attention", f"Context decision={coerce_text((state.get('latestContextAttentionDecision') or {}).get('decisionId')) or 'none'} lanes={', '.join((state.get('latestContextAttentionDecision') or {}).get('selectedLanes', [])) if isinstance(state.get('latestContextAttentionDecision'), dict) else 'none'}.", state),
        ]
    else:
        facts = [
            {
                "factId": "imaginarium_trace:latest",
                "kind": "limitation",
                "summary": "No Imaginarium trace state is available.",
                "sourceRef": str(IMAGINARIUM_STATE_REL),
                "confidence": 0.4,
                "authority": "evidence_only",
            }
        ]
    return {
        "surfaceId": "imaginarium_trace_surface",
        "available": bool(state),
        "freshnessClass": "latest_state" if state else "missing_state",
        "sourceStateRefs": [str(IMAGINARIUM_STATE_REL), str(IMAGINARIUM_EVENTS_REL)],
        "summary": state.get("summary") if state else "No Imaginarium trace has been recorded.",
        "facts": facts,
        "latestTraceIds": state.get("latestTraceIds", []) if state else [],
        "latestSeedSummary": seed.get("whyNow", "") if seed else "",
        "latestProposal": {
            "traceId": proposal.get("traceId"),
            "proposalAction": proposal.get("proposalAction"),
            "requiresP19Contract": proposal.get("requiresP19Contract"),
            "requiresP18Decision": proposal.get("requiresP18Decision"),
            "p19Handoff": proposal.get("p19Handoff"),
            "allowedDirectMutation": False,
        } if proposal else {},
        "omittedRefs": ["raw_scene_text", "full_prompts", "full_transcripts", "raw_logs"],
        "payloadSize": {"jsonChars": len(json.dumps(state, ensure_ascii=False, sort_keys=True))},
        "claimBoundary": AUTHORITY_BOUNDARY,
    }
