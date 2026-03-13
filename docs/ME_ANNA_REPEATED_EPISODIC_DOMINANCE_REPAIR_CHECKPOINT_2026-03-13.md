# ME-ANNA Repeated Episodic Dominance Repair Checkpoint (2026-03-13)

Last updated: `2026-03-13T03:27:00+02:00`

## Status

- Tranche state: `implemented`
- Locked proving target: `memory_state`
- Locked proving sub-gap: `memory_selectivity_pressure`
- Locked follow-through target: `repeated_episodic_dominance`
- Stop boundary:
  - no runtime/config/hardware/procurement change
  - no delivery-authority change
  - no new live sensor activation
  - no widened host-awareness boundary
  - no parallel `control-coordination-upgrade`

## Baseline

- `status = PASS`
- `recover = PASS`
- both reads agree on:
  - `provingTargetSensorClass = memory_state`
  - `provingTargetSubgap = memory_selectivity_pressure`
  - `provingTargetFollowThrough = repeated_episodic_dominance`
- current live selectivity evidence:
  - `candidateTotalCount = 34`
  - `materializedCandidateCount = 13`
  - `scoredCandidateCount = 21`
  - `dominantMaterializedTitle = Live continuity frontier`
  - `dominantMaterializedTitleCount = 13`
  - `materializedConcentrationScore = 1.0`

## Grounded Repair Hypothesis

- The dominance is not only conceptual. It is partly caused by row lifecycle:
  - `Live continuity frontier` is repeatedly upserted to the same canonical file
  - older `memory_candidates` rows for that same target remain `materialized`
  - controller evidence therefore sees many simultaneously-live episodic entries when only the latest one should retain active authority
- The safe repair boundary is:
  - history stays
  - authority expires

## Repair Intent

- Future upserts to the same canonical target should expire older `materialized` rows automatically.
- Existing duplicate `materialized` rows for the same canonical target should be demoted once now.
- Dominance scoring should care about repeated duplicate excess, not just raw concentration ratio.
- If the repair works, the next follow-through winner may legitimately change after verification.

## Implementation Order

1. Patch `workspace/brain/tools/me_anna_ctl.py`:
   - add helper to expire superseded `materialized` rows for a canonical target
   - call it in `materialize_memory_candidate(..., update_mode='upsert')`
   - adjust repeated-episodic-dominance scoring to depend on duplicate excess
2. Run one bounded DB repair for existing `Live continuity frontier` duplicates.
3. Verify with:
   - `python -m py_compile workspace/brain/tools/me_anna_ctl.py`
   - fresh `status`
   - fresh `recover`
   - `restore_sameness_gate.ps1`
4. Write raw report + signoff doc.

## Resume Anchor

- Primary file to patch: `workspace/brain/tools/me_anna_ctl.py`
- Expected output files:
  - `workspace/brain/_state/reports/repeated-episodic-dominance-repair-<timestamp>.json`
  - `workspace/docs/ME_ANNA_REPEATED_EPISODIC_DOMINANCE_REPAIR_2026-03-13.md`

## Outcome

- Verification passed:
  - `python -m py_compile workspace/brain/tools/me_anna_ctl.py`
  - fresh `status = PASS`
  - fresh `recover = PASS`
  - `restore_sameness_gate.ps1 = PASS`
- One-time cleanup demoted stale canonical-upsert duplicates:
  - `Live continuity frontier` materialized rows `13 -> 1`
  - `12` rows preserved as `expired` history
- After the repair, both live reads no longer keep `repeated_episodic_dominance` first.
- New follow-through winner on both reads:
  - `promotion_selectivity_backlog`
- Artifacts:
  - signoff: `workspace/docs/ME_ANNA_REPEATED_EPISODIC_DOMINANCE_REPAIR_2026-03-13.md`
  - raw report: `workspace/brain/_state/reports/repeated-episodic-dominance-repair-20260313-032700.json`
