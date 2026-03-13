# ME-ANNA Memory Selectivity Pressure Shadow Tightening Checkpoint (2026-03-13)

Last updated: `2026-03-13T03:06:48+02:00`

## Status

- Tranche state: `implemented`
- Locked proving target: `memory_state`
- Locked proving sub-gap: `memory_selectivity_pressure`
- Stop boundary:
  - no runtime/config/hardware/procurement change
  - no delivery-authority change
  - no new live sensor activation
  - no widened host-awareness boundary
  - no parallel `control-coordination-upgrade`

## Baseline

- `status = PASS`
- `recover = PASS`
- active root remains constitutional:
  - `How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?`
- both live reads agree on:
  - `provingTargetSensorClass = memory_state`
  - `provingTargetSubgap = memory_selectivity_pressure`
- current `memoryStateShadow` says:
  - `dominantSubgap = memory_selectivity_pressure`
  - `continuityLagHours ~= 50.64`
  - `laggingCommitmentCount = 1`
  - `demotedResidueCount = 2`
  - `coverageScore = 0.76`
- current blind-spot split remains non-authoritative baseline variance:
  - `status` foregrounds `external_consequence_state`
  - `recover` foregrounds `workspace_activity_state`

## Grounded Evidence

- `memoryStateShadow` is still using a thin proxy for selectivity pressure:
  - `coherence.memorySelectivityScore`
  - active commitment history
  - continuity verification age
  - memory compression state
- the existing `memory_candidates` pipeline already exposes the stronger selectivity explanation:
  - `materialized episodic = 13`
  - `scored episodic = 1`
  - `scored relational = 15`
  - `scored semantic = 5`
  - dominant materialized title:
    - `Live continuity frontier = 13`
- current interpretation:
  - materialized memory is concentrated in one repeated episodic strand
  - scored backlog is mostly relational/semantic
  - the live sub-gap is likely pipeline skew, not generic abstract memory weakness

## Repair Intent

- Tighten `memory_selectivity_pressure` using existing `memory_candidates` evidence only.
- Keep the change inside `awarenessSummary.memoryStateShadow`.
- Do not widen awareness, add a sensor class, or rewrite the promotion pipeline.
- End in one of two honest outcomes:
  - `improved`: selectivity pressure is now grounded by concrete candidate skew
  - `still_underrepresented`: the signoff says so explicitly and lists the missing decision facets

## Implementation Order

1. Add one helper in `workspace/brain/tools/me_anna_ctl.py` to summarize selectivity pressure from `memory_candidates`.
2. Thread that summary into `build_memory_state_shadow_runtime(...)`.
3. Recompute `memory_selectivity_pressure` from candidate skew plus existing coherence pressure.
4. Keep `grounded_sensor_upgrade` locked on `memory_state` unless fresh evidence overturns it on both live reads.
5. Verify with:
   - `python -m py_compile workspace/brain/tools/me_anna_ctl.py`
   - fresh `status`
   - fresh `recover`
   - `restore_sameness_gate.ps1`
6. Write raw report + signoff doc.

## Resume Anchor

- Primary file to patch: `workspace/brain/tools/me_anna_ctl.py`
- Expected output files:
  - `workspace/brain/_state/reports/memory-selectivity-pressure-shadow-tightening-<timestamp>.json`
  - `workspace/docs/ME_ANNA_MEMORY_SELECTIVITY_PRESSURE_SHADOW_TIGHTENING_2026-03-13.md`

## Outcome

- Verification passed:
  - `python -m py_compile workspace/brain/tools/me_anna_ctl.py`
  - fresh `status = PASS`
  - fresh `recover = PASS`
  - `restore_sameness_gate.ps1 = PASS`
- `awarenessSummary.memoryStateShadow` now carries direct `memory_candidates` pipeline evidence.
- Both live controller reads stayed on:
  - `provingTargetSensorClass = memory_state`
  - `provingTargetSubgap = memory_selectivity_pressure`
- The tightened shadow now grounds selectivity pressure with:
  - `candidateTotalCount = 34`
  - `materializedCandidateCount = 13`
  - `scoredCandidateCount = 21`
  - `pipelineSkewScore = 0.8641`
  - dominant materialized title `Live continuity frontier (13)`
- Artifacts:
  - signoff: `workspace/docs/ME_ANNA_MEMORY_SELECTIVITY_PRESSURE_SHADOW_TIGHTENING_2026-03-13.md`
  - raw report: `workspace/brain/_state/reports/memory-selectivity-pressure-shadow-tightening-20260313-030648.json`
