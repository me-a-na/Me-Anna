#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_cfc_temporal_priors as cfc


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(root: pathlib.Path, rel: pathlib.Path, payload: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_workspace() -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    root = pathlib.Path(tempfile.mkdtemp(prefix="p21-cfc-", dir=str(tmp_root)))
    write_json(
        root,
        cfc.SOURCE_STATE_RELS["turn_trace"],
        {
            "kind": "TurnExperienceTraceState",
            "available": True,
            "recentTraces": [
                {
                    "kind": "TurnExperienceTrace",
                    "traceId": "texp-one",
                    "turnId": "turn-one",
                    "compiledAt": "2026-05-02T10:00:00Z",
                    "cfcFeatureVector": {
                        "kind": "CfcFeatureVector",
                        "recurrenceKey": "surface_requirement_not_opened",
                        "salience": 0.52,
                        "instability": 0.18,
                        "confidenceDrift": 0.12,
                        "repeatedFailurePressure": 1,
                        "activatesCfc": False,
                    },
                    "validationTrace": {"missingEvidence": ["open_more_required:continuity_spine_surface"]},
                    "outcomeTrace": {"outcomeClass": "shadow_failed_visible_passed", "rewardProxy": -0.4},
                    "creditAssignment": {"recurrenceKey": "surface_requirement_not_opened"},
                },
                {
                    "kind": "TurnExperienceTrace",
                    "traceId": "texp-two",
                    "turnId": "turn-two",
                    "compiledAt": "2026-05-02T10:03:00Z",
                    "cfcFeatureVector": {
                        "kind": "CfcFeatureVector",
                        "recurrenceKey": "surface_requirement_not_opened",
                        "salience": 0.7,
                        "instability": 0.2,
                        "confidenceDrift": 0.16,
                        "repeatedFailurePressure": 1,
                        "activatesCfc": False,
                    },
                    "validationTrace": {"missingEvidence": ["open_more_required:canonical_identity_spine_surface"]},
                    "outcomeTrace": {"outcomeClass": "shadow_failed_visible_passed", "rewardProxy": -0.2},
                    "creditAssignment": {"recurrenceKey": "surface_requirement_not_opened"},
                },
            ],
        },
    )
    write_json(
        root,
        cfc.SOURCE_STATE_RELS["imaginarium"],
        {
            "kind": "ImaginariumModeState",
            "available": True,
            "latestProposal": {
                "kind": "ImaginariumProposal",
                "traceId": "imag-proposal-one",
                "createdAt": "2026-05-02T10:04:00Z",
                "proposalAction": "evaluate",
                "futureBacktraceSlots": {
                    "p21Cfc": {
                        "recurrenceKey": "main_ctl_structured_turn",
                        "salience": 0.45,
                        "curiosityPressure": 0.45,
                        "boredomExplorationPressure": 0.0,
                        "timingFreshnessRef": "2026-05-02T10:04:00Z",
                        "unresolvedInterestRefs": ["imag-finding-one"],
                    }
                },
            },
        },
    )
    write_json(
        root,
        cfc.SOURCE_STATE_RELS["outcome_awareness"],
        {
            "kind": "OutcomeAwarenessState",
            "available": True,
            "recentOutcomes": [
                {
                    "kind": "me_anna_outcome_awareness_record_v1",
                    "outcomeId": "outcome-one",
                    "createdAt": "2026-05-02T10:05:00Z",
                    "outcomeClass": "passed_and_delivered",
                    "resultStatus": "PASS",
                    "summary": "Turn passed and delivered.",
                    "evidenceRefs": ["turn:turn-three"],
                }
            ],
        },
    )
    return root


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace()
    result = cfc.compile_cfc_temporal_priors(workspace, compiled_at="2026-05-02T10:06:00Z")
    require(result.get("status") == "PASS", f"compile must pass: {result}", failures)
    require(result.get("priorCount", 0) >= 3, f"expected at least three priors: {result.get('priorCount')}", failures)
    state = result.get("state") if isinstance(result.get("state"), dict) else {}
    priors = [item for item in (state.get("priorsByKey") or {}).values() if isinstance(item, dict)]
    surface_prior = next((item for item in priors if item.get("recurrenceKey") == "surface_requirement_not_opened"), {})
    require(surface_prior.get("occurrenceCount", 0) >= 2, f"repeated recurrence must dedupe/update one prior: {surface_prior}", failures)
    require(surface_prior.get("dtSeconds") == 180.0, f"dtSeconds must come from timestamps: {surface_prior}", failures)
    require(surface_prior.get("failurePressure", 0) >= 0.7, f"failure pressure must rise for repeated failures: {surface_prior}", failures)
    require(surface_prior.get("suggestedProposalPriority") == "high", f"repeated failure should be high-priority advisory: {surface_prior}", failures)
    require(surface_prior.get("activatesCfc") is False, "prior must not activate CFC authority", failures)
    authority = surface_prior.get("authority") if isinstance(surface_prior.get("authority"), dict) else {}
    require(authority.get("maySpeak") is False and authority.get("mayMutate") is False, f"CFC prior must remain non-authority: {authority}", failures)

    imaginarium_prior = next((item for item in priors if item.get("recurrenceKey") == "main_ctl_structured_turn"), {})
    require(imaginarium_prior, "Imaginarium p21Cfc slot must compile into a prior", failures)
    require("imaginarium:imag-proposal-one" in imaginarium_prior.get("sourceRefs", []), f"Imaginarium prior must keep proposal ref: {imaginarium_prior}", failures)

    payload = cfc.surface_payload({"workspace": str(workspace)})
    require(payload.get("surfaceId") == "cfc_temporal_prior_surface", f"surface id mismatch: {payload}", failures)
    fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
    for fact_id in ("cfc_temporal:latest", "cfc_temporal:recurrence", "cfc_temporal:failure_pressure", "cfc_temporal:authority_boundary"):
        require(fact_id in fact_ids, f"missing surface fact {fact_id}: {fact_ids}", failures)
    require(payload.get("claimBoundary") == cfc.AUTHORITY_BOUNDARY, "surface must preserve authority boundary", failures)
    require("raw_traces" in payload.get("omittedRefs", []), "surface must omit raw traces", failures)

    if failures:
        raise SystemExit("FAIL cfc_temporal_priors_selftest\n- " + "\n- ".join(failures))
    print("PASS cfc_temporal_priors_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
