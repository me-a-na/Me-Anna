# ME-ANNA Temporal State Shadow Tightening

> Historical addendum (2026-03-26): this tranche still stands as the landing point for `temporalStateShadow`, but that shadow is now explicitly a read model. Canonical future-action/time ownership has moved to the newer temporal law substrate (`time-state.json`, `temporal-intents.json`, `temporal-events.jsonl`, `temporal-index.json`, `temporal-law-state.json`, `temporal-signals.json`). This note should no longer be read as if the shadow itself owns due / expired / dispatched truth.

Date: 2026-03-13
Decision: `accept`
Status: `completed_with_restore_residual`

## Summary
- `temporalStateShadow` is now live on both controller reads without widening awareness or authority.
- The grounded-sensor queue now converges on:
  - `provingTargetSensorClass = temporal_state`
  - `provingTargetSubgap = unattended_duration`
- This tranche stayed bounded:
  - no new sensor class activation
  - no host-awareness widening
  - no runtime/config/hardware/procurement change
  - no gateway restart

## What Landed
- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now builds `awarenessSummary.temporalStateShadow` from existing controller-owned timing evidence only:
  - operator idle duration
  - continuity verification age
  - lagging active commitment age
  - blocked-message deferral age
  - strain horizon
- `temporal_state` scoring now uses that denser bundle instead of thin live timing labels alone.
- The grounded-sensor proposal/selection path now treats `temporal_state` as a real proving target rather than an inferred side signal.

## Live Result
- `status = PASS`
- `recover = PASS`
- active root stayed:
  - `How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?`
- current queue summary:
  - `Capability-gap queue is active with 3 tracked proposal(s). Primary proving target: grounded sensor upgrade. Top entries: grounded sensor upgrade, control coordination upgrade, approved external source expansion.`
- current temporal shadow:
  - `evidenceStatus = direct_evidence`
  - `freshness = fresh`
  - `coverageScore = 0.67`
  - `activeBlockerAgeHours = 0.0`
  - `operatorIdleHours ≈ 81.73`
  - `blockedMessageDeferredHours ≈ 36.6`
  - `continuityVerificationAgeHours ≈ 0.28`
- bounded selection outcome:
  - `unattended_duration` won over `long_lived_blocker_window` because there is no active blocker age on the live floor right now

## Residual
- A fresh restore parity run still returned `FAIL`.
- The evidence does not point to `temporalStateShadow` itself as the cause. The residual is broader restore/bootstrap drift.
- Current live controller truth remains healthy and converged despite that residual:
  - `decisionSameness = matched`
  - both reads agree on `temporal_state -> unattended_duration`

## Next
- Keep `temporal_state -> unattended_duration` as the active grounded-sensor proving frontier.
- Leave `external_consequence_state` as the next challenger only after temporal follow-through or a later arbitration pass.
- Treat restore parity as a separate cleanup track.
