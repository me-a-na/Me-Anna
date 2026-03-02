# MCP Enablement Scope (Post-v1)

Last updated: 2026-02-27 (Europe/Bucharest)

## Purpose

Define the bounded, safety-first MCP enablement scope that can proceed only after council-layer PASS and stability gates remain green.

## Entry Preconditions

MCP rollout may start only when all are true:

1. Council layer C1-C3 validation + rollback artifacts are PASS.
2. SQLite-priority convergence checklist is PASS (`docs/SQLITE_CONVERGENCE_PRIORITY_PLAN.md`).
3. Recent continuity/security checks show no new regressions.
4. This scope doc is approved as the active allowlist baseline.

If any precondition fails, MCP remains disabled.

## Allowed Initial MCP Surface (Stage M0 -> M1)

### Transport and Connection

- Local/loopback MCP endpoints only.
- Explicit endpoint allowlist (no wildcard hosts).
- Read-only handshake and capability discovery first.

### Tooling Scope (initial)

Allowed classes:
- Documentation/inspection tools (read/list/search style operations).
- Deterministic validation helpers with bounded runtime.

Denied classes in initial stage:
- Shell execution passthrough.
- Network egress proxies.
- File write/delete/move outside explicit test sandbox.
- Credential, token, or secret retrieval surfaces.
- Any tool with recursive self-modification/autonomous scheduling side effects.

## Guardrails

- **Default deny**: any undeclared MCP capability is blocked.
- **Proof-carrying promotion**: scope expansion requires explicit evidence + rollback handle.
- **Rate limits**: bounded calls per run, with fail-closed behavior.
- **Auditability**: all MCP invocations logged with correlation id, lane id, tool id, decision outcome.
- **Isolation**: no cross-lane runtime-state merge; transcript/council rules remain in force.

## Rollout Stages

- **M0 (design-only)**: docs + checks, MCP disabled.
- **M1 (dry-run/validation)**: enable only for contract checks in sandbox; no production side effects.
- **M2 (narrow active)**: small allowlist active with strict budgets and rollback.
- **M3 (expanded active)**: only after repeated PASS windows and no regression drift.

## M2 narrow-active prep baseline (2026-03-02)

Candidate allowlist (inspection/deterministic only):
- `council_transcript_contract_check.py`
- `council_roundtrip_dryrun.py`
- `sqlite_integrity_check.py --include-counts`
- `continuity_stage_gate_report.py --stage active --min-runs 40`
- `policy_tuner_eval_suite.py --tail-modern 8 --min-runs 8`
- `phase9_promotion_readiness.py --tail-modern 8 --min-modern-runs 8`

Still denied at this stage:
- gateway lifecycle/config mutation
- broad capability expansion beyond the explicit allowlist
- non-dry-run side effects

## Required Validation Pack per Stage

- Contract/allowlist check PASS.
- Targeted MCP smoke test PASS.
- `sqlite_integrity_check.py --include-counts` PASS.
- Evidence note in `brain/scratch/openclaw/mcp/` with commands + outputs + next action.

## Rollback Standard

Any regression triggers immediate stage rollback to previous known-good stage and emits rollback evidence report.
