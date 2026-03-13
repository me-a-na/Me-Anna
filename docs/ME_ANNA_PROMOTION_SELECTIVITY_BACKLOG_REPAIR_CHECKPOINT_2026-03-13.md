# ME-ANNA Promotion Selectivity Backlog Repair Checkpoint (2026-03-13)

Last updated: `2026-03-13T05:06:00+02:00`

## Status

- Tranche state: `implemented_closeout`
- Locked proving target: `memory_state`
- Locked proving sub-gap: `memory_selectivity_pressure`
- Locked follow-through target: `promotion_selectivity_backlog`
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
  - `provingTargetFollowThrough = promotion_selectivity_backlog`
- current active memory shadow:
  - `candidateTotalCount = 34`
  - `materializedCandidateCount = 1`
  - `scoredCandidateCount = 21`
  - `selectivityBacklogRatio = 0.6176`
  - `pipelineSkewScore = 0.8641`

## Landed Repair

- Added bounded residue-expiry rules in [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py):
  - stale scored `BLOCKED...` gate-era residue now expires instead of staying active
  - stale zero-score doctrine residue now expires instead of inflating active selectivity pressure
- Updated active memory-selectivity math so expired history no longer counts as active backlog.
- Patched [bootstrap_me_anna_from_repo.ps1](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/bootstrap_me_anna_from_repo.ps1) and [restore_sameness_gate.ps1](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/restore_sameness_gate.ps1) to capture Python `stdout` separately from `stderr` instead of poisoning JSON parsing with warning output.

## Post-Repair Evidence

- Direct DB evidence now shows:
  - `expired = 33`
  - `materialized = 1`
  - `scored = 0`
- No remaining scored candidates are active after the orphan placeholder residue expired.

## Verification State

- `python -m py_compile workspace/brain/tools/me_anna_ctl.py` -> `PASS`
- fresh `status` -> `PASS`
- fresh `recover` -> `PASS`
- interfering detached soak was aborted:
  - process `20356`
  - command: `run_sqlite_soak.py --duration-hours 2 --cadence-seconds 60 --process-timeout-seconds 45`
  - [sqlite-soak-latest.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/soak/sqlite-soak-latest.json) now says `state = aborted`
- `restore_sameness_gate.ps1` -> `PASS`
  - wrapper stderr handling and path quoting are fixed
  - restore parity now passes after staging the exported restore-proof manifest into the restored workspace

## Grounded Repair Hypothesis

- The backlog is not mainly fresh promotable work.
- It is mostly stale scored residue:
  - old `BLOCKED...` gate-era memories from March 6 to March 11
  - old zero-score doctrine seeds already represented elsewhere in the constitution/self-model
- The bounded fix should be:
  - history stays
  - stale scored authority expires
  - expired history stops counting in active selectivity math

## Repair Intent

- Add a controller-side cleanup rule for stale scored backlog residue.
- Exclude expired history from active memory-selectivity math.
- Let the live controller re-evaluate the memory frontier after cleanup instead of pre-deciding the winner.

## Implementation Order

1. Add exact bounded residue rules in `workspace/brain/tools/me_anna_ctl.py`.
2. Apply stale scored backlog cleanup inside the coherence/selection path.
3. Update selectivity pipeline and coherence math to count active candidates only.
4. Verify with:
   - `python -m py_compile workspace/brain/tools/me_anna_ctl.py`
   - fresh `status`
   - fresh `recover`
   - `restore_sameness_gate.ps1`
5. Write raw report + signoff doc.

## Resume Anchor

- Raw report: [promotion-selectivity-backlog-repair-20260313-041305.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/promotion-selectivity-backlog-repair-20260313-041305.json)
- Next step:
  1. re-evaluate the next live memory frontier now that `promotion_selectivity_backlog` is closed
  2. keep this repair as accepted historical evidence unless fresh controller truth contradicts it
