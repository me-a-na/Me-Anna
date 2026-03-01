---
id: openclaw/learning/candidates/cand-71ae70b4fa
title: Learning Candidate cand-71ae70b4fa
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T03:07:29.864768Z
updated_at: 2026-02-28T03:07:29.864768Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-71ae70b4fa

- Task class: `drill_probe`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `53`
- Score: `1.2822`

## Stats

- successRate: `0.9811`
- degradedRate: `0.0189`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0189`
- negativeEventRate: `0.0`

## Preconditions

- taskClass == drill_probe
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

- [Fri 2026-02-27 18:49 GMT+2] zalouser channel runtime tool wiring. Reply only ok and use no tools.
- [Fri 2026-02-27 18:49 GMT+2] zalouser runtime and tool import graph wiring. Reply only ok and use no tools.
- [Fri 2026-02-27 18:49 GMT+2] zalouser index entrypoint wiring. Reply only ok and use no tools.

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-71ae70b4fa`
