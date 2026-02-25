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
- [ ] Commit declaration and hardening changes to `me-anna` branch.
- [ ] Tag frozen declaration baseline after commit.

## Animation Phase v1 (Active)

- [x] Define Body v1 schema: `future_plans`, `plan_runs`, `evidence_refs`, `body_state`.
- [x] Add schema apply/check tooling (`body_v1_schema_apply.py`, `body_v1_schema_check.py`).
- [x] Implement tick runner (read-only + plan-writing only): wake -> execute one due plan -> verify -> record -> reschedule -> sleep.
- [x] Implement plan verifier allowlist for supported read-only plan kinds.
- [ ] Add quiescence and bounded budget controls (caps, cooldown, exponential backoff).
- [ ] Add context separation guard so scheduler context does not pollute interactive sessions.
- [x] Seed initial read-only plans: soak watch, integrity watch, fallback watch, matrix snapshot, distill summary.

## Post-v1 Expansion (Deferred)

- [ ] Controlled mutations (no direct risky promotions without evidence + rollback handle).
- [ ] Optional council layer (`jarvis` <-> `me-anna`) over neutral transcript bus.
- [ ] MCP enablement after v1 stability and safety verification.
