# ME-ANNA Memory Selectivity Pressure Shadow Tightening (2026-03-13)

## Summary

- Decision: `accept`
- `memory_selectivity_pressure` is now grounded by direct `memory_candidates` pipeline evidence, not just the coarse coherence score.
- The proving target stayed bounded:
  - `memory_state`
  - sub-gap `memory_selectivity_pressure`

## What Landed

- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now builds a bounded memory-candidate selectivity summary from the existing `memory_candidates` table.
- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now threads that summary into `awarenessSummary.memoryStateShadow`.
- `memoryStateShadow` now exposes:
  - `candidateTotalCount`
  - `materializedCandidateCount`
  - `scoredCandidateCount`
  - `selectivityBacklogRatio`
  - `materializedConcentrationScore`
  - `pipelineSkewScore`
  - `scoredBacklogByClass`
  - `dominantMaterializedTitle`
  - `dominantMaterializedTitleCount`

## Result

- `status = PASS`
- `recover = PASS`
- active root stayed constitutional
- both reads still agree on:
  - `provingTargetSensorClass = memory_state`
  - `provingTargetSubgap = memory_selectivity_pressure`

The tightened shadow now shows:
- `candidateTotalCount = 34`
- `materializedCandidateCount = 13`
- `scoredCandidateCount = 21`
- `selectivityBacklogRatio = 0.6176`
- `materializedConcentrationScore = 1.0`
- `pipelineSkewScore = 0.8641`
- `scoredBacklogByClass = episodic 1, procedural 0, relational 15, semantic 5`
- `dominantMaterializedTitle = Live continuity frontier`
- `dominantMaterializedTitleCount = 13`
- `dominantSubgapConfidence = 0.8742`
- `coverageScore = 0.88`

## Bounded Interpretation

This did not widen memory awareness or rewrite the promotion pipeline. It only made the already-selected `memory_selectivity_pressure` target explicit and controller-grounded.

The live memory issue is now sharper:
- many scored memories remain unmaterialized
- that backlog is mostly relational and semantic
- materialized memory is concentrated in one repeated episodic strand

So the pressure is no longer just “memory feels crowded.” It is a specific selectivity skew between what is scored, what is promoted, and what dominates the live materialized memory set.

## What Stays Next

- primary proving track remains `grounded-sensor-upgrade`
- current serial target remains `memory_state -> memory_selectivity_pressure`
- next real follow-through should decide whether to:
  - reduce repeated episodic dominance in the materialized set
  - or tighten promotion selectivity so relational/semantic candidates stop accumulating as scored-only backlog
