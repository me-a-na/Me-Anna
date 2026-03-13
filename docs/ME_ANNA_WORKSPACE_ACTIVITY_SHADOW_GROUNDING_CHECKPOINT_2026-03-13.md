# ME-ANNA Workspace Activity Shadow Grounding Checkpoint

Date: 2026-03-13
Status: `completed`
Decision: `accept`

## Baseline
- `status = PASS`
- `recover = PASS`
- active root on both reads:
  - `How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?`
- queue summary on both reads:
  - `Capability-gap queue is active with 4 tracked proposal(s). Primary proving target: grounded sensor upgrade.`

## Current Split
- `status` currently surfaces:
  - `workspace_activity_state`
  - `external_consequence_state`
- `recover` does not currently elevate `workspace_activity_state`
- `workspaceActivitySummary = null`
- `workspaceActivityState = null`
- `externalConsequenceShadow` is already populated and grounded

## Approved Workspace Evidence Already Available
- `approvedLocalHostState.workspaceEntities` currently contains `8` approved workspace entities.
- The visible workspace signal is mostly recent closeout/report churn:
  - temporal unattended-duration signoff/checkpoint/report artifacts
  - `me_anna_ctl.py`
  - older roadmap/audit docs as stale evidence

## Locked Scope
- This tranche stays on `workspace_activity_state_shadow_grounding`.
- It must use only already-approved workspace-local evidence.
- No new workspace globs, no new filesystem scans, no awareness-boundary widening.
- Preserve the existing queue-only unattended-duration result exactly as-is.
- Do not touch delivery authority, outboxes, gateway, or runtime floor.

## Implementation Boundary
- Add `awarenessSummary.workspaceActivityShadow`.
- Populate `workspaceActivitySummary` and `workspaceActivityState` from that shadow.
- Recompute `workspace_activity_state` from grounded workspace evidence instead of thin recent-artifact count.
- Re-run challenger arbitration once after grounding.

## Closeout
- `awarenessSummary.workspaceActivityShadow` is live on both `status` and `recover`.
- `workspaceActivitySummary` is no longer `null`.
- `workspaceActivityState` is now populated and currently classifies as `mixed_workspace_pressure`.
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`

## Outcome
- `temporal_state -> unattended_duration` remains the stable primary grounded-sensor proving target.
- `workspace_activity_state` is now a real grounded challenger on both controller paths instead of a thin recency-only label.
- The queue-only unattended-duration boundary stayed intact:
  - queued check-in remains unsent
  - `deliveryState = queued_only`
  - `blockedBy = readiness_deferred`

## Artifact Chain
- Raw report:
  - `brain\_state\reports\workspace-activity-shadow-grounding-20260313-135912.json`
- Signoff:
  - `docs\ME_ANNA_WORKSPACE_ACTIVITY_SHADOW_GROUNDING_2026-03-13.md`
