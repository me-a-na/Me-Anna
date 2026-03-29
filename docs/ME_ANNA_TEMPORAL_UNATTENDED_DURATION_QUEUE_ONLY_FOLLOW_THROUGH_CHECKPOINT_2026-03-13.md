# ME-ANNA Temporal Unattended-Duration Queue-Only Follow-Through Checkpoint

> 2026-03-26 reconciliation note:
> this checkpoint remains historical queue-only evidence.
> unsent queued state here does not count as autonomous delivery proof.
> current canonical truth lives in `docs/ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md`.

Date: 2026-03-13
Status: `completed_with_residual_parity_drift`
Decision: `accept`

## Baseline
- `status = PASS`
- `recover = PASS`
- active root on both reads:
  - `How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?`
- current proving target before edits:
  - `provingTargetSensorClass = temporal_state`
  - `provingTargetSubgap = unattended_duration`
- initial mismatch:
  - `temporalStateShadow.operatorIdleHours = 88.65`
  - `operatorReciprocity.presenceState = dormant`
  - `operatorReciprocity.silenceClass = long_silence`
  - no active question or challenge
  - `operatorReciprocity.followupLevel = 1`
  - `operatorReciprocity.nextEligibleAt = 2026-03-22T13:44:04Z`
  - no queued follow-up candidate

## Implementation Log
1. Added `queuedCheckinCandidate` to the normalized operator reciprocity state and default runtime surfaces.
2. Added queue-only follow-through fields to `awarenessSummary.temporalStateShadow`.
3. Separated dormant unattended-duration eligibility from inherited global `followupLevel`.
4. First repair reduced the horizon but still anchored to stale/system-side contact timing.
5. Final repair anchored dormant check-in eligibility to the live observed operator-idle window first, with stale reciprocity timestamps only as fallback.

## Verification
- `python -m py_compile ...\\me_anna_ctl.py` -> `PASS`
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- both reads now show:
  - `operatorReciprocity.summary = Operator silence is prolonged; a bounded check-in is queued but blocked by readiness.`
  - `queuedCheckinCandidate.questionKey = operator-long-silence-checkin`
  - `deliveryState = queued_only`
  - `blockedBy = readiness_deferred`
  - `dueNow = true`
  - `temporalStateShadow.followThroughState = queued_blocked_by_readiness`
  - `temporalStateShadow.dueNow = true`
  - `provingTargetSensorClass = temporal_state`
  - `provingTargetSubgap = unattended_duration`

## Boundary Check
- `activeQuestion` unchanged
- `activeChallenge` unchanged
- no gateway restart
- no runtime/config/hardware/procurement change
- no operator outbox send/unblock

## Residual
- `restore_sameness_gate.ps1` still returned `FAIL`.
- This is not attributable to the new queue-only fields because the current parity view does not compare `queuedCheckinCandidate` or the new temporal follow-through fields.
- Treat that as separate restore/bootstrap drift.

## Artifacts
- Report:
  - `workspace/brain/_state/reports/temporal-unattended-duration-queue-only-follow-through-20260313-133234.json`
- Signoff:
  - `workspace/docs/ME_ANNA_TEMPORAL_UNATTENDED_DURATION_QUEUE_ONLY_FOLLOW_THROUGH_2026-03-13.md`

## Resume Rule
- Keep `Queue only` in force.
- Do not send the queued long-silence check-in while readiness remains deferred.
- Only revisit the next grounded-sensor challenger if later controller reads materially overturn `temporal_state -> unattended_duration`.
