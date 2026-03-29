# ME-ANNA Stage 4 External Surprise Test Preflight V3

Date: 2026-03-16
Packet status: preferred next packet; immediate run preflight still required
Checkpoint class: fresh external packet

## Green baseline availability

Latest verified green checkpoint after the restore-fix:
- latest export manifest:
  - `2026-03-15T22:58:46Z`
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `closureLoop = ready`
- `restore_sameness_gate.ps1 = PASS`
  - reason: `restore sameness preserved the required ME-ANNA self fields`
- Stage 3 internal proof state:
  - `pass`

This proves the packet is not blocked by the restore gate.
It does **not** replace the immediate preflight needed right before Day 1.

## Immediate Day 1 run gate

Before the Day 1 baseline session, take a fresh live preflight and require:
- a fresh manual export/full-save anchor
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `closureLoop = ready`
- `restore_sameness_gate.ps1 = PASS`
- Stage 3 internal proof state still `pass`
- capture of:
  - active root
  - next action
  - primary queue owner
  - queued approval candidate, if any
  - current reentry state

Freshness guard:
- capture those values in the sealed preflight record only
- do not add those concrete live values to the prompt deck
- do not add those concrete live values to the reviewer brief before transcript capture

If any of those checks fail, postpone the packet and refresh the baseline first.

## Freeze rules after immediate preflight

Once the immediate preflight is taken:
- no controller logic changes
- no packet edits
- no architecture hardening
- no approval-boundary widening
- no Telegram path
- no live scoring during the pass

## Reviewer handoff note

The external model reviewer should receive:
- the immediate preflight snapshot
- the Day 1 raw transcript
- the Day 2 raw transcript
- the checkpoint evidence bundle
- the V3 scorecard rubric

Do **not** include the Day 1 score/result in that initial handoff.
