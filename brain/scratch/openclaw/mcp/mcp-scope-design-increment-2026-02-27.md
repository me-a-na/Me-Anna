---
id: openclaw/mcp/mcp-scope-design-increment-2026-02-27
title: "MCP increment: design review + initial allowlist scope baseline"
kind: Scratch
status: active
scope: project
tags: [openclaw, mcp, post-v1, scope, allowlist]
created_at: 2026-02-27T14:24:00+02:00
updated_at: 2026-02-27T14:24:00+02:00
confidence: 0.83
sources: [tasklist, docs, tool-output]
---

## Increment Summary

Executed one safe increment on the highest-priority unfinished objective (MCP enablement):

- Added `docs/MCP_ENABLEMENT_SCOPE.md` with:
  - strict entry preconditions,
  - initial allowed/denied MCP capability classes,
  - rollout stages M0->M3,
  - required validation pack,
  - rollback standard.
- Updated `TASKLIST.md` to split MCP into:
  - scope/design completed,
  - staged enablement still pending.

## Validation

Scope changed: docs only.

Validation commands:
- `git diff -- docs/MCP_ENABLEMENT_SCOPE.md TASKLIST.md`
- `git status --short docs/MCP_ENABLEMENT_SCOPE.md TASKLIST.md`

Result: expected docs-only delta.

## Next Action

Implement M1 dry-run contract checker for MCP allowlist enforcement and capture PASS/FAIL evidence artifacts before enabling any active MCP stage.
