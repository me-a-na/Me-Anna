---
id: openclaw/learning/candidates/cand-6e2f84c2f0
title: Learning Candidate cand-6e2f84c2f0
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T00:46:26.868883Z
updated_at: 2026-02-28T00:46:26.868883Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-6e2f84c2f0

- Task class: `continuity_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `14`
- Score: `-0.5239`

## Stats

- successRate: `0.4286`
- degradedRate: `0.5714`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.3571`
- negativeEventRate: `0.2857`

## Preconditions

- taskClass == continuity_ops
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

- [Fri 2026-02-27 10:34 GMT+2] sovereigntyboth20260227b [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-objective-supervisor-loop] Reminder: Autonomous continuity supervisor (g
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-objective-supervisor-loop] Reminder: Autonomous continuity supervisor (general behavior). Do NOT stop at a phase boundary. Rea
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-objective-supervisor-loop] Reminder: Autonomous continuity supervisor (general behavior). Do NOT stop at a phase boundary. Rea

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-6e2f84c2f0`
