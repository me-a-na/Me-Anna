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
