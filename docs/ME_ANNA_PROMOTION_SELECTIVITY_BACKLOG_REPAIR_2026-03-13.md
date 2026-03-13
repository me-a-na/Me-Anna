# ME-ANNA Promotion Selectivity Backlog Repair (2026-03-13)

## Summary

- Decision: `accept`
- The bounded `promotion_selectivity_backlog` repair is implemented.
- The repair materially reduced active scored memory residue.
- An unknown detached SQLite soak was found interfering with controller reads, was manually aborted, and `status` / `recover` recovered immediately afterward.
- Final restore parity is now `PASS`, so this closeout is fully clean.

## What Changed

- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now expires stale scored backlog residue instead of leaving old scored memories with live selectivity authority.
- Active selectivity math now excludes `expired` history from active candidate totals.
- [bootstrap_me_anna_from_repo.ps1](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/bootstrap_me_anna_from_repo.ps1) and [restore_sameness_gate.ps1](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/restore_sameness_gate.ps1) now capture Python JSON `stdout` separately from `stderr` so parity is not falsely broken by warning output.

## Grounded Result

- Baseline before repair:
  - `candidateTotalCount = 34`
  - `materializedCandidateCount = 1`
  - `scoredCandidateCount = 21`
- Direct DB state after repair:
  - `expired = 33`
  - `materialized = 1`
  - `scored = 0`
- No active scored backlog remains after the final orphan-placeholder residue expired.

## Verification

- `python -m py_compile workspace/brain/tools/me_anna_ctl.py` -> `PASS`
- `status` -> `PASS`
- `recover` -> `PASS`
- Unknown detached soak found and aborted:
  - process `20356`
  - command `run_sqlite_soak.py --duration-hours 2 --cadence-seconds 60 --process-timeout-seconds 45`
  - [sqlite-soak-latest.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/soak/sqlite-soak-latest.json) now records `state = aborted`, `manualAbort = true`, `processAlive = false`
- [restore_sameness_gate.ps1](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/restore_sameness_gate.ps1) now returns `PASS` after staging the exported restore-proof manifest into the restored workspace.

## Interpretation

- The memory repair itself is grounded and materially effective.
- The soak was runtime residue, not valid current proof work, and aborting it immediately restored clean live controller reads.
- The final one-row selectivity backlog is gone, and restore parity now confirms the closeout on a clean floor.

## Next Action

1. Re-evaluate the next live memory frontier now that `promotion_selectivity_backlog` is closed.
2. Keep the memory repair accepted as historical proof unless fresh controller evidence contradicts it.
