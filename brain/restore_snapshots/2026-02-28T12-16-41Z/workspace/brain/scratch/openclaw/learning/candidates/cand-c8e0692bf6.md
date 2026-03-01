---
id: openclaw/learning/candidates/cand-c8e0692bf6
title: Learning Candidate cand-c8e0692bf6
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-02-28T12:14:07.183435Z
updated_at: 2026-02-28T12:14:07.183435Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-c8e0692bf6

- Task class: `continuity_ops`
- Tool signature: `continuity_guard,policy_tuner,scratch_write,structural_guard`
- Sample count: `10`
- Score: `-1.93`

## Stats

- successRate: `0.0`
- degradedRate: `1.0`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `1.0`
- negativeEventRate: `0.0`

## Preconditions

- taskClass == continuity_ops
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

- [cron:326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb full-brain-snapshot-full] Create FULL_BRAIN snapshot for fastlane continuity including secrets/profiles. Steps: 1) Execute: python "C:\Op
- [cron:326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb full-brain-snapshot-full] Create FULL_BRAIN snapshot for fastlane continuity including secrets/profiles. Steps: 1) Execute: python "C:\Op
- [cron:326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb full-brain-snapshot-full] Create FULL_BRAIN snapshot for fastlane continuity including secrets/profiles. Steps: 1) Execute: python "C:\Op

## Rollback Handle

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-c8e0692bf6`
