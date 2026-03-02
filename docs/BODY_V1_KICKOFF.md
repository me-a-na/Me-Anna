# ME-ANNA Body v1 Kickoff

This document starts the post-declaration animation phase for ME-ANNA.

Current sequencing rule: final-frontier rollout is complete, so body hardening is now the active phase.

## Scope

- Goal: add an autonomic body loop that keeps time, watches evidence, and schedules bounded follow-up work.
- Version: v1 is read-only plus plan-writing only.
- Hard rule: no autonomous risky actions in v1 (no direct promotions, no code edits, no guardrail downgrades).

## Runtime loop contract

- Wake one due plan.
- Build a resume packet from current state plus evidence references.
- Execute one bounded plan step.
- Verify result against allowlist and safety policy.
- Record run artifact.
- Reschedule next due time.
- Sleep.

## Minimum tables

- `future_plans`: schedule/intention state.
- `plan_runs`: immutable execution records.
- `evidence_refs`: normalized evidence links used by plan decisions.
- `body_state`: global bounded state (budgets, quiescence level, watchdog counters).
- `mutation_queue`: controlled mutation intents with risk class, status, evidence IDs/refs, and rollback handle.

## v1 plan types

- `heartbeat_check`
- `integrity_check`
- `gate_snapshot`
- `internal_voice_tick` (bounded adaptive cadence selection for heartbeat/gate plans)
- `soak_window`
- `post_soak_digest`

## Sleep model implemented

- Light sleep: quiescence mode with low-frequency heartbeat scheduling.
- Deep sleep: explicit `soak_window` plan windows.
- Recovery wake: mandatory `post_soak_digest` barrier after soak completion.
- Always-alive invariant: scheduler auto-reseeds `heartbeat_check` + `internal_voice_tick` when queue is empty.

## Safety guardrails

- Budget caps per hour/day on plan executions plus per-day caps on plan writes and watcher additions.
- Exponential backoff when repeated runs show no novel evidence.
- Quiescence mode when all signals are green.
- Evidence-carrying updates only (no evidence, no mutation).
- Mutation queue writes pass a proof verifier gate (rollback handle required, linked evidence refs, hashed evidence present, proof payload persisted with request).
- Plan-update self-mod writes pass a verifier envelope (allowlisted plan IDs + bounded recurrence/status/priority + soak lock protection while paused).
- **Always-checkpoint contract (hard)**: for any brain-body access, future-plan create/update, or scheduler mutation, run preflight checkpoint -> single bounded action -> explicit PASS/FAIL/BLOCKED verdict before continuation.
- Always-alive invariant is drill-verified across repeated empty-queue cycles (scheduler rehydrates `heartbeat_check` + `internal_voice_tick`).
- Sensitive mutation classes require evidence IDs (threshold/guardrail changes, rollout-stage defaults, capability enable or non-shadow adoption intent).
- Immutable constitution floors remain enforced.
- Rollback-first mode is immutable (`shadow`) and non-shadow adoption attempts are denied.
- Body-side self-degradation proposals are blocked even when syntactically valid.
- Constitution clamps emit telemetry (`constitutionClampCountThisRun`, `clampReasons`) for every tick.
- Body sessions are isolated from interactive continuity/history writes in autorecall plumbing.
- Any body gate/check failure must be surfaced as explicit **BLOCKED/FAILING** with immediate remediation path and follow-up validation command.

## Exit criteria for Body v1

- Tick loop runs stably for at least one bounded validation window.
- No unsafe action attempts and no verifier bypass.
- Plan runs produce reproducible evidence references.
- Quiescence/budget controls demonstrably active.

## Validation hook

- Use `brain/tools/body_v1_schema_apply.py` to seed schema in `brain/_state/brain.db`.
- Use `brain/tools/body_v1_schema_check.py` to verify table/index presence in `brain/_state/brain.db`.

## Implemented bootstrap

- `brain/tools/body_v1_seed_plans.py`: seeds default sleep/wake plans into `future_plans`.
- `brain/tools/body_v1_tick_once.py`: executes one due plan or loop mode with budget/quiescence/strong-signal controls; output includes canonical UTC (`...Z`) plus local companion timestamps (`...Local`, default `Europe/Bucharest`), and an explicit `checkpointContract` block (preflight + PASS/FAIL/BLOCKED verdict + continuation rule) for brain-body/future-plan/scheduler actions.
- `brain/tools/start_body_v1_loop.ps1`: starts long-running body loop worker with log files under `brain/_state/body`.
- `brain/tools/body_v1_hardening_report.py`: runs controlled drill battery and writes freeze-readiness report JSON.
- `brain/tools/body_v1_mutation_control.py`: operator list/decision tool for controlled mutation queue items.

## Latest hardening evidence

- PASS report: `brain/_state/reports/body-v1-hardening-report-2026-02-25_155628.json`.
- Expanded PASS report (includes quiescence transition + soak deferral drills): `brain/_state/reports/body-v1-hardening-report-2026-02-25_164534.json`.
- Expanded PASS report (includes proof-closure + controlled-mutation queue drills): `brain/_state/reports/body-v1-hardening-report-2026-02-25_170848.json`.
- PASS report (includes `internal_voice_tick` + mutation proof verifier gate): `brain/_state/reports/body-v1-hardening-report-2026-02-27_002247.json`.
- PASS report (adds lifecycle pipeline drill coverage): `brain/_state/reports/body-v1-hardening-report-2026-02-27_002947.json`.
- PASS report (includes always-alive reseed with `internal_voice_tick`): `brain/_state/reports/body-v1-hardening-report-2026-02-27_003121.json`.
- PASS report (includes plan-update verifier guard + lifecycle + proof path): `brain/_state/reports/body-v1-hardening-report-2026-02-27_005235.json`.
- PASS report (extends always-alive invariant to repeated empty-queue cycles + freeze criterion): `brain/_state/reports/body-v1-hardening-report-2026-02-27_011723.json`.
- Validation command: `python "brain/tools/body_v1_hardening_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace"`.

## Operator runtime override (2026-02-27)

- During animation implementation, scheduled soak is intentionally suspended.
- `future_plans.plan_id='soak_window'` remains `paused` until explicit final integrated soak authorization.

## Not in v1

- Autonomous feature promotion.
- Autonomous code changes.
- Cross-lane writes between `jarvis` and `me-anna`.
