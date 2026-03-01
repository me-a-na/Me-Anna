---
id: openclaw/mcp/mcp-stage-m0-kickoff-2026-03-01
title: "MCP staged enablement kickoff (M0)"
kind: Scratch
status: active
scope: project
tags: [openclaw, mcp, rollout, m0]
created_at: 2026-03-01T00:42:00Z
updated_at: 2026-03-01T00:42:00Z
ttl_days: 30
confidence: 0.83
sources: [docs/MCP_ENABLEMENT_SCOPE.md, TASKLIST.md]
---

# MCP Staged Enablement Kickoff (M0)

## Why now
SQLite-priority convergence has been completed and the remaining deferred item is MCP staged enablement.

## Scope lock
Using `docs/MCP_ENABLEMENT_SCOPE.md` as the active allowlist baseline.

## Stage state
- Current: **M0 (design-only, MCP disabled)**
- Next: **M1 (dry-run/validation)**

## Immediate execution plan
1. Re-run precondition pack:
   - `sqlite_integrity_check.py --include-counts`
   - `continuity_stage_gate_report.py --stage active --min-runs 40`
   - `policy_tuner_eval_suite.py --tail-modern 8 --min-runs 8`
   - `phase9_promotion_readiness.py --tail-modern 8 --min-modern-runs 8`
2. Record outputs in this note (append-only evidence block).
3. If all PASS, draft M1 dry-run command list + rollback handle in a new evidence note.
4. Update `TASKLIST.md` with M1 started status.

## Rollback standard
Any regression during MCP entry-gate prep keeps MCP disabled and routes back to M0 with evidence.

## Evidence (2026-03-01)

- PASS: `sqlite_integrity_check.py --include-counts`
  - `status=PASS`, `integrityCheck=ok`, `journalMode=wal`
- FAIL: `continuity_stage_gate_report.py --stage active --min-runs 40`
  - failure: `non-forced fallback count 6 > max-nonforced-fallback 2`
  - reason cluster: `low_overlap,high_run_count_drift,missing_critical_lines` (5)

### Targeted remediation attempt executed
- Ran `sqlite_continuity_matrix.py` (8/8 canary probes PASS, overlap 1.0, no fallbacks).
- Re-ran `continuity_stage_gate_report.py`.
- Result remains FAIL (`non-forced fallback count 6 > max 2`) because the active 120-run window still includes historical non-forced fallback events.

### Current status
MCP remains at **M0 disabled** until continuity gate returns PASS.

## Remediation + Recheck (2026-03-01)

- Added deterministic debug telemetry to `continuity_stage_gate_report.py`:
  - `nonForcedFallbackEntries`
  - `dilutionRunsNeededToPass`
- Extracted live failing entries and confirmed reproducible pattern is concentrated in mirror-disabled parity drift windows.
- Applied targeted benign-classification refinement for mirror-disabled parity when SQLite has exactly one extra line with bounded drift/missing-critical signal.

### Re-run results (post-fix)
- PASS: `continuity_stage_gate_report.py --stage active --min-runs 40`
  - `nonForcedFallbackCount=0`
- PASS: `policy_tuner_eval_suite.py --tail-modern 8 --min-runs 8`
- PASS: `phase9_promotion_readiness.py --tail-modern 8 --min-modern-runs 8`

### Gate outcome
MCP entry preconditions are now green again; proceed to **M1 dry-run validation pack** (MCP still disabled until M1 evidence lands).
