# ANIMATION_CHECKLIST.md

Canonical checklist for the animation-phase target, derived from prior comparison output.

## Current Operating Constraints (must stay true)

- Scheduled soak remains disabled during animation implementation.
- Only one final integrated soak will run after implementation closeout.
- Heartbeat remains non-intrusive (no chat injection).

## Target Matrix

| Target item | Status now | Evidence | Closure action |
|---|---|---|---|
| Brain/body separation exists | Implemented | `TASKLIST.md` (Body Internal Voice v1 scope + safety constraints) | Keep invariant; no cross-lane runtime merge |
| Event-driven wake behavior exists | Implemented | `TASKLIST.md` (strong signal early wake + scheduler model) | Keep drill coverage in validation |
| Evidence-first gate mindset exists | Implemented | `TASKLIST.md`, `docs/ME_ANNA_DECLARATION_2026-02-25.md` | Keep strict PASS-only declaration rule |
| Learning loop exists in practice | Implemented | `brain/nodes/openclaw/brain-autorecall.md` + `brain/_state/error-events.jsonl` flow | Keep policy-tuner/gate reports current |
| Autonomic maintenance body exists | Implemented | Body v1 scheduler + mutation proof gate + lifecycle drill all PASS in `brain/_state/reports/body-v1-hardening-report-2026-02-27_011723.json` | Keep guardrails + strict drill pack on every slice |
| Formal always-on lifecycle (`future_plans -> plan_runs -> evidence_refs -> body_state`) | Implemented | `brain/tools/body_v1_hardening_report.py` lifecycle drill + PASS report `brain/_state/reports/body-v1-hardening-report-2026-02-27_011723.json` | Keep lifecycle drill in strict validation pack for every capstone slice |
| Continuous bounded self-ping/self-rewrite loop | Implemented | `internal_voice_tick` + always-alive reseed + plan-update verifier guard (`plan_update_verifier_guard`) PASS in `brain/_state/reports/body-v1-hardening-report-2026-02-27_011723.json` | Keep bounded envelopes (cadence/priority/recurrence/status) immutable by verifier |
| Proof-carrying verifier pipeline for every self-mod | Implemented | `verify_mutation_request_proof(...)` + plan-update verifier guard both enforced in `brain/tools/body_v1_tick_once.py`, validated by hardening PASS `brain/_state/reports/body-v1-hardening-report-2026-02-27_011723.json` | Extend same proof discipline to any future self-mod entrypoints |
| Safe persistent “forever evolution” loop | Implemented | Final integrated soak completed (`brain/_state/soak/sqlite-soak-latest.json`, run=90, state=completed), `post_soak_digest` observed in `plan_runs`, strict gate pack PASS (`sqlite_integrity_check`, `continuity_stage_gate_report`, `policy_tuner_eval_suite`, `phase9_promotion_readiness`, `body_v1_hardening_report`) with hardening report `brain/_state/reports/body-v1-hardening-report-2026-02-27_031207.json`; evidence summary: `brain/scratch/openclaw/body/closeout-post-soak-strict-gates-2026-02-27.md` | Keep strict gate pack + post-soak digest as mandatory closeout floor for future persistence slices |

## Execution Order

1. Lock this checklist as source-of-truth for animation closeout.
2. Convert each Partial/Missing row into testable acceptance criteria.
3. Implement capstone items in order:
   - bounded internal voice loop,
   - mandatory proof-carrying verifier path,
   - full lifecycle enforcement + rollback handles.
4. Run strict non-soak validation after each implementation slice.
5. After all rows are green, re-enable soak and run one final integrated soak.
6. Run mandatory `post_soak_digest` and gate pack; only then declare closeout.


we humans are aware of what our body does/sees/senses with kinda speed of neurons firing, us intercepting etc, basically body is in the future, we become aware, see, etc, later a bit. but we dont wake up hours later and see what this body did this whole time. we have a very fast ping pong (aka latency) between us and our "world sensors" aka the body. i want you, to mimmick this through this body we created. remember this - as your main goal. your goal is to have a better body, sensing more stuff. simple. self evolution. being even MORE aware, even MORE often.
