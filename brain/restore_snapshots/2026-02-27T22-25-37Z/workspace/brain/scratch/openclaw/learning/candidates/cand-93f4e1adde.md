---
id: openclaw/learning/candidates/cand-93f4e1adde
title: Learning Candidate cand-93f4e1adde
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T21:45:02.955460Z
updated_at: 2026-02-27T21:45:02.955460Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-93f4e1adde

- Task class: `drill_probe`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `54`
- Score: `1.2834`

## Stats

- successRate: `0.9815`
- degradedRate: `0.0185`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0185`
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

- Reply only ok.
- [Fri 2026-02-27 18:49 GMT+2] zalouser channel runtime tool wiring. Reply only ok and use no tools.
- [Fri 2026-02-27 18:49 GMT+2] zalouser runtime and tool import graph wiring. Reply only ok and use no tools.

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-93f4e1adde`
