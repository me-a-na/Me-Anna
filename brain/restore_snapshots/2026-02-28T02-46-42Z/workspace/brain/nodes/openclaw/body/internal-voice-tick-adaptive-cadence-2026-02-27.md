---
id: openclaw/body/internal-voice-tick-adaptive-cadence-2026-02-27
title: Internal voice tick implemented with bounded adaptive cadence (animation phase)
kind: Decision
status: active
scope: project
tags: [openclaw, body, animation, scheduler, internal-voice, cadence]
created_at: 2026-02-27T00:15:30Z
updated_at: 2026-02-27T00:16:06.675Z
confidence: 0.86
sources: [tool-verification, workspace-edits]
---

# Internal voice tick implementation (2026-02-27)

Implemented first animation capstone slice for bounded online adaptation in body v1.

## What changed

- Added new plan kind `internal_voice_tick` in `brain/tools/body_v1_tick_once.py`.
- Added bounded profile-based cadence adaptation (`stabilize | monitor | green`) that updates only:
  - `heartbeat_check` due/recurrence/priority/payload bounds
  - `gate_snapshot` due/recurrence/priority bounds
- Added recurrence support for `every_2h` and helper `recurrence_label(...)`.
- Registered dispatcher route for `internal_voice_tick` in plan execution.
- Added seed default for `internal_voice_tick` in `brain/tools/body_v1_seed_plans.py`.
- Hardened seeding so `soak_window` remains paused if already paused (operator override protection).

## Documentation synced

- `docs/ANIMATION_CHECKLIST.md` (self-ping loop moved Missing -> Partial)
- `docs/BODY_V1_KICKOFF.md`
- `docs/OPERATIONS_A_TO_Z.md`
- `TASKLIST.md`

## Verification evidence

- `python -m py_compile` succeeded for:
  - `brain/tools/body_v1_tick_once.py`
  - `brain/tools/body_v1_seed_plans.py`
- Seed run reported PASS and created `internal_voice_tick` plan.
- DB verification confirmed:
  - `internal_voice_tick` is active
  - `soak_window` is still paused

## Operational constraint still active

- Commit attempt remains blocked by workspace policy (`git commands are disabled in this workspace`).
