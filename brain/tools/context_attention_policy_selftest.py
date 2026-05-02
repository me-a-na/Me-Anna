#!/usr/bin/env python3
"""Focused selftest for P20 ContextAttentionPolicy / MemorySparseIndexer."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_context_attention as ctx


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="me-anna-context-attention-"))
    try:
        compact = ctx.persist_context_attention_decision(
            tmp,
            {
                "turnId": "turn-compact",
                "requestedDepth": "compact",
                "budget": {"posture": "under_target", "tokenCap": 4000, "estimatedTokens": 1400},
            },
        )
        require(compact.get("selectedLanes") == [ctx.LANE_LOCAL_EXACT, ctx.LANE_COMPRESSED_GLOBAL], f"compact should stay local+compressed only: {compact}", failures)
        require(not compact.get("limitationReason"), f"compact decision should not invent limitation: {compact}", failures)

        sparse = ctx.persist_context_attention_decision(
            tmp,
            {
                "turnId": "turn-sparse",
                "requiredSurfaces": ["memory_evidence", "external_reference_surface"],
                "requiredFacts": ["memory:story_anchor", "external_reference:receipt:abc"],
                "validationRefs": ["open_more_required:memory_evidence"],
                "sourceRefs": ["turn_state:turn-sparse"],
            },
        )
        require(ctx.LANE_SPARSE_EXACT in sparse.get("selectedLanes", []), f"sparse anchors must be selected for required facts/surfaces: {sparse}", failures)
        require("memory_evidence" in sparse.get("requiredSurfaceRefs", []), f"required surface refs must persist: {sparse}", failures)

        heavy = ctx.persist_context_attention_decision(
            tmp,
            {
                "turnId": "turn-heavy",
                "requestedDepth": "full",
                "heavySurfaceRefs": ["full_visible_transcript_ledger", "raw_gateway_logs"],
                "budget": {"posture": "soft_over_target", "estimatedTokens": 9000},
            },
        )
        require(ctx.LANE_DEFERRED_HEAVY in heavy.get("selectedLanes", []), f"heavy lane must be marked deferred: {heavy}", failures)
        require(heavy.get("deferredHeavySurfaceRefs") == ["full_visible_transcript_ledger", "raw_gateway_logs"], f"heavy refs must persist: {heavy}", failures)
        require("fabricate" in heavy.get("limitationReason", ""), f"heavy limitation must prevent fabricated exact evidence: {heavy}", failures)

        surface = ctx.surface_payload({"workspace": str(tmp)})
        require(surface.get("surfaceId") == "context_attention_surface", f"surface id mismatch: {surface}", failures)
        require(surface.get("available") is True, f"surface should be available after decisions: {surface}", failures)
        facts = surface.get("facts") if isinstance(surface.get("facts"), list) else []
        fact_ids = {fact.get("factId") for fact in facts if isinstance(fact, dict)}
        require("context_attention:latest" in fact_ids, f"surface missing latest fact: {surface}", failures)
        require("raw_logs" not in str(surface.get("summary")), f"surface summary must not dump raw refs: {surface}", failures)

        state_path = tmp / ctx.CONTEXT_ATTENTION_STATE_REL
        events_path = tmp / ctx.CONTEXT_ATTENTION_EVENTS_REL
        require(state_path.exists(), "context attention state file must exist", failures)
        require(events_path.exists() and len(events_path.read_text(encoding="utf-8").splitlines()) == 3, "context attention events must record three decisions", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL context_attention_policy_selftest\n- " + "\n- ".join(failures))
    print("PASS context_attention_policy_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
