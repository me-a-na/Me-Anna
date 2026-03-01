---
id: openclaw/body/always-alive-repeated-cycle-drill-2026-02-27
title: Always-alive invariant drill extended to repeated empty-queue cycles
kind: Decision
status: active
scope: project
tags: [openclaw, body, always-alive, hardening, animation]
created_at: 2026-02-27T01:18:12Z
updated_at: 2026-02-27T01:19:06.552Z
confidence: 0.88
sources: [workspace-edits, tool-verification]
---

# Always-alive persistence hardening (2026-02-27)

Updated `drill_always_alive_invariant` in `brain/tools/body_v1_hardening_report.py`.

## Change

- Drill now forces empty queue twice in consecutive cycles.
- Verifies scheduler recovers both times.
- Verifies both reseeded plans are active on each cycle:
  - `heartbeat_check`
  - `internal_voice_tick`
- Added explicit freeze criterion:
  - `alwaysAliveInvariantVerified`

## Evidence

- PASS report:
  - `brain/_state/reports/body-v1-hardening-report-2026-02-27_011723.json`
