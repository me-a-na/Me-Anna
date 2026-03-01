---
id: openclaw/body/always-alive-reseed-internal-voice-2026-02-27
title: Always-alive reseed now includes internal_voice_tick
kind: Decision
status: active
scope: project
tags: [openclaw, body, scheduler, always-alive, internal-voice, animation]
created_at: 2026-02-27T00:32:14Z
updated_at: 2026-02-27T00:32:55.530Z
confidence: 0.85
sources: [workspace-edits, tool-verification]
---

# Always-alive reseed extension (2026-02-27)

Updated `ensure_alive_plan(...)` in `brain/tools/body_v1_tick_once.py`.

## Change

- When active queue is empty, scheduler now reseeds:
  - `heartbeat_check`
  - `internal_voice_tick`
- Function now returns write-count and call sites account for all writes in budget tracking.

## Validation

- `python -m py_compile` PASS.
- Hardening suite PASS after change:
  - `brain/_state/reports/body-v1-hardening-report-2026-02-27_003121.json`

## Docs synced

- `docs/ANIMATION_CHECKLIST.md`
- `docs/BODY_V1_KICKOFF.md`
- `docs/OPERATIONS_A_TO_Z.md`
- `TASKLIST.md`
