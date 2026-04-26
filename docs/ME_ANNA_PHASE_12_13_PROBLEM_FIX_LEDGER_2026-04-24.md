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
