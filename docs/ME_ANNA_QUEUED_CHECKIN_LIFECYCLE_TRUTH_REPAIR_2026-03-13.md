# ME-ANNA Queued Check-In Lifecycle Truth Repair (2026-03-13)

> 2026-03-26 reconciliation note:
> this document remains the historical truth repair for queue-stage lifecycle wording.
> it correctly repaired queue-state truth, but that queue-stage truth does not count as autonomous send proof.
> current canonical truth lives in `docs/ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md`.

## Decision
- `accept`

## What Was Wrong
- The long-silence check-in surface had overclaimed its stage.
- `queuedCheckinCandidate` said `queued_operator_message`, but the canonical persisted row was only in `idle_deliberation_queue` as `pending_backvoice`.
- No matching `operator_messages` row existed for that check-in.
- `recover` also drifted at the top level even though the underlying shadow data was already mostly correct.

## What Was Fixed
- The long-silence check-in lifecycle is now derived from persisted queue/message truth instead of partially stale surface fields.
- The canonical active queue row remains:
  - `queue_id = 4c5ff8ab-8128-48ef-8452-03112c520b88`
  - table: `idle_deliberation_queue`
  - `state = pending_backvoice`
  - `operator_message_id = ''`
- The normalized live state is now:
  - `deliveryState = queued_for_review`
  - `deliveryPipelineState = pending_backvoice`
  - `deliveryReadinessState = pending_review`
  - `deliveryQueueId = 4c5ff8ab-8128-48ef-8452-03112c520b88`
  - `operatorMessageId = ''`
- `deliveryReadyCheckinGate.alreadyQueued` is now truthfully `true`.
- `activeIncident` and `externalConsequenceShadow.followThroughState` now reflect internal review queue state instead of stale pre-promotion wording.
- `status` and `recover` now agree again on:
  - `decisionSameness = matched`
  - active root
  - bounded next action
  - the corrected queued-checkin lifecycle

## Boundary Preservation
- No new `operator_messages` row was created for the long-silence check-in.
- No operator message was sent.
- The two preserved blocked gate-era messages were left untouched:
  - `46524abf-067a-480e-85e7-8abb8f6d1259`
  - `e82b99e4-8945-46ba-82b6-34bf116d4986`
- Approval-request behavior was not widened.

## Live Result
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- The long-silence check-in is truthfully `queued_for_review`, not `queued_operator_message`.
- `externalConsequenceShadow` still resolves to:
  - `dominantSubgap = delivery_state_blocked_by_readiness`
  - `followThroughState = checkin_review_pending`

## Important Scope Note
- This tranche repaired lifecycle truth inside the external-consequence path.
- It did **not** change the broader global proving frontier.
- The current top-level proving owner still remains:
  - `provingTargetSensorClass = temporal_state`
  - `provingTargetSubgap = unattended_duration`

## Outcome
- Truth repair succeeded.
- Surface parity succeeded.
- External-consequence state is now truthful and internally consistent.
- The next roadmap step should be chosen from the still-current global frontier, not from the stale queued-checkin overclaim that this tranche removed.
