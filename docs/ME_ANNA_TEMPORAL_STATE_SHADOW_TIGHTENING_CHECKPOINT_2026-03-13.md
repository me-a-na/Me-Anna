# ME-ANNA Temporal State Shadow Tightening Checkpoint

> Historical addendum (2026-03-26): this checkpoint remains accurate about the shadow tranche it closed, but `temporalStateShadow` is no longer the owner of future-action timing law. After temporal-law cutover, the shadow remains an awareness/read-model surface only; due / expired / dispatched / superseded truth now belongs to the temporal law state and temporal intents.

Date: 2026-03-13
Status: completed_with_restore_residual
Decision: accept
Tranche: temporal_state_shadow_tightening

## Grounded Baseline
- `status = PASS`
- `recover = PASS`
- Active root remains the constitutional capability-gap root.
- Restore parity remains clean before this tranche.

## Pre-Edit Split
- `status` currently elevates `workspace_activity_state` and `local_runtime_state`.
- `recover` currently elevates `temporal_state`, then `external_consequence_state`.
- `workspaceActivitySummary` remains `null`, so this tranche stays locked to `temporal_state_shadow_tightening` anyway.

## Existing Grounded Shadows
- `memoryStateShadow` is present and grounded.
- `externalConsequenceShadow` is present and grounded.
- `localRuntimeShadow` is present and grounded.
- `temporalStateShadow` is not present yet.

## Locked Scope
- Build `awarenessSummary.temporalStateShadow` from existing controller-owned timing evidence only.
- Recompute temporal-state scoring from that shadow.
- Re-run grounded-sensor arbitration once after the temporal shadow lands.
- Do not retarget mid-tranche to `workspace_activity_state` or `external_consequence_state`.

## Hard Boundaries
- No new live sensor class activation.
- No widened host-awareness or external-awareness boundary.
- No runtime/config/hardware/procurement/delivery-authority change.
- No gateway restart.
- No Telegram/body test in this tranche.

## Resume Order
1. Patch `me_anna_ctl.py` to add default/normalize/build support for `temporalStateShadow`.
2. Wire the new shadow into `awarenessSummary` defaults, normalization, and live awareness building.
3. Add bounded temporal queue sharpening only if the shadow supports it.
4. Verify with `py_compile`, `status`, and `recover`.
5. Write the raw report and signoff doc.

## Closeout
- `temporalStateShadow` is now live on both `status` and `recover`.
- The grounded-sensor queue now converges on:
  - `provingTargetSensorClass = temporal_state`
  - `provingTargetSubgap = unattended_duration`
- Current live temporal shadow is grounded from existing timing evidence only:
  - `operator_idle_duration`
  - `continuity_verification_age`
  - `lagging_active_commitment_age`
  - `blocked_message_deferral_age`
  - `strain_horizon`
- Current live verification:
  - `status = PASS`
  - `recover = PASS`
  - `decisionSameness = matched`
  - active root stayed constitutional
- Restore parity did not close in this tranche:
  - fresh `restore_sameness_gate.ps1` returned `FAIL`
  - the residual is broader restore/bootstrap drift, not proof that `temporalStateShadow` itself widened authority or broke the live controller surface

## Artifacts
- Raw report:
  - `brain/_state/reports/temporal-state-shadow-tightening-20260313-061423.json`
- Signoff:
  - `docs/ME_ANNA_TEMPORAL_STATE_SHADOW_TIGHTENING_2026-03-13.md`

## Bounded Next Action
- Treat `temporal_state -> unattended_duration` as the current grounded-sensor proving frontier.
- Keep `external_consequence_state` as the next challenger only after temporal follow-through or a later arbitration pass.
- Treat restore parity as a separate residual cleanup track rather than reopening this tranche.
