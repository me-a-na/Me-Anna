#!/usr/bin/env python3
"""Focused selftest for P15-001 Imaginarium mode."""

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
            require("visible speech" not in json.dumps(trace, ensure_ascii=True).lower() or trace.get("traceKind") == "scene", "trace must not grant speech authority", failures)
        proposal = next((trace for trace in traces if isinstance(trace, dict) and trace.get("kind") == "ImaginariumProposal"), {})
        require(proposal.get("requiresMainCtlCommit") is True, f"ask_operator proposal must require Main/CTL commit: {proposal}", failures)
        require(proposal.get("allowedDirectMutation") is False, f"proposal must not mutate directly: {proposal}", failures)
        state_path = workspace / imaginarium.IMAGINARIUM_STATE_REL
        events_path = workspace / imaginarium.IMAGINARIUM_EVENTS_REL
        require(state_path.exists(), "imaginarium state file must exist", failures)
        require(events_path.exists() and len(events_path.read_text(encoding="utf-8-sig").splitlines()) == 5, "imaginarium event log must contain five lines", failures)
        state = json.loads(state_path.read_text(encoding="utf-8-sig"))
        require(state.get("modeOwner") == "main_ctl" and state.get("notAnOrgan") is True, f"state must mark mode ownership and not-an-organ boundary: {state}", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL imaginarium_mode_selftest\n- " + "\n- ".join(failures))
    print("PASS imaginarium_mode_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
