---
promote_hint: true
id: openclaw/body/phase-b-slice-4-non-novel-backoff-remediation-2026-02-27
title: Phase B slice remediation - restore non_novel_backoff behavior
kind: Decision
status: active
scope: project
tags: [openclaw, body, phase-b, hardening, backoff]
updated_at: 2026-02-27T06:36:30Z
---

## Summary
Remediated Phase B blocker where hardening drill `non_novel_backoff` failed after the recent sensing-fusion slice changes.

## Root cause
`brain/tools/body_v1_tick_once.py` novelty signature hashing included high-churn telemetry fields (`cadence`, `sensingCoverage`, `surfaceFreshness`, `sensingFusion`).
That made consecutive equivalent curiosity runs look novel, so `repeatNoNovel` never accumulated and backoff stayed at `1`.

## Minimal safe fix
In `run_tick_once`, before `evidence_signature(...)` for novelty tracking, removed only volatile telemetry keys from `signature_payload`:
- `cadence`
- `sensingCoverage`
- `surfaceFreshness`
- `sensingFusion`

No verifier floors/caps or rollback-first controls were changed.

## Validation evidence
- Compile check (touched file):
  - `python -m py_compile brain/tools/body_v1_tick_once.py` (PASS)
- Hardening suite:
  - `python brain/tools/body_v1_hardening_report.py --workspace C:\OpenClaw Brain FastLane\workspace`
  - PASS report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_063547.json`
  - Drill artifacts: `brain/_state/body/drills/body-v1-hardening-2026-02-27_063547`
- Continuity floor:
  - `python brain/tools/continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40`
  - PASS at active stage (scopedCount=174)
