# ME-ANNA Workspace Closeout-Churn Filtering

Date: 2026-03-13
Decision: `accept`
Status: `completed`

## Outcome
- The workspace follow-through was real, but it did **not** retain durable broader pressure after filtering.
- `workspaceActivityShadow` now explicitly separates closeout-like churn from meaningful remainder.
- The filtered result was:
  - `closeoutRecentCount = 7`
  - `broaderRecentCount = 1`
  - `filteredRecentArtifactCount = 0`
  - `followThroughState = filtered_closeout_noise`
  - `filteringOutcome = self_authored_proving_churn`
- The only broader remainder was the current controller patch alongside its immediate artifact chain, so workspace pressure was treated as self-authored proving churn rather than a durable live workspace frontier.

## Controller Result
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `temporal_state -> unattended_duration` remained queue-satisfied and blocked by readiness:
  - `queuedCheckinCandidate.deliveryState = queued_only`
  - `blockedBy = readiness_deferred`
  - `dueNow = true`
- After workspace filtering, both controller reads converged on the same next owner:
  - `provingTargetSensorClass = external_consequence_state`
  - selection basis: `temporal_queue_satisfaction_promoted_external_consequence_challenger`

## Meaning
- This tranche successfully taught ME-ANNA to distinguish real workspace pressure from its own closeout churn.
- `workspace_activity_state` did not need another immediate follow-through tranche after filtering.
- The next grounded-sensor frontier is now `external_consequence_state`.

## Boundaries Preserved
- No gateway restart
- No runtime/config/hardware/procurement change
- No delivery-authority widening
- No operator message send
- No awareness-boundary widening

