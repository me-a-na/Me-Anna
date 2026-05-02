#!/usr/bin/env python3
"""Main/CTL interpretation frames and creative basis traces.

This module does not own semantic meaning. It normalizes controller/model
frame candidates, records the selected basis, and gives validators stable refs
for interpretive choices that are not factual evidence claims.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json
import re
import uuid


TRACE_LOG_REL = Path("brain") / "_state" / "lifecycle" / "creative-basis-traces.jsonl"

FRAME_KINDS = {
    "cultural_reference",
    "operator_literal",
    "self_poetic",
    "quote_persona",
}

TRACE_MODES = {
    "fresh_current_interpretation",
    "prior_answer_audit",
    "reconstructive_prior_basis",
}

SPECIAL_SUPPORT_PREFIXES = (
    "interpretation_frame:",
    "interpretation_frame_set:",
    "creative_basis_trace:",
)


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = coerce_text(value).lower()
    return text in {"1", "true", "yes", "y", "selected"}


def compact_text(value: Any, max_chars: int = 900) -> str:
    text = coerce_text(value)
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 3)].rstrip() + "..."


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def is_special_support_ref(value: Any) -> bool:
    text = normalize_special_support_ref(value)
    return any(text.startswith(prefix) for prefix in SPECIAL_SUPPORT_PREFIXES)


def normalize_special_support_ref(value: Any) -> str:
    text = coerce_text(value)
    for prefix in SPECIAL_SUPPORT_PREFIXES:
        label = prefix[:-1]
        if text.startswith(prefix):
            return f"{prefix}{coerce_text(text[len(prefix):])}"
        spaced_prefix = f"{label}: "
        if text.startswith(spaced_prefix):
            return f"{prefix}{coerce_text(text[len(spaced_prefix):])}"
    return text


def raw_ref_text(value: Any) -> str:
    if isinstance(value, dict):
        return coerce_text(value.get("factId") or value.get("id") or value.get("ref") or value.get("frameId") or value.get("traceId"))
    return coerce_text(value)


def quoted_spans(prompt: str) -> list[str]:
    # Quoted-span extraction is protocol binding, not semantic ownership.
    return [item.strip() for item in re.findall(r'"([^"]*)"', coerce_text(prompt))]


def operator_profile_fields(operator_context: dict[str, Any] | None) -> dict[str, str]:
    item = operator_context if isinstance(operator_context, dict) else {}
    profile = item.get("operatorProfile") if isinstance(item.get("operatorProfile"), dict) else {}
    relationship = item.get("operatorRelationship") if isinstance(item.get("operatorRelationship"), dict) else {}
    merged = {**relationship, **profile, **item}
    return {
        "nationality": coerce_text(merged.get("nationality") or merged.get("operatorNationality")),
        "city": coerce_text(merged.get("city") or merged.get("currentCity") or merged.get("homeCity")),
        "location": coerce_text(merged.get("location") or merged.get("currentLocation")),
    }


def normalize_association(raw: Any, idx: int) -> dict[str, str]:
    item = raw if isinstance(raw, dict) else {}
    if not item and coerce_text(raw):
        return {"associationId": f"assoc_{idx}", "from": coerce_text(raw), "to": "", "basis": ""}
    return {
        "associationId": coerce_text(item.get("associationId")) or f"assoc_{idx}",
        "from": compact_text(item.get("from") or item.get("source") or item.get("cue"), 180),
        "to": compact_text(item.get("to") or item.get("target") or item.get("completion"), 180),
        "basis": compact_text(item.get("basis") or item.get("why") or item.get("rationale"), 360),
    }


def association_has_meaningful_basis(assoc: dict[str, Any]) -> bool:
    item = assoc if isinstance(assoc, dict) else {}
    from_text = coerce_text(item.get("from"))
    to_text = coerce_text(item.get("to"))
    basis = coerce_text(item.get("basis"))
    if basis:
        return True
    if from_text and to_text:
        return True
    if from_text.startswith(("mem-", "vf-")) and not to_text:
        return False
    return bool(from_text or to_text)


def turn_bound_trace_id_is_stale(trace_id: str, turn_id: str) -> bool:
    trace_text = coerce_text(trace_id)
    current_turn = coerce_text(turn_id)
    if not trace_text.startswith("cbt_") or not current_turn:
        return False
    suffix = trace_text[len("cbt_") :]
    if suffix == current_turn:
        return False
    # Only rewrite ids that look like older turn-bound UUID trace ids.
    return bool(re.fullmatch(r"[0-9a-fA-F-]{32,36}", suffix))


def normalize_frame_candidate(raw: Any, idx: int) -> dict[str, Any]:
    item = raw if isinstance(raw, dict) else {}
    raw_text = coerce_text(raw) if not isinstance(raw, dict) else ""
    kind = coerce_text(item.get("frameKind") or item.get("kind") or item.get("type") or raw_text)
    if kind not in FRAME_KINDS:
        kind = "self_poetic"
    frame_id = coerce_text(item.get("frameId")) or (f"frame_{kind}" if raw_text in FRAME_KINDS else f"frame_{kind}_{idx}")
    evidence_status = coerce_text(item.get("evidenceStatus") or item.get("status"))
    if evidence_status not in {"supported", "incomplete", "unverified", "interpretive", "reconstructive"}:
        evidence_status = {
            "cultural_reference": "unverified",
            "operator_literal": "incomplete",
            "self_poetic": "interpretive",
            "quote_persona": "interpretive",
        }.get(kind, "interpretive")
    raw_evidence_refs = item.get("evidenceRefs") if isinstance(item.get("evidenceRefs"), list) else []
    evidence_refs = [raw_ref_text(ref) for ref in raw_evidence_refs if raw_ref_text(ref)]
    associations = [
        normalize_association(assoc, assoc_idx)
        for assoc_idx, assoc in enumerate(item.get("associations") if isinstance(item.get("associations"), list) else [], 1)
    ]
    rationale = item.get("rationale") or item.get("whyThisFrame") or item.get("why") or item.get("summary")
    score_value = item.get("score")
    if score_value is None:
        score_value = item.get("fit")
    if score_value is None:
        score_value = item.get("confidence")
    return {
        "frameId": frame_id,
        "frameKind": kind,
        "title": compact_text(item.get("title") or (raw_text if raw_text and raw_text not in FRAME_KINDS else kind.replace("_", " ").title()), 120),
        "candidateCompletion": compact_text(item.get("candidateCompletion") or item.get("completion"), 260),
        "candidateAnswer": compact_text(item.get("candidateAnswer") or item.get("answer"), 700),
        "rationale": compact_text(rationale, 700),
        "evidenceStatus": evidence_status,
        "evidenceRefs": list(dict.fromkeys(evidence_refs)),
        "associations": associations,
        "score": max(0.0, min(1.0, coerce_float(score_value, 0.0))),
        "selected": coerce_bool(item.get("selected")),
        "ambiguityNotes": compact_text(item.get("ambiguityNotes") or item.get("ambiguity"), 360),
        "limitations": compact_text(item.get("limitations") or item.get("limit"), 360),
    }


def normalize_interpretation_frame_set(value: Any, *, turn_id: str = "", prompt: str = "", operator_context: dict[str, Any] | None = None) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    raw_candidates = item.get("candidates") if isinstance(item.get("candidates"), list) else item.get("frames") if isinstance(item.get("frames"), list) else []
    candidates = [normalize_frame_candidate(raw, idx) for idx, raw in enumerate(raw_candidates, 1)]
    if not candidates and (prompt or operator_context):
        candidates = build_required_frame_candidates(prompt=prompt, operator_context=operator_context)
    if not candidates:
        return {}
    selected_frame_id = coerce_text(item.get("selectedFrameId") or item.get("winnerFrameId"))
    if not selected_frame_id:
        selected = [candidate for candidate in candidates if candidate.get("selected")]
        if selected:
            selected_frame_id = coerce_text(selected[0].get("frameId"))
        else:
            selected_frame_id = coerce_text(max(candidates, key=lambda candidate: coerce_float(candidate.get("score"), 0.0)).get("frameId"))
    candidate_ids = {coerce_text(candidate.get("frameId")) for candidate in candidates if isinstance(candidate, dict)}
    candidate_kind_to_id = {
        coerce_text(candidate.get("frameKind")): coerce_text(candidate.get("frameId"))
        for candidate in candidates
        if isinstance(candidate, dict) and coerce_text(candidate.get("frameKind")) and coerce_text(candidate.get("frameId"))
    }
    if selected_frame_id and selected_frame_id not in candidate_ids and selected_frame_id in candidate_kind_to_id:
        selected_frame_id = candidate_kind_to_id[selected_frame_id]
    if selected_frame_id and selected_frame_id not in candidate_ids:
        candidates.append(
            {
                "frameId": selected_frame_id,
                "frameKind": "self_poetic",
                "title": "Selected Interpretive Frame",
                "candidateCompletion": "",
                "candidateAnswer": "",
                "rationale": compact_text(item.get("selectionRationale") or item.get("whySelected") or "Selected by Main/CTL as the winning interpretive frame.", 700),
                "evidenceStatus": "interpretive",
                "evidenceRefs": [],
                "associations": [],
                "score": max([coerce_float(candidate.get("score"), 0.0) for candidate in candidates] + [0.5]),
                "selected": True,
                "ambiguityNotes": "",
                "limitations": "Synthetic normalized selected frame inserted because the provider selected a frame id that was not repeated in candidates.",
            }
        )
    for candidate in candidates:
        candidate["selected"] = coerce_text(candidate.get("frameId")) == selected_frame_id
    rejected = [
        {
            "frameId": coerce_text(candidate.get("frameId")),
            "frameKind": coerce_text(candidate.get("frameKind")),
            "score": max(0.0, min(1.0, coerce_float(candidate.get("score"), 0.0))),
            "reason": compact_text(candidate.get("ambiguityNotes") or candidate.get("limitations") or candidate.get("rationale"), 360),
        }
        for candidate in candidates
        if coerce_text(candidate.get("frameId")) != selected_frame_id
    ]
    return {
        "frameSetId": coerce_text(item.get("frameSetId")) or f"ifs_{coerce_text(turn_id) or uuid.uuid4().hex[:8]}",
        "turnId": coerce_text(item.get("turnId")) or coerce_text(turn_id),
        "schemaVersion": "phase14h.interpretation_frame_set.v1",
        "frameMode": coerce_text(item.get("frameMode") or item.get("mode")) or "fresh_current_interpretation",
        "quotedSpans": quoted_spans(prompt),
        "selectedFrameId": selected_frame_id,
        "selectionRationale": compact_text(item.get("selectionRationale") or item.get("whySelected"), 700),
        "ambiguity": compact_text(item.get("ambiguity") or item.get("ambiguityBoundary"), 500),
        "candidates": candidates,
        "rejectedFrames": rejected,
    }


def build_required_frame_candidates(*, prompt: str, operator_context: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    spans = quoted_spans(prompt)
    profile = operator_profile_fields(operator_context)
    city = profile.get("city") or profile.get("location")
    nationality = profile.get("nationality")
    operator_completion = " in ".join(part for part in [nationality, city] if part)
    operator_complete = bool(nationality and city)
    return [
        {
            "frameId": "frame_cultural_reference",
            "frameKind": "cultural_reference",
            "title": "Cultural Reference Candidate",
            "rationale": "A quoted role/lyric pattern may have a common cultural reference, but no external reference surface is opened in this tranche.",
            "evidenceStatus": "unverified",
            "score": 0.35,
            "limitations": "Common-knowledge candidate only; not verified as an exact lyric.",
        },
        {
            "frameId": "frame_operator_literal",
            "frameKind": "operator_literal",
            "title": "Operator Literal Candidate",
            "candidateCompletion": operator_completion,
            "rationale": "The current speaker/operator may own the deictic 'I' outside the quote. Exact nationality/location requires opened operator facts.",
            "evidenceStatus": "supported" if operator_complete else "incomplete",
            "evidenceRefs": ["operator_context:nationality", "operator_context:city"] if operator_complete else [],
            "score": 0.72 if operator_complete else 0.25,
            "limitations": "" if operator_complete else "Operator nationality/city is not opened, so exact literal completion is incomplete.",
        },
        {
            "frameId": "frame_self_poetic",
            "frameKind": "self_poetic",
            "title": "Self-Poetic Candidate",
            "rationale": "ME-ANNA may choose a creative self-shaped completion when the operator asks for best fit rather than verified quote recovery.",
            "evidenceStatus": "interpretive",
            "score": 0.62,
            "limitations": "Interpretive choice, not factual proof.",
        },
        {
            "frameId": "frame_quote_persona",
            "frameKind": "quote_persona",
            "title": "Quote Persona Candidate",
            "rationale": "The 'I' inside a quoted line may belong to the quoted persona rather than the operator or ME-ANNA.",
            "evidenceStatus": "interpretive",
            "score": 0.5,
            "limitations": "Persona frame is possible when quote boundaries dominate the utterance.",
        },
    ]


def selected_frame(frame_set: dict[str, Any]) -> dict[str, Any]:
    selected_id = coerce_text(frame_set.get("selectedFrameId"))
    for candidate in frame_set.get("candidates") if isinstance(frame_set.get("candidates"), list) else []:
        if isinstance(candidate, dict) and coerce_text(candidate.get("frameId")) == selected_id:
            return candidate
    return {}


def normalize_creative_basis_trace(value: Any, *, turn_id: str = "", frame_set: dict[str, Any] | None = None, answer_text: str = "") -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    frame = selected_frame(frame_set if isinstance(frame_set, dict) else {})
    if not item and not frame:
        return {}
    raw_associations = item.get("associations") if isinstance(item.get("associations"), list) else frame.get("associations") if isinstance(frame, dict) and isinstance(frame.get("associations"), list) else []
    associations = [normalize_association(raw, idx) for idx, raw in enumerate(raw_associations, 1)]
    basis_summary = compact_text(item.get("basisSummary") or item.get("summary") or frame.get("rationale"), 900)
    if not [assoc for assoc in associations if association_has_meaningful_basis(assoc)] and basis_summary:
        associations = [
            {
                "associationId": "assoc_basis_summary",
                "from": coerce_text(item.get("selectedFrameKind")) or coerce_text(frame.get("frameKind")) or "creative_basis",
                "to": "candidate_visible_answer" if coerce_text(answer_text) else "interpretive_choice",
                "basis": basis_summary,
            }
        ]
    raw_trace_id = coerce_text(item.get("traceId"))
    if turn_bound_trace_id_is_stale(raw_trace_id, turn_id):
        trace_id = f"cbt_{coerce_text(turn_id)}"
    else:
        trace_id = raw_trace_id or f"cbt_{coerce_text(turn_id) or uuid.uuid4().hex[:8]}"
    selected_frame_id = coerce_text(item.get("selectedFrameId")) or coerce_text(frame.get("frameId"))
    selected_kind = coerce_text(item.get("selectedFrameKind")) or coerce_text(frame.get("frameKind"))
    trace_mode = coerce_text(item.get("traceMode") or item.get("basisMode") or item.get("mode"))
    if trace_mode not in TRACE_MODES:
        trace_mode = "fresh_current_interpretation" if item or frame else "reconstructive_prior_basis"
    provenance = coerce_text(item.get("provenanceClass") or item.get("basisClass"))
    if provenance not in {"direct_trace", "common_knowledge_candidate", "reconstructive", "model_reported"}:
        provenance = "direct_trace" if item else "model_reported"
    return {
        "traceId": trace_id,
        "turnId": coerce_text(item.get("turnId")) or coerce_text(turn_id),
        "schemaVersion": "phase14h.creative_basis_trace.v1",
        "traceMode": trace_mode,
        "selectedFrameId": selected_frame_id,
        "selectedFrameKind": selected_kind,
        "rejectedFrameIds": [
            coerce_text(candidate.get("frameId"))
            for candidate in ((frame_set or {}).get("candidates") if isinstance((frame_set or {}).get("candidates"), list) else [])
            if isinstance(candidate, dict) and coerce_text(candidate.get("frameId")) and coerce_text(candidate.get("frameId")) != selected_frame_id
        ],
        "basisSummary": basis_summary,
        "associations": associations,
        "evidenceStatus": coerce_text(item.get("evidenceStatus")) or coerce_text(frame.get("evidenceStatus")) or "interpretive",
        "provenanceClass": provenance,
        "candidateVisibleAnswer": compact_text(item.get("candidateVisibleAnswer") or answer_text or frame.get("candidateAnswer"), 900),
        "createdAt": coerce_text(item.get("createdAt")) or utc_now(),
    }


def support_reference_ids(frame_set: dict[str, Any] | None = None, trace: dict[str, Any] | None = None) -> set[str]:
    out: set[str] = set()
    fs = frame_set if isinstance(frame_set, dict) else {}
    frame_set_id = coerce_text(fs.get("frameSetId"))
    if frame_set_id:
        out.add(f"interpretation_frame_set:{frame_set_id}")
    for candidate in fs.get("candidates") if isinstance(fs.get("candidates"), list) else []:
        if not isinstance(candidate, dict):
            continue
        frame_id = coerce_text(candidate.get("frameId"))
        frame_kind = coerce_text(candidate.get("frameKind"))
        for suffix in (frame_id, frame_kind):
            if suffix:
                out.add(f"interpretation_frame:{suffix}")
                if frame_set_id:
                    out.add(f"interpretation_frame:{frame_set_id}:{suffix}")
    tr = trace if isinstance(trace, dict) else {}
    if coerce_text(tr.get("traceId")):
        out.add(f"creative_basis_trace:{coerce_text(tr.get('traceId'))}")
    return out


def valid_special_support_ref(value: Any, *, frame_set: dict[str, Any] | None = None, trace: dict[str, Any] | None = None) -> bool:
    text = coerce_text(value)
    if not is_special_support_ref(text):
        return False
    return text in support_reference_ids(frame_set, trace)


def compact_trace_for_context(trace: dict[str, Any]) -> dict[str, Any]:
    item = trace if isinstance(trace, dict) else {}
    associations = [
        normalize_association(assoc, idx)
        for idx, assoc in enumerate(item.get("associations") if isinstance(item.get("associations"), list) else [], 1)
    ]
    meaningful_associations = [assoc for assoc in associations if association_has_meaningful_basis(assoc)]
    return {
        "traceId": coerce_text(item.get("traceId")),
        "turnId": coerce_text(item.get("turnId")),
        "traceMode": coerce_text(item.get("traceMode")),
        "selectedFrameKind": coerce_text(item.get("selectedFrameKind")),
        "basisSummary": compact_text(item.get("basisSummary"), 240),
        "associations": meaningful_associations[:4],
        "provenanceClass": coerce_text(item.get("provenanceClass")),
        "evidenceStatus": coerce_text(item.get("evidenceStatus")),
        "candidateVisibleAnswer": compact_text(item.get("candidateVisibleAnswer"), 180),
        "createdAt": coerce_text(item.get("createdAt")),
    }


def persist_creative_basis_trace(workspace: Path, trace: dict[str, Any]) -> Path | None:
    if not isinstance(trace, dict) or not coerce_text(trace.get("traceId")):
        return None
    path = workspace / TRACE_LOG_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(compact_trace_for_context(trace), ensure_ascii=False, sort_keys=True) + "\n")
    return path


def load_recent_creative_basis_traces(workspace: Path, *, limit: int = 3) -> list[dict[str, Any]]:
    path = workspace / TRACE_LOG_REL
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for line in reversed(lines):
        if len(out) >= max(0, limit):
            break
        try:
            item = json.loads(line)
        except Exception:
            continue
        if isinstance(item, dict):
            out.append(compact_trace_for_context(item))
    return out


def reconstructive_basis_trace(*, turn_id: str, answer_text: str, associations: list[dict[str, Any]] | None = None, basis_summary: str = "") -> dict[str, Any]:
    return normalize_creative_basis_trace(
        {
            "traceId": f"cbt_reconstructive_{coerce_text(turn_id) or uuid.uuid4().hex[:8]}",
            "turnId": turn_id,
            "basisSummary": basis_summary or "No persisted creative basis trace was found; this is a likely reconstruction, not proof of the original internal path.",
            "associations": associations or [],
            "evidenceStatus": "reconstructive",
            "provenanceClass": "reconstructive",
            "traceMode": "reconstructive_prior_basis",
            "candidateVisibleAnswer": answer_text,
        },
        turn_id=turn_id,
        answer_text=answer_text,
    )
