# ME-ANNA Workspace Activity Shadow Grounding

Date: 2026-03-13  
Decision: `accept`  
Status: `completed`

## Summary
- `workspace_activity_state` is no longer a thin null surface.
- `awarenessSummary.workspaceActivityShadow` is now grounded from already-approved workspace entities only.
- `workspaceActivitySummary` and `workspaceActivityState` are now populated on both `status` and `recover`.
- The current temporal queue-only result stayed fixed:
  - queued check-in remains unsent
  - `deliveryState = queued_only`
  - `blockedBy = readiness_deferred`

## What Landed
- Added `awarenessSummary.workspaceActivityShadow`.
- Populated:
  - `awarenessSummary.workspaceActivitySummary`
  - `awarenessSummary.workspaceActivityState`
- Replaced the old thin workspace recency signal with grounded workspace scoring from:
  - approved workspace entities
  - artifact recency
  - salient workspace entity selection
  - activity kind mix
  - closeout/report churn penalty versus broader workspace pressure
- Added a real `workspace_activity_state` grounded-sensor candidate so challenger arbitration can use the grounded workspace shadow instead of a thin label.

## Live Result
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `workspaceActivityState.stateClass = mixed_workspace_pressure`
- `workspaceActivityShadow.coverageScore = 0.94`
- recent approved workspace artifacts = `5`
- stale approved workspace artifacts = `3`
- activity kinds = `controller_code`, `checkpoint_doc`, `signoff_doc`, `script`

The workspace signal is now explicit and honest: it is not just vague file recency, but it is also not pure broader workspace pressure. It is mixed:
- current closeout/report churn is real
- active controller code activity is also real

## Challenger Outcome
The primary grounded-sensor proving target did **not** change:
- `temporal_state -> unattended_duration`

But `workspace_activity_state` is now a real challenger on both controller paths:
- `status` challengers: `workspace_activity_state`, `local_runtime_state`
- `recover` challengers: `workspace_activity_state`, `external_consequence_state`

So this tranche closed with:
- `workspace_activity_state` grounded as a valid challenger
- `temporal_state` still retained as the stable primary target

## Boundaries Preserved
- No gateway restart
- No runtime/config/hardware/procurement change
- No operator message send
- No delivery-authority widening
- No awareness-boundary widening

## Verification
- `python -m py_compile` for [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) passed
- `status` passed
- `recover` passed
- restore parity was not reopened in this tranche

## Next
The roadmap does not move to a new proving target yet. The next bounded step stays:
- `temporal_state -> unattended_duration`

If later controller reads materially overturn that ordering, `workspace_activity_state` is now grounded enough to compete honestly as the next challenger.
