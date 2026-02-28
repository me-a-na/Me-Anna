---
id: openclaw/learning/router-shadow-coverage-zero-root-cause-2026-02-28
title: Router-shadow coverage 0.0 root cause (incumbent preconditions fail)
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, router, done-done]
created_at: 2026-02-28T12:03:23Z
updated_at: 2026-02-28T12:03:23Z
ttl_days: 14
promote_hint: true
confidence: 0.93
sources: [tool-output, code]
---

## Situation

Done-done now reports `HOLD` (non-critical), but true PASS is still blocked by router-shadow readiness.

## Evidence snapshot (latest)

- `brain/_state/learning/router-eval/latest.json`
  - `status: FAIL`
  - `recommendation: keep_shadow`
  - `coverage: 0.0`
  - `fastpathSampleCount: 0`
  - failures include `coverage 0.0 < min 0.3` and `precision lift -0.0933 < min 0.04`
- `brain/_state/learning/gates/latest.json`
  - `status: PASS`
  - `passedCandidates: []`
  - `recommendedCandidateId: cand-ff3c733b72`
  - `incumbentRetained: true`
- `brain/_state/learning/registry.json`
  - `activeCandidateId: cand-ff3c733b72`

## Root cause

`learning_router_shadow_eval.py` only increments fastpath coverage when candidate preconditions pass (`candidate_preconditions_ok`) and task class matches trace class. For current incumbent (`cand-ff3c733b72`), historical eval preconditions fail, so `would_fastpath` is false on all traces and coverage remains 0.

Historical incumbent eval used by router:
- candidate file: `brain/_state/learning/candidates/2026-02-28/learning-candidates-2026-02-28T00-46-26.865685Z.json`
- eval file: `brain/_state/learning/evaluations/learning-evaluations-2026-02-28T00-46-26.940728Z.json`
- `evalScore: -1.2441`
- deltas: `nonForcedFallbackDelta: 0.0591`, `negativeEventDelta: 0.2909` (both violate preconditions)

## Operational implication

Current system behavior is correct for safety: stay in shadow, keep collecting evidence, and avoid fastpath activation until incumbent/candidate quality improves enough to satisfy preconditions + router thresholds.
