---
kind: me_anna_curiosity_reflection_v1
mode: curiosity
title: MCP Evidence Path Drift
created_at: 2026-03-06T12:27:44Z
significance: 0.84
surfaced: true
---

## MCP Evidence Path Drift

The highest-value missing question is whether MCP stage evidence has one canonical home. `TASKLIST.md` still points to `brain/scratch/openclaw/mcp/...`, while the live M1/M2 notes currently available are under `brain/...

## Questions

- Which location is canonical for MCP stage evidence after promotion: `brain/scratch/openclaw/mcp` or `brain/nodes/openclaw/mcp`?
- Which top-level docs still reference the superseded MCP path, and would any strict-gate replay break because of that drift?
- Before any M2 activation, what single artifact should prove both path canonicalization and the still-pending promotion decision?

## Insights

- `TASKLIST.md` cites MCP M1/M2 evidence under `brain/scratch/openclaw/mcp`, but the current M1/M2 records present in the workspace are under `brain/nodes/openclaw/mcp`.
- `docs/MCP_ENABLEMENT_SCOPE.md` defines bounded MCP stages, but declaration-grade coherence also depends on stable evidence references.
- The M2 prep note says activation is still pending an explicit promotion step, so reference drift can turn a clear gate into avoidable ambiguity.

## Suggested Commitments

- Canonicalize MCP evidence references: A single evidence map would restore replayable MCP stage verification and reduce false-readiness ambiguity.

## Suggested Next Action

Have `main` run a read-only MCP evidence audit: map each MCP reference in `TASKLIST.md` to the live artifact under `brain/nodes` or confirm the old path still exists, then defin...
