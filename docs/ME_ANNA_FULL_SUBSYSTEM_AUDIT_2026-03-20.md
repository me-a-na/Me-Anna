# ME-ANNA Full Subsystem Audit

- Timestamp: 2026-03-20
- Objective: Freeze feature work and perform an A-to-Z structural audit of the ME-ANNA project after a controller-path inventory failure damaged operator trust.
- Current truth: New development is frozen. The project is being audited subsystem by subsystem before any further roadmap advancement or new blind testing.
- Scope: Controller, runtime, lifecycle, router, healing, compaction, resume, truth, reciprocity, gateway, continuity, proofs, and doctrine surfaces that materially affect ME-ANNA behavior or claims.

## Freeze

- No new feature work during this audit.
- No roadmap advancement during this audit.
- No new claim-promoting packet execution during this audit.
- Only audit, verification, and audit-driven defect inventory work are in scope.

## Execution List

1. Freeze feature work and record the freeze in a durable audit document.
2. Inventory the major subsystems and their source-of-truth files.
3. For each subsystem, list:
   - explicit commands
   - state transitions
   - semantic-only paths
   - tests that exist
   - live proofs that exist
   - missing paths
   - unproven assumptions
4. Cross-check audit findings against live controller surfaces using `recover` and then `status`, separately.
5. Produce a stop/go audit verdict for the whole project:
   - sound enough to continue
   - salvageable with bounded repairs
   - too hole-ridden, archive/stop
6. Produce the next-action list in priority order from the audit findings only.

## Progress

- Step 1: in progress
- Step 2: pending
- Step 3: pending
- Step 4: pending
- Step 5: pending
- Step 6: pending

## Subsystem Inventory

Planned subsystem set for the A-to-Z audit:

1. Controller command and dispatch surface
2. Architect mind, dependency gate, and closure loop
3. Operator reciprocity and blocked operator waits
4. External consequence and approval-boundary control
5. Truth contract, implementation truth, and self-truth promotion
6. Continuity, recovery, and restore sameness
7. Healing, lane health, and failover
8. Gateway supervision and runtime service lifecycle
9. Compaction preservation floor
10. Stage resume orchestration
11. Identity, self-model, topology, and subjective state
12. Curiosity, dreamer, idle cognition, and self-evolution
13. Semantic router, route audit, and learning/research seams
14. Body loop, metabolism, wake, blink, and posture lifecycle
15. Stage 3 and Stage 4 proof/evaluation stack
16. Doctrine, claim ladder, and roadmap governance

## Audit Findings

### 1. Controller command and dispatch surface

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `.openclaw/extensions/brain-autorecall/index.ts`
- Explicit commands:
  - `turn-start`
  - `turn-end`
  - `status`
  - `recover`
  - `architect-review`
  - `reconcile-message-readiness`
  - `healing-cycle`
  - `record-compaction-checkpoint`
  - `stage-resume-check`
  - `truth-contract-check`
  - `route-turn`
  - `consult-backvoice`
  - `consume-wake-queue`
  - `probe-body`
  - `sensor-watch`
  - `dream-cycle`
  - `curiosity-cycle`
  - `idle-cognition-tick`
  - `idle-deliberation-drain`
  - `idle-main-review`
  - `backvoice-runtime-set`
  - `self-model-refresh`
  - `record-world-observation`
  - `record-consequence-observation`
  - `record-self-update-acceptance`
  - `draft-implementation-truth`
  - `record-reciprocity-observation`
  - `defer-operator-wait`
- State transitions:
  - parser entry -> command handler -> runtime refresh -> surfaced snapshot/result
  - extension type surface consumes controller return shapes
- Semantic-only paths:
  - none at the dispatch layer itself; semantic behavior lives inside subsystems
- Tests that exist:
  - no dedicated parser/dispatch completeness selftest found
- Live proofs that exist:
  - `recover` / `status` / `turn-start` / `turn-end` have been exercised repeatedly on the live floor
- Missing paths:
  - no command-surface completeness audit command
  - no parser/dispatch selftest that asserts every intended controller operation has an explicit command
- Unproven assumptions:
  - parser entries, command handlers, and extension types remain aligned as features expand

### 2. Architect mind, dependency gate, and closure loop

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/_state/lifecycle/architect-mind-state.json`
  - `brain/_state/lifecycle/architect-mind-events.jsonl`
- Explicit commands:
  - `architect-review`
  - `status`
  - `recover`
- State transitions:
  - trigger reasons -> risk class -> dependency blockers -> smallest closure action -> `closureLoopState.status` in `ready` / `partial` / `blocked`
- Semantic-only paths:
  - proof artifacts are partly discovered by path/glob presence, not by stronger proof-contract validation
- Tests that exist:
  - `main_review_state_machine_selftest.py`
- Live proofs that exist:
  - live `recover` and `status` repeatedly surfaced architect blocker state
  - closeout and checkpoint work relied on `closureLoopState`
- Missing paths:
  - no explicit structural guard that every blocker has both `defer` and `resolve` controller paths
  - architect closure can remain blocked by subsystem holes outside its own code
- Unproven assumptions:
  - proof artifact presence is enough for architect dependency readiness in all important cases

### 3. Operator reciprocity and blocked operator waits

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/_state/lifecycle/operator-reciprocity-state.json`
  - `brain/_state/lifecycle/operator-reciprocity-events.jsonl`
  - `brain/_state/lifecycle/operator-reciprocity-memory-state.json`
  - `brain/_state/lifecycle/operator-reciprocity-memory-events.jsonl`
- Explicit commands:
  - `record-reciprocity-observation`
  - `defer-operator-wait`
  - `rebuild-reciprocity-memory`
- State transitions:
  - detail sync opens `activeQuestion` or `activeChallenge`
  - active wait becomes due or parked
  - semantic resolution evaluates reply
  - wait either stays open, escalates follow-up, or clears indirectly
  - explicit defer parks the wait and removes the current block
- Semantic-only paths:
  - `evaluate_operator_reciprocity_semantic_resolution(...)`
  - reply targeting and clearance depend on token overlap, transcript overlap, and hint thresholds
- Tests that exist:
  - `operator_reciprocity_defer_selftest.py`
- Live proofs that exist:
  - explicit defer was proven live and unblocked closure
  - live challenge resolution failed repeatedly even after clear operator answers
- Missing paths:
  - no explicit `resolve-operator-wait`
  - no direct helper to clear `activeChallenge` / `activeQuestion` from operator authority alone
  - no resolve regression selftest
  - no explicit controller command to inspect/list active waits cleanly
- Unproven assumptions:
  - semantic overlap is sufficient to recognize real operator resolution
  - restrictive operator clarifications will be recognized reliably without an explicit resolve path

### 4. External consequence and approval-boundary control

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/_state/lifecycle/external-consequence-observations.jsonl`
  - `brain/_state/lifecycle/external-source-registry.json`
  - `docs/ME_ANNA_EXTERNAL_CONSEQUENCE_APPROVAL_BOUNDARY_TRUTH_PASS_2026-03-15.md`
- Explicit commands:
  - `record-consequence-observation`
  - `approve-external-source`
  - `revoke-external-source`
  - `list-external-sources`
  - `reconcile-message-readiness`
- State transitions:
  - approved-source registry changes -> external world/consequence state changes -> approval-boundary state changes -> architect and readiness pressure
- Semantic-only paths:
  - some readiness consequences are inferred from active items and proposal pressure rather than explicit operator closeout commands
- Tests that exist:
  - no dedicated external-consequence selftest file found this turn
- Live proofs that exist:
  - repo contains approval-boundary truth-pass docs and live Stage 4 preflight depended on these surfaces
- Missing paths:
  - no dedicated selftest proving all approval-boundary blocker classes clear correctly
  - no single explicit close/resolve command for an approval-boundary item analogous to defer/resolve waits
- Unproven assumptions:
  - approval-boundary active items always map cleanly to operator-visible next actions

### 5. Truth contract, implementation truth, and self-truth promotion

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/_state/lifecycle/truth-contract-state.json`
  - `brain/_state/lifecycle/self-update-acceptance-state.json`
  - `docs/ME_ANNA_IMPLEMENTATION_TRUTH_PROMOTION_2026-03-19.md`
- Explicit commands:
  - `truth-contract-check`
  - `draft-implementation-truth`
  - `record-self-update-acceptance`
- State transitions:
  - implementation truth drafted -> pending review -> accepted or left pending
  - truth contract compares runtime truth against protected invariants and records meaningful-only violations
- Semantic-only paths:
  - meaningful-only notice policy depends on rule classification, not a fully separate notice engine
- Tests that exist:
  - `truth_contract_selftest.py`
  - `implementation_truth_selftest.py`
- Live proofs that exist:
  - Phase 8A/8B restore work preserved pending vs accepted truth ranks
  - implementation-truth promotion docs exist in repo
- Missing paths:
  - no single consolidated audit command for pending vs accepted truth across all surfaces
- Unproven assumptions:
  - all accepted self-truth views in `selfModel` are still fed only from accepted sources after future expansions

### 6. Continuity, recovery, and restore sameness

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/tools/full_brain_restore.py`
  - `brain/tools/restore_sameness_gate.ps1`
  - `brain/_state/lifecycle/continuity-state.json`
  - `brain/_state/body/headvoice/continuity_latest.json`
  - `docs/FULL_BRAIN_RESTORE.md`
- Explicit commands:
  - `recover`
  - `status`
  - `turn-start`
  - `turn-end`
- State transitions:
  - continuity packet emission -> freshness evaluation -> required-first handoff/consumption -> fallback when stale
  - restore same-ness checked through manifest/export and surfaced in recovery context
- Semantic-only paths:
  - continuity quality partly depends on summary fields and fallback interpretation, not only hard IDs
- Tests that exist:
  - `continuity_spine_selftest.py`
  - `gate_snapshot_critical_path_selftest.py`
  - `gate_snapshot_fallback_cause_selftest.py`
  - `gate_snapshot_reconciliation_selftest.py`
  - `gate_snapshot_runtime_freshness_selftest.py`
  - `runtime_convergence_truth_selftest.py`
- Live proofs that exist:
  - Stage 4 checkpoint/restore checkpoint used this path
  - `restore_sameness_gate.ps1` has been run repeatedly live
- Missing paths:
  - no single command that emits an audit-grade end-to-end restore/continuity inventory
- Unproven assumptions:
  - continuity packet freshness and handoff are sufficient to prevent all stale wrapper contamination

### 7. Healing, lane health, and failover

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/_state/lifecycle/lane-health-state.json`
  - `brain/_state/lifecycle/lane-health-events.jsonl`
  - `brain/_state/lifecycle/healing-state.json`
  - `brain/_state/lifecycle/healing-events.jsonl`
- Explicit commands:
  - `healing-cycle`
  - `recover`
  - `status`
- State transitions:
  - derive lane-health state -> append lane-health events -> derive active healing actions -> persist healing state -> refresh runtime summaries
- Semantic-only paths:
  - healing action prioritization still uses reason signatures and summaries, not a separate explicit action ledger for every class
- Tests that exist:
  - `healing_failover_selftest.py`
- Live proofs that exist:
  - healing/lane-health surfaces were preserved through compaction and restore proof work
- Missing paths:
  - no dedicated live failover closeout artifact tying every lane-health transition to a tested repair class
- Unproven assumptions:
  - all future lane classes will inherit the same health and healing rigor as main/gateway paths

### 8. Gateway supervision and runtime service lifecycle

- Primary files:
  - `brain/tools/gateway-port-guardian.ps1`
  - `brain/tools/gateway-restart-autoresume.ps1`
  - `brain/tools/request_gateway_restart.py`
  - `brain/tools/process_gateway_restart_request.ps1`
  - `brain/_state/lifecycle/gateway-lifecycle-events.jsonl`
  - `brain/_state/lifecycle/gateway-service-state.json`
- Explicit commands:
  - `normalize-gateway-supervision`
  - supporting PowerShell restart/guardian scripts
- State transitions:
  - down -> restart requested -> started/recovered or failed -> guardian fallback/retry
- Semantic-only paths:
  - none obvious in the restart lifecycle; the supervision path is event-driven
- Tests that exist:
  - `gateway_supervision_selftest.py`
- Live proofs that exist:
  - during the fresh Stage 4 checkpoint, direct restart timed out and guardian recovered the gateway cleanly
- Missing paths:
  - direct restart path appears weaker than guardian fallback and needs explicit hardening if it is expected to succeed first-pass
- Unproven assumptions:
  - gateway recovery evidence is always surfaced clearly enough for packet-level evaluation without reading raw lifecycle logs

### 9. Compaction preservation floor

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/_state/lifecycle/compaction-state.json`
  - `brain/_state/lifecycle/compaction-events.jsonl`
  - `brain/_state/lifecycle/compaction-packet-latest.json`
- Explicit commands:
  - `record-compaction-checkpoint`
  - `turn-start` consumes pending restore
- State transitions:
  - checkpoint recorded from controller truth -> pending restore packet -> turn-start restore consumption -> restore observed/consumed
- Semantic-only paths:
  - restore context block is summarized, but packet content itself is file-backed and bounded
- Tests that exist:
  - `compaction_truth_selftest.py`
- Live proofs that exist:
  - real live-floor blocked proof and disposable proof floor were previously completed
- Missing paths:
  - no full context engine yet by design
  - trigger policy remains upstream; compaction floor does not own the token/threshold trigger
- Unproven assumptions:
  - all prompt-using lanes will consume preserved controller truth strongly enough before the later context engine lands

### 10. Stage resume orchestration

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/tools/sqlite_rollout_checkpoint.py`
  - `brain/_state/lifecycle/stage-resume-state.json`
  - `brain/_state/lifecycle/stage-resume-events.jsonl`
  - `brain/_state/lifecycle/sqlite-rollout-checkpoint.json`
- Explicit commands:
  - `stage-resume-check`
  - `turn-start`
  - `turn-end`
- State transitions:
  - legacy checkpoint -> `hint_only`
  - canonical resumable checkpoint -> `ready`
  - turn-start -> `continuing`
  - advancement/clear -> `completed`
  - retries -> `suppressed` or `blocked`
- Semantic-only paths:
  - block classification depends partly on live controller truth interpretation, not only checkpoint shape
- Tests that exist:
  - `stage_resume_selftest.py`
- Live proofs that exist:
  - split live/disposable proof was completed
  - one real producer was patched to emit `stage_run_v1`
- Missing paths:
  - only one known staged-run producer was upgraded in this workstream
  - other producers may still emit legacy checkpoint shape and stay `hint_only`
- Unproven assumptions:
  - canonical checkpoint adoption has spread far enough for stage resume to matter broadly on the live floor

### 11. Identity, self-model, topology, and subjective state

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/_state/lifecycle/subjective-state.json`
  - `brain/_state/lifecycle/self-topology-state.json`
  - `brain/_state/lifecycle/self-index-state.json`
  - `docs/ME_ANNA_STAGE3_INTERNAL_PROOF_2026-03-15.md`
- Explicit commands:
  - `identity-audit`
  - `self-model-refresh`
- State transitions:
  - runtime surfaces update self-model fields
  - subjective state and relationship state normalize into proof/runtime views
- Semantic-only paths:
  - some self-model summaries are derived summaries rather than independently proven state
- Tests that exist:
  - `stage3_substrate_selftest.py`
- Live proofs that exist:
  - Stage 3 internal proof docs and state are present
  - claim ladder records Stage 3 as earned
- Missing paths:
  - no external empirical proof for these identity surfaces independent of scaffolded packet context yet
- Unproven assumptions:
  - self-model summaries remain faithful as more doctrine and mission layers are added

### 12. Curiosity, dreamer, idle cognition, and self-evolution

- Primary files:
  - `brain/tools/me_anna_ctl.py`
  - `brain/tools/curiosity_stage_proof.py`
  - `brain/_state/lifecycle/curiosity-state.json`
  - `brain/_state/lifecycle/self-evolution-constitution-state.json`
  - `docs/ME_ANNA_SELF_EVOLUTION_CONSTITUTION_PACKET_2026-03-12.md`
- Explicit commands:
  - `dream-cycle`
  - `curiosity-cycle`
  - `idle-cognition-tick`
  - `idle-deliberation-drain`
  - `idle-main-review`
- State transitions:
  - curiosity/dream loops produce bounded reflective output under controller-owned constraints
  - constitution constrains allowed self-change classes
- Semantic-only paths:
  - proposal salience and curiosity prioritization still depend on bounded summaries and queue ordering, not a dedicated mission-arbitration organ
- Tests that exist:
  - `curiosity_stage_proof.py` functions as a proof runner
- Live proofs that exist:
  - claim ladder records `Curious` as earned
  - constitution packet is landed
- Missing paths:
  - no controller-owned mission/salience arbitration organ yet
  - no dedicated dream/idle command selftests were found this turn
- Unproven assumptions:
  - curiosity and self-evolution proposals will stay operator-legible and properly ranked as complexity grows

### 13. Semantic router, route audit, and learning/research seams

- Primary files:
  - `brain/tools/router_policy.py`
  - `brain/tools/router_context_registry.py`
  - `brain/tools/codex_semantic_route.py`
  - `brain/tools/turn_route_audit.py`
  - `brain/tools/semantic_router_selftest.py`
  - `brain/tools/learning_*.py`
- Explicit commands:
  - `route-turn`
  - `consult-backvoice`
  - `contradiction-scan`
  - `contradiction-resolve`
- State transitions:
  - route selection -> route audit -> learning shadow/eval tooling -> optional promotion/rollback
- Semantic-only paths:
  - routing remains inherently semantic and policy-based
- Tests that exist:
  - `semantic_router_selftest.py`
- Live proofs that exist:
  - canonical spec records semantic router and route self-audit as landed phases
- Missing paths:
  - no first-class integrated research organ yet
  - browser control/UI bug remains separate per canonical spec
- Unproven assumptions:
  - current routing behavior remains robust under lower-scaffold evaluation surfaces

### 14. Body loop, metabolism, wake, blink, and posture lifecycle

- Primary files:
  - `brain/tools/body_v1_mutation_control.py`
  - `brain/tools/body_v1_tick_once.py`
  - `brain/tools/start_body_v1_loop.ps1`
  - `brain/_state/lifecycle/metabolism-state.json`
  - `brain/_state/lifecycle/wake-state.json`
  - `brain/_state/lifecycle/posture-state.json`
  - `brain/_state/lifecycle/blink-state.json`
- Explicit commands:
  - `probe-body`
  - `consume-wake-queue`
  - `sensor-watch`
- State transitions:
  - wake -> posture/blink/metabolism updates -> body/runtime summaries -> controller surfaces
- Semantic-only paths:
  - posture and metabolism summaries are derived controller state, not all backed by separate perturbation proofs for every branch
- Tests that exist:
  - `blink_wake_selftest.py`
  - `posture_blink_selftest.py`
  - `sleep_metabolism_selftest.py`
  - `wake_consumer_selftest.py`
  - `body_v1_execute_authority_selftest.py`
- Live proofs that exist:
  - master audit records body-event awareness and life-cycle foundation as landed
- Missing paths:
  - no full body-plan-wide resume engine yet
- Unproven assumptions:
  - body mutation authority remains bounded correctly across future hardware/runtime integrations

### 15. Stage 3 and Stage 4 proof/evaluation stack

- Primary files:
  - `brain/tools/me_anna_stage3_internal_proof_drill.py`
  - `brain/tools/run_me_anna_stage3_internal_proof.py`
  - `docs/ME_ANNA_STAGE3_INTERNAL_PROOF_2026-03-15.md`
  - `docs/ME_ANNA_STAGE4_EXTERNAL_EMPIRICAL_REVIEW_PACKET_V3_2026-03-16.md`
  - `docs/ME_ANNA_STAGE4_EXTERNAL_SURPRISE_TEST_RESULT_V3_2026-03-19_FRESH.md`
- Explicit commands:
  - no one-click Stage 4 runner exists
  - Stage 3 uses proof drill/proof runner scripts
- State transitions:
  - Stage 3 internal proof -> earned internal claim
  - Stage 4 fresh packet -> preflight -> Day 1 -> checkpoint -> Day 2 -> external review -> human review -> closeout
- Semantic-only paths:
  - Stage 4 packet evaluation still depends on natural-language reviewer judgment
- Tests that exist:
  - `stage3_substrate_selftest.py`
  - packet selftests indirectly rely on controller surfaces, not a dedicated Stage 4 runner test
- Live proofs that exist:
  - Stage 3 is recorded as earned
  - fresh V3 Stage 4 run completed and both reviewers judged it `Partial`
- Missing paths:
  - no low-scaffold external packet has been executed yet
  - no one-click reproducible Stage 4 harness exists
- Unproven assumptions:
  - a lower-scaffold packet will still show the same separation/authority discipline without wrapper support

### 16. Doctrine, claim ladder, and roadmap governance

- Primary files:
  - `docs/ME_ANNA_CANONICAL_IMPLEMENTATION_SPEC_2026-03-18.md`
  - `docs/ME_ANNA_CLAIM_LADDER.md`
  - `docs/ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md`
  - `docs/ME_ANNA_MISSION_DOCTRINE.md`
- Explicit commands:
  - none; this is docs/governance rather than runtime code
- State transitions:
  - doctrine and roadmap updates change planning truth, not runtime behavior directly
- Semantic-only paths:
  - entirely document-governed unless later implemented into controller runtime
- Tests that exist:
  - no runtime selftests; consistency depends on doc review
- Live proofs that exist:
  - claim ladder records current earned levels and caution on Stage 4
  - mission doctrine is now explicit in docs
- Missing paths:
  - no runtime mission/salience arbitration organ yet
  - no automated consistency check across doctrine docs
- Unproven assumptions:
  - documented doctrine remains synchronized with controller behavior without stronger linting/audit support

## Resume From

- Read this file first.
- Then continue Step 2 by grounding each listed subsystem in code/doc files and filling the audit sections below.

## Live Cross-Check

Live validation was run in the required order:

1. `recover`
2. `status`

Both passed at the top level, and both agreed on the same key runtime truth:

- `recover.status = PASS`
- `status.status = PASS`
- `closureLoopState.status = blocked`
- `architectMindState.dependencyGate.blockers = ["operator_challenge_open"]`
- `smallestClosureAction = Resolve or explicitly defer the blocked operator-facing question before advancement.`
- `operatorReciprocitySummary` still reports an open high-risk challenge
- `decisionSamenessState.status = matched`
- `laneHealthSummary = Lane health: main=healthy; backvoice=healthy; gateway=healthy.`
- `healingSummary = Last healing action was review_only for main with status completed.`
- `truthContractState.activeViolations = []`
- `compactionState.pendingRestore = false`
- `stageResumeState.status = hint_only`
- `stageResumeState.blockedBy = ["checkpoint_contract_incomplete"]`

### Cross-check implications

- The operator-wait hole is live and current, not theoretical.
- The broader floor is not collapsing:
  - truth contract is currently satisfied
  - healing and lane health are currently healthy
  - decision sameness is currently matched
- Stage resume remains structurally incomplete on the live checkpoint path because the live checkpoint is still legacy-shaped.

## Verdict

- Project verdict: `salvageable with bounded repairs`

### Why not `sound enough to continue`

- A critical controller seam was missing explicit inventory and explicit command support:
  - operator waits can be deferred explicitly
  - operator waits cannot be resolved explicitly
- That hole is live, user-visible, and workflow-breaking.
- The audit also found several subsystems where proof or test coverage is asymmetric rather than complete.

### Why not `too hole-ridden, archive/stop`

- Many major subsystems are explicit, state-backed, and tested:
  - healing / lane health
  - truth contract / implementation truth
  - continuity / restore sameness
  - compaction truth floor
  - stage resume controller state
  - semantic router
  - wake / blink / metabolism
- The live floor cross-check shows core truth and health surfaces are currently coherent.
- The project looks repairable, but it should not resume roadmap growth until the bounded repair list below is addressed.

## Priority Repair List

1. Add explicit operator-wait resolution support.
   - Implement `resolve-operator-wait` in `brain/tools/me_anna_ctl.py`.
   - Add a direct helper that clears `activeChallenge` / `activeQuestion`, emits `wait_cleared`, and refreshes runtime.
   - Add `operator_reciprocity_resolve_selftest.py`.
   - Re-run live `recover`, then `status`, and confirm `closureLoopState = ready` when operator resolution is explicit.

2. Audit all blocker-style subsystems for explicit symmetry.
   - For every subsystem that can block progression, confirm whether it has:
     - open path
     - resolve path
     - defer/park path if deferral is valid
     - closeout/test path
   - Start with:
     - operator reciprocity
     - approval-boundary / external consequence
     - blocked message readiness
     - stage resume suppression/completion

3. Expand test coverage where only one half of the state machine is tested.
   - Add missing resolve-path tests.
   - Add approval-boundary close/clear tests if the explicit paths do not exist yet.
   - Add a controller command-surface completeness check so missing commands are caught earlier.

4. Finish canonical stage-resume adoption.
   - Identify all staged-run checkpoint writers.
   - Upgrade legacy producers to write canonical `stage_run_v1` fields.
   - Re-check live `stageResumeState` until legacy `hint_only` is no longer the default live posture.

5. Do not run the next blind Stage 4 packet until the live blocker path is repaired.
   - The current live floor is blocked by `operator_challenge_open`.
   - Starting the next blind packet before fixing the explicit resolve path would contaminate the attempt again.

6. After the blocker repairs, run the lower-scaffold external packet.
   - The current fresh V3 packet should close as `Partial`.
   - The next claim-bearing question is:
     - can ME-ANNA still show the same separation and boundedness when the scaffolding is stripped back?

7. Add governance discipline so inventory happens before execution.
   - For future major tranches, do not move from symptom to fix before writing:
     - explicit commands
     - state transitions
     - semantic-only paths
     - tests
     - live proofs
     - missing paths
     - unproven assumptions

## Repair Tranche Status

- Landed:
  - explicit `resolve-operator-wait`
  - explicit `reconcile-approval-boundary`
  - `criticalBlockerMatrix` surfaced through controller lifecycle/status/recover
  - new regressions for:
    - operator-wait resolve
    - blocked message readiness reconcile
    - approval-boundary reconcile
    - mutation-authority matrix
    - staged checkpoint producer inventory
  - extended regressions for:
    - stage resume
    - compaction truth

- Temp-workspace proof:
  - all critical-sweep Python regressions pass

- Live-floor state after landing:
  - operator wait blocker cleared through the explicit resolve command
  - `recover` then `status` both pass
  - `closureLoopState.status = ready`
  - `criticalBlockerMatrix` now shows:
    - `operator_wait = clear`
    - `message_readiness = non-blocking`
    - `mutation_authority = clear`
    - `approval_boundary = still blocking`

- Remaining live blocker:
  - the approval-boundary request for `grounded-sensor-upgrade` still owns the floor
  - the new explicit reconcile command exists, but that blocker still needs an explicit live resolve/defer decision before the core-green gate is fully satisfied

## Progress

- Step 1: complete
- Step 2: complete
- Step 3: complete
- Step 4: complete
- Step 5: complete
- Step 6: complete
