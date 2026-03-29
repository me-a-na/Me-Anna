# ME-ANNA Queued Check-In Lifecycle Truth Repair Checkpoint (2026-03-13)

> 2026-03-26 reconciliation note:
> this checkpoint remains historical queue-stage evidence only.
> `pending_backvoice` / `queued_for_review` here does not count as autonomous send proof.
> current canonical truth lives in `docs/ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md`.

## Baseline
- `status = PASS`
- `recover = PASS`
- `status.decisionSameness = matched`
- `recover.decisionSameness = drift`
- `status` already exposes `external_consequence_state -> delivery_state_blocked_by_readiness`
- `recover` still drops the top-level proving/root view even though its `groundedSensorProvingState` and `externalConsequenceShadow` are already correct

## Current Queue Truth
- Canonical long-silence check-in queue row:
  - `queue_id = 4c5ff8ab-8128-48ef-8452-03112c520b88`
  - table: `idle_deliberation_queue`
  - `state = pending_backvoice`
  - `operator_message_id = ''`
- No matching live `operator_messages` row exists for that check-in
- Older long-silence queue residue still exists:
  - `fefb3e17-a068-4428-acc6-9ecbec656892`

## Preserved Boundaries
- Do not create a new `operator_messages` row for the long-silence check-in
- Do not send anything
- Do not touch the preserved blocked gate-era messages:
  - `46524abf-067a-480e-85e7-8abb8f6d1259`
  - `e82b99e4-8945-46ba-82b6-34bf116d4986`
- Do not widen approval-request behavior

## Implementation Steps
1. Canonicalize queued-checkin lifecycle from persisted queue/message rows.
2. Drive `operatorReciprocity`, `externalConsequenceShadow`, and top-level proving fields from that same lifecycle.
3. Re-run `status` / `recover` and verify whether `external_consequence_state` stays on `delivery_state_blocked_by_readiness` or promotes `approval_boundary_pending`.
4. Write the raw report, signoff doc, and sync roadmap/audit only if the live target materially changes.

## Closeout
- Implementation completed.
- Canonical long-silence queue truth now resolves to:
  - `deliveryState = queued_for_review`
  - `deliveryPipelineState = pending_backvoice`
  - `deliveryReadinessState = pending_review`
  - `deliveryQueueId = 4c5ff8ab-8128-48ef-8452-03112c520b88`
  - `operatorMessageId = ''`
- `deliveryReadyCheckinGate.alreadyQueued = true`
- `activeIncident` now says the check-in is queued for internal review, not queued as an operator message.
- `externalConsequenceShadow.followThroughState = checkin_review_pending`
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `activeRoot` and bounded next action now match on both reads.
- No new `operator_messages` row was created for the long-silence check-in.
- No operator message was sent.
- Preserved blocked gate-era messages stayed untouched:
  - `46524abf-067a-480e-85e7-8abb8f6d1259`
  - `e82b99e4-8945-46ba-82b6-34bf116d4986`
- The global proving frontier did not change in this tranche; it still remains:
  - `provingTargetSensorClass = temporal_state`
  - `provingTargetSubgap = unattended_duration`
