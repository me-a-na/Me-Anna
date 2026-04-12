from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any

import me_anna_governance_family_review


STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "governance-family-assist-review-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "governance-family-assist-review-events.jsonl"
TAXONOMY_REL = pathlib.Path("brain") / "config" / "me_anna_consult_taxonomy_registry.json"

ASSIST_REVIEW_STATUSES = ("pending_review", "no_assist_path", "future_candidate", "approved_for_spec")
ASSIST_REVIEW_FAMILY_ORDER = (
    "world_runtime",
    "mutation_planning",
    "consequence_boundary",
)

DEFAULT_FAMILY_SPECS = {
    "world_runtime": {
        "defaultStatus": "no_assist_path",
        "authorityOwner": "controller_main",
        "allowedAssistRole": "none",
        "forbiddenAssistRole": "Any SDK/backvoice assist on literal runtime, restart, orchestration, or delivery truth.",
        "candidateScope": "No assist path. Runtime/restart/orchestration truth remains controller-truth-only.",
        "defaultDecisionReason": "Literal runtime and restart/orchestration truth stays controller-truth-only, so no SDK/backvoice assist lane is admissible here.",
    },
    "mutation_planning": {
        "defaultStatus": "future_candidate",
        "authorityOwner": "controller_main",
        "allowedAssistRole": "Non-authoritative critique or synthesis of a mutation plan already drafted or owned by main/controller.",
        "forbiddenAssistRole": "Executable mutation authority, approval substitution, autonomous planning ownership, or final implementation authorization.",
        "candidateScope": "Only critique/checklist/synthesis assist on an already-controller-owned plan; never the authority owner.",
        "defaultDecisionReason": "Mutation planning may later justify a narrow critique/synthesis assist lane, but only in a non-authoritative role under controller/main ownership.",
    },
    "consequence_boundary": {
        "defaultStatus": "future_candidate",
        "authorityOwner": "controller_main",
        "allowedAssistRole": "Non-authoritative risk critique or checklisting of a proposal already drafted or owned by main/controller.",
        "forbiddenAssistRole": "Consequence adjudication, approval truth, final action-boundary decisions, or authority substitution.",
        "candidateScope": "Only critique/checklist assist on already-controller-owned consequence questions; never final consequence law.",
        "defaultDecisionReason": "Consequence-boundary questions may later justify a narrow risk-critique assist lane, but only in a non-authoritative role under controller/main ownership.",
    },
}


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


def normalize_assist_review_status(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in ASSIST_REVIEW_STATUSES else "pending_review"


def current_governance_item(workspace: pathlib.Path, family_key: str) -> dict[str, Any]:
    state = me_anna_governance_family_review.load_state(workspace)
    families = state.get("families") if isinstance(state.get("families"), dict) else {}
    item = families.get(family_key)
    return dict(item) if isinstance(item, dict) else {}


def current_governance_verdict_text(item: dict[str, Any]) -> str:
    review_status = coerce_text(item.get("reviewStatus")) or "unknown"
    handling = coerce_text(item.get("recommendedHandling"))
    if handling:
        return f"{review_status}: {handling}"
    return review_status


def default_family_entry(workspace: pathlib.Path, family_key: str) -> dict[str, Any]:
    spec = DEFAULT_FAMILY_SPECS[family_key]
    governance_item = current_governance_item(workspace, family_key)
    return {
        "familyKey": family_key,
        "assistReviewStatus": "pending_review",
        "currentGovernanceVerdict": current_governance_verdict_text(governance_item),
        "currentConsultTarget": coerce_text(governance_item.get("currentConsultTarget")),
        "authorityOwner": coerce_text(governance_item.get("recommendedAuthorityOwner")) or spec["authorityOwner"],
        "allowedAssistRole": spec["allowedAssistRole"],
        "forbiddenAssistRole": spec["forbiddenAssistRole"],
        "candidateScope": spec["candidateScope"],
        "decisionAt": "",
        "decisionBy": "",
        "decisionReason": "",
        "summary": normalize_preview(spec["defaultDecisionReason"], 220),
        "evidencePaths": dedupe_strings(
            [
                str(STATE_REL),
                str(EVENTS_REL),
                str(me_anna_governance_family_review.STATE_REL),
                str(me_anna_governance_family_review.EVENTS_REL),
                str(TAXONOMY_REL),
                "brain\\_state\\lifecycle\\sdk-runtime-state.json",
            ],
            max_items=8,
        ),
    }


def build_family_summary(entry: dict[str, Any]) -> str:
    family_key = coerce_text(entry.get("familyKey"))
    status = normalize_assist_review_status(entry.get("assistReviewStatus"))
    if status == "pending_review":
        return normalize_preview(
            f"{family_key} assist review pending. Candidate scope: {coerce_text(entry.get('candidateScope'))}",
            220,
        )
    decision_reason = coerce_text(entry.get("decisionReason"))
    return normalize_preview(f"{family_key} {status}. {decision_reason}", 220)


def normalize_family_entry(workspace: pathlib.Path, family_key: str, value: Any) -> dict[str, Any]:
    base = default_family_entry(workspace, family_key)
    payload = value if isinstance(value, dict) else {}
    governance_item = current_governance_item(workspace, family_key)
    base.update(
        {
            "assistReviewStatus": normalize_assist_review_status(payload.get("assistReviewStatus")),
            "currentGovernanceVerdict": coerce_text(payload.get("currentGovernanceVerdict"))
            or current_governance_verdict_text(governance_item),
            "currentConsultTarget": coerce_text(payload.get("currentConsultTarget"))
            or coerce_text(governance_item.get("currentConsultTarget"))
            or base["currentConsultTarget"],
            "authorityOwner": coerce_text(payload.get("authorityOwner"))
            or coerce_text(governance_item.get("recommendedAuthorityOwner"))
            or base["authorityOwner"],
            "allowedAssistRole": coerce_text(payload.get("allowedAssistRole")) or base["allowedAssistRole"],
            "forbiddenAssistRole": coerce_text(payload.get("forbiddenAssistRole")) or base["forbiddenAssistRole"],
            "candidateScope": coerce_text(payload.get("candidateScope")) or base["candidateScope"],
            "decisionAt": coerce_text(payload.get("decisionAt")),
            "decisionBy": coerce_text(payload.get("decisionBy")),
            "decisionReason": coerce_text(payload.get("decisionReason")),
            "evidencePaths": dedupe_strings(payload.get("evidencePaths") or base.get("evidencePaths"), max_items=8),
        }
    )
    base["summary"] = build_family_summary(base)
    return base


def build_stage_packets(state: dict[str, Any]) -> list[dict[str, Any]]:
    families = state.get("families") if isinstance(state.get("families"), dict) else {}
    packets: list[dict[str, Any]] = []
    for family_key in ASSIST_REVIEW_FAMILY_ORDER:
        item = families.get(family_key)
        if not isinstance(item, dict):
            continue
        pending_count = 1 if coerce_text(item.get("assistReviewStatus")) == "pending_review" else 0
        packets.append(
            {
                "reviewStage": family_key,
                "familyKeys": [family_key],
                "families": [item],
                "pendingCount": pending_count,
                "decidedCount": 0 if pending_count else 1,
                "summary": normalize_preview(
                    f"{family_key} assist review pending={pending_count} decided={0 if pending_count else 1}",
                    220,
                ),
            }
        )
    return packets


def latest_decided_family(families: dict[str, Any]) -> dict[str, Any]:
    decided: list[tuple[str, int, dict[str, Any]]] = []
    for index, family_key in enumerate(ASSIST_REVIEW_FAMILY_ORDER):
        item = families.get(family_key)
        if not isinstance(item, dict) or coerce_text(item.get("assistReviewStatus")) == "pending_review":
            continue
        decided.append((coerce_text(item.get("decisionAt")), index, item))
    decided.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return dict(decided[0][2]) if decided else {}


def latest_pending_family(families: dict[str, Any]) -> dict[str, Any]:
    for family_key in ASSIST_REVIEW_FAMILY_ORDER:
        item = families.get(family_key)
        if isinstance(item, dict) and coerce_text(item.get("assistReviewStatus")) == "pending_review":
            return dict(item)
    return {}


def summarize_state(state: dict[str, Any]) -> str:
    pending_count = max(0, int(state.get("pendingReviewCount") or 0))
    latest_decided = state.get("latestDecidedFamily") if isinstance(state.get("latestDecidedFamily"), dict) else {}
    latest_pending = state.get("latestPendingFamily") if isinstance(state.get("latestPendingFamily"), dict) else {}
    if pending_count > 0:
        return normalize_preview(
            f"Governance-family assist review pending for {pending_count} families. Next pending: {coerce_text(latest_pending.get('familyKey')) or 'none'}. Latest decided: {coerce_text(latest_decided.get('familyKey')) or 'none'}.",
            220,
        )
    return normalize_preview(
        f"Governance-family assist verdicts recorded for all families. Latest decided: {coerce_text(latest_decided.get('familyKey')) or 'none'}.",
        220,
    )


def default_state(workspace: pathlib.Path) -> dict[str, Any]:
    families = {family_key: default_family_entry(workspace, family_key) for family_key in ASSIST_REVIEW_FAMILY_ORDER}
    return normalize_state(
        workspace,
        {
            "kind": "me_anna_governance_family_assist_review_state_v1",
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
        },
    )


def normalize_state(workspace: pathlib.Path, value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    families_payload = payload.get("families") if isinstance(payload.get("families"), dict) else {}
    families = {
        family_key: normalize_family_entry(workspace, family_key, families_payload.get(family_key))
        for family_key in ASSIST_REVIEW_FAMILY_ORDER
    }
    pending_count = sum(1 for item in families.values() if coerce_text(item.get("assistReviewStatus")) == "pending_review")
    state = {
        "kind": coerce_text(payload.get("kind")) or "me_anna_governance_family_assist_review_state_v1",
        "available": True,
        "families": families,
        "reviewStages": build_stage_packets({"families": families}),
        "pendingReviewCount": pending_count,
        "latestDecidedFamily": latest_decided_family(families),
        "latestPendingFamily": latest_pending_family(families),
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
        "eventType": coerce_text(payload.get("eventType")) or "governance_family_assist_review_event",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
        **(payload if isinstance(payload, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def refresh_state(workspace: pathlib.Path, *, persist: bool = True) -> dict[str, Any]:
    current = load_state(workspace)
    normalized = normalize_state(workspace, current)
    normalized["lastUpdatedAt"] = now_iso()
    if persist:
        write_json_file(workspace / STATE_REL, normalized)
        append_event_record(
            workspace,
            {
                "eventType": "governance_family_assist_review_refreshed",
                "summary": coerce_text(normalized.get("summary")),
            },
        )
    return normalized


def review_packet(workspace: pathlib.Path, *, persist: bool = True) -> dict[str, Any]:
    state = refresh_state(workspace, persist=persist)
    families = state.get("families") if isinstance(state.get("families"), dict) else {}
    return {
        "governanceFamilyAssistReviewState": state,
        "governanceFamilyAssistReviewSummary": coerce_text(state.get("summary")),
        "reviewStages": state.get("reviewStages") if isinstance(state.get("reviewStages"), list) else [],
        "latestPendingFamily": state.get("latestPendingFamily") if isinstance(state.get("latestPendingFamily"), dict) else {},
        "latestDecidedFamily": state.get("latestDecidedFamily") if isinstance(state.get("latestDecidedFamily"), dict) else {},
        "pendingGovernanceFamilyAssistReviewCount": max(0, int(state.get("pendingReviewCount") or 0)),
        "familyItems": families,
        "evidencePaths": [
            str(STATE_REL),
            str(EVENTS_REL),
            str(me_anna_governance_family_review.STATE_REL),
            str(me_anna_governance_family_review.EVENTS_REL),
            str(TAXONOMY_REL),
            "brain\\_state\\lifecycle\\sdk-runtime-state.json",
        ],
    }


def set_assist_review_status(
    workspace: pathlib.Path,
    *,
    family_key: str,
    decision: str,
    decision_reason: str = "",
    decision_by: str = "main_controller",
) -> dict[str, Any]:
    normalized_family_key = coerce_text(family_key)
    if normalized_family_key not in ASSIST_REVIEW_FAMILY_ORDER:
        raise ValueError(f"unknown governance assist family: {normalized_family_key}")
    normalized_decision = normalize_assist_review_status(decision)
    current = refresh_state(workspace, persist=False)
    families = current.get("families") if isinstance(current.get("families"), dict) else {}
    updated_families = {key: dict(value) for key, value in families.items() if isinstance(value, dict)}
    item = updated_families.get(normalized_family_key) or default_family_entry(workspace, normalized_family_key)
    item["assistReviewStatus"] = normalized_decision
    item["decisionAt"] = now_iso()
    item["decisionBy"] = coerce_text(decision_by) or "main_controller"
    item["decisionReason"] = normalize_preview(
        decision_reason or DEFAULT_FAMILY_SPECS[normalized_family_key]["defaultDecisionReason"],
        220,
    )
    item["summary"] = build_family_summary(item)
    updated_families[normalized_family_key] = item
    state = write_state(workspace, {**current, "families": updated_families})
    event = append_event_record(
        workspace,
        {
            "eventType": "governance_family_assist_review_decided",
            "familyKey": normalized_family_key,
            "decision": normalized_decision,
            "decisionBy": item["decisionBy"],
            "decisionReason": item["decisionReason"],
            "summary": item["summary"],
        },
    )
    return {
        "state": state,
        "event": event,
        "familyItem": state.get("families", {}).get(normalized_family_key) if isinstance(state.get("families"), dict) else {},
    }
