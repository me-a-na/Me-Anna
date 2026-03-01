---
id: openclaw/learning/candidates/cand-ce6fb0104f
title: Learning Candidate cand-ce6fb0104f
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T23:06:27.369231Z
updated_at: 2026-02-27T23:06:27.369231Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-ce6fb0104f

- Task class: `sqlite_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `16`
- Score: `0.494`

## Stats

- successRate: `0.75`
- degradedRate: `0.25`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.125`
- negativeEventRate: `0.1875`

## Preconditions

- taskClass == sqlite_ops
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

- sqlite sovereignty drill freshsovereignty20260227: reply only ok and use no tools
- sqlite sovereignty drill freshsovereignty20260227: reply only ok and use no tools
- sqlite sovereignty drill freshsovereignty20260227: reply only ok and use no tools

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-ce6fb0104f`
