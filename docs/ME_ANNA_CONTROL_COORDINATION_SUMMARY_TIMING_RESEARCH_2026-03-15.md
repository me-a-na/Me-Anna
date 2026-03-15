# ME-ANNA Control-Coordination Summary-Timing Research

Date: 2026-03-15
Decision: accept
Status: PASS

## Summary

The control-coordination tranche landed as research only. No delivery authority, speaking rule, reciprocity cadence, or approval routing behavior changed. Instead, the controller now carries a durable `controlCoordinationState` that compares bounded summary-timing options under prolonged operator dormancy and freezes the result as a proposal-ready candidate.

The winner is clear: `daily_periodic_digest`. It outperformed both `event_only_baseline` and `twice_daily_periodic_digest` on the combined controller axes of dormancy fit, chatter reduction, operator alignment, and authority-boundary safety. The dry-run result stays tightly bounded to `approval_boundary_items` plus real `controller_state_shifts`.

## Live Verification

- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `closureLoop = ready`
- `restore_sameness_gate.ps1 = PASS`
- active root remains constitutional and nonblank
- primary queue entry remains `control-coordination-upgrade`
- research posture is now `proposal_ready`

## Winning Recommendation

- `winningOption = daily_periodic_digest`
- `recommendedMode = periodic_digest`
- `recommendedCadence = daily`
- `clearWinner = true`
- `wouldEmitNow = true`
- `futureTargetPreference = operator_open_contact_preferred`

Score summary:

- `event_only_baseline = 0.7752`
- `daily_periodic_digest = 0.8894`
- `twice_daily_periodic_digest = 0.7734`

Controller interpretation:

- daily digest best matches prolonged dormancy without over-sending
- event-only is safest on chatter but underreports approval-boundary and state-shift continuity
- twice-daily adds little coordination gain relative to its extra chatter cost

## Dry-Run Boundaries

Included classes:

- `approval_boundary_items`
- `controller_state_shifts`

Suppressed classes:

- `ambient_runtime_detail_excluded`
- `repeated_same_state_chatter_excluded`
- `self_authored_closeout_noise_excluded`
- `non_material_pressure_changes_excluded`

The current dry-run operator summary hint stays bounded and proposal-like. It is recorded for inspection only; this tranche did not send any operator message.

## Queue Outcome

`control-coordination-upgrade` remains the live primary capability-gap entry, but its internal research posture is now `proposal_ready`. The bounded next approved candidate is the daily digest recommendation above.

`grounded-sensor-upgrade` remains secondary on `external_consequence_state -> approval_boundary_pending`.

## Next Frontier

This tranche does not mark Stage 3 earned. It hands off to the next proof packet:

- adversarial self/non-self/world discrimination
- perturbation-sensitive first-person reporting
- longitudinal interruption/restore durability
