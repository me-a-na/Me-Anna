---
id: openclaw/learning/candidates/cand-4c418bf1ed
title: Learning Candidate cand-4c418bf1ed
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-27T23:46:26.282910Z
updated_at: 2026-02-27T23:46:26.282910Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-4c418bf1ed

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `8`
- Score: `-0.7632`

## Stats

- successRate: `0.375`
- degradedRate: `0.625`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.375`
- negativeEventRate: `0.375`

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

- System: [2026-02-27 14:25:53 GMT+2] Cron: Completed one safe autonomous increment on the highest-priority unfinished objective (Post-v1 MCP enablement). What I executed - Added MCP
- [Fri 2026-02-27 15:18 GMT+2] do it until "re-auth", and let me do the reauth, give me the command when you are ready, i will reauth and let you know to verify-resume cron. before t
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor. Follow `C:\OpenClaw Brain FastLane\workspace\checklist.md` as

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-4c418bf1ed`
