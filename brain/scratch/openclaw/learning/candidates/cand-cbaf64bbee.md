---
id: openclaw/learning/candidates/cand-cbaf64bbee
title: Learning Candidate cand-cbaf64bbee
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T15:07:23.119250Z
updated_at: 2026-02-28T15:07:23.119250Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-cbaf64bbee

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `30`
- Score: `1.068`

## Stats

- successRate: `0.9`
- degradedRate: `0.1`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.1`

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

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-cbaf64bbee`
