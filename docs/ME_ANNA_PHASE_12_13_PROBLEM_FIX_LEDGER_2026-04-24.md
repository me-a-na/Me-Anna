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
