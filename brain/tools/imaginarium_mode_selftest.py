#!/usr/bin/env python3
"""Focused selftest for P20 Imaginarium mode maturity."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_imaginarium_mode as imaginarium


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-imaginarium-")
    try:
        workspace = pathlib.Path(tmp)
        result = imaginarium.run_cycle(
            workspace,
            {
                "source": "idle",
                "whyNow": "A recurring doctrine gap and curiosity pressure should be explored internally.",
                "linkedSurfaces": ["creative_basis_trace_surface", "reflection_memory_surface"],
                "contributors": [
                    {"role": "dream", "summary": "Generate a speculative scene.", "refs": ["dream_trace:demo"]},
                    {"role": "backvoice", "summary": "Critique unsupported doctrine drift.", "refs": ["backvoice:demo"]},
                    {"role": "reflection", "summary": "Synthesize bounded insight.", "refs": ["reflection:demo"]},
                ],
                "contextAttention": {
                    "requestedDepth": "exact",
                    "requiredSurfaces": ["reflection_memory_surface"],
                    "requiredFacts": ["reflection_memory:latest"],
                    "exactAnchorRefs": ["visible_frame:demo"],
                },
                "curiosityScore": 0.72,
                "boredomPressure": 0.31,
                "riskClass": "low",
                "scene": "Imagine how the What doctrine could map to future memory proposals.",
                "critique": "Keep it bounded; this is speculative and must not rewrite doctrine.",
                "finding": "The idea may be useful as a later operator question, not as current truth.",
                "proposalAction": "ask_operator",
                "proposalSummary": "Ask the operator whether the What-doctrine mapping should become memory or doctrine.",
            },
        )
        require(result.get("status") == "PASS", f"imaginarium cycle failed: {result}", failures)
        require(result.get("mutatedDurableTruth") is False, f"imaginarium must not mutate truth: {result}", failures)
        require(result.get("spokeDirectly") is False, f"imaginarium must not speak directly: {result}", failures)
        context = result.get("contextAttentionDecision") if isinstance(result.get("contextAttentionDecision"), dict) else {}
        require(context.get("authority") == "evidence_only", f"context attention must be evidence-only: {context}", failures)
        require("sparse_exact_anchors" in context.get("selectedLanes", []), f"exact anchor request must select sparse lane: {context}", failures)
        traces = result.get("traces") if isinstance(result.get("traces"), list) else []
        require(len(traces) == 5, f"imaginarium must write five bounded trace records: {traces}", failures)
        kinds = {trace.get("kind") for trace in traces if isinstance(trace, dict)}
        require(
            kinds == {"ImaginariumSeed", "ImaginariumScene", "ImaginariumCritique", "ImaginariumFinding", "ImaginariumProposal"},
            f"trace kind mismatch: {kinds}",
            failures,
        )
        for trace in traces:
            if not isinstance(trace, dict):
                continue
            require(trace.get("authority") == "evidence_only", f"trace must remain evidence-only: {trace}", failures)
            require(trace.get("maySpeak") is False and trace.get("mayMutate") is False, f"trace must carry non-authority flags: {trace}", failures)
            require("visible speech" not in json.dumps(trace, ensure_ascii=True).lower() or trace.get("traceKind") == "scene", "trace must not grant speech authority", failures)
        proposal = next((trace for trace in traces if isinstance(trace, dict) and trace.get("kind") == "ImaginariumProposal"), {})
        require(proposal.get("requiresMainCtlCommit") is True, f"ask_operator proposal must require Main/CTL commit: {proposal}", failures)
        require(proposal.get("allowedDirectMutation") is False, f"proposal must not mutate directly: {proposal}", failures)
        require(proposal.get("requiresP19Contract") is False, f"ask_operator proposal should not create P19 handoff: {proposal}", failures)
        state_path = workspace / imaginarium.IMAGINARIUM_STATE_REL
        events_path = workspace / imaginarium.IMAGINARIUM_EVENTS_REL
        require(state_path.exists(), "imaginarium state file must exist", failures)
        require(events_path.exists() and len(events_path.read_text(encoding="utf-8-sig").splitlines()) == 5, "imaginarium event log must contain five lines", failures)
        state = json.loads(state_path.read_text(encoding="utf-8-sig"))
        require(state.get("modeOwner") == "main_ctl" and state.get("notAnOrgan") is True, f"state must mark mode ownership and not-an-organ boundary: {state}", failures)
        surface = imaginarium.surface_payload({"workspace": str(workspace)})
        require(surface.get("surfaceId") == "imaginarium_trace_surface", f"surface id mismatch: {surface}", failures)
        surface_fact_ids = {fact.get("factId") for fact in surface.get("facts", []) if isinstance(fact, dict)}
        require("imaginarium_trace:latest" in surface_fact_ids, f"surface must expose latest compact fact: {surface}", failures)

        action_result = imaginarium.run_cycle(
            workspace,
            {
                "source": "curiosity",
                "whyNow": "A speculative code-action proposal should be routed safely.",
                "curiosityScore": 0.8,
                "scene": "Imagine a harmless sandbox proof-file improvement.",
                "critique": "It must not execute from Imaginarium.",
                "finding": "The idea can become a contract only.",
                "proposalAction": "propose_action",
                "proposalSummary": "Create a bounded P19 handoff for a harmless sandbox-only proposal, without mutation.",
            },
        )
        action_proposal = next((trace for trace in action_result.get("traces", []) if isinstance(trace, dict) and trace.get("kind") == "ImaginariumProposal"), {})
        handoff = action_proposal.get("p19Handoff") if isinstance(action_proposal.get("p19Handoff"), dict) else {}
        require(action_proposal.get("requiresP19Contract") is True, f"action proposal must require P19 contract: {action_proposal}", failures)
        require(handoff.get("status") == "PASS", f"action proposal must create P19 handoff without executing: {handoff}", failures)
        require(handoff.get("executedMutation") is False, f"P19 handoff must not execute mutation: {handoff}", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL imaginarium_mode_selftest\n- " + "\n- ".join(failures))
    print("PASS imaginarium_mode_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
