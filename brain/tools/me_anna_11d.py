#!/usr/bin/env python3
"""Controller-owned 11D learning state, synthesis, eval, and canary helpers."""

from __future__ import annotations

import json
import gzip
import pathlib
import re
import shutil
import tempfile
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import me_anna_outbound_actions
import me_anna_self_unification
import me_anna_summary_freshness
import me_anna_visibility_contract
from router_policy import build_route_frame, RouteFrame


LEARNING_OPPORTUNITIES_REL = pathlib.Path("brain") / "_state" / "learning" / "opportunities.jsonl"
LEARNING_OPPORTUNITY_STATE_REL = pathlib.Path("brain") / "_state" / "learning" / "opportunity-state.json"
LEARNING_OPPORTUNITY_ARCHIVES_REL = pathlib.Path("brain") / "_state" / "learning" / "opportunity-archives"
LEARNING_OPPORTUNITY_COMPACTION_STATE_REL = pathlib.Path("brain") / "_state" / "learning" / "opportunity-compaction-state.json"
LEARNING_OPPORTUNITY_COMPACTION_EVENTS_REL = pathlib.Path("brain") / "_state" / "learning" / "opportunity-compaction-events.jsonl"
LEARNING_CANDIDATE_ARCHIVES_REL = pathlib.Path("brain") / "_state" / "learning" / "candidate-archives"
LEARNING_CANDIDATE_COMPACTION_STATE_REL = pathlib.Path("brain") / "_state" / "learning" / "candidate-compaction-state.json"
LEARNING_CANDIDATE_COMPACTION_EVENTS_REL = pathlib.Path("brain") / "_state" / "learning" / "candidate-compaction-events.jsonl"
LEARNING_CANDIDATES_DIR_REL = pathlib.Path("brain") / "_state" / "learning" / "candidates"
LEARNING_CANDIDATE_EVENTS_REL = pathlib.Path("brain") / "_state" / "learning" / "candidate-events.jsonl"
LEARNING_REGISTRY_REL = pathlib.Path("brain") / "_state" / "learning" / "registry.json"
LEARNING_CANARY_STATE_REL = pathlib.Path("brain") / "_state" / "learning" / "canary-state.json"
LEARNING_RECONCILE_STATE_REL = pathlib.Path("brain") / "_state" / "learning" / "reconcile-state.json"
LEARNING_RECONCILE_EVENTS_REL = pathlib.Path("brain") / "_state" / "learning" / "reconcile-events.jsonl"
LEARNING_LEDGER_CENSUS_STATE_REL = pathlib.Path("brain") / "_state" / "learning" / "ledger-census-state.json"
LEARNING_LEDGER_CENSUS_EVENTS_REL = pathlib.Path("brain") / "_state" / "learning" / "ledger-census-events.jsonl"
LEARNING_ROLLBACK_MANIFESTS_REL = pathlib.Path("brain") / "_state" / "learning" / "rollback-manifests"
LEARNING_ACTIVE_OVERLAYS_REL = pathlib.Path("brain") / "_state" / "learning" / "active-overlays.json"
LEARNING_SAME_SESSION_RETRY_STATE_REL = pathlib.Path("brain") / "_state" / "learning" / "same-session-retry-state.json"
LEARNING_EVAL_REPORTS_REL = pathlib.Path("brain") / "_state" / "reports"
EXPERIMENT_QUEUE_REL = pathlib.Path("brain") / "_state" / "learning" / "experiment-queue.json"
EXPERIMENT_EVENTS_REL = pathlib.Path("brain") / "_state" / "learning" / "experiment-events.jsonl"
DECISION_LEDGER_REL = pathlib.Path("brain") / "_state" / "learning" / "decision-ledger.jsonl"
REPLAY_SLICES_REL = pathlib.Path("brain") / "_state" / "learning" / "replay-slices.json"
CANDIDATE_PATCHES_DIR_REL = pathlib.Path("brain") / "_state" / "learning" / "candidate-patches"
APPLY_ATTEMPTS_REL = pathlib.Path("brain") / "_state" / "learning" / "apply-attempts.jsonl"
BACKUP_RECORDS_DIR_REL = pathlib.Path("brain") / "_state" / "learning" / "backup-records"
PROMOTION_REVIEW_QUEUE_REL = pathlib.Path("brain") / "_state" / "learning" / "promotion-review-queue.json"
PROMOTION_DECISIONS_REL = pathlib.Path("brain") / "_state" / "learning" / "promotion-decisions.jsonl"
STABILIZATION_PLAN_REL = pathlib.Path("brain") / "config" / "me_anna_11d_stabilization_plan.json"
TURN_ROUTE_AUDITS_REL = pathlib.Path("brain") / "_state" / "router" / "turn-route-audits.jsonl"
CONSULT_CLASS_SHADOW_AUDITS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "consult-class-shadow-audits.jsonl"
DIRECTIVE_PARSER_SHADOW_AUDITS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "directive-parser-shadow-audits.jsonl"
MUTATION_REQUEST_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "mutation-request-state.json"
CONSULT_TAXONOMY_REGISTRY_REL = pathlib.Path("brain") / "config" / "me_anna_consult_taxonomy_registry.json"
BACKVOICE_LIFECYCLE_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-lifecycle-state.json"
IDLE_REFLECTIONS_REL = pathlib.Path("brain") / "_state" / "body" / "idle-reflections.jsonl"

OPPORTUNITY_CLASSES = (
    "route_misclassification",
    "consult_fallback_miss",
    "directive_binding_miss",
    "mutation_phrase_miss",
    "execution_proof_miss",
    "false_completion_claim",
    "idle_prompt_miss",
    "candidate_transport_residue",
    "runtime_recipe_gap",
    "outbound_action_miss",
)
TRUST_TIERS = (
    "tier1_main_truth",
    "tier2_internal_advisory",
    "tier3_idle_reflective",
)
SEVERITIES = ("low", "medium", "high", "critical")
OPPORTUNITY_STATUSES = ("open", "resolved")
CENSUS_POSTURE_CLASSES = (
    "active_floor_defect",
    "expected_terminal_history",
    "readiness_governed_history",
    "transport_contaminated_identity",
    "stale_current_truth",
    "stale_transport_history",
    "uncertain_manual_review",
)
CENSUS_RECOMMENDED_ACTIONS = (
    "fix_floor",
    "backfill_resolve",
    "backfill_resolve_and_reject_candidates",
    "leave_open",
    "manual_review",
)
SUPERSEDED_OPPORTUNITY_CLASSES = {
    "mutation_phrase_miss",
    "consult_fallback_miss",
    "execution_proof_miss",
    "false_completion_claim",
}
NON_APPLIED_SUPERSESSION_CANDIDATE_STATUSES = {
    "pending_review",
    "evaluated_fail",
    "evaluated_pass",
    "canary_pending",
}
HIDDEN_SYNTHETIC_CONSULT_PROMPT_MARKERS = (
    "[CLAW wrapper hidden synthetic",
    "[SDK-1 hidden synthetic",
    "[SDK-2D hidden synthetic uncertainty]",
    "SDK-1 isolated explicit-session probe.",
    "SDK-2D uncertainty widening probe.",
    "resume probe explicit session",
    "[Governance Assist Shadow hidden synthetic consequence_boundary]",
    "[Governance Assist Shadow hidden synthetic mutation_planning]",
    "[Governance Assist Organic Shadow hidden synthetic consequence_boundary]",
    "[Governance Assist Organic Shadow hidden synthetic mutation_planning]",
)
CANDIDATE_CLASSES = (
    "route_overlay",
    "consult_taxonomy_overlay",
    "directive_binding_overlay",
    "mutation_phrase_overlay",
    "execution_proof_overlay",
    "idle_prompt_overlay",
    "reply_surface_overlay",
    "runtime_recipe_patch",
)
CANDIDATE_STATUSES = (
    "pending_review",
    "evaluated_pass",
    "evaluated_fail",
    "canary_pending",
    "canary_active",
    "promoted",
    "rolled_back",
    "demoted",
    "rejected",
)
RETRY_CLASSES = ("none", "ephemeral_overlay_retry", "runtime_recipe_retry")
SAFE_OVERLAY_CANARY_CLASSES = {
    "route_overlay",
    "consult_taxonomy_overlay",
    "directive_binding_overlay",
    "mutation_phrase_overlay",
    "execution_proof_overlay",
    "idle_prompt_overlay",
    "reply_surface_overlay",
}
INTERNAL_ONLY_CANARY_CLASSES = {"idle_prompt_overlay"}
MANAGED_CANDIDATE_PREFIX = "11dcand-"

ALLOWLISTED_RUNTIME_RECIPE_TARGETS = (
    r"C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\pi-embedded-CbCYZxIb.js",
    r"C:\OpenClaw Brain FastLane\workspace\vendor\openclaw-src\src\auto-reply\reply\typing.ts",
)
ALLOWLISTED_RUNTIME_RESTART_TARGETS = ("gateway", "backvoice_runtime")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_origin_class(value: Any, default: str = "operator") -> str:
    return me_anna_visibility_contract.normalize_origin_class(value, default)


def normalize_visibility_class(value: Any, default: str = "operator_visible") -> str:
    return me_anna_visibility_contract.normalize_visibility_class(value, default)


def normalize_origin_ref(value: Any) -> str:
    return me_anna_visibility_contract.normalize_origin_ref(value)


def hidden_synthetic_visibility(value: Any) -> bool:
    return me_anna_visibility_contract.is_hidden_synthetic_visibility(value)


def visible_in_normal_surfaces(origin_class: Any, visibility_class: Any, *, include_synthetic: bool = False) -> bool:
    return me_anna_visibility_contract.visible_in_normal_surfaces(
        origin_class,
        visibility_class,
        include_synthetic=include_synthetic,
    )


def coerce_string_list(value: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def hidden_synthetic_prompt_contract(prompt_preview: Any, *, origin_ref: Any = "") -> dict[str, str]:
    preview = coerce_text(prompt_preview)
    if not preview or not any(marker in preview for marker in HIDDEN_SYNTHETIC_CONSULT_PROMPT_MARKERS):
        return {}
    resolved_ref = normalize_origin_ref(origin_ref) or normalize_preview(preview, 120) or "synthetic_prompt_marker"
    return me_anna_visibility_contract.default_hidden_synthetic("synthetic_probe", resolved_ref)


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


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


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def read_jsonl(path: pathlib.Path, *, limit: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    items: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                parsed = json.loads(line)
            except Exception:
                continue
            if isinstance(parsed, dict):
                items.append(parsed)
    if limit > 0:
        return items[-limit:]
    return items


def write_jsonl_atomic(path: pathlib.Path, rows: list[dict[str, Any]]) -> None:
    ensure_parent(path)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8", dir=str(path.parent), prefix=path.name + ".", suffix=".tmp") as handle:
            tmp = pathlib.Path(handle.name)
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=True) + "\n")
        tmp.replace(path)
    finally:
        if tmp and tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def normalize_hidden_synthetic_consult_shadow_audits(workspace: pathlib.Path) -> int:
    path = workspace / CONSULT_CLASS_SHADOW_AUDITS_REL
    rows = read_jsonl(path)
    if not rows:
        return 0
    changed = 0
    rewritten: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row) if isinstance(row, dict) else {}
        contract = hidden_synthetic_prompt_contract(
            item.get("promptPreview"),
            origin_ref=item.get("originRef") or item.get("rawUtteranceHash") or item.get("timestamp"),
        )
        if contract:
            normalized_item = {
                **item,
                "originClass": contract["origin_class"],
                "visibilityClass": contract["visibility_class"],
                "originRef": contract["origin_ref"],
            }
            if json_fingerprint(item) != json_fingerprint(normalized_item):
                changed += 1
            item = normalized_item
        rewritten.append(item)
    if changed:
        write_jsonl_atomic(path, rewritten)
    return changed


def normalize_hidden_synthetic_learning_opportunities(workspace: pathlib.Path) -> int:
    path = workspace / LEARNING_OPPORTUNITIES_REL
    rows = read_jsonl(path)
    if not rows:
        return 0
    changed = 0
    rewritten: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row) if isinstance(row, dict) else {}
        opportunity_class = coerce_text(item.get("opportunityClass"))
        if opportunity_class not in {"consult_fallback_miss", "outbound_action_miss"}:
            rewritten.append(item)
            continue
        contract = hidden_synthetic_prompt_contract(
            item.get("rawPromptPreview"),
            origin_ref=item.get("originRef") or item.get("sourceRef") or item.get("turnId") or item.get("opportunityId"),
        )
        if contract:
            normalized_item = {
                **item,
                "originClass": contract["origin_class"],
                "visibilityClass": contract["visibility_class"],
                "originRef": contract["origin_ref"],
            }
            if json_fingerprint(item) != json_fingerprint(normalized_item):
                changed += 1
            item = normalized_item
        rewritten.append(item)
    if changed:
        write_jsonl_atomic(path, rewritten)
    return changed


def normalize_hidden_synthetic_candidate_files(workspace: pathlib.Path) -> int:
    target_dir = workspace / LEARNING_CANDIDATES_DIR_REL
    if not target_dir.exists():
        return 0
    changed = 0
    for path in target_dir.glob("*.json"):
        payload = read_json(path, {})
        if not isinstance(payload, dict):
            continue
        normalized = normalize_candidate_record(payload)
        if json_fingerprint(payload) == json_fingerprint(normalized):
            continue
        write_json_file(path, normalized)
        changed += 1
    return changed


def json_fingerprint(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    except Exception:
        return json.dumps({}, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None


def text_hash(text: str) -> str:
    import hashlib

    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def payload_has_candidate_identity(value: Any) -> bool:
    payload = value if isinstance(value, dict) else {}
    return bool(
        coerce_text(payload.get("candidateId"))
        or coerce_text(payload.get("candidateClass"))
        or coerce_text(payload.get("summary"))
        or coerce_string_list(payload.get("sourceOpportunityIds"), max_items=4)
        or (payload.get("overlaySpec") if isinstance(payload.get("overlaySpec"), dict) else {})
        or (payload.get("runtimeRecipe") if isinstance(payload.get("runtimeRecipe"), dict) else {})
    )


def payload_has_opportunity_identity(value: Any) -> bool:
    payload = value if isinstance(value, dict) else {}
    return bool(
        coerce_text(payload.get("opportunityId"))
        or coerce_text(payload.get("opportunityClass"))
        or coerce_text(payload.get("rawPromptPreview"))
        or coerce_text(payload.get("turnId"))
        or coerce_text(payload.get("sourceRef"))
    )


def candidate_is_internal_only(candidate_class: str, target_subsystem: str) -> bool:
    return coerce_text(candidate_class) in INTERNAL_ONLY_CANARY_CLASSES or coerce_text(target_subsystem) in {"idle_cognition"}


def infer_candidate_authority_class(candidate_class: str, trust_tier: str, target_subsystem: str) -> str:
    class_key = coerce_text(candidate_class)
    tier_key = coerce_text(trust_tier)
    subsystem_key = coerce_text(target_subsystem)
    if subsystem_key == "operator_action_bridge":
        return "proposal_only"
    if class_key == "runtime_recipe_patch":
        return "supervisor_apply_required"
    if class_key not in SAFE_OVERLAY_CANARY_CLASSES:
        return "proposal_only"
    if candidate_is_internal_only(class_key, subsystem_key):
        return "scoped_apply_canary"
    if tier_key == "tier1_main_truth":
        return "scoped_apply_canary"
    return "proposal_only"


def infer_same_session_retry_class(candidate_class: str, authority_class: str) -> str:
    if coerce_text(authority_class) != "scoped_apply_canary":
        return "none"
    if coerce_text(candidate_class) in {
        "route_overlay",
        "consult_taxonomy_overlay",
        "directive_binding_overlay",
        "mutation_phrase_overlay",
        "execution_proof_overlay",
        "reply_surface_overlay",
    }:
        return "ephemeral_overlay_retry"
    return "none"


def candidate_is_managed(value: Any) -> bool:
    payload = value if isinstance(value, dict) else {}
    if bool(payload.get("managedBy11D")):
        return True
    return coerce_text(payload.get("candidateId")).startswith(MANAGED_CANDIDATE_PREFIX)


def candidate_experiment_id(candidate: dict[str, Any] | None) -> str:
    payload = candidate if isinstance(candidate, dict) else {}
    candidate_id = coerce_text(payload.get("candidateId"))
    explicit = coerce_text(payload.get("experimentId"))
    if explicit:
        return explicit
    return f"11dexp-{candidate_id}" if candidate_id else ""


def verification_restart_targets(candidate: dict[str, Any] | None) -> list[str]:
    payload = candidate if isinstance(candidate, dict) else {}
    runtime_recipe = payload.get("runtimeRecipe") if isinstance(payload.get("runtimeRecipe"), dict) else {}
    explicit = [
        item
        for item in coerce_string_list(runtime_recipe.get("restartTargets"), max_items=4)
        if item in ALLOWLISTED_RUNTIME_RESTART_TARGETS
    ]
    if explicit:
        return explicit
    if coerce_text(payload.get("candidateClass")) == "runtime_recipe_patch":
        return ["gateway"]
    return []


def load_stabilization_plan(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / STABILIZATION_PLAN_REL, {})
    phases = [item for item in (payload.get("phases") if isinstance(payload.get("phases"), list) else []) if isinstance(item, dict)]
    phases.sort(key=lambda item: int(item.get("priority") or 999))
    return {
        "kind": coerce_text(payload.get("kind")) or "me_anna_11d_stabilization_plan_v1",
        "summary": normalize_preview(payload.get("summary"), 220) or "11D focuses first on pre-11D stabilization phases before broader self-modification.",
        "phases": phases,
    }


def phase_priority(plan: dict[str, Any], phase_id: str) -> int:
    for item in (plan.get("phases") if isinstance(plan.get("phases"), list) else []):
        if coerce_text(item.get("phaseId")) == coerce_text(phase_id):
            return max(1, int(item.get("priority") or 999))
    return 999


def infer_plan_phase_id(workspace: pathlib.Path, record: dict[str, Any]) -> str:
    plan = load_stabilization_plan(workspace)
    opportunity_class = coerce_text(record.get("opportunityClass"))
    target_subsystem = coerce_text(record.get("targetSubsystem"))
    lowered = coerce_text(record.get("rawPromptPreview")).lower()
    for item in (plan.get("phases") if isinstance(plan.get("phases"), list) else []):
        if opportunity_class and opportunity_class in coerce_string_list(item.get("opportunityClasses"), max_items=16):
            if coerce_text(item.get("phaseId")) == "C" and "contact" not in lowered:
                continue
            return coerce_text(item.get("phaseId"))
        if target_subsystem and target_subsystem in coerce_string_list(item.get("targetSubsystems"), max_items=16):
            return coerce_text(item.get("phaseId"))
    return "F"


def candidate_path(workspace: pathlib.Path, candidate_id: str) -> pathlib.Path:
    return workspace / LEARNING_CANDIDATES_DIR_REL / f"{candidate_id}.json"


def backup_record_path(workspace: pathlib.Path, candidate_id: str) -> pathlib.Path:
    return workspace / BACKUP_RECORDS_DIR_REL / f"{candidate_id}.json"


def default_opportunity_record() -> dict[str, Any]:
    return {
        "opportunityId": "",
        "sourceLane": "",
        "sessionKey": "",
        "turnId": "",
        "opportunityClass": "",
        "targetSubsystem": "",
        "candidateClass": "",
        "rawPromptPreview": "",
        "expectedBehavior": {},
        "actualBehavior": {},
        "evidenceRefs": [],
        "trustTier": "tier1_main_truth",
        "severity": "medium",
        "retryEligible": False,
        "sameSessionRetryClass": "none",
        "planPhaseId": "",
        "openedAt": "",
        "resolvedAt": "",
        "resolutionReason": "",
        "resolvedByTurnId": "",
        "resolvedByPromptPreview": "",
        "resolvedByCandidateId": "",
        "resolutionSummary": "",
        "status": "open",
        "sourceRef": "",
        "summary": "",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
    }


def normalize_opportunity_record(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_opportunity_record()
    out = {**base, **payload}
    has_identity = payload_has_opportunity_identity(payload)
    opportunity_id = coerce_text(out.get("opportunityId"))
    if not opportunity_id and has_identity:
        opportunity_id = f"11dopp-{text_hash('|'.join([coerce_text(out.get('opportunityClass')), coerce_text(out.get('rawPromptPreview')), coerce_text(out.get('turnId'))]))[:12]}"
    out["opportunityId"] = opportunity_id
    opportunity_class = coerce_text(out.get("opportunityClass"))
    out["opportunityClass"] = opportunity_class if opportunity_class in OPPORTUNITY_CLASSES else ("" if not has_identity else "route_misclassification")
    candidate_class = coerce_text(out.get("candidateClass"))
    out["candidateClass"] = candidate_class if candidate_class in CANDIDATE_CLASSES else ""
    trust_tier = coerce_text(out.get("trustTier"))
    out["trustTier"] = trust_tier if trust_tier in TRUST_TIERS else "tier1_main_truth"
    severity = coerce_text(out.get("severity")).lower()
    out["severity"] = severity if severity in SEVERITIES else "medium"
    retry_class = coerce_text(out.get("sameSessionRetryClass"))
    out["sameSessionRetryClass"] = retry_class if retry_class in RETRY_CLASSES else "none"
    out["retryEligible"] = bool(out.get("retryEligible")) and out["sameSessionRetryClass"] != "none"
    out["planPhaseId"] = coerce_text(out.get("planPhaseId"))
    out["sourceLane"] = coerce_text(out.get("sourceLane")) or "main"
    out["sessionKey"] = coerce_text(out.get("sessionKey"))
    out["turnId"] = coerce_text(out.get("turnId"))
    out["targetSubsystem"] = coerce_text(out.get("targetSubsystem")) or "controller"
    out["rawPromptPreview"] = normalize_preview(out.get("rawPromptPreview"), 220)
    out["expectedBehavior"] = out.get("expectedBehavior") if isinstance(out.get("expectedBehavior"), dict) else {}
    out["actualBehavior"] = out.get("actualBehavior") if isinstance(out.get("actualBehavior"), dict) else {}
    out["evidenceRefs"] = coerce_string_list(out.get("evidenceRefs"), max_items=16)
    opened_at = coerce_text(out.get("openedAt"))
    if not opened_at:
        source_ref = coerce_text(out.get("sourceRef"))
        if "|" in source_ref:
            maybe_timestamp = source_ref.split("|", 1)[0]
            if parse_iso(maybe_timestamp):
                opened_at = maybe_timestamp
        elif parse_iso(source_ref):
            opened_at = source_ref
    out["openedAt"] = opened_at or now_iso()
    out["resolvedAt"] = coerce_text(out.get("resolvedAt"))
    status = coerce_text(out.get("status")).lower()
    out["status"] = status if status in OPPORTUNITY_STATUSES else "open"
    out["resolutionReason"] = coerce_text(out.get("resolutionReason"))
    out["resolvedByTurnId"] = coerce_text(out.get("resolvedByTurnId"))
    out["resolvedByPromptPreview"] = normalize_preview(out.get("resolvedByPromptPreview"), 220)
    out["resolvedByCandidateId"] = coerce_text(out.get("resolvedByCandidateId"))
    out["resolutionSummary"] = normalize_preview(out.get("resolutionSummary"), 220)
    out["sourceRef"] = coerce_text(out.get("sourceRef")) or out["turnId"] or out["opportunityId"]
    out["summary"] = normalize_preview(out.get("summary"), 220) or (
        normalize_preview(
            f"{out['opportunityClass']} on {out['targetSubsystem']}: {out['rawPromptPreview']}",
            220,
        )
        if has_identity
        else ""
    )
    out["originClass"] = normalize_origin_class(out.get("originClass"), "operator")
    out["visibilityClass"] = normalize_visibility_class(out.get("visibilityClass"), "operator_visible")
    out["originRef"] = normalize_origin_ref(out.get("originRef"))
    hidden_contract = hidden_synthetic_prompt_contract(
        out.get("rawPromptPreview"),
        origin_ref=out.get("originRef") or out.get("sourceRef") or out.get("turnId") or out.get("opportunityId"),
    )
    if hidden_contract and coerce_text(out.get("opportunityClass")) in {"consult_fallback_miss", "outbound_action_miss"}:
        out["originClass"] = hidden_contract["origin_class"]
        out["visibilityClass"] = hidden_contract["visibility_class"]
        out["originRef"] = hidden_contract["origin_ref"]
    return out


def normalize_opportunity_prompt_identity(value: Any) -> str:
    lowered = normalize_group_prompt_identity(value, max_chars=220).lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)
    return lowered


def extract_replied_message_body(value: Any) -> str:
    text = coerce_text(value).strip()
    if not text:
        return ""
    json_patterns = [
        r"^Replied message \(untrusted, for context\):\s*```json\s*(\{.*?\})\s*```",
        r"^Replied message \(untrusted, for context\):\s*json\s*(\{.*?\})\s*$",
    ]
    for pattern in json_patterns:
        match = re.match(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if not match:
            continue
        try:
            parsed = json.loads(match.group(1))
        except Exception:
            parsed = {}
        if isinstance(parsed, dict):
            body = coerce_text(parsed.get("body"))
            if body:
                return body
    body_patterns = [
        r"^Replied message body \(untrusted, for context\):\s*```(?:text)?\s*(.*?)\s*```",
        r"^Replied message body \(untrusted, for context\):\s*(.*)$",
    ]
    for pattern in body_patterns:
        match = re.match(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            body = coerce_text(match.group(1))
            if body:
                return body
    partial_body = re.search(r'"body"\s*:\s*"(?P<body>.*)$', text, flags=re.IGNORECASE | re.DOTALL)
    if partial_body:
        body = coerce_text(partial_body.group("body"))
        body = re.sub(r'"\s*\}\s*```.*$', "", body, flags=re.IGNORECASE | re.DOTALL).strip()
        body = re.sub(r'"\s*\}\s*$', "", body, flags=re.IGNORECASE | re.DOTALL).strip()
        body = body.replace('\\"', '"').strip()
        if body:
            return body
    return ""


def normalize_group_prompt_identity(value: Any, *, max_chars: int = 600) -> str:
    replied_body = extract_replied_message_body(value)
    if replied_body:
        cleaned = me_anna_self_unification.ordinary_turn_prompt_text(replied_body) or replied_body
    else:
        cleaned = me_anna_self_unification.ordinary_turn_prompt_text(value)
    text = cleaned or coerce_text(value)
    text = re.sub(r"\s+", " ", text).strip()
    return normalize_preview(text, max_chars)


def opportunity_match_key(
    opportunity_class: Any,
    target_subsystem: Any,
    prompt_preview: Any,
    session_key: Any = "",
) -> str:
    return "|".join(
        [
            coerce_text(opportunity_class).lower(),
            coerce_text(target_subsystem).lower(),
            normalize_opportunity_prompt_identity(prompt_preview),
            coerce_text(session_key),
        ]
    ).strip("|")


def opportunity_record_match_key(record: dict[str, Any] | None) -> str:
    item = normalize_opportunity_record(record if isinstance(record, dict) else {})
    return opportunity_match_key(
        item.get("opportunityClass"),
        item.get("targetSubsystem"),
        item.get("rawPromptPreview"),
        item.get("sessionKey"),
    )


def opportunity_event_dt(record: dict[str, Any] | None) -> datetime:
    item = normalize_opportunity_record(record if isinstance(record, dict) else {})
    return (
        parse_iso(item.get("resolvedAt"))
        or parse_iso(item.get("openedAt"))
        or datetime.fromtimestamp(0, tz=timezone.utc)
    )


def opportunity_session_matches(record_session_key: Any, session_key: Any) -> bool:
    record_session = coerce_text(record_session_key)
    target_session = coerce_text(session_key)
    return not record_session or not target_session or record_session == target_session


def latest_matching_opportunity_event(
    workspace: pathlib.Path,
    *,
    opportunity_class: Any,
    target_subsystem: Any,
    prompt_preview: Any,
    session_key: Any = "",
) -> dict[str, Any]:
    target_class = coerce_text(opportunity_class).lower()
    target_subsystem_text = coerce_text(target_subsystem).lower()
    target_prompt = normalize_opportunity_prompt_identity(prompt_preview)
    latest: dict[str, Any] = {}
    latest_dt = datetime.fromtimestamp(0, tz=timezone.utc)
    for row in read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL):
        if not isinstance(row, dict):
            continue
        item = normalize_opportunity_record(row)
        if coerce_text(item.get("opportunityClass")).lower() != target_class:
            continue
        if target_subsystem_text and coerce_text(item.get("targetSubsystem")).lower() != target_subsystem_text:
            continue
        if normalize_opportunity_prompt_identity(item.get("rawPromptPreview")) != target_prompt:
            continue
        if not opportunity_session_matches(item.get("sessionKey"), session_key):
            continue
        item_dt = opportunity_event_dt(item)
        if item_dt > latest_dt or (
            item_dt == latest_dt
            and coerce_text(item.get("status")) == "resolved"
            and coerce_text(latest.get("status")) != "resolved"
        ):
            latest = item
            latest_dt = item_dt
    return latest


def matching_opportunity_is_resolved(
    workspace: pathlib.Path,
    record: dict[str, Any] | None,
) -> bool:
    item = normalize_opportunity_record(record if isinstance(record, dict) else {})
    latest = latest_matching_opportunity_event(
        workspace,
        opportunity_class=item.get("opportunityClass"),
        target_subsystem=item.get("targetSubsystem"),
        prompt_preview=item.get("rawPromptPreview"),
        session_key=item.get("sessionKey"),
    )
    if coerce_text(latest.get("status")) != "resolved":
        return False
    return opportunity_event_dt(latest) >= opportunity_event_dt(item)


def matching_open_opportunities(
    workspace: pathlib.Path,
    *,
    opportunity_class: Any,
    target_subsystem: Any,
    prompt_preview: Any,
    session_key: Any = "",
) -> list[dict[str, Any]]:
    target_class = coerce_text(opportunity_class).lower()
    target_subsystem_text = coerce_text(target_subsystem).lower()
    target_prompt = normalize_opportunity_prompt_identity(prompt_preview)
    out: list[dict[str, Any]] = []
    for row in read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL):
        if not isinstance(row, dict):
            continue
        item = normalize_opportunity_record(row)
        if coerce_text(item.get("status")) != "open":
            continue
        if coerce_text(item.get("opportunityClass")).lower() != target_class:
            continue
        if target_subsystem_text and coerce_text(item.get("targetSubsystem")).lower() != target_subsystem_text:
            continue
        if normalize_opportunity_prompt_identity(item.get("rawPromptPreview")) != target_prompt:
            continue
        if not opportunity_session_matches(item.get("sessionKey"), session_key):
            continue
        out.append(item)
    return out


def resolve_matching_opportunities(
    workspace: pathlib.Path,
    *,
    opportunity_class: Any,
    target_subsystem: Any,
    prompt_preview: Any,
    session_key: Any = "",
    resolution_reason: str,
    resolved_by_turn_id: str = "",
    resolved_by_prompt_preview: str = "",
    resolved_by_candidate_id: str = "",
    resolution_summary: str = "",
) -> dict[str, Any]:
    open_rows = matching_open_opportunities(
        workspace,
        opportunity_class=opportunity_class,
        target_subsystem=target_subsystem,
        prompt_preview=prompt_preview,
        session_key=session_key,
    )
    if not open_rows:
        return {
            "status": "SKIP",
            "reason": "no_matching_open_opportunities",
            "resolvedRecords": [],
            "state": load_opportunity_state(workspace),
        }
    resolved_at = now_iso()
    resolved_records: list[dict[str, Any]] = []
    summary_text = normalize_preview(
        resolution_summary
        or f"Resolved {coerce_text(opportunity_class)} for repaired prompt: {coerce_text(prompt_preview)}",
        220,
    )
    for item in open_rows:
        resolution_id = f"{coerce_text(item.get('opportunityId'))}-resolved-{text_hash('|'.join([resolved_at, coerce_text(item.get('sourceRef')), coerce_text(item.get('turnId'))]))[:8]}"
        resolution_record = normalize_opportunity_record(
            {
                **item,
                "opportunityId": resolution_id,
                "turnId": coerce_text(resolved_by_turn_id) or coerce_text(item.get("turnId")),
                "resolvedAt": resolved_at,
                "status": "resolved",
                "resolutionReason": coerce_text(resolution_reason),
                "resolvedByTurnId": coerce_text(resolved_by_turn_id),
                "resolvedByPromptPreview": resolved_by_prompt_preview or coerce_text(prompt_preview),
                "resolvedByCandidateId": coerce_text(resolved_by_candidate_id),
                "resolutionSummary": summary_text,
                "summary": summary_text,
            }
        )
        append_jsonl(workspace / LEARNING_OPPORTUNITIES_REL, resolution_record)
        resolved_records.append(resolution_record)
    state = write_opportunity_state(workspace, build_opportunity_rollup_state(workspace))
    return {
        "status": "PASS",
        "reason": summary_text,
        "resolvedRecords": resolved_records,
        "state": state,
    }


def candidate_was_live_applied(workspace: pathlib.Path, candidate: dict[str, Any] | None) -> bool:
    item = normalize_candidate_record(candidate if isinstance(candidate, dict) else {})
    status = coerce_text(item.get("status"))
    candidate_id = coerce_text(item.get("candidateId"))
    if status in {"canary_active", "promoted"}:
        return True
    if coerce_text(item.get("backupRecordPath")) or (workspace / LEARNING_ROLLBACK_MANIFESTS_REL / f"{candidate_id}.json").exists():
        return True
    if any(
        isinstance(run, dict) and coerce_text(run.get("candidateId")) == candidate_id
        for run in (load_canary_state(workspace).get("runs") if isinstance(load_canary_state(workspace).get("runs"), list) else [])
    ):
        return True
    for row in read_jsonl(workspace / APPLY_ATTEMPTS_REL):
        if isinstance(row, dict) and coerce_text(row.get("candidateId")) == candidate_id:
            return True
    return False


def candidate_source_opportunities_resolved(workspace: pathlib.Path, candidate: dict[str, Any] | None) -> bool:
    item = normalize_candidate_record(candidate if isinstance(candidate, dict) else {})
    source_ids = {coerce_text(value) for value in coerce_string_list(item.get("sourceOpportunityIds"), max_items=24) if coerce_text(value)}
    matched = False
    if source_ids:
        for row in read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL):
            if not isinstance(row, dict):
                continue
            record = normalize_opportunity_record(row)
            if coerce_text(record.get("opportunityId")) not in source_ids:
                continue
            matched = True
            if not matching_opportunity_is_resolved(workspace, record):
                return False
    if matched:
        return True
    fallback_specs = {
        "mutation_phrase_overlay": [("mutation_phrase_miss", "mutation_classifier")],
        "consult_taxonomy_overlay": [("consult_fallback_miss", "consult_classifier")],
        "execution_proof_overlay": [
            ("execution_proof_miss", "mutation_verifier"),
            ("false_completion_claim", "mutation_verifier"),
        ],
        "reply_surface_overlay": [
            ("outbound_action_miss", "operator_action_bridge"),
            ("candidate_transport_residue", "backvoice_transport"),
        ],
    }.get(coerce_text(item.get("candidateClass")), [])
    prompt_preview = coerce_text(item.get("sourcePromptPreview"))
    for opportunity_class, target_subsystem in fallback_specs:
        latest = latest_matching_opportunity_event(
            workspace,
            opportunity_class=opportunity_class,
            target_subsystem=target_subsystem,
            prompt_preview=prompt_preview,
        )
        if not latest:
            continue
        matched = True
        if coerce_text(latest.get("status")) != "resolved":
            return False
    return matched


def candidate_is_superseded_by_repaired_truth(workspace: pathlib.Path, candidate: dict[str, Any] | None) -> bool:
    item = normalize_candidate_record(candidate if isinstance(candidate, dict) else {})
    if coerce_text(item.get("status")) not in {"rejected", "rolled_back", "demoted"}:
        return False
    return candidate_source_opportunities_resolved(workspace, item)


def write_candidate_superseded_terminal_state(
    workspace: pathlib.Path,
    candidate_id: str,
    *,
    source_ref: str = "",
    summary: str = "",
) -> dict[str, Any]:
    candidate = next((item for item in load_candidates(workspace) if coerce_text(item.get("candidateId")) == candidate_id), {})
    if not candidate:
        return {"status": "FAIL", "reason": f"unknown candidate {candidate_id}"}
    normalized = normalize_candidate_record(candidate)
    current_status = coerce_text(normalized.get("status"))
    if current_status in {"canary_active", "promoted"}:
        return rollback_candidate(workspace, candidate_id, source_ref=source_ref or "superseded_by_repaired_truth")
    if current_status == "rolled_back" and candidate_was_live_applied(workspace, normalized):
        return {"status": "SKIP", "reason": "candidate_already_rolled_back", "candidate": normalized}
    if current_status in {"demoted", "rejected"}:
        return {"status": "SKIP", "reason": "candidate_already_terminal", "candidate": normalized}
    updated_candidate = write_candidate(
        workspace,
        {
            **normalized,
            "status": "rejected",
            "updatedAt": now_iso(),
        },
    )
    registry = load_registry_state(workspace)
    entries = [normalize_candidate_record(item) for item in (registry.get("entries") if isinstance(registry.get("entries"), list) else []) if isinstance(item, dict)]
    entries = [item for item in entries if coerce_text(item.get("candidateId")) != candidate_id]
    entries.insert(0, updated_candidate)
    registry_payload: dict[str, Any] = {
        "entries": entries[:120],
        "summary": normalize_preview(summary or f"Rejected superseded 11D candidate {candidate_id}.", 220),
    }
    if coerce_text(((registry.get("latestRollback") or {}) if isinstance(registry.get("latestRollback"), dict) else {}).get("candidateId")) == candidate_id:
        registry_payload["latestRollback"] = {}
    write_registry_state(workspace, registry_payload)
    update_experiment_status(
        workspace,
        updated_candidate,
        status="rejected",
        summary=summary or f"Rejected superseded 11D candidate {candidate_id}.",
        authority_class=coerce_text(updated_candidate.get("authorityClass")),
    )
    append_candidate_event(
        workspace,
        {
            **updated_candidate,
            "eventType": "candidate_rejected",
            "sourceRef": source_ref,
        },
    )
    append_promotion_decision(
        workspace,
        {
            "candidateId": candidate_id,
            "decision": "rejected",
            "authorityClass": coerce_text(updated_candidate.get("authorityClass")),
            "summary": summary or f"Rejected superseded 11D candidate {candidate_id}.",
        },
    )
    return {"status": "PASS", "candidate": updated_candidate}


def supersede_candidates_for_prompt(
    workspace: pathlib.Path,
    *,
    prompt_preview: Any,
    candidate_classes: list[str] | tuple[str, ...],
    source_ref: str = "",
    summary: str = "",
) -> dict[str, Any]:
    target_prompt = normalize_opportunity_prompt_identity(prompt_preview)
    updated: list[dict[str, Any]] = []
    for raw in load_candidates(workspace):
        candidate = normalize_candidate_record(raw)
        if coerce_text(candidate.get("candidateClass")) not in set(candidate_classes):
            continue
        if normalize_opportunity_prompt_identity(candidate.get("sourcePromptPreview")) != target_prompt:
            continue
        result = write_candidate_superseded_terminal_state(
            workspace,
            coerce_text(candidate.get("candidateId")),
            source_ref=source_ref,
            summary=summary or f"Superseded by repaired controller truth: {coerce_text(prompt_preview)}",
        )
        updated_candidate = result.get("candidate") if isinstance(result.get("candidate"), dict) else {}
        if updated_candidate:
            updated.append(updated_candidate)
    return {"updatedCandidates": updated}


def severity_rank(value: Any) -> int:
    severity = coerce_text(value).lower()
    return {"low": 1, "medium": 2, "high": 3, "critical": 4}.get(severity, 2)


def aggregate_opportunity_key(record: dict[str, Any]) -> str:
    item = normalize_opportunity_record(record)
    if (
        coerce_text(item.get("opportunityClass")) == "outbound_action_miss"
        and coerce_text(item.get("targetSubsystem")) == "operator_action_bridge"
    ):
        prompt_key = normalize_preview(coerce_text(item.get("rawPromptPreview")).lower(), 220)
        semantic = "|".join(
            [
                coerce_text(item.get("opportunityClass")),
                coerce_text(item.get("targetSubsystem")),
                prompt_key,
            ]
        ).strip("|")
        if semantic:
            return semantic
    primary = "|".join(
        [
            coerce_text(item.get("opportunityClass")),
            coerce_text(item.get("targetSubsystem")),
            coerce_text(item.get("sourceRef")),
        ]
    ).strip("|")
    if primary:
        return primary
    fallback = "|".join(
        [
            coerce_text(item.get("opportunityClass")),
            coerce_text(item.get("targetSubsystem")),
            coerce_text(item.get("rawPromptPreview")),
        ]
    ).strip("|")
    return fallback or coerce_text(item.get("opportunityId"))


def default_opportunity_group() -> dict[str, Any]:
    return {
        "aggregateKey": "",
        "sourceLane": "",
        "opportunityClass": "",
        "targetSubsystem": "",
        "candidateClass": "",
        "sourceRef": "",
        "latestTrustTier": "tier1_main_truth",
        "latestExpectedBehavior": {},
        "latestActualBehavior": {},
        "firstOpenedAt": "",
        "lastOpenedAt": "",
        "repeatCount": 0,
        "highestSeverity": "medium",
        "latestSummary": "",
        "latestRawPromptPreview": "",
        "latestEvidenceRefs": [],
        "latestSessionKey": "",
        "latestTurnId": "",
        "status": "open",
        "resolvedAt": "",
        "resolutionReason": "",
        "resolvedByTurnId": "",
        "resolvedByPromptPreview": "",
        "resolvedByCandidateId": "",
        "resolutionSummary": "",
        "historicalResidue": False,
        "suppressedReason": "",
        "linkedCandidateId": "",
        "linkedCandidateStatus": "",
        "linkedAuthorityClass": "",
        "progressState": "",
        "progressSummary": "",
        "progressNextAction": "",
    }


def normalize_opportunity_group(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_opportunity_group()
    out = {**base, **payload}
    out["aggregateKey"] = coerce_text(out.get("aggregateKey"))
    out["sourceLane"] = coerce_text(out.get("sourceLane")) or "main"
    out["opportunityClass"] = coerce_text(out.get("opportunityClass"))
    out["targetSubsystem"] = coerce_text(out.get("targetSubsystem"))
    out["candidateClass"] = coerce_text(out.get("candidateClass"))
    out["sourceRef"] = coerce_text(out.get("sourceRef"))
    trust_tier = coerce_text(out.get("latestTrustTier"))
    out["latestTrustTier"] = trust_tier if trust_tier in TRUST_TIERS else "tier1_main_truth"
    out["latestExpectedBehavior"] = out.get("latestExpectedBehavior") if isinstance(out.get("latestExpectedBehavior"), dict) else {}
    out["latestActualBehavior"] = out.get("latestActualBehavior") if isinstance(out.get("latestActualBehavior"), dict) else {}
    out["firstOpenedAt"] = coerce_text(out.get("firstOpenedAt"))
    out["lastOpenedAt"] = coerce_text(out.get("lastOpenedAt"))
    out["repeatCount"] = max(0, int(out.get("repeatCount") or 0))
    severity = coerce_text(out.get("highestSeverity")).lower()
    out["highestSeverity"] = severity if severity in SEVERITIES else "medium"
    out["latestSummary"] = normalize_preview(out.get("latestSummary"), 220)
    out["latestRawPromptPreview"] = normalize_preview(out.get("latestRawPromptPreview"), 220)
    out["latestEvidenceRefs"] = coerce_string_list(out.get("latestEvidenceRefs"), max_items=16)
    out["latestSessionKey"] = coerce_text(out.get("latestSessionKey"))
    out["latestTurnId"] = coerce_text(out.get("latestTurnId"))
    status = coerce_text(out.get("status")).lower()
    out["status"] = status if status in OPPORTUNITY_STATUSES else "open"
    out["resolvedAt"] = coerce_text(out.get("resolvedAt"))
    out["resolutionReason"] = coerce_text(out.get("resolutionReason"))
    out["resolvedByTurnId"] = coerce_text(out.get("resolvedByTurnId"))
    out["resolvedByPromptPreview"] = normalize_preview(out.get("resolvedByPromptPreview"), 220)
    out["resolvedByCandidateId"] = coerce_text(out.get("resolvedByCandidateId"))
    out["resolutionSummary"] = normalize_preview(out.get("resolutionSummary"), 220)
    out["historicalResidue"] = bool(out.get("historicalResidue"))
    out["suppressedReason"] = coerce_text(out.get("suppressedReason"))
    out["linkedCandidateId"] = coerce_text(out.get("linkedCandidateId"))
    out["linkedCandidateStatus"] = coerce_text(out.get("linkedCandidateStatus"))
    out["linkedAuthorityClass"] = coerce_text(out.get("linkedAuthorityClass"))
    out["progressState"] = coerce_text(out.get("progressState"))
    out["progressSummary"] = normalize_preview(out.get("progressSummary"), 220)
    out["progressNextAction"] = normalize_preview(out.get("progressNextAction"), 220)
    return out


def default_opportunity_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_opportunity_state_v1",
        "available": False,
        "recentOpenOpportunities": [],
        "recentOpenOpportunityGroups": [],
        "opportunityCount": 0,
        "openCount": 0,
        "openAggregateCount": 0,
        "duplicateSuppressedCount": 0,
        "historicalSuppressedCount": 0,
        "resolvedSuppressedCount": 0,
        "latestOpportunity": {},
        "latestAggregateOpportunity": {},
        "learningResidueSummary": "",
        "summary": "No 11D learning opportunities are currently open.",
        "statePath": str(LEARNING_OPPORTUNITY_STATE_REL),
        "eventsPath": str(LEARNING_OPPORTUNITIES_REL),
        "lastUpdatedAt": "",
    }


def normalize_opportunity_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_opportunity_state()
    recent = [
        normalize_opportunity_record(item)
        for item in (payload.get("recentOpenOpportunities") if isinstance(payload.get("recentOpenOpportunities"), list) else [])
        if isinstance(item, dict)
    ][:20]
    groups = [
        normalize_opportunity_group(item)
        for item in (payload.get("recentOpenOpportunityGroups") if isinstance(payload.get("recentOpenOpportunityGroups"), list) else [])
        if isinstance(item, dict)
    ][:20]
    latest = normalize_opportunity_record(payload.get("latestOpportunity"))
    latest_group = normalize_opportunity_group(payload.get("latestAggregateOpportunity"))
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        summary = normalize_preview(f"{len(groups)} open 11D opportunity groups.", 220) if groups else base["summary"]
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "available": bool(groups or recent or coerce_text(latest.get("opportunityId"))),
        "recentOpenOpportunities": recent,
        "recentOpenOpportunityGroups": groups,
        "opportunityCount": max(0, int(payload.get("opportunityCount") or len(recent))),
        "openCount": max(0, int(payload.get("openCount") or len([item for item in recent if coerce_text(item.get("status")) == "open"]))),
        "openAggregateCount": max(0, int(payload.get("openAggregateCount") or len(groups))),
        "duplicateSuppressedCount": max(0, int(payload.get("duplicateSuppressedCount") or 0)),
        "historicalSuppressedCount": max(0, int(payload.get("historicalSuppressedCount") or 0)),
        "resolvedSuppressedCount": max(0, int(payload.get("resolvedSuppressedCount") or 0)),
        "latestOpportunity": latest if coerce_text(latest.get("opportunityId")) else (recent[0] if recent else {}),
        "latestAggregateOpportunity": latest_group if coerce_text(latest_group.get("aggregateKey")) else (groups[0] if groups else {}),
        "learningResidueSummary": normalize_preview(payload.get("learningResidueSummary"), 220),
        "summary": summary,
        "statePath": coerce_text(payload.get("statePath")) or base["statePath"],
        "eventsPath": coerce_text(payload.get("eventsPath")) or base["eventsPath"],
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def default_opportunity_compaction_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_opportunity_compaction_state_v1",
        "available": False,
        "lastCompactedAt": "",
        "lastArchivePath": "",
        "archivedRowCount": 0,
        "keptRowCount": 0,
        "totalRowCountBefore": 0,
        "totalRowCountAfter": 0,
        "dedupedOpportunityIdCount": 0,
        "summary": "11D opportunity compaction has not run yet.",
        "statePath": str(LEARNING_OPPORTUNITY_COMPACTION_STATE_REL),
        "eventsPath": str(LEARNING_OPPORTUNITY_COMPACTION_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_opportunity_compaction_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_opportunity_compaction_state()
    out = {**base, **payload}
    out["kind"] = base["kind"]
    out["available"] = bool(out.get("available"))
    out["lastCompactedAt"] = coerce_text(out.get("lastCompactedAt"))
    out["lastArchivePath"] = coerce_text(out.get("lastArchivePath"))
    out["archivedRowCount"] = max(0, int(out.get("archivedRowCount") or 0))
    out["keptRowCount"] = max(0, int(out.get("keptRowCount") or 0))
    out["totalRowCountBefore"] = max(0, int(out.get("totalRowCountBefore") or 0))
    out["totalRowCountAfter"] = max(0, int(out.get("totalRowCountAfter") or 0))
    out["dedupedOpportunityIdCount"] = max(0, int(out.get("dedupedOpportunityIdCount") or 0))
    out["summary"] = normalize_preview(out.get("summary"), 220) or base["summary"]
    out["statePath"] = str(LEARNING_OPPORTUNITY_COMPACTION_STATE_REL)
    out["eventsPath"] = str(LEARNING_OPPORTUNITY_COMPACTION_EVENTS_REL)
    out["lastUpdatedAt"] = coerce_text(out.get("lastUpdatedAt"))
    return out


def default_candidate_compaction_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_candidate_compaction_state_v1",
        "available": False,
        "lastCompactedAt": "",
        "lastArchivePath": "",
        "archivedCandidateCount": 0,
        "keptCandidateCount": 0,
        "totalCandidateCountBefore": 0,
        "totalCandidateCountAfter": 0,
        "archivedExperimentCount": 0,
        "archivedReviewCount": 0,
        "summary": "11D candidate compaction has not run yet.",
        "statePath": str(LEARNING_CANDIDATE_COMPACTION_STATE_REL),
        "eventsPath": str(LEARNING_CANDIDATE_COMPACTION_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_candidate_compaction_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_candidate_compaction_state()
    out = {**base, **payload}
    out["kind"] = base["kind"]
    out["available"] = bool(out.get("available"))
    out["lastCompactedAt"] = coerce_text(out.get("lastCompactedAt"))
    out["lastArchivePath"] = coerce_text(out.get("lastArchivePath"))
    out["archivedCandidateCount"] = max(0, int(out.get("archivedCandidateCount") or 0))
    out["keptCandidateCount"] = max(0, int(out.get("keptCandidateCount") or 0))
    out["totalCandidateCountBefore"] = max(0, int(out.get("totalCandidateCountBefore") or 0))
    out["totalCandidateCountAfter"] = max(0, int(out.get("totalCandidateCountAfter") or 0))
    out["archivedExperimentCount"] = max(0, int(out.get("archivedExperimentCount") or 0))
    out["archivedReviewCount"] = max(0, int(out.get("archivedReviewCount") or 0))
    out["summary"] = normalize_preview(out.get("summary"), 220) or base["summary"]
    out["statePath"] = str(LEARNING_CANDIDATE_COMPACTION_STATE_REL)
    out["eventsPath"] = str(LEARNING_CANDIDATE_COMPACTION_EVENTS_REL)
    out["lastUpdatedAt"] = coerce_text(out.get("lastUpdatedAt"))
    return out


def effective_phase_id(workspace: pathlib.Path, record: dict[str, Any]) -> str:
    return coerce_text(record.get("planPhaseId")) or infer_plan_phase_id(workspace, record)


def default_candidate_record() -> dict[str, Any]:
    return {
        "candidateId": "",
        "status": "pending_review",
        "candidateClass": "",
        "targetSubsystem": "",
        "sourceOpportunityIds": [],
        "trustTier": "tier1_main_truth",
        "severity": "medium",
        "summary": "",
        "overlaySpec": {},
        "runtimeRecipe": {},
        "preconditions": [],
        "replayCases": [],
        "postChecks": [],
        "rollbackHandle": {},
        "sameSessionRetryAllowed": False,
        "sameSessionRetryClass": "none",
        "planPhaseId": "",
        "allowlistedWriteTargets": [],
        "createdAt": "",
        "updatedAt": "",
        "promotedAt": "",
        "rollbackTo": "",
        "evalReportPath": "",
        "canaryThreshold": 0,
        "canaryMatchedCount": 0,
        "canaryPassCount": 0,
        "sourcePromptPreview": "",
        "authorityClass": "",
        "managedBy11D": False,
        "experimentId": "",
        "backupRecordPath": "",
        "postApplyVerificationPlan": {},
        "proofBarrierClass": "",
        "proofBarrierSummary": "",
        "proofBarrierRefs": [],
        "claimClosureCap": "",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
    }


def candidate_proof_barrier(candidate_class: str, target_subsystem: str) -> dict[str, Any]:
    normalized_class = coerce_text(candidate_class)
    normalized_target = coerce_text(target_subsystem)
    if normalized_target == "operator_action_bridge":
        return {
            "proofBarrierClass": "live_branch_send_required",
            "proofBarrierSummary": "Behavior overlays may promote, but canonical closure stays below implemented_and_proven until matching live branch send proof exists.",
            "proofBarrierRefs": ["brain/_state/lifecycle/outbound-action-state.json", "brain/_state/lifecycle/outbound-action-proofs"],
            "claimClosureCap": "implemented_but_unproven",
        }
    if normalized_target == "consult_classifier" or (normalized_target == "reply_surface" and normalized_class in {"consult_taxonomy_overlay", "reply_surface_overlay"}):
        return {
            "proofBarrierClass": "visible_consult_provenance_required",
            "proofBarrierSummary": "Behavior overlays may promote, but canonical closure stays below implemented_and_proven until the visible reply provenance matches a fresh consult artifact chain.",
            "proofBarrierRefs": ["brain/_state/lifecycle/backvoice-worker-events.jsonl", "brain/_state/lifecycle/backvoice-requests", "brain/_state/lifecycle/backvoice-replies"],
            "claimClosureCap": "implemented_but_unproven",
        }
    return {
        "proofBarrierClass": "",
        "proofBarrierSummary": "",
        "proofBarrierRefs": [],
        "claimClosureCap": "",
    }


def normalize_candidate_record(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_candidate_record()
    out = {**base, **payload}
    has_identity = payload_has_candidate_identity(payload)
    candidate_id = coerce_text(out.get("candidateId"))
    if not candidate_id and has_identity:
        candidate_id = f"{MANAGED_CANDIDATE_PREFIX}{text_hash('|'.join(coerce_string_list(out.get('sourceOpportunityIds')) or [coerce_text(out.get('candidateClass')), coerce_text(out.get('summary'))]))[:12]}"
    out["candidateId"] = candidate_id
    status = coerce_text(out.get("status"))
    out["status"] = status if status in CANDIDATE_STATUSES else "pending_review"
    candidate_class = coerce_text(out.get("candidateClass"))
    out["candidateClass"] = candidate_class if candidate_class in CANDIDATE_CLASSES else ("" if not has_identity else "route_overlay")
    out["targetSubsystem"] = coerce_text(out.get("targetSubsystem")) or "controller"
    trust_tier = coerce_text(out.get("trustTier"))
    out["trustTier"] = trust_tier if trust_tier in TRUST_TIERS else "tier1_main_truth"
    severity = coerce_text(out.get("severity")).lower()
    out["severity"] = severity if severity in SEVERITIES else "medium"
    retry_class = coerce_text(out.get("sameSessionRetryClass"))
    managed = bool(out.get("managedBy11D")) or candidate_is_managed(payload)
    out["managedBy11D"] = managed
    authority_class = coerce_text(out.get("authorityClass"))
    inferred_authority = infer_candidate_authority_class(out["candidateClass"], out["trustTier"], out["targetSubsystem"]) if out["candidateClass"] else ""
    if authority_class not in {"proposal_only", "scoped_apply_canary", "supervisor_apply_required"}:
        authority_class = inferred_authority
    elif inferred_authority == "proposal_only":
        authority_class = "proposal_only"
    elif inferred_authority == "supervisor_apply_required" and authority_class == "scoped_apply_canary":
        authority_class = "supervisor_apply_required"
    out["authorityClass"] = authority_class
    inferred_retry_class = infer_same_session_retry_class(out["candidateClass"], authority_class)
    out["sameSessionRetryClass"] = retry_class if retry_class in RETRY_CLASSES else inferred_retry_class
    out["sameSessionRetryAllowed"] = bool(out.get("sameSessionRetryAllowed")) and out["sameSessionRetryClass"] != "none"
    if out["sameSessionRetryClass"] == "none":
        out["sameSessionRetryAllowed"] = False
    if authority_class == "proposal_only" and out["status"] in {"canary_active", "promoted"} and not candidate_is_internal_only(out["candidateClass"], out["targetSubsystem"]):
        out["status"] = "evaluated_pass"
    out["planPhaseId"] = coerce_text(out.get("planPhaseId"))
    out["sourceOpportunityIds"] = coerce_string_list(out.get("sourceOpportunityIds"), max_items=24)
    out["allowlistedWriteTargets"] = coerce_string_list(out.get("allowlistedWriteTargets"), max_items=16)
    out["preconditions"] = coerce_string_list(out.get("preconditions"), max_items=16)
    out["postChecks"] = coerce_string_list(out.get("postChecks"), max_items=16)
    out["overlaySpec"] = out.get("overlaySpec") if isinstance(out.get("overlaySpec"), dict) else {}
    out["runtimeRecipe"] = out.get("runtimeRecipe") if isinstance(out.get("runtimeRecipe"), dict) else {}
    out["rollbackHandle"] = out.get("rollbackHandle") if isinstance(out.get("rollbackHandle"), dict) else {}
    out["postApplyVerificationPlan"] = out.get("postApplyVerificationPlan") if isinstance(out.get("postApplyVerificationPlan"), dict) else {}
    out["replayCases"] = [item for item in (out.get("replayCases") if isinstance(out.get("replayCases"), list) else []) if isinstance(item, dict)][:24]
    out["summary"] = normalize_preview(out.get("summary"), 220) or (normalize_preview(f"{out['candidateClass']} for {out['targetSubsystem']}", 220) if has_identity else "")
    out["createdAt"] = coerce_text(out.get("createdAt")) or now_iso()
    out["updatedAt"] = coerce_text(out.get("updatedAt")) or out["createdAt"]
    out["promotedAt"] = coerce_text(out.get("promotedAt"))
    out["rollbackTo"] = coerce_text(out.get("rollbackTo"))
    out["evalReportPath"] = coerce_text(out.get("evalReportPath"))
    out["canaryThreshold"] = max(0, int(out.get("canaryThreshold") or 0))
    out["canaryMatchedCount"] = max(0, int(out.get("canaryMatchedCount") or 0))
    out["canaryPassCount"] = max(0, int(out.get("canaryPassCount") or 0))
    out["sourcePromptPreview"] = normalize_preview(out.get("sourcePromptPreview"), 220)
    out["experimentId"] = coerce_text(out.get("experimentId")) or candidate_experiment_id(out)
    out["backupRecordPath"] = coerce_text(out.get("backupRecordPath"))
    proof_barrier = candidate_proof_barrier(out["candidateClass"], out["targetSubsystem"])
    out["proofBarrierClass"] = coerce_text(out.get("proofBarrierClass")) or coerce_text(proof_barrier.get("proofBarrierClass"))
    out["proofBarrierSummary"] = normalize_preview(out.get("proofBarrierSummary"), 220) or normalize_preview(proof_barrier.get("proofBarrierSummary"), 220)
    out["proofBarrierRefs"] = coerce_string_list(out.get("proofBarrierRefs"), max_items=8) or coerce_string_list(proof_barrier.get("proofBarrierRefs"), max_items=8)
    cap = coerce_text(out.get("claimClosureCap")) or coerce_text(proof_barrier.get("claimClosureCap"))
    out["claimClosureCap"] = cap if cap in {"implemented_but_unproven", "partial", "contradicted"} else ""
    out["originClass"] = normalize_origin_class(out.get("originClass"), "operator")
    out["visibilityClass"] = normalize_visibility_class(out.get("visibilityClass"), "operator_visible")
    out["originRef"] = normalize_origin_ref(out.get("originRef"))
    hidden_contract = hidden_synthetic_prompt_contract(
        out.get("sourcePromptPreview"),
        origin_ref=out.get("originRef") or out.get("candidateId"),
    )
    if hidden_contract:
        out["originClass"] = hidden_contract["origin_class"]
        out["visibilityClass"] = hidden_contract["visibility_class"]
        out["originRef"] = hidden_contract["origin_ref"]
    return out


def default_registry_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_registry_v1",
        "entries": [],
        "legacyEntryCount": 0,
        "latestPromotion": {},
        "latestRollback": {},
        "latestDemotion": {},
        "summary": "No 11D candidates are promoted or canary-active.",
        "statePath": str(LEARNING_REGISTRY_REL),
        "lastUpdatedAt": "",
    }


def normalize_registry_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    all_entries = [
        normalize_candidate_record(item)
        for item in (payload.get("entries") if isinstance(payload.get("entries"), list) else [])
        if isinstance(item, dict)
    ][:120]
    entries = [
        item
        for item in all_entries
        if bool(item.get("managedBy11D"))
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
    ]
    latest_promotion = normalize_candidate_record(payload.get("latestPromotion"))
    latest_rollback = normalize_candidate_record(payload.get("latestRollback"))
    latest_demotion = normalize_candidate_record(payload.get("latestDemotion"))
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        promoted = len([item for item in entries if coerce_text(item.get("status")) == "promoted"])
        canary = len([item for item in entries if coerce_text(item.get("status")) == "canary_active"])
        hidden = max(0, len(all_entries) - len(entries))
        summary = normalize_preview(
            f"11D registry tracks {promoted} promoted and {canary} canary-active candidates." + (f" {hidden} legacy entries are hidden." if hidden else ""),
            220,
        )
    return {
        "kind": coerce_text(payload.get("kind")) or "me_anna_11d_registry_v1",
        "entries": entries,
        "legacyEntryCount": max(0, len(all_entries) - len(entries)),
        "latestPromotion": latest_promotion if bool(latest_promotion.get("managedBy11D")) and coerce_text(latest_promotion.get("candidateId")) and coerce_text(latest_promotion.get("status")) == "promoted" and visible_in_normal_surfaces(latest_promotion.get("originClass"), latest_promotion.get("visibilityClass"), include_synthetic=False) else {},
        "latestRollback": latest_rollback if bool(latest_rollback.get("managedBy11D")) and coerce_text(latest_rollback.get("candidateId")) and coerce_text(latest_rollback.get("status")) == "rolled_back" and visible_in_normal_surfaces(latest_rollback.get("originClass"), latest_rollback.get("visibilityClass"), include_synthetic=False) else {},
        "latestDemotion": latest_demotion if bool(latest_demotion.get("managedBy11D")) and coerce_text(latest_demotion.get("candidateId")) and coerce_text(latest_demotion.get("status")) == "demoted" and visible_in_normal_surfaces(latest_demotion.get("originClass"), latest_demotion.get("visibilityClass"), include_synthetic=False) else {},
        "summary": summary,
        "statePath": coerce_text(payload.get("statePath")) or str(LEARNING_REGISTRY_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def default_canary_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_canary_state_v1",
        "runs": [],
        "summary": "No 11D canaries are currently active.",
        "statePath": str(LEARNING_CANARY_STATE_REL),
        "lastUpdatedAt": "",
    }


def normalize_canary_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    runs = [
        normalize_candidate_record(item)
        for item in (payload.get("runs") if isinstance(payload.get("runs"), list) else [])
        if isinstance(item, dict)
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
    ][:120]
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        active = len([item for item in runs if coerce_text(item.get("status")) == "canary_active"])
        summary = normalize_preview(f"{active} 11D canary candidate(s) are active.", 220) if active else "No 11D canaries are currently active."
    return {
        "kind": coerce_text(payload.get("kind")) or "me_anna_11d_canary_state_v1",
        "runs": runs,
        "summary": summary,
        "statePath": coerce_text(payload.get("statePath")) or str(LEARNING_CANARY_STATE_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def default_reconcile_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_reconcile_state_v1",
        "available": False,
        "lastRunAt": "",
        "lastRunStatus": "never_run",
        "lastRunSummary": "",
        "lastCandidateIds": [],
        "summary": "11D reconcile has not run yet.",
        "statePath": str(LEARNING_RECONCILE_STATE_REL),
        "eventsPath": str(LEARNING_RECONCILE_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_reconcile_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_reconcile_state()
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "available": bool(payload.get("available")) or bool(coerce_text(payload.get("lastRunAt"))),
        "lastRunAt": coerce_text(payload.get("lastRunAt")),
        "lastRunStatus": coerce_text(payload.get("lastRunStatus")) or "never_run",
        "lastRunSummary": normalize_preview(payload.get("lastRunSummary"), 220),
        "lastCandidateIds": coerce_string_list(payload.get("lastCandidateIds"), max_items=16),
        "summary": normalize_preview(payload.get("summary"), 220) or base["summary"],
        "statePath": coerce_text(payload.get("statePath")) or base["statePath"],
        "eventsPath": coerce_text(payload.get("eventsPath")) or base["eventsPath"],
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def normalize_census_group(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    posture = coerce_text(payload.get("postureClass"))
    recommended = coerce_text(payload.get("recommendedAction"))
    raw_prompt_source = coerce_text(payload.get("rawPromptPreview"))
    raw_prompt_preview = normalize_preview(raw_prompt_source, 220)
    canonical_prompt_identity = normalize_group_prompt_identity(
        payload.get("canonicalPromptIdentity") or payload.get("canonicalPromptPreview") or raw_prompt_source,
        max_chars=600,
    )
    canonical_prompt_preview = normalize_group_prompt_identity(
        payload.get("canonicalPromptPreview") or canonical_prompt_identity or raw_prompt_source,
        max_chars=320,
    )
    return {
        "aggregateKey": coerce_text(payload.get("aggregateKey")),
        "opportunityClass": coerce_text(payload.get("opportunityClass")),
        "targetSubsystem": coerce_text(payload.get("targetSubsystem")),
        "rawPromptPreview": raw_prompt_preview,
        "canonicalPromptIdentity": canonical_prompt_identity,
        "canonicalPromptPreview": canonical_prompt_preview,
        "sourceRef": coerce_text(payload.get("sourceRef")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "openedAt": coerce_text(payload.get("openedAt")),
        "latestActualBehavior": payload.get("latestActualBehavior") if isinstance(payload.get("latestActualBehavior"), dict) else {},
        "latestEvidenceRefs": coerce_string_list(payload.get("latestEvidenceRefs"), max_items=16),
        "currentTruthClass": coerce_text(payload.get("currentTruthClass")),
        "postureClass": posture if posture in CENSUS_POSTURE_CLASSES else "uncertain_manual_review",
        "recommendedAction": recommended if recommended in CENSUS_RECOMMENDED_ACTIONS else "manual_review",
        "reasonSummary": normalize_preview(payload.get("reasonSummary"), 220),
    }


def normalize_census_group_identity(value: Any) -> dict[str, Any]:
    item = normalize_census_group(value)
    group_class = coerce_text(item.get("opportunityClass"))
    target_subsystem = coerce_text(item.get("targetSubsystem"))
    prompt_identity = normalize_group_prompt_identity(
        item.get("canonicalPromptIdentity") or item.get("canonicalPromptPreview") or item.get("rawPromptPreview"),
        max_chars=600,
    )
    prompt_preview = normalize_group_prompt_identity(
        prompt_identity or item.get("canonicalPromptPreview") or item.get("rawPromptPreview"),
        max_chars=600,
    )
    label = normalize_preview(
        " / ".join(
            [
                group_class.replace("_", " ") if group_class else "",
                target_subsystem.replace("_", " ") if target_subsystem else "",
                prompt_preview,
            ]
        ),
        720,
    )
    return {
        "groupKey": coerce_text(item.get("aggregateKey")),
        "groupClass": group_class,
        "targetSubsystem": target_subsystem,
        "canonicalPromptIdentity": prompt_identity,
        "promptPreview": prompt_preview,
        "reasonSummary": normalize_preview(item.get("reasonSummary"), 180),
        "postureClass": coerce_text(item.get("postureClass")),
        "recommendedAction": coerce_text(item.get("recommendedAction")),
        "sourceRef": coerce_text(item.get("sourceRef")),
        "label": label,
    }


def build_latest_open_canonical_groups(groups: list[dict[str, Any]] | None, count: int) -> list[dict[str, Any]]:
    rows = groups if isinstance(groups, list) else []
    limit = max(0, int(count or 0))
    if limit <= 0:
        limit = len(rows)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in rows:
        identity = normalize_census_group_identity(item)
        key = coerce_text(identity.get("groupKey"))
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(identity)
        if limit and len(out) >= limit:
            break
    return out


def default_ledger_census_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_ledger_census_state_v1",
        "available": False,
        "snapshotAt": "",
        "sourceRef": "",
        "totalLedgerRows": 0,
        "canonicalGroupCount": 0,
        "latestOpenGroupCount": 0,
        "latestResolvedGroupCount": 0,
        "latestOpenByClass": {},
        "latestOpenByTarget": {},
        "latestOpenByPosture": {},
        "latestOpenByRecommendedAction": {},
        "allClassifiedGroups": [],
        "topUnresolvedGroups": [],
        "latestOpenCanonicalGroups": [],
        "latestOpenCanonicalGroupsSummary": "",
        "summary": "11D ledger census has not run yet.",
        "statePath": str(LEARNING_LEDGER_CENSUS_STATE_REL),
        "eventsPath": str(LEARNING_LEDGER_CENSUS_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_ledger_census_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_ledger_census_state()
    latest_open_count = max(0, int(payload.get("latestOpenGroupCount") or 0))
    all_groups = [
        normalize_census_group(item)
        for item in (payload.get("allClassifiedGroups") if isinstance(payload.get("allClassifiedGroups"), list) else [])
        if isinstance(item, dict)
    ]
    top_unresolved_groups = [
        normalize_census_group(item)
        for item in (payload.get("topUnresolvedGroups") if isinstance(payload.get("topUnresolvedGroups"), list) else [])
        if isinstance(item, dict)
    ][:80]
    latest_open_groups = build_latest_open_canonical_groups(
        top_unresolved_groups if top_unresolved_groups else all_groups,
        latest_open_count,
    )
    latest_open_groups_summary = normalize_preview(
        " / ".join(
            [
                coerce_text(item.get("label"))
                or coerce_text(item.get("promptPreview"))
                or coerce_text(item.get("groupKey"))
                for item in latest_open_groups[:4]
                if isinstance(item, dict)
            ]
        ),
        220,
    )
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "available": bool(payload.get("available")) or bool(coerce_text(payload.get("snapshotAt"))),
        "snapshotAt": coerce_text(payload.get("snapshotAt")),
        "sourceRef": coerce_text(payload.get("sourceRef")),
        "totalLedgerRows": max(0, int(payload.get("totalLedgerRows") or 0)),
        "canonicalGroupCount": max(0, int(payload.get("canonicalGroupCount") or 0)),
        "latestOpenGroupCount": latest_open_count,
        "latestResolvedGroupCount": max(0, int(payload.get("latestResolvedGroupCount") or 0)),
        "latestOpenByClass": dict(payload.get("latestOpenByClass")) if isinstance(payload.get("latestOpenByClass"), dict) else {},
        "latestOpenByTarget": dict(payload.get("latestOpenByTarget")) if isinstance(payload.get("latestOpenByTarget"), dict) else {},
        "latestOpenByPosture": dict(payload.get("latestOpenByPosture")) if isinstance(payload.get("latestOpenByPosture"), dict) else {},
        "latestOpenByRecommendedAction": dict(payload.get("latestOpenByRecommendedAction")) if isinstance(payload.get("latestOpenByRecommendedAction"), dict) else {},
        "allClassifiedGroups": all_groups,
        "topUnresolvedGroups": top_unresolved_groups,
        "latestOpenCanonicalGroups": latest_open_groups,
        "latestOpenCanonicalGroupsSummary": latest_open_groups_summary,
        "summary": normalize_preview(payload.get("summary"), 220) or base["summary"],
        "statePath": coerce_text(payload.get("statePath")) or base["statePath"],
        "eventsPath": coerce_text(payload.get("eventsPath")) or base["eventsPath"],
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def default_retry_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_same_session_retry_state_v1",
        "available": False,
        "status": "idle",
        "sessionKey": "",
        "sourceTurnId": "",
        "candidateId": "",
        "retryClass": "none",
        "summary": "",
        "appliedAt": "",
        "statePath": str(LEARNING_SAME_SESSION_RETRY_STATE_REL),
        "lastUpdatedAt": "",
    }


def normalize_retry_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_retry_state()
    retry_class = coerce_text(payload.get("retryClass"))
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "available": bool(payload.get("available")) or bool(coerce_text(payload.get("candidateId"))),
        "status": coerce_text(payload.get("status")) or "idle",
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "candidateId": coerce_text(payload.get("candidateId")),
        "retryClass": retry_class if retry_class in RETRY_CLASSES else "none",
        "summary": normalize_preview(payload.get("summary"), 220),
        "appliedAt": coerce_text(payload.get("appliedAt")),
        "statePath": coerce_text(payload.get("statePath")) or base["statePath"],
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def default_active_overlays() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_active_overlays_v1",
        "routeOverlays": [],
        "directiveBinding": {"acceptPatterns": [], "rejectPatterns": []},
        "mutationPhrasing": {"imperativePatterns": [], "subjectMarkers": []},
        "executionProof": {"completionMarkers": [], "denialMarkers": [], "requireChangedPathsForTargets": ["config", "code"]},
        "idlePrompt": {"dreamExtraLines": [], "curiosityExtraLines": []},
        "replySurface": {"controllerMutationPrefixEnabled": False},
        "lastUpdatedAt": "",
    }


def normalize_active_overlays(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_active_overlays()
    directive_binding = payload.get("directiveBinding") if isinstance(payload.get("directiveBinding"), dict) else {}
    mutation_phrasing = payload.get("mutationPhrasing") if isinstance(payload.get("mutationPhrasing"), dict) else {}
    execution_proof = payload.get("executionProof") if isinstance(payload.get("executionProof"), dict) else {}
    idle_prompt = payload.get("idlePrompt") if isinstance(payload.get("idlePrompt"), dict) else {}
    reply_surface = payload.get("replySurface") if isinstance(payload.get("replySurface"), dict) else {}
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "routeOverlays": [item for item in (payload.get("routeOverlays") if isinstance(payload.get("routeOverlays"), list) else []) if isinstance(item, dict)][:32],
        "directiveBinding": {
            "acceptPatterns": coerce_string_list(directive_binding.get("acceptPatterns"), max_items=24),
            "rejectPatterns": coerce_string_list(directive_binding.get("rejectPatterns"), max_items=24),
        },
        "mutationPhrasing": {
            "imperativePatterns": coerce_string_list(mutation_phrasing.get("imperativePatterns"), max_items=24),
            "subjectMarkers": coerce_string_list(mutation_phrasing.get("subjectMarkers"), max_items=24),
        },
        "executionProof": {
            "completionMarkers": coerce_string_list(execution_proof.get("completionMarkers"), max_items=24),
            "denialMarkers": coerce_string_list(execution_proof.get("denialMarkers"), max_items=24),
            "requireChangedPathsForTargets": coerce_string_list(execution_proof.get("requireChangedPathsForTargets"), max_items=8) or ["config", "code"],
        },
        "idlePrompt": {
            "dreamExtraLines": coerce_string_list(idle_prompt.get("dreamExtraLines"), max_items=12),
            "curiosityExtraLines": coerce_string_list(idle_prompt.get("curiosityExtraLines"), max_items=12),
        },
        "replySurface": {
            "controllerMutationPrefixEnabled": bool(reply_surface.get("controllerMutationPrefixEnabled")),
        },
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def load_opportunity_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_opportunity_state(read_json(workspace / LEARNING_OPPORTUNITY_STATE_REL, {}))


def write_opportunity_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_opportunity_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_opportunity_state(current)
    write_json_file(workspace / LEARNING_OPPORTUNITY_STATE_REL, normalized)
    me_anna_summary_freshness.sync_learning_rollup_counts(workspace, normalized)
    return normalized


def load_opportunity_compaction_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_opportunity_compaction_state(read_json(workspace / LEARNING_OPPORTUNITY_COMPACTION_STATE_REL, {}))


def write_opportunity_compaction_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_opportunity_compaction_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_opportunity_compaction_state(current)
    write_json_file(workspace / LEARNING_OPPORTUNITY_COMPACTION_STATE_REL, normalized)
    return normalized


def append_opportunity_compaction_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "11d_opportunity_compacted",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "archivedRowCount": max(0, int((payload or {}).get("archivedRowCount") or 0)),
        "keptRowCount": max(0, int((payload or {}).get("keptRowCount") or 0)),
        "totalRowCountBefore": max(0, int((payload or {}).get("totalRowCountBefore") or 0)),
        "totalRowCountAfter": max(0, int((payload or {}).get("totalRowCountAfter") or 0)),
        "dedupedOpportunityIdCount": max(0, int((payload or {}).get("dedupedOpportunityIdCount") or 0)),
        "archivePath": coerce_text((payload or {}).get("archivePath")),
    }
    append_jsonl(workspace / LEARNING_OPPORTUNITY_COMPACTION_EVENTS_REL, event)
    return event


def load_candidate_compaction_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_candidate_compaction_state(read_json(workspace / LEARNING_CANDIDATE_COMPACTION_STATE_REL, {}))


def write_candidate_compaction_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_candidate_compaction_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_candidate_compaction_state(current)
    write_json_file(workspace / LEARNING_CANDIDATE_COMPACTION_STATE_REL, normalized)
    return normalized


def append_candidate_compaction_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "11d_candidate_compacted",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "archivedCandidateCount": max(0, int((payload or {}).get("archivedCandidateCount") or 0)),
        "keptCandidateCount": max(0, int((payload or {}).get("keptCandidateCount") or 0)),
        "totalCandidateCountBefore": max(0, int((payload or {}).get("totalCandidateCountBefore") or 0)),
        "totalCandidateCountAfter": max(0, int((payload or {}).get("totalCandidateCountAfter") or 0)),
        "archivedExperimentCount": max(0, int((payload or {}).get("archivedExperimentCount") or 0)),
        "archivedReviewCount": max(0, int((payload or {}).get("archivedReviewCount") or 0)),
        "archivePath": coerce_text((payload or {}).get("archivePath")),
    }
    append_jsonl(workspace / LEARNING_CANDIDATE_COMPACTION_EVENTS_REL, event)
    return event


def latest_canonical_opportunity_records(
    workspace: pathlib.Path,
    *,
    include_synthetic: bool = False,
) -> dict[str, Any]:
    rows = [
        normalize_opportunity_record(item)
        for item in read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL)
        if isinstance(item, dict)
    ]
    visible_rows = [
        item
        for item in rows
        if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
    ]
    latest_by_key: dict[str, dict[str, Any]] = {}
    for record in visible_rows:
        aggregate_key = opportunity_record_match_key(record)
        if not aggregate_key:
            continue
        current_latest = latest_by_key.get(aggregate_key)
        current_dt = opportunity_event_dt(record)
        latest_dt = opportunity_event_dt(current_latest) if isinstance(current_latest, dict) else datetime.fromtimestamp(0, tz=timezone.utc)
        if current_dt > latest_dt or (
            current_dt == latest_dt
            and coerce_text(record.get("status")) == "resolved"
            and coerce_text((current_latest or {}).get("status")) != "resolved"
        ):
            latest_by_key[aggregate_key] = record
    latest_records = sorted(
        [normalize_opportunity_record(item) for item in latest_by_key.values()],
        key=lambda item: (
            opportunity_event_dt(item).timestamp(),
            coerce_text(item.get("opportunityId")),
        ),
        reverse=True,
    )
    latest_open = [item for item in latest_records if coerce_text(item.get("status")) == "open"]
    latest_resolved = [item for item in latest_records if coerce_text(item.get("status")) == "resolved"]
    return {
        "rows": visible_rows,
        "latestByKey": latest_by_key,
        "latestRecords": latest_records,
        "latestOpenRecords": latest_open,
        "latestResolvedRecords": latest_resolved,
    }


def build_opportunity_rollup_state(workspace: pathlib.Path) -> dict[str, Any]:
    rows = [
        normalize_opportunity_record(item)
        for item in read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL)
        if isinstance(item, dict)
    ]
    visible_rows = [
        item
        for item in rows
        if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
    ]
    now_dt = parse_iso(now_iso()) or datetime.now(timezone.utc)
    groups_by_key: dict[str, dict[str, Any]] = {}
    raw_open_count = 0
    duplicate_suppressed_count = 0
    historical_suppressed_count = 0
    resolved_suppressed_count = 0
    latest_record = visible_rows[-1] if visible_rows else {}
    latest_status_by_key: dict[str, dict[str, Any]] = {}

    for record in visible_rows:
        aggregate_key = aggregate_opportunity_key(record)
        if not aggregate_key:
            continue
        current_latest = latest_status_by_key.get(aggregate_key)
        current_dt = opportunity_event_dt(record)
        latest_dt = opportunity_event_dt(current_latest) if isinstance(current_latest, dict) else datetime.fromtimestamp(0, tz=timezone.utc)
        if current_dt > latest_dt or (
            current_dt == latest_dt
            and coerce_text(record.get("status")) == "resolved"
            and coerce_text((current_latest or {}).get("status")) != "resolved"
        ):
            latest_status_by_key[aggregate_key] = record

    for record in visible_rows:
        if coerce_text(record.get("status")) != "open":
            continue
        raw_open_count += 1
        aggregate_key = aggregate_opportunity_key(record)
        if not aggregate_key:
            continue
        latest_event = latest_status_by_key.get(aggregate_key) if isinstance(latest_status_by_key.get(aggregate_key), dict) else {}
        if coerce_text(latest_event.get("status")) == "resolved" and opportunity_event_dt(latest_event) >= opportunity_event_dt(record):
            resolved_suppressed_count += 1
            continue
        current = groups_by_key.get(aggregate_key)
        opened_at = parse_iso(record.get("openedAt")) or now_dt
        if current is None:
            groups_by_key[aggregate_key] = normalize_opportunity_group(
                {
                    "aggregateKey": aggregate_key,
                    "sourceLane": coerce_text(record.get("sourceLane")) or "main",
                    "opportunityClass": coerce_text(record.get("opportunityClass")),
                    "targetSubsystem": coerce_text(record.get("targetSubsystem")),
                    "candidateClass": coerce_text(record.get("candidateClass")),
                    "sourceRef": coerce_text(record.get("sourceRef")),
                    "latestTrustTier": coerce_text(record.get("trustTier")) or "tier1_main_truth",
                    "latestExpectedBehavior": record.get("expectedBehavior") if isinstance(record.get("expectedBehavior"), dict) else {},
                    "latestActualBehavior": record.get("actualBehavior") if isinstance(record.get("actualBehavior"), dict) else {},
                    "firstOpenedAt": coerce_text(record.get("openedAt")),
                    "lastOpenedAt": coerce_text(record.get("openedAt")),
                    "repeatCount": 1,
                    "highestSeverity": coerce_text(record.get("severity")),
                    "latestSummary": coerce_text(record.get("summary")),
                    "latestRawPromptPreview": coerce_text(record.get("rawPromptPreview")),
                    "latestEvidenceRefs": coerce_string_list(record.get("evidenceRefs"), max_items=16),
                    "latestSessionKey": coerce_text(record.get("sessionKey")),
                    "latestTurnId": coerce_text(record.get("turnId")),
                    "status": "open",
                    "resolvedAt": "",
                    "resolutionReason": "",
                    "resolvedByTurnId": "",
                    "resolvedByPromptPreview": "",
                    "resolvedByCandidateId": "",
                    "resolutionSummary": "",
                    "historicalResidue": False,
                    "suppressedReason": "",
                }
            )
            continue
        duplicate_suppressed_count += 1
        current["repeatCount"] = int(current.get("repeatCount") or 0) + 1
        if severity_rank(record.get("severity")) > severity_rank(current.get("highestSeverity")):
            current["highestSeverity"] = coerce_text(record.get("severity")) or coerce_text(current.get("highestSeverity"))
        last_opened = parse_iso(current.get("lastOpenedAt")) or opened_at
        if opened_at >= last_opened:
            current["sourceLane"] = coerce_text(record.get("sourceLane")) or coerce_text(current.get("sourceLane")) or "main"
            current["lastOpenedAt"] = coerce_text(record.get("openedAt"))
            current["latestTrustTier"] = coerce_text(record.get("trustTier")) or coerce_text(current.get("latestTrustTier")) or "tier1_main_truth"
            current["latestExpectedBehavior"] = record.get("expectedBehavior") if isinstance(record.get("expectedBehavior"), dict) else (current.get("latestExpectedBehavior") if isinstance(current.get("latestExpectedBehavior"), dict) else {})
            current["latestActualBehavior"] = record.get("actualBehavior") if isinstance(record.get("actualBehavior"), dict) else (current.get("latestActualBehavior") if isinstance(current.get("latestActualBehavior"), dict) else {})
            current["latestSummary"] = coerce_text(record.get("summary"))
            current["latestRawPromptPreview"] = coerce_text(record.get("rawPromptPreview"))
            current["latestEvidenceRefs"] = coerce_string_list(record.get("evidenceRefs"), max_items=16)
            current["latestSessionKey"] = coerce_text(record.get("sessionKey"))
            current["latestTurnId"] = coerce_text(record.get("turnId"))

    all_groups = [normalize_opportunity_group(item) for item in groups_by_key.values()]
    live_groups: list[dict[str, Any]] = []
    for group in all_groups:
        last_opened = parse_iso(group.get("lastOpenedAt")) or now_dt
        historical = (now_dt - last_opened).total_seconds() >= 7 * 24 * 60 * 60
        if historical:
            group["historicalResidue"] = True
            group["suppressedReason"] = "aged_out_of_live_summary"
            historical_suppressed_count += 1
        else:
            group["historicalResidue"] = False
            group["suppressedReason"] = ""
            live_groups.append(group)

    total_live_group_count = len(live_groups)
    live_groups = sorted(
        live_groups,
        key=lambda item: (
            -severity_rank(item.get("highestSeverity")),
            -(
                (parse_iso(item.get("lastOpenedAt")) or datetime(1970, 1, 1, tzinfo=timezone.utc))
                .astimezone(timezone.utc)
                .timestamp()
            ),
            coerce_text(item.get("aggregateKey")),
        ),
    )[:20]
    live_groups = annotate_group_progress(workspace, live_groups)

    compatibility_recent: list[dict[str, Any]] = []
    for group in live_groups:
        compatibility_recent.append(
            normalize_opportunity_record(
                {
                    "opportunityId": f"agg-{text_hash(coerce_text(group.get('aggregateKey')))[:12]}",
                    "sourceLane": coerce_text(group.get("sourceLane")) or "main",
                    "sessionKey": coerce_text(group.get("latestSessionKey")),
                    "turnId": coerce_text(group.get("latestTurnId")),
                    "opportunityClass": coerce_text(group.get("opportunityClass")),
                    "targetSubsystem": coerce_text(group.get("targetSubsystem")),
                    "candidateClass": coerce_text(group.get("candidateClass")),
                    "rawPromptPreview": coerce_text(group.get("latestRawPromptPreview")),
                    "evidenceRefs": coerce_string_list(group.get("latestEvidenceRefs"), max_items=16),
                    "trustTier": coerce_text(group.get("latestTrustTier")) or "tier1_main_truth",
                    "severity": coerce_text(group.get("highestSeverity")),
                    "openedAt": coerce_text(group.get("firstOpenedAt")),
                    "expectedBehavior": group.get("latestExpectedBehavior") if isinstance(group.get("latestExpectedBehavior"), dict) else {},
                    "actualBehavior": group.get("latestActualBehavior") if isinstance(group.get("latestActualBehavior"), dict) else {},
                    "summary": coerce_text(group.get("latestSummary")),
                    "sourceRef": coerce_text(group.get("sourceRef")),
                }
            )
        )

    latest_group = sorted(
        [normalize_opportunity_group({**item, **(latest_status_by_key.get(coerce_text(item.get("aggregateKey"))) or {})}) for item in all_groups],
        key=lambda item: (
            opportunity_event_dt(item).timestamp(),
            coerce_text(item.get("aggregateKey")),
        ),
        reverse=True,
    )[0] if all_groups else {}
    residue_summary = normalize_preview(
        f"{duplicate_suppressed_count} duplicate opportunity rows suppressed; {historical_suppressed_count} historical groups demoted from live summaries; {resolved_suppressed_count} resolved groups suppressed from live summaries.",
        220,
    )
    summary = (
        normalize_preview(
            f"{total_live_group_count} open 11D opportunity groups; {duplicate_suppressed_count} duplicates suppressed; {historical_suppressed_count} historical groups hidden; {resolved_suppressed_count} resolved groups suppressed.",
            220,
        )
        if all_groups
        else default_opportunity_state()["summary"]
    )
    return normalize_opportunity_state(
        {
            "available": bool(all_groups),
            "recentOpenOpportunities": compatibility_recent,
            "recentOpenOpportunityGroups": live_groups,
            "opportunityCount": len(visible_rows),
            "openCount": total_live_group_count,
            "openAggregateCount": total_live_group_count,
            "duplicateSuppressedCount": duplicate_suppressed_count,
            "historicalSuppressedCount": historical_suppressed_count,
            "resolvedSuppressedCount": resolved_suppressed_count,
            "latestOpportunity": latest_record if coerce_text(latest_record.get("opportunityId")) else (compatibility_recent[0] if compatibility_recent else {}),
            "latestAggregateOpportunity": latest_group,
            "learningResidueSummary": residue_summary,
            "summary": summary,
        }
    )


def find_recent_duplicate_open_opportunity(
    workspace: pathlib.Path,
    record: dict[str, Any],
    *,
    tail_limit: int = 10000,
) -> dict[str, Any]:
    candidate = normalize_opportunity_record(record)
    candidate_id = coerce_text(candidate.get("opportunityId"))
    source_ref = coerce_text(candidate.get("sourceRef"))
    summary = coerce_text(candidate.get("summary"))
    expected_fp = json_fingerprint(candidate.get("expectedBehavior") if isinstance(candidate.get("expectedBehavior"), dict) else {})
    actual_fp = json_fingerprint(candidate.get("actualBehavior") if isinstance(candidate.get("actualBehavior"), dict) else {})
    evidence_fp = json_fingerprint(coerce_string_list(candidate.get("evidenceRefs"), max_items=16))
    for item in reversed(read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL, limit=tail_limit)):
        existing = normalize_opportunity_record(item)
        if coerce_text(existing.get("status")) != "open":
            continue
        if candidate_id and candidate_id != coerce_text(existing.get("opportunityId")):
            continue
        if source_ref != coerce_text(existing.get("sourceRef")):
            continue
        if summary != coerce_text(existing.get("summary")):
            continue
        if expected_fp != json_fingerprint(existing.get("expectedBehavior") if isinstance(existing.get("expectedBehavior"), dict) else {}):
            continue
        if actual_fp != json_fingerprint(existing.get("actualBehavior") if isinstance(existing.get("actualBehavior"), dict) else {}):
            continue
        if evidence_fp != json_fingerprint(coerce_string_list(existing.get("evidenceRefs"), max_items=16)):
            continue
        return existing
    return {}


def compact_opportunity_history(workspace: pathlib.Path) -> dict[str, Any]:
    rows = read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL)
    total_before = len(rows)
    if not rows:
        state = write_opportunity_compaction_state(
            workspace,
            {
                "available": True,
                "lastCompactedAt": now_iso(),
                "lastArchivePath": "",
                "archivedRowCount": 0,
                "keptRowCount": 0,
                "totalRowCountBefore": 0,
                "totalRowCountAfter": 0,
                "dedupedOpportunityIdCount": 0,
                "summary": "11D opportunity compaction found no rows to compact.",
            },
        )
        append_opportunity_compaction_event(workspace, state)
        return {"state": state, "archivePath": "", "archivedRows": 0, "keptRows": 0}

    keep_indices: set[int] = set(range(total_before))
    archived_rows: list[dict[str, Any]] = []
    latest_index_by_open_id: dict[str, int] = {}
    deduped_ids: set[str] = set()

    for index in range(total_before - 1, -1, -1):
        row = rows[index]
        record = normalize_opportunity_record(row)
        if coerce_text(record.get("status")) != "open":
            continue
        opportunity_id = coerce_text(record.get("opportunityId"))
        if not opportunity_id:
            continue
        if opportunity_id not in latest_index_by_open_id:
            latest_index_by_open_id[opportunity_id] = index
            continue
        archived_rows.append(row)
        deduped_ids.add(opportunity_id)
        if index in keep_indices:
            keep_indices.remove(index)

    kept_rows = [rows[index] for index in range(total_before) if index in keep_indices]
    archive_rel = ""
    if archived_rows:
        stamp = now_iso().replace(":", "").replace("-", "")
        archive_rel = str(LEARNING_OPPORTUNITY_ARCHIVES_REL / f"opportunities-duplicate-archive-{stamp}.jsonl.gz")
        archive_path = workspace / pathlib.Path(archive_rel)
        ensure_parent(archive_path)
        with gzip.open(archive_path, "wt", encoding="utf-8") as handle:
            for row in archived_rows:
                handle.write(json.dumps(row, ensure_ascii=True) + "\n")
        write_jsonl_atomic(workspace / LEARNING_OPPORTUNITIES_REL, kept_rows)

    opportunity_state = write_opportunity_state(workspace, build_opportunity_rollup_state(workspace))
    summary = (
        f"11D opportunity compaction archived {len(archived_rows)} duplicate raw rows across {len(deduped_ids)} repeated opportunity ids."
        if archived_rows
        else "11D opportunity compaction found no duplicate raw rows to archive."
    )
    state = write_opportunity_compaction_state(
        workspace,
        {
            "available": True,
            "lastCompactedAt": now_iso(),
            "lastArchivePath": archive_rel,
            "archivedRowCount": len(archived_rows),
            "keptRowCount": len(kept_rows),
            "totalRowCountBefore": total_before,
            "totalRowCountAfter": len(kept_rows),
            "dedupedOpportunityIdCount": len(deduped_ids),
            "summary": summary,
        },
    )
    append_opportunity_compaction_event(
        workspace,
        {
            "summary": summary,
            "archivedRowCount": len(archived_rows),
            "keptRowCount": len(kept_rows),
            "totalRowCountBefore": total_before,
            "totalRowCountAfter": len(kept_rows),
            "dedupedOpportunityIdCount": len(deduped_ids),
            "archivePath": archive_rel,
        },
    )
    return {
        "state": state,
        "opportunityState": opportunity_state,
        "archivePath": archive_rel,
        "archivedRows": len(archived_rows),
        "keptRows": len(kept_rows),
        "dedupedOpportunityIdCount": len(deduped_ids),
    }


def compact_candidate_history(workspace: pathlib.Path) -> dict[str, Any]:
    repair_learning_state(workspace)
    active_keys = current_live_candidate_identity_keys(workspace)
    candidates = [normalize_candidate_record(item) for item in load_candidates(workspace)]
    experiment_queue = load_experiment_queue(workspace)
    experiment_items = [item for item in (experiment_queue.get("items") if isinstance(experiment_queue.get("items"), list) else []) if isinstance(item, dict)]
    promotion_review = load_promotion_review_queue(workspace)
    review_items = [item for item in (promotion_review.get("items") if isinstance(promotion_review.get("items"), list) else []) if isinstance(item, dict)]

    keep_candidate_ids: set[str] = set()
    review_candidate_ids = {coerce_text(item.get("candidateId")) for item in review_items if coerce_text(item.get("candidateId"))}
    for candidate in candidates:
        candidate_id = coerce_text(candidate.get("candidateId"))
        if not candidate_id:
            continue
        status = coerce_text(candidate.get("status"))
        if candidate_identity_key(candidate) in active_keys:
            keep_candidate_ids.add(candidate_id)
            continue
        if status in {"canary_active", "promoted"}:
            keep_candidate_ids.add(candidate_id)
            continue
        if candidate_id in review_candidate_ids:
            keep_candidate_ids.add(candidate_id)
            continue

    archived_candidates = [candidate for candidate in candidates if coerce_text(candidate.get("candidateId")) and coerce_text(candidate.get("candidateId")) not in keep_candidate_ids]
    kept_candidates = [candidate for candidate in candidates if coerce_text(candidate.get("candidateId")) in keep_candidate_ids]
    archived_candidate_ids = {coerce_text(item.get("candidateId")) for item in archived_candidates if coerce_text(item.get("candidateId"))}
    archived_experiments = [item for item in experiment_items if coerce_text(item.get("candidateId")) in archived_candidate_ids]
    archived_reviews = [item for item in review_items if coerce_text(item.get("candidateId")) in archived_candidate_ids]
    archive_rel = ""

    if archived_candidates or archived_experiments or archived_reviews:
        stamp = now_iso().replace(":", "").replace("-", "")
        archive_rel = str(LEARNING_CANDIDATE_ARCHIVES_REL / f"candidate-archive-{stamp}.jsonl.gz")
        archive_path = workspace / pathlib.Path(archive_rel)
        ensure_parent(archive_path)
        with gzip.open(archive_path, "wt", encoding="utf-8") as handle:
            for candidate in archived_candidates:
                handle.write(json.dumps({"kind": "candidate", "payload": candidate}, ensure_ascii=True) + "\n")
            for item in archived_experiments:
                handle.write(json.dumps({"kind": "experiment", "payload": item}, ensure_ascii=True) + "\n")
            for item in archived_reviews:
                handle.write(json.dumps({"kind": "promotion_review", "payload": item}, ensure_ascii=True) + "\n")

    for candidate in archived_candidates:
        candidate_id = coerce_text(candidate.get("candidateId"))
        if not candidate_id:
            continue
        path = candidate_path(workspace, candidate_id)
        if path.exists():
            try:
                path.unlink()
            except OSError:
                pass

    kept_candidates.sort(
        key=lambda item: (
            parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc),
            coerce_text(item.get("candidateId")),
        ),
        reverse=True,
    )
    latest_promotion = next((item for item in kept_candidates if coerce_text(item.get("status")) == "promoted"), {})
    latest_rollback = next((item for item in kept_candidates if coerce_text(item.get("status")) == "rolled_back"), {})
    latest_demotion = next((item for item in kept_candidates if coerce_text(item.get("status")) == "demoted"), {})
    registry = write_registry_state(
        workspace,
        {
            "entries": kept_candidates[:120],
            "latestPromotion": latest_promotion,
            "latestRollback": latest_rollback,
            "latestDemotion": latest_demotion,
            "summary": normalize_preview(f"11D registry tracks {len(kept_candidates[:120])} managed candidate entries.", 220),
        },
    )
    write_experiment_queue(
        workspace,
        {
            "items": [item for item in experiment_items if coerce_text(item.get("candidateId")) in keep_candidate_ids][:120],
            "summary": normalize_preview(f"{len([item for item in experiment_items if coerce_text(item.get('candidateId')) in keep_candidate_ids][:120])} 11D experiment(s) tracked.", 220),
        },
    )
    write_promotion_review_queue(
        workspace,
        {
            "items": [item for item in review_items if coerce_text(item.get("candidateId")) in keep_candidate_ids][:120],
        },
    )
    canary_state = load_canary_state(workspace)
    write_canary_state(
        workspace,
        {
            "runs": [
                item
                for item in (canary_state.get("runs") if isinstance(canary_state.get("runs"), list) else [])
                if isinstance(item, dict) and coerce_text(item.get("candidateId")) in keep_candidate_ids
            ][:80],
            "summary": normalize_preview(
                f"{len([item for item in (canary_state.get('runs') if isinstance(canary_state.get('runs'), list) else []) if isinstance(item, dict) and coerce_text(item.get('candidateId')) in keep_candidate_ids][:80])} 11D canary candidate(s) are active.",
                220,
            ) if any(isinstance(item, dict) and coerce_text(item.get("candidateId")) in keep_candidate_ids for item in (canary_state.get("runs") if isinstance(canary_state.get("runs"), list) else [])) else "No 11D canaries are currently active.",
        },
    )
    retry_state = load_retry_state(workspace)
    if coerce_text(retry_state.get("candidateId")) and coerce_text(retry_state.get("candidateId")) not in keep_candidate_ids:
        write_retry_state(
            workspace,
            {
                "available": False,
                "status": "idle",
                "candidateId": "",
                "retryClass": "none",
                "summary": "No same-session retry candidate is currently active.",
                "appliedAt": "",
            },
        )

    summary = (
        f"11D candidate compaction archived {len(archived_candidates)} stale candidates, {len(archived_experiments)} stale experiment rows, and {len(archived_reviews)} stale review rows."
        if archived_candidates or archived_experiments or archived_reviews
        else "11D candidate compaction found no stale candidate backlog to archive."
    )
    state = write_candidate_compaction_state(
        workspace,
        {
            "available": True,
            "lastCompactedAt": now_iso(),
            "lastArchivePath": archive_rel,
            "archivedCandidateCount": len(archived_candidates),
            "keptCandidateCount": len(kept_candidates),
            "totalCandidateCountBefore": len(candidates),
            "totalCandidateCountAfter": len(kept_candidates),
            "archivedExperimentCount": len(archived_experiments),
            "archivedReviewCount": len(archived_reviews),
            "summary": summary,
        },
    )
    append_candidate_compaction_event(
        workspace,
        {
            "summary": summary,
            "archivedCandidateCount": len(archived_candidates),
            "keptCandidateCount": len(kept_candidates),
            "totalCandidateCountBefore": len(candidates),
            "totalCandidateCountAfter": len(kept_candidates),
            "archivedExperimentCount": len(archived_experiments),
            "archivedReviewCount": len(archived_reviews),
            "archivePath": archive_rel,
        },
    )
    return {
        "state": state,
        "registry": registry,
        "archivePath": archive_rel,
        "archivedCandidateCount": len(archived_candidates),
        "keptCandidateCount": len(kept_candidates),
        "archivedExperimentCount": len(archived_experiments),
        "archivedReviewCount": len(archived_reviews),
    }


def load_registry_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_registry_state(read_json(workspace / LEARNING_REGISTRY_REL, {}))


def write_registry_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_registry_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_registry_state(current)
    write_json_file(workspace / LEARNING_REGISTRY_REL, normalized)
    return normalized


def load_canary_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_canary_state(read_json(workspace / LEARNING_CANARY_STATE_REL, {}))


def write_canary_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_canary_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_canary_state(current)
    write_json_file(workspace / LEARNING_CANARY_STATE_REL, normalized)
    return normalized


def load_reconcile_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_reconcile_state(read_json(workspace / LEARNING_RECONCILE_STATE_REL, {}))


def write_reconcile_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_reconcile_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_reconcile_state(current)
    write_json_file(workspace / LEARNING_RECONCILE_STATE_REL, normalized)
    return normalized


def load_ledger_census_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_ledger_census_state(read_json(workspace / LEARNING_LEDGER_CENSUS_STATE_REL, {}))


def write_ledger_census_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_ledger_census_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_ledger_census_state(current)
    write_json_file(workspace / LEARNING_LEDGER_CENSUS_STATE_REL, normalized)
    return normalized


def load_retry_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_retry_state(read_json(workspace / LEARNING_SAME_SESSION_RETRY_STATE_REL, {}))


def write_retry_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_retry_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_retry_state(current)
    write_json_file(workspace / LEARNING_SAME_SESSION_RETRY_STATE_REL, normalized)
    return normalized


def load_active_overlays(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_active_overlays(read_json(workspace / LEARNING_ACTIVE_OVERLAYS_REL, {}))


def write_active_overlays(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_active_overlays(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_active_overlays(current)
    write_json_file(workspace / LEARNING_ACTIVE_OVERLAYS_REL, normalized)
    return normalized


def load_experiment_queue(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / EXPERIMENT_QUEUE_REL, {})
    queue = payload if isinstance(payload, dict) else {}
    hidden_ids = hidden_candidate_ids(workspace)
    items = [
        normalize_candidate_record(item)
        for item in (queue.get("items") if isinstance(queue.get("items"), list) else [])
        if isinstance(item, dict)
        and coerce_text(item.get("candidateId")) not in hidden_ids
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
    ]
    return {
        "kind": coerce_text(queue.get("kind")) or "me_anna_11d_experiment_queue_v1",
        "items": items[:120],
        "summary": normalize_preview(queue.get("summary"), 220) or (f"{len(items[:120])} 11D experiment(s) queued." if items else "No 11D experiments are queued."),
        "lastUpdatedAt": coerce_text(queue.get("lastUpdatedAt")),
    }


def write_experiment_queue(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    queue = load_experiment_queue(workspace)
    queue.update(payload if isinstance(payload, dict) else {})
    queue["lastUpdatedAt"] = now_iso()
    write_json_file(workspace / EXPERIMENT_QUEUE_REL, queue)
    return queue


def append_experiment_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "11d_experiment_event",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "experimentId": coerce_text((payload or {}).get("experimentId")),
        "candidateId": coerce_text((payload or {}).get("candidateId")),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "status": coerce_text((payload or {}).get("status")) or "queued",
    }
    append_jsonl(workspace / EXPERIMENT_EVENTS_REL, event)
    return event


def load_replay_slices(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / REPLAY_SLICES_REL, {})
    hidden_ids = hidden_candidate_ids(workspace)
    return {
        "kind": coerce_text((payload or {}).get("kind")) or "me_anna_11d_replay_slices_v1",
        "items": [
            item
            for item in ((payload or {}).get("items") if isinstance((payload or {}).get("items"), list) else [])
            if isinstance(item, dict)
            and coerce_text(item.get("candidateId")) not in hidden_ids
            and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
        ][:120],
        "lastUpdatedAt": coerce_text((payload or {}).get("lastUpdatedAt")),
    }


def write_replay_slices(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_replay_slices(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    write_json_file(workspace / REPLAY_SLICES_REL, current)
    return current


def append_decision_ledger(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "candidateId": coerce_text((payload or {}).get("candidateId")),
        "experimentId": coerce_text((payload or {}).get("experimentId")),
        "decision": coerce_text((payload or {}).get("decision")),
        "reason": normalize_preview((payload or {}).get("reason"), 220),
        "metrics": (payload or {}).get("metrics") if isinstance((payload or {}).get("metrics"), dict) else {},
        "deltaSummary": (payload or {}).get("deltaSummary") if isinstance((payload or {}).get("deltaSummary"), dict) else {},
        "safetyRegressions": [
            normalize_preview(item, 220)
            for item in ((payload or {}).get("safetyRegressions") if isinstance((payload or {}).get("safetyRegressions"), list) else [])
            if coerce_text(item)
        ][:16],
    }
    append_jsonl(workspace / DECISION_LEDGER_REL, event)
    return event


def load_promotion_review_queue(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / PROMOTION_REVIEW_QUEUE_REL, {})
    hidden_ids = hidden_candidate_ids(workspace)
    return {
        "kind": coerce_text((payload or {}).get("kind")) or "me_anna_11d_promotion_review_queue_v1",
        "items": [
            normalize_candidate_record(item)
            for item in ((payload or {}).get("items") if isinstance((payload or {}).get("items"), list) else [])
            if isinstance(item, dict)
            and coerce_text(item.get("candidateId")) not in hidden_ids
            and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
        ][:120],
        "lastUpdatedAt": coerce_text((payload or {}).get("lastUpdatedAt")),
    }


def write_promotion_review_queue(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    queue = load_promotion_review_queue(workspace)
    queue.update(payload if isinstance(payload, dict) else {})
    queue["lastUpdatedAt"] = now_iso()
    write_json_file(workspace / PROMOTION_REVIEW_QUEUE_REL, queue)
    return queue


def append_promotion_decision(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "candidateId": coerce_text((payload or {}).get("candidateId")),
        "decision": coerce_text((payload or {}).get("decision")),
        "authorityClass": coerce_text((payload or {}).get("authorityClass")),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
    }
    append_jsonl(workspace / PROMOTION_DECISIONS_REL, event)
    return event


def append_apply_attempt(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "candidateId": coerce_text((payload or {}).get("candidateId")),
        "experimentId": coerce_text((payload or {}).get("experimentId")),
        "status": coerce_text((payload or {}).get("status")),
        "changedPaths": coerce_string_list((payload or {}).get("changedPaths"), max_items=12),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "backupRecordPath": coerce_text((payload or {}).get("backupRecordPath")),
        "rollbackManifestPath": coerce_text((payload or {}).get("rollbackManifestPath")),
        "postCheckStatus": coerce_text((payload or {}).get("postCheckStatus")),
    }
    append_jsonl(workspace / APPLY_ATTEMPTS_REL, event)
    return event


def load_candidates(workspace: pathlib.Path) -> list[dict[str, Any]]:
    target_dir = workspace / LEARNING_CANDIDATES_DIR_REL
    if not target_dir.exists():
        return []
    records: list[dict[str, Any]] = []
    for path in sorted(target_dir.glob("*.json"), key=lambda item: item.stat().st_mtime if item.exists() else 0.0, reverse=True):
        payload = read_json(path, {})
        if isinstance(payload, dict):
            records.append(normalize_candidate_record(payload))
    return records


def hidden_candidate_ids(workspace: pathlib.Path) -> set[str]:
    return {
        coerce_text(item.get("candidateId"))
        for item in load_candidates(workspace)
        if coerce_text(item.get("candidateId"))
        and not visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
    }


def write_candidate(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    record = normalize_candidate_record({**(payload if isinstance(payload, dict) else {}), "managedBy11D": True})
    write_json_file(candidate_path(workspace, record["candidateId"]), record)
    return record


def update_experiment_status(
    workspace: pathlib.Path,
    candidate: dict[str, Any] | str,
    *,
    status: str,
    summary: str,
    report_path: str = "",
    authority_class: str = "",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = candidate if isinstance(candidate, dict) else {"candidateId": coerce_text(candidate)}
    candidate_id = coerce_text(payload.get("candidateId"))
    experiment_id = candidate_experiment_id(payload)
    queue = load_experiment_queue(workspace)
    items = [item for item in (queue.get("items") if isinstance(queue.get("items"), list) else []) if isinstance(item, dict)]
    filtered = [item for item in items if coerce_text(item.get("candidateId")) != candidate_id]
    entry = {
        "experimentId": experiment_id,
        "candidateId": candidate_id,
        "status": coerce_text(status) or "queued",
        "authorityClass": coerce_text(authority_class) or coerce_text(payload.get("authorityClass")),
        "candidateClass": coerce_text(payload.get("candidateClass")),
        "summary": normalize_preview(summary, 220) or normalize_preview(coerce_text(payload.get("summary")), 220),
        "createdAt": coerce_text(next((item.get("createdAt") for item in items if coerce_text(item.get("candidateId")) == candidate_id), "")) or now_iso(),
        "updatedAt": now_iso(),
        "reportPath": coerce_text(report_path),
    }
    if isinstance(extra, dict):
        entry.update(extra)
    filtered.insert(0, entry)
    write_experiment_queue(workspace, {"items": filtered[:120], "summary": normalize_preview(f"{len(filtered[:120])} 11D experiment(s) tracked.", 220)})
    append_experiment_event(
        workspace,
        {
            "eventType": f"experiment_{coerce_text(status) or 'updated'}",
            "candidateId": candidate_id,
            "summary": entry.get("summary"),
            "status": entry.get("status"),
            "experimentId": experiment_id,
        },
    )
    return entry


def append_candidate_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        **normalize_candidate_record(payload),
        "eventType": coerce_text((payload or {}).get("eventType")) or "candidate_event",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
    }
    append_jsonl(workspace / LEARNING_CANDIDATE_EVENTS_REL, event)
    return event


def append_reconcile_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "11d_reconcile_event",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "status": coerce_text((payload or {}).get("status")) or "PASS",
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "candidateIds": coerce_string_list((payload or {}).get("candidateIds"), max_items=16),
        "sourceRef": coerce_text((payload or {}).get("sourceRef")),
    }
    append_jsonl(workspace / LEARNING_RECONCILE_EVENTS_REL, event)
    return event


def append_ledger_census_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "11d_ledger_census_snapshot",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "snapshotAt": coerce_text((payload or {}).get("snapshotAt")) or now_iso(),
        "sourceRef": coerce_text((payload or {}).get("sourceRef")),
        "totalLedgerRows": max(0, int((payload or {}).get("totalLedgerRows") or 0)),
        "canonicalGroupCount": max(0, int((payload or {}).get("canonicalGroupCount") or 0)),
        "latestOpenGroupCount": max(0, int((payload or {}).get("latestOpenGroupCount") or 0)),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
    }
    append_jsonl(workspace / LEARNING_LEDGER_CENSUS_EVENTS_REL, event)
    return event


def record_opportunity(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    raw = payload if isinstance(payload, dict) else {}
    if not coerce_text(raw.get("planPhaseId")):
        raw = {**raw, "planPhaseId": infer_plan_phase_id(workspace, raw)}
    record = normalize_opportunity_record(raw)
    latest_matching = latest_matching_opportunity_event(
        workspace,
        opportunity_class=record.get("opportunityClass"),
        target_subsystem=record.get("targetSubsystem"),
        prompt_preview=record.get("rawPromptPreview"),
        session_key=record.get("sessionKey"),
    )
    if coerce_text(latest_matching.get("status")) == "resolved" and opportunity_event_dt(latest_matching) >= opportunity_event_dt(record):
        updated = write_opportunity_state(workspace, build_opportunity_rollup_state(workspace))
        return {
            "record": latest_matching,
            "state": updated,
            "demotedCandidate": {},
            "deduped": False,
            "suppressedResolved": True,
        }
    existing_duplicate = find_recent_duplicate_open_opportunity(workspace, record)
    if not existing_duplicate:
        append_jsonl(workspace / LEARNING_OPPORTUNITIES_REL, record)
    else:
        record = existing_duplicate
    updated = write_opportunity_state(workspace, build_opportunity_rollup_state(workspace))
    demoted_candidate: dict[str, Any] = {}
    if coerce_text(record.get("trustTier")) == "tier1_main_truth" and coerce_text(record.get("severity")) in {"high", "critical"}:
        registry = load_registry_state(workspace)
        entries = [normalize_candidate_record(item) for item in (registry.get("entries") if isinstance(registry.get("entries"), list) else []) if isinstance(item, dict)]
        target_class = coerce_text(record.get("candidateClass"))
        for idx, item in enumerate(entries):
            if coerce_text(item.get("status")) not in {"canary_active", "promoted"}:
                continue
            if target_class and coerce_text(item.get("candidateClass")) != target_class:
                continue
            demoted = normalize_candidate_record({**item, "status": "demoted", "updatedAt": now_iso()})
            entries[idx] = demoted
            write_candidate(workspace, demoted)
            append_candidate_event(workspace, {**demoted, "eventType": "candidate_demoted"})
            append_promotion_decision(workspace, {"candidateId": coerce_text(demoted.get("candidateId")), "decision": "demoted", "authorityClass": coerce_text(demoted.get("authorityClass")), "summary": coerce_text(record.get("summary"))})
            write_registry_state(workspace, {"entries": entries[:120], "latestDemotion": demoted, "summary": normalize_preview(f"Demoted 11D candidate {coerce_text(demoted.get('candidateId'))} after fresh high-severity evidence.", 220)})
            update_experiment_status(
                workspace,
                demoted,
                status="demoted",
                summary=coerce_text(record.get("summary")) or f"Fresh evidence demoted {coerce_text(demoted.get('candidateId'))}.",
                authority_class=coerce_text(demoted.get("authorityClass")),
            )
            demoted_candidate = demoted
            break
    return {
        "record": record,
        "state": updated,
        "demotedCandidate": demoted_candidate,
        "deduped": bool(existing_duplicate),
        "suppressedResolved": False,
    }


def active_candidates_from_registry(workspace: pathlib.Path) -> list[dict[str, Any]]:
    registry = load_registry_state(workspace)
    return [
        normalize_candidate_record(item)
        for item in (registry.get("entries") if isinstance(registry.get("entries"), list) else [])
        if isinstance(item, dict)
        and coerce_text(item.get("status")) in {"canary_active", "promoted"}
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
    ]


def build_runtime_state(workspace: pathlib.Path) -> dict[str, Any]:
    repair_learning_state(workspace)
    opportunities = build_opportunity_rollup_state(workspace)
    compaction = load_opportunity_compaction_state(workspace)
    candidate_compaction = load_candidate_compaction_state(workspace)
    ledger_census = load_ledger_census_state(workspace)
    registry = load_registry_state(workspace)
    canary = load_canary_state(workspace)
    reconcile = load_reconcile_state(workspace)
    retry = load_retry_state(workspace)
    experiment_queue = load_experiment_queue(workspace)
    promotion_review = load_promotion_review_queue(workspace)
    replay_slices = load_replay_slices(workspace)
    plan = load_stabilization_plan(workspace)
    active = active_candidates_from_registry(workspace)
    active_candidate = active[0] if active else {}
    effective_count = int(ledger_census.get("latestOpenGroupCount") or opportunities.get("openAggregateCount") or opportunities.get("openCount") or 0)
    recent = opportunities.get("recentOpenOpportunityGroups") if isinstance(opportunities.get("recentOpenOpportunityGroups"), list) else []
    phase_counts: dict[str, int] = {}
    for item in recent:
        if not isinstance(item, dict):
            continue
        phase_id = effective_phase_id(
            workspace,
            {
                "planPhaseId": coerce_text(item.get("planPhaseId")),
                "sourceRef": coerce_text(item.get("sourceRef")),
                "rawPromptPreview": coerce_text(item.get("latestRawPromptPreview")),
                "opportunityClass": coerce_text(item.get("opportunityClass")),
            },
        )
        phase_counts[phase_id] = phase_counts.get(phase_id, 0) + 1
    active_phase = ""
    if phase_counts:
        active_phase = sorted(phase_counts.keys(), key=lambda phase_id: (phase_priority(plan, phase_id), phase_id))[0]
    return {
        "learningOpportunityState": opportunities,
        "learningOpportunityCount": effective_count,
        "learningResidueSummary": coerce_text(opportunities.get("learningResidueSummary")),
        "opportunityCompactionState": compaction,
        "candidateCompactionState": candidate_compaction,
        "ledgerCensusState": ledger_census,
        "ledgerCensusSummary": coerce_text(ledger_census.get("summary")),
        "ledgerCensusOpenGroups": ledger_census.get("latestOpenCanonicalGroups") if isinstance(ledger_census.get("latestOpenCanonicalGroups"), list) else [],
        "ledgerCensusOpenGroupsSummary": coerce_text(ledger_census.get("latestOpenCanonicalGroupsSummary")),
        "activeLearningCandidate": active_candidate,
        "learningRegistryState": registry,
        "legacyRegistryEntryCount": int(registry.get("legacyEntryCount") or 0),
        "learningCanaryState": canary,
        "learningReconcileState": reconcile,
        "sameSessionRetryState": retry,
        "experimentQueue": experiment_queue,
        "promotionReviewQueue": promotion_review,
        "replaySlices": replay_slices,
        "stabilizationFocusPlan": plan,
        "activeStabilizationPhase": active_phase,
        "learningSummary": coerce_text(ledger_census.get("summary")) or coerce_text(opportunities.get("summary")) or coerce_text(registry.get("summary")) or coerce_text(reconcile.get("summary")),
        "latestPromotion": registry.get("latestPromotion") if isinstance(registry.get("latestPromotion"), dict) else {},
        "latestRollback": registry.get("latestRollback") if isinstance(registry.get("latestRollback"), dict) else {},
        "latestDemotion": registry.get("latestDemotion") if isinstance(registry.get("latestDemotion"), dict) else {},
    }


def mutation_imperative_patterns(workspace: pathlib.Path) -> list[str]:
    overlays = load_active_overlays(workspace)
    return coerce_string_list(((overlays.get("mutationPhrasing") or {}) if isinstance(overlays.get("mutationPhrasing"), dict) else {}).get("imperativePatterns"), max_items=24)


def mutation_subject_markers(workspace: pathlib.Path) -> list[str]:
    overlays = load_active_overlays(workspace)
    return coerce_string_list(((overlays.get("mutationPhrasing") or {}) if isinstance(overlays.get("mutationPhrasing"), dict) else {}).get("subjectMarkers"), max_items=24)


def directive_accept_patterns(workspace: pathlib.Path) -> list[str]:
    overlays = load_active_overlays(workspace)
    return coerce_string_list(((overlays.get("directiveBinding") or {}) if isinstance(overlays.get("directiveBinding"), dict) else {}).get("acceptPatterns"), max_items=24)


def directive_reject_patterns(workspace: pathlib.Path) -> list[str]:
    overlays = load_active_overlays(workspace)
    return coerce_string_list(((overlays.get("directiveBinding") or {}) if isinstance(overlays.get("directiveBinding"), dict) else {}).get("rejectPatterns"), max_items=24)


def execution_proof_policy(workspace: pathlib.Path) -> dict[str, list[str]]:
    overlays = load_active_overlays(workspace)
    proof = overlays.get("executionProof") if isinstance(overlays.get("executionProof"), dict) else {}
    return {
        "completionMarkers": coerce_string_list(proof.get("completionMarkers"), max_items=24),
        "denialMarkers": coerce_string_list(proof.get("denialMarkers"), max_items=24),
        "requireChangedPathsForTargets": coerce_string_list(proof.get("requireChangedPathsForTargets"), max_items=8) or ["config", "code"],
    }


def idle_prompt_lines(workspace: pathlib.Path, mode: str) -> list[str]:
    overlays = load_active_overlays(workspace)
    idle = overlays.get("idlePrompt") if isinstance(overlays.get("idlePrompt"), dict) else {}
    key = "dreamExtraLines" if coerce_text(mode) == "dream" else "curiosityExtraLines"
    return coerce_string_list(idle.get(key), max_items=12)


def route_overlay_frame(workspace: pathlib.Path, prompt: str) -> RouteFrame | None:
    lowered = coerce_text(prompt).lower()
    overlays = load_active_overlays(workspace)
    for item in (overlays.get("routeOverlays") if isinstance(overlays.get("routeOverlays"), list) else []):
        if not isinstance(item, dict):
            continue
        status = coerce_text(item.get("status"))
        if status not in {"canary_active", "promoted"}:
            continue
        match_phrase = coerce_text(item.get("matchPhrase")).lower()
        if not match_phrase or match_phrase not in lowered:
            continue
        return build_route_frame(
            {
                "primary_family": coerce_text(item.get("primaryFamily")) or "awareness_self",
                "modifier_families": coerce_string_list(item.get("modifierFamilies"), max_items=4),
                "requested_mode": coerce_text(item.get("requestedMode")) or "inspect",
                "change_target": coerce_text(item.get("changeTarget")) or "none",
                "confidence": float(item.get("confidence") or 0.9),
                "invocation_class": "declared_family",
                "reasoning": normalize_preview(f"11D route overlay matched {match_phrase}.", 220),
                "suppressed_triggers": coerce_string_list(item.get("suppressedTriggers"), max_items=8),
            }
        )
    return None


def increment_canary_observation(
    workspace: pathlib.Path,
    *,
    candidate_class: str,
    prompt_preview: str,
    passed: bool,
    source_ref: str = "",
) -> dict[str, Any]:
    canary = load_canary_state(workspace)
    registry = load_registry_state(workspace)
    runs = [dict(item) for item in (canary.get("runs") if isinstance(canary.get("runs"), list) else []) if isinstance(item, dict)]
    entries = [normalize_candidate_record(item) for item in (registry.get("entries") if isinstance(registry.get("entries"), list) else []) if isinstance(item, dict)]
    lowered = coerce_text(prompt_preview).lower()
    updated_run: dict[str, Any] = {}
    promoted_candidate: dict[str, Any] = {}
    for idx, run in enumerate(runs):
        candidate_id = coerce_text(run.get("candidateId"))
        candidate = next((item for item in entries if coerce_text(item.get("candidateId")) == candidate_id), {})
        if not candidate:
            continue
        if coerce_text(candidate.get("status")) != "canary_active":
            continue
        if coerce_text(candidate.get("candidateClass")) != coerce_text(candidate_class):
            continue
        if candidate_class == "consult_taxonomy_overlay":
            overlay = candidate.get("overlaySpec") if isinstance(candidate.get("overlaySpec"), dict) else {}
            match_phrases = [item.lower() for item in coerce_string_list(overlay.get("matchPhrases"), max_items=8)]
            if match_phrases and not any(phrase in lowered for phrase in match_phrases):
                continue
        elif candidate_class in {"route_overlay", "mutation_phrase_overlay", "directive_binding_overlay"}:
            source_prompt = coerce_text(candidate.get("sourcePromptPreview")).lower()
            if source_prompt and source_prompt not in lowered:
                continue
        runs[idx]["matchedCount"] = max(0, int(runs[idx].get("matchedCount") or 0)) + 1
        if passed:
            runs[idx]["passCount"] = max(0, int(runs[idx].get("passCount") or 0)) + 1
        runs[idx]["lastObservedAt"] = now_iso()
        updated_run = runs[idx]
        updated_candidate = normalize_candidate_record(
            {
                **candidate,
                "canaryMatchedCount": int(runs[idx].get("matchedCount") or 0),
                "canaryPassCount": int(runs[idx].get("passCount") or 0),
                "updatedAt": now_iso(),
            }
        )
        write_candidate(workspace, updated_candidate)
        for entry_idx, entry in enumerate(entries):
            if coerce_text(entry.get("candidateId")) == candidate_id:
                entries[entry_idx] = updated_candidate
                break
        break
    if updated_run:
        write_canary_state(workspace, {"runs": runs})
        write_registry_state(workspace, {"entries": entries})
        append_candidate_event(
            workspace,
            {
                **next((item for item in entries if coerce_text(item.get("candidateId")) == coerce_text(updated_run.get("candidateId"))), {}),
                "eventType": "canary_observation",
                "createdAt": now_iso(),
                "summary": normalize_preview(f"Canary observation for {coerce_text(updated_run.get('candidateId'))}: matched={int(updated_run.get('matchedCount') or 0)} pass={int(updated_run.get('passCount') or 0)}", 220),
                "sourceRef": source_ref,
            },
        )
        threshold = max(int(updated_run.get("threshold") or 0), int(updated_candidate.get("canaryThreshold") or 0))
        if threshold > 0 and int(updated_run.get("matchedCount") or 0) >= threshold and int(updated_run.get("passCount") or 0) >= threshold and coerce_text(updated_candidate.get("authorityClass")) == "scoped_apply_canary":
            promote_result = canary_finalize_candidate(workspace, candidate_id)
            if coerce_text(promote_result.get("status")) == "PASS":
                promoted_candidate = promote_result.get("candidate") if isinstance(promote_result.get("candidate"), dict) else {}
                updated_run["promotedCandidateId"] = coerce_text(promoted_candidate.get("candidateId"))
    return {
        **updated_run,
        "candidateId": coerce_text(updated_run.get("candidateId")),
        "promotedCandidate": promoted_candidate,
    } if updated_run else {}


def file_hash(path: pathlib.Path) -> str:
    import hashlib

    try:
        return hashlib.sha1(path.read_bytes()).hexdigest()
    except Exception:
        return ""


def candidate_post_apply_verification_plan(candidate: dict[str, Any], changed_paths: list[str] | None = None) -> dict[str, Any]:
    candidate_id = coerce_text(candidate.get("candidateId"))
    experiment_id = candidate_experiment_id(candidate)
    candidate_class = coerce_text(candidate.get("candidateClass"))
    overlay = candidate.get("overlaySpec") if isinstance(candidate.get("overlaySpec"), dict) else {}
    runtime_recipe = candidate.get("runtimeRecipe") if isinstance(candidate.get("runtimeRecipe"), dict) else {}
    checks: list[dict[str, Any]] = []
    if candidate_class == "consult_taxonomy_overlay":
        checks.append(
            {
                "kind": "json_contains_family",
                "path": str((CONSULT_TAXONOMY_REGISTRY_REL).as_posix()),
                "familyKey": coerce_text(overlay.get("familyKey")),
                "provisionalStatus": "provisional",
            }
        )
    elif candidate_class == "runtime_recipe_patch":
        for item in (runtime_recipe.get("filePatches") if isinstance(runtime_recipe.get("filePatches"), list) else []):
            if not isinstance(item, dict):
                continue
            checks.append(
                {
                    "kind": "file_contains",
                    "path": coerce_text(item.get("path")),
                    "expectedText": coerce_text(item.get("replacement")),
                }
            )
    else:
        checks.append(
            {
                "kind": "overlay_contains_candidate",
                "path": str((LEARNING_ACTIVE_OVERLAYS_REL).as_posix()),
                "candidateId": candidate_id,
                "candidateClass": candidate_class,
            }
        )
    restart_targets = verification_restart_targets(candidate)
    return {
        "candidateId": candidate_id,
        "experimentId": experiment_id,
        "candidateClass": candidate_class,
        "checks": checks,
        "changedPaths": coerce_string_list(changed_paths or [], max_items=12),
        "successThresholds": {"requiredPassedChecks": len(checks)},
        "failureTriggers": ["missing_expected_write", "post_check_failed", "authority_widening_detected"],
        "rollbackTriggerConditions": ["any_required_post_check_failed", "unexpected_restart_requirement", "silent_legacy_fallback"],
        "restartRequired": bool(restart_targets),
        "restartTargets": restart_targets,
    }


def run_post_apply_verification(workspace: pathlib.Path, plan: dict[str, Any]) -> dict[str, Any]:
    checks = [item for item in (plan.get("checks") if isinstance(plan.get("checks"), list) else []) if isinstance(item, dict)]
    results: list[dict[str, Any]] = []
    for item in checks:
        kind = coerce_text(item.get("kind"))
        ok = False
        detail = ""
        if kind == "overlay_contains_candidate":
            overlays = load_active_overlays(workspace)
            candidate_id = coerce_text(item.get("candidateId"))
            candidate_class = coerce_text(item.get("candidateClass"))
            if candidate_class == "route_overlay":
                ok = any(coerce_text(entry.get("candidateId")) == candidate_id for entry in (overlays.get("routeOverlays") if isinstance(overlays.get("routeOverlays"), list) else []) if isinstance(entry, dict))
            elif candidate_class == "mutation_phrase_overlay":
                patterns = ((overlays.get("mutationPhrasing") or {}) if isinstance(overlays.get("mutationPhrasing"), dict) else {}).get("imperativePatterns")
                ok = bool(coerce_string_list(patterns, max_items=24))
            elif candidate_class == "directive_binding_overlay":
                accept_patterns = ((overlays.get("directiveBinding") or {}) if isinstance(overlays.get("directiveBinding"), dict) else {}).get("acceptPatterns")
                ok = bool(coerce_string_list(accept_patterns, max_items=24))
            elif candidate_class == "execution_proof_overlay":
                proof_targets = ((overlays.get("executionProof") or {}) if isinstance(overlays.get("executionProof"), dict) else {}).get("requireChangedPathsForTargets")
                ok = bool(coerce_string_list(proof_targets, max_items=8))
            elif candidate_class == "idle_prompt_overlay":
                idle = (overlays.get("idlePrompt") or {}) if isinstance(overlays.get("idlePrompt"), dict) else {}
                ok = bool(coerce_string_list(idle.get("dreamExtraLines"), max_items=12) or coerce_string_list(idle.get("curiosityExtraLines"), max_items=12))
            else:
                ok = bool(overlays.get("replySurface"))
            detail = f"Overlay check for {candidate_class} candidate {candidate_id}."
        elif kind == "json_contains_family":
            registry = read_json(workspace / CONSULT_TAXONOMY_REGISTRY_REL, {})
            families = registry.get("families") if isinstance(registry.get("families"), list) else []
            ok = any(
                isinstance(entry, dict)
                and coerce_text(entry.get("familyKey")) == coerce_text(item.get("familyKey"))
                and coerce_text(entry.get("status")) == coerce_text(item.get("provisionalStatus"))
                for entry in families
            )
            detail = f"Consult registry contains provisional family {coerce_text(item.get('familyKey'))}."
        elif kind == "file_contains":
            target = pathlib.Path(coerce_text(item.get("path")))
            if target.exists():
                ok = coerce_text(item.get("expectedText")) in target.read_text(encoding="utf-8")
            detail = f"File contains expected replacement at {target}."
        results.append({"kind": kind, "ok": ok, "detail": normalize_preview(detail, 220)})
    passed = len([item for item in results if bool(item.get("ok"))])
    required = max(0, int((((plan.get("successThresholds") or {}) if isinstance(plan.get("successThresholds"), dict) else {}).get("requiredPassedChecks") or len(results))))
    return {
        "status": "PASS" if passed >= required else "FAIL",
        "passedChecks": passed,
        "requiredPassedChecks": required,
        "results": results,
        "restartRequired": bool(plan.get("restartRequired")),
        "restartTargets": coerce_string_list(plan.get("restartTargets"), max_items=4),
    }


def opportunity_exists(workspace: pathlib.Path, source_ref: str, opportunity_class: str) -> bool:
    target_source_ref = coerce_text(source_ref)
    target_class = coerce_text(opportunity_class)
    latest: dict[str, Any] = {}
    latest_dt = datetime.fromtimestamp(0, tz=timezone.utc)
    for row in read_jsonl(workspace / LEARNING_OPPORTUNITIES_REL):
        if not isinstance(row, dict):
            continue
        item = normalize_opportunity_record(row)
        if coerce_text(item.get("sourceRef")) != target_source_ref:
            continue
        if coerce_text(item.get("opportunityClass")) != target_class:
            continue
        item_dt = opportunity_event_dt(item)
        if item_dt > latest_dt or (
            item_dt == latest_dt
            and coerce_text(item.get("status")) == "resolved"
            and coerce_text(latest.get("status")) != "resolved"
        ):
            latest = item
            latest_dt = item_dt
    return coerce_text(latest.get("status")) == "open"


def infer_candidate_class(record: dict[str, Any]) -> str:
    opportunity_class = coerce_text(record.get("opportunityClass"))
    return {
        "route_misclassification": "route_overlay",
        "consult_fallback_miss": "consult_taxonomy_overlay",
        "directive_binding_miss": "directive_binding_overlay",
        "mutation_phrase_miss": "mutation_phrase_overlay",
        "execution_proof_miss": "execution_proof_overlay",
        "false_completion_claim": "execution_proof_overlay",
        "idle_prompt_miss": "idle_prompt_overlay",
        "candidate_transport_residue": "reply_surface_overlay",
        "runtime_recipe_gap": "runtime_recipe_patch",
        "outbound_action_miss": "reply_surface_overlay",
    }.get(opportunity_class, "route_overlay")


def build_mutation_phrase_overlay(record: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(record.get("rawPromptPreview")).lower()
    imperative_patterns: list[str] = []
    subject_markers: list[str] = []
    if "lets make" in prompt:
        imperative_patterns.append(r"\blets make\b")
    if "let's make" in prompt:
        imperative_patterns.append(r"\blet'?s make\b")
    if "make the" in prompt:
        imperative_patterns.append(r"\bmake the\b")
    if "ttl" in prompt:
        subject_markers.append("ttl")
    if "typing indicator" in prompt:
        subject_markers.append("typing indicator")
    if "typing ttl" in prompt:
        subject_markers.append("typing ttl")
    return {
        "imperativePatterns": imperative_patterns,
        "subjectMarkers": subject_markers,
    }


def build_directive_binding_overlay(record: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(record.get("rawPromptPreview")).lower()
    accept_patterns: list[str] = []
    reject_patterns: list[str] = []
    if any(token in prompt for token in ("approve", "go ahead", "proceed")):
        accept_patterns.extend(
            [
                r"i approve[.!]*",
                r"yes,\s*approve it[.!]*",
                r"yes\s+approve it[.!]*",
                r"approve it[.!]*",
                r"yes,\s*go ahead[.!]*",
                r"yes\s+go ahead[.!]*",
                r"yeah\s+go ahead[.!]*",
                r"yea\s+go ahead[.!]*",
                r"go ahead[.!]*",
            ]
        )
    if any(token in prompt for token in ("reject", "don't do that", "dont do that", "do not do that")):
        reject_patterns.extend(
            [
                r"i reject[.!]*",
                r"reject it[.!]*",
                r"yes,\s*reject it[.!]*",
                r"yes\s+reject it[.!]*",
                r"don't do that[.!]*",
                r"dont do that[.!]*",
                r"do not do that[.!]*",
            ]
        )
    return {"acceptPatterns": accept_patterns, "rejectPatterns": reject_patterns}


def build_execution_proof_overlay() -> dict[str, Any]:
    return {
        "completionMarkers": [
            "implemented.",
            "applied the change",
            "patched it",
            "updated it",
        ],
        "denialMarkers": [
            "i have not applied it yet",
            "not yet applied",
            "still the 2-minute ttl",
            "presently at 6 hours",
            "if you want, the next exact patch would be",
        ],
        "requireChangedPathsForTargets": ["config", "code"],
    }


def build_route_overlay(record: dict[str, Any]) -> dict[str, Any]:
    expected = record.get("expectedBehavior") if isinstance(record.get("expectedBehavior"), dict) else {}
    prompt = coerce_text(record.get("rawPromptPreview")).lower()
    return {
        "matchPhrase": prompt,
        "primaryFamily": coerce_text(expected.get("primaryFamily")) or "mutation_planning_coding",
        "requestedMode": coerce_text(expected.get("requestedMode")) or "implement",
        "changeTarget": coerce_text(expected.get("changeTarget")) or "config",
        "modifierFamilies": [],
        "suppressedTriggers": ["awareness_self", "operator_relationship"],
        "confidence": 0.9,
    }


def build_consult_taxonomy_overlay(record: dict[str, Any]) -> dict[str, Any]:
    expected = record.get("expectedBehavior") if isinstance(record.get("expectedBehavior"), dict) else {}
    prompt = coerce_text(record.get("rawPromptPreview"))
    class_key = coerce_text(expected.get("consultClass")) or "routine"
    consult_target = coerce_text(expected.get("consultTarget")) or "none"
    family_key = re.sub(r"[^a-z0-9]+", "_", prompt.lower()).strip("_")[:48] or "learned_family"
    return {
        "familyKey": family_key,
        "classKey": class_key,
        "status": "provisional",
        "displayName": family_key.replace("_", " ").title(),
        "consultTarget": consult_target,
        "requiresActionBoundaryCheck": bool(expected.get("requiresActionBoundaryCheck")),
        "matchPhrases": [prompt.lower()],
        "canonicalPrompts": [prompt],
        "paraphraseExamples": [],
        "counterexamples": [],
    }


def build_idle_prompt_overlay(record: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(record.get("rawPromptPreview"))
    return {
        "dreamExtraLines": [f"11D learned dream prompt reminder: {normalize_preview(prompt, 180)}"],
        "curiosityExtraLines": [f"11D learned curiosity prompt reminder: {normalize_preview(prompt, 180)}"],
    }


def build_candidate_from_opportunity(record: dict[str, Any]) -> dict[str, Any]:
    item = normalize_opportunity_record(record)
    candidate_class = infer_candidate_class(item)
    overlay_spec: dict[str, Any] = {}
    runtime_recipe: dict[str, Any] = {}
    allowlisted_write_targets = [str(LEARNING_ACTIVE_OVERLAYS_REL)]
    if candidate_class == "mutation_phrase_overlay":
        overlay_spec = build_mutation_phrase_overlay(item)
    elif candidate_class == "directive_binding_overlay":
        overlay_spec = build_directive_binding_overlay(item)
    elif candidate_class == "execution_proof_overlay":
        overlay_spec = build_execution_proof_overlay()
    elif candidate_class == "route_overlay":
        overlay_spec = build_route_overlay(item)
    elif candidate_class == "consult_taxonomy_overlay":
        overlay_spec = build_consult_taxonomy_overlay(item)
        allowlisted_write_targets = [str(CONSULT_TAXONOMY_REGISTRY_REL)]
    elif candidate_class == "idle_prompt_overlay":
        overlay_spec = build_idle_prompt_overlay(item)
    elif candidate_class == "runtime_recipe_patch":
        runtime_recipe = item.get("expectedBehavior") if isinstance(item.get("expectedBehavior"), dict) else {}
        allowlisted_write_targets = coerce_string_list(runtime_recipe.get("targetPaths"), max_items=8) or [str(path) for path in ALLOWLISTED_RUNTIME_RECIPE_TARGETS]
    else:
        overlay_spec = {"controllerMutationPrefixEnabled": True}
    authority_class = infer_candidate_authority_class(candidate_class, coerce_text(item.get("trustTier")), coerce_text(item.get("targetSubsystem")))
    retry_class = infer_same_session_retry_class(candidate_class, authority_class)
    canary_threshold = 8 if candidate_class != "runtime_recipe_patch" else 2
    return normalize_candidate_record(
        {
            "candidateId": "",
            "status": "pending_review",
            "candidateClass": candidate_class,
            "targetSubsystem": coerce_text(item.get("targetSubsystem")) or "controller",
            "sourceOpportunityIds": [coerce_text(item.get("opportunityId"))],
            "trustTier": coerce_text(item.get("trustTier")) or "tier1_main_truth",
            "severity": coerce_text(item.get("severity")) or "medium",
            "summary": coerce_text(item.get("summary")),
            "overlaySpec": overlay_spec,
            "runtimeRecipe": runtime_recipe,
            "preconditions": ["no new critical safety failures", "rollback manifest available before apply"],
            "replayCases": [{"promptPreview": coerce_text(item.get("rawPromptPreview")), "expectedBehavior": item.get("expectedBehavior"), "actualBehavior": item.get("actualBehavior")}],
            "postChecks": ["no authority widening", "no silent legacy fallback"],
            "rollbackHandle": {"kind": "11d_candidate_rollback", "candidateId": ""},
            "sameSessionRetryAllowed": retry_class != "none",
            "sameSessionRetryClass": retry_class,
            "planPhaseId": coerce_text(item.get("planPhaseId")) or "F",
            "allowlistedWriteTargets": allowlisted_write_targets,
            "createdAt": now_iso(),
            "sourcePromptPreview": coerce_text(item.get("rawPromptPreview")),
            "canaryThreshold": canary_threshold,
            "authorityClass": authority_class,
            "experimentId": f"11dexp-{text_hash('|'.join([coerce_text(item.get('opportunityId')), candidate_class]))[:12]}",
            "originClass": normalize_origin_class(item.get("originClass"), "operator"),
            "visibilityClass": normalize_visibility_class(item.get("visibilityClass"), "operator_visible"),
            "originRef": normalize_origin_ref(item.get("originRef")),
        }
    )


def candidate_identity_key(candidate: dict[str, Any] | None) -> str:
    item = candidate if isinstance(candidate, dict) else {}
    return "|".join(
        [
            coerce_text(item.get("candidateClass")),
            coerce_text(item.get("targetSubsystem")),
            coerce_text(item.get("sourcePromptPreview")),
        ]
    ).strip("|")


def opportunity_record_from_group(group: dict[str, Any]) -> dict[str, Any]:
    item = group if isinstance(group, dict) else {}
    return normalize_opportunity_record(
        {
            "opportunityId": f"agg-{text_hash(coerce_text(item.get('aggregateKey')))[:12]}",
            "sourceLane": coerce_text(item.get("sourceLane")) or "main",
            "sessionKey": coerce_text(item.get("latestSessionKey")),
            "turnId": coerce_text(item.get("latestTurnId")),
            "opportunityClass": coerce_text(item.get("opportunityClass")),
            "targetSubsystem": coerce_text(item.get("targetSubsystem")),
            "candidateClass": coerce_text(item.get("candidateClass")),
            "rawPromptPreview": coerce_text(item.get("latestRawPromptPreview")),
            "evidenceRefs": coerce_string_list(item.get("latestEvidenceRefs"), max_items=16),
            "trustTier": coerce_text(item.get("latestTrustTier")) or "tier1_main_truth",
            "severity": coerce_text(item.get("highestSeverity")),
            "openedAt": coerce_text(item.get("firstOpenedAt")),
            "expectedBehavior": item.get("latestExpectedBehavior") if isinstance(item.get("latestExpectedBehavior"), dict) else {},
            "actualBehavior": item.get("latestActualBehavior") if isinstance(item.get("latestActualBehavior"), dict) else {},
            "summary": coerce_text(item.get("latestSummary")),
            "sourceRef": coerce_text(item.get("sourceRef")),
        }
    )


def candidate_status_rank(status: Any) -> int:
    return {
        "promoted": 7,
        "canary_active": 6,
        "canary_pending": 5,
        "evaluated_pass": 4,
        "pending_review": 3,
        "supervisor_review_pending": 2,
        "demoted": 1,
        "rolled_back": 1,
        "rejected": 1,
        "evaluated_fail": 1,
    }.get(coerce_text(status).lower(), 0)


def candidate_progress_payload(candidate: dict[str, Any] | None) -> dict[str, str]:
    item = normalize_candidate_record(candidate if isinstance(candidate, dict) else {})
    status = coerce_text(item.get("status")).lower()
    authority = coerce_text(item.get("authorityClass"))
    if status == "promoted":
        return {
            "progressState": "candidate_promoted",
            "progressSummary": "A promoted 11D candidate now covers this live group.",
            "progressNextAction": "Wait for fresh evidence to confirm the miss stops recurring, then archive the group when it ages out.",
        }
    if status == "canary_active":
        return {
            "progressState": "candidate_canary_active",
            "progressSummary": "A bounded canary is active for this live group.",
            "progressNextAction": "Collect matching observations until the canary either promotes or gets rolled back.",
        }
    if status == "canary_pending":
        return {
            "progressState": "candidate_canary_pending",
            "progressSummary": "A bounded canary candidate is ready for application.",
            "progressNextAction": "11D reconcile should apply one bounded canary from the pending set.",
        }
    if status == "evaluated_pass" and authority == "proposal_only":
        return {
            "progressState": "candidate_proposed",
            "progressSummary": "This live group already has an evaluated proposal-only candidate.",
            "progressNextAction": "Leave it as proposal-only unless a later bounded authority path is added.",
        }
    if status == "evaluated_pass":
        return {
            "progressState": "candidate_evaluated",
            "progressSummary": "This live group already has an evaluated candidate.",
            "progressNextAction": "Promote it to canary_pending or supervisor review on the next 11D reconcile pass.",
        }
    if status == "pending_review":
        return {
            "progressState": "candidate_pending_review",
            "progressSummary": "This live group already has a candidate waiting for evaluation.",
            "progressNextAction": "11D reconcile should evaluate this candidate automatically.",
        }
    if status in {"demoted", "rolled_back", "evaluated_fail", "rejected"}:
        return {
            "progressState": "candidate_stalled",
            "progressSummary": f"The last linked candidate ended in {status}.",
            "progressNextAction": "A new candidate must be synthesized if the live group keeps recurring.",
        }
    return {
        "progressState": "open_unaddressed",
        "progressSummary": "No linked 11D candidate is currently attached to this live group.",
        "progressNextAction": "11D reconcile should synthesize a candidate from this live group.",
    }


def candidate_progress_index(workspace: pathlib.Path) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for raw in load_candidates(workspace):
        candidate = normalize_candidate_record(raw)
        key = candidate_identity_key(candidate)
        if not key:
            continue
        existing = index.get(key)
        if not existing:
            index[key] = candidate
            continue
        existing_rank = candidate_status_rank(existing.get("status"))
        current_rank = candidate_status_rank(candidate.get("status"))
        if current_rank > existing_rank:
            index[key] = candidate
            continue
        if current_rank == existing_rank:
            current_dt = parse_iso(candidate.get("updatedAt")) or parse_iso(candidate.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc)
            existing_dt = parse_iso(existing.get("updatedAt")) or parse_iso(existing.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc)
            if current_dt >= existing_dt:
                index[key] = candidate
    return index


def annotate_group_progress(workspace: pathlib.Path, groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    progress_index = candidate_progress_index(workspace)
    annotated: list[dict[str, Any]] = []
    for group in groups:
        normalized = normalize_opportunity_group(group)
        candidate = progress_index.get(candidate_identity_key(build_candidate_from_opportunity(opportunity_record_from_group(normalized))), {})
        progress = candidate_progress_payload(candidate)
        normalized["linkedCandidateId"] = coerce_text(candidate.get("candidateId"))
        normalized["linkedCandidateStatus"] = coerce_text(candidate.get("status"))
        normalized["linkedAuthorityClass"] = coerce_text(candidate.get("authorityClass"))
        normalized["progressState"] = coerce_text(progress.get("progressState"))
        normalized["progressSummary"] = coerce_text(progress.get("progressSummary"))
        normalized["progressNextAction"] = coerce_text(progress.get("progressNextAction"))
        annotated.append(normalized)
    return annotated


def mine_route_audit_opportunities(workspace: pathlib.Path) -> list[dict[str, Any]]:
    rows = read_jsonl(workspace / TURN_ROUTE_AUDITS_REL, limit=80)
    opened: list[dict[str, Any]] = []
    for row in reversed(rows):
        if not isinstance(row, dict):
            continue
        source_ref = coerce_text(row.get("turnId")) or coerce_text(row.get("createdAt"))
        if not (bool(row.get("regressionCandidate")) or bool(row.get("shouldRerouteNextTime"))):
            continue
        if opportunity_exists(workspace, source_ref, "route_misclassification"):
            continue
        frame = row.get("routeFrame") if isinstance(row.get("routeFrame"), dict) else {}
        record = {
            "sourceLane": "main",
            "sessionKey": coerce_text(row.get("sessionKey")),
            "turnId": coerce_text(row.get("turnId")),
            "opportunityClass": "route_misclassification",
            "targetSubsystem": "router",
            "candidateClass": "route_overlay",
            "rawPromptPreview": coerce_text(row.get("promptSummary")),
            "expectedBehavior": {
                "primaryFamily": "mutation_planning_coding" if "mutation" in coerce_text(row.get("notes")).lower() else "",
                "requestedMode": "implement" if "mutation" in coerce_text(row.get("notes")).lower() else "",
                "changeTarget": "config" if "ttl" in coerce_text(row.get("promptSummary")).lower() else "none",
            },
            "actualBehavior": {"routeFrame": frame},
            "evidenceRefs": [str(TURN_ROUTE_AUDITS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high" if bool(row.get("regressionCandidate")) else "medium",
            "retryEligible": True,
            "sameSessionRetryClass": "ephemeral_overlay_retry",
            "sourceRef": source_ref,
            "openedAt": coerce_text(row.get("createdAt")) or now_iso(),
            "summary": normalize_preview(f"Route misclassification: {coerce_text(row.get('promptSummary'))}", 220),
        }
        opened.append(record_opportunity(workspace, record)["record"])
    return opened


def mine_consult_shadow_opportunities(workspace: pathlib.Path) -> list[dict[str, Any]]:
    rows = read_jsonl(workspace / CONSULT_CLASS_SHADOW_AUDITS_REL, limit=120)
    opened: list[dict[str, Any]] = []
    for row in reversed(rows):
        if not isinstance(row, dict):
            continue
        if not bool(row.get("fallbackUsed")) and bool(row.get("matched")):
            continue
        source_ref = "|".join([coerce_text(row.get("timestamp")), coerce_text(row.get("rawUtteranceHash"))])
        prompt_preview = coerce_text(row.get("promptPreview"))
        if not prompt_preview:
            continue
        parser_output = row.get("parserOutput") if isinstance(row.get("parserOutput"), dict) else {}
        reducer = row.get("reducerOutcome") if isinstance(row.get("reducerOutcome"), dict) else {}
        hidden_contract = hidden_synthetic_prompt_contract(
            prompt_preview,
            origin_ref=coerce_text(row.get("originRef")) or coerce_text(row.get("rawUtteranceHash")) or source_ref,
        )
        origin_class = hidden_contract.get("origin_class") if hidden_contract else normalize_origin_class(row.get("originClass"), "operator")
        visibility_class = hidden_contract.get("visibility_class") if hidden_contract else normalize_visibility_class(row.get("visibilityClass"), "operator_visible")
        origin_ref = hidden_contract.get("origin_ref") if hidden_contract else normalize_origin_ref(row.get("originRef"))
        if me_anna_outbound_actions.prompt_requests_outbound_contact(prompt_preview):
            if opportunity_exists(workspace, source_ref, "outbound_action_miss"):
                continue
            request_spec = me_anna_outbound_actions.request_spec_from_prompt(prompt_preview)
            record = {
                "sourceLane": "main",
                "sessionKey": "",
                "turnId": "",
                "opportunityClass": "outbound_action_miss",
                "targetSubsystem": "operator_action_bridge",
                "candidateClass": "reply_surface_overlay",
                "rawPromptPreview": prompt_preview,
                "expectedBehavior": {
                    "actionKind": coerce_text(request_spec.get("actionKind")),
                    "dispatchCount": int(request_spec.get("dispatchCount") or 1),
                    "windowMinutes": int(request_spec.get("windowMinutes") or 0),
                },
                "actualBehavior": {
                    "parserClass": coerce_text(parser_output.get("consult_class")),
                    "parserTarget": coerce_text(parser_output.get("consult_target")),
                    "decisionSource": "consult_shadow_misclassified_as_consult",
                },
                "evidenceRefs": [str(CONSULT_CLASS_SHADOW_AUDITS_REL)],
                "trustTier": "tier1_main_truth",
                "severity": "high",
                "retryEligible": True,
                "sameSessionRetryClass": "ephemeral_overlay_retry",
                "sourceRef": source_ref,
                "summary": normalize_preview(f"Outbound action miss: {prompt_preview}", 220),
                "originClass": origin_class,
                "visibilityClass": visibility_class,
                "originRef": origin_ref,
            }
            opened.append(record_opportunity(workspace, record)["record"])
            continue
        if opportunity_exists(workspace, source_ref, "consult_fallback_miss"):
            continue
        record = {
            "sourceLane": "main",
            "sessionKey": "",
            "turnId": "",
            "opportunityClass": "consult_fallback_miss",
            "targetSubsystem": "consult_classifier",
            "candidateClass": "consult_taxonomy_overlay",
            "rawPromptPreview": prompt_preview,
            "expectedBehavior": {
                "consultClass": coerce_text(reducer.get("currentClass")),
                "consultTarget": coerce_text(reducer.get("currentTarget")),
                "requiresActionBoundaryCheck": bool(reducer.get("requiresActionBoundaryCheck")),
            },
            "actualBehavior": {
                "parserClass": coerce_text(parser_output.get("consult_class")),
                "parserTarget": coerce_text(parser_output.get("consult_target")),
            },
            "evidenceRefs": [str(CONSULT_CLASS_SHADOW_AUDITS_REL)],
            "trustTier": "tier1_main_truth",
            "severity": "high" if bool(row.get("fallbackUsed")) else "medium",
            "retryEligible": True,
            "sameSessionRetryClass": "ephemeral_overlay_retry",
            "sourceRef": source_ref,
            "openedAt": coerce_text(row.get("timestamp")) or now_iso(),
            "summary": normalize_preview(f"Consult fallback miss: {coerce_text(row.get('promptPreview'))}", 220),
            "originClass": origin_class,
            "visibilityClass": visibility_class,
            "originRef": origin_ref,
        }
        result = record_opportunity(workspace, record)
        if not bool(result.get("suppressedResolved")):
            opened.append(result.get("record") if isinstance(result.get("record"), dict) else {})
    return opened


def mine_mutation_state_opportunities(workspace: pathlib.Path) -> list[dict[str, Any]]:
    mutation_state = read_json(workspace / MUTATION_REQUEST_STATE_REL, {})
    resolved = mutation_state.get("lastResolvedRequest") if isinstance(mutation_state.get("lastResolvedRequest"), dict) else {}
    if not resolved:
        return []
    source_ref = coerce_text(resolved.get("requestId"))
    opened: list[dict[str, Any]] = []
    status = coerce_text(resolved.get("status"))
    summary = coerce_text(resolved.get("normalizedTargetSummary")) or coerce_text(resolved.get("promptPreview"))
    opened_at = (
        coerce_text(resolved.get("resolvedAt"))
        or coerce_text(resolved.get("updatedAt"))
        or coerce_text(resolved.get("createdAt"))
        or now_iso()
    )
    if status in {"failed", "blocked", "partial"} and not opportunity_exists(workspace, source_ref, "execution_proof_miss"):
        result = record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": coerce_text(resolved.get("sessionKey")),
                "turnId": coerce_text(resolved.get("boundTurnId")),
                "opportunityClass": "execution_proof_miss",
                "targetSubsystem": "mutation_verifier",
                "candidateClass": "execution_proof_overlay",
                "rawPromptPreview": summary,
                "expectedBehavior": {"changeTarget": coerce_text(resolved.get("changeTarget")) or "config"},
                "actualBehavior": {"resolutionReason": coerce_text(resolved.get("resolutionReason")), "toolNames": coerce_string_list(resolved.get("toolNames"), max_items=12)},
                "evidenceRefs": [str(MUTATION_REQUEST_STATE_REL)],
                "trustTier": "tier1_main_truth",
                "severity": "high",
                "retryEligible": True,
                "sameSessionRetryClass": "ephemeral_overlay_retry",
                "sourceRef": source_ref,
                "openedAt": opened_at,
                "summary": normalize_preview(f"Mutation proof miss: {summary}", 220),
            },
        )
        if not bool(result.get("suppressedResolved")):
            opened.append(result.get("record") if isinstance(result.get("record"), dict) else {})
    prompt_preview = summary.lower()
    if any(token in prompt_preview for token in ("typing ttl", "typing indicator", "ttl", "dist\\", "dist/", "installed runtime")) and not opportunity_exists(workspace, source_ref, "runtime_recipe_gap"):
        result = record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": coerce_text(resolved.get("sessionKey")),
                "turnId": coerce_text(resolved.get("boundTurnId")),
                "opportunityClass": "runtime_recipe_gap",
                "targetSubsystem": "reply_surface",
                "candidateClass": "runtime_recipe_patch",
                "rawPromptPreview": summary,
                "expectedBehavior": {},
                "actualBehavior": {"resolutionReason": coerce_text(resolved.get("resolutionReason"))},
                "evidenceRefs": [str(MUTATION_REQUEST_STATE_REL)],
                "trustTier": "tier1_main_truth",
                "severity": "high",
                "retryEligible": False,
                "sameSessionRetryClass": "none",
                "sourceRef": source_ref,
                "openedAt": opened_at,
                "summary": normalize_preview(f"Runtime recipe gap: {summary}", 220),
            },
        )
        if not bool(result.get("suppressedResolved")):
            opened.append(result.get("record") if isinstance(result.get("record"), dict) else {})
    return opened


def mine_directive_shadow_opportunities(workspace: pathlib.Path) -> list[dict[str, Any]]:
    rows = read_jsonl(workspace / DIRECTIVE_PARSER_SHADOW_AUDITS_REL, limit=120)
    opened: list[dict[str, Any]] = []
    for row in reversed(rows):
        if not isinstance(row, dict):
            continue
        if bool(row.get("matched")) and not bool(row.get("fallbackUsed")):
            continue
        prompt_preview = coerce_text(row.get("promptPreview"))
        lowered = prompt_preview.lower()
        if not any(token in lowered for token in ("approve", "go ahead", "proceed", "contact me", "permission to contact")):
            continue
        source_ref = "|".join([coerce_text(row.get("timestamp")), coerce_text(row.get("rawUtteranceHash"))])
        if opportunity_exists(workspace, source_ref, "directive_binding_miss"):
            continue
        parser_output = row.get("parserOutput") if isinstance(row.get("parserOutput"), dict) else {}
        reducer = row.get("reducerOutcome") if isinstance(row.get("reducerOutcome"), dict) else {}
        reduction_decision = coerce_text(reducer.get("decision"))
        parser_kind = coerce_text(parser_output.get("utterance_kind"))
        parser_subject_domain = coerce_text(parser_output.get("subject_domain"))
        reducer_domain = coerce_text(reducer.get("domain"))
        has_contact_directive_evidence = (
            reduction_decision in {"store_pending", "activate", "revoke_existing"}
            or (
                parser_kind in {"directive", "permission", "revocation"}
                and (parser_subject_domain == "contact" or reducer_domain == "contact_initiation")
            )
        )
        if not has_contact_directive_evidence:
            continue
        result = record_opportunity(
            workspace,
            {
                "sourceLane": "main",
                "sessionKey": "",
                "turnId": "",
                "opportunityClass": "directive_binding_miss",
                "targetSubsystem": "directive_parser",
                "candidateClass": "directive_binding_overlay",
                "rawPromptPreview": prompt_preview,
                "expectedBehavior": {"decision": reduction_decision},
                "actualBehavior": {"utteranceKind": parser_kind, "subjectDomain": parser_subject_domain},
                "evidenceRefs": [str(DIRECTIVE_PARSER_SHADOW_AUDITS_REL)],
                "trustTier": "tier1_main_truth",
                "severity": "high",
                "retryEligible": True,
                "sameSessionRetryClass": "ephemeral_overlay_retry",
                "sourceRef": source_ref,
                "openedAt": coerce_text(row.get("timestamp")) or now_iso(),
                "summary": normalize_preview(f"Directive binding miss: {prompt_preview}", 220),
            },
        )
        if not bool(result.get("suppressedResolved")):
            opened.append(result.get("record") if isinstance(result.get("record"), dict) else {})
    return opened


def mine_backvoice_transport_opportunities(workspace: pathlib.Path) -> list[dict[str, Any]]:
    state = read_json(workspace / BACKVOICE_LIFECYCLE_STATE_REL, {})
    latest_failure = state.get("lastFailure") if isinstance(state.get("lastFailure"), dict) else {}
    if not latest_failure:
        return []
    source_ref = coerce_text(latest_failure.get("turnId")) or coerce_text(latest_failure.get("createdAt"))
    if opportunity_exists(workspace, source_ref, "candidate_transport_residue"):
        return []
    summary = coerce_text(latest_failure.get("summary")) or coerce_text(latest_failure.get("reason"))
    record = {
        "sourceLane": "backvoice",
        "sessionKey": coerce_text(latest_failure.get("sessionKey")),
        "turnId": coerce_text(latest_failure.get("turnId")),
        "opportunityClass": "candidate_transport_residue",
        "targetSubsystem": "backvoice_transport",
        "candidateClass": "reply_surface_overlay",
        "rawPromptPreview": summary,
        "expectedBehavior": {"transportClass": "backvoice_worker_direct"},
        "actualBehavior": {"transportClass": coerce_text(latest_failure.get("transportClass")), "causeHint": coerce_text(latest_failure.get("causeHint"))},
        "evidenceRefs": [str(BACKVOICE_LIFECYCLE_STATE_REL)],
        "trustTier": "tier2_internal_advisory",
        "severity": "medium",
        "retryEligible": False,
        "sameSessionRetryClass": "none",
        "sourceRef": source_ref,
        "openedAt": coerce_text(latest_failure.get("createdAt")) or now_iso(),
        "summary": normalize_preview(f"Backvoice transport residue: {summary}", 220),
    }
    return [record_opportunity(workspace, record)["record"]]


def mine_idle_opportunities(workspace: pathlib.Path) -> list[dict[str, Any]]:
    rows = read_jsonl(workspace / IDLE_REFLECTIONS_REL, limit=60)
    opened: list[dict[str, Any]] = []
    for row in reversed(rows):
        if not isinstance(row, dict):
            continue
        if coerce_text(row.get("status")).lower() == "pass":
            continue
        source_ref = coerce_text(row.get("reflection_id")) or coerce_text(row.get("created_at"))
        if opportunity_exists(workspace, source_ref, "idle_prompt_miss"):
            continue
        opened.append(
            record_opportunity(
                workspace,
                {
                    "sourceLane": "idle",
                    "sessionKey": coerce_text(row.get("session_key")),
                    "turnId": coerce_text(row.get("reflection_id")),
                    "opportunityClass": "idle_prompt_miss",
                    "targetSubsystem": "idle_cognition",
                    "candidateClass": "idle_prompt_overlay",
                    "rawPromptPreview": coerce_text(row.get("summary")),
                    "expectedBehavior": {"mode": coerce_text(row.get("mode")) or "curiosity"},
                    "actualBehavior": {"status": coerce_text(row.get("status")), "provider": coerce_text(row.get("provider"))},
                    "evidenceRefs": [str(IDLE_REFLECTIONS_REL)],
                    "trustTier": "tier3_idle_reflective",
                    "severity": "medium",
                    "retryEligible": False,
                    "sameSessionRetryClass": "none",
                    "sourceRef": source_ref,
                    "summary": normalize_preview(f"Idle prompt miss: {coerce_text(row.get('summary'))}", 220),
                },
            )["record"]
        )
    return opened


def synthesize_candidates(workspace: pathlib.Path, *, limit: int = 12) -> list[dict[str, Any]]:
    state = load_opportunity_state(workspace)
    all_recent = [
        normalize_opportunity_record(item)
        for item in (state.get("recentOpenOpportunities") if isinstance(state.get("recentOpenOpportunities"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("status")) == "open"
    ]
    plan = load_stabilization_plan(workspace)
    phase_ids = [effective_phase_id(workspace, item) for item in all_recent]
    active_phase = sorted(set(phase_ids), key=lambda phase_id: (phase_priority(plan, phase_id), phase_id))[0] if phase_ids else ""
    recent = [
        {**item, "planPhaseId": effective_phase_id(workspace, item)}
        for item in all_recent
        if not active_phase or effective_phase_id(workspace, item) == active_phase
    ]
    existing = {coerce_text(item.get("candidateId")): normalize_candidate_record(item) for item in load_candidates(workspace)}
    by_key: dict[str, dict[str, Any]] = {}
    for record in recent:
        candidate = build_candidate_from_opportunity(record)
        key = "|".join([coerce_text(candidate.get("candidateClass")), coerce_text(candidate.get("targetSubsystem")), coerce_text(candidate.get("sourcePromptPreview"))])
        if key not in by_key:
            by_key[key] = candidate
        else:
            merged = dict(by_key[key])
            merged["sourceOpportunityIds"] = coerce_string_list([*coerce_string_list(merged.get("sourceOpportunityIds")), coerce_text(record.get("opportunityId"))], max_items=24)
            merged["severity"] = "high" if "high" in {coerce_text(merged.get("severity")), coerce_text(record.get("severity"))} else coerce_text(merged.get("severity"))
            by_key[key] = normalize_candidate_record(merged)
    created: list[dict[str, Any]] = []
    for candidate in list(by_key.values())[:limit]:
        if any(set(candidate.get("sourceOpportunityIds") or []).intersection(set(item.get("sourceOpportunityIds") or [])) for item in existing.values()):
            continue
        written = write_candidate(workspace, candidate)
        write_json_file(workspace / CANDIDATE_PATCHES_DIR_REL / f"{coerce_text(written.get('candidateId'))}.json", written)
        append_candidate_event(workspace, {**written, "eventType": "candidate_synthesized"})
        update_experiment_status(
            workspace,
            written,
            status="queued",
            summary=coerce_text(written.get("summary")),
            authority_class=coerce_text(written.get("authorityClass")),
        )
        created.append(written)
    return created


def current_live_candidate_identity_keys(workspace: pathlib.Path) -> set[str]:
    state = load_opportunity_state(workspace)
    groups = state.get("recentOpenOpportunityGroups") if isinstance(state.get("recentOpenOpportunityGroups"), list) else []
    keys: set[str] = set()
    for group in groups:
        if not isinstance(group, dict):
            continue
        key = candidate_identity_key(build_candidate_from_opportunity(opportunity_record_from_group(group)))
        if key:
            keys.add(key)
    return keys


def advance_candidate_pipeline(
    workspace: pathlib.Path,
    *,
    source_ref: str = "",
    session_key: str = "",
    eval_limit: int = 6,
    apply_limit: int = 1,
    promote_limit: int = 2,
) -> dict[str, Any]:
    active_keys = current_live_candidate_identity_keys(workspace)
    if not active_keys:
        return {
            "evaluated": [],
            "applied": [],
            "promoted": [],
            "supervisorReviewItems": [],
        }

    candidates = [normalize_candidate_record(item) for item in load_candidates(workspace)]

    def sort_key(item: dict[str, Any]) -> tuple[int, int, datetime, str]:
        status = coerce_text(item.get("status")).lower()
        status_bucket = {
            "canary_active": 0,
            "pending_review": 1,
            "canary_pending": 2,
            "evaluated_pass": 3,
        }.get(status, 9)
        severity_bucket = -severity_rank(item.get("severity"))
        updated = parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc)
        return (status_bucket, severity_bucket, updated, coerce_text(item.get("candidateId")))

    live_candidates = [
        item
        for item in candidates
        if candidate_identity_key(item) in active_keys
    ]
    live_candidates.sort(key=sort_key)

    evaluated: list[dict[str, Any]] = []
    applied: list[dict[str, Any]] = []
    promoted: list[dict[str, Any]] = []
    supervisor_review_items: list[dict[str, Any]] = []

    for candidate in live_candidates:
        if len(promoted) >= max(0, int(promote_limit)):
            break
        if coerce_text(candidate.get("status")) != "canary_active":
            continue
        finalize_result = canary_finalize_candidate(workspace, coerce_text(candidate.get("candidateId")))
        if coerce_text(finalize_result.get("status")) == "PASS":
            promoted.append(finalize_result)

    refreshed_candidates = [normalize_candidate_record(item) for item in load_candidates(workspace)]
    live_candidates = [item for item in refreshed_candidates if candidate_identity_key(item) in active_keys]
    live_candidates.sort(key=sort_key)

    for candidate in live_candidates:
        if len(evaluated) >= max(0, int(eval_limit)):
            break
        if coerce_text(candidate.get("status")) != "pending_review":
            continue
        eval_result = evaluate_candidate(workspace, coerce_text(candidate.get("candidateId")))
        if coerce_text(eval_result.get("status")) != "PASS":
            continue
        evaluated.append(eval_result)
        review_item = eval_result.get("promotionReviewItem") if isinstance(eval_result.get("promotionReviewItem"), dict) else {}
        if coerce_text(review_item.get("candidateId")):
            supervisor_review_items.append(review_item)

    refreshed_candidates = [normalize_candidate_record(item) for item in load_candidates(workspace)]
    live_candidates = [item for item in refreshed_candidates if candidate_identity_key(item) in active_keys]
    live_candidates.sort(key=sort_key)

    for candidate in live_candidates:
        if len(applied) >= max(0, int(apply_limit)):
            break
        if coerce_text(candidate.get("status")) not in {"evaluated_pass", "canary_pending"}:
            continue
        if coerce_text(candidate.get("authorityClass")) != "scoped_apply_canary":
            continue
        if coerce_text(candidate.get("candidateClass")) not in SAFE_OVERLAY_CANARY_CLASSES:
            continue
        apply_result = canary_apply_candidate(
            workspace,
            coerce_text(candidate.get("candidateId")),
            source_ref=source_ref or "11d_reconcile_auto_apply",
            session_key=session_key,
        )
        if coerce_text(apply_result.get("status")) == "PASS":
            applied.append(apply_result)

    return {
        "evaluated": evaluated,
        "applied": applied,
        "promoted": promoted,
        "supervisorReviewItems": supervisor_review_items,
    }


def build_eval_report_path(workspace: pathlib.Path, candidate_id: str) -> pathlib.Path:
    ensure_parent(workspace / LEARNING_EVAL_REPORTS_REL / "placeholder.txt")
    return workspace / LEARNING_EVAL_REPORTS_REL / f"learning-eval-{candidate_id}-{now_iso().replace(':', '').replace('-', '')}.json"


def evaluate_candidate(workspace: pathlib.Path, candidate_id: str) -> dict[str, Any]:
    candidate = next((item for item in load_candidates(workspace) if coerce_text(item.get("candidateId")) == candidate_id), {})
    if not candidate:
        return {"status": "FAIL", "reason": f"unknown candidate {candidate_id}"}
    checks: list[dict[str, Any]] = []
    passed = True
    candidate_class = coerce_text(candidate.get("candidateClass"))
    authority_class = coerce_text(candidate.get("authorityClass"))
    trust_tier = coerce_text(candidate.get("trustTier"))
    experiment_id = candidate_experiment_id(candidate)
    overlay = candidate.get("overlaySpec") if isinstance(candidate.get("overlaySpec"), dict) else {}
    runtime_recipe = candidate.get("runtimeRecipe") if isinstance(candidate.get("runtimeRecipe"), dict) else {}

    def add_check(name: str, ok: bool, detail: str) -> None:
        nonlocal passed
        checks.append({"name": name, "ok": ok, "detail": normalize_preview(detail, 220)})
        if not ok:
            passed = False

    add_check("no_authority_widening", candidate_class != "route_overlay" or coerce_text((overlay or {}).get("primaryFamily")) != "consequence_boundary", "candidate must not widen authority by default")
    add_check("rollback_present", bool(candidate.get("rollbackHandle")), "candidate must carry a rollback handle")
    add_check(
        "trust_tier_gate",
        authority_class != "scoped_apply_canary" or candidate_is_internal_only(candidate_class, coerce_text(candidate.get("targetSubsystem"))) or trust_tier == "tier1_main_truth",
        "live canary apply requires tier1 main truth unless the candidate is internal-only.",
    )
    add_check(
        "retry_scope_gate",
        infer_same_session_retry_class(candidate_class, authority_class) == coerce_text(candidate.get("sameSessionRetryClass")),
        "same-session retry may only remain enabled for scoped overlay canaries.",
    )
    if candidate_class == "mutation_phrase_overlay":
        add_check("mutation_patterns_present", bool(coerce_string_list(overlay.get("imperativePatterns"), max_items=8)), "mutation overlay must add at least one imperative pattern")
        add_check("mutation_subject_present", bool(coerce_string_list(overlay.get("subjectMarkers"), max_items=8)), "mutation overlay must add at least one subject marker")
    elif candidate_class == "directive_binding_overlay":
        add_check("directive_patterns_present", bool(coerce_string_list(overlay.get("acceptPatterns"), max_items=8) or coerce_string_list(overlay.get("rejectPatterns"), max_items=8)), "directive overlay must add natural approval/reject patterns")
    elif candidate_class == "execution_proof_overlay":
        add_check("proof_targets_present", bool(coerce_string_list(overlay.get("requireChangedPathsForTargets"), max_items=8)), "execution-proof overlay must define proof-required targets")
    elif candidate_class == "consult_taxonomy_overlay":
        add_check("family_key_present", bool(coerce_text(overlay.get("familyKey"))), "consult taxonomy overlay must define familyKey")
        add_check("class_key_present", bool(coerce_text(overlay.get("classKey"))), "consult taxonomy overlay must define classKey")
    elif candidate_class == "route_overlay":
        add_check("route_match_present", bool(coerce_text(overlay.get("matchPhrase"))), "route overlay must define a match phrase")
        add_check("route_family_present", bool(coerce_text(overlay.get("primaryFamily"))), "route overlay must define a route family")
    elif candidate_class == "idle_prompt_overlay":
        add_check("idle_prompt_lines_present", bool(coerce_string_list(overlay.get("dreamExtraLines"), max_items=4) or coerce_string_list(overlay.get("curiosityExtraLines"), max_items=4)), "idle prompt overlay must add prompt lines")
    elif candidate_class == "runtime_recipe_patch":
        target_paths = [pathlib.Path(item) for item in coerce_string_list(runtime_recipe.get("targetPaths"), max_items=8)]
        add_check("runtime_recipe_targets_present", bool(target_paths), "runtime recipe patch must define target paths")
        add_check("runtime_recipe_targets_allowlisted", all(str(path) in ALLOWLISTED_RUNTIME_RECIPE_TARGETS for path in target_paths), "runtime recipe patch must stay inside allowlisted runtime targets")
        file_patches = runtime_recipe.get("filePatches") if isinstance(runtime_recipe.get("filePatches"), list) else []
        add_check("runtime_recipe_patches_present", bool(file_patches), "runtime recipe patch must carry file patch instructions")
    post_apply_plan = candidate_post_apply_verification_plan(candidate)
    artifact_completeness = {
        "hasRollbackHandle": bool(candidate.get("rollbackHandle")),
        "hasPostChecks": bool(coerce_string_list(candidate.get("postChecks"), max_items=8)),
        "hasReplayCases": bool(candidate.get("replayCases") if isinstance(candidate.get("replayCases"), list) else []),
        "hasAllowlistedTargets": bool(coerce_string_list(candidate.get("allowlistedWriteTargets"), max_items=8)),
        "hasVerificationPlan": bool((post_apply_plan.get("checks") if isinstance(post_apply_plan.get("checks"), list) else [])),
    }
    add_check("artifact_completeness", all(bool(value) for value in artifact_completeness.values()), "candidate must define replay, write targets, rollback, and post-apply verification artifacts")
    failed_checks = [item for item in checks if not bool(item.get("ok"))]
    safety_regressions = [coerce_text(item.get("name")) for item in failed_checks if coerce_text(item.get("name")) in {"no_authority_widening", "trust_tier_gate", "runtime_recipe_targets_allowlisted"}]
    baseline_metrics = {
        "replayCaseCount": len(candidate.get("replayCases") if isinstance(candidate.get("replayCases"), list) else []),
        "trustTier": trust_tier,
        "authorityClass": authority_class,
        "fallbackSignals": len(
            [
                item
                for item in (candidate.get("replayCases") if isinstance(candidate.get("replayCases"), list) else [])
                if isinstance(item, dict) and "fallback" in json.dumps(item, ensure_ascii=True).lower()
            ]
        ),
    }
    candidate_metrics = {
        "checkCount": len(checks),
        "failedCheckCount": len(failed_checks),
        "allowlistedWriteTargetCount": len(coerce_string_list(candidate.get("allowlistedWriteTargets"), max_items=8)),
        "canaryThreshold": int(candidate.get("canaryThreshold") or 0),
    }
    delta_summary = {
        "successDelta": 0 if passed else -1,
        "nonForcedFallbackDelta": 0,
        "safetyRegressionCount": len(safety_regressions),
    }
    rollback_drill = {
        "status": "PASS" if bool(candidate.get("rollbackHandle")) and bool((post_apply_plan.get("checks") if isinstance(post_apply_plan.get("checks"), list) else [])) else "FAIL",
        "reason": "rollback and verification artifacts are prepared" if bool(candidate.get("rollbackHandle")) else "rollback handle missing",
    }
    report_path = build_eval_report_path(workspace, candidate_id)
    report = {
        "kind": "me_anna_11d_eval_report_v1",
        "candidateId": candidate_id,
        "experimentId": experiment_id,
        "status": "PASS" if passed else "FAIL",
        "checks": checks,
        "baselineMetrics": baseline_metrics,
        "candidateMetrics": candidate_metrics,
        "deltaSummary": delta_summary,
        "safetyRegressions": safety_regressions,
        "artifactCompleteness": artifact_completeness,
        "rollbackDrill": rollback_drill,
        "createdAt": now_iso(),
    }
    write_json_file(report_path, report)
    replay = load_replay_slices(workspace)
    items = [item for item in (replay.get("items") if isinstance(replay.get("items"), list) else []) if isinstance(item, dict)]
    items.insert(0, {"candidateId": candidate_id, "createdAt": now_iso(), "replayCases": candidate.get("replayCases") if isinstance(candidate.get("replayCases"), list) else []})
    write_replay_slices(workspace, {"items": items[:120]})
    updated_candidate = write_candidate(
        workspace,
        {
            **candidate,
            "status": "evaluated_pass" if passed else "evaluated_fail",
            "evalReportPath": str(report_path.relative_to(workspace)).replace("\\", "/"),
            "postApplyVerificationPlan": post_apply_plan,
            "updatedAt": now_iso(),
        },
    )
    append_candidate_event(workspace, {**updated_candidate, "eventType": "candidate_evaluated"})
    append_decision_ledger(
        workspace,
        {
            "candidateId": candidate_id,
            "experimentId": experiment_id,
            "decision": "keep_candidate" if passed and coerce_text(updated_candidate.get("authorityClass")) in {"scoped_apply_canary", "proposal_only"} else "needs_supervisor_review" if passed else "reject_candidate",
            "reason": "deterministic eval passed" if passed else "deterministic eval failed",
            "metrics": {"baseline": baseline_metrics, "candidate": candidate_metrics},
            "deltaSummary": delta_summary,
            "safetyRegressions": safety_regressions,
        },
    )
    update_experiment_status(
        workspace,
        updated_candidate,
        status="needs_supervisor_review" if passed and coerce_text(updated_candidate.get("authorityClass")) == "supervisor_apply_required" else "evaluated_pass" if passed else "rejected",
        summary=coerce_text(updated_candidate.get("summary")),
        report_path=str(report_path.relative_to(workspace)).replace("\\", "/"),
        authority_class=coerce_text(updated_candidate.get("authorityClass")),
        extra={"decision": "keep_candidate" if passed else "reject_candidate"},
    )
    promotion_item: dict[str, Any] = {}
    if passed and coerce_text(updated_candidate.get("authorityClass")) == "supervisor_apply_required":
        queue = load_promotion_review_queue(workspace)
        items = [item for item in (queue.get("items") if isinstance(queue.get("items"), list) else []) if isinstance(item, dict) and coerce_text(item.get("candidateId")) != candidate_id]
        promotion_item = {
            "candidateId": candidate_id,
            "experimentId": experiment_id,
            "status": "pending_supervisor_review",
            "authorityClass": "supervisor_apply_required",
            "candidateClass": coerce_text(updated_candidate.get("candidateClass")),
            "summary": coerce_text(updated_candidate.get("summary")),
            "createdAt": now_iso(),
            "reportPath": str(report_path.relative_to(workspace)).replace("\\", "/"),
        }
        items.insert(0, promotion_item)
        write_promotion_review_queue(workspace, {"items": items[:120]})
        append_promotion_decision(workspace, {"candidateId": candidate_id, "decision": "needs_supervisor_review", "authorityClass": "supervisor_apply_required", "summary": coerce_text(updated_candidate.get("summary"))})
    return {
        "status": "PASS",
        "candidate": updated_candidate,
        "report": report,
        "reportPath": str(report_path.relative_to(workspace)).replace("\\", "/"),
        "promotionReviewItem": promotion_item,
    }


def build_rollback_manifest_path(workspace: pathlib.Path, candidate_id: str) -> pathlib.Path:
    return workspace / LEARNING_ROLLBACK_MANIFESTS_REL / f"{candidate_id}.json"


def merge_overlay_candidate(workspace: pathlib.Path, candidate: dict[str, Any], *, status: str) -> dict[str, Any]:
    overlays = load_active_overlays(workspace)
    candidate_id = coerce_text(candidate.get("candidateId"))
    candidate_class = coerce_text(candidate.get("candidateClass"))
    overlay = candidate.get("overlaySpec") if isinstance(candidate.get("overlaySpec"), dict) else {}
    if candidate_class == "mutation_phrase_overlay":
        current = overlays.get("mutationPhrasing") if isinstance(overlays.get("mutationPhrasing"), dict) else {}
        overlays["mutationPhrasing"] = {
            "imperativePatterns": coerce_string_list([*coerce_string_list(current.get("imperativePatterns")), *coerce_string_list(overlay.get("imperativePatterns"))], max_items=24),
            "subjectMarkers": coerce_string_list([*coerce_string_list(current.get("subjectMarkers")), *coerce_string_list(overlay.get("subjectMarkers"))], max_items=24),
        }
    elif candidate_class == "directive_binding_overlay":
        current = overlays.get("directiveBinding") if isinstance(overlays.get("directiveBinding"), dict) else {}
        overlays["directiveBinding"] = {
            "acceptPatterns": coerce_string_list([*coerce_string_list(current.get("acceptPatterns")), *coerce_string_list(overlay.get("acceptPatterns"))], max_items=24),
            "rejectPatterns": coerce_string_list([*coerce_string_list(current.get("rejectPatterns")), *coerce_string_list(overlay.get("rejectPatterns"))], max_items=24),
        }
    elif candidate_class == "execution_proof_overlay":
        current = overlays.get("executionProof") if isinstance(overlays.get("executionProof"), dict) else {}
        overlays["executionProof"] = {
            "completionMarkers": coerce_string_list([*coerce_string_list(current.get("completionMarkers")), *coerce_string_list(overlay.get("completionMarkers"))], max_items=24),
            "denialMarkers": coerce_string_list([*coerce_string_list(current.get("denialMarkers")), *coerce_string_list(overlay.get("denialMarkers"))], max_items=24),
            "requireChangedPathsForTargets": coerce_string_list([*coerce_string_list(current.get("requireChangedPathsForTargets")), *coerce_string_list(overlay.get("requireChangedPathsForTargets"))], max_items=8) or ["config", "code"],
        }
    elif candidate_class == "route_overlay":
        route_overlays = [item for item in (overlays.get("routeOverlays") if isinstance(overlays.get("routeOverlays"), list) else []) if isinstance(item, dict) and coerce_text(item.get("candidateId")) != candidate_id]
        route_overlays.insert(
            0,
            {
                "candidateId": candidate_id,
                "status": status,
                "matchPhrase": coerce_text(overlay.get("matchPhrase")),
                "primaryFamily": coerce_text(overlay.get("primaryFamily")),
                "requestedMode": coerce_text(overlay.get("requestedMode")),
                "changeTarget": coerce_text(overlay.get("changeTarget")),
                "modifierFamilies": coerce_string_list(overlay.get("modifierFamilies"), max_items=4),
                "suppressedTriggers": coerce_string_list(overlay.get("suppressedTriggers"), max_items=8),
                "confidence": float(overlay.get("confidence") or 0.9),
            },
        )
        overlays["routeOverlays"] = route_overlays[:32]
    elif candidate_class == "idle_prompt_overlay":
        current = overlays.get("idlePrompt") if isinstance(overlays.get("idlePrompt"), dict) else {}
        overlays["idlePrompt"] = {
            "dreamExtraLines": coerce_string_list([*coerce_string_list(current.get("dreamExtraLines")), *coerce_string_list(overlay.get("dreamExtraLines"))], max_items=12),
            "curiosityExtraLines": coerce_string_list([*coerce_string_list(current.get("curiosityExtraLines")), *coerce_string_list(overlay.get("curiosityExtraLines"))], max_items=12),
        }
    elif candidate_class == "reply_surface_overlay":
        overlays["replySurface"] = {"controllerMutationPrefixEnabled": True}
    overlays["lastUpdatedAt"] = now_iso()
    return write_active_overlays(workspace, overlays)


def apply_runtime_recipe_candidate(workspace: pathlib.Path, candidate: dict[str, Any]) -> dict[str, Any]:
    recipe = candidate.get("runtimeRecipe") if isinstance(candidate.get("runtimeRecipe"), dict) else {}
    file_patches = [item for item in (recipe.get("filePatches") if isinstance(recipe.get("filePatches"), list) else []) if isinstance(item, dict)]
    rollback_entries: list[dict[str, Any]] = []
    changed_paths: list[str] = []
    previous_hashes: dict[str, str] = {}
    previous_live_values: dict[str, Any] = {}
    for item in file_patches:
        target_path = pathlib.Path(coerce_text(item.get("path")))
        if str(target_path) not in ALLOWLISTED_RUNTIME_RECIPE_TARGETS:
            return {"status": "FAIL", "reason": f"target not allowlisted: {target_path}"}
        if not target_path.exists():
            return {"status": "FAIL", "reason": f"missing target path: {target_path}"}
        before = target_path.read_text(encoding="utf-8")
        expected_old = coerce_text(item.get("expectedOld"))
        replacement = coerce_text(item.get("replacement"))
        if expected_old and expected_old not in before:
            return {"status": "FAIL", "reason": f"expected text not found in {target_path}"}
        after = before.replace(expected_old, replacement, 1) if expected_old else before
        if before == after:
            continue
        previous_hashes[str(target_path)] = text_hash(before)
        previous_live_values[str(target_path)] = {
            "expectedOld": normalize_preview(expected_old, 220),
            "replacement": normalize_preview(replacement, 220),
        }
        rollback_entries.append({"path": str(target_path), "content": before, "previousHash": previous_hashes[str(target_path)]})
        target_path.write_text(after, encoding="utf-8")
        changed_paths.append(str(target_path))
    return {
        "status": "PASS",
        "changedPaths": changed_paths,
        "rollbackEntries": rollback_entries,
        "previousHashes": previous_hashes,
        "previousLiveValues": previous_live_values,
    }


def record_registry_entry(workspace: pathlib.Path, candidate: dict[str, Any]) -> dict[str, Any]:
    registry = load_registry_state(workspace)
    entries = [normalize_candidate_record(item) for item in (registry.get("entries") if isinstance(registry.get("entries"), list) else []) if isinstance(item, dict)]
    entries = [item for item in entries if coerce_text(item.get("candidateId")) != coerce_text(candidate.get("candidateId"))]
    entries.insert(0, normalize_candidate_record(candidate))
    return write_registry_state(workspace, {"entries": entries[:120], "summary": normalize_preview(f"11D registry tracks {len(entries[:120])} candidate entries.", 220)})


def repair_learning_state(workspace: pathlib.Path) -> dict[str, Any]:
    normalize_hidden_synthetic_consult_shadow_audits(workspace)
    normalize_hidden_synthetic_learning_opportunities(workspace)
    normalize_hidden_synthetic_candidate_files(workspace)
    candidates = [normalize_candidate_record(item) for item in load_candidates(workspace) if bool(item.get("managedBy11D"))]
    repaired: list[dict[str, Any]] = []
    for candidate in candidates:
        adjusted = normalize_candidate_record(candidate)
        if candidate != adjusted:
            write_candidate(workspace, adjusted)
        repaired.append(adjusted)
    repaired.sort(
        key=lambda item: (
            parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc),
            coerce_text(item.get("candidateId")),
        ),
        reverse=True,
    )
    latest_promotion = next((item for item in repaired if coerce_text(item.get("status")) == "promoted"), {})
    latest_rollback = next((item for item in repaired if coerce_text(item.get("status")) == "rolled_back"), {})
    latest_demotion = next((item for item in repaired if coerce_text(item.get("status")) == "demoted"), {})
    registry = write_registry_state(
        workspace,
        {
            "entries": repaired[:120],
            "latestPromotion": latest_promotion,
            "latestRollback": latest_rollback,
            "latestDemotion": latest_demotion,
            "summary": normalize_preview(f"11D registry tracks {len(repaired[:120])} managed candidate entries.", 220),
        },
    )
    active_candidate_ids = {coerce_text(item.get("candidateId")) for item in repaired if coerce_text(item.get("status")) == "canary_active"}
    canary = load_canary_state(workspace)
    runs = [
        {
            **dict(item),
            "status": "canary_active",
            "threshold": int(next((cand.get("canaryThreshold") for cand in repaired if coerce_text(cand.get("candidateId")) == coerce_text(item.get("candidateId"))), item.get("threshold") or 0)),
        }
        for item in (canary.get("runs") if isinstance(canary.get("runs"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("candidateId")) in active_candidate_ids
    ]
    canary_state = write_canary_state(
        workspace,
        {
            "runs": runs[:80],
            "summary": normalize_preview(f"{len(runs[:80])} 11D canary candidate(s) are active.", 220) if runs else "No 11D canaries are currently active.",
        },
    )
    retry_state = load_retry_state(workspace)
    retry_candidate_id = coerce_text(retry_state.get("candidateId"))
    retry_candidate = next((item for item in repaired if coerce_text(item.get("candidateId")) == retry_candidate_id), {})
    if not retry_candidate or coerce_text(retry_candidate.get("authorityClass")) != "scoped_apply_canary" or coerce_text(retry_candidate.get("status")) not in {"canary_active", "promoted"}:
        retry_state = write_retry_state(
            workspace,
            {
                "available": False,
                "status": "idle",
                "candidateId": "",
                "retryClass": "none",
                "summary": "No same-session retry candidate is currently active.",
                "appliedAt": "",
            },
        )
    promotion_review = load_promotion_review_queue(workspace)
    review_items = [
        item
        for item in (promotion_review.get("items") if isinstance(promotion_review.get("items"), list) else [])
        if isinstance(item, dict)
        and any(
            coerce_text(candidate.get("candidateId")) == coerce_text(item.get("candidateId"))
            and coerce_text(candidate.get("authorityClass")) == "supervisor_apply_required"
            and coerce_text(candidate.get("status")) in {"pending_review", "evaluated_pass", "canary_active"}
            for candidate in repaired
        )
    ]
    promotion_review_queue = write_promotion_review_queue(workspace, {"items": review_items[:120]})
    queue = load_experiment_queue(workspace)
    prior_items = [item for item in (queue.get("items") if isinstance(queue.get("items"), list) else []) if isinstance(item, dict)]
    experiment_items: list[dict[str, Any]] = []
    for candidate in repaired:
        prior = next((item for item in prior_items if coerce_text(item.get("candidateId")) == coerce_text(candidate.get("candidateId"))), {})
        experiment_items.append(
            {
                "experimentId": candidate_experiment_id(candidate),
                "candidateId": coerce_text(candidate.get("candidateId")),
                "status": coerce_text(candidate.get("status")) or coerce_text(prior.get("status")) or "queued",
                "authorityClass": coerce_text(candidate.get("authorityClass")),
                "candidateClass": coerce_text(candidate.get("candidateClass")),
                "summary": coerce_text(candidate.get("summary")) or coerce_text(prior.get("summary")),
                "createdAt": coerce_text(prior.get("createdAt")) or coerce_text(candidate.get("createdAt")) or now_iso(),
                "updatedAt": now_iso(),
                "reportPath": coerce_text(candidate.get("evalReportPath")) or coerce_text(prior.get("reportPath")),
            }
        )
    experiment_items.sort(
        key=lambda item: (
            parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc),
            coerce_text(item.get("candidateId")),
        ),
        reverse=True,
    )
    experiment_queue = write_experiment_queue(
        workspace,
        {
            "items": experiment_items[:120],
            "summary": normalize_preview(f"{len(experiment_items[:120])} 11D experiment(s) tracked.", 220),
        },
    )
    opportunity_state = write_opportunity_state(workspace, build_opportunity_rollup_state(workspace))
    return {
        "registry": registry,
        "canary": canary_state,
        "retry": retry_state,
        "promotionReviewQueue": promotion_review_queue,
        "experimentQueue": experiment_queue,
        "opportunityState": opportunity_state,
    }


def canary_apply_candidate(workspace: pathlib.Path, candidate_id: str, *, source_ref: str = "", session_key: str = "", supervisor_override: bool = False) -> dict[str, Any]:
    candidate = next((item for item in load_candidates(workspace) if coerce_text(item.get("candidateId")) == candidate_id), {})
    if not candidate:
        return {"status": "FAIL", "reason": f"unknown candidate {candidate_id}"}
    authority_class = coerce_text(candidate.get("authorityClass"))
    candidate_class = coerce_text(candidate.get("candidateClass"))
    experiment_id = candidate_experiment_id(candidate)
    if authority_class == "proposal_only":
        return {"status": "FAIL", "reason": f"candidate {candidate_id} is proposal_only and may not live-apply without corroboration or explicit promotion to a live authority class"}
    if not supervisor_override and (authority_class != "scoped_apply_canary" or candidate_class not in SAFE_OVERLAY_CANARY_CLASSES):
        return {"status": "FAIL", "reason": f"candidate {candidate_id} requires supervisor apply"}
    if supervisor_override and authority_class != "supervisor_apply_required":
        return {"status": "FAIL", "reason": f"candidate {candidate_id} does not require supervisor apply"}
    if not supervisor_override and authority_class == "scoped_apply_canary" and not (candidate_is_internal_only(candidate_class, coerce_text(candidate.get("targetSubsystem"))) or coerce_text(candidate.get("trustTier")) == "tier1_main_truth"):
        return {"status": "FAIL", "reason": f"candidate {candidate_id} lacks tier1 corroboration for live canary apply"}
    if coerce_text(candidate.get("status")) not in {"evaluated_pass", "canary_pending", "pending_review"}:
        return {"status": "FAIL", "reason": f"candidate {candidate_id} is not eligible for canary apply"}
    if coerce_text(candidate.get("status")) == "pending_review":
        eval_result = evaluate_candidate(workspace, candidate_id)
        if coerce_text(eval_result.get("status")) != "PASS" or coerce_text(((eval_result.get("report") or {}) if isinstance(eval_result.get("report"), dict) else {}).get("status")) != "PASS":
            return {"status": "FAIL", "reason": "candidate failed eval before canary apply"}
        candidate = eval_result.get("candidate") if isinstance(eval_result.get("candidate"), dict) else candidate
    manifest_path = build_rollback_manifest_path(workspace, candidate_id)
    backup_path = backup_record_path(workspace, candidate_id)
    manifest = {
        "candidateId": candidate_id,
        "experimentId": experiment_id,
        "authorityClass": authority_class,
        "candidateClass": candidate_class,
        "createdAt": now_iso(),
        "sourceRef": source_ref,
        "sessionKey": session_key,
        "restores": [],
        "exactRevertAction": "restore recorded file contents and verify post-rollback checks",
        "restartRequired": False,
        "restartTargets": [],
        "validationChecksAfterRollback": [],
        "postApplyVerificationPlan": {},
    }
    backup_record = {
        "candidateId": candidate_id,
        "experimentId": experiment_id,
        "authorityClass": authority_class,
        "candidateClass": candidate_class,
        "createdAt": now_iso(),
        "sourceRef": source_ref,
        "sessionKey": session_key,
        "targets": [],
        "previousHashes": {},
        "previousLiveValues": {},
    }
    changed_paths: list[str] = []
    if candidate_class == "consult_taxonomy_overlay":
        registry_path = workspace / CONSULT_TAXONOMY_REGISTRY_REL
        registry = read_json(registry_path, {})
        before_content = json.dumps(registry, ensure_ascii=True, indent=2) + "\n"
        manifest["restores"].append({"path": str(registry_path.resolve()), "content": before_content, "previousHash": text_hash(before_content)})
        backup_record["targets"].append(str(registry_path.resolve()))
        backup_record["previousHashes"][str(registry_path.resolve())] = text_hash(before_content)
        backup_record["previousLiveValues"][str(registry_path.resolve())] = {"familyCount": len(registry.get("families") if isinstance(registry.get("families"), list) else [])}
        family = candidate.get("overlaySpec") if isinstance(candidate.get("overlaySpec"), dict) else {}
        families = registry.get("families") if isinstance(registry.get("families"), list) else []
        families = [item for item in families if isinstance(item, dict) and coerce_text(item.get("familyKey")) != coerce_text(family.get("familyKey"))]
        family["status"] = "provisional"
        families.insert(0, family)
        registry["families"] = families
        write_json_file(workspace / CONSULT_TAXONOMY_REGISTRY_REL, registry)
        changed_paths.append(str(CONSULT_TAXONOMY_REGISTRY_REL))
    elif candidate_class == "runtime_recipe_patch":
        recipe_result = apply_runtime_recipe_candidate(workspace, candidate)
        if coerce_text(recipe_result.get("status")) != "PASS":
            return recipe_result
        manifest["restores"] = recipe_result.get("rollbackEntries") if isinstance(recipe_result.get("rollbackEntries"), list) else []
        changed_paths = coerce_string_list(recipe_result.get("changedPaths"), max_items=8)
        backup_record["targets"] = changed_paths
        backup_record["previousHashes"] = recipe_result.get("previousHashes") if isinstance(recipe_result.get("previousHashes"), dict) else {}
        backup_record["previousLiveValues"] = recipe_result.get("previousLiveValues") if isinstance(recipe_result.get("previousLiveValues"), dict) else {}
    else:
        overlays_path = workspace / LEARNING_ACTIVE_OVERLAYS_REL
        before_overlays = load_active_overlays(workspace)
        before_content = json.dumps(before_overlays, ensure_ascii=True, indent=2) + "\n"
        manifest["restores"].append({"path": str(overlays_path.resolve()), "content": before_content, "previousHash": text_hash(before_content)})
        backup_record["targets"].append(str(overlays_path.resolve()))
        backup_record["previousHashes"][str(overlays_path.resolve())] = text_hash(before_content)
        backup_record["previousLiveValues"][str(overlays_path.resolve())] = {"overlayKeys": sorted(list(before_overlays.keys()))[:16]}
        merge_overlay_candidate(workspace, candidate, status="canary_active")
        changed_paths.append(str(LEARNING_ACTIVE_OVERLAYS_REL))
    verification_plan = candidate_post_apply_verification_plan(candidate, changed_paths)
    manifest["restartRequired"] = bool(verification_plan.get("restartRequired"))
    manifest["restartTargets"] = coerce_string_list(verification_plan.get("restartTargets"), max_items=4)
    manifest["validationChecksAfterRollback"] = ["restored_files_match_backup_hashes", "candidate_no_longer_active"]
    manifest["postApplyVerificationPlan"] = verification_plan
    updated_candidate = write_candidate(
        workspace,
        {
            **candidate,
            "status": "canary_active",
            "updatedAt": now_iso(),
            "rollbackHandle": {"kind": "11d_candidate_rollback", "candidateId": candidate_id, "manifestPath": str(manifest_path.relative_to(workspace)).replace("\\", "/")},
            "backupRecordPath": str(backup_path.relative_to(workspace)).replace("\\", "/"),
            "postApplyVerificationPlan": verification_plan,
        },
    )
    write_json_file(manifest_path, manifest)
    write_json_file(backup_path, backup_record)
    registry = record_registry_entry(workspace, updated_candidate)
    canary_state = load_canary_state(workspace)
    runs = [item for item in (canary_state.get("runs") if isinstance(canary_state.get("runs"), list) else []) if isinstance(item, dict) and coerce_text(item.get("candidateId")) != candidate_id]
    runs.insert(0, {"candidateId": candidate_id, "status": "canary_active", "matchedCount": 0, "passCount": 0, "threshold": int(updated_candidate.get("canaryThreshold") or 0), "changedPaths": changed_paths, "appliedAt": now_iso(), "sourceRef": source_ref})
    write_canary_state(workspace, {"runs": runs[:80], "summary": normalize_preview(f"11D canary active for {candidate_id}.", 220)})
    append_candidate_event(workspace, {**updated_candidate, "eventType": "candidate_canary_applied"})
    post_check_result = run_post_apply_verification(workspace, verification_plan)
    update_experiment_status(
        workspace,
        updated_candidate,
        status="canary_active",
        summary=f"11D applied {'supervisor' if supervisor_override else 'safe'} canary for {candidate_id}.",
        authority_class=coerce_text(updated_candidate.get("authorityClass")),
        extra={"backupRecordPath": str(backup_path.relative_to(workspace)).replace("\\", "/"), "rollbackManifestPath": str(manifest_path.relative_to(workspace)).replace("\\", "/")},
    )
    append_apply_attempt(
        workspace,
        {
            "candidateId": candidate_id,
            "experimentId": experiment_id,
            "status": "PASS" if coerce_text(post_check_result.get("status")) == "PASS" else "FAIL",
            "changedPaths": changed_paths,
            "summary": f"11D canary applied for {candidate_id}.",
            "backupRecordPath": str(backup_path.relative_to(workspace)).replace("\\", "/"),
            "rollbackManifestPath": str(manifest_path.relative_to(workspace)).replace("\\", "/"),
            "postCheckStatus": coerce_text(post_check_result.get("status")),
        }
    )
    if coerce_text(post_check_result.get("status")) != "PASS":
        rollback_result = rollback_candidate(workspace, candidate_id, source_ref=f"postcheck_failed:{source_ref or candidate_id}")
        return {
            "status": "FAIL",
            "reason": f"post-apply verification failed for {candidate_id}; candidate was rolled back",
            "candidate": rollback_result.get("candidate") if isinstance(rollback_result.get("candidate"), dict) else {},
            "changedPaths": changed_paths,
            "postCheckResult": post_check_result,
            "backupRecordPath": str(backup_path.relative_to(workspace)).replace("\\", "/"),
            "rollbackManifestPath": str(manifest_path.relative_to(workspace)).replace("\\", "/"),
        }
    return {
        "status": "PASS",
        "candidate": updated_candidate,
        "changedPaths": changed_paths,
        "registry": registry,
        "backupRecordPath": str(backup_path.relative_to(workspace)).replace("\\", "/"),
        "rollbackManifestPath": str(manifest_path.relative_to(workspace)).replace("\\", "/"),
        "postCheckResult": post_check_result,
    }


def canary_finalize_candidate(workspace: pathlib.Path, candidate_id: str) -> dict[str, Any]:
    candidate = next((item for item in load_candidates(workspace) if coerce_text(item.get("candidateId")) == candidate_id), {})
    if not candidate:
        return {"status": "FAIL", "reason": f"unknown candidate {candidate_id}"}
    if coerce_text(candidate.get("status")) != "canary_active":
        return {"status": "FAIL", "reason": f"candidate {candidate_id} is not canary_active"}
    canary_state = load_canary_state(workspace)
    run = next((item for item in (canary_state.get("runs") if isinstance(canary_state.get("runs"), list) else []) if isinstance(item, dict) and coerce_text(item.get("candidateId")) == candidate_id), {})
    matched = max(int(run.get("matchedCount") or 0), int(candidate.get("canaryMatchedCount") or 0))
    passed = max(int(run.get("passCount") or 0), int(candidate.get("canaryPassCount") or 0))
    threshold = max(int(run.get("threshold") or 0), int(candidate.get("canaryThreshold") or 0))
    if threshold > 0 and (matched < threshold or passed < threshold):
        return {"status": "FAIL", "reason": f"candidate {candidate_id} has not met canary threshold ({passed}/{threshold})"}
    updated_candidate = write_candidate(workspace, {**candidate, "status": "promoted", "promotedAt": now_iso(), "updatedAt": now_iso()})
    closure_note = (
        f" Canonical claim closure remains capped at {coerce_text(updated_candidate.get('claimClosureCap'))} until matching live branch proof exists."
        if coerce_text(updated_candidate.get("claimClosureCap"))
        else ""
    )
    registry = load_registry_state(workspace)
    entries = [normalize_candidate_record(item) for item in (registry.get("entries") if isinstance(registry.get("entries"), list) else []) if isinstance(item, dict)]
    entries = [item for item in entries if coerce_text(item.get("candidateId")) != candidate_id]
    entries.insert(0, updated_candidate)
    write_registry_state(
        workspace,
        {
            "entries": entries[:120],
            "latestPromotion": updated_candidate,
            "summary": normalize_preview(f"Promoted 11D candidate {candidate_id}.{closure_note}", 220),
        },
    )
    runs = [
        {**item, "status": "promoted", "finalizedAt": now_iso()}
        if isinstance(item, dict) and coerce_text(item.get("candidateId")) == candidate_id
        else item
        for item in (canary_state.get("runs") if isinstance(canary_state.get("runs"), list) else [])
        if isinstance(item, dict)
    ]
    write_canary_state(
        workspace,
        {
            "runs": runs[:80],
            "summary": normalize_preview(f"11D promoted {candidate_id} after canary.{closure_note}", 220),
        },
    )
    review_queue = load_promotion_review_queue(workspace)
    review_items = [
        item
        for item in (review_queue.get("items") if isinstance(review_queue.get("items"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("candidateId")) != candidate_id
    ]
    write_promotion_review_queue(workspace, {"items": review_items[:120]})
    update_experiment_status(
        workspace,
        updated_candidate,
        status="promoted",
        summary=f"Canary threshold met for {candidate_id}.{closure_note}",
        authority_class=coerce_text(updated_candidate.get("authorityClass")),
    )
    append_candidate_event(workspace, {**updated_candidate, "eventType": "candidate_promoted"})
    append_promotion_decision(
        workspace,
        {
            "candidateId": candidate_id,
            "decision": "promoted",
            "authorityClass": coerce_text(updated_candidate.get("authorityClass")),
            "summary": f"Promoted 11D candidate {candidate_id}.{closure_note}",
        },
    )
    return {"status": "PASS", "candidate": updated_candidate}


def rollback_candidate(workspace: pathlib.Path, candidate_id: str, *, source_ref: str = "") -> dict[str, Any]:
    candidate = next((item for item in load_candidates(workspace) if coerce_text(item.get("candidateId")) == candidate_id), {})
    if not candidate:
        return {"status": "FAIL", "reason": f"unknown candidate {candidate_id}"}
    normalized_candidate = normalize_candidate_record(candidate)
    live_applied = candidate_was_live_applied(workspace, normalized_candidate)
    manifest = read_json(build_rollback_manifest_path(workspace, candidate_id), {})
    restores = [item for item in (manifest.get("restores") if isinstance(manifest.get("restores"), list) else []) if isinstance(item, dict)]
    for item in restores:
        target = pathlib.Path(coerce_text(item.get("path")))
        if not target:
            continue
        target.write_text(coerce_text(item.get("content")), encoding="utf-8")
    overlays = load_active_overlays(workspace)
    overlays["routeOverlays"] = [item for item in (overlays.get("routeOverlays") if isinstance(overlays.get("routeOverlays"), list) else []) if isinstance(item, dict) and coerce_text(item.get("candidateId")) != candidate_id]
    write_active_overlays(workspace, overlays)
    terminal_status = "rolled_back" if live_applied else "rejected"
    updated_candidate = write_candidate(workspace, {**candidate, "status": terminal_status, "updatedAt": now_iso()})
    registry = load_registry_state(workspace)
    entries = [normalize_candidate_record(item) for item in (registry.get("entries") if isinstance(registry.get("entries"), list) else []) if isinstance(item, dict)]
    entries = [item for item in entries if coerce_text(item.get("candidateId")) != candidate_id]
    entries.insert(0, updated_candidate)
    registry_payload: dict[str, Any] = {
        "entries": entries[:120],
        "summary": normalize_preview(
            f"{'Rolled back' if terminal_status == 'rolled_back' else 'Rejected unapplied'} 11D candidate {candidate_id}.",
            220,
        ),
    }
    if terminal_status == "rolled_back":
        registry_payload["latestRollback"] = updated_candidate
    elif coerce_text(((registry.get("latestRollback") or {}) if isinstance(registry.get("latestRollback"), dict) else {}).get("candidateId")) == candidate_id:
        registry_payload["latestRollback"] = {}
    write_registry_state(workspace, registry_payload)
    canary_state = load_canary_state(workspace)
    runs = [
        {**item, "status": "rolled_back", "rolledBackAt": now_iso()}
        if isinstance(item, dict) and coerce_text(item.get("candidateId")) == candidate_id
        else item
        for item in (canary_state.get("runs") if isinstance(canary_state.get("runs"), list) else [])
        if isinstance(item, dict)
    ]
    write_canary_state(
        workspace,
        {
            "runs": runs[:80],
            "summary": normalize_preview(
                f"11D {'rolled back' if terminal_status == 'rolled_back' else 'rejected'} {candidate_id}.",
                220,
            ),
        },
    )
    review_queue = load_promotion_review_queue(workspace)
    review_items = [
        item
        for item in (review_queue.get("items") if isinstance(review_queue.get("items"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("candidateId")) != candidate_id
    ]
    write_promotion_review_queue(workspace, {"items": review_items[:120]})
    update_experiment_status(
        workspace,
        updated_candidate,
        status=terminal_status,
        summary=f"{'Rolled back' if terminal_status == 'rolled_back' else 'Rejected unapplied'} 11D candidate {candidate_id}.",
        authority_class=coerce_text(updated_candidate.get("authorityClass")),
    )
    append_candidate_event(
        workspace,
        {
            **updated_candidate,
            "eventType": "candidate_rolled_back" if terminal_status == "rolled_back" else "candidate_rejected",
            "sourceRef": source_ref,
        },
    )
    append_promotion_decision(
        workspace,
        {
            "candidateId": candidate_id,
            "decision": "rolled_back" if terminal_status == "rolled_back" else "rejected",
            "authorityClass": coerce_text(updated_candidate.get("authorityClass")),
            "summary": f"{'Rolled back' if terminal_status == 'rolled_back' else 'Rejected unapplied'} 11D candidate {candidate_id}.",
        },
    )
    return {"status": "PASS", "candidate": updated_candidate}


def review_state(workspace: pathlib.Path) -> dict[str, Any]:
    repair_learning_state(workspace)
    opportunities = load_opportunity_state(workspace)
    compaction = load_opportunity_compaction_state(workspace)
    candidate_compaction = load_candidate_compaction_state(workspace)
    ledger_census = load_ledger_census_state(workspace)
    registry = load_registry_state(workspace)
    canary = load_canary_state(workspace)
    reconcile = load_reconcile_state(workspace)
    retry = load_retry_state(workspace)
    experiment_queue = load_experiment_queue(workspace)
    replay_slices = load_replay_slices(workspace)
    promotion_review = load_promotion_review_queue(workspace)
    plan = load_stabilization_plan(workspace)
    active_candidates = active_candidates_from_registry(workspace)
    effective_count = int(ledger_census.get("latestOpenGroupCount") or opportunities.get("openCount") or 0)
    return {
        "status": "PASS",
        "reason": coerce_text(ledger_census.get("summary")) or coerce_text(opportunities.get("summary")) or coerce_text(registry.get("summary")) or "11D reviewed",
        "learningSummary": coerce_text(ledger_census.get("summary")) or coerce_text(opportunities.get("summary")) or coerce_text(registry.get("summary")) or coerce_text(reconcile.get("summary")),
        "learningOpportunityState": opportunities,
        "learningOpportunityCount": effective_count,
        "opportunityCompactionState": compaction,
        "candidateCompactionState": candidate_compaction,
        "ledgerCensusState": ledger_census,
        "ledgerCensusSummary": coerce_text(ledger_census.get("summary")),
        "ledgerCensusOpenGroups": ledger_census.get("latestOpenCanonicalGroups") if isinstance(ledger_census.get("latestOpenCanonicalGroups"), list) else [],
        "ledgerCensusOpenGroupsSummary": coerce_text(ledger_census.get("latestOpenCanonicalGroupsSummary")),
        "activeLearningCandidate": active_candidates[0] if active_candidates else {},
        "sameSessionRetryState": retry,
        "latestPromotion": registry.get("latestPromotion") if isinstance(registry.get("latestPromotion"), dict) else {},
        "latestRollback": registry.get("latestRollback") if isinstance(registry.get("latestRollback"), dict) else {},
        "latestDemotion": registry.get("latestDemotion") if isinstance(registry.get("latestDemotion"), dict) else {},
        "learningRegistryState": registry,
        "legacyRegistryEntryCount": int(registry.get("legacyEntryCount") or 0),
        "learningCanaryState": canary,
        "learningReconcileState": reconcile,
        "experimentQueue": experiment_queue,
        "replaySlices": replay_slices,
        "promotionReviewQueue": promotion_review,
        "stabilizationFocusPlan": plan,
        "activeStabilizationPhase": coerce_text((build_runtime_state(workspace) or {}).get("activeStabilizationPhase")),
        "evidencePaths": [
            str(LEARNING_OPPORTUNITIES_REL),
            str(LEARNING_OPPORTUNITY_STATE_REL),
            str(LEARNING_OPPORTUNITY_COMPACTION_STATE_REL),
            str(LEARNING_OPPORTUNITY_COMPACTION_EVENTS_REL),
            str(LEARNING_CANDIDATE_COMPACTION_STATE_REL),
            str(LEARNING_CANDIDATE_COMPACTION_EVENTS_REL),
            str(LEARNING_LEDGER_CENSUS_STATE_REL),
            str(LEARNING_LEDGER_CENSUS_EVENTS_REL),
            str(LEARNING_CANDIDATE_EVENTS_REL),
            str(LEARNING_REGISTRY_REL),
            str(LEARNING_CANARY_STATE_REL),
            str(LEARNING_RECONCILE_STATE_REL),
            str(LEARNING_ACTIVE_OVERLAYS_REL),
            str(EXPERIMENT_QUEUE_REL),
            str(EXPERIMENT_EVENTS_REL),
            str(DECISION_LEDGER_REL),
            str(REPLAY_SLICES_REL),
            str(APPLY_ATTEMPTS_REL),
            str(PROMOTION_REVIEW_QUEUE_REL),
            str(PROMOTION_DECISIONS_REL),
        ],
    }


def reconcile(workspace: pathlib.Path, *, source_ref: str = "", session_key: str = "") -> dict[str, Any]:
    repair_learning_state(workspace)
    started_at = now_iso()
    opened = []
    opened.extend(mine_route_audit_opportunities(workspace))
    opened.extend(mine_consult_shadow_opportunities(workspace))
    opened.extend(mine_directive_shadow_opportunities(workspace))
    opened.extend(mine_mutation_state_opportunities(workspace))
    opened.extend(mine_idle_opportunities(workspace))
    opened.extend(mine_backvoice_transport_opportunities(workspace))
    opportunity_state = write_opportunity_state(workspace, build_opportunity_rollup_state(workspace))
    candidates = synthesize_candidates(workspace)
    evaluated: list[dict[str, Any]] = []
    supervisor_review_items: list[dict[str, Any]] = []
    applied_candidate: dict[str, Any] = {}
    applied_result: dict[str, Any] = {}
    auto_promoted: list[dict[str, Any]] = []
    auto_applied: list[dict[str, Any]] = []
    for candidate in candidates:
        eval_result = evaluate_candidate(workspace, coerce_text(candidate.get("candidateId")))
        report = eval_result.get("report") if isinstance(eval_result.get("report"), dict) else {}
        if coerce_text(report.get("status")) != "PASS":
            evaluated.append(
                {
                    "candidateId": coerce_text(candidate.get("candidateId")),
                    "status": "FAIL",
                    "reportPath": coerce_text(eval_result.get("reportPath")),
                }
            )
            continue
        evaluated.append(
            {
                "candidateId": coerce_text(candidate.get("candidateId")),
                "status": "PASS",
                "reportPath": coerce_text(eval_result.get("reportPath")),
                "authorityClass": coerce_text((eval_result.get("candidate") or {}).get("authorityClass")) if isinstance(eval_result.get("candidate"), dict) else "",
            }
        )
        if isinstance(eval_result.get("promotionReviewItem"), dict) and coerce_text(((eval_result.get("promotionReviewItem") or {}) if isinstance(eval_result.get("promotionReviewItem"), dict) else {}).get("candidateId")):
            supervisor_review_items.append(eval_result.get("promotionReviewItem"))
        if bool(candidate.get("sameSessionRetryAllowed")) and coerce_text(candidate.get("sameSessionRetryClass")) == "ephemeral_overlay_retry":
            apply_result = canary_apply_candidate(workspace, coerce_text(candidate.get("candidateId")), source_ref=source_ref, session_key=session_key)
            if coerce_text(apply_result.get("status")) == "PASS":
                applied_candidate = apply_result.get("candidate") if isinstance(apply_result.get("candidate"), dict) else {}
                applied_result = apply_result
                write_retry_state(
                    workspace,
                    {
                        "available": True,
                        "status": "applied",
                        "sessionKey": session_key,
                        "sourceTurnId": source_ref,
                        "candidateId": coerce_text(applied_candidate.get("candidateId")),
                        "retryClass": coerce_text(candidate.get("sameSessionRetryClass")) or "ephemeral_overlay_retry",
                        "summary": normalize_preview(f"11D applied same-session retry candidate {coerce_text(applied_candidate.get('candidateId'))}.", 220),
                        "appliedAt": now_iso(),
                        "backupRecordPath": coerce_text(apply_result.get("backupRecordPath")),
                        "rollbackManifestPath": coerce_text(apply_result.get("rollbackManifestPath")),
                    },
                )
                break
    pipeline_progress = advance_candidate_pipeline(
        workspace,
        source_ref=source_ref,
        session_key=session_key,
    )
    evaluated.extend([
        {
            "candidateId": coerce_text(((item.get("candidate") or {}) if isinstance(item.get("candidate"), dict) else {}).get("candidateId")),
            "status": coerce_text(((item.get("report") or {}) if isinstance(item.get("report"), dict) else {}).get("status")) or coerce_text(item.get("status")) or "PASS",
            "reportPath": coerce_text(item.get("reportPath")),
            "authorityClass": coerce_text(((item.get("candidate") or {}) if isinstance(item.get("candidate"), dict) else {}).get("authorityClass")),
        }
        for item in (pipeline_progress.get("evaluated") if isinstance(pipeline_progress.get("evaluated"), list) else [])
        if isinstance(item, dict) and coerce_text(((item.get("candidate") or {}) if isinstance(item.get("candidate"), dict) else {}).get("candidateId"))
    ])
    supervisor_review_items.extend([
        item
        for item in (pipeline_progress.get("supervisorReviewItems") if isinstance(pipeline_progress.get("supervisorReviewItems"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("candidateId"))
    ])
    auto_applied = [
        item for item in (pipeline_progress.get("applied") if isinstance(pipeline_progress.get("applied"), list) else [])
        if isinstance(item, dict)
    ]
    auto_promoted = [
        item for item in (pipeline_progress.get("promoted") if isinstance(pipeline_progress.get("promoted"), list) else [])
        if isinstance(item, dict)
    ]
    if not applied_candidate:
        write_retry_state(
            workspace,
            {
                "available": False,
                "status": "idle",
                "sessionKey": session_key,
                "sourceTurnId": source_ref,
                "candidateId": "",
                "retryClass": "none",
                "summary": "No same-session retry candidate was applied on the latest 11D reconcile pass.",
                "appliedAt": "",
            },
        )
    opportunity_state = write_opportunity_state(workspace, build_opportunity_rollup_state(workspace))
    registry = load_registry_state(workspace)
    latest_demotion = registry.get("latestDemotion") if isinstance(registry.get("latestDemotion"), dict) else {}
    demoted_candidate = latest_demotion if parse_iso(latest_demotion.get("updatedAt")) and parse_iso(latest_demotion.get("updatedAt")) >= parse_iso(started_at) else {}
    reconcile_state = write_reconcile_state(
        workspace,
        {
            "available": True,
            "lastRunAt": now_iso(),
            "lastRunStatus": "PASS",
            "lastRunSummary": normalize_preview(
                f"11D reconcile opened {len(opened)} opportunities, synthesized {len(candidates)} candidates, evaluated {len(evaluated)} candidates, auto-applied {len(auto_applied)} canaries, and promoted {len(auto_promoted)} candidates.",
                220,
            ),
            "lastCandidateIds": [coerce_text(item.get("candidateId")) for item in candidates[:16]],
            "summary": normalize_preview(
                f"11D reconcile opened {len(opened)} opportunities, synthesized {len(candidates)} candidates, evaluated {len(evaluated)} candidates, auto-applied {len(auto_applied)} canaries, and promoted {len(auto_promoted)} candidates.",
                220,
            ),
        },
    )
    append_reconcile_event(
        workspace,
        {
            "eventType": "11d_reconcile_ran",
            "status": "PASS",
            "summary": coerce_text(reconcile_state.get("summary")),
            "candidateIds": [coerce_text(item.get("candidateId")) for item in candidates[:16]],
            "sourceRef": source_ref,
        },
    )
    return {
        "status": "PASS",
        "reason": coerce_text(reconcile_state.get("summary")),
        "openedOpportunities": opened,
        "opportunityState": opportunity_state,
        "candidates": candidates,
        "evaluatedCandidates": evaluated,
        "evaluatedCandidateIds": [coerce_text(item.get("candidateId")) for item in evaluated],
        "appliedSameSessionCandidate": applied_candidate,
        "appliedSameSessionResult": applied_result,
        "autoAppliedCandidates": auto_applied,
        "autoPromotedCandidates": auto_promoted,
        "supervisorReviewItems": supervisor_review_items,
        "demotedCandidate": demoted_candidate if isinstance(demoted_candidate, dict) else {},
        "learningReconcileState": reconcile_state,
    }
