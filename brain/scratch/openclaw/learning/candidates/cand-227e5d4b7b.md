---
id: openclaw/learning/candidates/cand-227e5d4b7b
title: Learning Candidate cand-227e5d4b7b
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-01T21:07:26.731618Z
updated_at: 2026-03-01T21:07:26.731618Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-227e5d4b7b

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `133`
- Score: `1.2609`

## Stats

- successRate: `0.9699`
- degradedRate: `0.0301`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.0301`

## Preconditions

- taskClass == scheduler_ops
- verifier stack available
- rollback handle declared

## Bounded Steps

1. Load latest context and verify the task class precondition.
2. Execute only the mapped tool signature inside bounded envelope.
3. Record verifier evidence and candidate metrics.
4. Abort and rollback immediately on gate breach.

## Failure Signatures

- non_forced_fallback
- rollback_triggered
- negative_events

## Test Vectors

- [cron:9e0cece1-bffe-420b-b209-dfd795e9750e cognitive-d1-passive-stream-tick] Run D1 passive cognitive stream tick (telemetry-only, no behavior authority). Steps: 1) Execute: python
- [cron:9e0cece1-bffe-420b-b209-dfd795e9750e cognitive-d1-passive-stream-tick] Run D1 passive cognitive stream tick (telemetry-only, no behavior authority). Steps: 1) Execute: python
- [cron:9e0cece1-bffe-420b-b209-dfd795e9750e cognitive-d1-passive-stream-tick] Run D1 passive cognitive stream tick (telemetry-only, no behavior authority). Steps: 1) Execute: python

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-227e5d4b7b`
