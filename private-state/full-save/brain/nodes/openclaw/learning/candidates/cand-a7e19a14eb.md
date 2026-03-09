---
id: openclaw/learning/candidates/cand-a7e19a14eb
title: Learning Candidate cand-a7e19a14eb
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-02T23:11:09.247159Z
updated_at: 2026-03-05T16:11:08.227Z
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-a7e19a14eb

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `58`
- Score: `-0.5163`

## Stats

- successRate: `0.3276`
- degradedRate: `0.6724`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0`
- negativeEventRate: `0.6724`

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

- [cron:7ea853eb-9022-4974-b7f8-bf070679d222 context-drift-autolite-monitor] Run auto-lite context drift monitor with deterministic auto-fix for required anchors. Steps: 1) Execute e
- [cron:ff23cfed-d4e6-45e0-89b1-36dbe01b41b7 autonomous-body-supervisor-loop] Reminder: BODY-ONLY autonomous supervisor in maintenance + live-journal mode. Follow `C:\OpenClaw Brain 
- [cron:7ea853eb-9022-4974-b7f8-bf070679d222 context-drift-autolite-monitor] Run auto-lite context drift monitor with deterministic auto-fix for required anchors. Steps: 1) Execute e

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-a7e19a14eb`
