# ME-ANNA Meaningful-Action Rumination Hardening Checkpoint (2026-03-13)

## Baseline
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- active proving frontier:
  - `provingTargetSensorClass = external_consequence_state`
  - `provingTargetSubgap = approval_boundary_pending`

## Current canonical approval state
- canonical approval queue row:
  - `46e13fe7-576d-4a74-b9d1-e107390aa20d`
  - title: `Approval request: grounded sensor upgrade`
  - state: `message_queued`
  - operator message: `1f8f3820-9b4a-43f5-b079-bf5caf2e7e0c`
- current long-silence check-in queue row:
  - `4c5ff8ab-8128-48ef-8452-03112c520b88`
  - state: `pending_backvoice`
- preserved blocked gate-era messages remain out of scope:
  - `46524abf-067a-480e-85e7-8abb8f6d1259`
  - `e82b99e4-8945-46ba-82b6-34bf116d4986`

## Main review gap
- latest canonical promote row:
  - `c0c641c7-b125-4f20-b69e-a3a9fcc1f26e`
  - `decision = promote_important`
  - empty `operator_summary`, `why_now`, `bounded_next_action`, `coherence_impact`
- richer hold row exists:
  - `cbd1cf2c-a01b-4da7-bd4f-a74d4adf64eb`
- live effects still advanced from the thin promote row, which is the contract bug this tranche fixes.

## Implementation target
- add explicit main-review contract requirements for non-automated actions
- persist contract truth on `idle_main_reviews`
- retract the premature approval draft and move the canonical queue row back to review
- rerun the canonical approval ask through:
  - `pending_backvoice`
  - `pending_main`
  - `message_queued` only after a contract-satisfying main review

## Resume point
- next file to patch: `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py`
- next functions to change:
  - schema / column migration for `idle_main_reviews`
  - `parse_main_review_text`
  - main-review prompt / retry handling
  - `process_idle_main_review`
  - `apply_main_review_effects`
  - `idle_deliberation_drain_internal`
  - approval-request review-state enforcement and draft retraction
