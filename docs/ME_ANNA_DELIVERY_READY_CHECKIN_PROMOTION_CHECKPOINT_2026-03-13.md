# ME-ANNA Delivery-Ready Check-In Promotion Checkpoint (2026-03-13)

## Baseline
- `status = PASS`
- `recover = PASS`
- `status.decisionSameness = matched`
- `recover.decisionSameness = drift`
- Locked tranche boundary:
  - `Delivery-ready`
  - `Check-in only`
  - preserved blocked gate-era messages remain untouched

## Live Split Before Patch
- `status.groundedSensorProvingState.sensorClass = external_consequence_state`
- `status.groundedSensorProvingState.subgap = delivery_state_blocked_by_readiness`
- `status.provingTargetSensorClass = external_consequence_state`
- `status.provingTargetSubgap = delivery_state_blocked_by_readiness`
- `recover.groundedSensorProvingState.sensorClass = ""`
- `recover.groundedSensorProvingState.subgap = ""`
- `recover.provingTargetSensorClass = ""`
- `recover.provingTargetSubgap = ""`
- `recover` already carries the correct `externalConsequenceShadow`; only the top-level proving surface is stale.

## External Consequence State
- `externalConsequenceShadow.activeEffectClasses = [delivery_state, approval_boundary]`
- `externalConsequenceShadow.deliveryPendingCount = 2`
- `externalConsequenceShadow.readinessState = deferred`
- `externalConsequenceShadow.approvalBoundaryState = pending`
- `externalConsequenceShadow.dominantSubgap = delivery_state_blocked_by_readiness`
- `externalConsequenceShadow.subgapScores.delivery_state_blocked_by_readiness = 0.92`
- `externalConsequenceShadow.subgapScores.approval_boundary_pending = 0.60`

## Queued Check-In
- `questionKey = operator-long-silence-checkin`
- `initiativeClass = checkin`
- `reasonClass = unattended_duration`
- `deliveryState = queued_only`
- `blockedBy = readiness_deferred`
- `dueNow = true`
- `openedAt = 2026-03-12T11:18:45Z` on `status`
- `openedAt = 2026-03-12T11:18:47Z` on `recover`

## Message Readiness and Preserved History
- `status.messageReadiness.state = deferred`
- `recover.messageReadiness.state = inactive`
- both resolution states still say `outcome = deferred`
- preserved blocked pending messages stay out of scope:
  - `46524abf-067a-480e-85e7-8abb8f6d1259`
  - `e82b99e4-8945-46ba-82b6-34bf116d4986`

## Implementation Target
1. Repair `recover` so it surfaces the same external-consequence proving state as `status`.
2. Add a narrow delivery-readiness evaluator for `operator-long-silence-checkin` only.
3. Promote that queued check-in into the existing reciprocity queue path if the narrow gate passes.
4. Do not reopen, unblock, or queue the preserved gate-era messages.

## Verification Target
- `status` and `recover` must both expose:
  - `groundedSensorProvingState.sensorClass = external_consequence_state`
  - `groundedSensorProvingState.subgap = delivery_state_blocked_by_readiness`
- acceptable delivery result:
  - queued long-silence check-in is queued exactly once through the existing reciprocity queue path
  - or it remains unsent with an explicit blocked reason
- preserved blocked messages remain pending history only

## Outcome
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- both reads now expose:
  - `groundedSensorProvingState.sensorClass = external_consequence_state`
  - `groundedSensorProvingState.subgap = delivery_state_blocked_by_readiness`
- the queued long-silence check-in was promoted through the existing reciprocity queue:
  - `deliveryState = queued_operator_message`
  - `deliveryReadinessState = queued`
  - `deliveryQueueId = 4c5ff8ab-8128-48ef-8452-03112c520b88`
  - `lastQueuedAt = 2026-03-13T14:40:14Z`
- preserved blocked gate-era messages remained untouched:
  - `46524abf-067a-480e-85e7-8abb8f6d1259`
  - `e82b99e4-8945-46ba-82b6-34bf116d4986`

## Closeout
- The recover/status proving-surface split is repaired.
- The delivery-ready promotion stayed `check-in only`.
- The older follow-up-level-1 check-in queue item remains historical queue evidence, not a duplicate of the newly promoted follow-up-level-0 check-in.
