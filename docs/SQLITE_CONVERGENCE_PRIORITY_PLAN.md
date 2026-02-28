# SQLite Convergence Priority Plan (Guarded Rollout + Phase-B Authority)

Last updated: 2026-02-27 (Europe/Bucharest)

## Purpose

Prioritize SQLite convergence work before new MCP rollout so core memory/body sensing reliability is hardened first.

## Current State (baseline)

- S1->S4 guarded read-path rollout is complete and PASS.
- Dual-write to SQLite is active (`brain/_state/brain.db`) with non-blocking fallback.
- Structural + continuity SQLite read paths are active with guardrails.
- Phase-B operator approval to proceed with SQLite authority cutover is granted (2026-02-27).
- Phase-B authority activation completed in runtime (`sqliteStateAuthority=sqlite`) with post-restart validation PASS.

## Priority Execution Order (SQLite-first)

### S0 — Baseline freeze and evidence snapshot
- Capture current parity (`brain/_state/sqlite-shadow-parity.json`).
- Capture current strict gate status and latest reports.
- Record baseline note under `brain/scratch/openclaw/sqlite/`.

### S1 — Continuity canary small-percent rollout
- Set continuity SQLite read canary to low percentage (10% target) in profile config.
- Restart/reload gateway so runtime adopts the updated canary percent (use restart handoff pattern in `docs/GATEWAY_SELF_RESTART_HANDOFF.md`).
- Run bounded validation window.
- Require all S1 gates PASS before progression.

### S2 — Continuity canary mid rollout
- Increase continuity canary to 50% only if S1 PASS is clean.
- Restart/reload gateway to apply the stage value.
- Repeat same validation pack.
- Roll back immediately on any gate breach.

### S3 — Continuity canary full guarded rollout
- Move to 100% continuity canary only after S2 PASS.
- Restart/reload gateway to apply full rollout.
- Run forced fallback drill and clean recovery verification.
- For `forced_drill` capture via `BRAIN_SQLITE_FORCE_FALLBACK=1`, ensure the env var is present in the process executing brain-autorecall (use local drill helper mode or restart runtime with env var for the forced turn).
- Run drill prompts in a dedicated drill session id (never active `agent:main:main` session) to avoid polluting live operator chat.

### S4 — Promotion decision gate
- Produce final readiness evidence pack.
- Require explicit operator sign-off before any source-of-truth authority change.
- Status: operator sign-off received (2026-02-27) to begin Phase-B cutover.

### Phase B — SQLite authority cutover (operator-approved)
- Set plugin config:
  - `sqliteStateAuthority = "sqlite"`
  - `sqliteStateMirrorJsonWrites = true` (burn-in safety mirror)
  - `sqliteStateReadFallbackToJson = true`
  - `sqliteStateWriteFallbackToJsonOnError = true`
- Restart/reload gateway via handoff (`docs/GATEWAY_SELF_RESTART_HANDOFF.md`) so runtime adopts authority mode.
- Re-run validation pack + sovereignty drill after restart.
- Status: completed with PASS evidence (`brain/scratch/openclaw/sqlite/sqlite-phase-b-activation-validation-2026-02-27.md`).
- JSON mirror writes were kept through burn-in and then disabled by explicit operator decision on 2026-02-28 (`sqliteStateMirrorJsonWrites=false`, restart applied).

## Required Gate Pack (each rollout stage)

- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts`
- `python brain/tools/sqlite_structural_matrix.py --workspace "C:\OpenClaw Brain FastLane\workspace"`
- `python brain/tools/sqlite_continuity_matrix.py --workspace "C:\OpenClaw Brain FastLane\workspace"`
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2`
- `python brain/tools/policy_tuner_eval_suite.py --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-runs 8`
- `python brain/tools/phase9_promotion_readiness.py --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-modern-runs 8`
- `python brain/tools/sqlite_sovereignty_drill.py --workspace "C:\OpenClaw Brain FastLane\workspace" --surface both`

## Stop / Rollback Conditions

Stop progression and roll back to previous known-good stage when any occurs:
- continuity overlap/drift/missing-critical gate breach
- non-forced fallback events repeating (alert rule: >2 non-forced `json_fallback` events within last 120 eligible runs)
- integrity check failure
- sovereignty drill failure
- unresolved regression after one bounded remediation cycle

## MCP Dependency

MCP staged enablement remains deferred until this SQLite-first checklist reaches PASS (or user explicitly overrides this order).