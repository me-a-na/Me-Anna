# ME-ANNA Grounded Sensor Arbitration Repair (2026-03-13)

## Summary

- Decision: `accept`
- The defect was not a single sensor class. It was the selector for `grounded_sensor_upgrade`.
- That selector now holds one stable proving target across fresh `status` and `recover` reads.
- No runtime, hardware, delivery, or awareness-boundary settings were changed.

## What Was Repaired

- `grounded_sensor_upgrade` no longer rephrases its proving target from whichever blind-spot label happened to surface on one nearby controller read.
- The queue entry now carries explicit target metadata:
  - `provingTargetSensorClass`
  - `provingTargetSelectionBasis`
  - `provingTargetConfidence`
- The selected target is now taken from the highest grounded sensor candidate instead of the most volatile surface-level blind-spot label.

## Result

- Fresh `status = PASS`
- Fresh `recover = PASS`
- Both now agree on the same grounded-sensor proving target:
  - `memory_state`
- The grounded-sensor queue is now stable even though surfaced blind-spot labels still differ by path:
  - `status` currently surfaces `workspace_activity_state`
  - `recover` currently surfaces `external_consequence_state`
- That split no longer drags the proving target around.

## Verification

- `python -m py_compile workspace/brain/tools/me_anna_ctl.py` passed.
- The `grounded_sensor_upgrade` queue entry now exposes the same target on both fresh reads.
- No gateway restart or runtime-floor change was needed.

## What Is Left

- Next serial grounded-sensor proof:
  - `memory_state_shadow_densification`
- After that:
  - `control-coordination-upgrade`
- Residual but separate:
  - broader restore/save parity drift still exists and remains a cleanup track of its own
