---
id: openclaw/learning/candidates/cand-6995b0abf0
title: Learning Candidate cand-6995b0abf0
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T22:46:26.739589Z
updated_at: 2026-02-27T22:46:26.739589Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-6995b0abf0

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `107`
- Score: `0.5713`

## Stats

- successRate: `0.7757`
- degradedRate: `0.2243`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1589`
- negativeEventRate: `0.1121`

## Preconditions

- taskClass == general_ops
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

- [Fri 2026-02-27 09:13 GMT+2] WHY DO YOU NEED TO SET ANYTHING IF THE BODY ALREADY DID POLL EVERY 2 MINUTES! WHAT HApppened what is going on????????????/ [message_id: dc332a11-308e-4
- [Fri 2026-02-27 09:19 GMT+2] let me restart it manually it doesnt let you cut your own lights off [message_id: 7da7aa60-c823-4b98-9ad6-0402558b0cd5]
- [Fri 2026-02-27 09:21 GMT+2] done [message_id: 94ccd102-7719-44a1-bb21-95c76c181cad]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-6995b0abf0`
