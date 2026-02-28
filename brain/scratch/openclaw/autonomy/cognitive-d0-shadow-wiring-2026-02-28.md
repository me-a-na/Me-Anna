---
id: openclaw/autonomy/cognitive-d0-shadow-wiring-2026-02-28
title: Cognitive loop D0 schema + shadow writer cycle wired
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, cognitive-loop, d0]
created_at: 2026-02-28T12:42:00Z
updated_at: 2026-02-28T12:42:00Z
confidence: 0.95
sources: [tool-output, code]
promote_hint: true
---

## Summary

Implemented D0 (schema + no-op writer cycle) for persistent cognitive loop.

## Changes

- Added `brain/tools/cognitive_d0_tick.py`.
  - Creates/updates:
    - `brain/_state/body/cognitive-core.json`
    - `brain/_state/body/cognitive-open-loops.json`
    - `brain/_state/body/cognitive-feedback.jsonl`
    - `brain/_state/body/cognitive-stream.jsonl`
    - `brain/_state/body/cognitive-latest.md`
  - Appends one shadow stream entry and one feedback entry per tick.
  - Keeps `mutationAllowance=none` (journaling only).

- Added scheduler job:
  - cron id: `9e0cece1-bffe-420b-b209-dfd795e9750e`
  - name: `cognitive-d0-shadow-tick`
  - cadence: every 5 minutes
  - session target: isolated
  - delivery: none

- Updated docs/task tracking:
  - `docs/PERSISTENT_COGNITIVE_LOOP_PLAN.md`
  - `TASKLIST.md` (D0 marked complete)

## Validation

- `python -m py_compile brain/tools/cognitive_d0_tick.py` → PASS
- `python brain/tools/cognitive_d0_tick.py --workspace "C:\OpenClaw Brain FastLane\workspace"` → PASS
- Cron forced run (`9e0cece1...`) → status ok
- Runlog written: `brain/_state/body/cognitive-d0-runlog.jsonl`

## Safety

- No gateway lifecycle/config changes.
- No mutation authority added.
- Shadow/journaling only.
