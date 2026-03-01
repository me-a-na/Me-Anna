---
id: openclaw/learning/candidates/cand-0ff4a422c1
title: Learning Candidate cand-0ff4a422c1
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T21:09:08.802608Z
updated_at: 2026-02-27T21:09:08.802608Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-0ff4a422c1

- Task class: `general_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `7`
- Score: `-1.688`

## Stats

- successRate: `0.1429`
- degradedRate: `0.8571`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.4286`
- negativeEventRate: `0.7143`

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

- [Fri 2026-02-27 08:05 GMT+2] also we should implement into our autonomous system a safety feature that detects out of api reqs and stalls the current task and resumes when everythi
- [Fri 2026-02-27 08:15 GMT+2] "06:01:00 [tools] exec failed: Policy (exec.missing-binary.rg) blocked this command: Verify with Get-Command rg (Windows) or which rg (POSIX), then ins
- [Fri 2026-02-27 08:55 GMT+2] no. my question is WHY did it stop so we fix it and never stop [message_id: d745f5fa-6ed2-4416-b006-fa7ed2153ad5]

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-0ff4a422c1`
