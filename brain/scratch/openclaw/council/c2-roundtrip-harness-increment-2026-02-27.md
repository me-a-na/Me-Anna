---
id: openclaw/council/c2-roundtrip-harness-increment-2026-02-27
title: "Council layer C2 increment: deterministic proposal->ack roundtrip harness"
kind: Scratch
status: active
scope: project
tags: [openclaw, council-layer, c2, roundtrip, validation]
created_at: 2026-02-27T10:26:00Z
updated_at: 2026-02-27T10:26:00Z
ttl_days: 14
promote_hint: false
confidence: 0.89
sources: [tasklist, docs, tool-output]
---

## Increment
Added deterministic dry-run roundtrip harness:
- `brain/tools/council_roundtrip_dryrun.py`
- Simulates neutral transcript exchange: proposal (`me-anna -> jarvis`) then ack (`jarvis -> me-anna`).
- Enforces contract checks and cross-lane guard on each hop.
- Emits per-hop transport audits and aggregate roundtrip report.
- Writes accepted envelopes only under scratch transcript paths (no runtime-state writes).

## Validation
- `python brain/tools/council_roundtrip_dryrun.py --workspace "C:\OpenClaw Brain FastLane\workspace" --input "C:\OpenClaw Brain FastLane\workspace\_tmp\council_valid.json" --to-lane jarvis`
  - `ok=true`
  - aggregate report: `brain/_state/reports/council-c2-roundtrip-2026-02-27_102543_619183.json`
  - proposal audit: `brain/_state/reports/council-c2-transport-audit-2026-02-27_102543_617274.json`
  - ack audit: `brain/_state/reports/council-c2-transport-audit-2026-02-27_102543_618342.json`
  - accepted copies:
    - `brain/scratch/council/transcripts/jarvis/c2-valid-001.json`
    - `brain/scratch/council/transcripts/me-anna/ack-c2-valid-001.json`
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts`
  - `status=PASS`, `integrityCheck=ok`, `journalMode=wal`

## Next Action
Start C3 controlled exchange + rollback drill artifact generation (validation report + rollback report) and then update tasklist only after both PASS artifacts exist.
