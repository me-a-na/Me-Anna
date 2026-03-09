---
id: openclaw/learning/candidates/cand-e19d8ea24c
title: Learning Candidate cand-e19d8ea24c
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-03T09:07:36.356313Z
updated_at: 2026-03-05T16:30:19.432Z
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-e19d8ea24c

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `15`
- Score: `1.344`

## Stats

- successRate: `1.0`
- degradedRate: `0.0`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.0`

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

- [Tue 2026-03-03 01:16 GMT+2] You are the persistent DREAMER context for ME-ANNA. Read dispatch JSON at: C:\OpenClaw Brain FastLane\workspace\brain\_state\body\headvoice\dreamer_dis
- [Tue 2026-03-03 04:29 GMT+2] You are the persistent DREAMER context for ME-ANNA. Read dispatch JSON at: C:\OpenClaw Brain FastLane\workspace\brain\_state\body\headvoice\dreamer_dis
- [Tue 2026-03-03 04:29 GMT+2] A background task "dreamer-headvoice" just completed successfully. Findings: DREAMER_READY Stats: runtime 4s • tokens 6.1k (in 6.1k / out 203) • sessio

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-e19d8ea24c`
