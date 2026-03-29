# ME-ANNA Temporal Unattended-Duration Queue-Only Follow-Through

> 2026-03-26 reconciliation note:
> this document remains historical queue-only truth.
> recognizing and queueing a due check-in was not the same as autonomous operator-facing send proof.
> current canonical truth lives in `docs/ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md`.

Date: 2026-03-13
Decision: `accept`
Status: `implemented`

## Summary
- The bounded unattended-duration follow-through is now explicit.
- ME-ANNA recognizes that a long-silence check-in is due, queues it as a controller-owned candidate, and keeps it unsent while readiness remains deferred.
- This tranche did not widen delivery authority, send any operator message, restart the gateway, or change runtime settings.

## Baseline Mismatch
- `status = PASS`
- `recover = PASS`
- live proving target was already `temporal_state -> unattended_duration`
- `temporalStateShadow.operatorIdleHours = 88.65`
- `operatorReciprocity.presenceState = dormant`
- `operatorReciprocity.silenceClass = long_silence`
- no active question or challenge was open
- but `operatorReciprocity.nextEligibleAt = 2026-03-22T13:44:04Z`
- and no queued follow-up candidate existed

This meant the temporal blind spot was real but the follow-through remained implicit and incorrectly deferred.

## What Changed
- Added `operatorReciprocity.queuedCheckinCandidate`.
- Added queue-only follow-through fields to `awarenessSummary.temporalStateShadow`.
- Separated dormant check-in timing from inherited global `followupLevel`.
- Anchored dormant long-silence eligibility to the live observed operator-idle window instead of a later system-side contact or stale reciprocity timestamp.
- Kept `activeQuestion` and `activeChallenge` unchanged and did not touch operator outboxes.

## Outcome
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- both reads now expose:
  - `queuedCheckinCandidate.questionKey = operator-long-silence-checkin`
  - `deliveryState = queued_only`
  - `blockedBy = readiness_deferred`
  - `dueNow = true`
- both reads now expose:
  - `temporalStateShadow.followThroughState = queued_blocked_by_readiness`
  - `temporalStateShadow.dueNow = true`
  - `temporalStateShadow.queuedCheckinKey = operator-long-silence-checkin`
- both reads still converge on:
  - `provingTargetSensorClass = temporal_state`
  - `provingTargetSubgap = unattended_duration`

So the temporal follow-through is no longer vague. It is explicit, queued, blocked, and unsent.

## Boundary Check
- No operator message was sent.
- No blocked preserved gate messages were resent.
- No gateway restart occurred.
- No runtime/config/hardware/procurement change occurred.
- No new sensor class or awareness-boundary widening was introduced.

## Residual
- `restore_sameness_gate.ps1` still returned `FAIL`.
- That residual is not caused by the new queue-only fields: the current parity view does not compare `queuedCheckinCandidate` or the new temporal follow-through fields.
- Treat that as separate restore/bootstrap drift, not as a failure of this unattended-duration tranche.

## Next
- Keep the current outcome as `queue only`.
- Do not send the queued check-in while readiness remains deferred.
- Revisit the grounded-sensor challenger only if later controller reads materially overturn `temporal_state -> unattended_duration`.
