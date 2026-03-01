---
id: openclaw/body/plan-update-verifier-guard-2026-02-27
title: Plan-update verifier envelope added for scheduler self-mod writes
kind: Decision
status: active
scope: project
tags: [openclaw, body, verifier, scheduler, plan-updates, animation]
created_at: 2026-02-27T00:53:52Z
updated_at: 2026-02-27T00:56:01.164Z
confidence: 0.88
sources: [workspace-edits, tool-verification]
---

# Plan-update verifier envelope (2026-02-27)

Implemented verifier guard on scheduler self-modifying plan updates in `body_v1_tick_once.py`.

## Added

- `validate_plan_update_item(...)`
- bounded constants for allowed IDs/recurrence/status/priority/due window
- payload patch forbidden-key guard
- soak lock guard: reject `soak_window -> active` when current status is paused

`apply_plan_updates(...)` now validates each update before `schedule_plan(...)`.
Denied updates emit explicit skip reasons prefixed with `plan_update_verifier_denied:*`.

## Validation evidence

- New hardening drill in `body_v1_hardening_report.py`:
  - `plan_update_verifier_guard`
- PASS hardening report:
  - `brain/_state/reports/body-v1-hardening-report-2026-02-27_005235.json`
- Drill verifies paused soak lock is preserved and allowed heartbeat update still applies.
