---
kind: me_anna_curiosity_reflection_v1
mode: curiosity
title: BLOCKED: Is `HEARTBEAT_OK` now reading stale anchors instead of live gate drift?
created_at: 2026-03-08T20:22:33Z
significance: 0.95
surfaced: true
---

## BLOCKED: Is `HEARTBEAT_OK` now reading stale anchors instead of live gate drift?

BLOCKED: March 8, 2026 local controller artifacts disagree in a sharper way than before. `brain/_state/executive-state.json` was updated at 20:18:47Z and still reports `HEARTBEAT_OK`, while `brain/_state/body/handoff_...

## Questions

- Is `HEARTBEAT_OK` relying on stale gateway/soak anchors (`gateway-port-guardian-state.json` from 2026-03-07 and soak status from 2026-02-27) while ignoring March 8 gate-drift evidence?
- Were the 19:46-19:47Z `agent:main:heartbeat-monitor` failures self-inflicted monitor command/process errors, or valid detections of a separate runtime problem?
- Should structural `json_fallback` plus SQLite lock/constraint errors be heartbeat-actionable even when continuity parity still reports clean?

## Insights

- The executive heartbeat state is no longer merely stale; it is freshly green at 20:18:47Z, which suggests a criteria-blindness or stale-input problem rather than a propagation lag.
- `brain/_state/body/headvoice/context-latest.json` is still dated 2026-03-02T22:53:30Z, so advisory context appears materially behind the March 8 incident surface.
- `parity=true` is not a sufficient health verdict here because the same parity artifact also records lock and uniqueness failures.

## Suggested Commitments

- Define heartbeat evidence freshness floor: A green heartbeat should not be allowed to stand on March 7 or February 27 anchors when March 8 blocker artifacts are newer.
- Separate monitor self-errors from runtime errors: If heartbeat-monitor is generating some failures itself, later urgency classification is contaminated until those are split.

## Suggested Next Action

Run one bounded read-only probe over four files only: `brain/_state/executive-state.json`, `brain/_state/lifecycle/gateway-port-guardian-state.json`, `brain/_state/sqlite-shadow...
