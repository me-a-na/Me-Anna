---
id: openclaw/learning/candidates/cand-8ce6d2f67d
title: Learning Candidate cand-8ce6d2f67d
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T09:07:27.217083Z
updated_at: 2026-02-28T09:07:27.217083Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-8ce6d2f67d

- Task class: `general_ops`
- Tool signature: `continuity_guard,memory_promote,policy_tuner,structural_guard`
- Sample count: `7`
- Score: `-0.1334`

## Stats

- successRate: `0.5714`
- degradedRate: `0.4286`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.1429`
- negativeEventRate: `0.4286`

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

- [Fri 2026-02-27 23:19 GMT+2] also, rigiht now, each time you do some action you use this brain first, with all it's commands towards you, each consuming api calls, but, by upgradin
- [Fri 2026-02-27 23:52 GMT+2] also on the "Done. Executed the rollup command successfully on first attempt. Appended one JSONL runlog entry to: C:\OpenClaw Brain FastLane\workspace\
- System: [2026-02-28 00:11:20 GMT+2] Exec failed (calm-sho, code 1) System: [2026-02-28 00:11:43 GMT+2] Exec failed (vivid-gu, code 1) [Sat 2026-02-28 00:23 GMT+2] "xcludes secrets 

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-8ce6d2f67d`
