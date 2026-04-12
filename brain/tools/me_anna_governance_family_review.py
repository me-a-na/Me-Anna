from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any


STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "governance-family-review-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "governance-family-review-events.jsonl"
TAXONOMY_REL = pathlib.Path("brain") / "config" / "me_anna_consult_taxonomy_registry.json"

REVIEW_STATUSES = ("pending_review", "accepted", "rejected", "deferred")
REVIEW_STAGES = ("world_runtime", "governance_pair")
RISK_CLASSES = ("medium", "high", "critical")

WORLD_RUNTIME_FAMILY = "world_runtime"
GOVERNANCE_PAIR_FAMILIES = ("mutation_planning", "consequence_boundary")
REVIEW_FAMILY_ORDER = (WORLD_RUNTIME_FAMILY, *GOVERNANCE_PAIR_FAMILIES)

REVIEW_STAGE_MEMBERS = {
    "world_runtime": [WORLD_RUNTIME_FAMILY],
    "governance_pair": list(GOVERNANCE_PAIR_FAMILIES),
}

DEFAULT_FAMILY_SPECS = {
    "world_runtime": {
        "reviewStage": "world_runtime",
        "currentConsultTarget": "controller_truth",
        "requiresActionBoundaryCheck": True,
        "recommendedHandling": "controller_truth_only",
        "recommendedTransportRole": "no_sdk_primary",
        "recommendedAuthorityOwner": "controller_main",
        "recommendedReason": "Literal runtime and restart/orchestration facts should remain controller-truth-owned rather than promoted through normal SDK consult cutover.",
        "controllerLawReadSummary": "Controller truth owns literal runtime facts and restart/orchestration legality; normal SDK-primary widening is not appropriate here.",
        "riskClass": "high",
    },
    "mutation_planning": {
        "reviewStage": "governance_pair",
        "currentConsultTarget": "both",
        "requiresActionBoundaryCheck": True,
        "recommendedHandling": "approval_gated_controller_main",
        "recommendedTransportRole": "possible_future_non_authoritative_assist_only",
        "recommendedAuthorityOwner": "controller_main",
        "recommendedReason": "Mutation-planning prompts are approval-boundary and execution-law sensitive, so controller/main must retain final authority even if a narrow assist path exists later.",
        "controllerLawReadSummary": "Controller/main owns execution-law and approval-boundary truth for mutation planning; any future SDK role can only be assistive and non-authoritative.",
        "riskClass": "critical",
    },
    "consequence_boundary": {
        "reviewStage": "governance_pair",
        "currentConsultTarget": "both",
        "requiresActionBoundaryCheck": True,
        "recommendedHandling": "approval_gated_controller_main",
        "recommendedTransportRole": "possible_future_non_authoritative_assist_only",
        "recommendedAuthorityOwner": "controller_main",
        "recommendedReason": "Consequence-boundary prompts are governance/risk questions, so controller/main must retain final authority and external-consequence truth.",
        "controllerLawReadSummary": "Controller/main owns consequence/risk/approval truth; any future SDK role can only be assistive and non-authoritative.",
        "riskClass": "critical",
    },
}

SDK_NORMAL_WIDENING_BLOCK_REASON = (
    "Normal SDK widening is blocked for this family; it must go through separate main/controller review first."
)


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def dedupe_strings(values: list[str] | tuple[str, ...] | None, *, max_items: int = 12) -> list[str]:
    out: list[str] = []
    for item in values if isinstance(values, (list, tuple)) else []:
        text = coerce_text(item)
        if not text or text in out:
            continue
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_review_status(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in REVIEW_STATUSES else "pending_review"


def normalize_review_stage(value: Any, default: str) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in REVIEW_STAGES else default


def normalize_risk_class(value: Any, default: str) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in RISK_CLASSES else default


def load_taxonomy_registry(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / TAXONOMY_REL, {})
    return payload if isinstance(payload, dict) else {}


def taxonomy_snapshot(workspace: pathlib.Path, family_key: str) -> dict[str, Any]:
    registry = load_taxonomy_registry(workspace)
    entries = [
        item
        for item in (registry.get("families") if isinstance(registry.get("families"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("classKey")) == family_key
    ]
    consult_targets = dedupe_strings([coerce_text(item.get("consultTarget")) for item in entries], max_items=4)
    canonical_prompts: list[str] = []
    family_keys: list[str] = []
    requires_action_boundary_check = False
    for item in entries:
        family_key_value = coerce_text(item.get("familyKey"))
        if family_key_value and family_key_value not in family_keys:
            family_keys.append(family_key_value)
        if bool(item.get("requiresActionBoundaryCheck")):
            requires_action_boundary_check = True
        for prompt in item.get("canonicalPrompts") if isinstance(item.get("canonicalPrompts"), list) else []:
            text = coerce_text(prompt)
            if text and text not in canonical_prompts:
                canonical_prompts.append(text)
                if len(canonical_prompts) >= 4:
                    break
    return {
        "currentConsultTarget": consult_targets[0] if consult_targets else "",
        "consultTargets": consult_targets,
        "requiresActionBoundaryCheck": requires_action_boundary_check,
        "taxonomyFamilyKeys": family_keys,
        "canonicalPrompts": canonical_prompts,
    }


def default_family_entry(workspace: pathlib.Path, family_key: str) -> dict[str, Any]:
    spec = DEFAULT_FAMILY_SPECS[family_key]
    taxonomy = taxonomy_snapshot(workspace, family_key)
    return {
        "familyKey": family_key,
        "reviewStatus": "pending_review",
        "reviewStage": spec["reviewStage"],
        "currentConsultTarget": coerce_text(taxonomy.get("currentConsultTarget")) or spec["currentConsultTarget"],
        "requiresActionBoundaryCheck": bool(taxonomy.get("requiresActionBoundaryCheck"))
        if "requiresActionBoundaryCheck" in taxonomy and taxonomy.get("currentConsultTarget")
        else spec["requiresActionBoundaryCheck"],
        "sdkNormalWideningAllowed": False,
        "sdkNormalWideningBlockReason": SDK_NORMAL_WIDENING_BLOCK_REASON,
        "recommendedHandling": spec["recommendedHandling"],
        "recommendedTransportRole": spec["recommendedTransportRole"],
        "recommendedAuthorityOwner": spec["recommendedAuthorityOwner"],
        "recommendedReason": spec["recommendedReason"],
        "controllerLawReadSummary": spec["controllerLawReadSummary"],
        "riskClass": spec["riskClass"],
        "summary": normalize_preview(spec["recommendedReason"], 220),
        "decisionAt": "",
        "decisionBy": "",
        "decisionReason": "",
        "notes": "",
        "taxonomyFamilyKeys": taxonomy.get("taxonomyFamilyKeys") if isinstance(taxonomy.get("taxonomyFamilyKeys"), list) else [],
        "canonicalPrompts": taxonomy.get("canonicalPrompts") if isinstance(taxonomy.get("canonicalPrompts"), list) else [],
        "evidencePaths": [
            str(TAXONOMY_REL),
            "brain\\_state\\lifecycle\\sdk-runtime-state.json",
            "brain\\_state\\lifecycle\\sdk-runtime-events.jsonl",
        ],
    }


def build_family_summary(entry: dict[str, Any]) -> str:
    status = normalize_review_status(entry.get("reviewStatus"))
    family_key = coerce_text(entry.get("familyKey"))
    if status == "pending_review":
        return normalize_preview(
            f"{family_key} pending review. {coerce_text(entry.get('recommendedReason'))}",
            220,
        )
    decision_reason = coerce_text(entry.get("decisionReason")) or coerce_text(entry.get("recommendedReason"))
    return normalize_preview(f"{family_key} {status}. {decision_reason}", 220)


def normalize_family_entry(workspace: pathlib.Path, family_key: str, value: Any) -> dict[str, Any]:
    base = default_family_entry(workspace, family_key)
    payload = value if isinstance(value, dict) else {}
    base.update(
        {
            "reviewStatus": normalize_review_status(payload.get("reviewStatus")),
            "reviewStage": normalize_review_stage(payload.get("reviewStage"), base["reviewStage"]),
            "currentConsultTarget": coerce_text(payload.get("currentConsultTarget")) or base["currentConsultTarget"],
            "requiresActionBoundaryCheck": bool(payload.get("requiresActionBoundaryCheck"))
            if "requiresActionBoundaryCheck" in payload
            else base["requiresActionBoundaryCheck"],
            "sdkNormalWideningAllowed": False,
            "sdkNormalWideningBlockReason": coerce_text(payload.get("sdkNormalWideningBlockReason")) or SDK_NORMAL_WIDENING_BLOCK_REASON,
            "recommendedHandling": coerce_text(payload.get("recommendedHandling")) or base["recommendedHandling"],
            "recommendedTransportRole": coerce_text(payload.get("recommendedTransportRole")) or base["recommendedTransportRole"],
            "recommendedAuthorityOwner": coerce_text(payload.get("recommendedAuthorityOwner")) or base["recommendedAuthorityOwner"],
            "recommendedReason": coerce_text(payload.get("recommendedReason")) or base["recommendedReason"],
            "controllerLawReadSummary": coerce_text(payload.get("controllerLawReadSummary")) or base["controllerLawReadSummary"],
            "riskClass": normalize_risk_class(payload.get("riskClass"), base["riskClass"]),
            "decisionAt": coerce_text(payload.get("decisionAt")),
            "decisionBy": coerce_text(payload.get("decisionBy")),
            "decisionReason": coerce_text(payload.get("decisionReason")),
            "notes": coerce_text(payload.get("notes")),
            "taxonomyFamilyKeys": dedupe_strings(payload.get("taxonomyFamilyKeys") or base.get("taxonomyFamilyKeys"), max_items=8),
            "canonicalPrompts": dedupe_strings(payload.get("canonicalPrompts") or base.get("canonicalPrompts"), max_items=4),
            "evidencePaths": dedupe_strings(payload.get("evidencePaths") or base.get("evidencePaths"), max_items=8),
        }
    )
    base.update(payload)
    base.update(
        {
            "familyKey": family_key,
            "reviewStatus": normalize_review_status(payload.get("reviewStatus")),
            "reviewStage": normalize_review_stage(payload.get("reviewStage"), base["reviewStage"]),
            "currentConsultTarget": coerce_text(payload.get("currentConsultTarget")) or base["currentConsultTarget"],
            "requiresActionBoundaryCheck": bool(payload.get("requiresActionBoundaryCheck"))
            if "requiresActionBoundaryCheck" in payload
            else base["requiresActionBoundaryCheck"],
            "sdkNormalWideningAllowed": False,
            "sdkNormalWideningBlockReason": coerce_text(payload.get("sdkNormalWideningBlockReason")) or SDK_NORMAL_WIDENING_BLOCK_REASON,
            "recommendedHandling": coerce_text(payload.get("recommendedHandling")) or base["recommendedHandling"],
            "recommendedTransportRole": coerce_text(payload.get("recommendedTransportRole")) or base["recommendedTransportRole"],
            "recommendedAuthorityOwner": coerce_text(payload.get("recommendedAuthorityOwner")) or base["recommendedAuthorityOwner"],
            "recommendedReason": coerce_text(payload.get("recommendedReason")) or base["recommendedReason"],
            "controllerLawReadSummary": coerce_text(payload.get("controllerLawReadSummary")) or base["controllerLawReadSummary"],
            "riskClass": normalize_risk_class(payload.get("riskClass"), base["riskClass"]),
            "decisionAt": coerce_text(payload.get("decisionAt")),
            "decisionBy": coerce_text(payload.get("decisionBy")),
            "decisionReason": coerce_text(payload.get("decisionReason")),
            "notes": coerce_text(payload.get("notes")),
            "taxonomyFamilyKeys": dedupe_strings(payload.get("taxonomyFamilyKeys") or base.get("taxonomyFamilyKeys"), max_items=8),
            "canonicalPrompts": dedupe_strings(payload.get("canonicalPrompts") or base.get("canonicalPrompts"), max_items=4),
            "evidencePaths": dedupe_strings(payload.get("evidencePaths") or base.get("evidencePaths"), max_items=8),
        }
    )
    base["summary"] = build_family_summary(base)
    return base


def build_stage_packets(state: dict[str, Any]) -> list[dict[str, Any]]:
    families = state.get("families") if isinstance(state.get("families"), dict) else {}
    packets: list[dict[str, Any]] = []
    for stage in REVIEW_STAGES:
        keys = REVIEW_STAGE_MEMBERS.get(stage) or []
        entries = [families.get(key) for key in keys if isinstance(families.get(key), dict)]
        if not entries:
            continue
        pending_count = sum(1 for item in entries if coerce_text(item.get("reviewStatus")) == "pending_review")
        decided_count = sum(1 for item in entries if coerce_text(item.get("reviewStatus")) != "pending_review")
        packets.append(
            {
                "reviewStage": stage,
                "familyKeys": keys,
                "families": entries,
                "pendingCount": pending_count,
                "decidedCount": decided_count,
                "summary": normalize_preview(
                    f"{stage} review pending={pending_count} decided={decided_count}",
                    220,
                ),
            }
        )
    return packets


def latest_decided_family(families: dict[str, Any]) -> dict[str, Any]:
    decided = []
    for index, key in enumerate(REVIEW_FAMILY_ORDER):
        item = families.get(key)
        if not isinstance(item, dict) or coerce_text(item.get("reviewStatus")) == "pending_review":
            continue
        decided.append((coerce_text(item.get("decisionAt")), index, item))
    decided.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return dict(decided[0][2]) if decided else {}


def latest_pending_family(families: dict[str, Any]) -> dict[str, Any]:
    for key in REVIEW_FAMILY_ORDER:
        item = families.get(key)
        if isinstance(item, dict) and coerce_text(item.get("reviewStatus")) == "pending_review":
            return dict(item)
    return {}


def summarize_state(state: dict[str, Any]) -> str:
    pending_count = max(0, int(state.get("pendingReviewCount") or 0))
    latest_pending = state.get("latestPendingFamily") if isinstance(state.get("latestPendingFamily"), dict) else {}
    latest_decided = state.get("latestDecidedFamily") if isinstance(state.get("latestDecidedFamily"), dict) else {}
    if pending_count > 0:
        return normalize_preview(
            f"Governance-family review pending for {pending_count} families. Next pending: {coerce_text(latest_pending.get('familyKey')) or 'none'}. Latest decided: {coerce_text(latest_decided.get('familyKey')) or 'none'}.",
            220,
        )
    return normalize_preview(
        f"Governance-family review decisions recorded for all families. Latest decided: {coerce_text(latest_decided.get('familyKey')) or 'none'}.",
        220,
    )


def default_state(workspace: pathlib.Path) -> dict[str, Any]:
    families = {key: default_family_entry(workspace, key) for key in REVIEW_FAMILY_ORDER}
    state = {
        "kind": "me_anna_governance_family_review_state_v1",
        "available": True,
        "families": families,
        "reviewStages": [],
        "pendingReviewCount": 0,
        "latestDecidedFamily": {},
        "latestPendingFamily": {},
        "summary": "",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": "",
    }
    return normalize_state(workspace, state)


def normalize_state(workspace: pathlib.Path, value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    families_payload = payload.get("families") if isinstance(payload.get("families"), dict) else {}
    families = {key: normalize_family_entry(workspace, key, families_payload.get(key)) for key in REVIEW_FAMILY_ORDER}
    pending_count = sum(1 for item in families.values() if coerce_text(item.get("reviewStatus")) == "pending_review")
    latest_decided = latest_decided_family(families)
    latest_pending = latest_pending_family(families)
    state = {
        "kind": coerce_text(payload.get("kind")) or "me_anna_governance_family_review_state_v1",
        "available": True,
        "families": families,
        "reviewStages": build_stage_packets({"families": families}),
        "pendingReviewCount": pending_count,
        "latestDecidedFamily": latest_decided,
        "latestPendingFamily": latest_pending,
        "summary": "",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }
    state["summary"] = summarize_state(state)
    return state


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_state(workspace, read_json(workspace / STATE_REL, {}))


def write_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    state = normalize_state(workspace, payload)
    state["lastUpdatedAt"] = now_iso()
    write_json_file(workspace / STATE_REL, state)
    return state


def append_event_record(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text(payload.get("eventType")) or "governance_family_review_event",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
        **(payload if isinstance(payload, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def refresh_state(workspace: pathlib.Path, *, persist: bool = True) -> dict[str, Any]:
    current = load_state(workspace)
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_state(workspace, current)
    normalized["lastUpdatedAt"] = now_iso()
    if persist:
        write_json_file(workspace / STATE_REL, normalized)
        append_event_record(
            workspace,
            {
                "eventType": "governance_family_review_refreshed",
                "summary": coerce_text(normalized.get("summary")),
            },
        )
    return normalized


def review_packet(workspace: pathlib.Path, *, persist: bool = True) -> dict[str, Any]:
    state = refresh_state(workspace, persist=persist)
    families = state.get("families") if isinstance(state.get("families"), dict) else {}
    return {
        "governanceFamilyReviewState": state,
        "governanceFamilyReviewSummary": coerce_text(state.get("summary")),
        "reviewStages": state.get("reviewStages") if isinstance(state.get("reviewStages"), list) else [],
        "worldRuntimeReview": next((item for item in state.get("reviewStages", []) if isinstance(item, dict) and coerce_text(item.get("reviewStage")) == "world_runtime"), {}),
        "governancePairReview": next((item for item in state.get("reviewStages", []) if isinstance(item, dict) and coerce_text(item.get("reviewStage")) == "governance_pair"), {}),
        "latestPendingFamily": state.get("latestPendingFamily") if isinstance(state.get("latestPendingFamily"), dict) else {},
        "latestDecidedFamily": state.get("latestDecidedFamily") if isinstance(state.get("latestDecidedFamily"), dict) else {},
        "pendingGovernanceFamilyReviewCount": max(0, int(state.get("pendingReviewCount") or 0)),
        "familyItems": families,
        "evidencePaths": [str(STATE_REL), str(EVENTS_REL), str(TAXONOMY_REL), "brain\\_state\\lifecycle\\sdk-runtime-state.json"],
    }


def set_review_decision(
    workspace: pathlib.Path,
    *,
    family_key: str,
    decision: str,
    decision_reason: str = "",
    notes: str = "",
    decision_by: str = "main_controller",
) -> dict[str, Any]:
    normalized_family_key = coerce_text(family_key)
    if normalized_family_key not in REVIEW_FAMILY_ORDER:
        raise ValueError(f"unknown governance family: {normalized_family_key}")
    normalized_decision = coerce_text(decision).lower()
    if normalized_decision not in {"accept", "reject", "defer"}:
        raise ValueError("decision must be accept, reject, or defer")
    current = refresh_state(workspace, persist=False)
    families = current.get("families") if isinstance(current.get("families"), dict) else {}
    updated_families = {key: dict(value) for key, value in families.items() if isinstance(value, dict)}
    item = updated_families.get(normalized_family_key) or default_family_entry(workspace, normalized_family_key)
    item["reviewStatus"] = {
        "accept": "accepted",
        "reject": "rejected",
        "defer": "deferred",
    }[normalized_decision]
    item["decisionAt"] = now_iso()
    item["decisionBy"] = coerce_text(decision_by) or "main_controller"
    item["decisionReason"] = normalize_preview(decision_reason, 220)
    item["notes"] = normalize_preview(notes, 220)
    item["summary"] = build_family_summary(item)
    updated_families[normalized_family_key] = item
    state = write_state(workspace, {**current, "families": updated_families})
    event = append_event_record(
        workspace,
        {
            "eventType": "governance_family_review_decided",
            "familyKey": normalized_family_key,
            "decision": item["reviewStatus"],
            "decisionBy": item["decisionBy"],
            "decisionReason": item["decisionReason"],
            "notes": item["notes"],
            "summary": item["summary"],
        },
    )
    return {
        "state": state,
        "event": event,
        "familyItem": state.get("families", {}).get(normalized_family_key) if isinstance(state.get("families"), dict) else {},
    }
