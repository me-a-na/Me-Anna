---
id: openclaw/learning/candidates/cand-4e7de28e79
title: Learning Candidate cand-4e7de28e79
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T21:09:08.801016Z
updated_at: 2026-02-27T21:53:05.862Z
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-4e7de28e79

- Task class: `sqlite_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `17`
- Score: `0.3514`

## Stats

- successRate: `0.7059`
- degradedRate: `0.2941`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1765`
- negativeEventRate: `0.1765`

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

- [Fri 2026-02-27 07:55 GMT+2] "So: keeping JSONL is good for logs; SQLite + graph logic is the evolution path for faster/structured memory reads." we have this all done ? [message_i
- sqlite sovereignty drill freshsovereignty20260227: reply only ok and use no tools
- sqlite sovereignty drill freshsovereignty20260227: reply only ok and use no tools

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-4e7de28e79`
