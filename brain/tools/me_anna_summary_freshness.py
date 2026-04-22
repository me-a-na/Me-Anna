#!/usr/bin/env python3
"""Controller-owned summary freshness helpers."""

from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any


STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "summary-freshness-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "summary-freshness-events.jsonl"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def coerce_string_list(value: Any, *, max_items: int = 16) -> list[str]:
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


def dedupe_strings(values: list[str], *, max_items: int = 16) -> list[str]:
    out: list[str] = []
    for item in values:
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


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def default_summary_freshness_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_summary_freshness_state_v1",
        "available": False,
        "lastCleanupAt": "",
        "suppressedDuplicateOpportunityCount": 0,
        "suppressedHistoricalOpportunityCount": 0,
        "liveOpportunityAggregateCount": 0,
        "staleContributorKeys": [],
        "liveContributorKeys": [],
        "replacedSummaryFields": [],
        "learningResidueSummary": "",
        "summary": "",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_summary_freshness_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_summary_freshness_state()
    out = {**base, **payload}
    out["kind"] = base["kind"]
    out["available"] = bool(out.get("available"))
    out["lastCleanupAt"] = coerce_text(out.get("lastCleanupAt"))
    out["suppressedDuplicateOpportunityCount"] = max(0, coerce_int(out.get("suppressedDuplicateOpportunityCount")))
    out["suppressedHistoricalOpportunityCount"] = max(0, coerce_int(out.get("suppressedHistoricalOpportunityCount")))
    out["liveOpportunityAggregateCount"] = max(0, coerce_int(out.get("liveOpportunityAggregateCount")))
    out["staleContributorKeys"] = dedupe_strings(coerce_string_list(out.get("staleContributorKeys"), max_items=16), max_items=16)
    out["liveContributorKeys"] = dedupe_strings(coerce_string_list(out.get("liveContributorKeys"), max_items=16), max_items=16)
    out["replacedSummaryFields"] = dedupe_strings(coerce_string_list(out.get("replacedSummaryFields"), max_items=16), max_items=16)
    out["learningResidueSummary"] = normalize_preview(out.get("learningResidueSummary"), 220)
    out["summary"] = normalize_preview(out.get("summary"), 220)
    out["statePath"] = str(STATE_REL)
    out["eventsPath"] = str(EVENTS_REL)
    out["lastUpdatedAt"] = coerce_text(out.get("lastUpdatedAt"))
    return out


def load_summary_freshness_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_summary_freshness_state(read_json(workspace / STATE_REL, {}))


def write_summary_freshness_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_summary_freshness_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_summary_freshness_state(current)
    write_json_file(workspace / STATE_REL, normalized)
    return normalized


def append_summary_freshness_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "summary_freshness_updated",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "replacedSummaryFields": dedupe_strings(coerce_string_list((payload or {}).get("replacedSummaryFields"), max_items=16), max_items=16),
        "staleContributorKeys": dedupe_strings(coerce_string_list((payload or {}).get("staleContributorKeys"), max_items=16), max_items=16),
        "liveContributorKeys": dedupe_strings(coerce_string_list((payload or {}).get("liveContributorKeys"), max_items=16), max_items=16),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def build_summary_freshness_state(
    runtime: dict[str, Any],
    *,
    replaced_fields: list[str] | None = None,
) -> dict[str, Any]:
    learning_review_queue = runtime.get("learningReviewQueue") if isinstance(runtime.get("learningReviewQueue"), dict) else {}
    replay_state = runtime.get("learningReplayCorpusState") if isinstance(runtime.get("learningReplayCorpusState"), dict) else {}
    proposal_state = runtime.get("learningProposalState") if isinstance(runtime.get("learningProposalState"), dict) else {}
    review_count = len(learning_review_queue.get("items") if isinstance(learning_review_queue.get("items"), list) else [])
    replay_count = max(0, coerce_int(replay_state.get("caseCount")))
    proposal_count = max(0, coerce_int(proposal_state.get("count")))
    stale_keys: list[str] = []
    if review_count > 0:
        stale_keys.append("learning_review_queue")
    live_keys: list[str] = []
    if proposal_count > 0:
        live_keys.append("learning_proposals")
    if replay_count > 0:
        live_keys.append("learning_replay_corpus")
    if coerce_text(runtime.get("ordinaryTurnConsultTruthSummary")):
        live_keys.append("ordinary_turn_consult_truth")
    if coerce_text(((runtime.get("selfTopologySummary") or {}) if isinstance(runtime.get("selfTopologySummary"), dict) else {}).get("implementationSummary")):
        live_keys.append("self_topology_summary")
    residue_summary = normalize_preview(
        f"{review_count} review item(s) pending; {proposal_count} proposal(s) tracked; {replay_count} replay case(s) available.",
        220,
    )
    summary = normalize_preview(
        f"Summary freshness uses {proposal_count} live learning proposal(s) and {replay_count} replay case(s); {review_count} review item(s) remain pending.",
        220,
    )
    return normalize_summary_freshness_state(
        {
            "available": True,
            "lastCleanupAt": now_iso(),
            "suppressedDuplicateOpportunityCount": 0,
            "suppressedHistoricalOpportunityCount": 0,
            "liveOpportunityAggregateCount": proposal_count,
            "staleContributorKeys": stale_keys,
            "liveContributorKeys": live_keys,
            "replacedSummaryFields": dedupe_strings(list(replaced_fields or []), max_items=16),
            "learningResidueSummary": residue_summary,
            "summary": summary,
        }
    )


def sync_learning_rollup_counts(
    workspace: pathlib.Path,
    learning_state: dict[str, Any] | None,
) -> dict[str, Any]:
    current = load_summary_freshness_state(workspace)
    learning = learning_state if isinstance(learning_state, dict) else {}
    review_count = len(learning.get("items") if isinstance(learning.get("items"), list) else [])
    residue_summary = normalize_preview(
        f"{review_count} review item(s) pending.",
        220,
    )
    stale_keys = []
    if review_count > 0:
        stale_keys.append("learning_review_queue")
    live_keys = []
    if review_count > 0:
        live_keys.append("learning_review_queue")
    summary = normalize_preview(
        f"Summary freshness tracks {review_count} pending learning review item(s).",
        220,
    )
    patched = {
        **current,
        "available": True,
        "lastCleanupAt": now_iso(),
        "suppressedDuplicateOpportunityCount": 0,
        "suppressedHistoricalOpportunityCount": 0,
        "liveOpportunityAggregateCount": review_count,
        "staleContributorKeys": dedupe_strings([*coerce_string_list(current.get('staleContributorKeys'), max_items=16), *stale_keys], max_items=16),
        "liveContributorKeys": dedupe_strings([*coerce_string_list(current.get('liveContributorKeys'), max_items=16), *live_keys], max_items=16),
        "learningResidueSummary": residue_summary,
        "summary": summary,
    }
    return write_summary_freshness_state(workspace, patched)
