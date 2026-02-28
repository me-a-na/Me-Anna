---
id: openclaw/learning/learning-done-done-hold-semantics-fix-2026-02-28
title: Done-done pipeline now reports HOLD (not FAIL) for expected keep-shadow state
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, done-done, router]
created_at: 2026-02-28T11:52:00Z
updated_at: 2026-02-28T11:52:00Z
confidence: 0.94
sources: [tool-output, code]
promote_hint: true
---

## Problem

Scheduled done-done pipeline kept producing `FAIL` even when the system was in an expected non-ready shadow state:
- A->Z pipeline passed
- router shadow eval recommended `keep_shadow`
- done-done report failed only on router readiness checks

This created recurring red noise.

## Fix

Updated `brain/tools/learning_done_done_pipeline.py`:
- classify this state as `HOLD` (non-critical)
- `HOLD` trigger conditions:
  - `a2z_pipeline` PASS
  - `learning_compare_report` PASS
  - latest router shadow eval FAIL with recommendation `keep_shadow`
  - done-done report failures limited to router readiness (`router_shadow_eval_pass`, `router_mode_active`)
  - no other hard step failures
- return code `0` for `HOLD` to avoid false operational red alerts
- emit `holdReason=router_shadow_not_ready_keep_shadow`

## Validation

Command (cron-parity):
`python brain/tools/learning_done_done_pipeline.py --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --activate-router-if-pass --reason "manual-cron-parity-check"`

Result:
- `status: HOLD`
- `holdReason: router_shadow_not_ready_keep_shadow`

## Separate blocker status

Router-shadow readiness still not met (`coverage 0.0`, precision-lift below threshold), so true PASS remains blocked until candidate quality/coverage improves.
