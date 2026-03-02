# ME-ANNA Fastlane Tasklist

## Current Baseline (Completed)

- [x] Private git repo and lane branch established (`me-anna`).
- [x] Recovery and operations runbook exists.
- [x] Soak runner hardened for wrapper-hang and stale-child handling.
- [x] Final integrated soak window completed (accepted for progression).
- [x] Strict closeout gate pack returned PASS.
- [x] Declaration artifact generated (`declarationReady: true`).

## Evidence and Closeout Pack (Completed)

- [x] Canonical declaration report captured in `brain/_state/reports`.
- [x] Human-readable declaration closeout doc added.
- [x] Operator acceptance decision recorded for progression.
- [x] Commit declaration and hardening changes to `me-anna` branch.
- [x] Tag frozen declaration baseline after commit.

## Final Frontier Learning Rollout (Completed)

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

## Body Internal Voice v1 (Active)

### Ordering and Scope Lock

- [x] Keep corrected sequence: body hardening resumes only after final-frontier rollout PASS.
- [x] Keep body v1 as read-only plus plan-writing only (no autonomous risky promotions/code edits).
- [x] Operator override (2026-02-27): suspend scheduled soak during animation implementation (`soak_window` paused; active soak manually aborted). Re-enable only for final integrated soak.
- [x] Canonical animation target matrix captured in `docs/ANIMATION_CHECKLIST.md` and used as closeout execution reference.

### Body Bootstrap (Already Done)

- [x] Define schema tables: `future_plans`, `plan_runs`, `evidence_refs`, `body_state`.
- [x] Add schema apply/check tooling (`body_v1_schema_apply.py`, `body_v1_schema_check.py`).
- [x] Implement single-tick runner contract: wake -> execute one due plan -> verify -> record -> reschedule -> sleep.
- [x] Implement allowlisted plan kinds in tick executor.
- [x] Seed initial plans: `heartbeat_check`, `integrity_check`, `gate_snapshot`, `internal_voice_tick`, `soak_window`, `post_soak_digest`.

### Sleep/Wake Model and Always-Alive Invariant (Next)

- [x] Implement `light sleep`: low-frequency heartbeat-only scheduling when system is green.
- [x] Implement `deep sleep`: explicit `soak_window` plan with reserved runtime window.
- [x] Implement `recovery wake`: mandatory `post_soak_digest` barrier before normal plan execution resumes.
- [x] Enforce always-alive invariant: after every run, ensure at least one future plan exists.
- [x] Add fallback auto-plan: if queue empties, reseed `heartbeat_check` plus `internal_voice_tick` to preserve always-alive scheduling.
- [x] Extend always-alive drill to verify repeated empty-queue recovery across consecutive cycles.

### Strong Signals (Early Wake / Adrenaline Reflex)

- [x] Wake early on any `json_fallback` where reason is not `forced_drill`.
- [x] Wake early on gate breach (`overlap < threshold`, `drift > threshold`, `missingCritical > 0`).
- [x] Wake early on `nonZeroExit` or timeout events.
- [x] Wake early on integrity failure (`integrity_check != ok`).
- [x] Wake early on unexpected soak process death.

### Quiescence, Backoff, and Budgets

- [x] Add exponential backoff when same plan repeats with no novel evidence.
- [x] Add quiescence mode that suppresses noisy loops and keeps only heartbeat checks when all green.
- [x] Add scheduler budget caps (plan executions per hour/day, plan writes per day, watcher additions per day).
- [x] Add curiosity budget caps (experiment minutes/day, experiment count/day, adoption attempts/day).
- [x] Enforce queueing of over-budget exploratory actions instead of executing immediately.

### Soak Planning, Deferral, and Digest Barrier

- [x] Implement `soak_window` plan kind with explicit duration, priority, and latest-start deadline.
- [x] Permit soak deferral only when higher-priority due plans exist and defer within bounded horizon.
- [x] Forbid indefinite soak postponement; force soak when latest-start is reached.
- [x] Implement hard `post_soak_digest` barrier as first action after soak completion.
- [x] In digest output, include KPI deltas (`fallback rate`, `latency p95`, `drift margin`), anomalies, and updated plan schedule.
- [x] Require normal scheduling to resume only after digest writes are committed.

### Proof-Carrying Mutations (Failure + Improvement Evidence)

- [x] Require evidence IDs for all mutations that change thresholds/guardrails.
- [x] Require evidence IDs for default rollout-stage changes.
- [x] Require evidence IDs for capability enables and non-shadow adoption changes.
- [x] Accept improvement evidence as valid proof (`fallback down`, `latency improved`, `drift margin improved`) in addition to failure evidence.
- [x] Enforce rule: no evidence -> no mutation.
- [x] Keep explore-mode scheduling allowed without proof only if sandboxed and inside curiosity budgets.
- [x] Require rollback handle for every adoption/mutation attempt.
- [x] Enforce proof verifier before mutation queue persist (linked evidence refs + hashed evidence presence + verifier proof payload).
- [x] Enforce plan-update verifier envelope for scheduler self-mod writes (allowlisted plan IDs + bounded recurrence/status/priority + soak lock preservation).

### Safety Constitution Floors (Immutable)

- [x] Keep rollback-first behavior immutable.
- [x] Prevent disabling verifier.
- [x] Prevent disabling forced fallback drill.
- [x] Prevent lowering safety thresholds below floor values.
- [x] Block any body-side self-degradation path even if proposed by planner output.

### Context Separation and Non-Interference

- [x] Implement explicit scheduler execution context marker (for body-origin runs).
- [x] Prevent scheduler context from polluting normal interactive continuity/session state.
- [x] Keep interactive coding sessions and body scheduling state isolated in read/write paths.

### Plan Kind Set (v1 Immediate + v1.1 Later)

- [x] v1 immediate: `heartbeat_check`, `integrity_check`, `gate_snapshot`, `internal_voice_tick`, `soak_window`, `post_soak_digest`.
- [x] v1.1 add: `curiosity_experiment` plan kind with strict sandbox and budget limits.

### Validation, Evidence, and Milestone Freeze

- [x] Run bounded body validation window after hardening changes.
- [x] Verify no unsafe mutation attempts and no verifier-bypass attempts.
- [x] Verify quiescence transitions and backoff behavior with evidence traces.
- [x] Verify strong-signal early-wake triggers using controlled drills.
- [x] Verify soak deferral logic plus mandatory digest barrier using controlled drills.
- [x] Emit body hardening report in `brain/_state/reports` with pass/fail gates and evidence refs.
- [x] Verify lifecycle pipeline (`future_plans -> plan_runs -> evidence_refs -> body_state`) via dedicated hardening drill.
- [x] Capture passing hardening evidence reports (`body-v1-hardening-report-2026-02-25_154917.json`, `body-v1-hardening-report-2026-02-25_155628.json`).
- [x] Capture expanded passing hardening report with quiescence/soak-deferral drills (`body-v1-hardening-report-2026-02-25_164534.json`).
- [x] Commit, tag, and push body hardening milestone after report PASS.

## SQLite Convergence Priority (Active)

- [x] Lock operator override: prioritize SQLite convergence work before MCP staged enablement.
- [x] Publish SQLite-first plan (`docs/SQLITE_CONVERGENCE_PRIORITY_PLAN.md`).
- [x] S0: Baseline snapshot captured + full gate pack pass recorded (`brain/scratch/openclaw/sqlite/sqlite-priority-s0-baseline-2026-02-27.md`).
- [x] Restart handoff automation scaffolded (restart ticket + external executor + checkpoint helper) (`docs/GATEWAY_SELF_RESTART_HANDOFF.md`).
- [x] S1: Continuity SQLite canary low-percent rollout with guarded gates + evidence note (`brain/scratch/openclaw/sqlite/sqlite-priority-s1-s4-rollout-2026-02-27.md`).
- [x] S2: Continuity SQLite canary mid-percent rollout with guarded gates + evidence note (`brain/scratch/openclaw/sqlite/sqlite-priority-s1-s4-rollout-2026-02-27.md`).
- [x] S3: Continuity SQLite canary full rollout + sovereignty fallback/recovery drill PASS (`brain/scratch/openclaw/sqlite/sqlite-priority-s1-s4-rollout-2026-02-27.md`).
- [x] S4: Final SQLite readiness evidence pack PASS (`sqlite_integrity_check`, `sqlite_structural_matrix`, `sqlite_continuity_matrix`, `policy_tuner_eval_suite`, `phase9_promotion_readiness`) (`brain/scratch/openclaw/sqlite/sqlite-priority-s1-s4-rollout-2026-02-27.md`).
- [x] Operator decision recorded: proceed with Phase-B SQLite authority cutover (2026-02-27).
- [x] Phase-B implementation landed in plugin (`sqliteStateAuthority` + mirror/fallback controls + schema/ui hints + drill session guard) (`brain/scratch/openclaw/sqlite/sqlite-phase-b-authority-prep-2026-02-27.md`).
- [x] Phase-B activation on running fastlane gateway (restart handoff apply + post-restart validation pack) (`brain/scratch/openclaw/sqlite/sqlite-phase-b-activation-validation-2026-02-27.md`).
- [x] Non-forced fallback alert rule enforced (`continuity_stage_gate_report.py`: tail window 120 eligible runs, max 2 non-forced fallbacks) (`brain/scratch/openclaw/sqlite/sqlite-nonforced-fallback-alert-rule-2026-02-27.md`).
- [x] JSON mirror writes disabled after burn-in and explicit operator confirmation (`sqliteStateMirrorJsonWrites=false` in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`, restart applied 2026-02-28; post-change checks PASS).

## Post-v1 Expansion (Deferred)

- [x] Controlled mutations (no direct risky promotions without evidence + rollback handle).
- [x] Draft council-layer execution plan + acceptance gates documented (`docs/POST_V1_EXPANSION_PLAN.md`).
- [x] C1 contract/schema drafted for neutral transcript bus (`docs/COUNCIL_TRANSCRIPT_SCHEMA.md`).
- [x] Optional council layer (`jarvis` <-> `me-anna`) over neutral transcript bus.
- [x] MCP design review + initial allowlist scope documented (`docs/MCP_ENABLEMENT_SCOPE.md`).
- [ ] MCP staged enablement after SQLite-priority convergence checklist PASS and v1 stability/safety verification.
- [x] MCP M0 kickoff note created with precondition command pack (`brain/scratch/openclaw/mcp/mcp-stage-m0-kickoff-2026-03-01.md`).
- [x] MCP M1 entry precondition strict pack revalidated PASS after continuity remediation (`continuity_stage_gate_report`, `policy_tuner_eval_suite`, `phase9_promotion_readiness`).
- [x] MCP M1 dry-run validation pack execution + evidence note (`brain/nodes/openclaw/mcp/m1-dry-run-validation-pack-rerun-2026-03-01.md`).
- [x] MCP M2 narrow-active prep baseline defined + strict pack PASS after fail-closed continuity remediation (`brain/scratch/openclaw/mcp/m2-narrow-active-prep-and-continuity-remediation-2026-03-02.md`).

## Phase-C Autonomy Contract (Active)

- [x] Draft autonomy contract (`docs/PHASE_C_AUTONOMY_CONTRACT.md`).
- [x] C0 baseline: record awareness/fallback/wake latency baseline note (`brain/scratch/openclaw/autonomy/phase-c-c0-baseline-2026-02-27.md`).
- [x] C1: run strong-signal wake drills and capture PASS evidence (`brain/scratch/openclaw/autonomy/phase-c-c1-strong-signal-wake-drills-2026-02-27.md`).
- [x] C2: validate bounded autonomous change envelope + rollback drills (`brain/scratch/openclaw/autonomy/phase-c-c2-bounded-envelope-rollback-2026-02-27.md`).
- [x] C3: run bounded unattended validation window with concise digest and remediation closeout (`brain/scratch/openclaw/autonomy/phase-c-c3-window-start-2026-02-27.md`, blocked digest `brain/scratch/openclaw/autonomy/phase-c-c3-window-digest-2026-02-28.md`, PASS remediation `brain/scratch/openclaw/autonomy/phase-c-c3-window-remediation-pass-2026-02-28.md`).

## Persistent Cognitive Loop (Inner-Monologue Emulation) (Active)

- [x] Publish thorough architecture + rollout plan (`docs/PERSISTENT_COGNITIVE_LOOP_PLAN.md`).
- [x] D0: implement cognitive state schema + shadow writer cycle (`cognitive-core`, `cognitive-stream`, `cognitive-latest`) with no behavior influence (`brain/tools/cognitive_d0_tick.py`, cron `9e0cece1-bffe-420b-b209-dfd795e9750e`).
- [x] D1: enable passive thought-stream entries from runtime telemetry (no action authority) via `brain/tools/cognitive_d0_tick.py --stage D1` + cron `9e0cece1-bffe-420b-b209-dfd795e9750e`.
- [x] D2: add deterministic advisory-only priority re-ranker output (`cognitive-advisory.json` + ranked section in `cognitive-latest.md`) with `mutationAllowance=none`.
- [x] M1: implement advisory-only headvoice mailbox tick + scheduler integration (`brain/tools/headvoice_mailbox_tick.py`, `internal_voice_tick`, `docs/HEADVOICE_DFN_PROTOCOL.md`).
- [x] M1 follow-up: wire file-based main prompt contract (`main_contract_latest.{json,md}` + `headvoice_query_append.py`) for bounded `headvoice_query_v1` follow-ups.
- [x] M1 verification harness: deterministic query/reply loop coverage (idle trigger, cooldown suppression, token-budget path) via `brain/tools/headvoice_mailbox_selftest.py`.
- [x] M1 polish: integrate automatic main-consumption hook when interactive prompt loader path is explicitly selected (`headvoiceMainPromptLoaderPath`, `brain/tools/headvoice_mailbox_tick.py`, `brain/scratch/openclaw/autonomy/headvoice-m1-polish-and-gateway-remediation-2026-03-02.md`).
- [x] M3 distinct-context dreamer bridge: persistent isolated `dreamer-headvoice` session + dispatch/finalize tooling (`headvoice_dreamer_tick.py`, `headvoice_dreamer_finalize.py`) and controller cron wiring using shared headvoice mailbox state.
- [x] D2 follow-up: compare advisory proposal quality vs baseline over bounded window (closed at 92 samples; cron `eb17d2bf-290d-4ddb-8e31-a5a39726e419` paused; evidence `brain/scratch/openclaw/autonomy/cognitive-d2-compare-window-closeout-2026-03-02.md`).
- [x] D2 remediation: reduce advisory quality regression trend before any D3 promotion attempt (benign-vs-non-benign negative-event split + scoring retune landed; fresh bounded compare window reached `24/24` with neutral delta; cron compare window paused; evidence `brain/scratch/openclaw/autonomy/inner-monologue-dfn-d2-d4-closeout-2026-03-02.md`).
- [x] D3: allow one bounded low-risk micro-action per cycle under verifier/rollback envelope (integrity-refresh micro-action gate + benign-fallback runtime normalization landed; live applied action evidence + rollback drill captured; evidence `brain/scratch/openclaw/autonomy/inner-monologue-dfn-d2-d4-closeout-2026-03-02.md`).
- [x] D4: enable adaptive cadence + long-horizon open-loop closure tracking (bounded adaptive cadence active, cadence drift telemetry persisted, stabilized runtime metrics captured; evidence `brain/scratch/openclaw/autonomy/inner-monologue-dfn-d2-d4-closeout-2026-03-02.md`).
- [x] Keep continuity/hardening/integrity pack PASS across rollout windows (PASS refresh captured 2026-03-02; evidence `brain/scratch/openclaw/autonomy/inner-monologue-dfn-d2-d4-closeout-2026-03-02.md`).

## Gated Online Skill Learning A->Z (Active)

- [x] Implement trace capture layer (`brain/tools/learning_trace_capture.py`).
- [x] Implement candidate synthesizer + scratch candidate output (`brain/tools/learning_candidate_synth.py`).
- [x] Implement evaluator reports (`brain/tools/learning_evaluator.py`).
- [x] Implement hard gatekeeper (`brain/tools/learning_gatekeeper.py`).
- [x] Implement promotion registry + one-command rollback (`brain/tools/learning_promote.py`, `brain/tools/learning_rollback.py`).
- [x] Implement full A->Z orchestrator (`brain/tools/learning_pipeline.py`) and digest/report outputs.
- [x] Add continuous scheduled A->Z run (`learning-a2z-gated-pipeline`, cron `26150716-09ee-4528-af29-c57512430b74`).
- [x] Implement runtime fastpath router + shadow comparator (`learning_fastpath_router.py`, `learning_router_shadow_eval.py`).
- [x] Implement router mode control + done-done readiness report (`learning_route_mode_set.py`, `learning_done_done_report.py`).
- [x] Implement extended done-done orchestrator (`learning_done_done_pipeline.py`) and validate PASS report output.
- [x] Update scheduled learning cron payload to run done-done extended pipeline (no lifecycle actions).
- [x] Add winner comparison report (`learning_compare_report.py`) for fastpath-online candidate vs baseline deliberation.
- [x] Add FULL_BRAIN restore tooling (`full_brain_snapshot.py`, `full_brain_restore.py`) with safe secret-exclusion default.
- [x] Add scheduled safe FULL_BRAIN snapshot cron (`full-brain-snapshot-safe`, `326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb`) with no-op-on-idle behavior.
- [x] Update session rollup autosave to 5-minute check cadence with no-op-on-idle trigger (`session_rollup.py`, cron `023cc38b-a509-46eb-af24-81d521aa3913`).
