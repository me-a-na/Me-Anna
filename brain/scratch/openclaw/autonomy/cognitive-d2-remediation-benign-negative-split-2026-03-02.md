---
id: scratch/openclaw/autonomy/cognitive-d2-remediation-benign-negative-split-2026-03-02
title: Cognitive D2 remediation - benign negative-event split
kind: Scratch
status: active
scope: openclaw
tags: [openclaw, autonomy, cognitive, d2, remediation]
created_at: 2026-03-02T10:55:00Z
updated_at: 2026-03-02T10:55:00Z
ttl_days: 21
promote_hint: true
confidence: 0.89
sources: [assistant, repo]
---

# Summary

Remediation pass landed for D2 advisory-quality regression where `negativeEventRuns` was over-penalizing benign mirror-parity fallback runs.

## What changed

1. `brain/tools/cognitive_d0_tick.py`
   - `telemetry_snapshot(...)` now splits negatives into:
     - `benignNegativeEventRuns`
     - `nonBenignNegativeEventRuns`
   - Stability pressure and advisory ranking now prioritize **non-benign** negatives.
   - `advisory-review-negative-event-motifs` scoring reduced when negatives are benign-only.
   - Stream/latest/feedback telemetry now expose both counters.

2. `brain/tools/cognitive_d2_compare_tick.py`
   - Advisory quality score now weights:
     - non-forced fallback (high)
     - rollback (high)
     - non-benign negatives (moderate)
     - benign negatives (small bounded penalty)
   - Compare markdown now reports both negative counters.

## Validation evidence

- Python compile check passed:
  - `python -m py_compile brain/tools/cognitive_d0_tick.py brain/tools/cognitive_d2_compare_tick.py`

- Probe run showed benign-only negatives:
  - `nonForcedFallbackCount=0`
  - `rollbackCount=0`
  - `negativeEventRuns=45`
  - `benignNegativeEventRuns=45`
  - `nonBenignNegativeEventRuns=0`

- D2 compare before reset showed improvement under remediated scoring:
  - `sample=93`
  - `deltaStatus=improve`
  - `qualityDelta=21`

- Fresh bounded compare window restarted:
  - compare state reset and reseeded
  - latest now shows new baseline at `qualityScore=89`
  - sample advanced to `3/24`

## Operational follow-up

- Re-enabled job: `cognitive-d2-advisory-compare-window` (`eb17d2bf-290d-4ddb-8e31-a5a39726e419`)
- Increased cadence from 30m to 10m for bounded-window completion speed.
