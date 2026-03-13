# ME-ANNA Temporal Queue Satisfaction Demotion and Workspace Selection

Date: 2026-03-13  
Decision: `accept`  
Status: `completed`

## Summary
- `temporal_state -> unattended_duration` is now treated as satisfied at the chosen `queue_only` boundary.
- The queued long-silence check-in remains present, due now, unsent, and blocked by readiness.
- `workspace_activity_state` is now the explicit next grounded-sensor owner on both controller reads.
- The bounded workspace sub-gap is `closeout_churn_filtering`.

## Baseline Mismatch
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- temporal still owned the primary grounded-sensor slot even though its follow-through was already correct:
  - `temporalStateShadow.followThroughState = queued_blocked_by_readiness`
  - `temporalStateShadow.dueNow = true`
  - `queuedCheckinCandidate.deliveryState = queued_only`
  - `queuedCheckinCandidate.blockedBy = readiness_deferred`
- `workspace_activity_state` was already grounded and present as the strongest next challenger:
  - `workspaceActivityState.stateClass = mixed_workspace_pressure`
  - `workspaceActivityShadow.coverageScore = 0.78`

## What Changed
- Demoted `temporal_state -> unattended_duration` from active proving ownership when queue-only satisfaction is already true and no stronger temporal sub-gap is active.
- Preserved temporal as:
  - known
  - grounded
  - queued
  - unsent
- Promoted the next grounded-sensor owner from existing challengers.
- Classified the workspace follow-through using the already-grounded workspace shadow:
  - selected sub-gap: `closeout_churn_filtering`
- Restored a small legacy payload mirror so `groundedSensorProvingState` now matches the queue owner on both `status` and `recover`.

## Outcome
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- both reads now converge on:
  - `provingTargetSensorClass = workspace_activity_state`
  - `provingTargetSubgap = closeout_churn_filtering`
- both reads still keep the temporal queue-only result intact:
  - `queuedCheckinCandidate.questionKey = operator-long-silence-checkin`
  - `deliveryState = queued_only`
  - `blockedBy = readiness_deferred`
  - `dueNow = true`

This means temporal unattended-duration is no longer being treated as an unresolved blind spot. It is handled correctly inside the current authority boundary, so workspace activity now gets the proving slot.

## Why Workspace Won
The grounded workspace shadow now reflects real approved workspace pressure, but that pressure is still mostly closeout-oriented:
- recent approved workspace artifacts = `8`
- stale approved workspace artifacts = `0`
- activity kinds = `controller_code`, `checkpoint_doc`, `signoff_doc`, `script`
- `workspaceActivityState.stateClass = mixed_workspace_pressure`

That is enough to beat a temporal blind spot that is already queue-satisfied, but not enough to classify as broad general workspace pressure. So the bounded next workspace target is `closeout_churn_filtering`, not `broader_workspace_pressure`.

## Boundaries Preserved
- No operator message was sent
- No delivery-authority widening occurred
- No gateway restart occurred
- No runtime/config/hardware/procurement change occurred
- No new awareness boundary was introduced

## Verification
- `python -m py_compile` for [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) passed
- [restore_sameness_gate.ps1](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/restore_sameness_gate.ps1) returned `PASS`
- `status` returned `PASS`
- `recover` returned `PASS`

## Next
- Keep the queued long-silence check-in unsent while readiness remains deferred.
- Treat `workspace_activity_state -> closeout_churn_filtering` as the next bounded grounded-sensor follow-through.
- Leave `external_consequence_state` as a challenger only; it did not beat workspace on both controller paths after temporal was demoted.
