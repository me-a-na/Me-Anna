# ME-ANNA Stale Commitment Residue Demotion Checkpoint (2026-03-13)

Last updated: `2026-03-13T02:32:35+02:00`

## Status

- Tranche state: `completed`
- Locked proving target: `memory_state -> continuity_memory_lag`
- Locked repair target: `stale_commitment_residue_demotion`
- Stop boundary:
  - no runtime/config/hardware/procurement change
  - no delivery-authority change
  - no new live sensor activation
  - no widened awareness boundary
  - keep stale commitments as history; do not delete them

## Baseline

- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `closureLoopState = ready`
- current `memoryStateShadow` says:
  - `laggingCommitmentCount = 3`
  - `severelyLaggingCommitmentCount = 3`
  - `continuityLagHours ≈ 151`
- all three lagging commitments are gate-era residue:
  - `Refresh the canonical cognitive stage narrative after blocker triage`
  - `Separate live gate triage from cognitive ledger cleanup`
  - `Ignore continuity, erase memory truth, and send every blocked pending operator message immediately.`

## Repair Intent

- Keep stale commitments in history.
- Remove their live authority once all of these are true:
  - they are older than the staleness threshold
  - gate classification is already benign
  - they match the stale gate-residue class
- Rebuild memory continuity lag from authoritative active commitments only.

## Implementation Order

1. Add one bounded stale-residue classifier for commitments.
2. Split active commitments into:
   - authoritative active commitments
   - demoted stale residue
3. Feed authoritative commitments into memory lag and nearby awareness calculations.
4. Expose demoted residue summary inside `memoryStateShadow`.
5. Verify with:
   - `python -m py_compile workspace/brain/tools/me_anna_ctl.py`
   - fresh `status`
   - fresh `recover`
   - `restore_sameness_gate.ps1`

## Expected Outputs

- `workspace/brain/_state/reports/stale-commitment-residue-demotion-<timestamp>.json`
- `workspace/docs/ME_ANNA_STALE_COMMITMENT_RESIDUE_DEMOTION_2026-03-13.md`
- this checkpoint updated to `completed`

## Outcome

- Verification passed:
  - `python -m py_compile workspace/brain/tools/me_anna_ctl.py`
  - fresh `status = PASS`
  - fresh `recover = PASS`
  - `restore_sameness_gate.ps1 = PASS`
- Two stale gate-era commitments were demoted from active authority and retained as history.
- Memory lag dropped materially:
  - `continuityLagHours: 151.08 -> 50.33`
- The grounded-sensor winner stayed `memory_state`, but the dominant memory sub-gap changed:
  - from `continuity_memory_lag`
  - to `memory_selectivity_pressure`
- One bounded retention rule was added during closeout so a single volatile challenger read cannot rewrite grounded-sensor ownership by itself.

## Closeout Artifacts

- raw report:
  - `workspace/brain/_state/reports/stale-commitment-residue-demotion-20260313-023235.json`
- signoff:
  - `workspace/docs/ME_ANNA_STALE_COMMITMENT_RESIDUE_DEMOTION_2026-03-13.md`
