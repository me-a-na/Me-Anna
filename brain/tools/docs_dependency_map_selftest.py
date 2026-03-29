#!/usr/bin/env python3
"""Docs dependency map regression selftest."""

from __future__ import annotations

import json
import pathlib
import tempfile

import build_docs_dependency_map


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_doc(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="docs-dependency-map-"))
    docs = workspace / "docs"
    write_doc(
        docs / "ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md",
        "# ME-ANNA Master Implementation Audit\n\n- see `ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md`\n- see [roadmap](C:/OpenClaw%20Brain%20FastLane/workspace/docs/ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md)\n",
    )
    write_doc(
        docs / "ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md",
        "# ME-ANNA Consciousness Checkpoint Roadmap\n\n- The next frontier depends on docs/ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md\n",
    )
    write_doc(
        docs / "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md",
        "# ME-ANNA Operator Truth Reconciliation\n\n- canonical truth owner\n",
    )
    write_doc(
        docs / "ME_ANNA_ORDINARY_TURN_INNER_CONSULTATION_ESCALATION_2026-03-22.md",
        "# ME-ANNA Ordinary-Turn Inner Consultation Escalation\n\n- consult closeout\n",
    )
    write_doc(
        docs / "ME_ANNA_TEMPORAL_UNATTENDED_DURATION_QUEUE_ONLY_FOLLOW_THROUGH_2026-03-13.md",
        "# ME-ANNA Temporal Unattended-Duration Queue-Only Follow-Through\n\n- queue-only\n",
    )
    write_doc(
        docs / "ME_ANNA_TEMPORAL_UNATTENDED_DURATION_QUEUE_ONLY_FOLLOW_THROUGH_CHECKPOINT_2026-03-13.md",
        "# ME-ANNA Temporal Unattended-Duration Queue-Only Follow-Through Checkpoint\n\n- checkpoint\n",
    )
    operator_truth_state = {
        "operatorInitiativeTruth": {
            "branches": [
                {"branchKey": "outbound_multi_send", "claimState": "contradicted"},
                {"branchKey": "long_silence_autonomous_checkin", "claimState": "contradicted"},
            ],
            "summary": "Timed multi-send and long-silence are not fully proven.",
        },
        "ordinaryTurnConsultTruth": {
            "branches": [
                {"branchKey": "self_identity", "claimState": "implemented_but_unproven"},
                {"branchKey": "relationship_policy", "claimState": "implemented_but_unproven"},
            ],
            "summary": "Consult branches remain below fully proven closure.",
        },
    }
    (workspace / build_docs_dependency_map.OPERATOR_TRUTH_STATE_REL).parent.mkdir(parents=True, exist_ok=True)
    (workspace / build_docs_dependency_map.OPERATOR_TRUTH_STATE_REL).write_text(json.dumps(operator_truth_state, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    graph = build_docs_dependency_map.build_graph(
        workspace,
        surfaces={
            "status": {
                "operatorInitiativeTruthSummary": "Timed multi-send and long-silence are not fully proven.",
                "ordinaryTurnConsultTruthSummary": "Consult branches remain below fully proven closure.",
                "operatorInitiativeTruth": operator_truth_state["operatorInitiativeTruth"],
                "ordinaryTurnConsultTruth": operator_truth_state["ordinaryTurnConsultTruth"],
                "recovery": {"selfModel": {"candidateActiveRootText": "approval boundary pending"}},
            },
            "elevenDReview": {"activeStabilizationPhase": "C"},
            "operatorTruthState": operator_truth_state,
        },
    )

    expect(graph["corpus"]["docCount"] == 6, "every doc in docs should become a node", failures)
    explicit_targets = {(edge["sourceDocId"], edge["targetDocId"]) for edge in graph["edges"] if edge["edgeType"] in {"explicit_ref", "depends_on_claim"}}
    expect(("ME_ANNA_MASTER_IMPLEMENTATION_AUDIT", "ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26") in explicit_targets, "explicit backtick refs should become edges", failures)
    expect(any(edge["edgeType"] == "historical_checkpoint_of" for edge in graph["edges"]), "checkpoint docs should line up with their parent family", failures)
    expect(any(gap["gapId"] == "gap-broad-reciprocity-multi-send" for gap in graph["gaps"]), "known reciprocity overclaim gap should be detected", failures)
    expect("```mermaid" in build_docs_dependency_map.build_output_doc(graph), "output doc should embed mermaid", failures)
    expect("<!doctype html>" in build_docs_dependency_map.build_output_html(graph).lower(), "html output should render a standalone document", failures)

    outputs = build_docs_dependency_map.write_outputs(workspace, graph)
    expect((workspace / pathlib.Path(outputs["docPath"])).exists(), "writer should materialize the canonical doc", failures)
    expect((workspace / pathlib.Path(outputs["htmlPath"])).exists(), "writer should materialize the html graph", failures)
    expect((workspace / pathlib.Path(outputs["jsonPath"])).exists(), "writer should materialize the machine-readable graph", failures)

    if failures:
        raise SystemExit("FAIL docs_dependency_map_selftest\n- " + "\n- ".join(failures))
    print("PASS docs_dependency_map_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
