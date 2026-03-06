---
id: openclaw/learning/candidates/cand-c70de5b834
title: Learning Candidate cand-c70de5b834
kind: Scratch
status: active
scope: project
tags: [openclaw, learning, candidate]
created_at: 2026-03-03T03:07:38.891255Z
updated_at: 2026-03-03T03:07:38.891255Z
ttl_days: 30
promote_hint: false
confidence: 0.7
sources: [tooling]
---

# Learning Candidate cand-c70de5b834

- Task class: `continuity_ops`
- Tool signature: `continuity_guard,policy_tuner,structural_guard`
- Sample count: `16`
- Score: `-0.9354`

## Stats

- successRate: `0.1875`
- degradedRate: `0.8125`
- rollbackRate: `0.0`
- nonForcedFallbackRate: `0.0625`
- negativeEventRate: `0.75`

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

`python brain/tools/learning_rollback.py --workspace "C:\OpenClaw Brain FastLane\workspace" --candidate-id cand-c70de5b834`
