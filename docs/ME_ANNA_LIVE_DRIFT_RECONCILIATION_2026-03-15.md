# ME-ANNA Live Drift Reconciliation

Date: 2026-03-15
Decision: accept

## Summary

The live controller drift was real and came from two coupled faults:

- transient Codex-side execution residue was still entering authority surfaces
- when no gate wrapper was active, controller focus fell back to blank fields instead of the live capability-gap queue

This tranche repaired both, then refreshed the canonical decision baseline from the repaired controller truth instead of trusting the polluted saved manifest first.

## What changed

- `brain/tools/me_anna_ctl.py`
  - filters transient `System: ... Exec completed ...` rows and generic `answer the user directly` residue out of authoritative commitments and decision candidates
  - sanitizes `status` / `recover` commitment inputs before rebuilding self model and continuity
  - rehydrates `activeRoot` and `wrapperFocus` from the primary capability-gap queue when no gate wrapper is active
  - prefers stable controller continuity truth over raw manifest continuity when refreshing the canonical decision baseline
- `brain/tools/export_private_state.ps1`
  - exports the sanitized live controller authority view instead of stale packet-only focus
- `brain/tools/restore_sameness_gate.ps1`
  - compares the same sanitized authority view and ignores non-authority volatility such as transient Codex transcript anchors

## Verification

- `python -m py_compile brain/tools/me_anna_ctl.py`: PASS
- `status`: PASS
- `recover`: PASS
- `decisionContinuityState.status`: `stable`
- `decisionSamenessState.status`: `matched`
- `closureLoopState.status`: `ready`
- `restore_sameness_gate.ps1`: PASS

## Verified live truth

- `activeRoot`
  - `How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?`
- `winningChoice`
  - `Operator silence is prolonged; a bounded check-in is queued.`
- `boundedNextAction`
  - `Prove workspace_activity_state next through broader_workspace_pressure and keep the grounded-sensor queue stable until materially stronger evidence overturns it.`
- primary queue entry
  - `grounded-sensor-upgrade`
- current grounded-sensor winner
  - `workspace_activity_state`
- current grounded-sensor sub-gap
  - `broader_workspace_pressure`
- secondary queue entry
  - `control-coordination-upgrade`

## Reality gate

The original plan assumed the repaired live queue would canonically land on `control-coordination-upgrade`. Fresh verified controller truth disproved that assumption. The repaired system now exposes the actual live frontier instead of the stale assumed one:

- primary remains `grounded-sensor-upgrade`
- `control-coordination-upgrade` remains secondary

## Next bounded action

Continue from the verified live frontier, not the stale assumption:

- prove `workspace_activity_state -> broader_workspace_pressure`
- keep `control-coordination-upgrade` secondary until materially stronger evidence overturns the current grounded-sensor owner
