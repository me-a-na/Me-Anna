---
id: scratch/openclaw/autonomy/cognitive-d3-micro-action-gate-2026-03-02
title: Cognitive D3 micro-action gate implementation
kind: Scratch
status: active
scope: openclaw
tags: [openclaw, autonomy, cognitive, d3, micro-action]
created_at: 2026-03-02T11:05:00Z
updated_at: 2026-03-02T11:05:00Z
ttl_days: 21
promote_hint: true
confidence: 0.78
sources: [assistant, repo]
---

# Summary

Implemented a bounded D3 micro-action gate inside `brain/tools/body_v1_tick_once.py` (`plan_internal_voice_tick`).

## Behavior

When `internal_voice_tick` runs, it now:
1. Computes a bounded confidence score from fallback/mismatch/critical/headvoice signals.
2. Checks staleness of latest `integrity_check` run from `plan_runs`.
3. If eligible (PASS profile + no critical + confidence above floor + stale integrity run), emits one plan update:
   - `plan_id=integrity_check`
   - `due_at=now`
   - `recurrence=once`
   - `priority=140`

This keeps action low-risk/read-only and verifier-gated via existing `plan_update` envelope.

## Config defaults added

`internal_voice_tick` payload defaults now include:
- `d3MicroActionEnabled: true`
- `d3MicroActionMinConfidence: 0.92`
- `d3MicroActionIntegrityStaleMinutes: 360`

Updated in:
- `brain/tools/body_v1_tick_once.py` (runtime default plan defs)
- `brain/tools/body_v1_seed_plans.py` (seed defaults)

## Validation

- `python -m py_compile` passed for touched tool files.
- Dry-run probe:
  - command: `python brain/tools/body_v1_tick_once.py --workspace "C:\OpenClaw Brain FastLane\workspace" --plan-id internal_voice_tick --dry-run`
  - observed gate fields in output (`run.result.d3MicroAction`), with non-execution reason in WARN profile (`run_status_not_pass:warn`).

## Follow-up

Need live high-confidence window evidence (executed=true) plus rollback-path proof artifact to close D3 acceptance.
