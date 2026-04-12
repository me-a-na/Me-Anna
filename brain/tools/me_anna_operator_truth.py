#!/usr/bin/env python3
"""Controller-owned operator truth reconciliation state for initiative and consult claims."""

from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any


STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "operator-truth-reconciliation-state.json"
OPERATOR_RECIPROCITY_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "operator-reciprocity-events.jsonl"
OUTBOUND_ACTION_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-state.json"
OUTBOUND_ACTION_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-events.jsonl"
OUTBOUND_ACTION_PROOFS_DIR_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "outbound-action-proofs"
BACKVOICE_WORKER_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-worker-events.jsonl"
BACKVOICE_REQUESTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-requests"
BACKVOICE_REPLIES_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-replies"
CANONICAL_DOC_REL = pathlib.Path("docs") / "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md"

CLAIM_STATES = ("implemented_and_proven", "implemented_but_unproven", "partial", "contradicted")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def canonicalize_consult_class(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return {
        "relationship_policy": "operator_relationship",
        "meaning_mission": "meaning_reflection",
        "uncertainty_reflection": "uncertainty_assessment",
    }.get(normalized, normalized)


def normalize_consult_target(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in {"none", "backvoice", "controller_truth", "both"} else "none"


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def read_jsonl(path: pathlib.Path, *, limit: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                parsed = json.loads(line)
            except Exception:
                continue
            if isinstance(parsed, dict):
                out.append(parsed)
    return out[-limit:] if limit > 0 else out


def relpath(path: pathlib.Path, workspace: pathlib.Path) -> str:
    try:
        return str(path.resolve().relative_to(workspace.resolve()))
    except Exception:
        return str(path)


def claim_rank(state: str) -> int:
    return {
        "contradicted": 0,
        "partial": 1,
        "implemented_but_unproven": 2,
        "implemented_and_proven": 3,
    }.get(coerce_text(state), 0)


def default_branch(branch_key: str, label: str) -> dict[str, Any]:
    return {
        "branchKey": branch_key,
        "label": label,
        "claimState": "partial",
        "lastProofAt": "",
        "proofKind": "",
        "proofRefs": [],
        "whyNotProven": "",
    }


def normalize_branch(value: Any, *, branch_key: str, label: str) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_branch(branch_key, label)
    out = {**base, **payload}
    claim_state = coerce_text(out.get("claimState"))
    out["claimState"] = claim_state if claim_state in CLAIM_STATES else base["claimState"]
    out["branchKey"] = branch_key
    out["label"] = coerce_text(out.get("label")) or label
    out["lastProofAt"] = coerce_text(out.get("lastProofAt"))
    out["proofKind"] = coerce_text(out.get("proofKind"))
    out["proofRefs"] = [coerce_text(item) for item in (out.get("proofRefs") if isinstance(out.get("proofRefs"), list) else []) if coerce_text(item)][:12]
    out["whyNotProven"] = normalize_preview(out.get("whyNotProven"), 220)
    return out


def event_exists(events: list[dict[str, Any]], event_type: str) -> bool:
    return any(coerce_text(item.get("eventType")) == event_type for item in events if isinstance(item, dict))


def latest_matching(events: list[dict[str, Any]], predicate) -> dict[str, Any]:
    latest: dict[str, Any] = {}
    latest_dt: datetime | None = None
    for item in events:
        if not isinstance(item, dict) or not predicate(item):
            continue
        item_dt = parse_iso(item.get("createdAt")) or parse_iso(item.get("completedAt"))
        if item_dt is None:
            item_dt = datetime.fromtimestamp(0, tz=timezone.utc)
        if latest_dt is None or item_dt >= latest_dt:
            latest_dt = item_dt
            latest = item
    return latest


def load_outbound_actions(workspace: pathlib.Path) -> list[dict[str, Any]]:
    state = read_json(workspace / OUTBOUND_ACTION_STATE_REL, {})
    return [item for item in (state.get("actions") if isinstance(state.get("actions"), list) else []) if isinstance(item, dict)]


def load_outbound_proof(workspace: pathlib.Path, proof_rel: str) -> dict[str, Any]:
    if not proof_rel:
        return {}
    return read_json(workspace / pathlib.Path(proof_rel), {})


def operator_initiative_branches(workspace: pathlib.Path) -> list[dict[str, Any]]:
    events = read_jsonl(workspace / OPERATOR_RECIPROCITY_EVENTS_REL, limit=400)
    actions = load_outbound_actions(workspace)
    branches: list[dict[str, Any]] = []

    reciprocity = normalize_branch({}, branch_key="reciprocity_queue_lifecycle", label="Reciprocity ledger / queue lifecycle")
    required_event_types = {
        "question_opened",
        "challenge_opened",
        "followup_queued",
        "checkin_queued",
        "message_sent",
        "message_deduped",
        "message_suppressed",
        "wait_cleared",
    }
    if all(event_exists(events, item) for item in required_event_types):
        latest = latest_matching(events, lambda item: coerce_text(item.get("eventType")) in required_event_types)
        reciprocity.update(
            {
                "claimState": "implemented_and_proven",
                "lastProofAt": coerce_text(latest.get("createdAt")),
                "proofKind": "controller_event_log",
                "proofRefs": [str(OPERATOR_RECIPROCITY_EVENTS_REL)],
            }
        )
    else:
        reciprocity.update(
            {
                "claimState": "implemented_but_unproven",
                "proofKind": "controller_event_log_partial",
                "proofRefs": [str(OPERATOR_RECIPROCITY_EVENTS_REL)],
                "whyNotProven": "The reciprocity lifecycle exists, but the full proof event set is not all present in the current controller event log.",
            }
        )
    branches.append(reciprocity)

    single_send = normalize_branch({}, branch_key="outbound_single_send", label="Explicit outbound single-send scheduled delivery")
    single_actions = [
        item
        for item in actions
        if coerce_text(item.get("sourceKind")) == "operator_prompt"
        and int(item.get("desiredDispatchCount") or 0) == 1
        and coerce_text(item.get("actionKind")) == "timed_commitment"
    ]
    single_sent = next(
        (
            item
            for item in single_actions
            if coerce_text(item.get("state")) == "sent"
            and coerce_text(load_outbound_proof(workspace, coerce_text(item.get("proofPath"))).get("deliveryStatus")) == "sent"
        ),
        {},
    )
    if single_sent:
        single_send.update(
            {
                "claimState": "implemented_and_proven",
                "lastProofAt": coerce_text(load_outbound_proof(workspace, coerce_text(single_sent.get("proofPath"))).get("sentAt")),
                "proofKind": "fresh_sent_proof",
                "proofRefs": [coerce_text(single_sent.get("proofPath")), str(OUTBOUND_ACTION_STATE_REL)],
            }
        )
    else:
        latest_single = latest_matching(single_actions, lambda _: True)
        single_send.update(
            {
                "claimState": "implemented_but_unproven" if latest_single else "partial",
                "lastProofAt": coerce_text(latest_single.get("updatedAt")),
                "proofKind": "scheduled_without_sent_proof" if latest_single else "",
                "proofRefs": [str(OUTBOUND_ACTION_STATE_REL)] if latest_single else [],
                "whyNotProven": "No explicit timed single-send action currently has a fresh sent proof artifact.",
            }
        )
    branches.append(single_send)

    multi_send = normalize_branch({}, branch_key="outbound_multi_send", label="Explicit outbound multi-send scheduled delivery")
    multi_actions = [
        item
        for item in actions
        if coerce_text(item.get("sourceKind")) == "operator_prompt"
        and int(item.get("desiredDispatchCount") or 0) >= 2
        and coerce_text(item.get("actionKind")) == "timed_commitment"
    ]
    multi_sent = next(
        (
            item
            for item in multi_actions
            if int(item.get("completedDispatchCount") or 0) >= int(item.get("desiredDispatchCount") or 0)
            and all(coerce_text(slot.get("state")) == "sent" for slot in (item.get("dispatchSchedule") if isinstance(item.get("dispatchSchedule"), list) else []) if isinstance(slot, dict))
        ),
        {},
    )
    if multi_sent:
        multi_send.update(
            {
                "claimState": "implemented_and_proven",
                "lastProofAt": coerce_text(multi_sent.get("updatedAt")),
                "proofKind": "all_slots_sent",
                "proofRefs": [str(OUTBOUND_ACTION_STATE_REL)],
            }
        )
    else:
        latest_multi = latest_matching(multi_actions, lambda _: True)
        latest_multi_state = coerce_text(latest_multi.get("state"))
        multi_send.update(
            {
                "claimState": "contradicted" if latest_multi_state in {"queued", "expired", "blocked", "failed"} else "partial",
                "lastProofAt": coerce_text(latest_multi.get("updatedAt")),
                "proofKind": "queued_or_expired_without_all_slots_sent" if latest_multi else "",
                "proofRefs": dedupe_strings_local(
                    [
                        str(OUTBOUND_ACTION_STATE_REL),
                        coerce_text(latest_multi.get("proofPath")),
                    ],
                    max_items=6,
                ),
                "whyNotProven": "The latest multi-send action still lacks two real sent slots in-window; queueing or expiry does not count as proof.",
            }
        )
    branches.append(multi_send)

    long_silence = normalize_branch({}, branch_key="long_silence_autonomous_checkin", label="Long-silence autonomous check-in")
    long_silence_actions = [item for item in actions if coerce_text(item.get("actionKind")) == "long_silence_checkin"]
    long_silence_sent = next((item for item in long_silence_actions if coerce_text(item.get("state")) == "sent"), {})
    if long_silence_sent:
        long_silence.update(
            {
                "claimState": "implemented_and_proven",
                "lastProofAt": coerce_text(long_silence_sent.get("updatedAt")),
                "proofKind": "long_silence_sent",
                "proofRefs": [str(OUTBOUND_ACTION_STATE_REL), coerce_text(long_silence_sent.get("proofPath"))],
            }
        )
    else:
        latest_long_silence = latest_matching(long_silence_actions, lambda _: True)
        long_silence.update(
            {
                "claimState": "contradicted" if latest_long_silence else "partial",
                "lastProofAt": coerce_text(latest_long_silence.get("updatedAt")),
                "proofKind": "queued_or_expired_only" if latest_long_silence else "",
                "proofRefs": [str(OUTBOUND_ACTION_STATE_REL)] if latest_long_silence else [],
                "whyNotProven": "The long-silence check-in still exists only as queued, blocked, expired, or unsent state; that is not autonomous send proof.",
            }
        )
    branches.append(long_silence)

    queued_only = normalize_branch({}, branch_key="queued_only_state", label="Queued-only state")
    queued_action = latest_matching(
        actions,
        lambda item: coerce_text(item.get("state")) == "queued"
        or coerce_text(load_outbound_proof(workspace, coerce_text(item.get("proofPath"))).get("deliveryStatus")) == "queued_operator_message",
    )
    if queued_action:
        latest_proof = load_outbound_proof(workspace, coerce_text(queued_action.get("proofPath")))
        queued_only.update(
            {
                "claimState": "implemented_and_proven",
                "lastProofAt": coerce_text(latest_proof.get("attemptedAt")) or coerce_text(queued_action.get("updatedAt")),
                "proofKind": "queued_operator_message_truth",
                "proofRefs": dedupe_strings_local(
                    [str(OUTBOUND_ACTION_STATE_REL), coerce_text(queued_action.get("proofPath"))],
                    max_items=6,
                ),
            }
        )
    else:
        queued_only.update(
            {
                "claimState": "implemented_but_unproven",
                "proofKind": "no_live_queued_example",
                "proofRefs": [str(OUTBOUND_ACTION_STATE_REL)],
                "whyNotProven": "No current queued-only outbound action example is present in the state surface.",
            }
        )
    branches.append(queued_only)
    return branches


def dedupe_strings_local(values: list[str], *, max_items: int = 12) -> list[str]:
    out: list[str] = []
    for item in values:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def consult_proof_event(workspace: pathlib.Path, consult_class: str) -> dict[str, Any]:
    events = read_jsonl(workspace / BACKVOICE_WORKER_EVENTS_REL, limit=240)
    return latest_matching(
        events,
        lambda item: coerce_text(item.get("eventType")) == "reply_written"
        and coerce_text(item.get("status")) == "PASS"
        and coerce_text(item.get("consultClass")) == consult_class,
    )


def consult_request_reply_paths(workspace: pathlib.Path, request_id: str) -> tuple[pathlib.Path, pathlib.Path]:
    return workspace / BACKVOICE_REQUESTS_REL / f"{request_id}.json", workspace / BACKVOICE_REPLIES_REL / f"{request_id}.json"


def consult_request_reply_refs(workspace: pathlib.Path, request_id: str, *, include_worker_event: bool = True) -> list[str]:
    if not request_id:
        return [str(BACKVOICE_WORKER_EVENTS_REL)] if include_worker_event else []
    request_path, reply_path = consult_request_reply_paths(workspace, request_id)
    refs = [str(BACKVOICE_WORKER_EVENTS_REL)] if include_worker_event else []
    if request_path.exists():
        refs.append(relpath(request_path, workspace))
    if reply_path.exists():
        refs.append(relpath(reply_path, workspace))
    return refs


def current_turn_consult_artifact_proof(
    workspace: pathlib.Path,
    *,
    turn_id: str,
    consult_class: str,
    consult_target: str,
    consult_state: str,
    consult_request_id: str = "",
    consult_transport_class: str = "none",
) -> dict[str, Any]:
    if not turn_id or consult_state != "consulted_backvoice" or not consult_class or consult_class == "none" or consult_target not in {"backvoice", "both"}:
        return {
            "artifactChainAvailable": False,
            "turnId": turn_id,
            "requestId": "",
            "proofRefs": [],
            "proofKind": "",
            "whyUnavailable": "no_current_turn_consult_artifact_chain",
        }
    normalized_transport_class = coerce_text(consult_transport_class).lower()
    canonical_consult_class = canonicalize_consult_class(consult_class)
    normalized_consult_target = normalize_consult_target(consult_target)
    if normalized_transport_class != "sdk_cutover_primary":
        events = read_jsonl(workspace / BACKVOICE_WORKER_EVENTS_REL, limit=240)
        reply_event = latest_matching(
            events,
            lambda item: coerce_text(item.get("eventType")) == "reply_written"
            and coerce_text(item.get("status")).upper() == "PASS"
            and coerce_text(item.get("turnId")) == turn_id
            and canonicalize_consult_class(item.get("consultClass")) == canonical_consult_class
            and normalize_consult_target(item.get("consultTarget")) == normalized_consult_target,
        )
        request_id = coerce_text(reply_event.get("requestId"))
        if reply_event and request_id:
            return {
                "artifactChainAvailable": True,
                "turnId": turn_id,
                "requestId": request_id,
                "consultClass": consult_class,
                "consultTarget": consult_target,
                "lastProofAt": coerce_text(reply_event.get("createdAt")),
                "proofKind": "fresh_request_reply_chain",
                "proofRefs": consult_request_reply_refs(workspace, request_id),
                "whyUnavailable": "",
            }
    if normalized_transport_class == "sdk_cutover_primary":
        if not coerce_text(consult_request_id):
            return {
                "artifactChainAvailable": False,
                "turnId": turn_id,
                "requestId": "",
                "consultClass": consult_class,
                "consultTarget": consult_target,
                "lastProofAt": "",
                "proofKind": "",
                "proofRefs": [],
                "whyUnavailable": "missing_current_turn_request_id",
            }
        request_path, reply_path = consult_request_reply_paths(workspace, consult_request_id)
        if not request_path.exists():
            return {
                "artifactChainAvailable": False,
                "turnId": turn_id,
                "requestId": consult_request_id,
                "consultClass": consult_class,
                "consultTarget": consult_target,
                "lastProofAt": "",
                "proofKind": "",
                "proofRefs": [],
                "whyUnavailable": "missing_request_artifact",
            }
        if not reply_path.exists():
            return {
                "artifactChainAvailable": False,
                "turnId": turn_id,
                "requestId": consult_request_id,
                "consultClass": consult_class,
                "consultTarget": consult_target,
                "lastProofAt": "",
                "proofKind": "",
                "proofRefs": [relpath(request_path, workspace)],
                "whyUnavailable": "missing_reply_artifact",
            }
        request_payload = read_json(request_path, {})
        reply_payload = read_json(reply_path, {})
        request_turn_id = coerce_text(request_payload.get("turnId"))
        reply_turn_id = coerce_text(reply_payload.get("turnId"))
        if request_turn_id != turn_id or reply_turn_id != turn_id:
            return {
                "artifactChainAvailable": False,
                "turnId": turn_id,
                "requestId": consult_request_id,
                "consultClass": consult_class,
                "consultTarget": consult_target,
                "lastProofAt": coerce_text(reply_payload.get("createdAt")),
                "proofKind": "",
                "proofRefs": consult_request_reply_refs(workspace, consult_request_id, include_worker_event=False),
                "whyUnavailable": "request_reply_turn_mismatch",
            }
        request_consult_class = canonicalize_consult_class(request_payload.get("consultClass"))
        reply_consult_class = canonicalize_consult_class(reply_payload.get("consultClass"))
        request_consult_target = normalize_consult_target(request_payload.get("consultTarget"))
        reply_consult_target = normalize_consult_target(reply_payload.get("consultTarget"))
        if (
            request_consult_class != canonical_consult_class
            or reply_consult_class != canonical_consult_class
            or request_consult_target != normalized_consult_target
            or reply_consult_target != normalized_consult_target
        ):
            return {
                "artifactChainAvailable": False,
                "turnId": turn_id,
                "requestId": consult_request_id,
                "consultClass": consult_class,
                "consultTarget": consult_target,
                "lastProofAt": coerce_text(reply_payload.get("createdAt")),
                "proofKind": "",
                "proofRefs": consult_request_reply_refs(workspace, consult_request_id, include_worker_event=False),
                "whyUnavailable": "request_reply_consult_mismatch",
            }
        if coerce_text(reply_payload.get("status")).upper() != "PASS":
            return {
                "artifactChainAvailable": False,
                "turnId": turn_id,
                "requestId": consult_request_id,
                "consultClass": consult_class,
                "consultTarget": consult_target,
                "lastProofAt": coerce_text(reply_payload.get("createdAt")),
                "proofKind": "",
                "proofRefs": consult_request_reply_refs(workspace, consult_request_id, include_worker_event=False),
                "whyUnavailable": "reply_not_pass",
            }
        return {
            "artifactChainAvailable": True,
            "turnId": turn_id,
            "requestId": consult_request_id,
            "consultClass": consult_class,
            "consultTarget": consult_target,
            "lastProofAt": coerce_text(reply_payload.get("createdAt")) or coerce_text(request_payload.get("completedAt")) or coerce_text(request_payload.get("createdAt")),
            "proofKind": "sdk_primary_request_reply_chain",
            "proofRefs": consult_request_reply_refs(workspace, consult_request_id, include_worker_event=False),
            "whyUnavailable": "",
        }
    return {
        "artifactChainAvailable": False,
        "turnId": turn_id,
        "requestId": "",
        "consultClass": consult_class,
        "consultTarget": consult_target,
        "lastProofAt": "",
        "proofKind": "",
        "proofRefs": [],
        "whyUnavailable": "no_fresh_turn_matched_request_reply_chain",
    }


def ordinary_turn_consult_branches(workspace: pathlib.Path, *, runtime: dict[str, Any] | None, current_turn_id: str = "") -> tuple[list[dict[str, Any]], dict[str, Any]]:
    runtime_state = runtime if isinstance(runtime, dict) else {}
    consult_state = coerce_text(runtime_state.get("ordinaryTurnConsultState"))
    consult_class = coerce_text(runtime_state.get("ordinaryTurnConsultClass"))
    consult_target = coerce_text(runtime_state.get("ordinaryTurnConsultTarget"))
    consult_request_id = coerce_text(runtime_state.get("ordinaryTurnConsultRequestId"))
    consult_transport_class = coerce_text(runtime_state.get("ordinaryTurnConsultTransportClass"))
    effective_turn_id = current_turn_id or coerce_text(runtime_state.get("activeTurnId")) or coerce_text(((runtime_state.get("selfModel") or {}) if isinstance(runtime_state.get("selfModel"), dict) else {}).get("sourceRef"))
    current_turn_proof = current_turn_consult_artifact_proof(
        workspace,
        turn_id=effective_turn_id,
        consult_class=consult_class,
        consult_target=consult_target,
        consult_state=consult_state,
        consult_request_id=consult_request_id,
        consult_transport_class=consult_transport_class,
    )
    branches: list[dict[str, Any]] = []
    class_map = [
        ("self_identity", "Self identity"),
        ("relationship_policy", "Relationship policy"),
        ("meaning_mission", "Meaning / mission"),
        ("uncertainty_reflection", "Uncertainty reflection"),
    ]
    for class_key, label in class_map:
        branch = normalize_branch({}, branch_key=class_key, label=label)
        event = consult_proof_event(workspace, class_key)
        if event:
            branch.update(
                {
                    "claimState": "implemented_but_unproven",
                    "lastProofAt": coerce_text(event.get("createdAt")),
                    "proofKind": "fresh_backvoice_artifact_chain_only",
                    "proofRefs": consult_request_reply_refs(workspace, coerce_text(event.get("requestId"))),
                    "whyNotProven": "Fresh backvoice request/reply artifacts exist, but no controller-owned visible reply provenance artifact is persisted for the same turn.",
                }
            )
        else:
            branch.update(
                {
                    "claimState": "partial",
                    "proofKind": "",
                    "proofRefs": [str(BACKVOICE_WORKER_EVENTS_REL)],
                    "whyNotProven": "The consult policy exists, but no fresh branch-specific backvoice artifact chain is currently available for this consult class.",
                }
            )
        branches.append(branch)
    degraded = normalize_branch({}, branch_key="degraded_direct_truthfulness", label="Truthful degraded-direct consult")
    degraded.update(
        {
            "claimState": "implemented_but_unproven",
            "proofKind": "code_path_without_visible_branch_artifact",
            "proofRefs": [str(BACKVOICE_WORKER_EVENTS_REL)],
            "whyNotProven": "The degraded-direct path is implemented, but there is no controller-owned artifact proving the visible reply truthfully matched missing consult proof on a fresh branch-specific turn.",
        }
    )
    return branches, current_turn_proof


def initiative_summary(branches: list[dict[str, Any]], active_outbound_action: dict[str, Any]) -> str:
    branch_map = {coerce_text(item.get("branchKey")): item for item in branches if isinstance(item, dict)}
    active_id = coerce_text(active_outbound_action.get("actionId"))
    active_state = coerce_text(active_outbound_action.get("state"))
    single = branch_map.get("outbound_single_send", {})
    multi = branch_map.get("outbound_multi_send", {})
    long_silence = branch_map.get("long_silence_autonomous_checkin", {})
    queued_only = branch_map.get("queued_only_state", {})
    if active_id:
        return normalize_preview(
            f"Autonomous contact truth is partially proven. Explicit timed single-send is {coerce_text(single.get('claimState')) or 'partial'}. Active outbound action {active_id} is {active_state or 'unknown'}; queued_operator_message still counts as queued, not sent. Multi-send branch is {coerce_text(multi.get('claimState')) or 'partial'} and long-silence branch is {coerce_text(long_silence.get('claimState')) or 'partial'}.",
            220,
        )
    return normalize_preview(
        f"Reciprocity lifecycle is {coerce_text((branch_map.get('reciprocity_queue_lifecycle') or {}).get('claimState')) or 'partial'}. Explicit timed single-send is {coerce_text(single.get('claimState')) or 'partial'}. Queued-only state is {coerce_text((queued_only or {}).get('claimState')) or 'partial'}. Timed multi-send is {coerce_text(multi.get('claimState')) or 'partial'} and long-silence autonomous check-in is {coerce_text(long_silence.get('claimState')) or 'partial'}.",
        220,
    )


def consult_summary(branches: list[dict[str, Any]], current_turn_proof: dict[str, Any]) -> str:
    branch_map = {coerce_text(item.get("branchKey")): item for item in branches if isinstance(item, dict)}
    current_available = bool(current_turn_proof.get("artifactChainAvailable"))
    if current_available:
        return normalize_preview(
            f"Fresh consult artifacts exist for this turn ({coerce_text(current_turn_proof.get('requestId'))}), but branch closure still requires visible reply provenance to stay aligned with the consult artifact chain.",
            220,
        )
    return normalize_preview(
        f"Ordinary-turn consult remains branch-split: self_identity is {coerce_text((branch_map.get('self_identity') or {}).get('claimState')) or 'partial'}, relationship_policy is {coerce_text((branch_map.get('relationship_policy') or {}).get('claimState')) or 'partial'}, and degraded-direct truthfulness is {coerce_text((branch_map.get('degraded_direct_truthfulness') or {}).get('claimState')) or 'partial'}.",
        220,
    )


def normalize_truth_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    initiative_payload = payload.get("operatorInitiativeTruth") if isinstance(payload.get("operatorInitiativeTruth"), dict) else {}
    consult_payload = payload.get("ordinaryTurnConsultTruth") if isinstance(payload.get("ordinaryTurnConsultTruth"), dict) else {}
    initiative_branches = [
        normalize_branch(item, branch_key=coerce_text((item or {}).get("branchKey")) or "", label=coerce_text((item or {}).get("label")) or "")
        for item in (initiative_payload.get("branches") if isinstance(initiative_payload.get("branches"), list) else [])
        if isinstance(item, dict)
    ]
    consult_branches = [
        normalize_branch(item, branch_key=coerce_text((item or {}).get("branchKey")) or "", label=coerce_text((item or {}).get("label")) or "")
        for item in (consult_payload.get("branches") if isinstance(consult_payload.get("branches"), list) else [])
        if isinstance(item, dict)
    ]
    current_turn_proof = consult_payload.get("currentTurnArtifactProof") if isinstance(consult_payload.get("currentTurnArtifactProof"), dict) else {}
    return {
        "kind": "me_anna_operator_truth_reconciliation_state_v1",
        "operatorInitiativeTruth": {
            "kind": "me_anna_operator_initiative_truth_v1",
            "branches": initiative_branches,
            "summary": normalize_preview(initiative_payload.get("summary"), 220),
        },
        "ordinaryTurnConsultTruth": {
            "kind": "me_anna_ordinary_turn_consult_truth_v1",
            "branches": consult_branches,
            "currentTurnArtifactProof": current_turn_proof,
            "summary": normalize_preview(consult_payload.get("summary"), 220),
        },
        "summary": normalize_preview(payload.get("summary"), 220),
        "canonicalDocPath": coerce_text(payload.get("canonicalDocPath")) or str(CANONICAL_DOC_REL),
        "statePath": coerce_text(payload.get("statePath")) or str(STATE_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_truth_state(read_json(workspace / STATE_REL, {}))


def build_state(workspace: pathlib.Path, *, runtime: dict[str, Any] | None = None, current_turn_id: str = "") -> dict[str, Any]:
    actions = load_outbound_actions(workspace)
    active_outbound_action = next(
        (
            item
            for item in actions
            if coerce_text(item.get("state")) in {"pending", "eligible", "queued", "blocked"}
        ),
        {},
    )
    initiative_branches = operator_initiative_branches(workspace)
    consult_branches, current_turn_proof = ordinary_turn_consult_branches(workspace, runtime=runtime, current_turn_id=current_turn_id)
    initiative = {
        "kind": "me_anna_operator_initiative_truth_v1",
        "branches": initiative_branches,
        "summary": initiative_summary(initiative_branches, active_outbound_action),
    }
    consult = {
        "kind": "me_anna_ordinary_turn_consult_truth_v1",
        "branches": consult_branches,
        "currentTurnArtifactProof": current_turn_proof,
        "summary": consult_summary(consult_branches, current_turn_proof),
    }
    summary = normalize_preview(
        f"{initiative['summary']} {consult['summary']}",
        220,
    )
    return normalize_truth_state(
        {
            "operatorInitiativeTruth": initiative,
            "ordinaryTurnConsultTruth": consult,
            "summary": summary,
            "canonicalDocPath": str(CANONICAL_DOC_REL),
            "statePath": str(STATE_REL),
            "lastUpdatedAt": now_iso(),
        }
    )


def build_and_write_state(workspace: pathlib.Path, *, runtime: dict[str, Any] | None = None, current_turn_id: str = "") -> dict[str, Any]:
    state = build_state(workspace, runtime=runtime, current_turn_id=current_turn_id)
    write_json_file(workspace / STATE_REL, state)
    return state


def initiative_priority_summary(state: dict[str, Any]) -> str:
    initiative = state.get("operatorInitiativeTruth") if isinstance(state.get("operatorInitiativeTruth"), dict) else {}
    return normalize_preview(initiative.get("summary"), 220)


def consult_priority_summary(state: dict[str, Any]) -> str:
    consult = state.get("ordinaryTurnConsultTruth") if isinstance(state.get("ordinaryTurnConsultTruth"), dict) else {}
    return normalize_preview(consult.get("summary"), 220)
