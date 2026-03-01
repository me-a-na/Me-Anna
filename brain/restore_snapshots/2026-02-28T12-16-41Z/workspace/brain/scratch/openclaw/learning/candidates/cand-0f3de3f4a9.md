---
id: openclaw/learning/candidates/cand-0f3de3f4a9
title: Learning Candidate cand-0f3de3f4a9
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T11:50:27.969111Z
updated_at: 2026-02-28T11:50:27.969111Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-0f3de3f4a9

- Task class: `scheduler_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `214`
- Score: `-1.7564`

## Stats

- successRate: `0.0935`
- degradedRate: `0.9065`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.8598`
- negativeEventRate: `0.1495`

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

- [cron:3d6698d2-e9d7-4b77-9a51-223d324bf20a learning-compare-c3-window] Run learning comparison monitoring during C3 window. Steps: 1) Execute: python "C:\OpenClaw Brain FastLane\wo
- [cron:023cc38b-a509-46eb-af24-81d521aa3913 session-rollup-autosave-fastlane] Autosave conversation rollup for fastlane workspace with no-spam trigger. Steps: 1) Execute exactly: py
- [cron:023cc38b-a509-46eb-af24-81d521aa3913 session-rollup-autosave-fastlane] Autosave conversation rollup for fastlane workspace with no-spam trigger. Steps: 1) Execute exactly: py

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-0f3de3f4a9`
