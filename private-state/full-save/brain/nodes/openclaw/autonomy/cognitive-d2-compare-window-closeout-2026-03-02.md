---
id: openclaw/autonomy/cognitive-d2-compare-window-closeout-2026-03-02
status: active
updated_at: 2026-03-02T10:10:22.499Z
---

# Cognitive D2 Advisory Comparison Window Closeout (2026-03-02)

## Summary

Bounded D2 comparison window reached sufficient evidence and is operationally closed.

Result: **regression trend** vs baseline quality, while safety envelope remained advisory-only.

## Evidence

- `brain/_state/body/cognitive-d2-compare-state.json`
  - `windowSamples=24`
  - `sampleCount=92`
  - latest `qualityScore=49`
  - baseline `qualityScore=68`
  - latest `deltaStatus=regress`

- `brain/_state/body/cognitive-d2-compare-latest.md`
  - quality delta: `-19`
  - latest top action: `advisory-review-negative-event-motifs`

- `brain/_state/body/cognitive-d2-compare.jsonl` summary
  - all mean quality: `61.02`
  - first 24 mean: `66.88`
  - last 24 mean: `50.79`
  - all delta counts: `regress=61`, `neutral=26`, `improve=5`
  - last-24 delta counts: `regress=23`, `neutral=1`
  - `negativeEventRuns` trend: `24 -> 43`

## Operational action

Paused cron after over-target sampling:

- id: `eb17d2bf-290d-4ddb-8e31-a5a39726e419`
- name: `cognitive-d2-advisory-compare-window`
- state: `enabled=false`

## Decision

- Mark D2 follow-up comparison task complete (evidence collection objective met).
- Do not treat this result as promotion signal for D3.
- Open remediation follow-up: tune D2 advisory quality under `mutationAllowance=none`, then rerun a fresh bounded window.
