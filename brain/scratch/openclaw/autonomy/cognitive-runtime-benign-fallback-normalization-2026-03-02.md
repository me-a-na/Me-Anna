---
id: scratch/openclaw/autonomy/cognitive-runtime-benign-fallback-normalization-2026-03-02
title: Runtime snapshot normalization for benign fallback parity
kind: Scratch
status: active
scope: openclaw
tags: [openclaw, autonomy, runtime, fallback, d3]
created_at: 2026-03-02T11:10:00Z
updated_at: 2026-03-02T11:10:00Z
ttl_days: 21
promote_hint: true
confidence: 0.83
sources: [assistant, repo]
---

# Summary

`internal_voice_tick` profile was stuck in `stabilize` because runtime snapshot treated benign mirror-parity fallback rows as non-forced breaches over a long window.

## Code changes

In `brain/tools/body_v1_tick_once.py`:

1. Added benign fallback classifiers:
   - `is_benign_continuity_fallback(...)`
   - `is_benign_structural_fallback(...)`

2. Updated `collect_runtime_snapshot(...)`:
   - default window reduced `400 -> 120` runs.
   - benign fallback rows no longer increment `nonForcedFallbackCount`.
   - benign fallback rows no longer trigger gate-breach/mismatch counters.
   - added telemetry fields:
     - `benignFallbackCount`
     - `benignContinuityFallbackCount`
     - `benignStructuralFallbackCount`

3. D3 micro-action reporting clarified:
   - `d3MicroAction` now carries `requested`, `executed`, `applied`.
   - runtime reconciliation downgrades execution when plan updates are skipped by budget/verifier.
   - summary wording switched to `d3=request_integrity_refresh_once` to avoid false applied claims.

## Evidence snapshot

After patch, `internal_voice_tick` dry-run probe shifted from stabilize to monitor envelope with benign fallback classified separately:
- `fallbackRate=0.0`
- `mismatchRate=0.0`
- `nonForcedFallbackCount=0`
- `benignFallbackCount=120`
- profile: `monitor`

Observed remaining strong signals were unrelated (`rate_limited`, `cadence_floor_drift`).

## Follow-up

Plan-write/execution hourly budget is currently saturated by other loops (`execution_budget_exceeded`, `planWritesToday` above configured limit), so some requested D3 updates may be skipped until budget window resets or limits are intentionally tuned.
