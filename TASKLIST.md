# ME-ANNA Fastlane Tasklist

## Current Baseline

- [x] Private git repo and lane branch established (`me-anna`).
- [x] Recovery and operations runbook exists.
- [x] Soak runner hardened for wrapper-hang and stale-child handling.
- [x] Final integrated soak window completed (accepted for progression).
- [x] Strict closeout gate pack returned PASS.
- [x] Declaration artifact generated (`declarationReady: true`).

## Evidence and Closeout Pack

- [x] Canonical declaration report captured in `brain/_state/reports`.
- [x] Human-readable declaration closeout doc added.
- [x] Operator acceptance decision recorded for progression.
- [x] Commit declaration and hardening changes to `me-anna` branch.
- [x] Tag frozen declaration baseline after commit.

## Final Frontier Learning Rollout (Active)

- [x] Deterministic credit assignment contract integrated in auto-tuner (`success`/`inhibitory`/`net`).
- [x] Shadow journal path exists for policy tuner (`brain/_state/policy-tuner-journal.jsonl`).
- [x] Structural hub suppression and dual decay bands are implemented in recall path.
- [x] Add operator stage-control tool for learning rollout (`set_learning_rollout_stage.py`).
- [x] Add rollout gate report for real-task windows (`learning_rollout_gate_report.py`).
- [x] Add bounded real-task eval runner (`run_learning_eval_tasks.py`).
- [x] Run shadow-stage gate using 10-30 real tasks and capture PASS evidence.
- [x] Run canary 10% gate and capture PASS evidence.
- [x] Run canary 50% gate and capture PASS evidence.
- [x] Run active 100% gate and capture PASS evidence.
- [x] Publish final-frontier completion report in `brain/_state/reports`.

## Body Phase (Paused Until Final Frontier Completes)

- [x] Define Body v1 schema: `future_plans`, `plan_runs`, `evidence_refs`, `body_state`.
- [x] Add schema apply/check tooling (`body_v1_schema_apply.py`, `body_v1_schema_check.py`).
- [x] Implement tick runner (read-only + plan-writing only): wake -> execute one due plan -> verify -> record -> reschedule -> sleep.
- [x] Implement plan verifier allowlist for supported read-only plan kinds.
- [x] Seed initial read-only plans: soak watch, integrity watch, fallback watch, matrix snapshot, distill summary.
- [ ] Add quiescence and bounded budget controls (caps, cooldown, exponential backoff).
- [ ] Add context separation guard so scheduler context does not pollute interactive sessions.

## Post-v1 Expansion (Deferred)

- [ ] Controlled mutations (no direct risky promotions without evidence + rollback handle).
- [ ] Optional council layer (`jarvis` <-> `me-anna`) over neutral transcript bus.
- [ ] MCP enablement after v1 stability and safety verification.
