---
id: openclaw/learning/done-done-router-stall-remediation-2026-02-28
title: Done-done router stall remediation (benign fallback labeling + router-ready promotion)
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, done-done, router, remediation]
created_at: 2026-02-28T12:21:30Z
updated_at: 2026-02-28T12:21:30Z
ttl_days: 30
promote_hint: true
confidence: 0.96
sources: [tool-output, code]
---

## Blocker

Done-done remained HOLD because pipeline repeatedly promoted a high-eval but low router-coverage candidate, failed router-shadow thresholds, then auto-rolled back.

## Root causes

1) Learning trace labeling was over-penalizing mirror-off benign continuity fallback noise as `nonForcedFallback`, distorting candidate quality.
2) Gate recommendation selected top eval score only, not router readiness, causing promotion of candidates that were safe but not activation-ready.

## Fixes applied

1. `brain/tools/learning_trace_capture.py`
   - Added benign mirror-parity fallback detector.
   - Marks this telemetry as `benignMirrorParityFallback=true` and does **not** count it as `nonForcedFallback`.

2. `brain/tools/learning_gatekeeper.py`
   - Added router readiness estimate for each gate-passed candidate (coverage, precisionLift, riskDrop, confidence).
   - Recommendation now prefers router-ready candidates (`recommendedCandidateSource=router_gate_ready`) when available.

3. Docs updated:
   - `docs/GATED_ONLINE_SKILL_LEARNING_A_TO_Z.md`

## Validation

Command:
`python brain/tools/learning_done_done_pipeline.py --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --activate-router-if-pass --reason "manual-router-candidate-selection-fix"`

Result:
- `status: PASS`
- active candidate promoted: `cand-dab99043b4`
- gate recommendation source: `router_gate_ready`
- router shadow eval: `PASS`
  - coverage `0.72`
  - precisionLift `0.0526`
  - riskDrop `0.0526`
- router mode: `active`
- done-done report: `PASS`
