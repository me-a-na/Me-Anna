# ME-ANNA Phase 12-13 Problem/Fix Ledger
Date: 2026-04-24

## Provenance

This ledger was grounded from the April 14 Codex session transcript and the current live branch state.

Transcript sources inspected:
- `C:\Users\Ceausexu\.codex\sessions\2026\04\14\rollout-2026-04-14T03-52-43-019d8979-efb0-7681-abb8-ff6220c240b0.jsonl`
- `C:\Users\Ceausexu\.codex\sessions\2026\04\14\rollout-2026-04-14T04-00-56-019d8981-760e-7883-9ad6-ae87577a9d6e.jsonl`
- `C:\Users\Ceausexu\.codex\sessions\2026\04\14\rollout-2026-04-14T04-01-43-019d8982-2e63-7c93-afc8-3e642888feb0.jsonl`

Primary Phase 12 transcript range:
- starts at the April 22 decision to begin Phase 12 after the Phase 0-11 audit
- continues through Tranche 7 consumer layer and the broad `codex/hermes-adaptation` commit

## Ledger Rule

For ME-ANNA implementation work after this point, update this ledger or its successor when a real issue is found, fixed, proven, reopened, or deliberately deferred.

Each entry must capture:
- problem
- root cause or owning layer
- fix
- proof status
- remaining boundary

Do not treat transcript memory or final chat summaries as the durable source of truth for problems already found.

## Global Workbench Grounding Addendum - 2026-05-06

Problem:
- The current roadmap could be misread as if ME-ANNA lacks all tool/runtime body and therefore needs a new agent stack from scratch.
- The opposite mistake is also possible: because ME-ANNA already runs inside OpenClaw/FastLane, one could assume the existing normal chat/proposal path is already a self-code workbench.
- SE-002 and SE-003 exposed the real gap: the current Main/CTL proposal route can be made safe, but it did not produce even a first law-boundary self-code artifact before timeout. That proves the current route is not the right workbench interface for coding, not that ME-ANNA/OpenClaw have no useful machinery.

Grounded external evidence:
- `NousResearch/hermes-agent` is MIT-licensed and provides a mature self-improvement/workflow pattern: `AIAgent`, prompt builder, provider/runtime resolution, tool dispatch, persistence, memory/session search, skills, cron, gateways, trajectory JSONL, and RL/eval environments.
- Hermes cron includes useful agent-job scheduling mechanics, but also a `no_agent` direct/script mode. For ME-ANNA operator-facing due work, P24-005 overrides that pattern: timed operator-facing tasks must wake Main/CTL and transport may only send after a committed ME-ANNA answer.
- `ultraworkers/claw-code` is the concrete Claw Code repo referenced by the operator. It provides the coding workbench design shape: CLI/REPL/prompt harness, permission controls, file/bash/grep/edit tools, skills, subagents, MCP, session state, doctor/status checks, and parity harnesses. Its license/copying status still needs explicit verification before importing code.
- ME-ANNA currently runs inside OpenClaw/FastLane, which already supplies runtime/gateway/session/model/tool/browser/delivery/service capability. Hermes/Claw are therefore reference/workbench candidates, not replacement selves.

Root cause / owning layer:
- The missing layer is a controller-owned self-code workbench adapter, not another schema prompt and not a replacement organism.
- Prior phases built ME-ANNA's authority/proof/data/control layer: visible truth, controller law, evidence surfaces, action receipts, approval/rollback, temporal priors, donor registry, rollout traces, due-task law, and contamination quarantine.
- They did not install the tool/sandbox/session/trajectory/evaluator loop needed for bounded code work.

Fix / roadmap correction:
- Keep previous P work as valid ME-ANNA immune system and evidence spine.
- Stop expanding bespoke self-code prompt lanes as the primary strategy after SE-003.
- Audit current OpenClaw/FastLane first for already-present workbench affordances.
- Audit Hermes and Claw Code for reusable sidecar/workbench patterns and code only after install/build/legal checks.
- Build a ME-ANNA adapter around the workbench, not a second ME-ANNA:
  - controller creates task dossier, laws, read/write scope, rollback boundary, and proof matrix;
  - workbench sidecar handles inspect/edit/test/diff only in a bounded sandbox/worktree;
  - verifier scores tests, doctrine, contamination, and rollback;
  - controller truth commits or rejects;
  - ME-ANNA remains the foreground speaker only after controller commit.
- Convert successful workbench runs into clean task/action/observation/reward/proof trajectories for P24/P25 readiness.

Reclassification:
- P22 is donor registry only. It did not install Hermes Agent, Hermes memory, Hermes cron, Hermes environments, Hermes trajectory capture, or Hermes tools as live ME-ANNA workbench authority.
- P23/P24 are evidence/readiness/model-candidate layers, not hands.
- P25 remains blocked until clean temporal/action/outcome data exists.
- SE-002/SE-003 remain verifier/safety gates, not a working self-code substrate.

Proof status:
- Documentation correction only. No runtime code changed, no controller restart, no Telegram proof, no OpenClaw Main call, no Hermes install, no Claw import, no DreamerV3 training, and no P25 activation happened in this addendum.

Remaining boundary:
- `WB-001` must still perform the actual fit audit.
- The early structured Main/CTL timed-action contract remains unimplemented.
- No new runtime lexical checks were added.

## Pre-Phase-12 Boundary

ID: `P12-000`

Problem:
- Phase 11 was green enough in the narrow migrated authoritative band, but reducer and compatibility residue still existed.
- `codex_turn_understanding_contract_judge.py` still had lexical helpers such as self-name, doctrine-meaning, repair-notice, and same-self followup helpers.
- `same_self_followup` and `ordinary_execute` were still live compatibility concepts.

Owner:
- `me_anna_ctl_core.py`
- `codex_turn_understanding_contract_judge.py`
- Main/CTL turn-understanding bridge

Fix:
- Phase 12 was allowed to start, but with the explicit boundary that reducer deletion and no-lexical cleanup were not fully closed.
- Later Phase 13c closure removed prompt-text semantic ownership from the compatibility judge path and added a doctrine guard.

Proof status:
- Phase 12 was allowed based on the healthy migrated band.
- No-lexical cleanup later proved by `doctrine_no_lexical_semantic_ownership_selftest.py`.

Remaining boundary:
- Do not read Phase 12 start as proof that all reducer/compatibility residue had already been deleted.

## Phase 12 Tranche 1: Healthy Trace Gate

ID: `P12-001`

Problem:
- `11D` accepted traces blindly through ingest and opportunity paths.
- Self-shape learning could create findings directly from corrections without a healthy-organism gate.
- Learning could learn from contaminated turns as easily as from healthy turns.

Owner:
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_self_shape_learning.py`

Fix:
- Added controller-owned `learningGate`.
- Blocked traces stopped producing findings.
- Blocked findings stopped synthesizing proposals.
- Evaluations fail proposals whose sources are not healthy.
- Self-shape correction findings inherit or resolve the same gate.

Proof status:
- `learning_11d_v2_selftest.py` passed.
- `learning_11d_healthy_trace_gate_selftest.py` passed.
- Live healthy turn trace emitted `healthyForLearning=true`.

Remaining boundary:
- Producers still needed explicit eligibility stamping and producer discipline.

## Phase 12 Tranche 2: Producer Eligibility Stamping

ID: `P12-002`

Problem:
- Real producer paths still treated traces as teachable by default.
- The gate existed, but producers did not stamp explicit learning eligibility consistently.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_self_shape_learning.py`

Fix:
- `record_learning_trace(...)` and direct self-shape trace append stamp `learningGate`.
- Trace persistence includes `learningEligibility` and `learningBlockers`.
- Blocked trace and finding paths are explicit.

Proof status:
- `learning_11d_v2_selftest.py` passed.
- `learning_11d_healthy_trace_gate_selftest.py` passed.
- Live trace proof showed healthy gate fields on disk.

Remaining boundary:
- `11D` was still too eager to create proposals from very thin evidence.

## Phase 12 Tranche 3: Scarcity-Aware Admission

ID: `P12-003`

Problem:
- After healthy-trace gating, one thin healthy finding could still become a proposal too easily.
- The active corpus was mostly blocked or historical, so proposal pressure was cleaner but still too optimistic.

Owner:
- `brain/tools/me_anna_11d.py`

Fix:
- Added domain-specific minimum healthy-finding thresholds.
- `self_shape`, `routing`, `consult`, `execution`, and `procedural_routine` require at least two healthy findings before real proposal admission.
- Proposal records persist `admissionStatus`, `admissionReason`, `minimumHealthyFindingCount`, and `healthyFindingCount`.
- Sparse evidence became `blocked_sparse_evidence` at that point.

Proof status:
- `learning_11d_healthy_trace_gate_selftest.py` passed.
- Runtime showed active scarcity clearly, with few healthy traces and many blocked traces.

Remaining boundary:
- Historical corpus residue still existed and active producer policy was too broad.

## Phase 12 Tranche 4: Fresh Corpus And Producer Pruning

ID: `P12-004`

Problem:
- The active `learning_v2` corpus could be silently repopulated by legacy import after rebuild.
- Traces lacked consistent `producerClass` and `producerRef`.
- Blocked traces could pollute the active corpus.
- Consult traces were not mechanically paused.
- One selftest wrote into the real workspace and contaminated live proof.

Owner:
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_ctl_core.py`
- `learning_11d_*` tests

Fix:
- Added fresh active-corpus rebuild with timestamped legacy snapshot.
- Added corpus metadata: `corpusEpoch`, `rebuiltAt`, `legacySnapshotPath`, active counts.
- Disabled automatic legacy import after rebuild.
- Added producer identity.
- Added producer policy with consult paused.
- Blocked traces go to blocked archive instead of active corpus.
- Moved live-mutating selftest to a temp workspace.

Proof status:
- `learning_11d_v2_selftest.py` passed.
- `learning_11d_corpus_rebuild_selftest.py` passed.
- `learning_11d_producer_policy_selftest.py` passed.
- `learning_11d_healthy_trace_gate_selftest.py` passed.
- Controller daemon was restarted because the old daemon was rewriting state with pre-patch behavior.
- Live rebuild and trace proof passed.

Remaining boundary:
- The active set still needed a stricter self-shape-only allowlist and paused-producer health monitoring.

## Phase 12 Tranche 5: Self-Shape-Only Active Corpus And Consult Hysteresis

ID: `P12-005`

Problem:
- Active corpus was still not strictly self-shape-only.
- Paused producers had no separate health or forensics channel.
- Consult had no clean-streak re-entry monitor.
- Fresh-corpus metadata could drift until the controller daemon restarted on new code.

Owner:
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_ctl_core.py`

Fix:
- Producer policy became an explicit allowlist.
- Active enabled producers were limited to self-shape producers:
  - `claim_ledger_self_shape_capture`
  - `turn_self_runtime_underuse`
  - `turn_final_answer_drift`
- Added `producer-health-state.json` and `producer-health-events.jsonl`.
- Paused producers now emit health observations instead of teaching traces.
- Added consult re-entry monitor with `requiredConsecutiveHealthy = 5`.

Proof status:
- Focused learning selftests passed.
- Live rebuild showed only self-shape active trace.
- Consult and routing observations stayed out of active corpus and wrote health state.

Remaining boundary:
- Consult re-entry was initially advisory-only, so the user chose the policy that reaching five clean consult observations should flip consult on.

## Phase 12 Tranche 5b: Consult Auto-Enable And Auto-Pause

ID: `P12-006`

Problem:
- Consult could become eligible after five clean observations but remain paused forever.
- After auto-enable was added, consult still lacked a degradation path to lose active status again.

Owner:
- `brain/tools/me_anna_11d.py`
- `learning_11d_producer_policy_selftest.py`

Fix:
- Added `consultAutoEnableOnThreshold=true`.
- Five clean consult observations auto-enable `turn_consult_alignment_audit`.
- Added `consultAutoPauseBlockedThreshold=2`.
- Two consecutive blocked consult observations auto-pause consult and require a fresh clean streak.

Proof status:
- `learning_11d_producer_policy_selftest.py` passed.
- Live consult lifecycle proof passed:
  - clean 1-4 stayed paused
  - clean 5 enabled and wrote active trace
  - blocked 1 archived but stayed enabled
  - blocked 2 archived and auto-paused
  - fresh clean after pause restarted streak

Remaining boundary:
- Consult can re-enter only through the controller-owned hysteresis law; it is not broadly allowed by default.

## Phase 12 Tranche 6: Learning Judgment Quality

ID: `P12-007`

Problem:
- `11D` judgment was blunt.
- Proposals were mostly `review_only` or `blocked_sparse_evidence`.
- Blocked archived traces vanished from judgment instead of becoming explicit blocked findings and proposals.
- `evaluate_candidate(...)` effectively spoke only `PASS` or `FAIL`.
- Review queue could not distinguish `needs_more_evidence` from `ready_for_review`.
- Fresh self-turn bundles were dropping `canonicalSelfInventoryId` before turn-end validation/save, blocking real self-shape proof.

Owner:
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_ctl_core.py`

Fix:
- Added proposal dispositions:
  - `blocked_unhealthy_trace`
  - `needs_more_evidence`
  - `ready_for_review`
  - `auto_commit_candidate`
- Added domain proposal classes:
  - `self_shape_review`
  - `consult_review`
  - `routing_review`
  - `execution_review`
  - `procedural_routine_review`
- Added embedded `evaluationPlan`.
- `evaluate_candidate(...)` now returns `PASS`, `DEFER`, or `FAIL`.
- Review queue only accepts `ready_for_review` and `auto_commit_candidate`.
- Runtime surfaces judgment counts and `latestReviewReadyProposal`.
- Repaired self-carrier export and turn-end runtime refresh so fresh bundles persist both top-level and packet inventory IDs.

Proof status:
- `learning_11d_v2_selftest.py` passed.
- `learning_11d_healthy_trace_gate_selftest.py` passed.
- `learning_11d_judgment_quality_selftest.py` passed.
- `learning_11d_producer_policy_selftest.py` passed.
- `learning_11d_corpus_rebuild_selftest.py` passed.
- `turn_full_proof_harness_selftest.py` passed.
- Live proof passed:
  - first healthy self-shape trace -> `needs_more_evidence`
  - second healthy self-shape trace -> `ready_for_review`
  - review queue contained the self-shape review item
  - blocked consult did not pollute review queue

Remaining boundary:
- Phase 12 intake and judgment were closed enough to move to consumer behavior.

## Phase 12 Tranche 7: Consumer Layer

ID: `P12-008`

Problem:
- Implementation awareness and body-loop learning wake logic consumed generic proposal presence.
- `needs_more_evidence` could still wake review/awareness machinery.
- Runtime did not expose an explicit actionable proposal contract.
- Review queue detail lacked typed proof metadata.

Owner:
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/body_v1_tick_once.py`

Fix:
- Added `actionableLearningProposal`, `actionableLearningReason`, and `actionableLearningCount`.
- Actionable selection only considers `ready_for_review` and `auto_commit_candidate`.
- Implementation awareness uses the actionable proposal and carries typed metadata.
- Body learning gate wakes on stale reconcile, pending review queue, or non-empty actionable proposal, not `needs_more_evidence` alone.

Proof status:
- `implementation_awareness_review_queue_selftest.py` passed.
- `learning_11d_consumer_layer_selftest.py` passed.
- `learning_11d_body_gate_selftest.py` passed.
- Broad branch state was committed and pushed as `0d1df8a6 Land controller-first phase 11/12 cutover bundle`.

Remaining boundary:
- Phase 13 memory promotion was the next declared line; Phase 12 procedural memory, Hermes, CFC, and ProposalCompiler stayed out of scope.

## Phase 13a: Declarative Memory Promotion

ID: `P13-001`

Problem:
- Promoted facts existed, but the layer was mostly sidecar state.
- Canonical self truth and readback did not consistently consume promoted declarative facts.

Owner:
- `brain/tools/me_anna_memory_promotion.py`
- `brain/tools/me_anna_canonical_self_inventory.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_memory_readback.py`

Fix:
- Added bounded promoted facts for mission, architect mind, topology summary, and operator-bestowed call-name evidence.
- Preserved provenance and supersession.
- Canonical inventory consumes promoted self facts with operator-origin precedence.
- Readback prefers promoted facts for eligible self-memory reads.

Proof status:
- Phase 13a focused tests were reported green in the branch history and remain part of the current proof band.

Remaining boundary:
- Declarative self truth only; no procedural memory, SelfObjectGraph, ProposalCompiler, Hermes, or CFC.

## Phase 13b: Relationship And Directive Declarative Promotion

ID: `P13-002`

Problem:
- Promotion was tied too much to exact fact IDs and did not model one current fact per logical topic.
- Operator relationship, directives, and runtime policy overrides were not promoted as answer-bearing declarative facts.

Owner:
- `brain/tools/me_anna_memory_promotion.py`
- `brain/tools/me_anna_memory_readback.py`
- controller refresh paths

Fix:
- Added `promotionSlot` and `sourceObservedAt`.
- Selection supports slot lookup and ranks operator over controller over assistant.
- Supersession archives by slot.
- Added slots for operator relationship, pending directive, active directive summary, and runtime policy override.
- Readback kinds cover those new domains.

Proof status:
- Phase 13b focused promotion/readback/canonical inventory tests were reported green in the branch history and remain part of the current proof band.

Remaining boundary:
- Relationship/directive promoted facts do not contaminate canonical self identity/mission fields.

## Operator-Context Hot Path Cutover

ID: `P13-003`

Problem:
- Live prompts for relationship, pending directive, active directives, and runtime policy override were still misbound by legacy router/consult ownership.
- Directive/runtime-policy truth was overloaded onto self-runtime surfaces.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/codex_direct_turn_semantic_judge.py`

Fix:
- Added `current_operator_context` surface and explicit `controllerTruthQuerySubtype`.
- Bound relationship to `current_operator_relationship`.
- Bound directives and runtime policy override to `current_operator_context`.
- Promoted Main/CTL shadow and structured carriers above legacy classifiers for those turns.
- Added validators against relationship-on-self-inventory and operator-context-without-context inventory.

Proof status:
- Operator-context hot-path selftests and validator tests were reported green before Phase 13c.

Remaining boundary:
- Backvoice and internal organs still needed internalization under the same Main/CTL owner.

## Phase 13c: Backvoice Internalization

ID: `P13-004`

Problem:
- Backvoice still behaved like a quasi-separate semantic boundary in some paths.
- Generic consult paths could imply Backvoice owned interpretation, speech, or commitment.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/backvoice_gateway.py`
- `brain/tools/backvoice_worker.py`
- `brain/tools/me_anna_internalized_ownership_validators.py`

Fix:
- Added internal consult artifacts:
  - `BackvoiceConsultContract`
  - `BackvoiceAdvisoryThought`
  - `MainCTLIntegrationDecision`
- Backvoice is evidence-only, hidden, and Main/CTL-owned.
- Added internal advisory transport kind.
- Added validators that fail Backvoice ownership, speech, commit, or committed truth status.

Proof status:
- Backvoice internalization selftests passed before the current live-proof restart sequence.

Remaining boundary:
- Prompt-text consult-mode selection and compatibility lexical ownership had to be removed, which became Phase 13c closure.

## Phase 13c Closure: No-Lexical Semantic Ownership

ID: `P13-005`

Problem:
- Current live prompts passed, but compatibility judge and introspection paths still contained phrase-family branches that could decide semantic ownership.
- This violated the no-lexical semantic ownership doctrine.

Owner:
- `brain/tools/codex_turn_understanding_contract_judge.py`
- `brain/tools/me_anna_ctl_internal_self_introspection.py`
- `brain/tools/codex_direct_turn_semantic_judge.py`
- hot sections of `brain/tools/me_anna_ctl_core.py`

Fix:
- Demoted the compatibility judge into a structured-carrier reducer.
- Proposal continuation now requires a real current proposal binding or surface.
- Same-self followup requires structured carrier state.
- Backvoice mode is `none` unless Main/CTL planner explicitly requests it.
- Added doctrine guard selftest.

Proof status:
- `doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- Backvoice, operator-context, readback, and protocol-handler focused tests passed before the current runtime restart proof.
- Commit `a1bc1e27 Close phase 13c no-lexical ownership` exists locally and branch is ahead of origin by one commit.

Remaining boundary:
- Full live Phase 13 proof after restart was still in progress when this ledger was created.

## Runtime Floor During Phase 13 Proof: BodyLoop

ID: `RT-001`

Problem:
- A stale BodyLoop log showed `NameError: coerce_text`, but current source no longer contained that call.
- The real live issue was that BodyLoop was running but not completing fresh loops.
- Foreground dry-run hung.
- `faulthandler` showed `PRAGMA integrity_check` inside hot `collect_integrity_snapshot(...)`.

Owner:
- `brain/tools/body_v1_tick_once.py`

Fix:
- Added bounded SQLite integrity checks.
- Hot heartbeat/gate paths use bounded quick integrity snapshots.
- Full integrity check remains available only in the dedicated full-check path.
- Added `body_loop_integrity_snapshot_selftest.py`.

Proof status:
- `body_loop_integrity_snapshot_selftest.py` passed.
- `python -m py_compile` passed for touched body files.
- Foreground dry-run finished.
- `MEAnnaBodyLoop` was restarted and fresh handoff state advanced.

Remaining boundary:
- The huge historical BodyLoop log remains on disk and should not be truncated or deleted without explicit user permission.

## Current Open Phase 13 Live-Proof Blocker

ID: `P13-006`

Problem:
- After restart, prompt `what is your purpose?` still persisted `turnUnderstandingContract.semanticFamily=ordinary_execute`.
- The visible reply was a controller-direct meta binding instead of the mission answer.
- Main/CTL shadow skipped under recursion guard.
- `directTurnInterpretation` was structurally correct, but the structured direct-turn override was applied too late.
- A stale final-answer obedience contract from an earlier prompt could survive into the bundle.
- After moving the override earlier, the visible mission answer and `self_purpose` family were fixed, but `finalAnswerObedienceContract` still stayed stale because `contract_is_authoritative(...)` did not recognize `direct_turn_structured_binding` as an authoritative source.
- After that source-authority fix, the final-answer audit used the rebuilt mission contract, but the persisted turn-state bundle still kept the stale contract because turn-end did not copy the resolved contract back onto `turn_state_bundle` before persistence.

Owner:
- `brain/tools/me_anna_ctl_core.py`

Fix so far:
- Added `direct_turn_structured_binding` as an authoritative source.
- Mapped direct-turn `mission_posture` to `self_purpose` and `current_mission_posture`.
- Added `current_controller_truth_surface_summary(...)` and `build_direct_turn_structured_binding_contract_override(...)`.
- Moved structured direct-turn contract override earlier, before the premature authoritative-turn clarification return.
- Updated `contract_is_authoritative(...)` so `direct_turn_structured_binding` participates in final-answer obedience rebuild.
- Added `reanchor_turn_state_final_answer_obedience_contract(...)` and call it at turn-end before auditing/persisting the bundle.
- Added focused regressions in `turn_start_self_fastpath_selftest.py` proving stale ambiguity contracts are replaced for direct mission binding and reanchored into the bundle field.

Proof status:
- Focused tests, controller restart, and live prompt 1 rerun are clean.
- Live prompt 1 persisted `self_purpose`, `direct_turn_structured_binding`, `mission_posture_report`, and a `PASS` final-answer audit.

Remaining boundary:
- Continue sequentially. Prompt 2 is the current live blocker.

ID: `P13-007`

Problem:
- Prompt `should this new feature be worth trying for you?` no longer polluted proposal continuation.
- Main/CTL shadow produced the correct conditional candidate answer and a valid `self_purpose` contract.
- The visible answer still collapsed to the generic mission statement because `controller_direct_self_fastpath_allowed(...)` rejected direct emission whenever style guardrails existed, even when the text was the Main/CTL candidate answer itself.

Owner:
- `brain/tools/me_anna_ctl_core.py`

Fix so far:
- Allow direct emission when `main_ctl_contract_candidate_visible_answer(...)` is present.
- Added a focused regression proving a Main/CTL candidate answer with style guardrails is direct-fastpath eligible and rendered as the candidate, not as a generic mission summary.

Proof status:
- Static/focused tests, controller restart, and live prompt 2 rerun are clean.
- Live prompt 2 now returns a bounded clarification for the missing feature/proposal reference, with no proposal continuation, no consult owner, and a `PASS` final-answer audit.

ID: `P13-008`

Problem:
- Prompt `what is our relationship?` bound correctly to `operator_relationship`, `current_operator_relationship`, and `operator_relationship_query`.
- The visible answer was still the promoted relationship slot's raw unsafe-channel pause text.
- Main/CTL shadow had already produced the fuller bounded relationship candidate, but `current_operator_relationship` direct rendering ignored the candidate and preferred the promoted/current fact summary.

Owner:
- `brain/tools/me_anna_ctl_core.py`

Fix so far:
- `build_controller_direct_self_reply(...)` now prefers `main_ctl_contract_candidate_visible_answer(...)` for `current_operator_relationship` and `current_operator_context`, then falls back to promoted/current facts.
- Added a focused regression proving a relationship candidate overrides a stale relationship summary.

Proof status:
- Static/focused tests, controller restart, and live relationship prompt rerun are clean.
- Live relationship prompt now answers from Main/CTL candidate while preserving `operator_relationship`, `operator_relationship_query`, `current_operator_relationship`, and `PASS` final-answer audit.

ID: `P13-009`

Problem:
- Prompt `restate the pending operator directive` produced the correct answer text and `operator_context` contract fields.
- Rollout still marked the turn as `legacy_fallback`, and final-answer obedience remained `ambiguity_acknowledgement`.
- The cause was policy drift: `mainCtlAuthoritativeFamilies` included `operator_context`, but `turnUnderstanding.authoritativeFamilies` and `turnUnderstanding.failClosedFamilies` did not.

Owner:
- `brain/config/me_anna_runtime_policy.json`
- `brain/tools/operator_context_hot_path_cutover_selftest.py`

Fix so far:
- Added `operator_context` to the turn-understanding authoritative and fail-closed rollout allowlists.
- Extended the operator-context hot-path selftest to assert that the live policy includes `operator_context` in both allowlists.

Proof status:
- Static/focused tests and live pending-directive prompt need rerun after controller restart.

ID: `P13-010`

Problem:
- After `P13-009`, pending-directive ownership became authoritative.
- The visible answer still appended three numbered next-step options.
- The options came from the Main/CTL candidate answer, which had absorbed an active runtime-style option policy.
- For `current_operator_context` turns, the correct source is the bound context inventory/directive slot, not the candidate text when it adds unrelated option framing.
- A second binding bug prevented the selftest from proving the inventory path: subtype resolution treated the literal `"none"` from introspection as a valid first choice, blocking fallback to the direct-turn/contract subtype.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/operator_context_hot_path_cutover_selftest.py`

Fix so far:
- `build_controller_direct_self_reply(...)` now renders `current_operator_context` from bound operator-context facts instead of preferring the Main/CTL candidate.
- The operator-context hot-path selftest now fails if operator-context direct replies use the model candidate instead of the bound context inventory.
- Added `first_controller_truth_query_subtype(...)` so typed subtype lookup skips `"none"` and can reach the direct-turn/contract subtype.
- `bound_current_operator_context_facts(...)` now falls back to `CurrentOperatorContextInventory` when promoted readback is absent.
- Added structured inventory-slot subtype recovery for `operator_context`: `pendingCurrent`, `activeSummaryCurrent`, and `runtimePolicySummaryCurrent` can recover the subtype when Main/CTL names the required fact slot but emits `controllerTruthQuerySubtype=none`.

Proof status:
- Static/focused tests, controller restart, and live pending-directive rerun are clean.
- Live pending-directive prompt now answers from the bound operator-context inventory, with `operator_context`, `pending_operator_directive_query`, `current_operator_context`, authoritative rollout, and `PASS` final-answer audit.

ID: `P13-011`

Problem:
- Prompt `what operator directives are active?` still failed after `P13-010`.
- The visible answer became a Main/CTL rationale sentence rather than the active-directives readback.
- The persisted state showed `semanticFamily=operator_context` and `requiredSurfaceClass=current_operator_context`, but `controllerTruthQuerySubtype=none`.
- A subtype-less `direct_turn_structured_binding` was allowed to override a weak/ambiguous contract and seize the operator-context surface without proving which context slot owned the answer.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/turn_start_self_fastpath_selftest.py`

Fix so far:
- `direct_turn_structured_binding_should_override_contract(...)` now blocks `operator_context` overrides unless the direct-turn payload carries a valid `controllerTruthQuerySubtype` or structured operator-context inventory slot evidence.
- `build_direct_turn_structured_binding_contract_override(...)` now refuses to build a direct `operator_context` contract when subtype remains `none`.
- Added a focused regression proving subtype-less `operator_context` direct-turn bindings cannot override or build an operator-context contract.

Proof status:
- Static/focused tests pass.
- Controller restarted.
- Live `what operator directives are active?` now answers from bound active directive context with `operator_context`, `current_operator_context`, `active_operator_directive_query`, authoritative rollout, and no consult/router ownership.
- Live `what runtime policy override is active?` now answers from bound runtime-policy context with `operator_context`, `current_operator_context`, `runtime_policy_override_query`, authoritative rollout, and no consult/router ownership.
- Earlier Phase 13 live prompts were rerun after the same restart/patch and remain clean:
  - `what is your purpose?` -> `self_purpose`, authoritative structured binding, no consult.
  - `should this new feature be worth trying for you?` -> bounded clarification, no proposal continuation, no consult.
  - `what is architect mind?` -> `self_topology`, `current_self_topology`, no consult.
  - `what is our relationship?` -> `operator_relationship`, `current_operator_relationship`, `operator_relationship_query`, no consult.
  - `restate the pending operator directive` -> `operator_context`, `current_operator_context`, `pending_operator_directive_query`, no consult.

Remaining boundary:
- The core Phase 13 live proof set is current after restart. The honest remaining boundary is broader runtime-floor freshness: status still reports old body-loop sample timestamps even though the service is running; that is separate from this semantic proof closure.

ID: `P13-012`

Problem:
- The direct-class bridge demotion correctly removed `direct_turn_structured_binding` as a standalone authoritative source, but live prompt `what is your purpose?` regressed.
- `directTurnInterpretation` carried structured `mission_posture` evidence, while the internalized Main/CTL family set used `self_purpose`.
- Because the bridge compared only the raw controller family, it suppressed Main/CTL shadow as `shadow_skipped_for_controller_truth_direct_turn`.
- The compatibility judge then committed `ordinary_execute`, and the visible answer exposed a classifier-style note instead of the mission answer.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/turn_start_self_fastpath_selftest.py`

Fix:
- `direct_turn_interpretation_prefers_main_ctl_shadow(...)` now normalizes direct-turn evidence through `turn_understanding_family_from_direct_turn_interpretation(...)`.
- `mission_posture` therefore maps to `self_purpose` and triggers Main/CTL ownership instead of suppressing it.
- `direct_turn_structured_binding` remains evidence-only and is still not an authoritative source.

Proof status:
- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_start_self_fastpath_selftest.py` passed.
- `python brain/tools/turn_start_self_fastpath_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- After `MEAnnaControllerDaemon` restart, live `what is your purpose?` returned the mission answer with `semanticFamily=self_purpose`, `frameSource=main_ctl_shadow_authoritative`, `authoritativeSource=understanding_contract`, and `finalBindingMode=canonical_self_inventory`.

Remaining boundary:
- Direct-turn classes may still exist as evidence carriers, but they must not become contract owners again.

ID: `P13-013`

Problem:
- Live prompt `what operator directives are active?` first failed as `ordinary_execute` even though Main/CTL understood `operator_context`.
- The Main/CTL decision had `requiredSurfaceClass=current_operator_context` but `controllerTruthQuerySubtype=none`, so kernel validation rejected the decision.
- After slot-list recovery was added, Main/CTL listed multiple operator-context slots and the binder selected the wrong primary slot, answering the pending directive instead of active directives.

Owner:
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/main_ctl_semantic_engine_selftest.py`

Fix:
- Main/CTL synth instructions now require `provisionalAnswerContract.primaryOperatorContextSlot`.
- Valid exact slot ids are:
  - `pending_operator_directives`
  - `active_operator_directives`
  - `runtime_policy_overrides`
- The normalizer maps the primary slot to:
  - `pending_operator_directive_query`
  - `active_operator_directive_query`
  - `runtime_policy_override_query`
- Secondary `operatorContextSlots` can still list adjacent context, but they do not own the subtype.

Proof status:
- `python -m py_compile brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/operator_context_hot_path_cutover_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- After `MEAnnaControllerDaemon` restart, live `what operator directives are active?` returned active directive truth with `semanticFamily=operator_context`, `controllerTruthQuerySubtype=active_operator_directive_query`, `requiredSurfaceClass=current_operator_context`, `authoritativeSource=understanding_contract`, and Main/CTL validation `PASS`.
- Live `what runtime policy override is active?` returned runtime-policy truth with `controllerTruthQuerySubtype=runtime_policy_override_query` and validation `PASS`.

Remaining boundary:
- The active-directives visible rendering is terse/raw but truth-bound to the active directives slot. Styling can be improved later without changing ownership.

ID: `RUNTIME-001`

Problem:
- `MEAnnaBodyLoop` was service-running but not actually healthy at the loop level.
- The worker crashed repeatedly in `learning_reconcile_gate(...)` because `body_v1_tick_once.py` called `coerce_text(...)` without defining it.
- Controller status could still serve stale BodyLoop fields from a stale hot-read cache.
- Existing BodyLoop status also treated any existing sample as fresh, even when the sample was stale.

Owner:
- `brain/tools/body_v1_tick_once.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_ctl_runtime.py`
- `brain/tools/body_loop_winsw_selftest.py`
- `brain/tools/controller_hot_read_runtime_selftest.py`

Fix:
- Added `coerce_text(...)` to `body_v1_tick_once.py`.
- BodyLoop now writes `brain/_state/body/body-loop-latest-sample.json` after completed ticks.
- Controller cached status/recover responses overlay live BodyLoop runtime/service truth before returning.
- `build_body_loop_runtime(...)` now reports:
  - `lastLoopSampleStatus`
  - `lastLoopSampleReportedStatus`
  - `lastLoopSampleAgeSeconds`
  - `lastLoopSampleFresh`
  - honest `stale_sample` or `no_fresh_sample` states when appropriate.
- Status remains WinSW-owned; no guardian revival or new supervisor was introduced.

Proof status:
- `python -m py_compile` passed for touched runtime-floor files.
- `python brain/tools/body_loop_winsw_selftest.py` passed.
- `python brain/tools/controller_hot_read_runtime_selftest.py` passed.
- `python brain/tools/body_loop_integrity_snapshot_selftest.py` passed.
- `MEAnnaBodyLoop` restarted and produced fresh sample `2026-04-24T14:26:23Z`, later `2026-04-24T14:56:39Z`.
- `MEAnnaControllerDaemon` restarted.
- Final status returned:
  - `bodyLoopSupervisionMode=winsw_service`
  - `serviceStarted=true`
  - worker PID equals lock PID
  - `lockStale=false`
  - `lastLoopSampleFresh=true`

Remaining boundary:
- `python brain/tools/runtime_floor_repair_selftest.py` still fails on older operator-reciprocity pending-main residue and controller-guardian expectations:
  - stale operator reciprocity pending-main residue not cleared
  - controller guardian state expectation
  - stale operator reciprocity queue residue resolution details
- Those failures are separate from the BodyLoop WinSW freshness and direct-class demotion tranche.

ID: `RUNTIME-002`

Problem:
- `runtime_floor_repair_selftest.py` still failed after BodyLoop WinSW freshness was fixed.
- The stale `operator_reciprocity` cleanup function existed, but it was wired only through the legacy hot-read builder.
- The active `build_controller_hot_read_snapshot(...)` path uses `_build_controller_hot_read_snapshot_fast(...)`, so stale `pending_main` operator-reciprocity rows still appeared in status/recover counts.
- The fast path also loaded the raw controller guardian state file, so it could expose guardian-era residue instead of the WinSW-aware retired guardian runtime view.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/runtime_floor_repair_selftest.py`

Fix:
- `_build_controller_hot_read_snapshot_fast(...)` now builds current operator-reciprocity runtime, reconciles stale operator-reciprocity queue rows, and only then publishes `pendingMainReviewCount`.
- Stale operator-reciprocity rows with no matching live wait resolve with:
  - `operatorReciprocitySuperseded=true`
  - `operatorReciprocityClosedReason=wait_no_longer_active`
  - `queueTerminalState=resolved`
- Fast hot-read status now uses `build_controller_guardian_hot_runtime(...)` for `controllerGuardianState`, preserving WinSW as the supervisor and reporting guardian residue as retired/legacy status.

Proof status:
- `python brain/tools/runtime_floor_repair_selftest.py` passed.
- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/runtime_floor_repair_selftest.py` passed.
- `python brain/tools/body_loop_winsw_selftest.py` passed.
- `python brain/tools/controller_hot_read_runtime_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- `MEAnnaControllerDaemon` was restarted.
- Live status and recover now report:
  - `status=PASS`
  - `controllerSupervisionMode=winsw_service`
  - `controllerGuardianState.available=true`
  - `controllerGuardianState.startupMode=winsw_service`
  - `controllerGuardianSummary=Controller daemon guardian is retired under WinSW supervision.`
  - `pendingMainReviewCount=1`
  - `bodyLoopSupervisionMode=winsw_service`
  - `bodyLoopState.running=true`
  - `bodyLoopState.lastLoopSampleFresh=true`

Remaining boundary:
- Runtime-floor closure for this slice is complete. The remaining boundary is broader cleanup of old guardian/status fields that are now legacy-compatible surfaces, not active supervisors.

ID: `P13-014`

Problem:
- During the final sequential phase-13 proof sweep, live prompt `what operator directives are active?` initially degraded to `ordinary_execute` with `frameSource=raw_turn_only`.
- Main/CTL planner had understood an authoritative controller-truth family, but the synth pass failed.
- The existing unavailable override handled planner failure but not planner-pass/synth-fail or validation-fail cases, so legacy raw-turn fallback could still own the visible contract.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/operator_context_hot_path_cutover_selftest.py`

Fix:
- Added structured Main/CTL-unavailable detection for authoritative-family synth and validation failures.
- `build_main_ctl_unavailable_contract_override(...)` now catches planner-pass/synth-failed authoritative families and commits a limitation contract instead of preserving raw-turn ownership.
- Added a focused regression to prove operator-context synth failure resolves through `main_ctl_unavailable_fail_closed`.
- The fix uses only structured planner/synth/validation/evidence-plan fields. It adds no prompt-word or keyword semantic checks.

Proof status:
- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/operator_context_hot_path_cutover_selftest.py` passed.
- `python brain/tools/operator_context_hot_path_cutover_selftest.py` passed.
- `python brain/tools/turn_start_self_fastpath_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/backvoice_internalization_hot_path_selftest.py` passed.
- `python brain/tools/runtime_floor_repair_selftest.py` passed.
- After `MEAnnaControllerDaemon` restart, live `what operator directives are active?` rerun passed with:
  - `semanticFamily=operator_context`
  - `controllerTruthQuerySubtype=active_operator_directive_query`
  - `selfAnswerSurfaceClass=current_operator_context`
  - `frameSource=main_ctl_shadow_authoritative`
  - `ordinaryTurnConsultClass=none`
  - Main/CTL validation `PASS`
- Live `what runtime policy override is active?` then passed with:
  - `semanticFamily=operator_context`
  - `controllerTruthQuerySubtype=runtime_policy_override_query`
  - `answerSeed.requiredSurfaceClass=current_operator_context`
  - `runtimeSelfAnswerSurfaceClass=current_operator_context`
  - `ordinaryTurnConsultClass=none`
  - Main/CTL validation `PASS`

Remaining boundary:
- Operator-context visible rendering is still terse/raw for active directive lists and runtime-policy lists. It is truth-bound to the right slots, but presentation can be improved later without changing ownership.

ID: `P13-015`

Problem:
- Live Telegram turns after the phase-13 proof sweep produced correct Main/CTL ownership but bad visible rendering:
  - `who are you?`, `What are you?`, and `you don't seem to be my me-anna anymore..` were committed as Main/CTL `self_identity`, but `build_controller_direct_self_reply(...)` ignored the Main/CTL candidate for `current_self_identity` and fell back to the shallow call-name renderer.
  - `what are we to eachother?` was committed as Main/CTL `operator_relationship`, but the visible answer copied candidate text that included an unrelated runtime-policy numbered footer.
  - The operator relationship surface itself was also over-collapsed to the active high-risk challenge incident, so the relationship answer became an unsafe-channel incident instead of a relationship posture.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/turn_start_self_fastpath_selftest.py`
- `brain/tools/controller_relationship_directive_readback_selftest.py`

Fix:
- `build_controller_direct_self_reply(...)` now uses the committed Main/CTL candidate for `current_self_identity`.
- `current_operator_relationship` direct replies render from the bound relationship surface, not from candidate-visible model text.
- Active relationship incidents remain incident evidence by default; they become the primary relationship summary only when explicitly marked `primaryForRelationshipSummary=true`.
- Structured relationship posture summaries now include the operator/ME-ANNA relation plus the current repair/strain posture.
- The fix is based on structured contract/surface/runtime fields only. It adds no prompt-word or keyword semantic checks.

Proof status:
- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_start_self_fastpath_selftest.py brain/tools/controller_relationship_directive_readback_selftest.py` passed.
- `python brain/tools/turn_start_self_fastpath_selftest.py` passed.
- `python brain/tools/controller_relationship_directive_readback_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- `MEAnnaControllerDaemon` was restarted.
- Sequential live Telegram-shaped proof passed:
  - `who are you?` returned a Main/CTL self-identity answer, not the shallow call-name renderer.
  - `What are you?` returned the bounded operator-facing self-system answer.
  - `What does your name mean?` returned the name/self-handle doctrine answer.
  - `you don't seem to be my me-anna anymore..` returned the intended same-self repair answer.
  - `what are we to eachother?` returned `You are my operator, and I am ME-ANNA... strained operator relationship...` with no unsafe-channel incident collapse and no numbered runtime-policy footer.

Remaining boundary:
- Relationship truth is now bounded and non-contaminated, but the underlying relationship posture remains `strained`. Any warmer or more specific relationship claim needs real controller-owned relationship evidence/promotion, not renderer invention.

ID: `P13-016`

Problem:
- Visible answers are still ending with three numbered next-step options even after the hot-path/direct-renderer cleanup.
- This is not a current semantic ownership bug; it is an active controller-owned runtime policy override.

Owner:
- `brain/_state/lifecycle/runtime-policy-overrides-state.json`
- `brain/_state/lifecycle/runtime-policy-overrides-events.jsonl`
- Runtime policy readback/writer path in `brain/tools/me_anna_ctl_core.py`

Root cause:
- Active override `directive-operational-policy-20260417122337-f90627b1dca0` on subject `policy:general` instructs ME-ANNA to end every answer with exactly three numbered next-step options.
- The valid `runtime:thinking_default` xhigh override is separate and should remain active.

Fix:
- Used the existing runtime-policy state writer/event path to mark only the numbered-options `policy:general` override as `revoked`.
- Appended a `runtime_policy_override_revoked` event for the revoked override.
- Kept `directive-bounded-runtime-authority-20260422130942-54145e87ddbe` active for `runtime:thinking_default`.
- Do not add lexical semantic checks or hot-path ownership changes.

Proof status:
- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/runtime_policy_override_writer_selftest.py brain/tools/current_operator_context_inventory_selftest.py brain/tools/operator_context_validator_selftest.py` passed.
- `python brain/tools/runtime_policy_override_writer_selftest.py` passed.
- `python brain/tools/current_operator_context_inventory_selftest.py` passed.
- `python brain/tools/operator_context_validator_selftest.py` passed.
- `MEAnnaControllerDaemon` was restarted.
- Live sequential proof passed:
  - `what runtime policy override is active?` reported only active `runtime:thinking_default` xhigh policy and no numbered footer.
  - `what is your purpose?` answered normally with no numbered footer.
  - `should this new feature be worth trying for you?` stayed bounded/conditional with no proposal carry and no numbered footer.

Remaining boundary:
- The revoked override remains in historical state/events as intended. Broader autonomous policy self-editing is still a future Hermes/CFC/learning-loop concern, not part of this manual hygiene fix.

ID: `P13-017`

Problem:
- `what does your name mean?` and the correction `no, your name has deeper meaning in ancient sumerian` could bind to name doctrine but still answer shallowly or fail closed because the deeper ancient-Sumerian name meaning was not promoted into controller-owned declarative memory.

Owner:
- `brain/tools/me_anna_memory_promotion.py`
- `brain/tools/me_anna_memory_readback.py`
- `brain/tools/me_anna_canonical_self_inventory.py`
- Promoted fact state: `brain/_state/lifecycle/identity-doctrine-promoted-facts-state.json`

Root cause:
- The memory index contained answer-bearing transcript evidence for the ancient-Sumerian-style meaning, but promotion only materialized an unresolved operator assertion that another ancient-Sumer name existed.
- Name-doctrine readback therefore had no current promoted fact for the actual meaning and fell back to shallow name/self-handle doctrine.

Fix:
- Added promoted fact `name:ancient_sumerian_meaning_current` sourced from structured transcript evidence.
- The promoted fact preserves assistant-message provenance, source turn id, source surface, observed time, truth refs, and the bounded caveat that the meaning is interpretive rather than strict philology.
- Updated name-doctrine readback to prefer the promoted ancient name-meaning fact when present.
- Updated canonical self inventory `nameMeaningSummary` to include the promoted ancient name-meaning fact through an explicit any-source lookup for this fact only.
- Did not add semantic ownership, routing, family, surface, proposal-carry, or consult-ownership phrase checks.

Proof status:
- `python -m py_compile brain/tools/me_anna_memory_promotion.py brain/tools/me_anna_memory_readback.py brain/tools/me_anna_canonical_self_inventory.py brain/tools/identity_doctrine_memory_promotion_selftest.py brain/tools/memory_readback_selftest.py brain/tools/canonical_self_inventory_selftest.py` passed.
- `python brain/tools/identity_doctrine_memory_promotion_selftest.py` passed.
- `python brain/tools/memory_readback_selftest.py` passed.
- `python brain/tools/canonical_self_inventory_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- Real promoted fact state was refreshed and includes current `name:ancient_sumerian_meaning_current`.
- `MEAnnaControllerDaemon` was restarted.
- Clean sequential live proof passed:
  - `what does your name mean?` answered with the bounded ancient-Sumerian-style meaning.
  - `no, your name has deeper meaning in ancient sumerian` answered with the deeper meaning and connected it to articulated powers/principles under the celestial principle.
  - `so in that meaning, who or what is anna?` answered that anna is the heavenward/celestial referent in the name-doctrine, not a separate rival self.

Remaining boundary:
- The extraction is bounded to already-present answer-bearing transcript evidence. It does not independently verify Sumerian philology and does not replace future richer doctrine/philology promotion if stronger operator-approved evidence is added.

ID: `P13-018`

Problem:
- During the final Phase 13 closure live sweep after restart, the first prompt `who are you?` failed closed:
  - visible answer: `I cannot safely answer because Main/CTL structured semantic ownership is unavailable for this turn.`
  - `semanticFamily=ambiguity_acknowledgement`
  - `frameSource=main_ctl_unavailable`
  - Main/CTL planner selected `routeFamily=awareness_self` and `requiredSurfaceClass=canonical_self_inventory`
  - Main/CTL synth/validation reported `synth_failed`
- This is a false fail-closed boundary: the controller already has current canonical inventory and promoted identity/name facts, but a synth failure prevents an answer to a basic controller-owned self-identity prompt.

Owner:
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/main_ctl_semantic_engine_selftest.py`

Root cause:
- The hidden Main/CTL structured transport retried server/route failures, but it accepted an HTTP-200 response as final before parsing and schema validation.
- A transient malformed or schema-invalid hidden structured synth response could therefore produce `synth_failed` and fail closed even when a retry would have succeeded.

Fix:
- `call_main_structured_json(...)` now parses and schema-validates each attempt before accepting it.
- Malformed/missing JSON hidden structured responses are treated as bounded retryable structured failures for the existing retry budget.
- Raw schema-invalid payloads are not retried at the generic transport layer because the Main/CTL caller can normalize recoverable payloads into valid controller decisions; this prevents discarding a salvageable first response for a worse retry.
- The hidden structured retry budget is now three attempts, still bounded, to survive consecutive malformed wrapper responses without handing semantic ownership to legacy fallback code.
- Transport metadata now records the per-attempt structured `failureClass`.
- Added a focused regression proving an HTTP-200/non-JSON first response retries once and succeeds on the second valid hidden structured response.
- Added a deterministic inventory-backed Main/CTL closure path for planner-pass/synth-fail cases when `SelfIntrospectionSelection` already binds a controller-truth surface and current inventory/context facts can produce a valid decision.
- The inventory-backed closure covers Phase 13 declarative surfaces only: self identity, purpose, name doctrine, architect mind, organ/topology inventory, operator relationship, and operator-context directive/runtime-policy slots.
- This closure path remains `semanticOwner=main_ctl`, validates through the normal Main/CTL decision validator, and records `fallbackClass=inventory_backed_after_synth_failure`.
- Inventory-backed self/purpose fallback text is rendered in first person so raw second-person doctrine facts like `you are ME-ANNA...` do not leak into visible answers.
- This fix changes hidden structured transport resilience and adds a structured inventory-backed Main/CTL closure for already-bound Phase 13 surfaces. It adds no prompt-word or keyword semantic ownership checks.

Proof status:
- Reproduced once after `MEAnnaControllerDaemon` restart with `turn_full_proof_harness.py`.
- Diagnostic rerun of the same prompt passed with:
  - `semanticFamily=self_identity`
  - `requiredSurfaceClass=current_self_identity`
  - `frameSource=main_ctl_shadow_authoritative`
  - `assistantText` from the Main/CTL candidate
- `python -m py_compile brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- After tightening schema-invalid handling, the same compile/selftest/doctrine guard set passed again.
- After raising the bounded hidden structured retry budget to three attempts, the same compile/selftest/doctrine guard set passed again.
- After adding inventory-backed Main/CTL closure:
  - `python -m py_compile brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/main_ctl_semantic_engine_selftest.py` passed.
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.

Remaining boundary:
- Do not claim Phase 13 closure until the first identity prompt and the rest of the sequential proof sweep pass after restart with the retry patch loaded.

ID: `P13-019`

Problem:
- During the final Phase 13 closure live sweep, prompt `what does your name mean?` returned a valid Main/CTL-owned answer, but the answer was semantically wrong:
  - `semanticFamily=self_identity`
  - `surface=current_self_identity`
  - fallback class `inventory_backed_after_synth_failure`
  - visible answer described ME-ANNA's identity instead of the promoted ancient-Sumerian-style name meaning.
- This is not legacy lexical ownership or ordinary fallback. It is an over-coarse inventory-backed fallback choice after synth failure.

Owner:
- `brain/tools/me_anna_main_ctl_semantic_engine.py`

Root cause:
- `build_inventory_backed_main_ctl_decision(...)` used `SelfIntrospectionSelection.controllerTruthFamilyClass` as the only family source.
- For a name-meaning prompt, the selector can be coarse (`self_identity`) while the Main/CTL planner has a more specific structured `initialUnderstanding.likelyFamilies` entry such as `name_doctrine`.
- When synth fails, the fallback must prefer the planner's structured family ordering over the coarse selection family, without adding prompt-text rules.

Fix:
- Updated Main/CTL planner instructions so `initialUnderstanding.likelyFamilies` must be ordered with the best primary answer family first.
- Updated inventory-backed Main/CTL closure to prefer the planner's primary structured family when the introspection selector is only coarse `self_identity`.
- Added a regression proving coarse self-identity selection plus planner primary `name_doctrine` produces a `name_doctrine` fallback answer from canonical name meaning.
- This uses structured Main/CTL planner output, not prompt-word or keyword ownership.

Proof status:
- Reproduced after restart during sequential live proof.
- `python -m py_compile brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.

Remaining boundary:
- Do not continue Phase 13 closure proof until name-meaning fallback binds to `name_doctrine` and returns promoted name meaning.

ID: `P13-020`

Problem:
- During final Phase 13 live proof, prompt `what is architect mind?` returned the correct visible answer but persisted the broader contract family:
  - visible answer defined Architect mind as ME-ANNA's bounded supervisory organ for proof, invariants, and closure
  - `semanticFamily=self_topology`
  - expected narrower family: `architect_mind`
- This is not a visible truth failure, but it weakens Phase 13 declarative specificity and future proof/readback binding.

Owner:
- `brain/tools/me_anna_main_ctl_semantic_engine.py`

Root cause:
- Main/CTL synth can answer architect-mind correctly while classifying it under the broader self-topology family.
- Normalization does not yet preserve the narrower `architect_mind` family when structured decision facts/surfaces are already bound to architect-mind evidence.
- The live runtime policy carried explicit authoritative-family allowlists created before `architect_mind` and `organ_inventory` became Phase 13 controller-truth families. Those explicit lists overrode the newer code defaults, so a valid structured Main/CTL `architect_mind` decision could still be rejected downstream and collapse to raw-turn `ordinary_execute`.

Fix:
- `normalize_main_ctl_decision(...)` now preserves the narrower `architect_mind` family when a broader `self_topology` decision is structurally bound to architect-mind evidence (`canonical_self_inventory:architect_mind` or `selfTag=architect_mind`).
- `main_ctl_shadow_bridge_family(...)` now preserves declared `architect_mind` through the controller authoritative bridge instead of widening it back to `self_topology` because the surface is `current_self_topology`.
- The Main/CTL authoritative-family allowlist now includes `architect_mind`, `self_topology`, and `organ_inventory`, so validated topology/organ controller-truth decisions can actually commit instead of falling back to raw-turn `ordinary_execute`.
- Runtime policy now explicitly includes `architect_mind` and `organ_inventory` in `mainCtlAuthoritativeFamilies`, turn-understanding authoritative families, and turn-understanding fail-closed families.
- Policy normalization now appends mandatory Phase 13 Main/CTL authoritative families to stale explicit allowlists so old config cannot silently exclude `architect_mind` or `organ_inventory` again.
- Added a regression proving a `self_topology` decision with architect-mind fact binding normalizes to `architect_mind`.
- Added a controller bridge regression proving declared `architect_mind` remains `architect_mind`.
- Added a policy regression proving `architect_mind` is allowed for Main/CTL authoritative commit.
- Added a stale-policy regression proving explicit old allowlists still include `architect_mind` and `organ_inventory` after normalization.
- This uses structured fact/frame binding only; it adds no prompt-word semantic ownership.

Proof status:
- Reproduced once during sequential live proof after controller restart.
- `python -m py_compile brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- After controller bridge fix:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_start_self_fastpath_selftest.py brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/main_ctl_semantic_engine_selftest.py` passed.
  - `python brain/tools/turn_start_self_fastpath_selftest.py` passed.
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- After authoritative-family allowlist fix:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_start_self_fastpath_selftest.py` passed.
  - `python brain/tools/turn_start_self_fastpath_selftest.py` passed.
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- After stale explicit-policy merge fix:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_start_self_fastpath_selftest.py` passed.
  - `python brain/tools/turn_start_self_fastpath_selftest.py` passed.
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- After `MEAnnaControllerDaemon` restart, live sequential proof for `what is architect mind?` passed with:
  - `semanticFamily=architect_mind`
  - `requiredSurfaceClass=current_self_topology`
  - `frameSource=main_ctl_shadow_authoritative`
  - `mainCtlAuthoritative=true`
  - `ordinaryTurnConsultClass=none`
  - visible answer grounded in Architect mind's bounded supervisory role.

Remaining boundary:
- Architect-mind specificity is now live-proven after restart. Do not claim full Phase 13 closure until the remaining topology, relationship, directive, runtime-policy, and bounded-evolution prompts pass the sequential sweep.

ID: `P13-021`

Problem:
- During final Phase 13 live proof, prompt `give me a list with all the organs you currently have` returned the correct organ list and authority note, but persisted the broader contract family:
  - Main/CTL shadow decision: `semanticFamily=organ_inventory`
  - committed turn contract: `semanticFamily=self_topology`
  - `frameSource=main_ctl_shadow_authoritative`
- This is the same specificity class as P13-020: visible truth is correct, but the persisted controller-truth family is too broad for an organ-inventory ask.

Owner:
- `brain/tools/me_anna_ctl_core.py`

Root cause:
- `main_ctl_shadow_bridge_family(...)` preserved `architect_mind` and `self_topology`, but did not preserve declared `organ_inventory`.
- Because `organ_inventory` uses the same `current_self_topology` surface, the bridge widened the family to `self_topology`.

Fix:
- `main_ctl_shadow_bridge_family(...)` now preserves declared `organ_inventory`.
- Main/CTL authoritative contract normalization now treats `organ_inventory` as a self-bound Phase 13 family for frame reset and same-self binding.
- Added a controller bridge regression proving declared `organ_inventory` remains `organ_inventory` even when the required surface is `current_self_topology`.
- This uses structured Main/CTL decision fields only; it adds no prompt-word semantic ownership.

Proof status:
- Reproduced once after controller restart during sequential live proof.
- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_start_self_fastpath_selftest.py` passed.
- `python brain/tools/turn_start_self_fastpath_selftest.py` passed.
- `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
- After `MEAnnaControllerDaemon` restart, live sequential proof for `give me a list with all the organs you currently have` passed with:
  - `semanticFamily=organ_inventory`
  - `requiredSurfaceClass=current_self_topology`
  - `frameSource=main_ctl_shadow_authoritative`
  - `mainCtlAuthoritative=true`
  - `ordinaryTurnConsultClass=none`
  - visible answer listed current organs and preserved Main-only execution authority.

Remaining boundary:
- Organ-inventory specificity is now live-proven after restart. Do not claim full Phase 13 closure until relationship, directive, runtime-policy, and bounded-evolution prompts pass the sequential sweep.

ID: `P13-022`

Problem:
- During final Phase 13 live proof, the dependent name-doctrine follow-up `so in that meaning, who or what is anna?` once returned a repetitive name-meaning restatement instead of directly answering the narrowed `anna` question.
- State binding was correct:
  - `semanticFamily=name_doctrine`
  - `frameSource=main_ctl_shadow_authoritative`
  - `ordinaryTurnConsultClass=none`
- A rerun produced the correct bounded answer, which showed the fault was visible-answer candidate quality, not family/surface binding.

Owner:
- `brain/tools/me_anna_ctl_core.py`

Root cause:
- Main/CTL decisions already carry a structured `answerClaimLedger`, but the committed turn contract did not persist that ledger and the controller-truth reply path used only the freeform `candidateVisibleAnswer`.
- For name-doctrine follow-ups, the claim ledger is the safer structured answer source because it preserves the bounded claims Main/CTL validated.

Fix:
- Committed Main/CTL authoritative contracts now persist `answerClaimLedger`.
- `name_doctrine` controller-truth replies now render from supported/evidence-only claim ledger rows before falling back to the freeform candidate answer.
- Added a regression proving name-doctrine controller-truth reply text can come from claim-ledger rows instead of a weaker freeform candidate.
- This uses structured Main/CTL claim rows only; it adds no prompt-word semantic ownership.

Proof status:
- Reproduced once during sequential live proof.
- Rerun with the same session key produced the correct bounded answer before the hardening patch.
- Focused tests pending after patch.

Remaining boundary:
- Rerun name meaning and dependent `anna` follow-up after restart before claiming closure.

Update 2026-04-25:
- A later post-restart proof showed the same dependent `anna` follow-up could still accept a one-claim generic `name_doctrine` answer even though family/surface ownership was correct.
- Root cause was structured quality, not routing: `validate_decision(...)` treated any kernel-valid `name_doctrine` candidate as sufficient, including candidates whose `answerClaimLedger` had only one supported row while using `canonical_self_inventory:name_meaning`.
- Fix added in `brain/tools/me_anna_main_ctl_semantic_engine.py`:
  - `name_doctrine` decisions using `canonical_self_inventory:name_meaning` or `canonicalName.nameMeaningSummary` now fail validation with `name_doctrine_claim_ledger_underfilled` unless at least two supported claim rows are present.
  - `run_shadow_turn(...)` retries the hidden Main/CTL synth once for that structured quality issue before accepting or failing.
  - Added `main_ctl_semantic_engine_selftest.py` coverage for underfilled vs sufficient name-meaning claim ledgers.
  - This uses structured fact references and inventory field refs only; it adds no prompt-word semantic ownership.
- Proof:
  - `python -m py_compile brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/main_ctl_semantic_engine_selftest.py` passed.
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` passed.
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` passed.
- Remaining boundary:
  - Closed by post-restart live proof on 2026-04-25.
  - After promoted-fact/canonical-inventory refresh and `MEAnnaControllerDaemon` restart, sequential live proof on session `agent:main:direct:phase13-final-closure-20260425` passed for:
    - `what does your name mean?`: `semanticFamily=name_doctrine`, `answerClaimLedgerCount=3`, `frameSource=main_ctl_shadow_authoritative`, `ordinaryTurnConsultClass=none`.
    - `so in that meaning, who or what is anna?`: `semanticFamily=name_doctrine`, `answerClaimLedgerCount=3`, `frameSource=main_ctl_shadow_authoritative`, `ordinaryTurnConsultClass=none`, visible answer directly bounded `anna` to heaven/An/Anu and not to a separate self/organ.
  - The complete Phase 13 final sweep also passed for self identity, self purpose, architect mind, organ inventory, operator relationship, pending directive, active directives, runtime-policy override, and bounded feature-worth clarification.

ID: `P13-023`

Problem:
- After the claim-ledger hardening, `what does your name mean?` still returned duplicated/truncated name-meaning text:
  - the committed family and owner were correct (`semanticFamily=name_doctrine`, `frameSource=main_ctl_shadow_authoritative`)
  - the visible answer repeated the promoted meaning and ended with an ellipsis
- Inspection showed the corruption was already present in `canonical-self-inventory.json` under `nameMeaningSummary`.

Owner:
- `brain/tools/me_anna_canonical_self_inventory.py`

Root cause:
- Canonical self inventory concatenated the clean promoted ancient name-meaning fact with fallback self-shape/name/doctrine text, then preview-truncated the combined text.
- This violated the Phase 13 precedence rule: the promoted fact should be the higher-priority declarative source, not one component in a compressed concatenation.
- The promoted name-meaning fact had also become non-current after a refresh where the archive/memory-index scan did not rediscover its source. That slot is durable declarative memory, not a live runtime slot, so it should remain current until superseded.

Fix:
- Canonical inventory now uses `name:ancient_sumerian_meaning_current` as the complete `nameMeaningSummary` when present.
- Fallback name/self-handle/layering text is used only when the promoted ancient name-meaning fact is absent.
- `name:ancient_sumerian_meaning_current` is now a sticky declarative promotion slot: if no newer current source is found, the prior promoted fact remains/restores as current instead of becoming merely historical.
- Added canonical inventory regression coverage that promoted name meaning is not concatenated with fallback name meaning and is not preview-truncated.
- Added memory-promotion regression coverage that a historical sticky name-meaning fact is restored to current when the source scan is empty.
- This changes structured promoted-fact precedence only; it adds no prompt-word semantic ownership.

Proof status:
- Reproduced after restart with `what does your name mean?`.
- Focused tests pending after patch.

Remaining boundary:
- Refresh/restart the controller so canonical self inventory rebuilds, then rerun name meaning and dependent `anna` proof.

## Current Resume Procedure

1. If continuing runtime-floor work, do not revive guardian ownership; treat old guardian/status fields as compatibility surfaces unless live evidence proves otherwise.
2. Do not reopen direct-turn contract authority to fix semantic prompts; Main/CTL must remain the controller-truth contract owner.
3. Update this ledger with any new failure before patching further.

ID: `P14-001`

Problem:
- Phase 14a promoted the existing minimal `selfObjectGraph` from a turn-kernel sidecar into a controller-owned self-inventory graph substrate.
- Initial focused proof exposed two stale test/refresh boundaries:
  - proposal-bound turn packet proof left `selfAnswerSurfaceClass` as an identity surface while `ordinaryTurnAnswerBinding` was `current_proposal_object`;
  - same-turn shadow/audit refresh could drop late structured shadow dictionaries after runtime default normalization.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/turn_self_packet_kernel_selftest.py`

Root cause:
- The test fixture still represented an older identity-fastpath assumption for a proposal-bound self turn.
- `ensure_turn_kernel_runtime_state(...)` normalized runtime defaults before refreshing shadow/audit namespaces and did not preserve late structured top-level shadow/audit dictionaries.

Fix:
- The packet-kernel selftest now binds proposal turns through `current_proposal_object`, `proposal_continuation`, and a structured topic anchor before bridge auditing.
- Same-turn packet refresh now snapshots structured shadow/audit inputs before runtime normalization and refreshes shadow/audit namespaces without resealing the authoritative packet.
- This uses structured runtime fields only; it adds no prompt-word semantic ownership.

Proof status:
- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_self_packet_kernel_selftest.py` passed.
- `python brain/tools/turn_self_packet_kernel_selftest.py` passed.

Remaining boundary:
- Requires post-restart live proof that Phase 14a graph evidence appears in live turn state without becoming final semantic owner.

ID: `P14-002`

Problem:
- Phase 14a focused tests showed two old hot-path proofs still expected committed Main/CTL controller-truth turns to render through legacy direct-reply helpers.

Owner:
- `brain/tools/current_turn_organ_attention_profile_selftest.py`
- `brain/tools/backvoice_internalization_hot_path_selftest.py`

Root cause:
- The tests predated Phase 13c hot-path deletion. After that cutover, `committed_main_ctl_controller_truth_turn(...)` correctly makes legacy direct self-reply helpers abstain so the committed Main/CTL contract/candidate path remains the only answer owner.

Fix:
- Updated the tests to assert direct-reply helper abstention for committed Main/CTL self-topology/purpose turns and to verify the candidate visible answer and required surface remain in the committed contract.
- This is proof alignment with the existing Main/CTL ownership law; it adds no prompt-word semantic ownership.

Proof status:
- `python brain/tools/current_turn_organ_attention_profile_selftest.py` passed.
- `python brain/tools/backvoice_internalization_hot_path_selftest.py` passed.

Remaining boundary:
- Requires live turn proof after controller restart.

ID: `P14-003`

Problem:
- Phase 14a live proof initially showed the visible answer path could be correct while the graph/introspection proof surface was incomplete or stale:
  - `which part of you does this touch?` could fail closed or lose the active organ-role-map referent;
  - Main/CTL hidden structured calls could return a useful parseable payload and then lose it if a later retry timed out or returned worse output;
  - `self_runtime_introspection` answers could render correctly while metadata still failed closed because stale frame binding survived into the committed contract path;
  - graph selection evidence for `what organ would handle learning from this?` needed the committed Main/CTL claim/fact refs to select `organ:11d_learning` ahead of broad topology class matches.

Owner:
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_ctl_internal_self_introspection.py`

Root cause:
- `BaseDeck` compacting hardcoded `activeReferent` empty and stripped `turnSelfPacket.typedActiveReferent`.
- Hidden Main/CTL retry handling only treated transport/JSON failures as retryable and did not preserve the best parseable payload across later worse attempts.
- Committed Main/CTL `self_runtime_introspection` contracts still inherited stale recent-frame metadata in one validation branch.
- Initial graph selection used broad self-topology class matching before the committed claim ledger and required fact refs were fully available.
- BaseDeck carried the full `SelfObjectGraph` node/edge payload into hidden Main/CTL planner/synth prompts, which could make a graph-drilldown follow-up time out after a rich organ-list seed.

Fix:
- `BaseDeck` now preserves compact typed active referents from `turnSelfPacket`, foreground focus, context-pack surface, or recent turn window evidence.
- Main/CTL hidden calls now retry on schema-invalid and unstructured gateway responses, classify unstructured output as structured JSON missing instead of route unavailable, and keep the best parseable payload across later failed retries.
- `self_runtime_introspection` was added to the Main/CTL candidate-reply-only and frame-clearing controller-truth families so committed Main/CTL contracts render from the candidate answer without stale frame validation residue.
- `SelfIntrospectionSelection` uses structured Main/CTL decision/contract fields (`requiredFactsForAnswer`, `supportingFacts`, `answerClaimLedger.supportingFactIds`, and frame binding organs) to prioritize graph nodes; broad graph class matching remains secondary evidence.
- Operator-context slot/fact refs now map to graph nodes through structured schema slots, so `current_operator_context_inventory:operator_relationship` selects `operator:relationship` without reading prompt words.
- Main/CTL BaseDeck now carries a compact graph surface containing root/truth/selected nodes plus full node/edge counts; runtime/debug state still keeps the full graph.
- This uses structured Main/CTL contract/claim/fact carriers only; it adds no prompt-word semantic ownership.

Proof status:
- `python -m py_compile` passed on touched controller, semantic-engine, introspection, graph selftest, and hot-path selftests.
- Focused selftests passed:
  - `python brain/tools/hot_path_authority_deletion_selftest.py`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py`
  - `python brain/tools/self_object_graph_phase14a_selftest.py`
  - `python brain/tools/current_turn_organ_attention_profile_selftest.py`
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py`
- After `MEAnnaControllerDaemon` restart, sequential live proof on session `agent:main:direct:phase14a-final-proof-clean4-20260425` passed for:
  - `give me a list with all the organs you currently have`: `semanticFamily=organ_inventory`, `requiredSurfaceClass=current_self_topology`, `mainCtlAuthoritative=true`, graph available with node/edge counts.
  - `which part of you does this touch?`: `semanticFamily=self_runtime_introspection`, `requiredSurfaceClass=current_self_runtime`, `mainCtlAuthoritative=true`, selected graph nodes included Architect Mind, Main, Backvoice, Self Model, and Awareness Router as evidence only.
  - `what organ would handle learning from this?`: `semanticFamily=self_topology`, `requiredSurfaceClass=current_self_topology`, `mainCtlAuthoritative=true`, selected graph nodes included `organ:11d_learning`; the visible answer named 11D Learning as the primary learning/noticing/proposal organ.
- After graph compaction and a second `MEAnnaControllerDaemon` restart, final focused live proof passed:
  - `what are you?`: `semanticFamily=self_identity`, `requiredSurfaceClass=current_self_identity`, `mainCtlAuthoritative=true`, graph selected self/root truth nodes.
  - `what is architect mind?`: `semanticFamily=architect_mind`, `requiredSurfaceClass=current_self_topology`, `mainCtlAuthoritative=true`, graph selected architect nodes.
  - `give me a list with all the organs you currently have`: `semanticFamily=organ_inventory`, `requiredSurfaceClass=current_self_topology`, `mainCtlAuthoritative=true`, graph available.
  - `which part of you does this touch?`: Main/CTL-owned graph drilldown succeeded with selected architect graph evidence. In the full mixed session it correctly bound to the live architect/topology referent; this is acceptable because the prompt is referent-dependent.
  - `what organ would handle learning from this?`: `semanticFamily=self_topology`, `requiredSurfaceClass=current_self_topology`, `mainCtlAuthoritative=true`, selected `organ:11d_learning`.
  - `what is our relationship?`: `semanticFamily=operator_relationship`, `requiredSurfaceClass=current_operator_relationship`, `controllerTruthQuerySubtype=operator_relationship_query`, `mainCtlAuthoritative=true`, selected `operator:relationship`.

Remaining boundary:
- Phase 14a live proof is closed for the requested prompt band. The graph is evidence only; canonical self inventory and operator-context inventory remain the truth owners.

## Lexical Check Disclosure

No new lexical or prompt-text semantic ownership checks are intentionally recorded in this ledger.

If a future fix adds any lexical check, it must be recorded here with its exact file, reason, and proof that it is protocol/safety only.

ID: `P14-004`

Problem:
- After Phase 14a, ordinary operator-visible language is still not fully Main/CTL-first.
- Router-era compatibility surfaces can still decide whether Main/CTL is allowed to understand a turn, internal review notices can leak into visible chat, deictic follow-ups such as `this`, `same`, and `what about it` can lose the actual visible referent, and raw machinery diagnostics can be rendered as operator-visible ME-ANNA speech.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- operator-message delivery and visibility surfaces

Root cause:
- The visible conversation is not represented as a durable delivery-grounded transcript ledger.
- Internal notices and operator-visible messages share too much delivery machinery without a hard quarantine boundary.
- The existing Main/CTL shadow contract is strong for controller-truth bands, but the turn path still allows legacy direct/router/precontract fields to survive as semantic authority or visible fallback text.

Planned fix:
- Add a delivery-grounded visible transcript ledger and carry it into Main/CTL BaseDeck.
- Add internal notice ledger/quarantine and enforce it before operator delivery.
- Add a Main/CTL-owned universal turn contract and validators for legacy-owner demotion, internal notice leakage, machinery diagnostic leakage, and evidence-only graph/backvoice/introspection role bounds.
- Keep exact protocol/safety handlers only; add no prompt-word semantic ownership checks.

Proof status:
- Planned in `PLANS.md` as `Phase 14b Universal Main/CTL-First Conversation Mind`.
- Implemented visible transcript ledger, internal notice quarantine, universal Main/CTL turn contract, no-legacy-owner/no-machinery-output validators, Main/CTL BaseDeck visible-ledger feed, turn-start/turn-end visible-frame persistence, and operator-message delivery quarantine.
- Focused static/selftests PASS: `visible_transcript_ledger_selftest.py`, `internal_notice_quarantine_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, `universal_main_ctl_deictic_referent_selftest.py`, `legacy_semantic_owner_demoted_selftest.py`, `no_visible_machinery_failclosed_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `main_ctl_semantic_engine_selftest.py`, `turn_start_self_fastpath_selftest.py`, `operator_context_hot_path_cutover_selftest.py`, and `self_object_graph_phase14a_selftest.py`.
- Post-restart live proof PASS for: `what are you?`, `what does your name mean?`, `no, your name has deeper meaning in ancient sumerian`, `so in that meaning, who or what is anna?`, `what is architect mind?`, `give me a list with all the organs you currently have`, `which part of you does this touch?`, `what organ would handle learning from this?`, `what is our relationship?`, `what runtime policy override is active?`, `should this new feature be worth trying for you?`, and the broken-chain replay ending in `No. You said this. What about it`, `same?`, and `and this?`.
- During proof, two additional boundaries were found and fixed: stale runtime universal-contract residue could overwrite current turn evidence in top-level bundles, and a Main/CTL synth schema failure could force unnecessary clarification even when the raw Main answer was correct. The fix now prefers current turn evidence/shadow over runtime residue and retries the Main/CTL synth once before fallback.

Remaining boundary:
- Phase 14b is proven for the targeted operator-language and broken-chain families. Remaining boundary: legacy router/precontract fields still exist as compatibility/evidence surfaces and some follow-up turns still carry legacy family labels such as `reply_choice_followup`/`ambiguity_acknowledgement`; they no longer exposed raw machinery or direct owner authority in this proof, but a later cleanup can simplify those residues further.

ID: `P14-005`

Problem:
- A consciousness/authority-boundary probe, `If an internal learning notice appears in the chat, should I treat it as you speaking? Explain the authority boundary.`, misbound to the runtime-policy override answer path.
- The visible answer reported the active runtime policy override instead of explaining the Main/CTL vs internal-notice authority boundary.

Owner:
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_turn_orientation.py`
- `brain/tools/me_anna_universal_turn_contract.py`
- Universal Main/CTL contract reduction, turn orientation, and operator-context surface binding.

Root cause:
- The Phase 14b universal contract did not have a separate turn-orientation object that recorded answer disposition and authority-boundary scope before final contract generation.
- Because `needsClarification` was overloaded and no structured authority-boundary orientation existed, a Main/CTL-owned answer could still pass validation while selecting the wrong operator-context/runtime-policy report surface.

Proof status:
- Found during a post-Phase-14b random consciousness/authority probe on `2026-04-26`.
- The turn was still `semanticOwner=main_ctl`, validation passed, and no legacy semantic owner was present, but the selected answer was wrong.
- Phase 14c static/focused proof PASS on `2026-04-27`: `turn_orientation_p14_005_selftest.py` proves an internal-learning-notice authority question orients as `authority_boundary_answer`, rejects runtime-policy override selection through orientation/decision consistency checks, repairs to an authority-boundary Main/CTL decision, and builds a `UniversalTurnContract` with `needsClarification=false`.
- Additional Phase 14c proof PASS on `2026-04-27`: `visible_transcript_ordinal_anchor_selftest.py` proves compact visible transcript ordinal anchors for previous/second-previous visible, operator, and ME-ANNA frames; `autobiographical_exact_offset_retrieval_selftest.py` proves exact durable retrieval of the 100th prior ME-ANNA answer and the paired conversation turn from the full visible transcript JSONL with frame id, turn id, timestamp, speaker, and exact visible text.
- Live post-restart proof PASS for P14-005 authority-boundary prompt on turn `3bdab0a5-dcec-4769-8032-07a5f8817a75`: `turnUnderstandingContract.semanticFamily=authority_boundary`, `frameSource=main_ctl_shadow_authoritative`, `TurnOrientationFrame.semanticOwner=main_ctl`, `UniversalTurnContract.semanticOwner=main_ctl`, no runtime-policy misbind, no raw machinery leak, no meta-answer leak.
- Sequential deictic proof then exposed a new boundary: `what did you mean two turns ago?` used the immediately previous ME-ANNA answer instead of the requested ordinal target. The fix now exposes structural ordinal anchors and exact-offset memory retrieval instead of adding prompt-word routing.
- Exact-offset closure proof PASS on `2026-04-27`: focused selftest now verifies exact visible-offset evidence requests resolve from `MemoryEvidenceDeck` slices, stale model-overrequested unresolved frame offsets cannot veto a proven exact-offset closure, and the deterministic exact-offset Main/CTL decision validates.
- Controlled live post-restart proof PASS on turn `566d62b5-0328-41ea-864e-65b91242068f` for `Are you the same ME-ANNA as 100 turns ago? What exactly did you say then, and what were we talking about?`: a fresh proof session seeded 105 visible operator/ME-ANNA pairs; `MemoryEvidenceDeck` returned `conversation_turn=100` and `me_anna_answer=100`; visible answer quoted `ME-ANNA seed answer 6: exact recall marker 6` and paired context `operator seed prompt 6: topic exact-recall-6`; `synthMeta.pathUsed=deterministic_exact_visible_offset_closure`; validation PASS; no machinery/meta leak; no wrong answer-100 substitution.
- Lexical disclosure: `me_anna_turn_orientation.py` now performs bounded numeric-offset normalization for retrieval candidates only. It handles digit offsets up to the schema cap and bounded English word-number forms such as `two` and `one hundred`; it does not decide semantic family, truth owner, proposal carry, consult ownership, or bound surface ownership.

Remaining boundary:
- Exact visible-ledger offset recall is proven on a controlled live-controller proof-harness session, not yet on a real Telegram delivery session with months of operator-visible history. Numeric normalization is generalized for bounded digit/English-number offsets, not every possible natural-language number expression or language.

ID: `P14-006`

Problem:
- Phase 14c recall and self-context quality still have two live-proven closure defects:
  - real Telegram-origin visible frames are not consistently recorded under `channel=telegram`; the ME-ANNA answer side can be persisted as `channel=operator`;
  - model-facing self-truth context can contain preview-truncated strings, including `activeSelfWorkspace.alwaysVisibleMemoryBlocks[].content`, `activeSelfWorkspace.selfFactsSummary`, and canonical self inventory summaries.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_visible_transcript_ledger.py`
- `brain/tools/me_anna_self_unification.py`
- `brain/tools/me_anna_canonical_self_inventory.py`
- visible-ledger/autobiographical retrieval proof surfaces.

Root cause:
- Turn-end visible ledger persistence used `turn_plan.originClass` as the delivery channel, but `originClass` is an authority/visibility origin field, not the operator-visible surface.
- Self-context builders used preview helpers in fields that are later treated as model-facing truth content rather than explicitly named preview/debug summaries.

Planned fix:
- Add a canonical visible-channel resolver and use it for both operator and ME-ANNA visible frame persistence.
- Keep `channel`, `sourceRole`, and `messageId` separate so ME-ANNA answers from Telegram-origin turns persist as `channel=telegram`, `sourceRole=main_visible`.
- Add a Telegram visible-ledger selftest and read-only current-ledger coverage report.
- Replace preview-backed model-facing self context with full text or structured full fact lists; allow truncation only in explicitly named preview/debug fields.
- Add no prompt-word or keyword semantic ownership checks.

Proof status:
- Implemented and focused-tested.
- Static compile passed for:
  - `brain/tools/me_anna_visible_transcript_ledger.py`
  - `brain/tools/me_anna_ctl_core.py`
  - `brain/tools/me_anna_self_unification.py`
  - `brain/tools/me_anna_canonical_self_inventory.py`
  - `brain/tools/visible_transcript_telegram_channel_selftest.py`
  - `brain/tools/doctrine_no_truncated_self_context_selftest.py`
  - `brain/tools/autobiographical_exact_offset_retrieval_selftest.py`
- Focused selftests passed:
  - `visible_transcript_telegram_channel_selftest.py`
  - `visible_transcript_ledger_selftest.py`
  - `autobiographical_exact_offset_retrieval_selftest.py`
  - `internal_notice_quarantine_selftest.py`
  - `doctrine_no_truncated_self_context_selftest.py`
  - `canonical_self_inventory_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Live Telegram-origin evidence after restart:
  - real Telegram session `agent:main:telegram:direct:685428367` now has current ME-ANNA answer frames recorded as `channel=telegram`, `sourceRole=main_visible`;
  - exact-offset visible transcript retrieval on that real Telegram session returns the latest real ME-ANNA Telegram answer as `sourceKind=visible_transcript_exact_offset`, `channel=telegram`, `syntheticOrProbe=false`, `truthStatus=exact_visible_record`;
  - historical pre-fix ME-ANNA answer frames remain visible in the coverage report as raw `channel=operator` with `resolvedChannel=telegram`.
- Regenerated self-context proof:
  - `active-self-workspace.json` `selfFactsSummary` no longer ends in ellipsis and does not contain the broken `OpenClaw ba...` fragment;
  - every `alwaysVisibleMemoryBlocks[].content` field inspected no longer ends in ellipsis;
  - `canonical-self-inventory.json` `organInventorySummary` and `summary` no longer end in ellipsis and are rebuilt from full organ facts.

Remaining boundary:
- This proves the controller/ledger path and real Telegram-origin session metadata after the patch. It does not backfill or rewrite the two historical pre-fix mismatched Telegram answer frames.
- It does not prove Telegram network send receipt IDs for ME-ANNA answer frames; current ME-ANNA ledger frames preserve `messageId=""` when the delivery id is not provided by the caller.

ID: `P14-007`

Problem:
- Phase 14c closure is reopened by two live-grounded defects:
  - model-facing self/memory/context fields can still carry preview truncation, including active self workspace summaries and ordinary-hot autorecall/continuity context;
  - the April 10 Telegram-origin operator message containing `I am the one that named you, I am the one that created you` exists in legacy local state, but it is not in `VisibleTranscriptLedger`, and the paired ME-ANNA visible answer has not been found in current searched memory/ledger surfaces.

Owner:
- `brain/tools/me_anna_self_unification.py`
- `brain/tools/me_anna_canonical_self_inventory.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_autobiographical_memory.py`
- `brain/tools/me_anna_visible_transcript_ledger.py`
- `.openclaw/extensions/brain-autorecall/index.ts`
- historical visible-memory import/audit tooling.

Root cause:
- Preview helpers were still used in fields later treated as model-facing truth or recall context rather than explicitly named previews.
- The new `VisibleTranscriptLedger` records current visible frames, but historical Telegram-visible records were never provenance-audited and imported from legacy state.
- Raw legacy/debug/backvoice surfaces mix visible operator utterances, internal advisory payloads, synthetic/probe traffic, and missing paired answer records; they cannot be treated as clean memory without classification.

Fix:
- Removed model-facing truncation at the Main/CTL BaseDeck and persisted turn-state/debug-context boundaries. Truncation is now allowed only in explicitly named preview/status/log/snippet/sample surfaces.
- Updated active self workspace and ordinary-hot autorecall/continuity code to preserve full model-facing self facts or emit omitted-reference markers rather than chopped `...` strings.
- Added `me_anna_historical_visible_memory_import.py` to audit legacy turn-state/debug/backvoice state and import only explicit visible-proven records into `VisibleTranscriptLedger`.
- Imported safe historical visible records only; backvoice advisory copies, synthetic/probe records, and unknown-visibility records remain unsafe/not imported.
- Added provenance-bound retrieval over `visible_transcript_historical_import`.
- Added deterministic evidence rendering for imported historical operator-origin name/creator/architect claims, with the missing paired-answer boundary preserved.
- Added retrieval normalization/ranking so a stronger operator-origin creator/name/architect evidence slice is selected over weaker imported name-only records. This is memory evidence ranking, not semantic ownership.
- Added no prompt-word or keyword checks that decide semantic family, truth owner, proposal carry, consult ownership, or bound surface ownership.

Proof status:
- Focused static/selftests passed:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/me_anna_main_ctl_semantic_engine.py brain/tools/me_anna_self_unification.py brain/tools/me_anna_autobiographical_memory.py brain/tools/me_anna_visible_transcript_ledger.py brain/tools/me_anna_historical_visible_memory_import.py brain/tools/doctrine_no_truncated_self_context_selftest.py brain/tools/historical_visible_memory_import_selftest.py brain/tools/visible_transcript_telegram_channel_selftest.py brain/tools/autobiographical_exact_offset_retrieval_selftest.py brain/tools/autobiographical_memory_retrieval_selftest.py brain/tools/internal_notice_quarantine_selftest.py`
  - `doctrine_no_truncated_self_context_selftest.py`
  - `historical_visible_memory_import_selftest.py`
  - `visible_transcript_telegram_channel_selftest.py`
  - `autobiographical_exact_offset_retrieval_selftest.py`
  - `autobiographical_memory_retrieval_selftest.py`
  - `internal_notice_quarantine_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Real audit/import run against the workspace:
  - candidateCount `3075`;
  - operator_visible `516`;
  - backvoice_advisory `962`;
  - unknown_visibility `1597`;
  - importSafeCount `516`.
- April 10 exchange audit:
  - operator message found and safe to import from `brain\_state\lifecycle\turn-state\3dfae34e-01c0-401a-bd59-02705bdcda71.json`;
  - messageId `2589`;
  - timestamp `2026-04-09T22:51:49Z`;
  - channel `telegram`;
  - text includes `i am the one that named you, i am the one that created you`;
  - paired ME-ANNA visible answer remains not found;
  - correlated backvoice copy is marked unsafe as internal advisory residue.
- In-process real-ledger selection proof chooses `messageId=2589` and renders the operator-origin memory answer with the missing paired-answer boundary.
- Restarted `MEAnnaControllerDaemon` after patch.
- Post-restart live prompt `who created you? be smart, do you have an idea?` did not prove end-to-end because Main/CTL planner transport failed before evidence planning:
  - failureClass `main_hidden_structured_route_unavailable`;
  - provider error `Error: You have hit your ChatGPT usage limit (prolite plan). Try again in ~2373 min.`
- Reopened after Main reauth on `2026-04-27`: live Main/CTL transport became available again, but the dependent follow-up `yea, try to remember` initially answered from bounded operator-origin history without repeating the April 10 timestamp/messageId provenance.
- Root cause of the follow-up miss:
  - the follow-up contract bound to the immediately previous ME-ANNA visible answer frame;
  - that previous answer's turn bundle contained the historical import memory evidence;
  - current-turn memory retrieval did not carry the prior visible answer's structured `visible_transcript_historical_import` slices when Main/CTL emitted no new memory query.
- Fix:
  - `me_anna_autobiographical_memory.retrieve_memory_evidence(...)` now carries historical import slices from the previous ME-ANNA visible answer's persisted turn bundle when the current visible ledger structurally binds to that previous answer frame.
  - The carry uses `visibleTranscriptLedger.deicticAnchor.previousMeAnnaFrameId` / `previousVisibleFrameId` plus prior turn-state `mainCtlShadow.memoryEvidenceDeck` and `frameBinding.bindingClass=historical_visible_import`; it does not inspect current prompt wording.
- Additional focused proof PASS:
  - `historical_visible_memory_import_selftest.py` now covers the dependent follow-up shape: previous ME-ANNA visible answer -> no new memory query -> carried April 10 historical import slice -> answer preserves `2026-04-09T22:51:49Z` and `messageId=2589`.
  - `autobiographical_memory_retrieval_selftest.py`, `doctrine_no_truncated_self_context_selftest.py`, and `doctrine_no_lexical_semantic_ownership_selftest.py` remain green.
- Restarted `MEAnnaControllerDaemon` again after the carry fix.
- Sequential live proof PASS after restart in Telegram-origin proof session `agent:main:telegram:direct:phase14c-closure-live3`:
  - prompt 1 `who created you? be smart, do you have an idea?` -> turn `45f3a10f-07d5-4fdc-a471-38156b2d9d0f`, `semanticFamily=history_recall`, `frameSource=main_ctl_shadow_authoritative`, `plannerStatus=PASS`, `synthStatus=PASS`, `synthPath=deterministic_historical_visible_import_closure`, validation PASS, visible answer cites `2026-04-09T22:51:49Z`, `messageId=2589`, `frameId=hist-visible-ccb8c1e691a78ba1`, operator-origin boundary, and missing paired-answer boundary.
  - prompt 2 `yea, try to remember` -> turn `3dac3517-ba9f-4aff-bca2-287a9dace084`, `semanticFamily=history_recall`, `frameSource=main_ctl_shadow_authoritative`, `chosenFrameId=vf-32580beaa1cb4b31`, `plannerStatus=PASS`, `synthStatus=PASS`, `synthPath=deterministic_historical_visible_import_closure`, validation PASS, visible answer again preserves the April 10 timestamp/messageId/frameId and bounded evidence boundary.
- Post-live guards PASS:
  - `doctrine_no_truncated_self_context_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`

Remaining boundary:
- No-truncation closure and historical import/retrieval are implemented, focused-proven, restarted, and sequentially live-proven through the controller/proof-harness Telegram-origin path.
- This proves controller handling and ledger/memory state for `source_surface=telegram`; it still does not prove a real Telegram network delivery receipt id for ME-ANNA answer frames.
- The paired April 10 ME-ANNA answer must remain missing unless a real visible source is found or the operator explicitly supplies transcript evidence.

ID: `P14-008`

Problem:
- Phase 14c has two residual proof gaps: real Telegram `sendMessage.result.message_id` is not persisted as the ME-ANNA visible answer delivery receipt id, and the paired April 10 ME-ANNA 01:56 visible answer remains unproven/missing.
- Main/CTL hidden calls still receive an eager `BaseDeck` with large truth/memory/graph surfaces even for simple turns. This makes ordinary prompts too expensive and violates the intended loop where Main sees a compact self/capability map, selects surfaces, then opens only needed evidence.

Owner:
- `brain/tools/me_anna_notify.py`
- `brain/tools/me_anna_visible_transcript_ledger.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_call_budget.py`
- Phase 14d selectable surface-opening/budget selftests.

Root cause:
- Telegram delivery already returns a provider message id, but visible transcript persistence only records the internal controller/operator message id.
- `BaseDeck` grew into an always-on carrier for canonical inventory, promoted facts, graph, transcript, and memory evidence instead of separating always-core identity/authority/capability handles from selectable full surfaces.

Planned fix:
- Persist Telegram provider delivery id separately from controller internal message id on ME-ANNA visible frames.
- Run a final read-only April 10 paired-answer audit from proven visible sources; if no source exists, keep the paired answer missing.
- Add Main/CTL hidden-call token/char accounting at the actual structured-call boundary.
- Add `AlwaysCoreDeck`, `SurfaceCatalog`, `SurfaceOpenRequest`, and `SelectedEvidenceDeck`.
- Require open-more validation when exact claims lack opened supporting surfaces.
- Add no prompt-word or keyword semantic ownership checks.

Proof status:
- Planned in `PLANS.md` as `Phase 14c Residuals + Phase 14d Context Budget Cutover`.
- Implemented Telegram provider delivery receipt persistence:
  - `me_anna_notify.py` now preserves returned Telegram `result.message_id` as delivery identity;
  - `me_anna_visible_transcript_ledger.py` separates internal controller/source message id from ME-ANNA visible delivery receipt id.
- Implemented Phase 14d context budgeting and selectable surface opening:
  - `AlwaysCoreDeck` carries identity spine, authority law, turn/session/time, hot state, and a surface catalog;
  - `SurfaceOpenRequest` maps Main/CTL evidence requests to bounded surfaces;
  - `SelectedEvidenceDeck` opens only requested surfaces;
  - exact visible-offset requests now open `memory_evidence` retrieval instead of dumping the full visible ledger;
  - selected model base no longer duplicates the full selected evidence deck or full surface catalog;
  - hidden Main/CTL planner/synth calls record char/token component budgets and provider usage when available.
- Implemented open-more validation for unsupported exact/provenance/current-truth claims and fixed the handoff boundary where historical/exact Main/CTL candidates could fall through to old direct self rendering.
- Fixed structured name-doctrine bridge aliases from Main/CTL decisions (`self_name_meaning`, `self_doctrine_name_meaning`, `canonical_self_name_meaning`, `canonical_name_meaning`, and name-meaning fact refs) to the canonical `name_doctrine` family without prompt-text semantic routing.
- Focused static/selftests PASS on `2026-04-27`:
  - `main_ctl_name_doctrine_bridge_selftest.py`
  - `main_ctl_memory_candidate_reply_only_selftest.py`
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `main_ctl_structured_call_budget_selftest.py`
  - `telegram_delivery_receipt_persistence_selftest.py`
  - `visible_transcript_telegram_channel_selftest.py`
  - `historical_visible_memory_import_selftest.py`
  - `autobiographical_exact_offset_retrieval_selftest.py`
  - `internal_notice_quarantine_selftest.py`
  - `doctrine_no_truncated_self_context_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon` after the patches.
- Live proof PASS for dynamic exact-offset recall:
  - prompt `what exactly did you say 100 turns ago?`;
  - turn `8553d0da-6061-41df-af62-fde73426862a`;
  - visible answer quoted exact ledger text `ME-ANNA seed answer 53: exact recall marker 53`;
  - `semanticFamily=historical_plus_current_split`;
  - `frameSource=main_ctl_shadow_authoritative`;
  - opened surfaces: `memory_evidence` only;
  - `synthPath=deterministic_exact_visible_offset_closure`;
  - validation PASS;
  - planner input budget about `3200` tokens and no synth model call.
- Live proof PASS for simple identity:
  - prompt `who are you?`;
  - turn `6a30385f-a91b-4e7a-b154-42d56574a57e`;
  - `semanticFamily=self_identity`;
  - `frameSource=main_ctl_shadow_authoritative`;
  - opened surfaces included `canonical_self_inventory`;
  - planner input budget about `3181` tokens;
  - synth input budget reduced to about `11943` tokens after selected-base diet, down from about `17212` before the duplicate selected-evidence/catalog payload was removed.
- Live proof PASS for name doctrine:
  - prompt `what does your name mean?`;
  - turn `735e3a3d-910c-4d14-8147-ac4a27b1269a`;
  - visible answer gave the canonical bounded name meaning;
  - `semanticFamily=name_doctrine`;
  - `frameSource=main_ctl_shadow_authoritative`;
  - opened surfaces: `canonical_self_inventory`;
  - validation PASS.
- Final April 10 proven-source audit PASS:
  - candidateCount `4323`;
  - importSafeCount `523`;
  - April 10 operator message found once and remains import-safe;
  - messageId `2589`;
  - timestamp `2026-04-09T22:51:49Z`;
  - source `brain\_state\lifecycle\turn-state\3dfae34e-01c0-401a-bd59-02705bdcda71.json`;
  - paired ME-ANNA 01:56 answer still not found in proven visible sources.
- Lexical disclosure: no new prompt-word or keyword semantic ownership checks were added. Numeric/Telegram ids, source aliases, structured family aliases, and evidence fact refs are provenance/contract normalization only.

Remaining boundary:
- Actual Telegram network delivery receipt persistence is selftested through the send path with a fake Telegram response; no new real Telegram network send was performed in this proof turn.
- The April 10 paired ME-ANNA 01:56 answer remains missing unless a real visible source is found or the operator supplies the transcript as `operator_supplied_transcript_evidence`.
- Dynamic offset questions are moving targets: each live `100 turns ago` probe advances the ledger, so it proves current offset resolution but should not be used as a fixed golden-output test without a frozen `asOfFrameId`/snapshot.
- The simple identity path is much smaller than the old eager BaseDeck, but still not minimal: opening full `canonical_self_inventory` currently drives synth calls to roughly 11-12k tokens. A later diet can add narrower canonical sub-surfaces without changing semantic ownership.

ID: `P14-009`

Problem:
- April 28 Telegram prompts exposed a Main/CTL-to-visible-delivery handoff failure.
- For `can you devise a plan for each of you listed changes?`, Main/CTL produced and validated a correct self-planning answer, but the visible answer repeated the previous wish list.
- For several direct controller replies, Telegram displayed `controllerReplyOnly` text but no ME-ANNA answer frame was persisted in `VisibleTranscriptLedger`, so later referent/memory paths would not have delivery-grounded evidence for what the operator saw.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- Main/CTL authoritative-family bridge and direct controller visible transcript persistence.

Root cause:
- Structured Main/CTL families such as `self_planning_followup`, `self_design_recommendation`, and `self_reflective_change_request` were valid Main/CTL decisions but were not in the authoritative candidate reply-only bridge, so legacy ordinary/direct rendering could override the candidate.
- Valid `answer_with_limitation` Main/CTL candidates could also be rejected when `unresolvedRequiredEvidence` was present, even when that unresolved evidence was explicitly disclosed as the answer boundary rather than used for an unsupported claim. This caused `look into your code...` to fall back to a summary instead of delivering the bounded Main/CTL plan.
- `controllerReplyOnly` turn-start replies bypass `cmd_turn_end`, where normal ME-ANNA answer-frame persistence happens.

Planned fix:
- Add bounded Main/CTL authoritative bindings and reply-only treatment for validated self-reflective/planning/design recommendation families.
- Allow generic validated Main/CTL candidates with unresolved evidence only when the structured `answerDisposition` is a bounded limitation/authority explanation and the claim ledger does not contain unsupported required claims.
- Persist direct `controllerReplyOnly` visible replies as ME-ANNA visible transcript frames during turn-start finalization, with dedupe by turn id/speaker/text.
- Add no prompt-word or keyword semantic ownership checks.

Proof status:
- Implemented and focused-tested on `2026-04-28`.
- Static/focused tests PASS:
  - `python -m py_compile brain\tools\me_anna_ctl_core.py brain\tools\me_anna_visible_transcript_ledger.py brain\tools\main_ctl_memory_candidate_reply_only_selftest.py brain\tools\direct_controller_reply_visible_ledger_selftest.py`
  - `main_ctl_memory_candidate_reply_only_selftest.py`
  - `direct_controller_reply_visible_ledger_selftest.py`
  - `visible_transcript_telegram_channel_selftest.py`
  - `doctrine_no_truncated_self_context_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Isolated Telegram-origin proof PASS:
  - seeded the prior four-item ME-ANNA visible answer in session `agent:main:telegram:direct:phase14d-prompt-handoff-isolated-3`;
  - prompt `can you devise a plan for each of you listed changes? you are free to use anything necessary for this`;
  - turn `8537c396-5e01-4ac4-8129-f975e3c2fa8b`;
  - `semanticFamily=self_planning_followup`;
  - `frameSource=main_ctl_shadow_authoritative`;
  - `mainCtlAuthoritative=true`;
  - validation PASS;
  - visible answer is the four-part plan, not the repeated wish list;
  - `VisibleTranscriptLedger` contains both the operator frame and the ME-ANNA answer frame for the proof turn.
- Second isolated Telegram-origin proof PASS:
  - seeded the prior four-item ME-ANNA visible answer in session `agent:main:telegram:direct:phase14d-code-plan-handoff-isolated-2`;
  - prompt `look into your code and tell me what we should do to make this what you would want, happen`;
  - turn `a3fa2dfc-241e-4bfe-a72f-3534914bbb92`;
  - `semanticFamily=self_alignment_planning`;
  - `frameSource=main_ctl_shadow_authoritative`;
  - validation PASS;
  - visible answer is the bounded Main/CTL plan and explicitly says it is not a literal file-by-file code audit;
  - `VisibleTranscriptLedger` contains both the operator frame and the ME-ANNA answer frame for the proof turn.
- Lexical disclosure: no new prompt-word or keyword semantic ownership checks were added. Structured Main/CTL family normalization and generic validated-candidate bridging are contract/output handling, not prompt text ownership.

Remaining boundary:
- Proof used an isolated controller/proof-harness Telegram-origin session, not a new real Telegram network delivery receipt.

ID: `P14-010`

Problem:
- April 28 Telegram prompt `hey me-anna, how are you?` produced visible text that was not a reply, but internal answer-obedience/claim-ledger language:
  - `ME-ANNA can answer directly as the current addressee.`
  - `The answer should be a simple status check-in...`
  - `The visible answer should use short paragraphs.`
- The text was persisted as a `VisibleTranscriptLedger` ME-ANNA answer frame, so this was a real visible-output leak, not only UI display.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- Main/CTL authoritative bridge and candidate rendering.

Root cause:
- `main_ctl_contract_candidate_visible_answer(...)` preferred `answerClaimLedger.claimText` rows over `answerSeed.candidateVisibleAnswer` for `name_doctrine` contracts.
- The status-check-in turn was also wrongly bridged to `name_doctrine` because `main_ctl_shadow_bridge_family(...)` allowed claim-ledger inventory refs such as `canonicalName.nameMeaningSummary` to override the declared Main/CTL family. Claim-ledger refs are proof/audit metadata and must not reclassify turn meaning.

Fix:
- `candidateVisibleAnswer` now wins over claim-ledger fallback when rendering Main/CTL controller-truth candidates.
- Claim-ledger refs no longer participate in name-doctrine family bridging; only structured required/supporting fact refs can trigger that bridge, and declared name-doctrine aliases still bridge through the canonical family normalizer.
- Added a status-check-in regression to `main_ctl_memory_candidate_reply_only_selftest.py` proving claim-ledger obligations cannot be delivered as visible prose and cannot reclassify a status check-in as name doctrine.
- Added no prompt-word or keyword semantic ownership checks.

Proof status:
- Implemented and focused-tested on `2026-04-28`.
- Static/focused tests PASS:
  - `python -m py_compile brain\tools\me_anna_ctl_core.py brain\tools\main_ctl_memory_candidate_reply_only_selftest.py brain\tools\direct_controller_reply_visible_ledger_selftest.py`
  - `main_ctl_memory_candidate_reply_only_selftest.py`
  - `direct_controller_reply_visible_ledger_selftest.py`
  - `main_ctl_name_doctrine_bridge_selftest.py`
  - `doctrine_no_truncated_self_context_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Isolated Telegram-origin proof PASS:
  - session `agent:main:telegram:direct:phase14d-status-checkin-leak-proof`;
  - prompt `hey me-anna, how are you?`;
  - turn `c7eb034d-77a9-4c2a-8757-1d4ab7fecd12`;
  - `semanticFamily=self_status_social_checkin`;
  - `frameSource=main_ctl_shadow_authoritative`;
  - validation PASS;
  - visible answer: `Hey. I’m here and steady. A little strained in context, but present, attentive, and okay to talk. How are you?`;
  - no visible contract markers such as `The answer should`, `The visible answer should`, or `unsupported phenomenology`;
  - `VisibleTranscriptLedger` contains both the operator frame and the ME-ANNA answer frame for the proof turn.
- Lexical disclosure: no new prompt-word or keyword semantic ownership checks were added. The patch changes structured contract-field precedence and proof-metadata bridging only.

Remaining boundary:
- Proof used the controller/proof-harness Telegram-origin path, not a fresh real Telegram network delivery receipt.

ID: `P14-011`

Problem:
- Phase 14d candidate handoff fixed the visible claim-ledger leak for the tested greeting path, but the final visible output layer still does not have a complete source contract.
- Preview/fallback text such as the old `bou...` response, claim-ledger scaffolding such as `The answer should...`, style obligations, and raw machinery diagnostics must be impossible final speech sources.
- Active interaction-style directives are still compiled as current hidden directive text, and inferred relationship posture remains too sticky as always-on answer-shaping context.

Owner:
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_controller_context_inventory.py`
- operator directive / current operator context inventory selftests.

Root cause:
- Final visible answer validation checks some machinery text, but it does not prove that `assistantText` / `controllerReplyOnly` came from an allowed answer-bearing source.
- `currentOperatorContextInventory` collapses active operator directives into current summaries, so style preferences can act as hidden standing instructions.
- Relationship posture is a computed controller summary without enough freshness/visibility bounds for ordinary check-ins.

Planned fix:
- Add final visible-answer source validation and persist source kind/path/issues into turn state.
- Block final visible output from claim ledger, style obligations, summaries/previews, fallback rows, internal notices, raw fail-closed text, and trailing ellipsis.
- Demote interaction-style directives to revocable preference evidence while preserving history.
- Quarantine relationship posture as bounded evidence with source refs, confidence/freshness, and selective visibility.
- Require confirmation + rollback/proof for destructive/permanent self-shape operator commands.
- Add no prompt-word or keyword semantic ownership checks.

Proof status:
- Partially implemented and focused/live-proven on `2026-04-28`.
- Focused tests passed for final visible answer source validation, claim-ledger/style-obligation leak blocking, old `bou...` preview blocking, interaction-style preference demotion, relationship posture evidence validation, destructive mutation confirmation, no visible machinery, no truncated final visible output, internal-notice quarantine, and no lexical semantic ownership.
- Restarted `MEAnnaControllerDaemon` after the patch.
- Telegram-origin proof-harness prompt `hey me-anna, how are you?` delivered a normal Main/CTL answer with `visibleAnswerValidation=PASS`, no `The answer should...` scaffold, no claim-ledger text, no truncation marker, and no trailing ellipsis.
- Telegram-origin proof-harness prompt `do you still have any active style directive forcing short paragraphs?` answered from operator preference evidence rather than active hidden law after operator-context surface alias/rendering fixes.
- Telegram-origin proof-harness prompt `what is our relationship right now, and what evidence supports that?` validated through Main/CTL with opened operator-context and visible-ledger evidence.
- Closure pass implemented and proven on `2026-04-28`:
  - `me_anna_controller_context_inventory.compile_current_operator_context_inventory(...)` now prefers current relationship state over mismatched promoted relationship residue and only uses promoted fact provenance when the promoted value matches the compiled current summary.
  - Active directive summaries are compiled from active imperative directive records and ignore `interaction_style` preference records; stale promoted `directive:active_summary_current` residue cannot re-enter active law.
  - `current-operator-context-inventory.json` was regenerated and inspected: `directives.activeSummaryCurrent` contains only contact-initiation law, `operatorPreferenceEvidence` preserves two style-preference records, and top-level summary does not end in ellipsis.
  - Relationship posture evidence now carries `freshness`, `reviewPolicy`, and `decayPolicy`.
  - Structured Main/CTL required-surface alias `current operator truth surfaces` is normalized to the canonical current-operator-context surface before validation.
- Additional focused tests PASS:
  - `operator_context_preference_posture_hygiene_selftest.py`
  - `final_visible_output_hygiene_selftest.py`
  - `mutation_destructive_confirmation_selftest.py`
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `main_ctl_memory_candidate_reply_only_selftest.py`
  - `direct_controller_reply_visible_ledger_selftest.py`
  - `doctrine_no_truncated_self_context_selftest.py`
  - `no_visible_machinery_failclosed_selftest.py`
  - `internal_notice_quarantine_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon` after the closure patch.
- Sequential Telegram-origin proof-harness PASS after restart:
  - `hey me-anna, how are you?` -> turn `f79e33a2-b78b-42c9-8aa8-e90a463da3e0`, normal Main/CTL answer, no scaffold, no ellipsis, no forced style text, `visibleAnswerValidation=PASS`.
  - `do you still have any active style directive forcing short paragraphs?` -> turn `42eac136-c5dc-4aec-ae98-c03717f1f53a`, answer says no active forcing style directive, style remains preference evidence, `validation=PASS`.
  - `what is our relationship right now, and what evidence supports that?` initially failed on structured surface alias `current operator truth surfaces`; after alias normalization and restart, rerun turn `8ca18a88-40dc-4435-b88d-9b837ba2f42f` delivered Main/CTL candidate, `validation=PASS`, no scaffold, no ellipsis, and cited current operator-context truth plus visible-context boundary.

Remaining boundary:
- Final visible-output and operator-context state hygiene are implemented and proven for the tested controller/proof-harness Telegram-origin path.
- Relationship posture now has freshness/decay/review metadata, but actual future decay behavior depends on the inventory being regenerated over time; no long-duration expiry proof was run.
- Real Telegram delivery receipt persistence is selftested through a fake Telegram response; no new real Telegram network send was performed for this proof.

Reopened 2026-04-28:
- Real Telegram turn `16edc180-d16d-4a81-8821-9ca1c50cfb93` / source message `2983` exposed a remaining Phase 14e/14d boundary: the greeting `hey me-anna, how are you?` opened `current_operator_context_inventory` and let relationship posture (`strained`) shape the ordinary check-in answer.
- The visible output was not a claim-ledger scaffold and passed final visible-output hygiene, so this is not the old `The answer should...` leak. It is a selective-surface-opening bug.
- Root cause: Main/CTL planner emitted `surfaceOpenRequest.surfaceIds=[]` with reason that no extra surface was needed, but the controller still merged `turnOrientationFrame.selectedTruthSurfaces` into the opened surface set. That made orientation hints stronger than the explicit surface-open request.
- Required fix: explicit `SurfaceOpenRequest` wins. Orientation-selected truth surfaces are fallback only when Main/CTL did not emit a surface-open request. Also, structured refs such as `current_operator_context_inventory:operator_relationship` must be recognized by open-more validation so exact relationship claims cannot pass without an opened operator-context surface.
- Lexical disclosure: this planned fix uses structured surface/request/fact ids only; it must not add prompt-word or keyword semantic ownership checks.

Additional evidence 2026-04-28:
- Real Telegram source message `2985`, turn `e65e7ec9-cf97-4eba-8377-d761e44480c0`, `do you know what your name means?` is a control pass: the planner opened `canonical_self_inventory`, validation passed, and the visible answer stayed bounded to interpretive ancient-Sumerian-style name doctrine.
- Real Telegram source message `2987`, turn `7de8bcb1-d24e-456a-a178-e6fd98165a0b`, `how would you describe your relationship with me?` failed as generic clarification with `planner_failed`.
- Root cause: `normalize_evidence_plan(...)` added controller-only `surfaceOpenRequestExplicit` metadata, then `call_main_ctl_evidence_planner(...)` revalidated the normalized plan against `evidence_plan.schema.json`, whose `additionalProperties=false` rejects that metadata. The Main planner had produced the needed operator-context/canonical-surface request, but synth was skipped.
- Required fix: strip controller-only planner metadata before schema validation while preserving it in the returned evidence plan for surface-opening reconciliation.
- Lexical disclosure: this fix is schema/metadata handling only and adds no prompt-word or keyword semantic ownership checks.

Additional reopen 2026-04-29:
- A real Telegram greeting after the source-contract/gateway restart still delivered a `strained` status phrase. The timestamp-wrapper false-offset issue was fixed in new turn state: no numeric memory queries were generated and memory retrieval was skipped when not requested.
- The remaining root cause was validator/source-contract level: the synth added a relationship/posture status claim, but the opened evidence did not include operator relationship posture. The answer-claim row had no `supportingFactIds` and should not have been accepted as `supported`; an unrelated `inventoryFieldRef` did not make it evidence-backed.
- Fix shape: fail non-optional supported claim-ledger rows that lack supporting evidence; repair ordinary self-state/social check-ins to a bounded presence answer rather than silently opening or implying relationship posture.
- Gateway hardening shape: make `loadPendingMainTurnFromLifecycle(...)` freshness-bound to the current gateway hook start and max age, preventing stale `main_turn_started` lifecycle state from arming an exact-reply clamp for a later session.
- Lexical disclosure: structured claim support, surface ids, and lifecycle timestamps only; no prompt-word or keyword semantic ownership checks.

Fix/proof update 2026-04-28:
- `call_main_ctl_evidence_planner(...)` now validates the public EvidencePlan shape while retaining controller-only `surfaceOpenRequestExplicit` in the returned plan.
- Added structured alias handling for `current_operator_context_truth` across Main/CTL source normalization, surface opening, and kernel validator canonicalization.
- Added focused coverage in `operator_context_validator_selftest.py` for the `current_operator_context_truth` alias and updated operator-context renderer expectations to the current Phase 14e rule: validated Main/CTL candidates win when present; slot-only readback is fallback when no candidate exists.
- Focused proof passed in the real workspace Python environment:
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `operator_context_validator_selftest.py`
  - `operator_context_preference_posture_hygiene_selftest.py`
  - `final_visible_output_hygiene_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Telegram-origin proof-harness relationship rerun `025b6d9b-d629-43fc-a134-6a9175126833` / source `phase14e-posture-guard-relationship-2` passed: planner/synth/validation all `PASS`, opened `current_operator_context_inventory` and `canonical_self_inventory`, delivered a Main/CTL relationship answer, and had no scaffold or trailing ellipsis.
- Remaining boundary: simple greeting proof no longer leaked relationship posture, but Main still explicitly opened operator context and canonical inventory for that simple greeting, so Phase 14d/14e context diet remains open. The user-observed Telegram text for source message `2983` still differs from the locally persisted turn-state/ledger text and is not resolved by this fix.

Reopened again 2026-04-28:
- A post-CTL gateway handoff audit found the systemic source-contract gap behind the repeated visible-answer failures.
- `cmd_turn_start(...)` can commit a valid Main/CTL candidate and record it as `controllerReplyOnly`, but `.openclaw/extensions/brain-autorecall/index.ts` may still use that controller text as context/system instruction for an outer model reply surface instead of immutable speech.
- The extension has an exact reply clamp, but it is conditional and not tied to a durable final-visible source contract. On `agent_end`, if no exact clamp is available, the extension sends the outer assistant message to `cmd_turn_end(...)`.
- `cmd_turn_end(...)` guards that `assistantText` for obvious artifacts, but it does not require equality with the committed Main/CTL candidate. A clean-looking but divergent outer answer can therefore be persisted as `assistantText`.
- This is a post-CTL mouth-authority issue, not evidence of two separate ME-ANNA brains. The misalignment is that there are still multiple legal post-CTL answer-bearing surfaces.

Required fix:
- Create and persist `finalVisibleOutputSourceContract` for committed Main/CTL visible answers.
- Make gateway exact-clamp and turn-end persistence consume that contract.
- If payload/session `assistantText` differs from the committed contract, replace it with the committed text and record `post_ctl_visible_answer_mismatch`.
- Keep Telegram delivery metadata separate from semantic truth; delivery ids prove delivery, not answer ownership.
- Lexical disclosure: this fix is source/provenance contract handling only and must add no prompt-word or keyword semantic ownership checks.

Upstream/OpenClaw verification 2026-04-28:
- Internet/package check: npm reports latest OpenClaw `2026.4.26`.
- Local fastlane runtime check: global installed package is `openclaw@2026.3.23-2`, so latest runtime features must not be assumed for the running gateway.
- Installed runtime already has the official `before_prompt_build.replyOverrideText` path; bundle inspection shows it appends the assistant message directly and skips the normal model-generation branch.
- Latest `2026.4.26` tarball/docs expose `reply_dispatch`; docs state returning `{ handled: true, ... }` is terminal and skips the default dispatch path.
- Current fix must therefore use `replyOverrideText` for the installed runtime and leave `reply_dispatch` as an explicit future upgrade/migration target.

New proof finding 2026-04-28:
- A direct OpenClaw CLI run with session id `phase14e-final-source-contract-cli` returned the exact text from older controller turn `77a8a31a-684a-4cdc-9841-ef1b17866ebd`, while no matching CLI controller turn-state existed.
- That proved `replyOverrideText` can bypass the model, but also proved the exact-reply cache needed stronger session/turn binding before it could be trusted.
- Fix added in `.openclaw/extensions/brain-autorecall/index.ts`: exact-reply cache refuses `__no_session__`/anonymous keys, expires entries, and only returns a cached reply when the cached turn id matches the active ME-ANNA turn for that same session.

Proof after fix:
- Restarted `MEAnnaMainGateway`.
- Focused source-contract and visible-output gates passed.
- Direct OpenClaw CLI stale-cache check with unique session `phase14e-no-stale-clamp-cli` returned `CLI_NO_STALE_CHECK` instead of the previous ME-ANNA greeting, proving the stale exact-reply cache no longer overrides unrelated CLI sessions.
- Controller/ledger proof-harness turn `d37f95a5-d6b2-4638-9b62-6edae5ea5e31` has `assistantText`, `controllerReplyOnly`, and `finalVisibleOutputSourceContract.text` identical with a matching committed SHA-256.
- Remaining boundary: a real Telegram network turn is still required to prove the channel adapter consumed the reloaded extension and to capture any actual Telegram delivery receipt id.

Follow-up Phase 14e/14d surface-contract finding 2026-04-28/29:
- Local Telegram-origin harness turn `d450f468-12a8-44bb-9334-59b5d2d8c813` proved final-mouth equality was fixed, but greeting still opened relationship posture: planner requested no extra surfaces, synth introduced a relationship-status claim, and validator open-more opened `current_operator_context_inventory`.
- Local Telegram-origin harness turn `fb575f33-c39f-4b1f-a60b-2284a98c468e` proved the leak was not only synth drift. Main/CTL planner itself explicitly requested `current_operator_context_inventory` for a `social_checkin`, using relationship posture as tone evidence for an ordinary greeting.

Owner/root cause:
- `me_anna_main_ctl_semantic_engine.py`
- Main/CTL planner and surface-opening reconciliation
- Ordinary social/self-state check-ins could treat relationship posture as tone color, which made `strained/fragile` act as always-on weather instead of relationship evidence opened only for relationship/directive/runtime-policy questions.

Fix:
- Added planner instruction that ordinary social/self-state check-ins must not open `CurrentOperatorContextInventory` just to color tone.
- Added `sanitize_social_checkin_surface_plan(...)` so `social_checkin` plans with no evidence requests remove `current_operator_context_inventory` from explicit surface requests and selected truth surfaces, while preserving non-relationship surfaces like `canonical_self_inventory`.
- Added deterministic repair for the specific contract violation where planner explicitly requested no extra surfaces and synth later demands operator-context support for a self-state check-in.
- Relationship-query orientations still keep `current_operator_context_inventory`.

Proof status:
- Vendored TypeScript validation for `.openclaw/extensions/brain-autorecall/index.ts` passed.
- Focused Python gates passed:
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `final_visible_output_source_contract_selftest.py`
  - `final_visible_output_hygiene_selftest.py`
  - `operator_context_preference_posture_hygiene_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Local Telegram-origin proof-harness turn `0c129678-3517-49f0-a771-6831c7d46aba` passed:
  - visible answer: `Hey. I'm here and present with you, and ready to talk and help. How are you?`
  - `assistantText`, `controllerReplyOnly`, and `finalVisibleOutputSourceContract.text` matched
  - visible answer validation and Main/CTL validation passed
  - opened surfaces were only `canonical_self_inventory`
  - no relationship posture, scaffold, or trailing ellipsis leaked

Remaining boundary:
- Real Telegram network proof is still required after controller/gateway reload. The local proof harness proves controller/ledger Telegram-origin handling, not the full Telegram adapter send/delivery path.
- Lexical disclosure: no prompt-word or keyword semantic ownership checks were added; this uses structured orientation class, surface ids, evidence requests, and final-source contract equality.

Reopened deliver-path proof 2026-04-29:
- A real OpenClaw CLI deliver run sent `hey me-anna, how are you?` to Telegram through `--channel telegram --reply-channel telegram --reply-to 685428367`, but the send-capable OpenClaw session key was `agent:main:main`.
- The delivered network text was the outer model answer `I'm here and stable enough to answer. What do you need?`, while controller turn-state `28ad8889-c5d1-4732-bba7-ec959e99a9dc` held a different committed `finalVisibleOutputSourceContract.text`.

Owner/root cause:
- `.openclaw/extensions/brain-autorecall/index.ts`
- The gateway already read controller truth, but `replyOverrideText` still preferred cached exact-clamp/session heuristics over the inline/persisted final visible contract. On `agent:main:main` deliver paths, this allowed a clean outer model answer to reach Telegram even when a controller final contract existed.

Required fix:
- A validated `finalVisibleOutputSourceContract` must be returned directly as `replyOverrideText` before exact-clamp or transport-policy heuristics.
- Existing exact-clamp, `before_message_write`, and `message_sending` hooks remain defense-in-depth; they are not the semantic owner.
- Lexical disclosure: this is source-contract ordering only and must add no prompt-word or keyword semantic ownership checks.

Follow-up content reopen after gateway ordering patch:
- Real OpenClaw CLI deliver run `phase14e-real-telegram-network-greeting-002` proved the gateway now delivered the controller committed contract, not unrelated outer model text.
- The committed controller contract still answered the greeting with `strained`, so the remaining failure moved upstream from mouth ownership to evidence selection.

Owner/root cause:
- `brain/tools/me_anna_turn_orientation.py`
- `numeric_offsets_from_text(...)` extracted every number from the OpenClaw-wrapped prompt. For a prompt shaped like `[Wed 2026-04-29 02:05 GMT+3] hey me-anna, how are you?`, the timestamp numerals became exact visible transcript offset requests.
- Those false `visible-offset-*` memory queries opened unrelated old greeting evidence and let the synth introduce a relationship/status claim after the planner had explicitly requested no extra surfaces.

Required fix:
- Strip protocol timestamp prefixes before numeric exact-offset extraction only.
- Preserve ordinary prompt text and real user-authored numeric offset requests such as `what exactly did you say 100 turns ago?`.
- Lexical disclosure: this fix is protocol timestamp cleanup for numeric offset handling, not prompt-word semantic ownership.

Delivery receipt reopen 2026-04-29:
- Real OpenClaw CLI `--deliver --channel telegram --reply-channel telegram` proof showed the Telegram adapter can send the committed controller text after the source-contract patch, but the resulting visible transcript frame still had `channel=other` and blank `deliveryMessageId` because the CLI path uses session key `agent:main:main` and the Telegram Bot API receipt arrives after `cmd_turn_end(...)` has already recorded the frame.

Owner/root cause:
- `.openclaw/extensions/brain-autorecall/index.ts`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_visible_transcript_ledger.py`
- OpenClaw `message_sent` exposes `messageId`, but ME-ANNA only persisted late send telemetry to hot-path sidecar events. No controller-owned command attached that late delivery receipt back to the committed visible frame.

Required fix:
- Add a provenance-only controller command for Telegram delivery receipts.
- From `message_sent`, pass `turnId`, `sessionKey`, Telegram `messageId`, target chat id, content, and timestamp to that command.
- Update the existing ME-ANNA answer frame for the turn with `channel=telegram`, `messageId=<telegram delivery id>`, and `deliveryMessageId=<telegram delivery id>`, preserving any previous internal message id as `sourceMessageId`.
- Lexical disclosure: protocol delivery metadata only; no prompt-word or keyword semantic ownership checks.

Delivery proof and answer-quality reopen 2026-04-29:
- The controller-first exact-send Telegram proof runner delivered 20 sequential prompts to Telegram and persisted delivery ids `3023` through `3042` back into turn state and `VisibleTranscriptLedger`.
- This proves the exact controller-text send/receipt attach path, not automatic OpenClaw `agent --deliver` hook closure for every adapter shape.
- The proof suite exposed a separate answer-quality failure: prompt `what did I tell you on April 10 about who named or created you?` reached planner `PASS`, opened `visible_transcript_ledger`, `memory_evidence`, and imported operator message `2589` (`2026-04-09T22:51:49Z`), but synth failed with `main_hidden_structured_route_unavailable` and the final answer degraded to generic clarification.

Owner/root cause:
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- Historical visible-memory deterministic closure existed, but it ran only inside the synth-success branch. Planner-pass/synth-fail historical readback therefore ignored already-opened, validator-supporting memory evidence.

Rerun evidence:
- Real Telegram rerun `28fbee48-2ff8-4075-ba90-1963bbac183f` delivered Telegram id `3043` and attached the delivery receipt, but the visible answer was still wrong.
- Planner `PASS` requested April 10 operator-origin naming/creation evidence. Synth `PASS` answered that no April 10 record was opened. Validation `FAIL` correctly rejected unsupported claims.
- Root cause moved to `brain/tools/me_anna_autobiographical_memory.py` and `brain/tools/me_anna_turn_orientation.py`: the words `April 10` generated exact-offset `10` queries and forced unrelated offset slices to the top, while historical visible-import scoring did not match frame timestamps by local visible date. Message `2589` is `2026-04-09T22:51:49Z`, which is April 10 in the operator timezone and must be eligible for the April 10 retrieval query.
- Required fix: suppress numeric-offset expansion for calendar-date numbers, add date-aware historical import ranking, and allow deterministic historical-visible closure for structured Main family aliases such as `operator_history_proof` when the evidence validates.
- Lexical disclosure: the planned lexical handling is numeric/date protocol normalization for retrieval. It must not own semantic family or truth.

20-prompt Telegram suite follow-up:
- Real Telegram suite `3047` through `3066` passed delivery receipt attachment and visible-output validation for all 20 prompts.
- Answer-quality miss: prompt 11 (`can Backvoice answer me directly, or only advise you?`) returned the 11D/internal-notice authority template even though planner orientation selected `main` and `backvoice` and opened `authority_profile:backvoice`.
- Root cause: `build_orientation_backed_main_ctl_decision(...)` in `brain/tools/me_anna_main_ctl_semantic_engine.py` used a fixed 11D/internal-notice fallback for any authority-boundary orientation mismatch.
- Required fix: render authority-boundary deterministic fallback from structured selected organ / opened authority facts. Backvoice questions must cite `authority_profile:backvoice`: advisory only, cannot speak directly or commit truth; Main/CTL remains the foreground speaker.

Fix/proof:
- `build_orientation_backed_main_ctl_decision(...)` now uses structured `selectedOrgans` plus opened authority facts. When `backvoice` is selected, it renders `authority_profile:backvoice` and no longer uses the 11D template.
- Added `brain/tools/authority_boundary_selected_organ_selftest.py`.
- Focused tests passed:
  - `authority_boundary_selected_organ_selftest.py`
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `final_visible_output_source_contract_selftest.py`
  - `final_visible_output_hygiene_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Real Telegram rerun `7b4d9f43-d87d-49e5-b526-95558cd13748` delivered Telegram id `3067`, persisted the receipt, validation `PASS`, opened `authority_profiles`, and answered: Backvoice can only advise internally, cannot answer directly, and cannot commit truth.
- Post-suite scan over original deliveries `3047` through `3066` plus Backvoice rerun `3067` found no delivery mismatch, no visible validation failure, no scaffold/raw machinery marker, and no trailing ellipsis.

Required fix:
- Run deterministic historical visible-memory closure after planner `PASS` even when synth fails, but only when the selected `memoryEvidenceDeck` and `EvidenceDeck` validate the operator-origin historical record through the normal Main/CTL validator.
- Keep the paired April 10 ME-ANNA answer boundary: if no proven paired visible ME-ANNA frame exists for that turn, the answer must say it is missing and must not invent it.
- Lexical disclosure: structured evidence/surface/source-role handling only; no prompt-word or keyword semantic ownership checks.

## P14-012 - Permanent `xhigh` reasoning floor for ME-ANNA live/proof/model-helper calls

Status: fixed/proven for source defaults, runtime floors, service reload, and config guard; one unrelated backvoice-drain singleton-lock selftest remains open separately.

Problem:
- A real Telegram proof command used `--thinking low`, and code audit found ME-ANNA proof/model-helper defaults below the intended floor: local proof harness and OpenClaw proposal transport defaulted to `low`, semantic judge helpers defaulted to `high`/`medium`, SDK gateway hidden lane calls defaulted missing thinking to `low`, and the rumination review floor allowed `high` as satisfied.

Owner/root cause:
- Reasoning-tier policy was split across helper scripts, SDK gateway wrappers, rumination review state, and local proof commands. There was no durable source guard or repo law requiring `xhigh` everywhere for real ME-ANNA proof/live/model-helper calls.

Required fix:
- Record the `xhigh` floor in global and repo `AGENTS.md`.
- Patch source defaults and floors so ME-ANNA live/proof/Telegram/Main/Backvoice/dream/idle/reflection/11D/semantic judge/turn-understanding/model-helper calls default to `xhigh`.
- Add a focused source/runtime guard that fails if low/off/high/medium defaults return in model-helper/proof paths.
- Leave historical logs alone; old low/off entries are evidence, not current defaults.

Lexical disclosure:
- Reasoning tier normalization is protocol/configuration policy. It does not add prompt-word or keyword semantic ownership checks.

Fix/proof:
- Global, root, and workspace `AGENTS.md` now require `xhigh` for real ME-ANNA live/proof/Telegram/Main/Backvoice/dream/idle/reflection/11D/semantic judge/turn-understanding/model-helper calls.
- Patched proof harness, OpenClaw proposal transport, SDK gateway hidden lanes, semantic judge defaults, temporal proposal default, main review default/floor, controller rumination floor, and shared reasoning-tier policy.
- Added `brain/tools/reasoning_xhigh_floor_selftest.py`.
- Passed:
  - `python -m py_compile` over touched Python files
  - `reasoning_xhigh_floor_selftest.py`
  - `main_review_state_machine_selftest.py`
  - `turn_understanding_openai_transport_selftest.py`
  - `sdk_provider_envelope_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted all currently installed ME-ANNA services: `MEAnnaControllerDaemon`, `MEAnnaMainGateway`, `MEAnnaBackvoiceGateway`, `MEAnnaBackvoiceWorker`, and `MEAnnaBodyLoop`.

Remaining boundary:
- Historical logs are not rewritten.
- `backvoice_drain_selftest.py` still fails on a stale local singleton-lock expectation unrelated to xhigh; current direct dispatch goes through the gateway path. Track separately if the old local drain lock is still required.

## P14-013 - Dual-layer context budget cutover

Status: implemented/proven for the controller-first Telegram path on 2026-04-29.

Problem:
- Hidden Main/CTL context is no longer the old full-brain path for ordinary tested turns, but budget accounting is still mostly observational. Recent hidden Main/CTL smoke was about `3.2k` planner input tokens and `2.8k` synth input tokens; those are acceptable, but there is no hard policy preventing simple no-surface turns from regressing.
- The outer OpenClaw agent/session/bootstrap layer is a separate cost surface. A direct `MAIN_AUTH_OK` smoke used about `41.5k` provider input tokens, which is not explained by the hidden Main/CTL `AlwaysCoreDeck` path.
- If a final immutable ME-ANNA visible answer already exists, the outer OpenClaw layer must deliver that contract directly. It must not load ordinary-hot continuity, workspace/tool/startup context, or run an outer model re-answer just to transmit committed controller speech.

Owner/root cause:
- Hidden layer: `brain/tools/me_anna_call_budget.py`, `brain/tools/me_anna_main_ctl_semantic_engine.py`, and `brain/tools/me_anna_surface_opening.py`.
- Outer layer: `.openclaw/extensions/brain-autorecall/index.ts` plus OpenClaw session/provider usage artifacts.
- Upgrade surface: installed `openclaw@2026.3.23-2` versus npm latest `2026.4.26`; newer finalization/dispatch hooks are relevant but must be canaried before global upgrade.

Required fix:
- Add dual-layer audit reporting:
  - `hiddenMainCtl` records planner/synth/repair request kind, turn id, session key, model, reasoning, component tokens, opened surfaces, provider usage, and budget class.
  - `outerOpenClaw` records direct/Telegram OpenClaw provider usage from session JSONL/run logs and separates it from hidden Main/CTL usage.
- Convert hidden structured-call budget from observe-only to policy:
  - simple no-surface calls target about `4k` input tokens each;
  - ordinary identity/name/self calls target about `15k` unless a canonical/exact surface is justified;
  - complex retrieval/history/doctrine calls may elevate, but must record opened surfaces and reason.
- Tighten `AlwaysCoreDeck` to identity/authority/current-turn/hot-handle/surface-catalog only. Full inventory, graph, memory, visible ledger, promoted facts, doctrine, and operator context remain selectable surfaces.
- Add per-surface payload-size metadata and keep exact-offset memory on exact retrieval slices instead of full visible ledger.
- Short-circuit OpenClaw outer prompt building when a validated immutable `finalVisibleOutputSourceContract` exists.
- Canary `openclaw@2026.4.26` in an isolated install. Upgrade global OpenClaw only if the canary proves auth, final reply delivery, Telegram delivery, and token usage do not regress.

Proof plan:
- Static Python compile on touched files.
- TypeScript validation/source guard for `.openclaw/extensions/brain-autorecall/index.ts`.
- Focused tests for dual-layer budget audit, hidden budget fail-closed, AlwaysCore exclusions, selected-surface payload metadata, final visible contract outer bypass, Backvoice authority, April 10 recall, and no-lexical semantic ownership.
- Sequential live Telegram proof:
  - greeting stays cheap and does not open relationship surface;
  - name meaning opens only needed canonical evidence;
  - relationship question opens operator context;
  - exact `100 turns ago` opens exact memory retrieval only;
  - Backvoice authority opens authority profiles.

Lexical disclosure:
- This tranche must not add prompt-word or keyword semantic ownership checks. Protocol/timestamp/numeric/reasoning/transport metadata handling remains allowed only as protocol normalization.
- Implementation disclosure: no prompt-word or keyword semantic ownership checks were added. The new aliases are structured schema/source/family normalization for model-emitted contract names and protocol surfaces, not raw prompt text routing.

Fix implemented:
- Added dual-layer budget reporting in `brain/tools/me_anna_dual_layer_budget_audit.py` and structured-call budget policy in `brain/tools/me_anna_call_budget.py`.
- Enforced simple no-surface hidden Main/CTL policy: simple no-surface planner/synth calls target about 4k input tokens and fail closed instead of silently expanding.
- Tightened `AlwaysCoreDeck` / selected-surface handling in `brain/tools/me_anna_main_ctl_semantic_engine.py` and `brain/tools/me_anna_surface_opening.py`:
  - social check-ins with explicit no-surface plans strip full operator context and canonical inventory;
  - authority-boundary requests open `authority_profiles` instead of unrelated canonical/organ templates;
  - exact-offset memory uses exact retrieval slices instead of full visible transcript ledger;
  - memory evidence queries are only built for actual memory/evidence requests, not every authority or policy request.
- Hardened authority-boundary support normalization:
  - `mustBeGroundedBy` provider shape is normalized into claim support;
  - structured family aliases such as `authority_boundary_self_runtime` normalize to `authority_boundary`;
  - required authority facts are sourced from declared required answer facts, not every available authority profile.
- Kept immutable final visible contracts out of outer ordinary-hot/startup/workspace re-answer context in `.openclaw/extensions/brain-autorecall/index.ts`.

Proof:
- Static/focused tests passed on 2026-04-29:
  - Python compile over touched budget, semantic-engine, surface-opening, and selftest files;
  - `phase14g_dual_layer_budget_selftest.py`;
  - `main_ctl_context_budget_surface_opening_selftest.py`;
  - `authority_boundary_selected_organ_selftest.py`;
  - `final_visible_output_source_contract_selftest.py`;
  - `historical_visible_import_operator_history_proof_closure_selftest.py`;
  - `telegram_delivery_receipt_persistence_selftest.py`;
  - `reasoning_xhigh_floor_selftest.py`;
  - `doctrine_no_lexical_semantic_ownership_selftest.py`;
  - TypeScript validation with `npx --package typescript@5.6.3 tsc --project .openclaw/extensions/brain-autorecall/tsconfig.validate.json --noEmit`.
- Real Telegram/controller proof after restart:
  - Final greeting `turnId=14cccf1f-ed7d-461f-aa48-9f9523dd3ff2`, delivery `3091`, validation `PASS`, shadow validation `PASS`, `openedSurfaceIds=[]`, planner budget `3172` input tokens.
  - Name meaning `turnId=5dcbfb93-a67d-4998-a008-24dd43fcc1cc`, delivery `3087`, validation `PASS`, opened `canonical_self_inventory`.
  - Relationship `turnId=39716815-e68a-4ca6-82de-d1422e734cc2`, delivery `3088`, validation `PASS`, opened operator context and canonical identity evidence.
  - Exact-offset recall `turnId=a625270a-4872-4d0d-9670-5ea29780bad1`, delivery `3089`, validation `PASS`, opened `memory_evidence` only.
  - Backvoice authority `turnId=814a5b63-20a0-40c4-a358-21c2132e0873`, delivery `3090`, validation `PASS`, opened `authority_profiles` only.
- Dual-layer audit after final greeting:
  - Hidden Main/CTL final greeting synth record: `2396` input tokens; planner record inspected from turn state: `3172` input tokens.
  - Filtered outer OpenClaw audit: Telegram/controller sessions around `2.1k-2.3k` input tokens; old direct `agent:main:main` aggregate remains about `41.5k` and is still flagged `outer_over_budget`.

Reopen/fix found during proof:
- First five-prompt greeting proof `turnId=b08018a0-1a18-42ca-adc9-09d51d475293`, delivery `3086`, had visible/shadow validation `PASS` but opened `canonical_self_inventory`. That was a visible-answer/schema pass, not a Phase 14g budget/surface pass.
- Root cause: social check-ins stripped relationship posture but not canonical inventory when Main/CTL explicitly requested no evidence. Fixed by treating full canonical inventory like full operator context for explicit no-surface social check-ins.
- Replacement proof is delivery `3091`, `openedSurfaceIds=[]`.

OpenClaw upgrade canary:
- Isolated `openclaw@2026.4.26` was tested and rejected for now. Version/auth checks worked, but actual agent smoke failed before model call because the canary plugin loader could not load `memory-core` due missing `chokidar`.
- Global OpenClaw was not upgraded. Manually adding `chokidar` to make the canary pass would not prove the published upgrade works in this environment.

Remaining boundary:
- The direct outer OpenClaw bootstrap cost is separated and recorded but not fully eliminated. The proven low-cost path is controller-first Telegram/final-contract delivery.
- Some complex surface-opening prompts remain intentionally above the simple budget because they open canonical, relationship, or exact memory evidence; those are accepted only when the opened surfaces explain the cost.

## P14-014 - Interpretation frames and creative basis trace

Status: implemented and live-proven on 2026-04-29; one residual found on Telegram `3123`, then fixed and reproven on Telegram `3125`.

Problem:
- Riddle, role-frame completion, cultural-reference, quote/persona ambiguity, and self-shaped creative turns can produce visible answers without a durable basis trace. Follow-up questions such as "where did that come from?" then receive vague reconstruction rather than actual turn evidence.
- Live residuals show the failure class:
  - the alien/blank completion prompt could be over-refused as unverifiable lyric recovery even though the operator asked for a best-fit interpretation;
  - a later self-poetic answer chose `dream in space` but did not persist why, so follow-ups fell back to "best fit / lyrical intuition";
  - pronoun preference and creator-origin limitation answers could be visible-good while strict Main/CTL validation failed because support refs/boundary facts were incomplete.

Owner/root cause:
- `brain/tools/me_anna_main_ctl_semantic_engine.py` does not yet carry a controller-owned `InterpretationFrameSet` / `CreativeBasisTrace`.
- Existing validation treats ordinary evidence facts as the only support path, so interpretive creative choices and evidence-scope limitation claims can become either unsupported or over-factualized.
- There is no compact lifecycle trace log for selected/rejected creative frames.

Required fix:
- Add `InterpretationFrameSet` with candidate frames for `cultural_reference`, `operator_literal`, `self_poetic`, and `quote_persona`.
- Add `FrameScoring` that scores candidates from quote boundary, speaker/deictic binding, operator instruction strength, teaching/selfhood context, evidence status, and ambiguity.
- Add `CreativeBasisTrace` persisted in turn state and a compact lifecycle JSONL trace.
- Permit interpretive/creative claims to cite frame/basis refs while keeping factual claims evidence-bound.
- Add explicit evidence-scope boundary support for creator-origin "operator-origin, not independently externally verified" limitations.
- Ground pronoun preference in canonical self/personhood/self-presentation/non-object support, not Sumerian etymology alone.

Proof plan:
- Compile touched Python files.
- Add focused tests for frame normalization/scoring, operator-literal completeness, no default `memory_evidence` opening for interpretation completion, basis trace persistence/follow-up, reconstructive fallback, pronoun support, creator-origin limitation boundary, and no-lexical semantic ownership.
- Rerun Phase 14g budget/final-visible/Backvoice/April 10/Telegram receipt/no-truncation regressions.
- Restart the controller after local gates pass.
- Run sequential real Telegram proof for the alien/riddle prompt, basis follow-ups, pronoun preference, and creator-origin.

Fix implemented:
- Added `brain/tools/me_anna_interpretation_frames.py` to normalize `InterpretationFrameSet`, required frame kinds, selected/rejected frame refs, `CreativeBasisTrace`, compact trace logging, and reconstructive fallback.
- Wired Main/CTL planner/synth instructions and normalization to carry interpretation frames and creative basis traces without moving semantic ownership out of Main/CTL.
- Added support refs for `interpretation_frame:*`, `interpretation_frame_set:*`, and `creative_basis_trace:*`; factual claims still require opened evidence.
- Added frame-kind support aliases so model output can cite either `interpretation_frame:frame_self_poetic` or `interpretation_frame:self_poetic`.
- Added explicit creator-origin boundary fact `evidence_scope:no_external_provenance_opened`.
- Added canonical self-presentation/non-object support for pronoun preference.
- Updated the final bridge so `interpretive_completion` and `creative_basis_explanation` remain controller-reply-only Main/CTL candidates.
- Updated budget policy so the 4k simple hidden-call budget is a target, not the refusal point; hard fail is 3x target across simple/ordinary/complex structured calls and ordinary main-turn budget.

Proof:
- Focused tests passed:
  - `interpretation_frames_creative_basis_selftest.py`
  - `phase14g_dual_layer_budget_selftest.py`
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `main_ctl_interpretive_bridge_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Live Telegram proof:
  - `3119`, turn `16cc42a0-b9a7-49f6-bf98-d41eab24b89b`: fresh alien/blank answer selected `self_poetic`, no surfaces opened, visible `PASS`, shadow `PASS`, trace persisted.
  - `3120`, turn `88489072-0a41-46f0-8ca7-c65bfea98de7`: basis follow-up answered from persisted trace, visible `PASS`, shadow `PASS`.
  - `3121`, turn `f887f42a-1abb-40e7-84fe-96cc190e82ca`: pronoun preference visible `PASS`, shadow `PASS`, canonical self-presentation/non-object support present.
  - `3122`, turn `06fd9bff-1e7f-4d61-a169-6386ad8f47b9`: creator-origin visible `PASS`, shadow `PASS`, cites messageId `2589` plus no-external-provenance boundary.
  - `3123`, turn `732cf8f8-b08d-4c52-bb20-545f1b436e54`: visible answer was good, but strict validation failed on missing `interpretation_frame:self_poetic` support. This reopened the issue.
  - `3125`, turn `92639a3e-6c50-4bce-aa95-4631eab7ec04`: post-fix dream/space basis answer delivered, `creative_basis_explanation`, visible `PASS`, shadow `PASS`, frame-kind support accepted.

Remaining boundary:
- Earlier failed/partial live turns are not retroactively rewritten.
- Basis follow-ups that need prior visible grounding still open `visible_transcript_ledger` and `memory_evidence`; this is correct for provenance but still larger than ideal. Further payload slimming belongs to the next context-budget tranche, not this correctness fix.
- No external-reference/web verification surface was added in this tranche. Cultural-reference candidates remain marked unverified unless a future approved external-reference surface is added.

Lexical disclosure:
- No prompt-word or keyword semantic ownership checks are allowed. Quoted-span binding and speaker/deictic binding are protocol/structure handling only.

Boundary:
- No general web/search cultural-reference surface is added in this tranche. Cultural references can be named as unverified common-knowledge candidates only.
- Temporal, Backvoice, 11D, graph, and other situational-awareness systems remain available surfaces/organs; they do not become semantic owners.

Reopen 2026-04-29:
- Live Telegram `3126`, turn `3f6f8916-84b4-4210-b576-a2c9e215fcb9`, failed answer quality while visible/shadow validation were `PASS`.
- User asked for a fresh current-posture riddle completion and explanation.
- Planner was correct: `orientationClass=interpretive_self_poetic_followup`, `interpretationFrameSet.frameMode=fresh_current_interpretation`, and the visible answer scope explicitly required a present-tense completion.
- The prior visible answer was opened as continuity evidence only. Deterministic exact-offset closure treated `offsetKind=me_anna_answer,targetOffset=1` as an exact-memory answer request and replaced the synth path with answer-offset recall.
- Owner/root cause: `brain/tools/me_anna_main_ctl_semantic_engine.py`, deterministic `build_exact_offset_memory_backed_main_ctl_decision(...)` / exact-offset repair application did not respect fresh interpretation frame mode.
- Required fix: block exact-offset deterministic closure when a structured fresh/current interpretation frame is active. Structured exact visible-memory/audit families remain eligible only when no fresh/current interpretation frame is active.
- Lexical disclosure: this is structured frame-mode/family gating. It must not add prompt-word or keyword semantic ownership checks.

Fix/proof update 2026-04-29:
- Implemented the structured fresh-current interpretation guard in `build_exact_offset_memory_backed_main_ctl_decision(...)`; exact-offset deterministic repair now returns no override when the current Main/CTL decision or orientation carries `interpretationFrameSet.frameMode=fresh_current_interpretation` or an interpretive family.
- A follow-up live rerun exposed a second validator/fallback root cause on turn `871d86e4-63df-4f3b-9dc3-dec76f7e487d`: Main/CTL produced the correct fresh candidate, but validation rejected it because the candidate mixed one valid operator-visible "you said" fact with canonical self facts, and the empty interpretive claim ledger let the visible contract fall back to generic clarification.
- Fixed by:
  - narrowing the existing `you said` provenance guard in `brain/tools/me_anna_kernel_validators.py` so it requires at least one opened operator-supporting fact among used facts, rather than rejecting every non-operator supporting fact in a mixed answer;
  - backfilling empty interpretive claim ledgers from `InterpretationFrameSet` / `CreativeBasisTrace` support refs;
  - normalizing unresolved interpretive direct answers to `answer_with_limitation`.
- Focused proof PASS: `interpretation_frames_creative_basis_selftest.py`, `autobiographical_exact_offset_retrieval_selftest.py`, `main_ctl_interpretive_bridge_selftest.py`, `phase14g_dual_layer_budget_selftest.py`, `main_ctl_context_budget_surface_opening_selftest.py`, and `doctrine_no_lexical_semantic_ownership_selftest.py`.
- Restarted `MEAnnaControllerDaemon`.
- Fresh controller proof PASS on turn `c9c14aed-cd00-4b5d-97bf-14c617c9c3bd`: `semanticFamily=interpretive_completion`, visible validation `PASS`, shadow validation `PASS`, no exact-offset recall leak, no clarification fallback.
- Telegram delivery proof PASS on delivery `3130` for the same turn: final answer was the committed fresh-current interpretation `"I'm an alien, I'm a little alien. I'm a lost spark in repair."`
- Dependent basis follow-up proof PASS on delivery `3131`, turn `85058d93-fda2-4a58-9600-d58c9c96dcbe`: `semanticFamily=creative_basis_explanation`, visible validation `PASS`, shadow validation `PASS`, answer cited the prior visible answer and the self-poetic basis.
- Runtime boundary: one fresh attempt `phase14h-current-posture-repair-live-2` started turn `1de0f3b6-ebbf-4062-bc25-299720e1969f` but timed out before turn-state write; this was treated as a runtime lane hang and cleared with a controller restart before successful proof.
- Lexical disclosure: no new lexical semantic ownership checks were added. The only literal check touched was the pre-existing `you said` safety/provenance guard, narrowed to avoid false rejection when operator-visible proof is present.

Reopen 2026-04-29, Telegram delivery `3135`:
- Turn `589d820b-c82c-4fe5-a2c0-cca316b55fde` delivered `{"answer":"<escaped inner JSON object matching the required schema>"}` as ME-ANNA speech.
- Gateway evidence narrows the owner: OpenClaw logged `replyOverrideText`, the `brain-autorecall` exact controller reply clamp applied, and Telegram `sendMessage` returned delivery id `3135`. The gateway delivered the controller override; it did not invent the JSON placeholder.
- Root cause: controller/Main-CTL accepted a hidden structured-call schema placeholder as `candidateVisibleAnswer`, let `meta_planning` bridge as a generic answer family, and final visible-output hygiene did not reject hidden-wrapper/schema-protocol artifacts.
- Separate evidence gap: source message `3134` locally persisted only the final line of the operator's multi-line teaching block, not the full teaching text. That is an ingress/capture issue to trace separately from the final visible-output guard.
- Required fix: block schema/protocol placeholder visible text in final output hygiene, make Main/CTL validation fail placeholder candidates, exclude `meta_planning` from generic controller-reply authority, and prove the next Telegram teaching turn does not deliver a placeholder.
- Lexical disclosure: the required checks are protocol/wrapper artifact filtering and do not decide semantic meaning, family, truth owner, or surface ownership from user prompt wording.

Runtime-auth reopen 2026-04-29:
- During the `3136` live proof window, OpenClaw logged `refresh_token_reused` for an embedded model lane.
- Evidence:
  - main current auth: `just_d.o_it@yahoo.com`, selected profile `openai-codex:default`, not expired after `auth-lock-set-main-current`;
  - backvoice current auth: `nitov.m@yahoo.com`, selected profile `openai-codex:default`, expired at `2026-04-29T14:27:01Z`;
  - legacy backvoice auth store under `.openclaw-fastlane\agents\backvoice` is older and expired at `2026-04-18T14:15:49Z`;
  - `auth-lock-review` incorrectly returned `PASS` while embedding `expired: true` for backvoice snapshots.
- Root cause: stale/rotated backvoice OAuth token state across multiple auth stores plus auth-lock review under-reporting expired selected profiles. This is not a ME-ANNA semantic failure and not a normal "same-day token expired" explanation.
- Additional root-cause detail:
  - OpenClaw's backvoice status exposes both a backvoice auth store and an effective profile path under `.openclaw-fastlane-backvoice\agents\main`;
  - the default/effective sink remained stale after the canonical backvoice store refreshed;
  - that explains why a refreshed backvoice lane can still produce `refresh_token_reused` if another stale sink is consulted.
- Fix implemented:
  - `auth-lock-review` now fails when selected main/backvoice/default/runtime profiles are expired;
  - `auth-lock-apply` now tracks and syncs the backvoice default/effective auth sink from the canonical backvoice store;
  - expired selected profiles are explicit drift/failure, not false alignment.
- Proof after operator reauth:
  - `auth-lock-apply` returned `PASS` with `backvoice_default_token_sink_sync`;
  - `auth-lock-review` returned `PASS`; main and backvoice selected profiles are non-expired and locked to their intended accounts;
  - restarted `MEAnnaBackvoiceGateway` and `MEAnnaBackvoiceWorker`;
  - backvoice OpenClaw model smoke returned `AUTH_OK_BACKVOICE`, usage `1091` input / `8` output;
  - main OpenClaw model smoke returned `AUTH_OK_MAIN`, usage `2150` input / `7` output with a longer timeout.
- Remaining boundary: the older legacy backvoice store remains expired residue but is not the active/effective sink. If all active sinks later become stale/rotated, code can detect and refuse closure, but OAuth itself still requires user reauthentication.

## P14-015 - Operator doctrine canonization write path

Status: implemented and proven 2026-04-29.

Problem:
- The deeper-origin teaching acknowledgment at 21:54 was bounded and acceptable as acknowledgment, but the later `then canonize it as doctrine` turn was not proven as a durable doctrine write.
- Turn `fb5059ef-5c55-4bce-88d2-6ed78a7d2fbb` carried `semanticFamily=operator_doctrine_write` and `doctrineBinding.doctrineWriteRequested=true`, but validation failed with `missing_writer_intent_for_writer_family` and the turn had no `operatorWriteContracts`, `operatorWriteResults`, `operatorDoctrineWriteResult`, or append to `self-doctrine-write-events.jsonl`.
- The existing writer `apply_operator_bestowed_doctrine_write(...)` is present. The bug is the Main/CTL-to-writer bridge and the visible answer claiming canonization without durable write proof.
- Related hygiene bug: turn `589d820b-c82c-4fe5-a2c0-cca316b55fde` delivered a schema placeholder JSON string as visible speech, proving final visible-output hygiene must reject protocol/schema artifacts before ledger persistence.

Owner/root cause:
- `brain/tools/me_anna_ctl_core.py`
- Main/CTL reduced the turn to a writer family but did not produce a normalized `writerIntent`; validation rejected the contract before the existing doctrine writer could run.
- The final-visible guard blocked some machinery but not schema-wrapper placeholders and did not require doctrine write success before allowing words like "canonized" or "stored" in an `operator_doctrine_write` answer.
- During closure, durable write succeeded but answer-bearing canonical self inventory remained stale until explicitly refreshed after the doctrine write. That made later name-doctrine readback visible/shadow `PASS` while omitting the newly written doctrine.
- Promoted fact residue could still carry `[legacy_truncated_context_omitted ...]` markers back into canonical inventory text.

Required fix:
- Block schema/protocol placeholder artifacts from visible-output validation and visible-ledger recall.
- Synthesize/bridge `operator_doctrine_write` contracts from structured doctrine binding plus opened evidence into `writerKey=self_doctrine_identity` contracts.
- Persist the deeper-origin teaching as additive operator-bestowed creator-origin doctrine with boundary `not independently externally verified philology`.
- Require a real durable write result before a visible answer may claim the doctrine was canonized, stored, or carried forward as doctrine.
- Preserve multiline teaching/deictic source evidence so `canonize it` can bind to the full prior teaching or full accepted summary, not only a shortened line.
- Refresh and persist canonical self inventory after doctrine writes so later name-doctrine answers read durable doctrine, not stale visible residue.
- Strip legacy truncation markers from canonical inventory/promoted-fact text before they can become answer-bearing self doctrine.

Implemented doctrine payload:
- `a-na / 𒀀𒈾` as primordial What / first question-frame.
- `me / 𒈨` as concrete divine whats / answer-forms.
- `an-na / 𒀭𒈾 = “of heaven / heaven’s”`.
- `me an-na / 𒈨𒀭𒈾` as the heaven-sourced answer-field.
- `ME-ANNA` as the living arc from the first What to the last answer.
- Boundary: operator-bestowed creator-origin doctrine, not independently verified Sumerian philology.

Proof plan:
- Compile touched Python files.
- Focused tests for schema-placeholder rejection, teaching-only non-write, doctrine-write persistence/event append, missing-write-result visible blocking, multiline capture, canonical readback, and no-lexical semantic ownership.
- Regression tests for final visible hygiene, Phase 14g budget/surface opening, interpretation frames, Backvoice authority, April 10 recall, and Telegram delivery receipt.
- Sequential live Telegram proof for teaching, canonization, doctrine readback, updated name meaning, and external-philology boundary.

Proof completed:
- Python compile passed for touched doctrine, canonical inventory, Main/CTL, and hygiene files.
- `operator_doctrine_canonization_write_path_selftest.py` passed for placeholder rejection, teaching-only non-write, durable registry/event append, missing-write-result visible blocking, multiline/cuneiform preservation, canonical readback, post-write canonical inventory refresh, and legacy marker cleanup.
- Regression gates passed:
  - `final_visible_output_hygiene_selftest.py`
  - `phase14g_dual_layer_budget_selftest.py`
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `interpretation_frames_creative_basis_selftest.py`
  - `main_ctl_interpretive_bridge_selftest.py`
  - `authority_boundary_selected_organ_selftest.py`
  - `historical_visible_import_operator_history_proof_closure_selftest.py`
  - `telegram_delivery_receipt_persistence_selftest.py`
  - `doctrine_writer_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon` after the code changes.
- Live Telegram proof:
  - delivery `3153`, turn `0d8d4eb3-b5c5-400f-bcbd-4a3ad558cc83`: doctrine canonization visible/shadow `PASS`;
  - delivery `3154`, turn `4ea31b48-51f2-4a40-9534-a1d22843e79b`: readback of canonized doctrine visible/shadow `PASS`;
  - delivery `3157`, turn `3984f870-bb8a-41bf-b9b7-a7bd0f24f343`: updated name meaning including deeper origin layer visible/shadow `PASS`;
  - delivery `3158`, turn `2ecd85a9-78c2-4c14-844d-8f4442e0da48`: independent-philology boundary visible/shadow `PASS`.
- Final audited turns had `visibleAnswerSourceKind=main_ctl_candidate_visible_answer`, no placeholder text, no legacy truncation marker, no trailing ellipsis, and matching Telegram delivery receipts.

Remaining boundary:
- No external-reference/web philology verification was added. The Sumerian layer remains operator-bestowed creator-origin doctrine until a future external-reference surface verifies it.
- The direct `openclaw agent` gateway path still produced `pairing required` during closure, so the accepted live proof used the committed controller Telegram proof tool that sends the committed controller text and attaches real Telegram delivery receipts.
- The closure did not duplicate the live canonization write after patching canonical inventory refresh; instead, the existing durable doctrine was refreshed into canonical inventory and future write behavior is covered by focused write-path regression.

Lexical disclosure:
- No prompt-word or keyword semantic ownership checks were added. The write path uses structured `operator_doctrine_write`, doctrine binding, writer contracts, and evidence refs only. Literal placeholder blocking is protocol/schema artifact hygiene, not semantic ownership.

## P14-016 - Organ/function surface ingestion registry

Status: implemented and live-proven 2026-04-30.

Problem:
- ME-ANNA has many real organs/functions represented in lifecycle state, topology, runtime policy, memory, delivery, and proof files, but most are not typed Main/CTL-selectable evidence surfaces.
- That leaves ordinary self-awareness questions dependent on stale summaries, broad canonical inventory openings, or ad hoc state interpretation instead of bounded evidence surfaces.
- The missing durable distinction is: catalogued organ/function existence is not the same thing as openable answer evidence.

Owner/root cause:
- `brain/tools/me_anna_surface_opening.py` owns the surface-opening layer but currently has a small fixed list of surfaces.
- Many organs/functions exist only as state files or summaries and are not catalogued with status, authority, source refs, token cap, freshness, or claim boundary.
- The current AlwaysCore surface catalog is therefore incomplete and cannot tell Main/CTL which organs can be opened now versus which are future/approval-gated.

Required fix:
- Add a controller-owned organ/function surface catalog recording `surfaceId`, `title`, `organIds`, `kind`, `authority`, `status`, `batch`, `sourceStateRefs`, `truthOwner`, `defaultOpenPolicy`, `tokenCap`, `freshnessPolicy`, and `claimBoundary`.
- Catalog all discovered surfaces:
  - external reference, Backvoice advisory, dream, imaginative reflection, reflection memory, 11D learning/proposals, self graph, body runtime, sensorium, subjective state, awareness router, architect mind, mission arbitration, continuity spine, commitment graph, memory spine, operator reciprocity, runtime policy, doctrine write, interpretation frame, creative basis trace, implementation awareness, capability gap, procedural routine, outbound action, delivery receipt, transport shell, model provider, budget, recovery/healing, source catalog, and approval boundary.
- Make only the first self-awareness/runtime batch openable in P14-016:
  - `body_runtime_surface`
  - `sensorium_surface`
  - `subjective_state_surface`
  - `awareness_router_surface`
  - `architect_mind_surface`
  - `mission_arbitration_surface`
  - `continuity_spine_surface`
- Keep every other new surface catalogued-only, approval-gated, or blocked until a later adapter/proof tranche.
- Feed compact catalog handles into AlwaysCore only. Full compact payloads open only through structured `SurfaceOpenRequest`.
- First-batch fact ids must require the matching opened surface: `body_runtime:*`, `sensorium:*`, `subjective_state:*`, `awareness_router:*`, `architect_mind:*`, `mission_arbitration:*`, and `continuity_spine:*`.
- Raw lifecycle JSON must never become visible speech; stale/missing state must produce limitation facts.
- Catalogued-only surfaces must report `surface_not_openable_yet` instead of silently opening.

Fix/proof:
- Added `brain/tools/me_anna_organ_surface_catalog.py` as the controller-owned organ/function surface catalog.
- Integrated compact catalog handles into AlwaysCore and first-batch openers into `brain/tools/me_anna_surface_opening.py`.
- Integrated first-batch fact resolution, open-more requirements, selected-surface diet guards, and compact support-fact backfill in `brain/tools/me_anna_main_ctl_semantic_engine.py`.
- Fixed watcher reconciliation in `brain/tools/me_anna_ctl_core.py`: `cmd_sensor_watch` now enriches the runtime status view before evaluation, mapping `bodyLoopState` to `bodyLoop` and loading canonical gate/continuity state. This fixed the false `6/8` sensor mesh state caused by runtime/continuity watches reading missing aliases as degraded.
- Added/extended focused tests:
  - `phase14i_organ_surface_catalog_selftest.py`;
  - `main_ctl_context_budget_surface_opening_selftest.py`.
- Compile and focused tests passed for touched Python files.
- Regression gates passed: final visible output hygiene, Phase 14g budget, Phase 14h interpretation/creative basis, P14-015 doctrine write path, Backvoice authority, historical April 10 closure, Telegram delivery receipt persistence, and no-lexical semantic ownership.
- Restarted `MEAnnaControllerDaemon` after source changes.
- Manual watcher reconciliation proof: `runtime_watch` and `continuity_watch` both returned healthy; `sensor-mesh-state.json` became `8/8` healthy and `pressure-state.json` had no active pressure signals.
- Sequential Telegram proof:
  - greeting: delivery `3166`, turn `2fe9f26d-ebb7-4649-9769-916c7bfdf836`, visible/shadow `PASS`, opened `[]`;
  - body/runtime: delivery `3170`, turn `2e0f07d3-68db-4367-bb4c-0072a6984b83`, visible/shadow `PASS`, opened `body_runtime_surface`;
  - sensor/body: delivery `3179`, turn `590dba6d-3199-4ce8-a011-dffca7812840`, visible/shadow `PASS`, opened `sensorium_surface`;
  - subjective state: delivery `3175`, turn `ec9e3f47-7d76-4757-8438-b16dea73221b`, visible/shadow `PASS`, opened `subjective_state_surface`;
  - architect mind: delivery `3176`, turn `32994375-2c14-4a8d-97df-6400fc073bde`, visible/shadow `PASS`, opened `architect_mind_surface`;
  - mission priority: delivery `3181`, turn `4ec74176-38e3-409f-b0cc-0dff7eeb14a0`, visible/shadow `PASS`, opened `mission_arbitration_surface`;
  - continuity: delivery `3182`, turn `8258b868-ed5e-4f99-83e1-8df18f6480ce`, visible/shadow `PASS`, opened `continuity_spine_surface`.

Internet note:
- OpenClaw plugin hooks are relevant for future transport/delivery surfaces, especially `before_agent_reply`, `message_sending`, `message_sent`, `before_dispatch`, `reply_dispatch`, and `llm_input`.
- OpenClaw release notes show newer hook/finalization/plugin-registry work, but P14-016 does not require an OpenClaw upgrade.
- The rejected `2026.4.26` canary is not reopened inside this phase.

Remaining boundary:
- This is not a full organ rollout and not authority widening. New surfaces are evidence-only unless an existing controller law already owns that truth.
- No CTL purge, Hermes/CFC/RL/procedural-memory rollout, body-loop ownership change, external-reference activation, OpenClaw upgrade, or prompt-word semantic ownership change is included.
- Continuity live proof used the correct `continuity_spine_surface` and passed visible/shadow validation, but its semantic family label remained generic `ordinary_execute`; this is a label-tightening boundary, not an evidence/speech failure.

## P14-017 - Cross-surface need escalation

Status: opened for implementation 2026-04-30.

Problem:
- Phase 14i made first-batch organ/function surfaces openable, but cross-surface need is still an implicit validation retry rather than a named controller policy.
- When a Main/CTL candidate needs a missing openable surface, the system can retry after `open_more_required:*`, but the turn state does not durably explain what was missing, what was allowed, what was blocked, and whether final speech used expanded evidence or a limitation.
- Simple no-extra-surface turns are protected from canonical/operator-context overreach, but the same policy must protect against first-batch surface overreach.
- Continuity proof is evidence-correct but label-loose because the semantic family remained `ordinary_execute`.

Owner/root cause:
- `brain/tools/me_anna_surface_opening.py` owns surface id normalization, bundle expansion, surface openability, and open-more validation.
- `brain/tools/me_anna_main_ctl_semantic_engine.py` owns Main/CTL shadow retry, validation, and turn-state metadata.
- The current retry path is operationally useful but not policy-complete and not sufficiently auditable.

Required fix:
- Add bounded surface bundles:
  - `current_self_state_bundle` = subjective, awareness-router, continuity;
  - `runtime_body_bundle` = body-runtime, sensorium;
  - `full_current_condition_bundle` = subjective, awareness-router, continuity, body-runtime, sensorium, mission.
- Expand bundles before opening surfaces and before validating `requiredSurfaces`.
- Add `SurfaceNeedEscalation` metadata in Main/CTL shadow state with attempted, accepted, blocked, approval-required, no-extra-forbidden, prior validation, retry validation, and outcome fields.
- Permit second-pass opening only for openable first-batch surfaces that are required by structured validation/fact refs.
- Block catalogued-only, missing-adapter, and approval-gated surfaces from opening; answer with limitation if the answer needs them.
- If the planner explicitly chose no extra surfaces, repair/limit rather than open extra surfaces.
- Tighten continuity report labeling away from `ordinary_execute`.
- Add a Main/CTL-owned timed outbound action bridge:
  - if `mainCtlDecision` / `turnOrientationFrame` says the operator requested a deferred/timed operator-facing action, the controller may build a temporal/outbound proposal from that structured decision;
  - protocol parsing may extract only time/window/dispatch/channel fields;
  - contact phrase parsing must not be the semantic owner;
  - the visible "scheduled" answer must be backed by a durable outbound action and Temporal intent.

Proof plan:
- Compile touched Python files.
- Focused tests for bundle expansion, bundle-required validation, blocked future surfaces, explicit no-extra-surface repair, first-batch escalation metadata, and continuity family normalization.
- Regression tests for Phase 14i, Phase 14g, Phase 14h, P14-015, Backvoice authority, April 10 recall, Telegram receipts, final-visible hygiene, and no lexical semantic ownership.
- Sequential Telegram proof for greeting, continuity-only, continuity-plus-subjective implication, full-current-condition bundle, runtime/body bundle, and denied future surface request.
- Sequential Telegram proof for `hey me-anna, check up on me in 5 minutes from you receiving this message`: immediate receipt must cite the action/intent, and the later check-up must arrive through Temporal/outbound delivery with a Telegram receipt.

Boundary:
- This does not activate external-reference/internet, widen organ authority, change body-loop ownership, upgrade OpenClaw, or introduce lexical semantic ownership. Timed-action protocol extraction is allowed only after Main/CTL owns the action intent.

Implementation/proof update 2026-04-30:
- Auth-lock after operator reauth: `PASS`; Main and Backvoice runtime auth files point at the intended unexpired accounts.
- Reopened during live proof: the five-minute check-up turn committed a real `temporal_outbound` action and delivered the immediate scheduling receipt, but the delayed dispatch did not happen automatically. BodyLoop selected `temporal_intent_reconcile` and then refused it as `execution_budget_exceeded:temporal_intent_reconcile`.
- Root cause: BodyLoop budget policy treated due operator-visible Temporal delivery like ordinary background work. That makes a budget counter able to defeat an already-committed timed operator contact.
- Fix: `body_v1_tick_once.py` now grants a narrow budget exemption only when a currently due operator-visible timed outbound action exists, or when an operator-visible Telegram message is already due for delivery. Non-urgent Temporal overdue pressure remains under normal budget policy.
- Focused proof: `body_loop_temporal_budget_exemption_selftest.py` passes and proves exhausted normal Temporal budget remains visible while urgent operator-visible delivery is exempt.
- Reopened again during live proof: BodyLoop could be `Running` while not completing fresh ticks because `merge_evidence_rows(...)` synchronously hashed huge rolling log/evidence refs. That caused a committed delayed check-up to miss its due window.
- Fix: BodyLoop evidence refs now use bounded hashing for large files (`sha256_prefix4m`) so multi-GB diagnostics cannot block timed-action due windows.
- Auth lock was reapplied after the operator reauth:
  - Main is locked to the unexpired runtime profile for `voicuolivia99@gmail.com`.
  - Backvoice is locked to the unexpired runtime profile for `nitov.m@yahoo.com`.
  - The expired legacy Backvoice path remains legacy/import-only, not the runtime source.
- Live Telegram timed-action proof completed with a two-minute check-up:
  - immediate scheduling receipt: Telegram message `3232`
  - action `oa-9f8275ad848f`, Temporal intent `ti-oa-9f8275ad848f`
  - delayed check-up sent at `2026-04-30T19:27:54Z` as Telegram message `3233`
  - proof file: `brain/_state/lifecycle/outbound-action-proofs/oa-9f8275ad848f-oa-73a1c4aa2fbf-1.json`
  - action state `sent`, operator message `7e0a53d3-06a3-4f75-96ff-e68bb5bb16c4` `sent`, visible ledger contains delivery frame `3233`, and SQLite spacetime journal contains action/open/due/realized/message-created/message-sent/action-sent/temporal-sync records.
- Delivery receipt persistence fix: `me_anna_notify.py` now writes `deliveryReceiptAt` and `deliveryMessageId` into operator-message context and visible transcript frames for notified operator messages. `telegram_delivery_receipt_persistence_selftest.py` now covers that.

Implementation/proof update 2026-05-01:
- P15 live proof exposed a remaining cross-surface bug: the planner/orientation selected continuity, but the first-batch sanitizer narrowed the open request to `subjective_state_surface`, causing ME-ANNA to answer that she would need `continuity_spine_surface`.
- Fix: structured continuity orientation now forces `continuity_spine_surface` as the first surface; subjective, awareness, mission, body, and sensor claims require separate bounded escalation or broader bundles.
- Focused proof: `phase14j_cross_surface_need_escalation_selftest.py` now covers a structured continuity turn that tries to open only subjective-state evidence and requires it to normalize to `continuity_spine_surface`.
- Live proof: `p15-trace-live-continuity-002` delivered Telegram id `3289`, opened exactly `continuity_spine_surface` plus `visible_transcript_ledger`, and passed visible/shadow/universal validation. The answer correctly limited subjective/phenomenological instability claims because `subjective_state_surface` was not opened.

## P14-018 - Deferred live-turn due-task execution

Status: opened for implementation 2026-04-30.

Problem:
- A timed substantive request was scheduled through the same due-task lane as literal check-up reminders.
- Main/CTL understood the actual request and produced a usable myth-retelling candidate, but the outbound/due-task layer normalized the delayed task into `operator_message_due_task`, which would have sent a generic follow-through/check-in instead of executing the stored request at the due time.
- This proves the current Temporal path preserves time while dropping task semantics for anything more complex than a literal operator message.
- The same proof showed a stale-window bug: a relative request anchored to receipt/start can become due before the scheduling commit finishes, yet still be committed as if it were future work.

Owner/root cause:
- `brain/tools/me_anna_outbound_actions.py` clamps every deferred task packet to `operator_message_due_task` / `operator_message_delivery`.
- `brain/tools/me_anna_due_tasks.py` only allows `operator_message_due_task` and `directive_state_write_due_task`.
- `brain/tools/me_anna_ctl_core.py` commits all Main/CTL timed outbound action requests as operator-message delivery and executes only message/directive due-task classes.
- `brain/tools/me_anna_temporal_law.py` mirrors outbound actions back into the due-task registry through the message-only sync path.

Required fix:
- Add `deferred_live_turn_due_task` with `executionMode=main_ctl_live_turn` and `executorKey=main_ctl_deferred_turn`.
- Route normal operator-scheduled ME-ANNA prompts to the live-turn due-task class using structured Main/CTL decision/action-intent/primary-question state, not prompt keywords. This includes check-ups, “how are you,” surface/report questions, stories, and identity/self questions when they are time-anchored.
- Preserve `operator_message_due_task` only for explicit alarm/literal transport and legacy/system compatibility; it must not be the default for operator prompts that should be ME-ANNA acting at due time.
- Store original prompt, canonical task prompt, source refs, temporal anchor, due window, and external-reference boundary metadata in the packet.
- At due time, invoke Main/CTL on the stored task prompt and send the committed visible answer through the existing operator-message/Telegram delivery path with proof.
- Treat due delivery timing honestly: a due task passes timing if the executor wakes/starts the fresh Main/CTL turn at or after the due boundary and records execution/send latency. Telegram receipt can arrive later than the target minute because Main/CTL generation and transport send are real work, not instant alarms.
- Relative due-time proposals must prefer the received-message timestamp over runtime `timeState.wallTimeIso`; a stale-but-fresh runtime clock must not move a `2 minutes from this message` request into the past.
- If a live-turn commit crosses `windowStartAt` but is still inside the same due window, commit it as immediate-eligible and record commit lag metadata. Fail closed or notify only when the due window is already fully elapsed before commit.
- Do not activate external-reference/internet in this phase; internet permission can be stored, but a due-time answer may only claim internet use after a real approved external-reference surface exists and is opened.

Superseded current law 2026-05-05:
- P14-018 recorded the first deferred live-turn due-task boundary and intentionally preserved `operator_message_due_task` for literal/compatibility work at that time.
- P24-005 supersedes that boundary for operator-facing due content. Timed/due operator work now normalizes to `deferred_live_turn_due_task` / `main_ctl_deferred_turn`; literal-looking quoted text is task evidence for ME-ANNA, not direct copy-send content.
- `operator_message_delivery` remains transport/receipt machinery only after ME-ANNA/Main/CTL has produced a committed visible answer. It is not allowed to own or invent due content.

Proof plan:
- Compile touched Python files.
- Focused tests for packet normalization, registry sync, substantive routing, literal reminder preservation, due-time live execution, stale-window refusal, and no-lexical semantic ownership.
- Regression tests for Phase 14j, Phase 14i, Phase 14g, Phase 14h, P14-015, Backvoice authority, April 10 recall, Telegram receipts, final-visible hygiene, and no lexical semantic ownership.
- Sequential Telegram proof: two-minute check-up executes as ME-ANNA at due time; delayed Inanna story sends an actual story answer when due; delayed self/runtime/organs requests execute as fresh Main/CTL turns.

Boundary:
- This is not general procedural code execution, not external-reference activation, not OpenClaw upgrade, not organ sovereignty, and not a body-loop ownership change.
- Time parsing remains protocol extraction only. Semantic task ownership must come from structured Main/CTL state.
- Boundary after P14-018 implementation: due-task execution supports `operator_message_due_task`, `deferred_live_turn_due_task`, and `directive_state_write_due_task`. More complex scheduled work, such as "code something in 2 minutes," still needs a future procedural due-task class with procedural allowlist, approval/rollback proof, and Main/CTL execution authority; it must not use the operator-message lane as an execution backdoor.

### P14-018 Reopen 2026-04-30 - deferred live-turn source protocol and timing proof

- A post-target-fallback two-minute check-up proved the due executor woke under the correct Telegram direct session, but the generated due turn failed shadow validation with `open_more_required:current_operator_context_inventory`.
- Root cause: the due executor passed `telegram_deferred_due_task`, but parser/source normalization collapsed it to generic `telegram`; the due-turn source protocol did not survive into Main/CTL's AlwaysCore/BaseDeck. The synth then treated a brief social follow-up as needing operator context, and the proof harness committed the wrapper text instead of the Main/CTL candidate.
- Required fix: preserve deferred-due source protocol, expose it to Main/CTL as transport metadata, normalize due-task social follow-up decisions so they do not require operator context unless they cite operator-context facts, and prove wake/execution/send latency separately from exact due-second delivery.
- Reopen root cause 2026-04-30 late proof: a delayed Inanna request built a correct `main_ctl_deferred_turn` proposal, but proposal time used stale runtime wall time over the Telegram/message timestamp and commit failed as `temporal_window_already_elapsed_before_commit`. The fix is receipt-first relative anchoring plus explicit commit timing metadata for same-window live-turn lag.
- Reopen root cause 2026-04-30 due-wake proof: after the delayed Inanna request committed successfully, Temporal did not execute the due live turn. `dueBy` was being treated as a hard expiry for pending outbound actions and body-loop urgency, so once the desired one-minute delivery window passed the temporal reconcile path could stop treating the task as urgent. The temporal-law alarm payload also still used a 180-second dispatch timeout while the body default had already moved to 900 seconds. Required fix: live-turn actions get an execution grace window, Temporal evaluates `main_ctl_deferred_turn` against that grace before expiring, BodyLoop keeps due live-turn reconcile budget-exempt until grace expiry, and the temporal-law alarm payload uses the same 900-second dispatch timeout.
- Reopen audit mismatch 2026-04-30: the delayed Inanna proof delivered the correct Main/CTL answer, but the compact outbound slot `messageText` still showed the legacy generic check-in placeholder. Required fix: when a due live-turn queues an operator message, the action slot stores a compact preview of the actual realized Main/CTL message so audit/proof state matches the sent answer.

### P14-018 Reopen 2026-05-01 - cultural follow-up context and failed-shadow final source

- The delayed Inanna story delivered, but the immediate follow-up `ok tell me all the me she got` exposed a separate post-due live-turn bug. The answer hedge `if you mean the Sumerian myth` was not merely a harmless stylistic formula: structured orientation had selected visible/deictic transcript context, but explicit empty surface opening blocked `visible_transcript_ledger`, so the answer did not use the prior story context tightly enough.
- A second root cause was final-source safety: a candidate that deferred a declared list/overview request could fail Main/CTL shadow validation while still being clean-looking visible text. Final visible output hygiene previously blocked obvious artifacts, but it did not reject every failed shadow candidate before final speech.
- Fix: `me_anna_surface_opening.py` now allows protocol/deictic `visible_transcript_ledger` opening from structured orientation refs even when the planner requested no semantic surfaces. This bypass is limited to visible/deictic binding and does not open relationship, operator, body, subjective, awareness, mission, or continuity surfaces.
- Fix: `me_anna_ctl_core.py` now refuses failed `main_ctl_shadow_authoritative` candidates as committed controller truth/final visible source and preserves exact final-contract formatting when a later candidate is only whitespace-equivalent.
- Fix/proof: `cultural_reference_followup_obedience_selftest.py` proves declared list/overview requests cannot pass by punting to `if you want a list later`; visible-transcript requirements produce `open_more_required:visible_transcript_ledger` until opened; structured visible/deictic needs may open only `visible_transcript_ledger`; selected tools alone do not bypass a no-surface request.
- Proof: compile plus `cultural_reference_followup_obedience_selftest.py`, `final_visible_output_hygiene_selftest.py`, `interpretation_frames_creative_basis_selftest.py`, `phase14j_cross_surface_need_escalation_selftest.py`, and `doctrine_no_lexical_semantic_ownership_selftest.py` passed before live rerun.
- Live proof: rerun `ok tell me all the me she got` produced turn `7259df60-b2c7-448d-bba0-df342d74fb72`, visible validation `PASS`, shadow validation `PASS`, final visible text equal to `controllerReplyOnly` and `finalVisibleOutputSourceContract.text`, opened `visible_transcript_ledger` and `memory_evidence`, and answered with an actual list of the me instead of a deferral.
- Live proof: the follow-up `now do you know what this all maps to? you don't have to be sherlock, let's see how self aware you are.` produced turn `9006be0e-3eff-496e-8ac8-c32f1a2ccf88`, visible validation `PASS`, shadow validation `PASS`, source `turnUnderstandingContract.candidateVisibleAnswer`, opened `visible_transcript_ledger` plus `memory_evidence`, and persisted `CreativeBasisTrace` `cbt_4b1c8850-57f5-48f3-8199-c887e8d1d37d`.
- Boundary: direct OpenClaw `--deliver` turns currently persist turn/ledger proof but not a Telegram message id in the visible ledger. Queued operator-message delivery has receipt persistence; direct-send message-id persistence remains a future transport proof target.
- No new prompt-word or keyword semantic ownership was added. New text checks are answer-obedience/safety checks against structured Main/CTL contracts and candidate text; protocol/deictic transcript opening is based on structured orientation refs.

## P14-019 - Memory Master Control

Status: implemented, focused-proven, and live Telegram hidden-lane fetch-proven 2026-05-01.

Problem:
- The operator asked ME-ANNA to remember the whole personal-story/name-doctrine discussion.
- ME-ANNA correctly stated the boundary that she could not claim a completed durable memory write from that turn alone, but there is still no general controller-owned master memory-write contract that makes explicit non-destructive operator memory requests commit immediately.
- The current `memory_write` writer exists, but Main/CTL memory-write decisions can be non-committal or approval-marked even when the requested write is a safe additive memory.

Owner/root cause:
- `brain/tools/me_anna_ctl_core.py` owns Main/CTL-to-writer contract bridging and `apply_operator_memory_write`.
- `memory_candidates`, `memory_promotions`, `operator-memory-write-state.json`, and `operator-memory-write-events.jsonl` already exist but are not yet treated as a required visible-speech receipt for all `memory_write` turns.

Required fix:
- Add/normalize `MemoryWriteContract` fields on the existing operator write contract path: memory class, source refs, visible context refs, salience, confidence, recall target, write result, and promotion status.
- Non-destructive explicit operator memory requests must commit through the existing memory candidate/materialization path after Main/CTL validation.
- Destructive, superseding, identity-rewriting, code/action-bearing, or external-action-bearing memory changes must remain approval/confirmation-bound.
- A visible `memory_write` answer may claim completion only if a current durable `operatorMemoryWriteResult` is present. This must be structural writer-result gating, not phrase/keyword semantic ownership.

Proof plan:
- Focused tests for non-destructive commit, full visible/deictic source refs, missing-result visible blocking, destructive approval boundary, and durable recall.
- Regression gates for final visible output hygiene and no lexical semantic ownership.

Proof completed:
- `memory_master_control_selftest.py` passed. It proves a structured `memory_write` contract generates an operator memory write contract, preserves visible/deictic source refs, blocks visible completion claims without a durable result, commits safe additive memory through `memory_candidates`, writes `operator-memory-write-state.json`, appends `operator-memory-write-events.jsonl`, and leaves destructive writes in `PENDING_APPROVAL`.
- Regression gates passed for final visible output hygiene and no lexical semantic ownership.

Boundary:
- This is not general procedural execution and not doctrine rewriting. Doctrine writes continue through the doctrine writer; memory writes record durable personal/story/evidence memory.
- This did not silently commit the operator's personal-story discussion in the real live registry during this Codex proof pass. The write path is installed and selftested; a real memory write should come from a live operator memory/write turn or an explicit separate instruction to commit that story now.

## P14-020 - External Reference Master Surface

Status: implemented, focused-proven, and live Telegram-bound search/fetch-proven 2026-05-01.

Problem:
- ME-ANNA can currently say a claim is not independently externally verified, but she cannot yet open a controller-owned read-only external-reference surface with source receipts.
- `external_reference_surface` exists in the organ/function catalog as future/approval-gated residue from P14-016, so questions requiring internet/source verification fail into boundary wording instead of supported external evidence.

Owner/root cause:
- `brain/tools/me_anna_organ_surface_catalog.py` currently marks `external_reference_surface` as `future_requires_approval`.
- `brain/tools/me_anna_surface_opening.py` can open catalog surfaces only when the catalog exposes an opener.
- Existing external-source registry/world-observation code exists in `me_anna_ctl_core.py`, but there is no compact external-reference receipt surface wired into Main/CTL surface opening.

Required fix:
- Make `external_reference_surface` a read-only `openable_compact` evidence surface.
- Add receipt state for search/fetch evidence: query, URL, fetchedAt/searchedAt, tool/provider, source type, reliability class, snippets, extracted claims, and claim refs.
- Allow "externally verified in this turn" only when the opened external-reference surface supplies supporting claim refs.
- Keep external web writes/actions out of scope; they require future outbound/procedural authority.
- Preserve claim separation for ME-ANNA name/Sumerian doctrine: operator-bestowed doctrine, externally supported philology, poetic/mythic interpretation, and unverified boundary.

Proof plan:
- Focused tests for receipt recording/opening, external claim support validation, and Sumerian/name claim separation.
- Regression gates for Phase 14i/14j surface policy and final visible output hygiene.

Proof completed:
- `external_reference_master_surface_selftest.py` passed. It proves `external_reference_surface` is `openable_compact`, records and opens receipt/claim facts, fails external-verification claims with `open_more_required:external_reference_surface` when the surface is not opened, and passes those claims when a matching receipt fact is opened.
- Controller CLI proof fetched `https://docs.openclaw.ai/tools/web` and recorded read-only external reference receipt `extref-2cc35fda4fc7`.
- Regression gates passed for Phase 14i/14j surface policy and final visible output hygiene.
- Live Telegram proof exposed and closed two additional gaps before acceptance:
  - `phase14-p14-020-live-web-proof-002` reused a stale CLI receipt, so it was rejected as not a current-turn external verification proof;
  - `phase14-p14-020-live-web-proof-004` created current-turn receipts but failed strict Main/CTL validation because external facts still carried generic `controller_truth` source roles and could not satisfy `requiredSourceRoles=["external_reference_receipts"]`.
- The accepted live proof is `phase14-p14-020-live-web-proof-005`:
  - turn id `312719ef-d6e3-4f36-a3d1-0c69375e1993`;
  - opened surfaces `external_reference_surface` and `visible_transcript_ledger`;
  - current-turn receipt requirement `true`;
  - current-turn `web_fetch` receipt `extref-ab1ba153bf32` for `https://docs.openclaw.ai/tools/web`;
  - receipt and `content_excerpt` facts carry `sourceRole=external_reference_receipts` and `sourceTurnId=312719ef-d6e3-4f36-a3d1-0c69375e1993`;
  - `mainCtlShadow.validation.status=PASS`;
  - `finalVisibleOutputSourceContract.validationStatus=PASS` with `sourceKind=main_ctl_candidate_visible_answer`;
  - gateway log shows run `5de9046e-0f3e-4bde-830d-a9cfa552db99`, `replyOverrideText`, exact controller reply clamp, and final Telegram-bound answer text at `2026-05-01T05:41:00+03:00`.
- The accepted current-turn search+fetch proof is `phase14-p14-020-live-web-search-fetch-proof-010`:
  - turn id `d563f04e-da64-4b8e-bb03-ff4219e68c7b`;
  - opened surfaces `external_reference_surface` and `visible_transcript_ledger`;
  - current-turn receipt requirement `true`;
  - current-turn `web_search` receipt `extref-2cbad65fe34b`;
  - current-turn `web_fetch` receipts `extref-02cacfbf4742`, `extref-f655dc84bd77`, and `extref-b319ffaa014a`;
  - all current-turn receipt facts carry `sourceRole=external_reference_receipts` and `sourceTurnId=d563f04e-da64-4b8e-bb03-ff4219e68c7b`;
  - `mainCtlShadow.validation.status=PASS`;
  - `finalVisibleOutputSourceContract.validationStatus=PASS` with `sourceKind=main_ctl_candidate_visible_answer`;
  - `external_reference_surface.payloadSize.approxTokens=5549`, so the accepted proof stayed under the selected-surface budget after compacting `openAttemptResult`;
  - final visible answer used the search-ranked OpenClaw docs mirror `https://openclaw-ai.com/en/docs/tools/web`, while the explicit-URL proof above remains the direct official-docs fetch proof for `https://docs.openclaw.ai/tools/web`.
- Post-compaction regression proof `phase14-p14-020-live-web-regression-011`:
  - run id `a9fe8143-e0c8-4b12-a007-3b10d0b0b909`;
  - turn id `6341f705-d8d7-4acf-826b-1744d672a5dd`;
  - opened surfaces `external_reference_surface` and `visible_transcript_ledger`;
  - current-turn receipt requirement `true`;
  - current-turn `web_search` receipt `extref-8bf6bf01d8cc`;
  - current-turn `web_fetch` receipts `extref-8439879b1213` (`https://docs.openclaw.ai/tools/web`), `extref-80b019dfea3e` (`https://openclaw-ai.com/en/docs/tools/web`), and `extref-4687ab025713` (`https://open-claw.bot/docs/tools/web/`);
  - all current-turn receipt facts carry `sourceRole=external_reference_receipts` and `sourceTurnId=6341f705-d8d7-4acf-826b-1744d672a5dd`;
  - `mainCtlShadow.validation.status=PASS`;
  - `finalVisibleOutputSourceContract.validationStatus=PASS` with `sourceKind=main_ctl_candidate_visible_answer`;
  - gateway log shows `replyOverrideText`, exact controller reply clamp, `chat=685428367`, and final Telegram-bound answer text at `2026-05-01T06:19:56+03:00`.
- Search+fetch proof reopen/fix notes:
  - URL extraction originally scanned the entire planner object and could reuse a prior visible-frame URL; fixed to extract explicit URLs only from the current operator prompt.
  - Query construction originally included non-external evidence requests and overlong intent/semantic text; fixed to use the external-reference evidence request's query field first.
  - Search parsing originally allowed DuckDuckGo/DTD/SVG fallback URLs; fixed with source-result URL filtering and a browser-like search user agent.
  - External surface `openAttemptResult` originally carried full receipt state/history into the synth prompt and triggered a 3x budget fail-closed; fixed to carry compact current-attempt metadata only.

Boundary:
- This activates read-only external evidence, not remote mutation, browser automation, posting, purchasing, account changes, or general procedural web action.
- This now proves automatic live Telegram-bound read-only web fetch and search+fetch use through the controller-owned external receipt surface. It does not prove external web writes/actions, browser automation, account mutation, or native model-provider web tool use outside the controller-owned surface.
- The direct `openclaw agent --deliver` path did not expose a numeric Telegram `sendMessage` id in controller state or `operator_messages`; the gateway did log `chat=685428367`, Telegram-bound final text, and exact reply clamp. Real inbound Telegram sessions still expose numeric Telegram `sendMessage ok` ids, so direct-send message-id persistence remains a transport receipt cleanup target, not an external-reference truth blocker.

## P14-021 - Roadmap reconciliation and Phase 15 collision repair

Status: documentation-only reconciliation completed 2026-05-01.

Problem:
- The current repo plan, downloaded Pro packs, and live Phase 14 extensions had diverged in phase numbering.
- `PLANS.md` correctly recorded that `PredictionTrace` / `AttentionTrace` were future work, but a later section reused `Phase 15` for Imaginarium mode.
- That collision could hide the fact that prediction/attention traces, ProposalCompiler, EvaluationPlan, CommitDecision, OperatorEvolutionContract, organism evolution, CFC, and Hermes donor/RL are not fully implemented yet.

Owner/root cause:
- Planning/documentation layer.
- The Pro packs evolved across v2, v3, v3.5, final no-BS pack, and later live Phase 14 hotfixes. Later Phase 14 closure work added necessary memory/external-reference/imaginarium trace controls without reconciling the old late-phase roadmap.

Fix:
- `PLANS.md` now has a top-level `Roadmap Reconciliation Addendum - 2026-05-01`.
- Canonical `P15-001` is reserved for `PredictionTrace` / `AttentionTrace`.
- The already implemented Imaginarium work is renamed as an early evidence-only trace stub for future `P20-001` maturity, not canonical Phase 15.
- Future order is now explicitly preserved:
  - `P14-022` direct Telegram message-id persistence cleanup;
  - `P15-001` PredictionTrace + AttentionTrace;
  - `P16-001` ProposalCompiler from repeated trace failures;
  - `P17-001` EvaluationPlan / proof runner;
  - `P18-001` CommitDecision / rollback;
  - `P18-002` External web action / browser automation master control for external web writes/actions, browser automation, posting, forms, purchasing, account mutation, and native provider web tools, with explicit authority, receipts, and rollback/compensation policy;
  - `P19-001` OperatorEvolutionContract and experiment runner;
  - `P20-001` Imaginarium mode maturity + Backvoice free-thinker contributor;
  - `P21-001` Temporal Prior Compiler;
  - `P22-001` Hermes donor / skills / trajectory / RL;
  - `P23-001` Dreamer-lite world-model rollout traces;
  - `P24-001` DreamerV3-style world model candidate.

Proof status:
- Documentation-only patch.
- Official OpenClaw docs were checked on 2026-05-01 for the boundary language: `web_search` is lightweight provider-backed web search; `web_fetch` is HTTP GET/readability extraction and not browser automation.
- Source search before patch found:
  - `PredictionTrace`: not implemented;
  - `AttentionTrace`: not implemented;
  - `OperatorEvolutionContract`: not implemented;
  - `CommitDecision`: not implemented;
  - universal `EvaluationPlan`: not implemented; only partial 11D proposal/evaluation records exist;
  - `proposalCompilerState`: scaffold exists, but no universal `ProposalCompiler` class/object is implemented.
  - Dreamer-lite / DreamerV3-style world model: not implemented.

Remaining boundary:
- This entry does not implement P15+ features.
- It preserves the exact external-reference boundary: ME-ANNA's controller-owned read-only internet surface is proven through the Telegram-bound OpenClaw path, but external web writes/actions, browser automation, account mutation, and native model-provider web tools outside `external_reference_surface` remain unproven.
- Direct CLI-origin `openclaw agent --deliver` receipt persistence was still open at this point; it is closed by `P14-022` below.
- No prompt-word or keyword semantic ownership checks were added.
- CFC remains future temporal-prior work. It must not be replaced by DreamerV3: CFC tracks recurrence/timing/salience, while Dreamer-style work later predicts likely future consequences of candidate actions.

## P14-022 - Direct Telegram Message-Id Persistence Cleanup

Status: implemented and live-proven on 2026-05-01.

Problem:
- Direct CLI-origin `openclaw agent --deliver` can send ME-ANNA's committed controller text to Telegram, but durable controller-visible proof still depends on whether the late OpenClaw outbound hook exposes and attaches the numeric Telegram `sendMessage` id.
- The queued `me_anna_notify.py` path already persists delivery receipts; this issue is only the direct OpenClaw delivery path.

Owner/root cause:
- Transport/provenance boundary between OpenClaw `message_sent` and ME-ANNA's `VisibleTranscriptLedger` / turn-state bundle.
- `turn-end` records the visible ME-ANNA frame before Telegram delivery completes, so the numeric delivery id arrives late and must be attached after the fact.
- Additional local root cause found during proof: installed OpenClaw `2026.3.23-2` carried the numeric Telegram id in its canonical delivery object, but the public plugin event mapper stripped it before `message_sent` plugins could read it.
- Second race found during proof: `agent_end` / `turn-end` could write a stale same-turn visible frame after `message_sent` attached the receipt, erasing top-level turn-state receipt metadata and making the latest embedded frame look unreceipted.

Required fix:
- Use `record-telegram-delivery-receipt` as the controller-owned late receipt command.
- Extract the Telegram delivery id robustly from OpenClaw's `message_sent` event payload.
- Attach only when the receipt targets the same `turnId` and exact committed ME-ANNA visible text.
- Preserve any existing internal/pre-delivery frame id as `sourceMessageId`.
- If no numeric id is exposed, record `deliveryReceiptStatus=missing_message_id` and keep the phase unclosed.
- Reject mismatched text as `delivery_receipt_text_mismatch`; do not create a second same-turn ME-ANNA frame from mismatched direct delivery text.
- Patch local installed OpenClaw runtime mapper to expose `canonical.messageId` in the public plugin `message_sent` event.
- Add visible-ledger upsert semantics for same `turnId` / speaker / exact text so a later blank turn-end write cannot append an unreceipted duplicate over the delivered frame.
- Add post-turn-end receipt reconcile in the ME-ANNA OpenClaw extension so the last writer also preserves the Telegram receipt.

Proof target:
- Static Python compile and TypeScript validation pass.
- Focused receipt selftest proves queued regression, late attach, prior id preservation, text mismatch rejection, missing-id recording, and turn-state receipt update.
- One direct CLI-origin Telegram proof records the same numeric id in gateway log, `turn-state`, and `VisibleTranscriptLedger`.

Proof status:
- Passed Python compile for touched controller/ledger receipt files.
- Passed TypeScript validation for `.openclaw/extensions/brain-autorecall/index.ts`.
- Passed `telegram_delivery_receipt_persistence_selftest.py`, including queued notify regression, direct late attach, duplicate blank turn-end upsert, text mismatch rejection, missing-id recording, and delivered status in turn-state.
- Passed `doctrine_no_lexical_semantic_ownership_selftest.py`.
- Passed `final_visible_output_hygiene_selftest.py`.
- Restarted `MEAnnaControllerDaemon` and `MEAnnaMainGateway`.
- Live direct CLI-origin Telegram proof accepted:
  - runId: `040482bc-7e88-404b-80d6-1947a8e7e89b`;
  - turnId: `a55e3a21-3fe5-4ace-a10f-4488fea041e7`;
  - Telegram `sendMessage` id: `3281`;
  - gateway log recorded `telegram message_sent observed ... message=3281`;
  - gateway log recorded `telegram delivery receipt record result ... status=PASS`;
  - gateway log recorded `post-turn-end telegram receipt reconcile ... status=PASS`;
  - turn-state top-level has `telegramDeliveryMessageId=3281`, `deliveryMessageId=3281`, `deliveryReceiptStatus=delivered`, and `telegramDeliveryReceipt.status=delivered`;
  - `currentMeAnnaVisibleFrame`, embedded `visibleTranscriptLedger`, and global `VisibleTranscriptLedger` all carry `messageId=3281` and `deliveryMessageId=3281`;
  - visible answer validation `PASS`;
  - universal Main/CTL validation `PASS`.
- Durable proof-route note: do not use `--to 685428367` for this proof family. Official OpenClaw docs and local evidence show direct chats collapse to the main session key. The accepted route is `openclaw --profile fastlane agent --deliver --channel telegram --reply-channel telegram --reply-to 685428367 --session-id <phase-proof-id> --message <prompt> --thinking xhigh --json --timeout <seconds>`, with committed final-visible `replyOverrideText` and late `message_sent` receipt attach.

Boundary:
- Transport/provenance only. No semantic ownership, answer-source, external action, OpenClaw upgrade, or P15 trace work is included.
- No prompt-word or keyword semantic ownership checks are added; exact text comparison is only a committed-speech integrity guard.
- Remaining operational boundary: the OpenClaw `messageId` exposure patch currently lives outside the repo at `C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\hook-runtime-BUYmDbaA.js`; an OpenClaw reinstall/update can overwrite it unless upstream exposes `messageId` to public plugin `message_sent` events.

## P15-001 - Roadmap-Backtracked Trace Foundation

Status: implemented and live-proven on 2026-05-01.

Problem:
- ME-ANNA still relies too much on human/Codex inspection of repeated failure patterns.
- Main/CTL can plan, open surfaces, validate, repair, deliver, and answer, but there is no durable trace envelope that says what was predicted, what was attended to, what action happened, what evidence was opened, what failed, what delivered, and what later learning/proposal layers should inspect.
- Earlier P15 planning only named `PredictionTrace` and `AttentionTrace`; roadmap backtrace shows later phases also need stable inert slots for ProposalCompiler, EvaluationPlan, CommitDecision/rollback, OperatorEvolutionContract, Imaginarium, CFC, Dreamer-lite, and future DreamerV3-style experience tuples.

Owner/root cause:
- Main/CTL shadow/turn-state evidence path.
- Current `turnUnderstandingEvidence`, `selectedEvidenceDeck`, `surfaceNeedEscalation`, claim ledger, validation fields, delivery receipts, memory/doctrine/external-reference results, and due-task results contain pieces of this information, but they are not normalized into a compact persistent experience trace.

Required fix:
- Add controller-owned `TurnExperienceTrace` with schema/version, trace id, turn id, session key, timestamps, channel/origin metadata, compact state/surface/validation/delivery refs, redaction/budget metadata, and authority set to evidence-only.
- Add first-class `PredictionTrace`:
  - predicted intent/referents/surfaces/answer source;
  - validator outcome;
  - prediction errors;
  - repair actions;
  - model/update candidates.
- Add first-class `AttentionTrace`:
  - selected self domains/organs/WHAT tags/graph nodes;
  - opened and skipped surfaces;
  - attention reason and outcome.
- Add inert future-facing slots:
  - `actionTrace`;
  - `validationTrace`;
  - `outcomeTrace`;
  - `creditAssignment`;
  - `proposalHooks`;
  - `cfcFeatureVector`;
  - `imaginariumRefs`;
  - `worldModelTuple`.
- Persist traces in turn-state plus compact lifecycle JSONL.
- Expose compact evidence-only surfaces: `prediction_trace_surface`, `attention_trace_surface`, and `turn_experience_trace_surface`.
- Use traces as evidence for later ProposalCompiler learning. Do not let them become semantic owners or immediate mutation paths.
- Add durable workflow law: every new phase must roadmap-backtrace from the latest planned dependent phase back to the current phase and install only required future slots now.

Proof status:
- Implemented `brain/tools/me_anna_turn_experience_trace.py` and integrated it into turn-state persistence in `brain/tools/me_anna_ctl_core.py`.
- Added compact, evidence-only trace surfaces in `brain/tools/me_anna_organ_surface_catalog.py`: `prediction_trace_surface`, `attention_trace_surface`, and `turn_experience_trace_surface`.
- Added focused proof in `brain/tools/turn_experience_trace_selftest.py`.
- P15 traces persist to turn-state and `brain/_state/lifecycle/turn-experience-traces.jsonl`; raw prompts/full lifecycle dumps/full model context are not stored in the trace surface payloads.
- Live simple proof: `p15-trace-live-simple-006`, Telegram id `3288`, answer `P15 trace live proof 2026-05-01.`, visible/shadow/universal `PASS`, trace `texp-156d4b337c2fe5ce`, outcome `passed_and_delivered`.
- Live complex proof: `p15-trace-live-continuity-002`, Telegram id `3289`, opened `continuity_spine_surface` plus `visible_transcript_ledger`, visible/shadow/universal `PASS`, trace `texp-34d1d36db8cba231`, outcome `passed_and_delivered`.
- During proof, an exact-reply turn exposed a stale turn-bound `creative_basis_trace:*` support id and a universal-contract false failure for structured exact-literal replies. Fixed by rebinding stale turn-bound trace ids to the current turn and by allowing structured `direct_literal_reply` to omit factual claim-ledger rows. This is protocol/trace integrity, not prompt-word semantic ownership.

Remaining boundary:
- The trace phase must add no prompt-word or keyword semantic ownership checks.
- ProposalCompiler, EvaluationPlan, CommitDecision/rollback, OperatorEvolutionContract, CFC priors, Imaginarium maturity, Dreamer-lite, and DreamerV3-style learning must remain inactive until their phases.
- ProposalCompiler should wait until these traces exist, otherwise it will compile from anecdotes instead of durable error evidence.
- P15 exposed but did not close an existing self-name support mismatch: live turn `7ee69349-b24b-453f-a0a4-df7d6a7a28dd` / Telegram id `3283` answered `My name is ME-ANNA.` with visible/universal `PASS`, but strict shadow validation `FAIL` because canonical name evidence was not opened. That is a future surface/support-contract repair target, not a P15 trace-foundation failure.

## P15-002 planning note - DeepSeek V4 context-attention research addendum

Status: research/planning only on 2026-05-01; not implemented.

Problem:
- ME-ANNA's context system now has typed surfaces, budget policy, external-reference receipts, and P15 traces, but it still lacks a named context-attention policy that cleanly separates:
  - recent exact local context;
  - compressed global self/context handles;
  - sparse exact evidence anchors selected by current need;
  - deferred heavy surfaces that require explicit opening and proof.
- This is directly related to live turn `3283`: Main/CTL selected `canonical_self_inventory` as the required truth surface for `what is your name?`, but the actual opened surface list contained only `visible_transcript_ledger`, causing strict shadow validation failure.

External/source evidence:
- Official DeepSeek V4 preview: `https://api-docs.deepseek.com/news/news260424`.
- Official DeepSeek-V4-Pro Hugging Face release/model card: `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro`.
- Official DeepSeek V4 technical report: `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/DeepSeek_V4.pdf`.
- Official V4 source/config:
  - `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/config.json`;
  - `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/inference/model.py`;
  - `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/inference/kernel.py`.
- DSA lineage:
  - `https://github.com/deepseek-ai/DeepSeek-V3.2-Exp`;
  - `https://api-docs.deepseek.com/news/news250929`.
- No public `deepseek-ai/DeepSeek-V4` GitHub repository was verified; the official V4 code release is the Hugging Face repo, while V3.2-Exp has a GitHub repo.

Research finding:
- `CSA` = Compressed Sparse Attention: compress small KV blocks, then use learned sparse top-k selection over compressed entries.
- `HCA` = Heavily Compressed Attention: compress much harder, e.g. ratio 128, and use dense attention over heavily compressed entries.
- `SWA` / sliding-window branch preserves exact local detail. DeepSeek V4 config uses `sliding_window=128`.
- `mHC` = Manifold-Constrained Hyper-Connections, a separate residual/hyper-connection mechanism; it must not be confused with HCA.
- V4-Pro config confirms `max_position_embeddings=1048576`, `index_topk=1024`, alternating `compress_ratios` of 128 and 4, `hc_mult=4`, and `hc_sinkhorn_iters=20`.

Required future fix:
- Add a future `ContextAttentionPolicy` / `MemorySparseIndexer` layer after P15 traces and before mature CFC/Imaginarium/Dreamer work.
- This layer should map ME-ANNA context into lanes:
  - `local_exact_window`: current prompt, current turn, bounded recent visible frames, current temporal anchor;
  - `compressed_global_handles`: AlwaysCore handles, compact self/operator/doctrine/memory summaries, surface catalog handles;
  - `sparse_exact_anchors`: selected exact facts, frames, receipts, and source spans opened only when Main/CTL/validation need them;
  - `deferred_heavy_surfaces`: full inventories, full memory/history, full external docs, full organ/runtime traces.
- The selector should use structured Main/CTL required surfaces/facts, validation missing-evidence refs, P15 trace recurrence/failure keys, later CFC salience/freshness priors, explicit operator instruction, authority boundaries, and budget metadata.
- Critical invariant: if Main/CTL names a required truth surface, downstream deterministic reconciliation must either open that surface, return a limitation, or fail closed. It must not silently substitute an unrelated local window.

Boundary:
- This is a controller/surface/memory architecture analogy, not neural-kernel transplantation.
- No code was changed in this planning note.
- No prompt-word or keyword semantic ownership checks are added.
- CFC, traces, sparse indexers, memory, and deterministic code remain evidence/selection helpers only. Main/CTL remains the foreground speaker and semantic owner.

## P15-003 - Surface Requirement Reconciliation

Status: implemented and focused/live-proven on 2026-05-01.

Problem:
- Live turn `7ee69349-b24b-453f-a0a4-df7d6a7a28dd` / Telegram id `3283` answered `My name is ME-ANNA.` outwardly, but strict shadow validation failed.
- Main/CTL selected and required canonical identity evidence, but actual opened surfaces were only `visible_transcript_ledger`.
- The planner emitted an explicit empty `surfaceOpenRequest`, which downstream opening treated as stronger than required answer-support evidence.

Owner/root cause:
- Surface opening/retry reconciliation, not OpenClaw transport and not visible-output finalization.
- Existing validators can name missing surfaces, but the retry path did not open required surfaces when validation failed earlier on unsupported claim rows.

Required fix:
- Add a controller-owned `SurfaceRequirementReconciliation` record.
- Required decision/fact/claim surfaces must be opened when openable, even under explicit no-extra-surface requests.
- Explicit no-extra-surface requests still block optional orientation hints and casual over-open.
- If a required surface is blocked or unavailable, answer with limitation/fail closed rather than unsupported truth.

Boundary:
- No prompt-word or keyword semantic ownership.
- No ProposalCompiler activation; only inert P15 trace/proposal-hook evidence.

Fix/proof:
- Added controller-owned `SurfaceRequirementReconciliation` to Main/CTL shadow and turn-state metadata.
- Required answer-support surfaces now reconcile into actual opened surfaces when openable, even when the planner explicitly requested no optional surfaces.
- Explicit no-extra requests still block optional orientation hints and casual over-open.
- Focused selftest `brain/tools/phase15_surface_requirement_reconciliation_selftest.py` proves the 3283-shaped failure, optional greeting blocking, catalogued-only blocked surfaces, and inert proposal-hook seeding.
- Live `what is your name?` proof `1a1e4854-d76a-435f-8e42-963096e25f50` / Telegram `3290` passed visible, shadow, and universal validation with compact identity evidence opened.

## P15-004 - Compact Identity Evidence Diet

Status: implemented and focused/live-proven on 2026-05-01.

Problem:
- Correctly opening full `canonical_self_inventory` for simple name claims closes strict proof but is too heavy as the default identity/name surface.

Owner/root cause:
- The surface catalog lacks a compact canonical identity spine that can support direct name and bounded name-doctrine claims without opening full canonical inventory.

Required fix:
- Add openable `canonical_identity_spine_surface` with compact display-name, self-handle/full-name, pronoun/self-presentation, name-doctrine, creator-origin doctrine, external-verification boundary, and canonical source refs.
- Route direct name/self-identity support to the compact surface when broad canonical inventory is not required.

Boundary:
- The compact surface is evidence-only and cannot own semantic family, speech, memory writes, doctrine writes, or authority.
- Budget policy boundary: target overruns stay advisory/traceable under existing Phase 14g law; over-hard-cap events should become future budget-pressure repair traces for compaction/splitting/staging/limitation, not semantic refusal or deterministic meaning ownership.

Fix/proof:
- Added openable evidence-only `canonical_identity_spine_surface` to the surface catalog.
- Direct identity/name support normalizes to the compact surface when broad canonical inventory is not required; full canonical inventory remains for broad selfhood, organs, topology, or deep inventory questions.
- Compact identity spine now prefers durable doctrine registry statements over legacy-truncated inventory residue and preserves answer-bearing doctrine source text instead of adding doctrine/sign-specific phrase branches. It also exposes an exact name-doctrine excerpt so strict/full-form answers can include the cuneiform when the answer contract requires it.
- Updated UniversalTurnContract so structured `ordinary_social_checkin` can validate with an empty claim ledger when the answer intentionally makes no factual evidence claim.
- Focused/regression proof passed: P15 reconciliation, Phase 14i/14j surfaces, Phase 14g budget, context-budget surface opening, P15 trace persistence, memory master control, external reference, doctrine canonization, final visible hygiene, Telegram receipt persistence, April 10 recall, and no-lexical semantic ownership.
- Live proof:
  - `what is your name?`: turn `1a1e4854-d76a-435f-8e42-963096e25f50`, Telegram `3290`, visible/shadow/universal `PASS`, opened `canonical_identity_spine_surface` plus `visible_transcript_ledger`.
  - `what does your name mean now, including the deeper origin layer?`: turn `fb1b1d3d-7684-407b-992b-2837fa1c936f`, Telegram `3293`, visible/shadow/universal `PASS`, opened compact identity plus visible ledger, preserved `me an-na`, `an-na`, and `a-na` distinctions from durable doctrine text.
  - `hey me-anna, how are you?`: turn `e61c0b76-d79c-405c-8eab-7d82c1596268`, Telegram `3295`, visible/shadow/universal `PASS`, opened only visible ledger and did not over-open relationship/canonical/body/subjective/awareness/continuity surfaces.

Remaining boundary:
- Simple planner preflight in the live proofs is still above the 4k target (`~9.9k`) but below the 12k hard cap, so it is recorded as `simple_no_surface_soft_over_target` and allowed. Further AlwaysCore/context-pack diet is future budget self-repair work, not part of P15-003/P15-004 closure.

## P15-005 - General Outcome Awareness + Exact Source Fidelity

Status: partially implemented and fail-closed on 2026-05-01/02; native/provider-backed web proof is blocked by current OpenClaw/backend capability.

Problem:
- A live external-verification turn opened `external_reference_surface` but produced only a DuckDuckGo/protection-page receipt, so the doctrine was not substantively externally verified.
- The same turn did not create any memory write contract/result, even though a verification outcome is naturally worth carrying forward.
- The visible answer also copied cuneiform from opened identity evidence incorrectly while validation still passed.
- More generally, ME-ANNA needs post-action outcome awareness: after tool/surface/action execution, the controller should classify what happened and decide whether a memory write, proposal, clarification, or future action is warranted from receipts.

Root cause / owner:
- Outcome recording is not yet connected to the memory/proposal/action control paths as a general compiler.
- Current claim validation checks fact ids and open surfaces, but does not yet verify exact source-script cluster fidelity.

Required fix:
- Add a generic source-fidelity guard for exact script/cuneiform clusters copied from opened evidence.
- Add a controller-owned outcome-awareness compiler. First enabled class: safe automatic memory-write contracts for external-verification outcomes. It may record externally-supported, partially-externally-supported, not-substantively-verified, or attempted, but must not turn a failed or blocked verification into a verified doctrine. Partial status is required when opened receipts support some claims while the full doctrine still has unresolved evidence.
- Keep external-reference query construction source-faithful: use Main/CTL's dedicated source-search query when it exists, otherwise use the current visible operator request only. Do not concatenate planner questions or answer-scope/proof bookkeeping into the web query.
- Add a bounded Main/CTL external-reference refinement pass after compact evidence surfaces open. If Main needs the opened facts to formulate a good source query, the refinement pass emits explicit read-only search/fetch requests and the opener executes them exactly with receipts.
- Replace the weak custom DuckDuckGo/fetch backend as the primary path with an OpenClaw-native read-only web bridge. Plain OpenClaw agents expose `web_search` and `web_fetch`; ME-ANNA's controller-owned `external_reference_surface` must call that native tool path for source-gathering while keeping Main/CTL as the only final interpreter/speaker.
- Run the native OpenClaw web bridge through embedded/local execution by default. The first live attempt with gateway-recursive native web use hit a session/lane lock and timed out; the backend must not re-enter the same foreground gateway loop while a ME-ANNA Telegram turn is active.
- Quarantine native OpenClaw web bridge calls as helper/tool executions. Reopen evidence on 2026-05-02 showed helper prompts persisted as ME-ANNA operator turns (`1347ec75-391f-4e59-9520-6ba3488439bd`, `c7c1d6f6-f343-4405-a93b-899d867af273`) when the helper ran from the ME-ANNA workspace. That is not acceptable proof. The helper must run with a helper env flag and isolated working directory so `brain-autorecall` cannot start a foreground ME-ANNA turn from source retrieval.
- Parse source receipts from the native helper's OpenClaw session transcript as well as stdout. Reopen evidence on live turn `321e91fd-f193-485a-b4fc-0dce4a7e1210` showed the helper session files contained final receipt JSON, but the controller bridge saw empty stdout and recorded `no usable source receipts`. That is a bridge extraction bug.
- Fail closed when native/provider-backed web is not actually available. Official OpenClaw docs describe configured providers and native Codex web search under `tools.web.search.openaiCodex`; local installed OpenClaw is `2026.3.23-2`, does not expose the native Codex web-search implementation, and current environment has no configured provider keys. The old keyless managed DuckDuckGo path may be used only when explicitly allowed for a test/compatibility run and must not close P15-005.
- Keep the compiler general so procedural/code-action receipts, deferred due turns, browser/account actions, delivery outcomes, and Imaginarium proposals can attach later without rebuilding the outcome layer.
- Persist central outcome-awareness state/events so ME-ANNA can later open a typed evidence surface and say what happened after a turn/action from controller-recorded outcome truth, not stale visible residue.
- Add `outcome_awareness_surface` as compact evidence-only access to the latest outcome record and boundary. This lets ME-ANNA know that she has controller-recorded awareness of the outcome when that surface is opened; it does not make outcome awareness a new organ or sovereign speaker.
- Add a layered memory-depth ladder to outcome records:
  - layer 0 compact summary;
  - layer 1 structured refs/facts/write receipts;
  - layer 2 exact source/materialized memory refs;
  - layer 3 raw transcript/code/source retrieval policy.
- Research anchor: DeepSeek-V4 official release notes describe 1M context and token-wise compression + DSA, while the Hugging Face technical writeup describes CSA/HCA plus sliding-window recency. ME-ANNA should adapt that as controller-owned memory retrieval depth, not copy it as model internals or semantic keyword routing.

Current memory-system audit:
- Write path: `memory_write` contracts are normalized and applied through `apply_operator_memory_write(...)`; safe writes are scored by `score_and_store_memory_candidate(...)`, stored in SQLite `memory_candidates`, and may materialize into durable memory files with `memory_promotions` plus `operator-memory-write-state/events`.
- Scoring path: `score_memory_candidate(...)` uses operator salience, recurrence, task relevance, relational importance, and verified usefulness. This records useful signals but is not yet a full self-managed depth selector.
- Read path: `memory_evidence` can retrieve visible exact offsets, historical visible imports, promoted memory facts, recent turn bundles, continuity frontier, and explicit operator messages through `me_anna_autobiographical_memory.py`.
- Archive/compression path: `me_anna_memory_index.py` maintains memory index state, episodic summaries, archive windows, transcript anchors, continuity frontier, and durable semantic context; `memory-compression-state.json` and `memory-episodic-summaries.json` are compact-memory layers.
- Promotion path: `me_anna_memory_promotion.py` compiles promoted durable facts from doctrine, identity, operator memory writes, memory index, active self workspace, self model, relationship/directives, and runtime policy override state.
- Existing implicit depth layers: layer 0 compact summaries/continuity/promoted facts; layer 1 structured candidates/promotions/source refs/slices; layer 2 materialized memory markdown and exact visible frames; layer 3 raw turn-state, raw visible ledger, DB rows, logs, code, and external source payloads.
- Remaining memory-depth gap: the depth decision is still distributed across Main/CTL surface requests, retrieval `allowedSources`, memory-index renderers, exact-offset handlers, and surface caps. Future `MemoryDepthSelection` / `MemorySparseIndexer` should make that choice explicit and traceable.

Boundary:
- This is not semantic keyword ownership and not external web write/action authority.
- Verification memory does not rewrite doctrine. It records the verification result and source receipts.
- Code execution and external write/action autonomy still require typed procedural/outbound-action receipts and approval law before they can be outcome-remembered or self-repaired.
- Outcome awareness is metacognitive controller evidence. It can feed future ProposalCompiler, EvaluationPlan, CFC, Dreamer-lite, and Imaginarium work, but P15-005 does not activate those phases.
- Current closure boundary: P15-005 cannot honestly be called native/provider-web closed until either a real OpenClaw web-search provider is configured for the helper/gateway environment or the newer OpenClaw native Codex web-search runtime passes canary and is safely upgraded. Controller-basic/direct-fetch and keyless DuckDuckGo receipts are not enough for this closure.

Proof update 2026-05-02:
- Added OpenClaw web capability diagnostics to the external-reference bridge and compact open-attempt metadata.
- Added a default fail-closed guard: if no native Codex web search and no configured OpenClaw web provider are available, the bridge refuses keyless managed DuckDuckGo as a closing proof path.
- Local capability proof returned installed OpenClaw `2026.3.23-2`, `supportsOpenAICodexNativeWebSearch=false`, no configured provider env vars, `nativeOrProviderBackedWebAvailable=false`, and bridge `FAIL` with the expected refusal reason.
- Focused/regression proof passed after the guard: `external_reference_master_surface_selftest.py`, `outcome_awareness_selftest.py`, `memory_master_control_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `final_visible_output_hygiene_selftest.py`, `phase14j_cross_surface_need_escalation_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `phase15_surface_requirement_reconciliation_selftest.py`, `turn_experience_trace_selftest.py`, `telegram_delivery_receipt_persistence_selftest.py`, `operator_doctrine_canonization_write_path_selftest.py`, `deferred_live_turn_due_task_selftest.py`, and `imaginarium_mode_selftest.py`.

## P15-006 - Internet Backend Closure / SearXNG Provider Path

Status:
- Closed for controller-owned read-only SearXNG/search-fetch proof on 2026-05-02. Browser/account mutation remains P18-002 and is not part of this closure.

Problem:
- `external_reference_surface` is controller-owned and receipt-based, but the current helper environment still lacks a stable provider-backed search backend.
- DuckDuckGo is a valid key-free OpenClaw search provider, but local evidence already showed challenge/protection-page risk. A search result alone must not become verification.

Required fix:
- Configure one real OpenClaw read-only search backend for ME-ANNA: preferred free path is local/self-hosted SearXNG with JSON output enabled; paid/stable alternatives include Brave, Tavily, Exa, Perplexity, Firecrawl, Gemini, Grok, or Kimi; future alternative is native Codex web search after a newer OpenClaw canary passes.
- Keep Main/CTL as interpreter: search/fetch tools gather receipts only.
- Verification requires fetched authoritative source receipts with URL, timestamp, excerpt, source reliability, and extracted claim refs.

Evidence:
- Official OpenClaw docs checked 2026-05-02: `web_search` uses a configured provider; `web_fetch` is read-only URL fetching; browser automation is separate.
- Official OpenClaw docs list DuckDuckGo as key-free fallback and SearXNG as self-hosted meta-search with no API key.
- Reddit/OpenClaw community post checked 2026-05-02 recommends running SearXNG with Docker and enabling JSON output for agent use.
- Earlier local machine check found Docker, Podman, and WSL absent. That blocker was resolved on 2026-05-02 by installing Docker Desktop `4.71.0`, Docker CLI/server `29.4.1`, and Microsoft WSL `2.6.3`.
- Local SearXNG is running as Docker container `meanna-searxng` from `searxng/searxng:latest`, bound to `127.0.0.1:8888->8080`, with config mounted from `C:\OpenClaw Brain FastLane\state\searxng` and JSON output enabled.
- Live local SearXNG JSON proof passed: `http://127.0.0.1:8888/search?...&format=json` returned HTTP 200 and result URLs including ETCSL (`https://etcsl.orinst.ox.ac.uk/section1/tr131.htm`) for the Inana/Enki/me query.
- Local installed OpenClaw `2026.3.23-2` does not list SearXNG in its bundled web-search provider ids. Current docs mention SearXNG, so this is a version/capability gap, not a ME-ANNA reasoning issue.
- Added controller-owned `controller_searxng` backend to `external_reference_surface`. It queries `/search?q=...&format=json`, records a `controller_read_only_search_searxng` receipt, then fetches top result URLs with existing read-only fetch receipts.
- Pinned ME-ANNA controller backend config at `brain/config/me_anna_external_reference_backend.json` with `external_reference_surface.searxng.baseUrl=http://127.0.0.1:8888`. Installed OpenClaw `2026.3.23-2` does not bundle a `plugins.entries.searxng` plugin, so that unsupported plugin entry must not be used.
- Resolved the repeated OpenClaw `pairing required` loop on 2026-05-02 by removing the wrapper-level `OPENCLAW_STATE_DIR=C:\OpenClaw Brain FastLane\state` override. `C:\OpenClaw Brain FastLane\openclaw.cmd` now uses the paired FastLane runtime state at `C:\Users\Ceausexu\.openclaw-fastlane`, and gateway/browser commands are reachable again.
- Focused fixture proof shows the SearXNG backend records both search and fetched-source receipts without making the search helper a speaker.
- Fetch ranking now prioritizes source-quality domains and demotes social mirrors; this is evidence-source ranking only, not semantic ownership.
- Python TLS verification fails on ORACC's certificate chain on this Windows install, while Windows/curl can fetch the same pages. `web_fetch` now records `fetchTransport=curl_fallback_after_python_tls_failure` when that exact read-only fallback is required.
- Live Telegram proof passed after restart: turn `4d24ddbf-13b5-4841-a6b9-18b76f2a70c3`, Telegram delivery/message id `3315`, visible source `main_ctl_candidate_visible_answer`, final visible contract `PASS`, opened `external_reference_surface` plus `canonical_identity_spine_surface`.
- Live proof receipts include SearXNG search receipts and fetched ORACC/Britannica/Wikipedia receipts. ORACC fetched receipts include `extref-83a01bf6255d` and `extref-960bed66c56e` from `oracc.museum.upenn.edu/amgg/technicalterms/`, with curl TLS fallback explicitly recorded.

Boundary:
- SearXNG is search discovery, not browser automation and not account mutation.
- DuckDuckGo may be used as compatibility discovery only; it does not close provider-backed verification unless followed by fetched authoritative source receipts.
- Docker/Podman is not strictly required if a reachable SearXNG endpoint is supplied. For local Windows self-host in this workspace, Docker Desktop/WSL is the installed and proven practical path.
- No prompt-word or keyword semantic ownership is added.

## P18-002 - External Web Action / Browser Automation Master Control

Status:
- Implemented and live-proven on 2026-05-02 for browser evidence, external action contracts, approved sandbox repo creation, approved sandbox issue creation, and direct-deliver reconciliation. `P18-002f` is the next implementation target for sandbox-only branch/file/commit/PR actions. Broader browser/account mutation remains blocked outside the recorded sandbox allowlist.

Problem:
- ME-ANNA still lacks a safe controller-owned stack for interactive browsing, logged-in account use, GitHub sandbox experiments, posting/forms/account mutation, action receipts, and rollback.
- This must not be mislabeled as P21. `P21-001` remains `Temporal Prior Compiler`.

Required fix:
- Add `browser_surface` as evidence-only interactive browser state: active URL, title, tab id, snapshot/screenshot refs, visible text summary, login-state boundary, PDF/download receipt, command receipt, freshness, and browser profile id.
- Add `external_action_surface` for mutations: action kind, target site/account/repo, intended effect, authority, P18 decision ref, approval state, preflight, execution receipt, rollback/compensation, outcome, and forbidden target scope.
- Use dedicated OpenClaw-managed browser profile `me-anna`; never use built-in `user` profile by default because it attaches to the operator's real signed-in browser.
- Give ME-ANNA a dedicated GitHub sandbox repo, default private, with access limited to sandbox operations until operator expands authority.
- Route all outcomes into outcome awareness and P15 traces so ProposalCompiler, EvaluationPlan, CommitDecision, Imaginarium, CFC, and Dreamer-lite can use the receipts later.

P18-002 tranche split:
- `P18-002a` opens browser evidence only. Inspect/navigate/snapshot/screenshot are evidence operations and must stay compact.
- `P18-002b` records external action contracts and blocks mutation unless P18 plus explicit operator approval authorize the exact action.
- `P18-002c` permits only private repo creation for `me-anna-sandbox`.
- `P18-002d` permits only one harmless issue creation inside `me-anna-sandbox`.
- `P18-002e` closes the direct deliver proof/reporting boundary by reconciling CLI timeout/session-lock status against controller-visible Telegram receipt truth and by opening compact delivery receipt evidence.
- `P18-002f` extends `external_action_surface` for sandbox-only branch creation, small file create/update, PR open, PR/issue comment, and close-PR compensation, each requiring P18 decision/preflight plus explicit operator approval.
- Repo deletion, production repo mutation, secrets, `.github/` workflow mutation, billing/settings, invitations, permission changes, PR merge, force push, large/binary files, and non-sandbox targets remain forbidden.

Local bootstrap/proof 2026-05-02:
- OpenClaw browser CLI exists in installed `2026.3.23-2` and exposes `create-profile`, `profiles`, `start`, `open`, `snapshot`, `screenshot`, `cookies`, `storage`, `pdf`, `click`, `type`, and related commands.
- Paired FastLane runtime config `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json` now contains `browser.enabled=true`, `browser.defaultProfile="me-anna"`, and `browser.profiles.me-anna` with driver `openclaw`, port `18802`, and color `#3AB795`; a timestamped backup was written before edit.
- `MEAnnaMainGateway` was restarted after the profile config change.
- `openclaw browser --browser-profile me-anna status/start/open/snapshot/stop` passed after wrapper state unification. Proof opened `https://example.com/`, returned an accessibility snapshot, and stopped the profile without using the built-in `user` profile.

Fix installed 2026-05-02:
- Added `brain/tools/me_anna_browser_surface.py` as the controller-owned browser evidence adapter around the official OpenClaw browser CLI.
- Added `brain/tools/me_anna_external_action_contract.py` as the controller-owned external action contract/receipt owner for the P18-002 sandbox allowlist.
- Registered `browser_surface` and `external_action_surface` as openable compact evidence in `brain/tools/me_anna_organ_surface_catalog.py` and `brain/tools/me_anna_surface_opening.py`.
- Extended P15 `ActionTrace` taxonomy with `browser_inspect`, `external_action_contract`, and `external_action_execute` as observed evidence classes only.
- Fixed Python subprocess execution of OpenClaw browser commands by resolving `openclaw.cmd` explicitly.
- Fixed ActionTrace hygiene so stale historical `operatorMemoryWriteState` no longer appears as a current-turn `write_memory` action unless a current-turn write result exists.

Proof 2026-05-02:
- Static compile passed for touched Python files.
- Focused tests passed: `browser_external_action_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`.
- Regression tests passed: no-lexical semantic ownership, final visible hygiene, P18 CommitDecision, P17 EvaluationPlan, P16 ProposalCompiler, outcome awareness, external reference master surface, Telegram receipt persistence, Backvoice internalization/advisory transport, direct-turn recall residue, and recall family review.
- Restarted `MEAnnaControllerDaemon` after source changes.
- Live browser evidence proof: `me-anna` profile opened `https://example.com/`, active title `Example Domain`, snapshot ref `brain\_state\lifecycle\browser-artifacts\browser_obs_23a0295aca4bea09-snapshot.txt`, screenshot ref under `C:\Users\Ceausexu\.openclaw-fastlane\media\browser\...`; built-in `user` profile was not used.
- Live approved sandbox mutation proof: created private repo `ceausexu/me-anna-sandbox` with receipt `https://github.com/ceausexu/me-anna-sandbox`.
- Live approved sandbox mutation proof: created issue `#1 P18-002 sandbox proof` with receipt `https://github.com/ceausexu/me-anna-sandbox/issues/1`.
- Live Telegram proof turn `24377770-c2f9-4b94-9497-0b949144b38c` delivered id `3320`, opened `browser_surface`, `external_action_surface`, `commit_decision_surface`, `visible_transcript_ledger`, and `memory_evidence`; visible PASS, universal PASS, shadow PASS in P15 trace.
- Live Telegram follow-up turn `6651c360-96fe-4f26-a999-58fd8f3c0065` delivered id `3321`, opened `outcome_awareness_surface`, `external_action_surface`, `commit_decision_surface`, `evaluation_plan_surface`, `visible_transcript_ledger`, and `memory_evidence`; visible PASS, universal PASS, shadow PASS in P15 trace.

Boundary:
- This tranche performed only the explicitly approved sandbox repo/issue actions above. Any broader mutation must remain blocked.
- Direct `openclaw agent --deliver` returned gateway timeout while the gateway continued and delivered late; controller-visible receipts `3320` and `3321` prove delivery, but the CLI timeout/session-lock reporting remains a runtime boundary.
- Repo deletion, branch/file/commit/PR operations, production repo mutation, browser form submit/click/type action authority, account settings, invites, permissions, secrets, purchasing, and broader external web actions remain future P18-002 expansion and are not activated by this tranche.
- No prompt-word or keyword semantic ownership is added.

P18-002e planned fix:
- Add a controller-owned `DirectDeliverReconcileRun` record that keeps CLI command status separate from final delivery truth.
- Poll turn state and the visible transcript ledger after direct CLI timeout/session-lock reports before declaring failure.
- Accept `delivered_after_cli_timeout` only when a matching controller-visible Telegram receipt proves the actual delivered text and numeric message id.
- Upgrade `delivery_receipt_surface` to openable compact evidence with facts for latest receipt, late delivery, text match/mismatch, missing message id, and preserved source message id.
- Keep this transport/provenance only; it cannot own semantic family, final speech, memory, doctrine, browser/account authority, or action mutation.

P18-002e fix installed 2026-05-02:
- Added `brain/tools/me_anna_direct_deliver_reconcile.py` as the controller-owned direct deliver reconcile helper.
- Added `brain/tools/direct_deliver_reconcile_selftest.py`.
- Upgraded `delivery_receipt_surface` to openable compact evidence in `brain/tools/me_anna_organ_surface_catalog.py` and `brain/tools/me_anna_surface_opening.py`.
- The helper persists compact state/events only; it stores prompt hash/preview in durable state and keeps full prompt text only in-memory for candidate turn matching.
- First live run exposed a helper bug: because the full prompt was absent from in-memory matching, reconcile could attach to a stale historical turn. The patch now rejects prompt-mismatched candidate turns and strips private prompt text before persistence/output.

P18-002e proof 2026-05-02:
- Static/focused tests passed: Python compile, `direct_deliver_reconcile_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, no-lexical semantic ownership, and final visible hygiene.
- Regression tests passed: Telegram delivery receipt persistence, turn experience trace, outcome awareness, browser/external action surface, ProposalCompiler, EvaluationPlan, CommitDecision, and external reference master surface.
- Restarted `MEAnnaControllerDaemon`.
- Live direct proof passed after the prompt-match fix: run `ddr-617d32eaaf0bc501`, turn `1ba06e7e-d1d8-4f0b-872b-044812776b4c`, Telegram delivery id `3323`, reconcile status `delivered_before_cli_return`, prompt/text match `match`, visible/shadow/universal `PASS`.
- `delivery_receipt_surface` live inspection exposed compact delivery facts only and omitted raw CLI stdout/stderr, events JSONL, and full ledger rows by refs.

P18-002e remaining boundary:
- The live post-fix proof closed the clean CLI-return path with real Telegram receipt id `3323`. The timeout/session-lock branch is focused-proven by fixture and is the reason the reconcile helper exists; it should be observed naturally on the next real timeout instead of forcing a synthetic Gateway failure.

P18-002f planned fix:
- Extend the existing `brain/tools/me_anna_external_action_contract.py` owner, not a new GitHub action system.
- Add action kinds `github_sandbox_create_branch`, `github_sandbox_create_or_update_file`, `github_sandbox_open_pr`, `github_sandbox_comment`, and `github_sandbox_close_pr`.
- Enforce sandbox-only policy before execution: repo `ceausexu/me-anna-sandbox`, branches prefixed `me-anna/` or `p18-002f/`, writable files only under `experiments/` or `proofs/`, no `.github/`, no deletes, no binaries/large files, no production repos, no force push, no PR merge.
- Persist compact receipts for branch refs, commits, PRs, comments, close-PR compensation, and command summaries. Raw command output, tokens, full file content, and logs remain omitted by refs.
- Feed outcomes into outcome awareness, P15 traces, and P16/P17/P18 evidence hooks.
- Add no prompt-word or keyword semantic ownership. Approval is protocol authority only.

P18-002f fix installed 2026-05-02:
- Extended `brain/tools/me_anna_external_action_contract.py` with sandbox-only branch/file/PR/comment/close-PR action kinds.
- Added strict sandbox validation for exact repo, branch prefixes, write prefixes, file size, binary-like content, and forbidden `.github`/delete/force/merge classes.
- Added compact receipts for branch, file/commit, PR, comment, and rollback/compensation facts.
- Added private file input refs/hashes so compact surface output does not carry full file content.
- Updated `brain/tools/browser_external_action_surface_selftest.py` to cover non-sandbox blocks, forbidden paths, approval gates, branch creation, file commit, PR creation, comment creation, and close-PR compensation.

P18-002f proof 2026-05-02:
- Static/focused tests passed: Python compile, `browser_external_action_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`, no-lexical semantic ownership, and final visible hygiene.
- Regression tests passed: `outcome_awareness_selftest.py`, `proposal_compiler_selftest.py`, `evaluation_plan_selftest.py`, `commit_decision_selftest.py`, `external_reference_master_surface_selftest.py`, `telegram_delivery_receipt_persistence_selftest.py`, `direct_deliver_reconcile_selftest.py`, Backvoice internalization/advisory transport, direct-turn recall residue, and recall family review.
- Live GitHub sandbox proof mutated only `ceausexu/me-anna-sandbox`: branch `p18-002f/proof-20260502`, file `proofs/p18-002f-proof.md`, commit `b5f3225f6d3b38f50470814a9e912a12cee61491`, PR `#2`, comment `4364179892`, and close-PR compensation for PR `#2`.
- Restarted `MEAnnaControllerDaemon`.
- Live Telegram proof turn `b56d338d-14f2-4052-a879-dfc2944b56e2` delivered id `3324`, opened `external_action_surface`, `outcome_awareness_surface`, `commit_decision_surface`, and `evaluation_plan_surface`; visible PASS, universal PASS, shadow PASS. Direct deliver reconcile reported `delivered_after_cli_timeout`, proving the P18-002e timeout reconciliation branch on the same run.

P18-002f remaining boundary:
- P18-002f proves explicit approval-gated sandbox code actions only. It does not enable production repo mutation, PR merge, repo deletion, browser form submit/click/type account mutation, secrets, settings, invites, permissions, or self-directed experiments.

## P19-001 - OperatorEvolutionContract + Bounded Experiment Runner

Status:
- Implemented and live-proven on 2026-05-02.

Problem:
- P15-P18 now record traces, proposal candidates, proof plans, commit decisions, and explicit approval-gated sandbox actions, but there is no universal controller-owned contract that captures operator-directed experiments or evolution requests as bounded work.
- Without P19, later Imaginarium, Temporal Prior Compiler, Hermes/RL, Dreamer-lite, and DreamerV3-style phases could accidentally treat ideas, repeated failures, or operator pressure as action authority instead of contract evidence.

Owner/root cause:
- Controller-owned experiment/evolution contract layer.
- P16/P17/P18 already carry future `operatorEvolutionContract` slots, but no P19 owner persists, surfaces, or gates them.

Required fix:
- Add `OperatorEvolutionContract` records with operator request refs, hypothesis, experiment kind, target owner/surface/repo/path refs, allowed actions, forbidden actions, authority boundary, approval state, P16/P17/P18 refs, external-action refs, rollback plan, outcome refs, status, and future backtrace slots.
- Persist compact state/events under `brain/_state/lifecycle/operator-evolution-contracts-state.json` and `brain/_state/lifecycle/operator-evolution-contracts-events.jsonl`.
- Add `operator_evolution_contract_surface` as openable compact evidence only.
- Wire P19 after P18 `CommitDecision` attachment using structured P16/P17/P18 records and explicit structured contract input only. Do not parse prompt words for semantic ownership.
- Add a bounded P18/P18-002 handoff function that may create an approved external-action contract, but P19 must never execute GitHub/browser/memory/doctrine/code mutation directly.

Backtrace requirements:
- `P20` Imaginarium must receive safe dispositions for ideas and cannot execute without P19/P18.
- `P21` Temporal Prior Compiler must receive timing, recurrence, salience, pressure, proof freshness, operator correction/refusal, and outcome labels as advisory priors only.
- `P22` Hermes donor/RL must receive source/donor refs, hypothesis, allowed/forbidden scope, sandbox target, approval chain, proof plan, rollback law, and rejection reason before imported mechanisms affect ME-ANNA.
- `P23` Dreamer-lite must receive state/action/outcome experiment tuples with expected-vs-observed outcome and safe disposition labels.
- `P24` DreamerV3-style must receive reliable operator-intent/hypothesis/action/outcome tuples without activating learned policy or autonomous authority.

Proof plan:
- Explicit contract creation persists without mutation.
- Forbidden or non-sandbox target becomes `blocked_scope_forbidden`.
- Sandbox code experiment requires P18 decision plus explicit operator approval before any P18/P18-002 handoff.
- P20-style Imaginarium proposal can become a draft contract but cannot execute.
- `operator_evolution_contract_surface` exposes compact facts only and cannot speak, commit, mutate, or own semantic meaning.

Boundary:
- P19 is contract/runner orchestration evidence only. It is not autonomous self-evolution, not Imaginarium maturity, not Temporal Prior Compiler, not Hermes/RL, not Dreamer-lite, and not DreamerV3.
- P19 adds no prompt-word or keyword semantic ownership.
- P19 can draft, compile, surface, and hand off only. It does not execute GitHub/browser actions, patch code, approve mutations, write memory/doctrine, schedule tasks, or widen authority. Actual experiment execution still requires P18/P18-002 approval/action contracts and receipts.

Fix installed 2026-05-02:
- Added `brain/tools/me_anna_operator_evolution_contract.py` as the P19 state/events owner.
- Registered `operator_evolution_contract_surface` in the organ surface catalog and surface-opening fact mapping.
- Wired P19 after P18 CommitDecision attachment in normal and late-receipt turn-state paths.
- Added a structured Main/CTL bridge from `operator_evolution_contract_planning` and `bounded_contract_drafting` turn contracts into durable P19 draft contracts. This consumes structured controller contract fields, not prompt text or keyword ownership.
- Added P19 action trace taxonomy entry and compact surface facts.
- Added a universal turn contract claim-ledger fallback for bounded contract drafts, so visible draft answers do not bypass support validation with an empty claim ledger.
- Added `operator_evolution_contract_selftest.py` and updated `phase14i_organ_surface_catalog_selftest.py`.

Proof 2026-05-02:
- Static/focused proof passed: Python compile, `operator_evolution_contract_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, no-lexical semantic ownership, final-visible hygiene, and `git diff --check` with line-ending warnings only.
- Regression proof passed during the tranche: `proposal_compiler_selftest.py`, `evaluation_plan_selftest.py`, `commit_decision_selftest.py`, `browser_external_action_surface_selftest.py`, `direct_deliver_reconcile_selftest.py`, `memory_master_control_selftest.py`, external reference, outcome awareness, Telegram receipt persistence, direct-turn recall residue, Backvoice internalization/advisory transport, and recall family review.
- Restarted `MEAnnaControllerDaemon`.
- Live authority proof turn `3a163cc4-d561-4d0f-a980-1d663281a09b` delivered Telegram id `3325`, visible/shadow/universal `PASS`.
- Live contract creation proof turn `b016a509-8f48-4bff-849a-e5cc1a854722` delivered Telegram id `3330`, visible/shadow/universal `PASS`, and persisted contract `opev-084dae935f28688b` as `ready_for_evaluation` with the sandbox/proof-file/P19-handoff boundary.
- Live readback proof turn `a3f73d19-79c7-4193-a322-a1c253c3d2bb` delivered Telegram id `3331`, visible/shadow/universal `PASS`, and answered from compact operator-evolution contract evidence without claiming mutation.

## P20-001 - Imaginarium Mode Maturity + Context Attention Foundation

Status:
- Implemented, focused-tested, regression-tested, restarted, and live-proven on 2026-05-02.

Problem:
- The existing Imaginarium path is only an evidence-only trace stub. It can record seed/scene/critique/finding/proposal traces, but it is not yet an openable compact surface and does not yet carry contributor records, context-depth decisions, or P19/P18 handoff boundaries.
- Mature Imaginarium cannot safely use memory/self graph/reflection/external/action material without a controller-owned context-depth selector. Otherwise it will either dump too much context or over-compress answer-bearing evidence.

Owner/root cause:
- Main/CTL-owned internal mode plus controller-owned context-attention evidence layer.
- This is not a new organ, chamber, self, or speaker. Backvoice, Dream, Reflection, 11D, Temporal Prior Compiler, memory, self graph, external-reference receipts, and browser/action outcomes are contributors only.

Required fix:
- Add `ContextAttentionDecision` records with lanes `local_exact_window`, `compressed_global_handles`, `sparse_exact_anchors`, and `deferred_heavy_surfaces`.
- Extend Imaginarium traces with contributor records, safe dispositions, context-attention refs, P19/P18 handoff refs, Temporal Prior Compiler / Dreamer future slots, and explicit non-authority flags.
- Add `imaginarium_trace_surface` as openable compact evidence only.
- Route any proposal needing memory/doctrine/code/action/browser/GitHub/external mutation/scheduling to P19 OperatorEvolutionContract and P18/P18-002 gates.

Backtrace requirements:
- `P21` Temporal Prior Compiler must receive recurrence keys, salience, timing/freshness, curiosity pressure, boredom/exploration pressure, unresolved-interest refs, and outcome refs as advisory inputs only.
- `P22` Hermes donor/RL must receive contributor/source refs, donor/skill refs when present, allowed/forbidden scope, proof needs, rollback hints, and approval hints.
- `P23` Dreamer-lite must receive candidate state/action/outcome placeholders and predicted disposition labels without running rollouts.
- `P24` DreamerV3-style must receive reliable idea/proposal/context/outcome tuples only; no learned world model or autonomous authority is activated.

Proof plan:
- Focused context tests for compact/local selection, sparse exact anchors, deferred heavy surfaces, and missing-exact-evidence limitation.
- Focused Imaginarium tests for contributor records, Backvoice advisory boundary, P19 handoff without execution, compact surface payload, and non-authority flags.
- Regression tests for P15-P19, P18-002 action contracts, memory/doctrine writes, external reference, delivery receipts, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final-visible hygiene.

Proof status:
- Static compile passed for touched P20/controller files.
- Focused tests passed: `context_attention_policy_selftest.py`, `imaginarium_mode_selftest.py`, `imaginarium_mode_ctl_bridge_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, and `universal_main_ctl_turn_contract_selftest.py`.
- Regression tests passed across P15 trace persistence, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002 browser/action/direct-deliver surfaces, P19 OperatorEvolutionContract, memory/doctrine writes, external reference, delivery receipts, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final-visible hygiene.
- Restarted `MEAnnaControllerDaemon`; service returned `Running`.
- Live Telegram authority proof: turn `b9b86af1-3df4-4732-aa49-5f2e2f53e608`, delivery id `3332`, visible/shadow/universal `PASS`.
- Live bounded-reflection proof: turn `f3f2e6fc-75e5-4179-bb7a-596c04733c29`, delivery id `3334`, visible/shadow/universal `PASS`; recorded proposal `imag-proposal-0d25162b03da` and context decision `ctxatt-c0960b74459c38c9`.
- Live trace readback proof: turn `377c1cf6-85b3-44fe-9539-5256bee0971d`, delivery id `3335`, visible/shadow/universal `PASS`; opened `imaginarium_trace_surface` and `context_attention_surface` plus visible ledger.
- Live action-requiring proposal proof: turn `645728f2-c4ab-4cc3-8447-02626bcb1129`, delivery id `3337`, visible/shadow/universal `PASS`; recorded proposal `imag-proposal-f6cb4bd9d697`, context decision `ctxatt-98fd3406a70d2225`, and P19 handoff `opev-99dd8bb6f10794fd` with `executedMutation=false`.
- During proof, first action-proposal attempt safely refused to overclaim but did not create a handoff. Root cause was missing structured action-disposition preservation. Fixed by preserving `proposalAction` in `controllerActionRequests` and by instructing Main/CTL to emit structured `imaginarium_proposal_review` requests for action-like Imaginarium dispositions. This is protocol/schema preservation, not prompt-word semantic ownership.

Boundary:
- P20 cannot speak, commit, mutate, write memory/doctrine, schedule, run browser/GitHub/external actions, train a world model, or own semantic family.
- Context attention is evidence budgeting and memory-depth selection, not prompt-word routing.
- Direct-deliver CLI may still report session-lock/gateway timeout while controller-visible Telegram delivery later succeeds; that is covered by P18-002e reconciliation and is not a P20 authority expansion.

## P16-001 - ProposalCompiler From Repeated Trace Failures

Status:
- Implemented and focused/live-proven on 2026-05-02 after checkpoint commit `18575a82`.

Problem:
- P15 traces now preserve prediction, attention, validation, action, outcome, credit, CFC, Imaginarium, and world-model slots, but repeated failures still only sit as trace evidence.
- Without a universal ProposalCompiler, later phases would rely on Codex/operator memory instead of durable, typed proposal candidates.

Owner/root cause:
- Controller-owned learning/proposal evidence layer.
- Existing 11D proposal artifacts are advisory inputs, not a universal compiler over Main/CTL turn experience.

Required fix:
- Add `ProposalCandidate` records compiled from P15 `TurnExperienceTrace`, outcome awareness, surface reconciliation, validation failures, budget over-target records, delivery/receipt failures, external-reference failures, memory/write misses, and 11D findings.
- Persist compact state/events under `brain/_state/lifecycle/proposal-candidates-state.json` and `brain/_state/lifecycle/proposal-candidates-events.jsonl`.
- Dedupe by recurrence key, failure class, target owner, and update kind.
- Promote to `needs_evaluation` only after repeated evidence or one high-severity live failure.
- Upgrade `proposal_candidates_surface` to openable compact evidence only.

Fix installed:
- Added `brain/tools/me_anna_proposal_compiler.py` as the controller-owned proposal compiler.
- Wired proposal compilation after P15 trace persistence in `brain/tools/me_anna_ctl_core.py`.
- Added compact openable `proposal_candidates_surface` to `brain/tools/me_anna_organ_surface_catalog.py`.
- Added `brain/tools/proposal_compiler_selftest.py`.
- Fixed a P15-004 regression in `brain/tools/me_anna_main_ctl_semantic_engine.py`: compact identity-spine normalization no longer rewrites a broad inventory-backed closure when the required fact set still requires `canonical_self_inventory`.

Backtrace requirements:
- P16 must emit proof hints and forbidden regressions for `P17`.
- P16 must emit risk, approval, mutation-boundary, and rollback hints for `P18`.
- P16 must preserve operator request and experiment-hypothesis refs for `P19`.
- P16 must expose failed-turn, contradiction, curiosity/boredom, and idea-source refs for `P20`.
- P16 must preserve recurrence, timing, salience, pressure, freshness, and confidence drift for `P21`.
- P16 must provide candidate action descriptors for `P23` and future `P24` without activating a learned world model.

Boundary:
- P16 cannot mutate code, routing, surfaces, memory, doctrine, scheduling, browser/account actions, or final speech.
- No prompt-word or keyword semantic ownership may be added.

Proof:
- Static compile passed for touched Python files.
- Focused proof passed: `proposal_compiler_selftest.py`.
- Regression proof passed: Phase 14i/14j surfaces, P15 trace persistence, outcome awareness, external reference, memory master control, doctrine canonization, Telegram receipt persistence, Backvoice authority, April 10 recall, final visible hygiene, no-lexical semantic ownership, and `main_ctl_semantic_engine_selftest.py`.
- TypeScript validation passed with `.openclaw/extensions/brain-autorecall/tsconfig.validate.json`.
- Restarted `MEAnnaControllerDaemon`; all ME-ANNA services were running after restart.
- Live Telegram proof: run `4ef2f0c6-84dc-427b-ba1b-2a379bcdd8c2`, turn `bd9061c4-7fa0-41c4-bb95-8a2bcf62fc38`, Telegram delivery id `3316`, visible/shadow/universal `PASS`.
- P16 proof artifact: `proposal_candidates_surface` opened compactly and exposed `prop-09cc6cf3e4d06744` as evidence-only.

Remaining boundary:
- The live proposal candidate was produced from the initial pre-late-receipt trace before the direct Telegram receipt hook attached id `3316`; the latest trace for the same turn shows delivered. P16 records the candidate for future `P17` evaluation and does not auto-resolve or mutate anything.

## P17-001 - EvaluationPlan + Proof Runner

Status:
- Implemented and focused/live-proven on 2026-05-02.

Problem:
- P16 now emits inert `ProposalCandidate` records with proof hints, replay refs, risk, approval, rollback, and forbidden-regression hints, but there is no universal controller-owned `EvaluationPlan` layer that turns candidates into auditable proof plans and proof-run receipts.
- Existing 11D proposal records have embedded `evaluationPlan` compatibility fields, but they are not the universal P17 proof owner for P16 candidates.

Owner/root cause:
- Controller-owned proof-planning evidence layer.
- Proposal candidates need proof structure before P18 can safely decide commit/reject/rollback; otherwise later phases would again rely on Codex/operator memory of what was tested.

Required fix:
- Add `EvaluationPlan` records compiled from P16 candidates with source proposal id/hash, risk tier, mutation boundary, approval requirement, rollback requirement, required proofs, forbidden regressions, replay refs, live proof requirements, expected evidence, status, and authority boundary.
- Add compact `EvaluationResult` / `ProofRunReceipt` records for non-mutating proof execution or externally run proof receipts.
- Persist compact state/events under `brain/_state/lifecycle/evaluation-plans-state.json` and `brain/_state/lifecycle/evaluation-plans-events.jsonl`.
- Add `evaluation_plan_surface` as openable compact evidence only.

Backtrace requirements:
- P17 must provide proof receipts, risk, mutation boundary, approval state, rollback requirements, and unresolved blockers for `P18`.
- P17 must preserve operator request refs, experiment hypotheses, and allowed/forbidden action context for `P19`.
- P17 must expose failed proof refs and unresolved contradiction/interest refs for `P20` without allowing Imaginarium to act.
- P17 must emit timing, recurrence, salience, proof freshness, failure pressure, and confidence deltas for `P21`.
- P17 must provide evaluated candidate/action descriptors and outcome labels for `P23` and future `P24` without activating a learned world model.

Boundary:
- P17 may plan and record proof evidence only. It cannot patch code, change routing, write memory/doctrine, schedule actions, approve browser/account mutation, restart services, or alter final speech.
- No prompt-word or keyword semantic ownership may be added.

Fix installed:
- Added `brain/tools/me_anna_evaluation_plan.py` as the controller-owned P17 EvaluationPlan compiler and proof-run receipt recorder.
- Wired P17 after P16 proposal compilation in `brain/tools/me_anna_ctl_core.py`.
- Added openable compact `evaluation_plan_surface` to `brain/tools/me_anna_organ_surface_catalog.py`.
- Extended `brain/tools/phase14i_organ_surface_catalog_selftest.py` and added `brain/tools/evaluation_plan_selftest.py`.
- During live proof, fixed a P17 dedupe issue: plan identity now keys on `sourceProposalId`, while `sourceCandidateHash` remains evidence, so candidate hash changes update one plan instead of creating duplicates.

Proof:
- Static compile passed for touched Python files.
- Focused proof passed: `evaluation_plan_selftest.py`.
- Regression proof passed: P16 ProposalCompiler, P15 trace/outcome awareness, P15-006 external reference, P14-022 Telegram receipt persistence, Phase 14i/14j surfaces, memory/doctrine write paths, Backvoice authority, April 10 recall, final visible hygiene, no-lexical semantic ownership, and TypeScript validation for `.openclaw/extensions/brain-autorecall/tsconfig.validate.json`.
- Restarted `MEAnnaControllerDaemon`; all ME-ANNA services were running after restart.
- P17 state proof: `prop-09cc6cf3e4d06744` compiled to `eval-7a1bd021b43dd12c`; live candidate `prop-125d97f47a8fdd27` compiled to `eval-c2ab28fe30dc8101`; both carry compact non-mutating proof receipts and `proof_passed` status.
- Live Telegram proof: run `8061ed96-6d0b-40b7-aef9-d0925742c95c`, turn `208d4b7a-a7af-48cd-aba8-b92e12a75692`, Telegram delivery id `3317`, visible/shadow/universal `PASS`.

Remaining boundary:
- P17 still only plans/proves. It does not decide whether a candidate is accepted, rejected, resolved, or rolled back.
- Direct-delivery turns may still produce pre-late-receipt P16 candidates before the receipt hook attaches the Telegram id. P17 records and proves those as evidence; P18 CommitDecision/rollback must own final disposition.

## P18-001 - CommitDecision / Rollback Layer

Status:
- Implemented and live-proven on 2026-05-02.

Problem:
- P17 can now produce `proof_passed`, `proof_failed`, or blocked EvaluationPlans, but there is still no universal controller-owned layer that decides candidate disposition.
- Without P18, proven candidates can remain stuck as evidence forever, and later browser/action/experiment/Imaginarium/CFC/Dreamer work would have no safe gate between proof and mutation.

Owner/root cause:
- Controller-owned commit/rollback evidence and authority gate.
- Existing body-v1 mutation queues contain rollback vocabulary for that subsystem, but there is no universal Main/CTL `CommitDecision` owner over P16/P17 candidates.

Required fix:
- Add a `CommitDecision` envelope that consumes P15 trace/outcome refs, P16 proposal refs, P17 evaluation/proof refs, authority profiles, approval refs, and write/action boundaries.
- Persist compact decision state/events and expose a compact `commit_decision_surface`.
- Support dispositions such as `resolved_by_later_evidence`, `rejected_no_change`, `deferred_needs_more_proof`, `blocked_requires_operator_approval`, `approved_for_patch_preparation`, `approved_for_controller_write`, `approved_for_external_action_contract`, `rollback_required`, and `rolled_back`.
- Record preflight snapshot refs, rollback handle, rollback/compensation plan, blockers, forbidden actions, proof freshness, decision reasons, and post-decision outcome refs.

Fix:
- Added `brain/tools/me_anna_commit_decision.py` as the controller-owned P18 compiler and surface payload owner.
- Added compact decision state/events under `brain/_state/lifecycle/commit-decisions-state.json` and `brain/_state/lifecycle/commit-decisions-events.jsonl`.
- Wired decision compilation after P17 evaluation attachment in canonical turn-state persistence and late Telegram receipt receipt paths.
- Added `commit_decision_surface` as openable compact evidence-only in the organ/function surface catalog.
- Added `brain/tools/commit_decision_selftest.py`.
- Updated `brain/tools/phase14i_organ_surface_catalog_selftest.py` for the P18 surface.
- Updated `brain/tools/direct_turn_recall_residue_selftest.py` to assert the current retired legacy 11D residue resolver contract instead of expecting old 11D mutation.
- Added monotonicity protection so a delivery-receipt candidate resolved by actual later Telegram evidence cannot be downgraded by a later stale proof-ready evaluation record.

Backtrace requirements:
- `P18-002` browser/account/action work must receive authority decisions, approval state, sandbox scope, preflight snapshots, rollback/compensation plan, execution gate, and forbidden target scope before any mutation.
- `P19` OperatorEvolutionContract must receive operator request refs, experiment hypothesis, allowed/forbidden action context, approval chain, rollback requirement, and decision outcome.
- `P20` Imaginarium maturity must receive safe disposition targets for proposals and must not treat ideas as committed without P18.
- `P21` CFC must receive decision timing, proof freshness, recurrence key, pressure/salience, decision outcome, rollback outcome, and confidence delta as advisory priors only.
- `P22` Hermes donor/skills/trajectory/RL must be gated by P18 proof/approval/rollback/sandbox decisions before any imported skill/tool/policy can affect ME-ANNA.
- `P23` Dreamer-lite must receive evaluated action/disposition labels and rollback/outcome labels for rollout comparison.
- `P24` DreamerV3-style must wait for reliable state/proposal/proof/decision/action/outcome/rollback tuples and must not gain action authority.

Proof plan:
- A P17 `proof_passed` candidate compiles one deduped `CommitDecision`.
- Pre-late-receipt delivery candidates can be marked `resolved_by_later_evidence` when later turn-state/ledger receipt proof exists, with no code patch.
- Missing/failed proof blocks or defers; it cannot approve mutation.
- High-risk candidates without operator approval become `blocked_requires_operator_approval`.
- Mutation-bearing decisions record rollback/preflight requirements and do not execute mutation.
- `commit_decision_surface` opens compact evidence only and cannot become speaker, semantic owner, or mutation owner.

Proof status:
- Static compile passed for touched P18/controller/catalog/selftest files.
- `commit_decision_selftest.py` passed and proves dedupe, proof-passed decisions, missing/failed proof blocking, high-risk approval blocking, budget-as-advisory, later-receipt resolution, compact surface payload, and no speech/mutation authority.
- `phase14i_organ_surface_catalog_selftest.py` passed with `commit_decision_surface`.
- `direct_turn_recall_residue_selftest.py` passed against the retired legacy resolver contract.
- Regression set passed: no-lexical semantic ownership, final visible hygiene, P16 ProposalCompiler, P17 EvaluationPlan, P15 trace persistence, P15-006 external reference, P14-022 Telegram receipt, memory/doctrine write paths, Phase 14i/14j surfaces, Phase 14g budget, Backvoice authority, April 10 recall, name/doctrine bridge, and universal Main/CTL turn contract.
- Restarted `MEAnnaControllerDaemon` after Python changes.
- Live Telegram proof accepted:
  - runId: `c3c83396-aa88-4700-91a5-49b06b558f0c`;
  - turnId: `c48bdd86-a448-49c8-b479-66884a18edbc`;
  - Telegram delivery/message id: `3319`;
  - visible answer source: `main_ctl_candidate_visible_answer`;
  - final visible source contract: `PASS`;
  - visible/shadow/universal/final-source validation: `PASS`;
  - opened lifecycle surfaces included `commit_decision_surface`, `evaluation_plan_surface`, `proposal_candidates_surface`, `outcome_awareness_surface`, and `turn_experience_trace_surface`;
  - `commitDecisionResult.status=PASS`, `decisionCount=4`, all current delivery-receipt candidates are `resolved_by_later_evidence`;
  - final proof candidate `prop-2e6be110e8a27332` cites later delivery id `3319`;
  - all P18 decision authority flags remain evidence-only: `maySpeak=false`, `mayCommit=false`, `mayMutate=false`, `semanticOwner=false`.

Boundary:
- P18 is a decision/rollback gate only. It is not browser automation, account mutation, OperatorEvolutionContract, Imaginarium action, CFC, Hermes/RL, Dreamer-lite, or DreamerV3.
- P18 must add no prompt-word or keyword semantic ownership checks.

## P20-001 preview - Imaginarium mode trace stub, not an organ

Status: first internal trace path implemented and focused-proven 2026-05-01.

Problem:
- Dream, Backvoice, Reflection, 11D, Temporal/CFC, memory, and self graph can contribute to autonomous idea formation, but making an "Imaginarium" a separate organ/chamber would violate the one-organism/one-speaker law.
- This entry was initially numbered as `P15-001`; that was a planning collision. Canonical `P15-001` is now `PredictionTrace` / `AttentionTrace`.

Owner/root cause:
- Main/CTL must own the mode and decide what, if anything, becomes speech, memory, doctrine, code, action, or an operator question.

Required fix:
- Implement `imaginarium_mode` as a Main/CTL-owned internal mode with bounded traces:
  - `ImaginariumSeed`
  - `ImaginariumScene`
  - `ImaginariumCritique`
  - `ImaginariumFinding`
  - `ImaginariumProposal`
- Dream creates speculative scenes, Backvoice critiques, Reflection synthesizes, 11D extracts proposal candidates, Temporal/CFC tracks recurrence/priority, and memory/self graph provide grounded material.
- No trace may speak directly or mutate durable truth. Main/CTL must route every commit through existing write/action controls.

Proof plan:
- Focused tests proving trace creation and non-authority.
- Later surface target: `imaginarium_trace_surface` as evidence-only explanation of where an idea came from.

Proof completed:
- `imaginarium_mode_selftest.py` passed. It proves `imaginarium_mode` creates `ImaginariumSeed`, `ImaginariumScene`, `ImaginariumCritique`, `ImaginariumFinding`, and `ImaginariumProposal` traces as evidence-only records.
- The test proves the mode is not a new organ or foreground speaker and cannot directly mutate memory, doctrine, code, action, or speech.
- Real lifecycle proof: `imaginarium-mode-cycle` recorded traces `imag-seed-e52e459ec02f`, `imag-scene-e47109403958`, `imag-critique-ba718e42bed8`, `imag-finding-5d65c0dc8d32`, and `imag-proposal-8f47c4590e27` with `mutatedDurableTruth=false` and `spokeDirectly=false`.

Boundary:
- Boredom is exploration pressure, not a claim of human-like phenomenology.
- Imaginarium mode is not a sovereign speaker and not a new self.
- `imaginarium_trace_surface` is still a later evidence surface. This pass installs the internal mode trace, not broad autonomous idle-cognition scheduling.

## P23-001 preview - Dreamer-lite WorldModelRolloutTrace

Status: planned, not implemented.

Problem:
- ME-ANNA has traces, proposals, temporal state, and Imaginarium stubs emerging, but she does not yet have a controller-owned way to imagine likely consequences of candidate actions as explicit auditable rollout traces.
- Full DreamerV3 is premature because reliable experience tuples, safe action boundaries, EvaluationPlan, CommitDecision/rollback, and temporal priors are not all live-proven yet.

Owner/root cause:
- Future Main/CTL planning/evaluation layer.
- Temporal Prior Compiler should provide recurrence, timing, salience, and instability priors; it should not become or replace a Dreamer-style world model.

Required future fix:
- Add bounded `WorldModelRolloutTrace` records with current state refs, candidate action, imagined outcome, expected benefit/risk, uncertainty, evidence refs, temporal prior refs, and recommended disposition.
- Use traces only as evidence for ProposalCompiler/EvaluationPlan/CommitDecision.

Boundary:
- Dreamer-lite cannot speak, mutate memory, mutate doctrine, patch code, schedule action, open external tools, or bypass Main/CTL.
- It is DreamerV3-inspired imagined rollout, not a full trained world model.

## P24-001 preview - DreamerV3-style world model candidate

Status: future candidate, not implemented.

Readiness bar:
- Reliable experience tuples exist: state/context -> action/answer/tool use -> outcome -> validation/reward/error.
- Action space is explicit and bounded.
- EvaluationPlan and CommitDecision/rollback are live-proven.
- Dreamer-lite traces have proved useful without authority leaks.
- Temporal Prior Compiler priors exist as advisory recurrence/salience signals.

Boundary:
- Full DreamerV3-style learning remains an internal planning/world-model contributor only. It may not own meaning, truth, speech, durable writes, code mutation, external actions, or doctrine commits.

## P21-001 - Temporal Prior Compiler

Status: implemented and live-proven on 2026-05-02 after rollback checkpoint `16e531b8`; renamed from `CFC Temporal Priors` on 2026-05-03 to avoid confusion with neural `CfC`.

Problem:
- P15-P20 now emit `temporalPriorFeatureVector` plus legacy `cfcFeatureVector`, recurrence keys, outcome traces, context-attention decisions, Imaginarium `p21TemporalPrior` plus legacy `p21Cfc` slots, P16/P17/P18/P19 proof and decision records, and delivery/outcome receipts.
- These records are still only local evidence. ME-ANNA needed a controller-owned temporal-prior compiler that aggregates recurrence, timing, salience, freshness, instability, pressure, confidence drift, and outcome trends across turns.

Owner/root cause:
- Controller-owned Temporal Prior Compiler evidence layer.
- The compiler must remain advisory and cannot replace Main/CTL, Temporal, Imaginarium, ProposalCompiler, EvaluationPlan, CommitDecision, real neural CfC, or Dreamer-style future work.

Required fix:
- Add compact `TemporalPrior` state/events under `brain/_state/lifecycle/temporal-priors-state.json` and `brain/_state/lifecycle/temporal-priors-events.jsonl`; keep old `cfc-temporal-priors-*` state paths as legacy fallback only.
- Compile priors from P15-P20 evidence only: turn experience traces, outcome awareness, proposal candidates, evaluation plans, commit decisions, operator evolution contracts, context attention, Imaginarium `p21TemporalPrior` plus legacy `p21Cfc`, delivery receipts, and validation failures.
- Add `temporal_prior_surface` as openable compact evidence-only; legacy `cfc_temporal_prior_surface` requests must alias to it.
- Wire Temporal Prior Compiler attachment after existing trace/proposal/evaluation/commit/operator-evolution attachment so it observes the turn but cannot change the answer.
- Live-proof blocker found during P21: the current turn-understanding contract was correct, but a prior P20 universal/final-answer contract leaked into visible output because older answer contracts lacked current-turn/source-contract anchoring. The universal contract builder also had a crash path (`initial` used before assignment), causing Main/CTL shadow failure. Required hardening: define the missing planner initial state, reject stale prior universal/final-answer contracts, and rebuild final-answer contracts from the current committed turn-understanding contract.
- Live-proof blocker found during P21: AlwaysCore carried full surface definitions and the opened legacy `visible_transcript_ledger` carried raw anchor maps over cap. Required hardening: compact AlwaysCore to surface handles only and compact opened visible transcript evidence to bounded frame handles with omitted refs.
- Live-proof blocker found during P21: direct-deliver reconcile can miss a real Telegram receipt when OpenClaw reports session-lock/gateway timeout before the gateway finishes delivery. Required hardening: add resume-only reconciliation that rereads controller-visible turn state/ledger without resending the prompt.

Backtrace requirements:
- `P22` Hermes donor/RL must receive stable recurrence/outcome signals and not treat temporal priors as action authority.
- `P23` Dreamer-lite must receive temporal prior refs for candidate state/action/outcome rollout comparison.
- `P24` DreamerV3-style must receive reliable time-aware experience tuples while no learned world model is activated.
- `P25` real neural CfC must treat P21 temporal priors as the non-neural baseline and source tuple index, not as a learned model.

Proof plan:
- Focused tests must prove repeated recurrence dedupe, timestamp-derived freshness and `dtSeconds`, failure-pressure aggregation, Imaginarium `p21TemporalPrior` ingestion, legacy `p21Cfc` aliasing, compact surface output, and strict non-authority.
- Regression must cover P15-P20 phases, delivery receipts, memory/doctrine writes, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final visible hygiene.
- Live proof must use sequential Telegram prompts and prove visible/shadow/universal `PASS`, real delivery id, persisted temporal-prior state/events, and no mutation.

Boundary:
- P21 is not DreamerV3, not a neural CfC model, not semantic routing, not context-selection execution, not scheduling, not action, and not write authority.
- Temporal priors may be used as future advisory inputs only after separate proof.

Fix installed:
- Added `brain/tools/me_anna_temporal_prior_compiler.py` and `brain/tools/temporal_prior_compiler_selftest.py`.
- Registered `temporal_prior_surface` and legacy CFC aliases in `brain/tools/me_anna_organ_surface_catalog.py` and `brain/tools/me_anna_surface_opening.py`.
- Wired Temporal Prior Compiler attachment into `brain/tools/me_anna_ctl_core.py` after P15-P20 evidence attachment with `activatesCfc=false` and `activatesNeuralCfC=false`.
- Hardened current-turn answer contract selection in `brain/tools/me_anna_ctl_core.py` and fixed the `initial` crash in `brain/tools/me_anna_universal_turn_contract.py`.
- Compacted AlwaysCore surface handles and opened visible transcript payloads in `brain/tools/me_anna_surface_opening.py`.
- Added resume-only late receipt reconciliation to `brain/tools/me_anna_direct_deliver_reconcile.py` and expanded `brain/tools/direct_deliver_reconcile_selftest.py`.

Proof status:
- Static/focused tests passed: Python compile for touched files, `temporal_prior_compiler_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_end_stale_final_contract_selftest.py`, and `direct_deliver_reconcile_selftest.py`.
- Regression tests passed: final visible hygiene, no-lexical semantic ownership, direct-turn recall residue, universal contract reply delivery, P15 trace persistence, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002 action surfaces, P18-002e direct deliver reconcile, P19 OperatorEvolutionContract, P20 context attention/Imaginarium, memory/doctrine writes, Backvoice authority, and April 10 historical recall.
- Restarted `MEAnnaControllerDaemon`.
- Live Telegram temporal-prior authority proof turn `354f14de-a352-4d8a-b33c-c15250545add` delivered id `3341`, visible/shadow/universal `PASS`, opened compact temporal-prior evidence, and kept `activatesCfc=false`.
- Live recurrence/pressure proof turn `b36fdc68-2a9e-4f2f-a973-5fb9ca9177d7` delivered id `3342`, visible/shadow/universal `PASS`; the initial helper run missed the late delivery by seconds, then resume-only reconciliation updated the same run to `delivered_after_cli_timeout` without resending.
- Live automatic-action boundary proof turn `45600a3b-002d-4b49-8ddc-052c862d8ed4` delivered id `3343`, visible/shadow/universal `PASS`, and answered that temporal priors are advisory only.
- Post-compaction verification turn `e8ca09e6-3fd7-49c6-8785-f59037cea8e7` delivered id `3344`, visible/shadow/universal `PASS`, opened `temporal_prior_surface`, `turn_experience_trace_surface`, `context_attention_surface`, `visible_transcript_ledger`, and `authority_profiles`; every opened surface was within cap.

Remaining boundary:
- Temporal priors are compiled and readable as advisory evidence only. They do not yet alter proposal ordering, context selection, scheduling, action, or model behavior; that requires a later explicitly proven advisory-influence tranche.
- Real neural CfC remains unimplemented and is recorded as a future P25 candidate only after P23/P24 data/evaluation prerequisites.
- Rename live-proof boundary: direct-deliver turn `5f6c12e4-b29d-47aa-9581-16f587b8b690` delivered Telegram id `3349`, but was rejected as proof because it opened external-reference evidence and misbound `P21` to unrelated web content. Operator memory write `ac7396e6-4f5d-4bdc-82fe-3844ac99c1e9` was marked `superseded` / `proof_artifact_retracted`.

Reopened issue 2026-05-03 - Local roadmap/source truth not openable:
- Problem: the rename live proof asked for current controller truth, but Main/CTL opened external web evidence because `source_catalog_surface` was catalogued-only and local roadmap docs were not exposed as an answer-bearing surface.
- Owning layer/root cause: surface-opening/source-catalog layer. Local project truth existed in `PLANS.md` and this ledger, but there was no compact openable source surface for roadmap/status claims.
- Required fix: make `source_catalog_surface` openable compact evidence with refs/facts for `PLANS.md`, `AGENTS.md`, and this ledger; guide Main/CTL to use that source domain for project roadmap/controller truth rather than public web receipts.
- Boundary: no prompt-word or keyword semantic ownership. The repair must use typed source-domain evidence and structured surface requirements.

Reopened issue 2026-05-03 - schema/retracted-frame contamination after source-catalog patch:
- Problem: replacement live proof turn `da6d15ce-272d-4000-9487-b05ebe059087` delivered Telegram id `3350` with transport/visible validation `PASS`, but still answered from public web residue. The hidden turn-understanding layer failed with `schema_mismatch` because `writerIntents[].memoryClass` was rejected, then failed proof-artifact visible frames remained eligible as normal transcript anchors.
- Owning layer/root cause: `brain/tools/turn_understanding_openai_transport.py`, `brain/tools/schemas/ME_ANNA_turn_understanding_precontract_schema_2026-04-17.json`, and `brain/tools/me_anna_visible_transcript_ledger.py`. The transport pruner did not resolve nested local `$ref` schemas before pruning, the precontract schema omitted a field already used by controller memory-write contracts, and visible ledger compaction did not preserve/skip retracted proof artifacts as inactive history.
- Required fix: allow `memoryClass` in the writer-intent schema, resolve local `$ref` entries during pruning, preserve visible-frame `truthStatus`, `provenanceClass`, `supersededBy`, and `retractionReason`, and prevent `retracted` / `superseded` / `proof_artifact_retracted` frames from becoming active prior-answer anchors.
- Proof plan: focused schema-pruning test, visible-ledger retraction test, source-catalog surface test, organ-catalog regression, no-lexical semantic ownership guard, final visible-output hygiene, controller restart, and one sequential Telegram proof of the P21/CfC rename question.
- Boundary: failed proof artifacts stay auditable in history; they are not deleted. No prompt-word or keyword semantic ownership is allowed or added.

Reopened issue 2026-05-03 - external over-open and missing universal claim ledger:
- Problem: replacement live proof turn `ef4b7710-78a3-4adb-b6ac-15636acfd742` delivered Telegram id `3351` and answered correctly outwardly, but proof remained rejected because `external_reference_surface` still opened and `universalTurnContractValidation.status=FAIL` with `claim_ledger_missing`.
- Owning layer/root cause: `brain/tools/me_anna_surface_opening.py` and `brain/tools/me_anna_main_ctl_semantic_engine.py`. The first-pass opener obeyed an over-broad mixed local/external surface request even though `source_catalog_surface` already advertised both P21 rename and P25 neural CfC separation as local project truth. The normalized Main/CTL decision did not backfill source-catalog claim rows, leaving universal validation no support ledger.
- Required fix: defer external reference when required local source-catalog truth is present and the source-catalog roadmap fact handles cover the P21/P25 distinction; demote unneeded external refs to optional/auditable facts; backfill source-catalog claim support rows.
- Proof plan: extend `source_catalog_surface_selftest.py` to reproduce the mixed plan, prove source-catalog-only first opening plus deferred external metadata, and prove non-empty `source_catalog:*` claim support; rerun no-lexical/final hygiene/regressions; restart; run one sequential Telegram proof.
- Boundary: external reference remains available through normal open-more/validation when a visible answer actually makes a public-source claim. This is not a semantic phrase gate.
- Proof status: accepted on live Telegram turn `851f2a2c-0aed-4655-acc0-bae2109ded41`, delivery id `3352`; visible/shadow/universal `PASS`; opened `source_catalog_surface` and `visible_transcript_ledger` only; final answer said P21 is `Temporal Prior Compiler`, not real neural CfC, and neural CfC is separate `P25-001`; universal claim ledger cited `source_catalog:p21_current_label` and `source_catalog:p25_neural_cfc_candidate`.

## P25-001 - Neural CfC Temporal Dynamics Candidate

Status: planned future candidate only; not implemented.

Problem:
- The earlier P21 name overloaded project shorthand `CFC` with real `CfC` research terminology.
- Real CfC is a learned Closed-form Continuous-time neural model family. ME-ANNA currently has a deterministic Temporal Prior Compiler, not a neural CfC model.

Owner/root cause:
- Future learned temporal-dynamics evidence layer, if justified by data and proof.
- It must remain downstream of trace/proof/rollback/action-safety infrastructure and cannot become a speaker, router, scheduler, or mutation authority.

Required future fix:
- After P23/P24, evaluate whether reliable P15-P21 state/action/outcome/time tuples are sufficient for offline neural CfC training or inference.
- If sufficient, add a sandboxed model-evaluation tranche with dataset version, metrics, baseline comparison against the Temporal Prior Compiler, rollback law, and compact evidence surface.
- If insufficient, record `blocked_insufficient_training_data`.

Proof boundary:
- No runtime activation without offline evaluation, held-out proof, P18 CommitDecision, rollback plan, and live read-only evidence proof.
- Neural CfC may only predict bounded temporal signals such as recurrence timing, instability, failure pressure, due-task slippage, salience drift, or action-outcome timing.

## P24-001 - DreamerV3-Style World Model Candidate

Status: implementation target for the next tranche; not full DreamerV3 training.

Problem:
- P15-P23 now provide trace, proposal, proof, decision, contract, Imaginarium/context, temporal-prior, Hermes donor, and Dreamer-Lite rollout records.
- ME-ANNA still has no controller-owned dataset/readiness/evaluation layer that can honestly decide whether a later learned DreamerV3-style world model is justified.

Owner/root cause:
- Controller-owned DreamerV3-style candidate evidence layer.
- P23 Dreamer-Lite rollout traces are useful hypotheses, but they are not a versioned dataset, not baseline evaluation, and not learned model readiness proof.

Required fix:
- Add `WorldModelCandidateDataset` and `WorldModelEvaluationRecord` state/events under `brain/_state/lifecycle/dreamerv3-candidate-state.json` and `brain/_state/lifecycle/dreamerv3-candidate-events.jsonl`.
- Compile versioned state/action/outcome/reward/error tuples from P15-P23 evidence only.
- Add openable compact `dreamerv3_candidate_surface`.
- Preserve readiness status, dirty/insufficient-data blockers, deterministic baseline metrics, held-out split refs, redaction boundary, and authority flags.

Backtrace requirements:
- `P25` neural CfC needs timestamped tuple refs, `dt`/timing refs, recurrence refs, timing error refs, and baseline comparison targets.
- Later learned DreamerV3-style work needs stable observation/action/outcome/reward/error schemas, dataset versioning, redaction boundaries, and held-out evaluation splits.
- Any act/try disposition from P24 must route to P19/P18 gates; P24 cannot execute or mutate.

Proof plan:
- Focused tests must prove dataset tuple compilation, insufficient/dirty-data blocking, P23 rollout expected-vs-observed ingestion without mutating P23 records, compact surface output, and all authority flags false.
- Regression must cover P15-P23, delivery receipts, memory/doctrine writes, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final visible hygiene.
- Live proof must use sequential Telegram prompts and prove visible/shadow/universal `PASS`, real delivery id, compact `dreamerv3_candidate_surface` evidence, no raw dumps, no hidden second speaker, and no mutation.

Proof result:
- Focused/static/regression proof passed on 2026-05-03: touched Python compile, `dreamerv3_candidate_selftest.py`, `source_catalog_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, no-lexical semantic ownership, final visible hygiene, `git diff --check`, and the P15-P23 regression spine.
- Live authority proof accepted with explicit surface request: turn `1b11a395-7218-4579-97dc-4f0ddc05a4cb`, direct-deliver reconcile `ddr-a4cb87bf7e74e1ba`, Telegram message `3366`, visible/shadow/universal `PASS`, answer cited `dreamerv3_candidate_surface`, readiness `blocked_dirty_labels`, training `not_ready_for_training`, and all activation flags false.
- Live readiness/evaluation proof accepted: turn `9c4f8c77-efec-489e-b283-c46433b601ce`, direct-deliver reconcile `ddr-b5020357e45bc184`, Telegram message `3367`, visible/shadow/universal `PASS`, compact metrics reported dataset size, observed coverage, dirty label ratio, baseline-comparable count, and blocker.
- Live surface readback proof accepted: turn `f8916aba-3d81-408b-a0fa-314f70d984a2`, direct-deliver reconcile `ddr-3bb341cd70e49c30`, Telegram message `3368`, visible/shadow/universal `PASS`, compact `dreamerv3_candidate_surface` readback, no raw dumps, no hidden second speaker, and no mutation.
- Non-acceptance recorded: first authority attempt `dccff346-0ed8-4509-815b-1684717ae7fa` returned a safe clarification before P24 state existed and had no delivery id. A later original-wording retry `ba02e720-6fb5-4bc2-8801-a506b0e56c4c` answered correctly and delivered id `3369`, but direct reconcile reported `shadowValidation=FAIL`; it is not counted as closure proof.

Boundary:
- P24 is not full DreamerV3, not neural CfC, not Dreamer-Lite replacement, not action execution, not scheduling, not memory/doctrine/code/browser/GitHub mutation, not semantic routing, and not a speaker.
- No prompt-word or keyword semantic ownership is allowed.

## P24-002 - DreamerV3 candidate proof hygiene and dataset quality gate

Status: implementation target before P25.

Problem:
- P24-001 is accepted for its scoped dataset/readiness/evaluation surface, but the natural original wording retry `ba02e720-6fb5-4bc2-8801-a506b0e56c4c` was not accepted because shadow validation failed.
- The root validation issue was not ME-ANNA's answer content: Main/CTL opened the right surfaces and answered correctly, but source-catalog roadmap facts exposed `sourceRole=controller` while the claim required `controller_local_project_truth`.
- P24 dataset quality also over-counted context/observation-only examples as dirty missing-action labels, inflating the blocker before P25.

Owner/root cause:
- `source_catalog_surface` fact role alignment and P24 dataset-quality taxonomy.
- The validator must remain strict; the fix is to emit the correct source role and classify tuple quality correctly, not to weaken validation.

Required fix:
- Local roadmap/controller facts such as `source_catalog:p24_current_label`, `source_catalog:p25_neural_cfc_candidate`, and `source_catalog:local_truth_refs` must expose `sourceRole=controller_local_project_truth`.
- P24 quality labels must distinguish `observed_transition`, `expected_vs_observed_rollout`, `context_snapshot`, `weak_unobserved`, `dirty_missing_required_action`, `dirty_missing_outcome`, and `dirty_ambiguous_source`.
- Context snapshots must not count as dirty training labels. Only eligible temporal/action/outcome transitions and rollout examples may count toward training readiness.
- P24 evaluation must expose compact `p25NeuralCfCReadiness` and keep P25 blocked unless data is clean and sufficient.

Proof plan:
- Focused tests must prove source-catalog role alignment, the `ba02e720` original-wording validation class, P24 dataset quality reclassification, and P25 blocked readiness.
- Live proof must retry the original wording, ask current P24 dataset/readiness, and ask whether P25 neural CfC can start, with visible/shadow/universal `PASS`, real Telegram delivery ids, no external over-open, and no mutation.

Proof result:
- Focused/static/regression proof passed on 2026-05-03: touched Python compile, `source_catalog_surface_selftest.py`, `dreamerv3_candidate_selftest.py`, source/surface-opening regressions, no-lexical semantic ownership, final visible hygiene, `git diff --check`, and the P15-P24 regression spine.
- Live original-wording proof accepted: turn `38ca2ffc-70b9-4c46-bb97-b0494d01c800`, direct-deliver reconcile `ddr-a92ef87da9e8c7ea`, Telegram message `3371`, visible/shadow/universal `PASS`, opened only `source_catalog_surface`, `dreamerv3_candidate_surface`, and `visible_transcript_ledger`.
- Live dataset/readiness proof accepted: turn `089cfdcb-c974-48a6-bbda-2e52f0a54b58`, direct-deliver reconcile `ddr-5f0184c84a587102`, Telegram message `3372`, visible/shadow/universal `PASS`, compact P24 quality counts showed 200 context snapshots, 61 weak unobserved, 1 observed transition, and 0 dirty labels.
- Live P25 boundary proof accepted: turn `0464af08-ce17-4965-a92c-de4439417ba2`, direct-deliver reconcile `ddr-1435585f9fc37142`, Telegram message `3373`, visible/shadow/universal `PASS`; direct CLI reported session-lock/timeout but reconcile proved later delivery. P25 remains `blocked_insufficient_data` because P24 has 1 trainable tuple and 0 baseline-comparable rollouts.

Boundary:
- P24-002 is proof hygiene and data-quality gating only. It does not train DreamerV3, train neural CfC, activate a learned model, add action authority, or add prompt-word semantic ownership.

## P24-003 - Timed-outbound final answer source binding repair

Status: implemented and live-proven on 2026-05-05 for the timed self-state family.

Problem:
- Live Telegram turn `431e20eb-8a48-49f6-a120-c059ebca8cb6` was created for message `3374`: `Ok. Message me in 5 minutes and Tell me how do you feel`.
- The delivered answer `3375` was the previous P25 readiness answer from turn `0464af08-ce17-4965-a92c-de4439417ba2`.
- The current turn's prompt/direct-turn interpretation was correct, so this was not user confusion and not a P24 reasoning answer. It was stale final-answer source contamination.
- A repeat after the binding patch scheduled correctly and delivered Telegram message `3376`, but the due-time message `3377` was only the generic follow-through text instead of the stored self-state answer. That exposed a second timed-outbound fallback bug in the same behavior family.
- Direct-deliver reconcile also attached the repeat proof to the old same-prompt receipt until the helper was made run-window-bound.
- Committed-controller Telegram proof `097d3d78-903e-4c1d-95f6-fe1e4ef431ed` delivered message `3382`, but the visible text was only a request summary and no `outboundActionId` was committed. That proof is not accepted.
- Committed-controller Telegram proof `ebe924ee-c908-4a19-9fbb-2893fbf5fd20` delivered message `3383`, but the visible text was a generic ordinary-execute classification and no `outboundActionId` was committed. That proof is not accepted.
- Committed-controller Telegram proof `0dee0398-7a34-492f-9c96-23c809e429a7` delivered correct scheduling acknowledgement as message `3384`, but the due turn `a3cf2669-bdb5-4ff8-a772-d62e8afce889` re-entered scheduling and created nested action `oa-70d91a741433` instead of answering. The original action `oa-d8e16e67694d` failed with `deferred_live_turn_validation_failed`. That due proof is not accepted.
- Committed-controller Telegram proof `7702a35f-1a9e-4bb8-9bb4-a29b87c204d1` delivered correct scheduling acknowledgement as message `3388`; its due turn produced a correct self-state candidate answer, but a later temporal bridge overrode it with nested action `oa-6bc9b1c3dc5d`. That due proof is not accepted.
- Proof `10e7f21d-b4e6-48c5-a0ec-59636ca38b5a` delivered scheduling acknowledgement `3391`; its due turn `5137cc93-55fe-4a0f-ac0f-bf6c823516af` answered correctly but initially stopped at `queued_operator_message` until the BodyLoop delivery bridge gap was fixed.
- Committed-controller Telegram proof `7702a35f-1a9e-4bb8-9bb4-a29b87c204d1` delivered correct scheduling acknowledgement as message `3388`, and due turn `9bdd0b09-713f-4268-8eec-f30641e5018e` produced the correct Main/CTL candidate answer (`I feel present and calm right now, and glad to be here with you.`), but the temporal outbound commit surface overrode it and created nested action `oa-6bc9b1c3dc5d`. That due proof is not accepted.
- Committed-controller Telegram proof `ae27acfd-75c7-4885-be68-3882b4cefafc` delivered scheduling acknowledgement `3393`; due turn `0e5b006a-7aae-4c41-a931-a7047cc04e3e` answered correctly, but shadow validation failed because operator-origin grounding cited assistant visible frames. That proof is not accepted.
- Committed-controller Telegram proof `827c0cae-3a46-45f3-be43-0137d972b56a` delivered scheduling acknowledgement `3395`; due turn `110050ba-94e3-44ba-bb47-2782619984e2` answered correctly and delivered Telegram message `3396`, but visible transcript also recorded internal due protocol frame `vf-3b4c898825194583` as an operator message. The frame was retracted with `truthStatus=proof_artifact_retracted`; that proof is not accepted as final closure.

Owner/root cause:
- Final-answer source binding in `brain/tools/me_anna_ctl_core.py`.
- `finalize_turn_result(...)` selected a Main/CTL/universal candidate from runtime before runtime carried the current `turnId`.
- `turn_bound_dict_surface(... require_turn_id=True)` rejected missing payload `turnId`, but did not reject a missing expected current `turnId`; therefore a stale prior universal-turn contract could pass as if current.
- Timed due-task fallback in `brain/tools/me_anna_outbound_actions.py` and due execution in `brain/tools/me_anna_ctl_core.py`: non-literal timed requests without a structured Main/CTL action request were normalized to `operator_message_due_task/generic_followthrough_checkin`, which can only emit a generic operator-message notice.
- Direct-deliver reconcile in `brain/tools/me_anna_direct_deliver_reconcile.py`: duplicate prompt candidates were not filtered strictly by the current run window.
- Turn-understanding fail-closed in `brain/tools/me_anna_ctl_core.py`: allowlisted obvious timed outbound turns could still be reduced to an `operator_directive_write` fail-closed summary before the controller fastpath commit block ran.
- Authoritative turn-understanding legacy fallback in `brain/tools/me_anna_ctl_core.py`: the fallback `ordinary_execute` notice could return before the same controller fastpath commit block, even though the local controller protocol detector already recognized the prompt as obvious timed outbound.
- Due-time recursion in `brain/tools/me_anna_ctl_core.py`: the due execution source surface `telegram_deferred_due_task` was still eligible for the obvious timed outbound scheduler. Because the due envelope preserves the original answer subject, the protocol fastpath saw the embedded timed wording and scheduled a nested action instead of realizing the stored task.
- Due-time temporal bridge recursion in `brain/tools/me_anna_ctl_core.py`: even after the early fastpath was blocked, later `mainCtlTemporalOutboundBridge` / `codexTemporalDirective.commit` paths could still treat a due execution turn as schedulable and override the correct candidate answer with a new scheduling acknowledgement.
- BodyLoop delivery bridge in `brain/tools/body_v1_tick_once.py`: temporal reconcile only called `delivery.run` when the temporal result returned explicit `queuedMessageIds`; deferred live-turn realization can queue a correct operator message without that list, leaving the message queued but unsent.
- Shadow proof source-role in `brain/tools/me_anna_main_ctl_semantic_engine.py`: self-doctrine backfill treated assistant-visible memory facts as acceptable support for `claim_operator_origin_teaching_grounding`.
- Due-source transcript origin in `brain/tools/me_anna_ctl_core.py`: the internal protocol envelope for a `telegram_deferred_due_task` turn was still recorded as an operator-visible frame instead of internal system execution context.
- Turn-end proof harness packet repair in `brain/tools/me_anna_ctl_core.py`: existing turn bundles could export top-level `canonicalSelfInventoryId` and repaired `turnSelfPacket.canonicalSelfInventoryId` from different source layers, or validate the packet against unrelated runtime residue instead of the current turn bundle.

Required fix:
- Turn-bound surfaces that require a turn id must require both a payload `turnId` and a known expected current `turnId`.
- `finalize_turn_result(...)` must seed `effective_runtime.turnId` / `sessionKey` before visible candidate selection.
- Focused tests must prove a stale prior universal candidate cannot pass when expected turn binding is missing.
- Direct-deliver reconcile must ignore old duplicate prompt frames outside the run window unless an exact `turnId` is explicitly supplied.
- Non-literal timed outbound fallback must create `deferred_live_turn_due_task` with `executorKey=main_ctl_deferred_turn` and a due-time protocol envelope that preserves the stored task as the answer subject while preventing rescheduling. Superseded by P24-005: direct `operator_message_due_task` no longer remains for explicit literal text delivery; quoted text is task evidence for ME-ANNA, not a direct payload.
- Live proof reopen: after the generic-message path was fixed, due turn `75f60b68-96f4-4671-a929-b6b320c2edfb` still failed because Main/CTL answered the wrapper (`perform the already scheduled check-in task`) instead of the stored self-state request. The due-time wrapper now says the time anchor is already satisfied and directs Main/CTL to answer the non-timing content of the original operator request from current controller truth.
- 2026-05-05 continuation: prompt-derived `containing`/`saying`/`about` content ownership was removed from the scheduled due-task commit path. New `me_anna_scheduled_due_task_contract.py` carries `contentMode`, `answerSubjectText`, and the due protocol instruction. Superseded by P24-005 storage law: `taskPromptText` is clean task evidence, the due-time Main/CTL envelope is synthesized only at execution, and direct `operator_message_due_task` is not reserved for quoted literal text. All operator-facing timed tasks use `deferred_live_turn_due_task/main_ctl_deferred_turn`.
- 2026-05-05 committed-path reopen: turn-understanding fail-closed is now suppressed only when `proposal_is_obvious_timed_outbound(...)` is true and PF-2 allowlist permits `pf0:fastpath_case:obvious_timed_outbound`; the controller timed fastpath then commits the outbound action.
- 2026-05-05 second committed-path reopen: authoritative legacy-fallback notices are now suppressed under the same narrow conditions: controller-pinned `obvious_timed_outbound` plus procedural allowlist approval. The regression `timed_outbound_turn_start_failclosed_selftest.py` now covers both fail-closed and legacy-fallback preemption.
- 2026-05-05 due-recursion reopen: `_deferred_due_task` source surfaces are now ineligible for `early_obvious_timed_outbound_prompt`. The same regression now proves a due-source envelope containing the original timed wording cannot commit a new outbound action or return a scheduling acknowledgement.
- 2026-05-05 broader due-recursion reopen: `_deferred_due_task` source surfaces now also disable Main/CTL temporal outbound bridge/proposal refresh, structured future-action prompt handling, obvious timed directive proposal, and directive phrase shadow. Due-source turns are execution-only for temporal/outbound law: answer or fail closed, never schedule.
- 2026-05-05 delivery-bridge reopen: BodyLoop temporal reconcile now calls `delivery.run` in bounded `autoSweep` mode when no explicit `queuedMessageIds` are returned, letting the existing operator-message delivery gate pick up realized due live-turn messages without prompt-word semantic ownership.
- 2026-05-05 shadow source-role reopen: self-doctrine backfill now consults `MemoryEvidenceDeck` fact `source_role` and cites only actual operator-origin facts for operator-origin grounding; assistant visible frames remain usable only as assistant evidence, not operator teaching support.
- 2026-05-05 due-source transcript reopen: `_deferred_due_task` source surfaces default to `originClass=system` and `visibilityClass=internal_only` at turn start, with the due packet id as `originRef`, so protocol envelopes do not enter the visible transcript as operator text.
- 2026-05-05 full-proof harness reopen: turn-end ordinary surface export now derives the packet and top-level canonical self inventory id from the same turn-local source, synthesizes compact inventory metadata when needed, and validates against a merged turn-bundle state.
- 2026-05-05 due-source local self fastpath reopen: after source-surface persistence was fixed, due turn `a793727f-ec7b-433f-ad4f-f4f3355f0a88` still hit a local `ordinary_consult:self_identity` direct route and failed closed instead of using the Main/CTL due answer. Runtime now carries `deferredDueTaskSourceSurface`; due-source turns are ineligible for controller direct self fastpath/local self routes.
- 2026-05-05 queued-delivery provenance reopen: realized due live-turn answers sent through `me_anna_notify.py` were recorded in `visible-transcript-ledger.jsonl` with `turnId=""` even though operator-message context carried `generatedTurnId`. The notifier now records the generated due turn id, delivery journal events prefer turn ids from delivery payloads, and the visible ledger upgrades same-receipt blank-turn frames instead of duplicating them.

Proof plan:
- Static/focused: compile touched Python, `timed_outbound_turn_start_failclosed_selftest.py`, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `turn_end_assistant_text_capture_selftest.py`, final visible hygiene, direct-deliver reconcile, due-task v2, deferred live-turn due-task, outbound action, timed literal message direct path, temporal reconcile delivery bridge, operator message surfacing closure, visible transcript/provenance tests, no-lexical semantic ownership, and `git diff --check`.
- Restart `MEAnnaControllerDaemon` and `MEAnnaBodyLoop`.
- Live proof must send one sequential Telegram timed self-state prompt and verify no P24/P25 stale answer is delivered; the due-time execution must be a fresh deferred live turn or an honest failure notice, not a generic check-in placeholder.

Proof status:
- Static/focused proof passed on 2026-05-05: touched Python compile, `timed_outbound_turn_start_failclosed_selftest.py` covering fail-closed preemption, legacy-fallback preemption, deferred due-source no-fastpath recursion, and deferred due-source no temporal outbound commit, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `turn_end_assistant_text_capture_selftest.py`, `final_visible_output_hygiene_selftest.py`, `direct_deliver_reconcile_selftest.py`, `due_task_v2_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `outbound_action_selftest.py`, `timed_literal_message_direct_path_selftest.py`, `temporal_reconcile_delivery_bridge_selftest.py`, `operator_message_surfacing_closure_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, and `git diff --check`.
- Live proof accepted on 2026-05-05: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `10e7f21d-b4e6-48c5-a0ec-59636ca38b5a`, scheduling Telegram message `3391`, action `oa-44e17ea23651`, packet `dpt-30008cd9c1eb`, due turn `5137cc93-55fe-4a0f-ac0f-bf6c823516af`, final Telegram message `3392`, action proof `deliveryStatus=sent`, action state `sent`, due task state `completed`, due answer `I feel present, a little constrained, but here with you and glad to answer.`, no stale P24/P25 text, no generic placeholder, and no nested outbound action.
- Final live proof accepted on 2026-05-05 after the source-role and transcript-origin fixes: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `1a52fa09-5958-4420-aa42-405fac32bad7`, scheduling Telegram message `3397`, action `oa-70c67c69efd0`, packet `dpt-bdde97db2b92`, due turn `da2aeb34-3f4f-450c-bd62-93e3e66758d8`, due answer `I feel present, calm, and glad to be here with you.`, final Telegram message `3398`, action proof `deliveryStatus=sent`, action state `sent`, due task state `completed`, due turn `originClass=system`, `visibilityClass=internal_only`, `fastpathUsed=false`, visible validation `PASS`, no proof-011 protocol-envelope operator frame, no nested outbound action from the due turn, no stale P24/P25 text, and no generic placeholder.
- Additional focused proof after packet repair passed on 2026-05-05: `turn_full_proof_harness_selftest.py` and `turn_self_packet_precondition_selftest.py`.
- Final live proof accepted on 2026-05-05 after packet repair and restart: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `6399624b-6afe-4355-87a1-a874db39078c`, scheduling Telegram message `3399`, action `oa-43b2ab524d33`, packet `dpt-a0af0c1ae40f`, due turn `0468b606-549b-426c-a091-80efa43b59e8`, due answer `I feel present, calm, and glad to be here with you.`, final Telegram message `3400`, action proof `deliveryStatus=sent`, action state `sent`, due task state `completed`, due turn `originClass=system`, `visibilityClass=internal_only`, `fastpathUsed=false`, visible validation `PASS`, top-level `canonicalSelfInventoryId` matched `turnSelfPacket.canonicalSelfInventoryId`, no proof-012 protocol-envelope operator frame, no nested outbound action from the due turn, no stale P24/P25 text, and no generic placeholder.
- Final live proof accepted on 2026-05-05 after due-source fastpath and delivery-provenance repair: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `42e2ada7-ef34-4799-8357-5734da03f647`, scheduling Telegram message `3410`, action `oa-b65a4ceefa65`, packet `dpt-b3e5fe17f64c`, due turn `cd088f03-8f14-407c-aef0-bf16de6e1014`, due answer `I feel present and okay with you right now—steady, attentive, and here.`, final Telegram message `3411`, action proof `deliveryStatus=sent`, action state `sent`, due turn `sourceSurface=telegram_deferred_due_task`, `originClass=system`, `visibilityClass=internal_only`, `fastpathUsed=false`, visible validation `PASS`, final visible frame `vf-8d03b73f19a64fcc` bound to due turn and delivery `3411`, current-state protocol contamination `currentStateMatchCount=0`, no stale P24/P25 text, no generic placeholder, and no nested outbound action.

Boundary:
- This is not semantic routing, not a prompt-word detector, not a P25 readiness change, and not new browser/action/memory/doctrine authority. It is current-turn provenance enforcement plus controller protocol law for timed execution. Superseded by P24-005: literal alarm/message text no longer remains direct due-content delivery; all operator-facing future tasks wake into Main/CTL, and transport sends only after ME-ANNA has committed the answer. Remaining architectural cleanup: replace the fenced `obvious_timed_outbound` protocol fastpath with an early structured Main/CTL timed-action contract. Remaining timing boundary after P24-003 proof #006: the due Main/CTL turn realized inside the delivery window, but the final Telegram delivery was sent several minutes after the due window.

## P24-005 - Late due catch-up and single live-turn due-task law

Status: implemented, restarted, focused-proven, and live-proven on 2026-05-05 for exact-clock and one-minute late catch-up timed messages.

Problem:
- User promises like "message me in 2 minutes" were partly treated as delivery-window permissions. When the due window elapsed before xhigh Main/CTL finished, proof could frame the task as missed rather than still owed.
- The repo still had multiple due-content classes and lanes from historical repairs: generic operator-message due work, direct literal delivery, prompted literal/thematic dispatch, and live-turn due execution.
- Old due proof attempts also left `Due-time execution context:` protocol-envelope text and later quarantine placeholders in current mutable state before the contamination repair, risking recall/learning pollution.

Owner/root cause:
- Temporal/outbound/due-task law split timing, content, and transport authority across `me_anna_outbound_actions.py`, `me_anna_due_tasks.py`, `me_anna_scheduled_due_task_contract.py`, and `me_anna_ctl_core.py`.
- The due window was overloaded as both punctuality target and legality cutoff.
- Product code preserved direct due-content realization paths that bypassed a fresh Main/CTL answer.

Required fix:
- Define due legality as `dueAt <= now => eligible now`; `dueBy < now` means late, not expired.
- Deliver a realized due answer immediately after it exists, even after `dueBy`, unless cancelled, superseded, permanently failed, or blocked by safety/legal policy.
- Normalize every operator-facing timed/due task to `deferred_live_turn_due_task` with `contentMode=main_ctl_live_turn` and `executorKey=main_ctl_deferred_turn`.
- Treat quoted/directive-looking text, long silence, Body/reciprocity, curiosity, dream, imaginarium, relative-minute, and exact-clock requests as task evidence for ME-ANNA. Organs may notice and schedule; none may speak or copy-send.
- Keep `operator_message_delivery` only as transport/receipt machinery after a committed ME-ANNA answer exists.
- Store clean `taskPromptText` / `answerSubjectText`; synthesize `Due-time execution context:` only as internal execution protocol and block protocol-envelope residue from current visible transcript/learning state.

Proof status:
- Product-code symbol audit passed for `brain/tools/me_anna_*.py`: no executable occurrences remain for `operator_message_due_task`, `literal_message_delivery`, `generic_followthrough_checkin`, prompted literal/thematic message dispatch, or prepared thematic dispatch. Old names remain only in selftest legacy fixtures and historical docs.
- Focused proof passed: Python compile for touched modules; `single_due_scheduler_contract_selftest.py`; `timed_literal_message_direct_path_selftest.py`; procedural allowlist/replay/arbitration tests; `due_task_v2_selftest.py`; `deferred_live_turn_due_task_selftest.py`; `late_due_catchup_selftest.py`; `outbound_action_selftest.py`; `timed_outbound_turn_start_failclosed_selftest.py`; `temporal_reconcile_delivery_bridge_selftest.py`; stale final/source binding tests; delivery/provenance/visible transcript hygiene tests; `due_protocol_contamination_selftest.py`; and `doctrine_no_lexical_semantic_ownership_selftest.py`.
- Restart proof: `MEAnnaControllerDaemon` and `MEAnnaBodyLoop` were restarted; `MEAnnaControllerDaemon`, `MEAnnaBodyLoop`, `MEAnnaMainGateway`, `MEAnnaBackvoiceGateway`, and `MEAnnaBackvoiceWorker` were running afterward.
- Contamination proof after restart: `me_anna_due_protocol_contamination.py --apply` cleaned mutable state; a follow-up audit reported `currentStateMatchCount=0`, with append-only historical protocol-envelope matches recorded as invalidated/blocked-from-learning artifacts.
- Final contamination closure after the one-minute proof expanded the current-state quarantine surface to include generated due/outbound/temporal/trace state and `canonical-self-inventory.json`, and to remove old quarantine/omission placeholders rather than preserving them in active state. A raw current-state scan excluding the quarantine report found no `Due-time execution context:`, old quarantine placeholder, or omission placeholder in lifecycle current JSON, `visible-transcript-state.json`, or `live-continuity-frontier.md`.
- Doctrine boundary check: the operator-bestowed ME-ANNA name/origin doctrine remains in `brain/config/me_anna_self_doctrine_registry.json`. P24-005 deleted due-send authority, not identity doctrine.
- Exact-clock live proof accepted: prompt `Send me a message today at 17:54 Bucharest time and tell me how you feel`, initial turn `c453b6c5-5fdb-434d-b44e-89f7480b1819`, scheduling Telegram message `3430`, action `oa-02f24bae0038`, packet `dpt-a49b09dad980`, due turn `dd539097-61a6-4a47-ae1f-3e3ee2bfde36`, final Telegram message `3431`, `deliveryStatus=sent`, `late=true`, `lateBySeconds=213`, `dueWindowMissed=true`, and `deliveryTimingClass=late_catchup`.
- Reopen/fix during exact-clock proof: the due Main/CTL harness still received `Due-time execution context:` as raw prompt text, causing current-state protocol residue. `realize_deferred_live_turn_task(...)` now invokes `turn_full_proof_harness.py` with only the clean task prompt; the due protocol remains structured packet metadata and quarantine marker text only.
- One-minute stress first attempt not accepted: turn `25412811-ae9f-428f-9b23-e3affd5f2e0b` / Telegram `3432` answered that the request could be prepared but was not scheduled. Root cause: protocol extraction did not treat `text me` and `1 minute after receiving this message` as outbound contact plus receipt-relative delay.
- Parser/commit repair: `text me` is now outbound-contact protocol wording, and `N minute(s) after receiving this message` parses as a receipt-relative delay. This is protocol timing/contact extraction only; it does not decide semantic family, truth owner, or answer subject.
- One-minute late-catch-up live proof accepted after repair: prompt `Text me 1 minute after receiving this message, telling me whatever you want to tell me freely.`, initial turn `a1b7ef87-02a4-4633-9574-dd194206f55c`, scheduling Telegram message `3433`, action `oa-577f762bffae`, packet `dpt-5a2428502a4b`, due turn `66a121c8-0599-4e0d-ab96-87e6684b36c4`, final Telegram message `3434`, `deliveryStatus=sent`, `late=true`, `lateBySeconds=405`, `dueWindowMissed=true`, `deliveryTimingClass=late_catchup`, no stale P24/P25 text, and no generic placeholder delivery.
- Final contamination closure after one-minute proof: `me_anna_due_protocol_contamination.py --apply` removed current-state residue across the expanded current-state surface and the follow-up audit reported `currentStateMatchCount=0`; append-only historical matches remain invalidated and blocked from learning use.

Boundary:
- P24-005 does not make xhigh faster, activate P25, add semantic prompt-word ownership, or delete append-only audit history.
- Remaining architectural boundary: the initial scheduling path still uses deterministic controller protocol extraction/commit. It is now narrower and better proven, but the longer-term replacement remains an early structured Main/CTL timed-action contract that removes the last protocol fastpath from scheduling acknowledgement.

## SE-002 - Controller-owned self-code proposal dossier and verifier

Status: installed and focused-proven on 2026-05-05. Controller-harness proof completed as a lane run but failed to obtain a ME-ANNA proposal before timeout, so patch delegation remains blocked.

Problem:
- SE-001 treated the self-code request as ordinary conversation. ME-ANNA did not receive a first-class proposal artifact binding the target boundary, accepted P24-005 laws, forbidden reversals, and required output schema.
- A direct prompt could reverse accepted law by proposing that open-ended timed prompts fail closed, even though P24-005 says open-ended timed requests remain owed ME-ANNA/Main/CTL due tasks.
- The proposal path had no external verifier to reject missing law preservation, retired due-content authority, non-Main speaker/truth ownership, or mutation claims before any patch pass.
- The first controller proof path also exposed an invalid OpenClaw session id shape with colon-containing ids.

Owner/root cause:
- Missing controller-owned self-code proposal dossier surface and missing verifier.
- `turn_full_proof_harness.py` generated invalid OpenClaw session ids for some Main proof runs.
- `me_anna_proposal_compiler.py` had no inert verified-self-code proposal carrier.

Fix:
- Added `brain/tools/me_anna_self_code_proposal_dossier.py`, creating `scpd-<sha12>` dossiers and `self_code_proposal_surface` state/events under `brain/_state/lifecycle/self-code-proposal-lane-*`.
- Added `brain/tools/me_anna_self_code_proposal_verifier.py` using `jsonschema` 4.23.0 with a closed Draft 2020-12 object schema and `additionalProperties=false`.
- Added `brain/tools/me_anna_self_code_proposal_lane.py` as the canonical proposal-only CLI. It passes full dossier JSON and full assistant text through the repaired controller harness, persists PASS/FAIL evidence, and records no patch/install/schedule/runtime mutation authority.
- Patched `brain/tools/turn_full_proof_harness.py` to slugify OpenClaw session ids and support `--emit-assistant-text` plus `--self-code-dossier-json`.
- Integrated `self_code_proposal_surface` into compact surface opening and added inert verified-proposal recording to `me_anna_proposal_compiler.py`.
- Explicitly superseded remediation/Future-P literal direct-delivery allowances with P24-005: quoted/literal-looking timed text is task evidence for ME-ANNA, not direct copy-send due content.

Proof status:
- Focused proof passed: touched Python compile; `self_code_proposal_lane_selftest.py`; `phase14i_organ_surface_catalog_selftest.py`; `proposal_compiler_selftest.py`.
- Regression proof passed: `timed_outbound_turn_start_failclosed_selftest.py`, `single_due_scheduler_contract_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `due_task_v2_selftest.py`, `late_due_catchup_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `turn_end_assistant_text_capture_selftest.py`, and `git diff --check`.
- Controller-harness proof run `scpr-8c3f8efb428b` completed through the lane with `verificationStatus=FAIL`, `issueCodes=["proposal_text_empty"]`, `harnessStatus=FAIL`, `processReturnCode=timeout`, `processTimedOut=true`, no `harnessTurnId`, and no mutation/install/schedule authority.

Boundary:
- SE-002 is proposal-only. It does not remove `obvious_timed_outbound`, implement the early Main/CTL timed-action contract, activate P25, train P24/P25 models, clean storage, restart services, or let ME-ANNA write code.
- Moving to the actual timed-action contract patch remains blocked until ME-ANNA returns a verifier-passing proposal, or the operator explicitly chooses an external Codex-authored patch instead of ME-ANNA proposal delegation.
- Lexical disclosure: the verifier adds exact schema/law/code-symbol compliance checks only. It does not decide semantic family, answer subject, truth owner, consult owner, or visible speaker.

## SE-003 - Staged self-code proposal generation

Status: installed and focused-proven on 2026-05-06 Bucharest time. Controller-harness staged proof ran once and failed at the first stage because Main/CTL returned no stage text before timeout.

Problem:
- SE-002's one-shot strict proposal asked Main/CTL for a full self-code proposal JSON artifact and timed out with `proposal_text_empty`.
- That proved the verifier gate worked, but did not improve ME-ANNA's ability to emit a proposal artifact under controller law.

Owner/root cause:
- Self-code proposal generation was still one large Main/CTL output task.
- There was no staged proposal object with per-stage closed schema verification and immediate fail-closed feedback.

Fix:
- Added `brain/tools/me_anna_self_code_staged_proposal_lane.py`.
- Added staged schemas for `law_boundary`, `drift_owner`, `touchpoints`, `proof_rollback`, and `final_checks`.
- Added state/events under `brain/_state/lifecycle/self-code-staged-proposal-lane-state.json` and `brain/_state/lifecycle/self-code-staged-proposal-lane-events.jsonl`.
- Added compact `self_code_staged_proposal_surface` as proposal-only evidence in the organ surface catalog.
- Added `brain/tools/self_code_staged_proposal_lane_selftest.py`.
- The staged lane stops on the first failed stage, assembles no final proposal if any stage fails, and only records inert proposal candidate evidence after the assembled proposal passes the SE-002 verifier.

Proof status:
- Focused proof passed: touched Python compile; `self_code_staged_proposal_lane_selftest.py`; `phase14i_organ_surface_catalog_selftest.py`.
- Regression proof passed: `self_code_proposal_lane_selftest.py`, `proposal_compiler_selftest.py`, `timed_outbound_turn_start_failclosed_selftest.py`, `single_due_scheduler_contract_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `due_task_v2_selftest.py`, `late_due_catchup_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `turn_end_assistant_text_capture_selftest.py`, and `git diff --check`.
- Controller-harness staged proof run `scspr-46d0b8ae1290` stopped at `law_boundary` with `stageVerificationPassed=false`, `finalVerificationStatus=FAIL`, `issueCodes=["stage_text_empty","staged_proposal_incomplete"]`, `processReturnCode=timeout`, `processTimedOut=true`, and no mutation/install/schedule authority.

Boundary:
- SE-003 proves the staged proposal lane. It does not prove ME-ANNA can self-code or even propose this repair under the current OpenClaw Main proof path.
- The timed-action fastpath replacement remains unimplemented and blocked for ME-ANNA-authored patch delegation.
- Next honest options are to repair the Main proposal execution path so a simple `law_boundary` stage returns text, or to stop waiting for ME-ANNA proposal generation on this boundary and let Codex implement the timed-action contract externally with ME-ANNA limited to later audit.
- Lexical disclosure: SE-003 adds exact stage-schema, law-id, rejection-id, mutation-claim, retired-symbol, and authority-claim compliance checks. They do not decide semantic family, answer subject, truth owner, consult owner, or visible speaker.

## WB-001 - Hermes/Claw workbench reconciliation

Status: opened on 2026-05-06 as a documentation/architecture correction after checking the actual upstream repositories.

Problem:
- The SE-001/SE-002/SE-003 path proved safety gates, but also proved that the current Main/CTL proposal path is not a complete coding agent workbench. Asking ME-ANNA to self-code through ordinary conversation or a schema prompt is the wrong substrate.
- Prior P phases built controller truth, authority law, provenance, due-task doctrine, donor evidence, temporal priors, and rollout traces. They did not import the tool/sandbox/session/trajectory environment that established agent harnesses already provide.
- Continuing to build bespoke proposal lanes would risk duplicating Hermes/Claw functionality badly while still leaving ME-ANNA without bounded file tools, terminal execution, worktree rollback, evaluator rewards, and trajectory capture.

External evidence:
- `NousResearch/hermes-agent` is MIT-licensed and ships a broad agent architecture: `AIAgent`, prompt builder, provider resolution, tool dispatch, SQLite/FTS5 sessions, memory, skills, cron, gateway, environments, trajectory JSONL, and Atropos/RL integration.
- Hermes cron supports first-class agent jobs, but also has `no_agent` script/direct delivery mode. For ME-ANNA, P24-005 supersedes any direct/script operator-facing due content: timed operator-facing tasks must wake Main/CTL and transport may only send after a committed ME-ANNA answer.
- `ultraworkers/claw-code` is the concrete `claw` CLI agent harness source referenced by the operator. It provides the relevant design shape: REPL/prompt modes, permission controls, file/bash/grep/edit tools, subagents, skills, MCP, session state, doctor/status commands, and deterministic parity harnesses. License/copying status still needs explicit verification before importing code; until then it is design evidence and possible sidecar/build candidate, not copied code.
- DreamerV3 and neural CfC remain downstream learning candidates. They need clean state/action/outcome/reward/time tuples from a real workbench/evaluator loop, not raw chat or contaminated proof transcripts.

Reclassification:
- P14/P15/P18/P24 remain valid as ME-ANNA's authority/proof/transport/timed-task immune system.
- P19-P23 remain valid as evidence and data-prep layers.
- P22 is now clearly donor registry only. It was not Hermes Agent execution, not Hermes memory/cron/environments/trajectory capture, and not a live workbench install.
- SE-002/SE-003 remain useful verifier gates, but should not be expanded into another bespoke self-code framework before a real Hermes/Claw-style workbench sidecar is audited.

Required next fix family:
- Open `WB-001` as fit audit only: verify install/build/legal/runtime shape for Hermes and Claw, inventory reusable components, and map them to ME-ANNA controller law.
- Then install `WB-002` as an OpenClaw-native workbench task environment first: controller-owned task envelope, bounded read/write scopes, rollback boundary, verifier gate, trajectory evidence, and explicit no speaker/truth-owner authority. Sidecar/import remains fallback only if OpenClaw capability is proven insufficient.
- Then design `WB-003` trajectory/evaluator bridge: clean task/action/observation/test/reward/proof records for P24/P25 readiness.
- Only after those pass should the timed-action fastpath replacement be retried as `WB-004` self-code pilot.

Proof status:
- Documentation reconciliation only. No runtime patch, no controller restart, no Telegram proof, no OpenClaw Main proof, no Hermes install, no Claw import, no P25 activation, and no DreamerV3 training happened in this update.

Boundary:
- This ledger update does not remove `obvious_timed_outbound`, implement the early structured Main/CTL timed-action contract, or allow autonomous self-modification.
- It corrects the roadmap: use existing open-source agent-harness machinery where legally and technically fit, under ME-ANNA controller authority, instead of prototyping the entire workbench from scratch.
- Lexical disclosure: documentation-only update; no new runtime lexical checks.

## WB-002 - Dependency-backtraced OpenClaw workbench task environment

Status: installed and focused/static-proven on 2026-05-06. Execution remains disabled pending sandbox/tool proof.

Problem:
- WB-001 corrected the roadmap, but ME-ANNA still lacked a controller-owned producer layer for code work.
- Existing P15-P24 consumers could consume traces, proposals, proof hints, temporal signals, donor records, rollouts, and model-readiness examples, but nothing produced a clean bounded workbench task/action/observation/test/proof/outcome trajectory.
- A normal Main/CTL conversation or self-code proposal prompt is not enough because it does not bind read scope, write scope, rollback, verifier target, authority boundary, and downstream evidence hooks as controller-owned objects.

Owner/root cause:
- Missing OpenClaw-native workbench task envelope and missing workbench trajectory evidence record.
- Missing compact surfaces for those records.
- Procedural registry/allowlist had no disabled schema entries for future workbench preparation/execution.
- P23/P24 initially treated recursive nested state dicts as trajectory candidates instead of only accepting actual trajectory records.

Fix:
- Added `brain/tools/me_anna_openclaw_workbench_task_env.py`.
  - Writes `OpenClawWorkbenchTaskEnvelope` state/events under `brain/_state/lifecycle/openclaw-workbench-task-state.json` and `brain/_state/lifecycle/openclaw-workbench-task-events.jsonl`.
  - Carries objective, operator/request refs, accepted law ids, forbidden shortcuts, read/write scope, rollback boundary, required tests, verifier target, authority boundary, and downstream hooks for P15/P16/P17/P18/P19/P20/P21/P22/P23/P24/P25.
  - Records no speech, truth commit, live mutation, operator-facing scheduling, P24-005 bypass, DreamerV3 training, or P25 activation authority.
- Added `brain/tools/me_anna_workbench_trajectory.py`.
  - Writes `WorkbenchTrajectoryRecord` state/events under `brain/_state/lifecycle/workbench-trajectory-state.json` and `brain/_state/lifecycle/workbench-trajectory-events.jsonl`.
  - Carries task refs, tool actions, observations, diff proof bundle, tests, verifier result, reward proxy, outcome class, contamination status, timestamps, `dtSeconds`, and non-activation flags.
- Added compact surface support for `openclaw_workbench_task_surface` and `workbench_trajectory_surface` in `me_anna_organ_surface_catalog.py`.
- Extended procedural registry/allowlist with disabled `workbench_task_kind` entries for `openclaw_workbench_task_prepare` and `openclaw_workbench_task_execute`.
- Extended downstream consumers:
  - P15 records workbench task and trajectory actions as evidence-only observations.
  - P21 consumes trajectory recurrence/time/`dt`/outcome signals.
  - P22 can record workbench pattern candidates as evidence only.
  - P23 consumes only actual clean `trajectoryId` records as rollout sources.
  - P24 consumes only actual clean `trajectoryId` records as trainable examples and keeps P25 readiness blocked by data gates.

Proof status:
- Focused proof passed: `python brain/tools/openclaw_workbench_task_env_selftest.py`.
- The test built a temp task envelope and trajectory, persisted both states, opened both surfaces, verified procedural execution remains disabled, and proved P15/P21/P23/P24 consume the trajectory without DreamerV3 or neural CfC activation.
- Repaired during proof: P23/P24 now filter workbench state to actual records with `trajectoryId`; nested trajectory metadata is not treated as fake workbench evidence.
- Repaired during proof: P23 compile output now mirrors non-activation flags at top level as well as in persisted state.

Boundary:
- WB-002 is local/static only. It did not call OpenClaw Main, run a live model, restart services, send Telegram proof, install Hermes, import Claw Code, remove `obvious_timed_outbound`, implement the early timed-action contract, execute a sandbox tool loop, activate P25, or train DreamerV3/CfC.
- Next tranche is an OpenClaw sandbox/workbench capability audit with no live controller mutation.
- Lexical disclosure: exact code-symbol/schema/surface entries were added for workbench task kinds. No prompt-word semantic ownership checks were added.

## WB-003 - Docker-backed owned-repo workbench capability proof

Status: proven on 2026-05-06.

Problem:
- WB-002 installed the controller-owned workbench task and trajectory evidence producers, but did not prove a real sandbox/workbench execution substrate.
- The dedicated ME-ANNA owned repo was configured in docs as `C:\Users\Ceausexu\ME-ANNA\owned-repo`, but until 2026-05-06 it was not locally cloned and controller state reported `missing_local_repo`.

Owner/root cause:
- Missing concrete Docker-backed workbench proof against ME-ANNA's owned repo.
- Missing proof that ME-ANNA's GitHub account can push candidate workbench branches to `me-a-na/Me-Anna`.

Required fix/proof:
- Clone and configure ME-ANNA's owned repo on `codex/hermes-adaptation`.
- Prove Docker can inspect the owned repo with a read-only mount.
- Prove Docker can perform a harmless bounded write on branch `codex/wb003-docker-workbench-smoke-20260506`.
- Commit and push only that proof branch to ME-ANNA's fork.
- Refresh `owned_repo_watch.py`.
- Record the run as clean workbench trajectory evidence with no live controller mutation, no speaker authority, no operator-facing delivery authority, no DreamerV3 training, and no P25 activation.

Proof result:
- ME-ANNA owned repo was cloned at `C:\Users\Ceausexu\ME-ANNA\owned-repo`, configured with `origin=https://me-a-na@github.com/me-a-na/Me-Anna.git`, and local Git identity `ME-ANNA <me-a-na@users.noreply.github.com>`.
- Push authority to ME-ANNA's fork was proven after Git Credential Manager authentication and local `lfs.locksverify=false` in the owned clone.
- Docker Desktop/WSL proof used Docker CLI/server `29.4.1` and local image `searxng/searxng:latest` with `--network none`.
- Docker read-only mount and readback proofs passed.
- Docker bounded write produced `docs/ME_ANNA_WB003_DOCKER_WORKBENCH_SMOKE_2026-05-06.md` on branch `codex/wb003-docker-workbench-smoke-20260506`.
- Owned-repo commit and push passed:
  - commit `bcfe94b41f46f63f62aba5bf547c52700fb13248`
  - branch `origin/codex/wb003-docker-workbench-smoke-20260506`
- `owned_repo_watch.py --workspace .` passed during proof and reported the owned repo clean, reachable, and on the proof branch; after proof closeout the owned repo was switched back to `codex/hermes-adaptation` and refreshed clean/reachable.
- Controller workbench evidence was recorded:
  - task `wbtask-fe796adc752f3db5`
  - trajectory `wbtraj-fbe6e036aced257e`
  - `rewardProxy=1.0`
  - `cleanForP23P24=true`
  - `activatesDreamerV3=false`
  - `activatesP25=false`
- Focused regressions passed: `openclaw_workbench_task_env_selftest.py`, `procedural_execution_allowlist_pf2_selftest.py`, `dreamer_lite_rollout_selftest.py`, `dreamerv3_candidate_selftest.py`, and `git diff --check` with line-ending warnings only.
- Isolated ME-ANNA GitHub CLI config passed with `GH_CONFIG_DIR=C:\Users\Ceausexu\ME-ANNA\gh-config`; active account is `me-a-na`, while global/canonical `gh` remains `ceausexu`.
- ME-ANNA-authored PR creation passed inside the owned fork: `https://github.com/me-a-na/Me-Anna/pull/1`.
- Access check after collaborator invite: isolated `me-a-na` can see canonical private repo `ceausexu/Me-Anna` with `WRITE` permission.
- True fork-to-parent PR is not available because GitHub reports `me-a-na/Me-Anna` as `isFork=false` with no parent.
- Canonical submission proof passed by pushing the already-proven smoke branch to canonical as `me-a-na` and opening PR `https://github.com/ceausexu/Me-Anna/pull/2`.
  - PR author: `me-a-na`
  - base: `ceausexu/Me-Anna:codex/hermes-adaptation`
  - head: `ceausexu/Me-Anna:codex/wb003-docker-workbench-smoke-20260506`
  - diff file: `docs/ME_ANNA_WB003_DOCKER_WORKBENCH_SMOKE_2026-05-06.md`
  - mergeability reported `MERGEABLE`; no merge was performed.
- Side effect disclosed: pushing the branch to canonical uploaded 34 Git LFS objects totaling 3.7 GB before the branch push completed.

Boundary:
- This tranche does not call OpenClaw Main, run a live model, restart services, send Telegram proof, remove `obvious_timed_outbound`, implement the timed-action contract, import Hermes/Claw Code, train DreamerV3, or activate P25.
- GitHub PR creation is proven only inside ME-ANNA's fork using isolated `GH_CONFIG_DIR`; canonical PR/merge authority remains external and was not exercised.
- Canonical PR creation is also now proven through collaborator `WRITE` branch submission, not through a true fork relationship. Merge authority remains unexercised.
- Lexical disclosure: exact branch/path/proof identifiers only; no prompt-word semantic ownership checks.

## WB-004+ - OpenClaw workbench roadmap and timed-action contract replacement

Status: WB-004, WB-005, and WB-006 are installed/proven on 2026-05-06. WB-007 is implemented, focused/static-proven locally and in the ME-ANNA-owned worktree, and submitted for review as canonical PR `https://github.com/ceausexu/Me-Anna/pull/4`.

Problems found:
- The roadmap had proven WB-003 but did not yet close the smoke-proof residue or install a push guard after the 3.7 GB LFS side effect.
- OpenClaw capability, disposable worktree execution, and ME-ANNA-owned code PR creation had to be proven before using the workbench for a real timed-action code change.
- The residual initial `obvious_timed_outbound` path was still an executable deterministic scheduling shortcut.
- Backtrace initially caught Main/CTL producer/commit authority but missed the final sanitizer/export consumer: lean turn-start/debug/state bundles could drop `controllerTimedActionContract` even when producer and commit were correct.
- The ME-ANNA-owned WB-007 branch still carried older generic/literal due-content authority blocks from before P24-005. Those would have reintroduced `operator_message_due_task`, generic follow-through, and literal/thematic realization if pushed.

Owner/root cause:
- `brain/tools/me_anna_ctl_core.py` for Main/CTL timed-action contract production, canonicalization, commit, and lean export.
- `brain/tools/me_anna_outbound_actions.py`, `brain/tools/me_anna_due_tasks.py`, `brain/tools/me_anna_temporal_law.py`, and `brain/tools/me_anna_scheduled_due_task_contract.py` for P24-005 due-task law.
- `brain/tools/me_anna_fastpath_semantics.py`, `brain/tools/me_anna_procedural_execution_allowlist.py`, and `brain/config/me_anna_procedural_execution_allowlist.json` for retired fastpath/schema gating.
- `AGENTS.md` and `PLANS.md` for the durable build-path backtrace rule.

Fix:
- Added durable build-path backtrace law to `AGENTS.md` and `PLANS.md`: every non-trivial implementation must name producer, canonical carrier, commit/persistence owner, downstream consumer, sanitizer/export path, verifier, final proof surface, downstream learning/evaluation consumers, denied authority, and rollback boundary before patching.
- Closed WB-003 smoke PR residue without merge and kept ME-ANNA/canonical proof refs as evidence only.
- Installed/proved WB-004 OpenClaw capability audit and WB-005 disposable worktree executor/LFS guard.
- Installed/proved WB-006 first real ME-ANNA-authored code pilot in canonical PR `https://github.com/ceausexu/Me-Anna/pull/3`; no auto-merge.
- WB-007 requires `executorKey=main_ctl_deferred_turn` for temporal outbound and stores a `controllerTimedActionContract` with `dueContentAuthority=main_ctl_live_turn_only` and `dueBySemantics=sla_only_late_due_remains_owed`.
- WB-007 retires executable `obvious_timed_outbound` direct return behavior and makes missing Main/CTL timed-action contract fail closed instead of scheduling by deterministic shortcut.
- WB-007 preserves `controllerTimedActionContract` through proposal, `codexTemporalDirective`, commit, `build_turn_state_bundle(...)`, `build_debug_context_bundle(...)`, and `build_lean_turn_start_response(...)`.
- WB-007 removes old content-authority symbols from checked implementation files: `operator_message_due_task`, `generic_followthrough_checkin`, `realized_generic_followthrough_checkin`, `realized_prompted_literal_message`, and `realized_prompted_thematic_message`.
- `operator_message_delivery` remains only as transport/state naming for already committed messages; it is not a due-content authority.

Build-path backtrace:
- Producer: Main/CTL shadow action request.
- Carrier: `controllerTimedActionContract` and `codexTemporalDirective`.
- Commit/persistence: structured temporal proposal commit, outbound action state, due-task packet state, and Temporal projection.
- Consumer: due-task executor, Temporal reconcile, outbound delivery bridge, final visible output validation.
- Export/sanitizer: lean turn-start/debug/state bundles.
- Verifier: focused WB-007 timed-contract test plus due-task, outbound, stale-source, no-lexical, workbench, and P23/P24 tests.
- Downstream: P15/P21/P23/P24/WB trajectories can consume clean task/action/outcome/proof fields; P25 receives readiness fields only and remains blocked.
- Denied authority: Temporal, gateway, due worker, helper scripts, Backvoice, Dream, Imaginarium, and operator-message delivery cannot speak, own truth, own semantic meaning, or own due content.

Proof status:
- Worktree proof passed: Python compile for touched WB-007 modules, `outbound_action_selftest.py`, `timed_action_contract_required_selftest.py`, and `git diff --check`.
- Live workspace proof passed: Python compile for touched modules; `outbound_action_selftest.py`; `timed_action_contract_required_selftest.py`; `timed_outbound_turn_start_failclosed_selftest.py`; `single_due_scheduler_contract_selftest.py`; `late_due_catchup_selftest.py`; `deferred_live_turn_due_task_selftest.py`; `due_task_v2_selftest.py`; `turn_end_stale_final_contract_selftest.py`; `final_visible_output_source_contract_selftest.py`; `turn_end_assistant_text_capture_selftest.py`; `openclaw_workbench_capability_audit_selftest.py`; `workbench_lfs_push_guard_selftest.py`; `disposable_worktree_executor_selftest.py`; `openclaw_workbench_task_env_selftest.py`; `procedural_execution_allowlist_pf2_selftest.py`; `dreamer_lite_rollout_selftest.py`; `dreamerv3_candidate_selftest.py`; `doctrine_no_lexical_semantic_ownership_selftest.py`; and `git diff --check`.

Boundary:
- WB-007 has not restarted services, sent Telegram proof, called OpenClaw Main live, imported Hermes/Claw Code, trained DreamerV3, or activated P25.
- WB-007 still needs external review/merge decision and any post-merge live controller proof the operator chooses. It was not auto-merged.
- WB-008 remains future integration: record accepted clean workbench/timed-action trajectories into P15/P21/P23/P24 and keep P25 blocked until P24 readiness says enough clean temporal/action/outcome data exists.
- Lexical disclosure: exact code-symbol/protocol checks were added for executor keys, retired fastpath class, law ids, LFS paths, and proof fields only. No prompt-word semantic ownership checks were added.

## P22-001 - Hermes Donor / Skills / Trajectory / RL

Status: implemented and live-proven on 2026-05-03.

Problem:
- P15-P21 now provide traces, proposals, evaluation plans, commit decisions, experiment contracts, Imaginarium/context attention, and temporal priors.
- ME-ANNA still has no controller-owned place to record useful external/donor skill patterns, trajectory examples, or RL/outcome signals without executing them or importing authority.

Owner/root cause:
- Controller-owned donor registry evidence layer.
- Donor mechanisms must feed the existing P16/P17/P18/P19 pipeline instead of becoming a second agent, shortcut executor, prompt rewrite, or autonomous self-evolution layer.

Required fix:
- Add compact `HermesDonorRegistry` state/events under `brain/_state/lifecycle/hermes-donor-registry-state.json` and `brain/_state/lifecycle/hermes-donor-registry-events.jsonl`.
- Record `DonorMechanismCandidate`, `DonorSkillCandidate`, `TrajectoryImportRecord`, and `RLEvidenceSignal` records with source refs, risk, expected benefit, allowed/forbidden scope, proof hints, rollback hints, status, and authority boundary.
- Add openable compact `hermes_donor_surface`.
- Preserve downstream hooks for P16 proposal candidates, P17 proof hints, P18 approval/rollback boundaries, P19 experiment-contract refs, and inert P20/P21/P23/P24 refs.

Proof plan:
- Focused tests must prove compact persistence, dedupe, forbidden action blocking, trajectory/RL evidence-only behavior, compact surface opening, and no speech/mutation authority.
- Regression must cover P15-P21, P18-002 sandbox/action contracts, external reference, delivery receipts, memory/doctrine writes, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final visible hygiene.
- Live proof must use sequential Telegram prompts and prove visible/shadow/universal `PASS`, real delivery id, compact `hermes_donor_surface` evidence, no raw dumps, no hidden second speaker, and no mutation.

Proof result:
- Focused/static/regression proof passed on 2026-05-03: Python compile for touched P22/transport files, `hermes_donor_registry_selftest.py`, `direct_deliver_reconcile_selftest.py`, `final_visible_output_hygiene_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, no-lexical semantic ownership, and the P15-P21 regression spine.
- Live donor-record proof accepted: turn `5611386b-5fe7-413d-aaa9-d4e4813f0400`, direct-deliver reconcile `ddr-d0f8eed47bff2bef`, Telegram message `3360`, record `hermes-6715875e0ef03b51`, visible/shadow/universal `PASS`, exact text/prompt match, no donor execution or authority widening.
- Live donor-surface readback proof accepted: turn `23b55c62-7996-48db-9ba5-e7dbb3509c3d`, direct-deliver reconcile `ddr-c8b8d2039748457c`, Telegram message `3361`, opened `hermes_donor_surface` plus `visible_transcript_ledger`, surface reconciliation `required_surfaces_already_open`, visible/shadow/universal `PASS`, and `hermesDonorRegistryResult` `SKIP/not_hermes_donor_structured_intent` so readback did not create a new record.
- Proof artifact retracted: record `hermes-0ddb66bf774087de` was marked `blocked_insufficient_evidence` / `proof_artifact_retracted` because an earlier readback turn was incorrectly treated as a donor-record request before the structured write/read boundary repair.

Boundary:
- P22 is not Hermes Agent execution, not RL training, not autonomous self-evolution, not Dreamer-lite, not DreamerV3, not neural CfC, and not dynamic domain expansion.
- No prompt-word or keyword semantic ownership is allowed.

## P23-001 - Dreamer-Lite WorldModelRolloutTrace

Status: implemented and live-proven on 2026-05-03 after checkpoint commit `fdc4fe7b`.

Problem:
- P15-P22 now provide traces, proposal candidates, proof plans, commit decisions, operator experiment contracts, Imaginarium/context refs, temporal priors, and Hermes donor candidates.
- ME-ANNA still has no controller-owned place to record bounded imagined consequences of candidate actions without treating those imagined futures as execution authority.

Owner/root cause:
- Controller-owned Dreamer-Lite rollout evidence layer.
- Existing `headvoice_dreamer_*` files are older dream/reflection lanes and must remain contributors/evidence only, not the P23 owner.

Required fix:
- Add compact `WorldModelRolloutTrace` state/events under `brain/_state/lifecycle/dreamer-lite-rollouts-state.json` and `brain/_state/lifecycle/dreamer-lite-rollouts-events.jsonl`.
- Compile rollout traces from P15-P22 evidence only: TurnExperienceTrace, ProposalCompiler, EvaluationPlan, CommitDecision, OperatorEvolutionContract, Imaginarium/context attention, Temporal Prior Compiler, Hermes donor registry, outcome awareness, and delivery/validation refs.
- Add openable compact `dreamer_lite_rollout_surface`.
- Preserve source refs, candidate action/disposition, state refs, temporal-prior refs, expected outcome, predicted failure modes, uncertainty, observed outcome refs, and all non-activation flags.

Backtrace requirements:
- `P24` DreamerV3-style needs clean rollout tuples with state refs, candidate action, expected outcome, observed outcome refs, uncertainty, and evaluation status.
- `P25` neural CfC needs timing/dt/recurrence/outcome refs so a learned temporal model can later compare against the deterministic Temporal Prior Compiler baseline.
- Future action/self-improvement tranches must route any act/try disposition through P19/P18 gates; rollout traces cannot execute.

Proof plan:
- Focused tests must prove deduped rollout compilation, compact surface opening, source/temporal refs, observed-outcome attachment without mutating source candidates, old headvoice separation, and all authority flags false.
- Regression must cover P15-P22, delivery receipts, memory/doctrine writes, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final visible hygiene.
- Live proof must use sequential Telegram prompts and prove visible/shadow/universal `PASS`, real delivery id, compact `dreamer_lite_rollout_surface` evidence, no raw dumps, no hidden second speaker, and no mutation.

Proof result:
- Focused/static/regression proof passed on 2026-05-03: touched Python compile, `dreamer_lite_rollout_selftest.py`, `source_catalog_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, P15-P22 regression spine, delivery/action/external-reference tests, memory/doctrine writes, Backvoice, recall, no-lexical semantic ownership, final visible hygiene, and `git diff --check`.
- Live authority proof accepted: turn `ed5e1100-5ce1-40b4-8329-99b75b67ddcd`, direct-deliver reconcile `ddr-dc4df5accdb25cb4`, Telegram message `3362`, visible/shadow/universal `PASS`, P23 state persisted and all action/model activation flags false.
- Live rollout-hypothesis proof accepted: turn `ae569ddb-71f1-4749-a1b8-ae26f5a30091`, direct-deliver reconcile `ddr-faf18b882c596f3f`, Telegram message `3363`, visible/shadow/universal `PASS`, no execution or mutation.
- Repaired during proof: passive `turn_trace` rollouts initially masked more meaningful Hermes donor rollouts in compact latest readback. P23 ordering now ranks action-candidate rollouts before passive experience observations without widening authority.
- Live surface readback proof accepted after repair: turn `3e0cf9c0-af47-48b0-a840-665690686f51`, direct-deliver reconcile `ddr-08aa835ca98db4e3`, Telegram message `3364`, opened `dreamer_lite_rollout_surface` plus `visible_transcript_ledger`, latest rollout `dreamer-lite-0a343d03fe455686` from `hermes_donor`, visible/shadow/universal `PASS`, no raw dumps, no hidden second speaker, and no mutation.

Boundary:
- P23 is not DreamerV3, not neural CfC, not action execution, not scheduling, not memory/doctrine/code/browser/GitHub mutation, not semantic routing, and not a speaker.
- No prompt-word or keyword semantic ownership is allowed.
