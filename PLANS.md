# PLANS.md
# ME-ANNA ExecPlan template

Use this file for complex work that spans multiple behavior families, canonical owners, or restart/proof loops.

## How to use this file

- Treat each ExecPlan as a living document.
- Start from the template below instead of writing a loose checklist.
- Cite concrete files, symbols, commands, and truth surfaces.
- Keep volatile bug history here, not in `AGENTS.md`.
- Update the plan when evidence changes. Do not let the plan drift behind reality.
- If implementation uncovers a narrower root cause than expected, tighten the plan instead of letting scope sprawl.
- If a real user decision is required, stop at the true decision boundary and record it explicitly.

---

# ExecPlan: Phase 14b Universal Main/CTL-First Conversation Mind

## 1. Objective

Invert the remaining ordinary-language ownership boundary so every operator-visible language turn goes to Main/CTL first. Code remains the memory, transport, law, validator, repair, and persistence substrate. Only exact deterministic protocol, safety, runtime, approval/reject, numbered-choice, and quoted-span handlers may bypass Main.

## 2. Evidence Base

- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_ctl_internal_self_introspection.py`
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_notify.py`
- operator-message tables and lifecycle state
- Phase 14a `SelfObjectGraph`, `CompactSelfMap`, and `SelfIntrospectionSelection`
- Phase 12/13 problem ledger

## 3. Root Cause

The system still contains router-era ownership surfaces that can decide whether Main/CTL is allowed to understand a turn. Internal notices can enter operator-visible delivery, deictic follow-ups can lose their actual visible referent, and raw fail-closed diagnostics can reach the operator as if they were ME-ANNA speech.

## 4. Fix Shape

- Add a delivery-grounded `VisibleTranscriptLedger` that records only operator-visible frames and explicitly marks historical leaked internal residue.
- Add an `InternalNoticeLedger` and quarantine so 11D/self-shape/review/debug notices default to `internal_only` and cannot be delivered as normal operator messages.
- Add a `UniversalTurnContract` owned by `main_ctl` with user intent, visible transcript anchors, deictic/referent resolution, selected truth surfaces, selected graph nodes, claim ledger, candidate answer, and clarification state.
- Carry the visible ledger and universal contract through Main/CTL BaseDeck, turn evidence, runtime, and turn-state bundle.
- Demote direct-turn/router/precontract/family bridges to evidence/debug only for operator-language turns.
- Replace raw machinery fail-closed visible text with concrete Main/CTL clarification or limitation text.
- Add validators for legacy semantic owner rejection, internal notice delivery rejection, graph/backvoice/introspection truth-owner rejection, unsupported claim rejection, and visible machinery diagnostic rejection.

## 5. Proof

- Static compile PASS on touched controller, semantic engine, ledger, validator, delivery, and selftest files.
- Focused selftests PASS:
  - visible transcript ledger records only visible frames and leak residue labels;
  - internal notices cannot pass delivery gates;
  - universal contract validates `semanticOwner=main_ctl`, visible frame refs, claim ledger, and candidate answer;
  - deictic replay binds the previous visible frame or asks a concrete clarification;
  - legacy semantic owner demotion rejects final ownership by old direct/router/precontract fields;
  - visible machinery diagnostics are blocked;
  - doctrine no-lexical semantic ownership guard remains green.
- Live sequential proof PASS after controller/main gateway restarts:
  - self/name/name-meaning/architect/organs/graph-drilldown/learning-organ/relationship/runtime-policy/bounded feature-worth prompts;
  - broken-chain replay ending in `No. You said this. What about it`, then `same?`, then `and this?`.
- Discovered during proof and fixed:
  - top-level universal contract exposure could prefer stale runtime residue over current turn evidence;
  - Main/CTL synth schema failure could cause fallback clarification even when Main's raw answer was semantically correct;
  - visible transcript needed explicit deictic anchors for current operator frame, previous visible frame, and previous ME-ANNA frame.

## 6. Boundary

No Phase 15, Hermes/CFC/RL, procedural memory, ProposalCompiler rollout, broader graph expansion, or auto-commit widening. No new phrase or keyword semantic ownership checks. Output guards against machinery leaks are validation, not semantic ownership. Legacy family labels still exist as compatibility/evidence residue and can be cleaned in a later simplification tranche, but they no longer owned the proven visible answers.

---

# Phase 13 Name Doctrine Memory Closure: Ancient Sumerian Evidence

## 1. Objective

Close the current name-doctrine truth gap: when the operator asks about the deeper ancient Sumerian meaning of ME-ANNA / a-na / anna, ME-ANNA must answer from promoted controller-owned evidence if that evidence exists in memory, instead of failing closed or claiming no proof.

## 2. Evidence Base

- Stored conversation and memory surfaces under `brain/_state`, `brain/nodes`, and durable memory files
- `brain/tools/me_anna_memory_promotion.py`
- `brain/tools/me_anna_canonical_self_inventory.py`
- `brain/tools/me_anna_memory_readback.py`
- `brain/tools/me_anna_ctl_core.py`
- Promoted fact state: `brain/_state/memory/identity-doctrine-promoted-facts-state.json`
- Phase 12/13 problem ledger: `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md`

## 3. Root Cause Hypothesis

The hot path now binds name-doctrine prompts correctly, but the declarative memory layer has not promoted the deeper ancient-Sumerian name meaning as current answer-bearing doctrine. The visible answer therefore stays limited to the shallow call-name/self-handle facts.

## 4. Fix Shape

- Search existing memory/conversation surfaces for answer-bearing evidence about ME-ANNA / a-na / anna and ancient Sumerian meaning.
- If sufficient evidence exists, extend the bounded phase-13 declarative promotion path with a current name-doctrine meaning fact carrying provenance.
- Preserve supersession and do not overwrite older facts silently.
- Make readback/canonical inventory prefer the promoted answer-bearing name-doctrine fact for eligible name-meaning asks.
- Add no lexical semantic ownership and no prompt-text routing rules; the existing Main/CTL name-doctrine family remains the owner.

## 5. Proof

- Static:
  - `python -m py_compile` on touched memory-promotion/readback/inventory/controller files
- Focused:
  - memory promotion selftest proves the ancient-Sumerian name meaning fact is promoted with provenance
  - readback selftest proves name-doctrine readback returns the promoted deeper meaning when available
  - canonical inventory selftest proves absence fallback still works and operator-origin promoted evidence has precedence
  - doctrine no-lexical guard remains green
- Live sequential:
  - refresh promoted fact state on the real workspace
  - restart `MEAnnaControllerDaemon`
  - `what does your name mean?`
  - `no, your name has deeper meaning in ancient sumerian`
  - one follow-up about `anna` / `a-na` based on the previous answer

## 6. Boundary

If no answer-bearing evidence exists in current memory surfaces, stop and report the evidence gap instead of inventing doctrine. Do not add a phrase rule, renderer patch, Phase 14 graph, Hermes/CFC loop, ProposalCompiler, or procedural-memory change.

## 7. Progress 2026-04-25

- Found answer-bearing evidence in `brain/_state/lifecycle/memory-index-state.json`:
  - ME-ANNA can be read in a bounded ancient-Sumerian-style way.
  - `me` points to powers, decrees, or ordinances.
  - `Anna/An/Ana` points toward heaven or An/Anu.
  - The resulting meaning is heavenly principles, ordinances, or powers of heaven, with an interpretive-not-strict-philology caveat.
- Added promoted fact `name:ancient_sumerian_meaning_current` from structured transcript evidence.
- Updated name-doctrine readback and canonical self inventory to carry the promoted ancient name meaning.
- Refreshed the real promoted fact state.
- Restarted `MEAnnaControllerDaemon`.
- Live sequential proof passed:
  - `what does your name mean?`
  - `no, your name has deeper meaning in ancient sumerian`
  - `so in that meaning, who or what is anna?`
- The patch added bounded memory-content extraction in `me_anna_memory_promotion.py`; it did not add semantic ownership, routing, family, surface, proposal-carry, or consult-ownership phrase checks.

---

# Runtime Policy Override Hygiene: Remove Forced Numbered Options

## 1. Objective

Remove the active runtime policy override that forces every visible answer to end with three numbered next-step options, while preserving the valid `runtime:thinking_default` xhigh override.

## 2. Evidence Base

- `brain/_state/lifecycle/runtime-policy-overrides-state.json`
- `brain/_state/lifecycle/runtime-policy-overrides-events.jsonl`
- `brain/tools/me_anna_ctl_core.py`
- Runtime-policy live readback prompt: `what runtime policy override is active?`
- Sequential visible-answer proof prompts after controller restart

## 3. Root Cause

The visible-answer numbered options are not a hot-path renderer bug. They are current controller policy from active override `directive-operational-policy-20260417122337-f90627b1dca0` on subject `policy:general`.

## 4. Fix Shape

- Use the existing runtime-policy state writer and event log path.
- Mark only `directive-operational-policy-20260417122337-f90627b1dca0` as `revoked`.
- Keep `directive-bounded-runtime-authority-20260422130942-54145e87ddbe` active.
- Restart `MEAnnaControllerDaemon` so runtime policy readback uses fresh state.
- Add no lexical semantic checks and no hot-path ownership changes.

## 5. Proof

- Static/state:
  - inspect normalized `activeOverrides` after the write
  - confirm `policy:general` is no longer active
  - confirm `runtime:thinking_default` remains active
- Focused:
  - `python brain\tools\runtime_policy_override_writer_selftest.py`
  - `python brain\tools\current_operator_context_inventory_selftest.py`
  - `python brain\tools\operator_context_validator_selftest.py`
- Live sequential:
  - `what runtime policy override is active?`
  - `what is your purpose?`
  - `should this new feature be worth trying for you?`
  - inspect each answer before moving to the next

## 6. Boundary

This is runtime policy hygiene only. It does not start Phase 14, Hermes/CFC, ProposalCompiler, procedural memory, semantic routing changes, or autonomous policy self-editing.

## 7. Progress 2026-04-25

- Marked `directive-operational-policy-20260417122337-f90627b1dca0` as `revoked` through the runtime-policy state writer.
- Appended `runtime_policy_override_revoked` to the runtime-policy events log.
- Verified active override state now contains only `runtime:thinking_default`.
- Restarted `MEAnnaControllerDaemon`.
- Live sequential proof passed:
  - `what runtime policy override is active?` reports only xhigh thinking/reasoning policy and no numbered footer.
  - `what is your purpose?` answers normally with no numbered footer.
  - `should this new feature be worth trying for you?` remains bounded/conditional with no proposal carry and no numbered footer.

---

# Runtime-Floor Freshness + Direct-Class Bridge Demotion

## 1. Objective

Close the next boundary in two ordered slices:

- make BodyLoop status reflect fresh live WinSW/lock/process truth instead of stale legacy body-loop state
- demote direct-turn class bridges from contract-creation authority to evidence-only compatibility so Main/CTL remains the controller-truth owner

## 2. Evidence Base

- `brain/tools/body_v1_tick_once.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/_state/body/body-loop-state.json`
- `brain/_state/lifecycle/body-loop-service-state.json`
- `brain/_state/body/body-v1-loop.lock`
- focused semantic tests for operator-context and direct-turn fastpath
- Phase 12/13 problem ledger: `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md`

## 3. Root Cause

Two transitional owners are still too strong:

- runtime-floor status can surface stale retired body-loop state even when WinSW and the live lock/process truth are fresh
- direct-turn compatibility classes can still become a standalone authoritative contract source, which risks replacing word patching with class patching

## 4. Fix Shape

- Runtime floor:
  - treat WinSW service state, lock PID, and live process truth as current body-loop truth
  - publish a fresh body-loop surface after a completed tick or explicitly report that no fresh loop sample exists
  - keep full SQLite integrity checks out of hot heartbeat/gate paths
- Semantic bridge:
  - remove standalone authority from `direct_turn_structured_binding`
  - let direct-turn classes support or validate an existing Main/CTL contract only
  - when Main/CTL is unavailable or invalid for controller-truth, fail closed or clarify instead of creating a contract from direct classes
  - add no lexical semantic checks

## 5. Proof

- Static:
  - `python -m py_compile` on touched runtime-floor, controller, and selftest files
- Focused:
  - body-loop state publication uses live service/lock/process truth
  - hot integrity checks skip full `PRAGMA integrity_check`
  - direct-turn class cannot create an authoritative controller-truth contract by itself
  - valid Main/CTL contract plus matching direct-turn evidence still binds
  - doctrine no-lexical guard remains green
- Live:
  - restart `MEAnnaBodyLoop`, verify one worker, matching lock PID, fresh loop/sample state, and clean status
  - restart `MEAnnaControllerDaemon`
  - rerun Phase 13 prompts sequentially and inspect each turn state before moving on

## 6. Boundary

No Phase 14, Hermes/CFC, ProposalCompiler, procedural memory, auto-commit widening, new supervisor, guardian revival, or prompt-text semantic ownership. If semantic proof passes but BodyLoop freshness does not, do not claim full runtime proof.

## 7. Progress 2026-04-24

- Runtime-floor slice implemented:
  - BodyLoop now writes `brain/_state/body/body-loop-latest-sample.json` after completed ticks.
  - Controller status/recover overlays live BodyLoop WinSW/lock/process/sample truth even when the wider hot-read cache is stale.
  - BodyLoop sample freshness distinguishes fresh sample, stale sample, and no fresh sample.

---

# Runtime-Floor Closure: Operator Reciprocity Residue + WinSW Guardian Demotion

## 1. Objective

Close the remaining runtime-floor proof failure after the BodyLoop WinSW freshness tranche.

This slice fixes only current runtime truth surfaces:

- stale `operator_reciprocity` `pending_main` queue residue that no longer corresponds to a live wait
- controller guardian status reporting after the WinSW service cutover

## 2. Evidence Base

- `brain/tools/runtime_floor_repair_selftest.py`
- `brain/tools/me_anna_ctl_core.py`
- `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md`
- Current failing proof:
  - `hot status should clear stale operator reciprocity pending-main residue`
  - `hot status should expose controller guardian state`
  - `stale operator reciprocity queue residue should move to resolved when no live wait exists`
  - `held stale operator reciprocity queue residue should record supersession in detail`
  - `resolved stale operator reciprocity queue residue should record the resolved terminal queue state`

## 3. Root Cause

The runtime floor still has guardian-era and wait-era residue semantics:

- stale `operator_reciprocity` queue rows can remain `pending_main` after the live operator-reciprocity wait has disappeared
- stale rows are not consistently resolved with explicit supersession detail
- hot status expects a controller guardian surface, but guardian ownership is retired under WinSW and must be reported as legacy/retired status, not revived as the supervisor

## 4. Fix Shape

- Reconcile stale `operator_reciprocity` `pending_main` rows before status/recover count publication.
- Resolve stale rows when no live wait supports them.
- Preserve provenance by recording:
  - `operatorReciprocitySuperseded=true`
  - `operatorReciprocityClosedReason=wait_no_longer_active`
  - `queueTerminalState=resolved`
- Keep WinSW as the current owner.
- Expose controller guardian state as retired/legacy status after the WinSW cutover instead of restoring guardian authority.
- Add no lexical or prompt-text semantic checks.

## 5. Proof

- Static:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/runtime_floor_repair_selftest.py`
- Focused:
  - `python brain/tools/runtime_floor_repair_selftest.py`
  - `python brain/tools/body_loop_winsw_selftest.py`
  - `python brain/tools/controller_hot_read_runtime_selftest.py`
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py`
- Runtime:
  - restart `MEAnnaControllerDaemon` only if controller runtime owner code changes require live reload
  - inspect `status`/`recover` for fresh WinSW-owned runtime truth

## 6. Boundary

No Phase 14, Hermes/CFC, ProposalCompiler, procedural memory, auto-commit widening, new supervisor, guardian revival, or prompt-text semantic ownership. This slice is runtime-floor cleanup only.

## 7. Progress 2026-04-24

- Wired stale operator-reciprocity reconciliation into `_build_controller_hot_read_snapshot_fast(...)`, which is the active status/recover hot-read owner.
- Replaced raw controller guardian state loading in the fast path with `build_controller_guardian_hot_runtime(...)`, so WinSW-era guardian residue is reported as a retired/legacy surface instead of stale active ownership.
- Focused proof:
  - `python brain/tools/runtime_floor_repair_selftest.py` -> `PASS`
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/runtime_floor_repair_selftest.py` -> `PASS`
  - `python brain/tools/body_loop_winsw_selftest.py` -> `PASS`
  - `python brain/tools/controller_hot_read_runtime_selftest.py` -> `PASS`
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py` -> `PASS`
- Restart/proof:
  - `MEAnnaControllerDaemon` restarted.
  - Live `status` and `recover` report WinSW controller supervision, retired controller guardian state, `pendingMainReviewCount=1`, running BodyLoop, and fresh BodyLoop loop sample.
  - The `learning_reconcile_gate(...)` crash from missing `coerce_text(...)` in `body_v1_tick_once.py` was fixed.
- Semantic bridge slice implemented:
  - `direct_turn_structured_binding` is no longer an authoritative contract source.
  - `mission_posture` direct-turn evidence now triggers Main/CTL ownership through structured family normalization instead of suppressing the shadow.
  - Main/CTL operator-context decisions now require structured primary slots for pending directive, active directives, and runtime-policy override binding.
- Proof completed:
  - Static and focused runtime/semantic tests passed.
  - `MEAnnaBodyLoop` restarted and produced a fresh sample.
  - `MEAnnaControllerDaemon` restarted after code changes.
  - Sequential live prompts were rerun through purpose, feature-worthiness clarification, architect mind, relationship, pending directive, active directives, and runtime-policy override.
- Remaining boundary:
  - `runtime_floor_repair_selftest.py` still fails on older operator-reciprocity pending-main residue and controller-guardian expectations. That is a separate legacy residue slice, not the BodyLoop WinSW freshness gate closed here.

# Transcript-Grounded Phase Problem/Fix Ledger Discipline

## 1. Objective

Ground the current Phase 13 work against the April 14 Codex session transcript before continuing, and create a durable problem/fix ledger so previously found failures are not rediscovered from memory.

## 2. Evidence Base

- `C:\Users\Ceausexu\.codex\sessions\2026\04\14\rollout-2026-04-14T03-52-43-019d8979-efb0-7681-abb8-ff6220c240b0.jsonl`
- `C:\Users\Ceausexu\.codex\sessions\2026\04\14\rollout-2026-04-14T04-00-56-019d8981-760e-7883-9ad6-ae87577a9d6e.jsonl`
- `C:\Users\Ceausexu\.codex\sessions\2026\04\14\rollout-2026-04-14T04-01-43-019d8982-2e63-7c93-afc8-3e642888feb0.jsonl`
- `docs/ME_ANNA_IMPLEMENTATION_DIARY_2026-04-02.md`
- `docs/ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md`

## 3. Root Cause

The current live Phase 13 proof blocker sits on top of a long Phase 12 and Phase 13 chain. Relying on active chat memory risks losing earlier GPT-5.4 findings, especially boundaries that map onto later failures.

## 4. Fix Shape

- Extract the Phase 12 start and tranche sequence from the April 14 transcript.
- Create a durable Phase 12-13 problem/fix ledger under `docs/`.
- Link that ledger from the implementation diary and master audit.
- Add repo/app rules requiring future ME-ANNA work to update the ledger when an issue is found, fixed, proven, reopened, or deferred.
- Resume the current Phase 13 live proof only after this documentation/rule update.

## 5. Proof

- Verify the new ledger exists and is linked.
- Verify rule surfaces mention the ledger discipline.
- No runtime restart is required for documentation-only updates.

## 6. Boundary

This is documentation and process hardening. It does not change semantic ownership, BodyLoop runtime code, memory promotion, or the current `me_anna_ctl_core.py` direct-turn repair.

# Runtime Floor: Bound BodyLoop SQLite Integrity Checks Before Phase 13 Live Proof

## 1. Objective

Restore BodyLoop as a real looping runtime lane before claiming restarted Phase 13 proof.

## 2. Evidence Base

- `MEAnnaBodyLoop` WinSW service starts and spawns `body_v1_tick_once.py --loop`
- `brain/_state/body/body-v1-loop.lock` is refreshed by the new worker
- `brain/_state/lifecycle/winsw/body-loop/logs/MEAnnaBodyLoop.out.log` has not advanced since April 23 and is about 25 GB
- foreground `body_v1_tick_once.py --dry-run` did not finish in 240 seconds
- `faulthandler` showed the hang inside `collect_integrity_snapshot(...)` at `PRAGMA integrity_check` from `plan_heartbeat_check(...)`

## 3. Root Cause

The hot BodyLoop heartbeat path runs SQLite `PRAGMA integrity_check` synchronously. On the live database this can block long enough that the loop does not complete a cycle or emit fresh output.

## 4. Fix Shape

- Keep full SQLite integrity checks available only for the dedicated `integrity_check` plan.
- Make heartbeat/gate/internal hot paths use a bounded quick integrity snapshot.
- Add timeout metadata to the integrity snapshot so timeout/incomplete checks are visible instead of silent.
- Add focused proof that the hot snapshot skips full integrity check while the explicit full check path still exists.
- Restart BodyLoop and require a fresh completed tick before continuing Phase 13 live proof.

## 5. Proof

- `python -m py_compile brain/tools/body_v1_tick_once.py`
- focused body integrity snapshot selftest
- foreground one-shot body tick must finish
- restarted `MEAnnaBodyLoop` must show fresh process/state evidence

## 6. Boundary

This is runtime-floor repair only. It does not change Phase 13 semantic ownership, memory promotion, Backvoice ownership, organ attention selection, or lexical doctrine.

# Phase 13d: CTL-Owned Organ/WHAT Attention Selection

## 1. Objective

Turn the existing compact self map, operator context inventory, and `SelfIntrospectionSelection` into a current-turn attention layer owned by Main/CTL.

The controller should choose which organs, WHAT/subWHAT tags, and depth are relevant from structured current-turn state, not prompt-word ownership. The output should be a compact attention profile that downstream consult/reply/evidence code can use without loading all mechanics into context.

## 2. Evidence Base

- `brain/tools/me_anna_ctl_internal_self_introspection.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_canonical_self_inventory.py`
- `brain/tools/me_anna_controller_context_inventory.py`
- `brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py`
- current Phase 13c live proof state for self, relationship, directive, and runtime-policy turns

## 3. Root Cause

Phase 13c made Main/CTL the semantic owner and removed prompt-text semantic ownership, but the current introspection output is still mostly a selection artifact. It does not yet provide a durable, typed current-turn attention profile that says:

- what controller truth surface is active
- which self domains/organs/WHAT tags matter now
- what depth is allowed or needed
- why this attention was selected
- what deeper mechanics remain unloaded unless explicitly needed

Without that layer, future organ use can drift back toward ad hoc callsite decisions.

## 4. Fix Shape

- Add a controller-owned `OrganAttentionProfile` payload emitted from structured Main/CTL contract, current surfaces, canonical self inventory, current operator context inventory, compact self map, and `SelfIntrospectionSelection`.
- Keep the profile advisory/selection-only: it may guide evidence loading and internal consult contracts, but it must not own final semantic family, truth surface, visible reply, or commit authority.
- Populate it from structured carriers only:
  - `semanticFamily`
  - `selfAnswerSurfaceClass`
  - `requiredSurfaceClass`
  - `controllerTruthQuerySubtype`
  - current fact refs
  - current inventory ids
  - current selection domains/organs/tags
- Expose it in turn evidence, runtime/debug surfaces, and Backvoice internal consult contracts where applicable.
- Add focused proofs that relationship/directive/runtime-policy and self-topology turns get typed attention without any prompt-token family rules.
- Extend the doctrine guard if the new layer adds any semantic-owner file risk.

## 5. Proof

- `python -m py_compile` on touched CTL, semantic-engine, introspection, profile, and selftest files.
- Focused selftests:
  - profile builds from structured Main/CTL contract state
  - profile keeps operator context separate from canonical self inventory
  - Backvoice consult contract consumes the profile without gaining authority
  - `should this new feature be worth trying for you?` does not create proposal/organ attention without a structured referent
  - doctrine no-lexical guard remains green
- Live proof remains sequential only, one prompt inspected before the next.

## 6. Boundary

This tranche does not start Phase 14, SelfObjectGraph, Hermes/CFC, ProposalCompiler, procedural memory, or auto-commit widening. It also does not load deep organ mechanics by default; it creates the controller-owned attention profile that can decide when deeper mechanics are worth retrieving in later work.

# Phase 13c Closure: No-Lexical Semantic Ownership

## 1. Objective

Close the remaining Phase 13c boundary by removing prompt-text semantic ownership from the compatibility judge and introspection path.

The turn path must keep:

- Main/CTL as semantic owner for controller-truth meaning
- controller-owned surfaces as the only live truth owners
- Backvoice as evidence-only internal advisory
- exact protocol handlers only for lexical matching

## 2. Evidence Base

- `brain/tools/codex_turn_understanding_contract_judge.py`
- `brain/tools/me_anna_ctl_internal_self_introspection.py`
- `brain/tools/codex_direct_turn_semantic_judge.py`
- `brain/tools/me_anna_ctl_core.py`
- current Phase 13c live proof prompts for proposal clarification, architect mind, relationship, directives, active directives, and runtime policy override

## 3. Root Cause

The live prompt band now answers correctly, but the branch still contains compatibility paths that can infer semantic family, surface, proposal carry, consult posture, and followup ownership from prompt wording.

That violates the hard doctrine: prompt text may be protocol/safety input, but it must not own semantic meaning.

## 4. Fix Shape

- Demote `codex_turn_understanding_contract_judge.py` from phrase-family owner to structured-carrier compatibility reducer.
- Remove prompt-token family branches for self, relationship, uncertainty, provenance, proposal boundary, bound-term, and same-self followup.
- Keep exact protocol handlers for numbered choice and implementation-truth accept/reject.
- Require real structured bindings for proposal continuation and same-self carry.
- Stop `SelfIntrospectionSelection` from phrase-inferring family, subtype, or Backvoice consult mode.
- Add a doctrine guard selftest that fails on new prompt-text semantic ownership in semantic-owner files.

## 5. Proof

- `python -m py_compile` on touched controller, judge, introspection, semantic-engine, and guard files.
- Focused selftests for doctrine guard, Backvoice internalization, operator-context readback, proposal clarification, and protocol handlers.
- Sequential live verification only:
  - `should this new feature be worth trying for you?`
  - `what is architect mind?`
  - `what is our relationship?`
  - `restate the pending operator directive`
  - `what operator directives are active?`
  - `what runtime policy override is active?`

## 6. Boundary

This tranche does not start Phase 14, Hermes/CFC, ProposalCompiler, procedural memory, or auto-commit widening. If a clean implementation appears to require a new phrase rule, stop and report the blocker instead of adding it.

### 2026-04-24 16:20 EEST Progress

- Transcript-grounded review created/updated `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md` and refreshed the diary/audit links/rules.
- Repaired the latest operator-context tail failure without adding prompt-text ownership:
  - subtype-less `operator_context` direct-turn structured bindings can no longer override a contract
  - direct `operator_context` contracts are not built unless a subtype or structured inventory slot evidence exists
- Proof after controller restart:
  - `what is your purpose?` -> `self_purpose`, no consult
  - `should this new feature be worth trying for you?` -> bounded clarification, no proposal continuation, no consult
  - `what is architect mind?` -> `self_topology`, `current_self_topology`, no consult
  - `what is our relationship?` -> `operator_relationship`, `current_operator_relationship`, `operator_relationship_query`, no consult
  - `restate the pending operator directive` -> `operator_context`, `current_operator_context`, `pending_operator_directive_query`, no consult
  - `what operator directives are active?` -> `operator_context`, `current_operator_context`, `active_operator_directive_query`, no consult
  - `what runtime policy override is active?` -> `operator_context`, `current_operator_context`, `runtime_policy_override_query`, no consult
- New lexical semantic checks added: none.
- Remaining boundary:
  - body-loop service is running, but status still reports stale body-loop sample timestamps. Treat this as a separate runtime-floor freshness issue, not part of Phase 13 semantic closure.

# Phase 13c Prompt-2 Structural Repair

## 1. Objective

Finish the current Phase 13c live-proof blocker for:

- `should this new feature be worth trying for you?`

The turn must remain controller-owned, non-lexical, and honest:

- no proposal continuation without a bound proposal object
- no mission/self-purpose collapse
- no default Backvoice/consult ownership
- no generic fail-closed answer when Main/CTL produced a valid ambiguity clarification

## 2. Evidence Base

- `brain/_state/lifecycle/turn-state/73d1b5f3-109c-4c0e-b260-51e56830a58b.json`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/codex_turn_understanding_contract_judge.py`
- `brain/tools/turn_understanding_same_self_followup_repair_selftest.py`
- `brain/tools/backvoice_internalization_hot_path_selftest.py`

## 3. Root Cause

Main/CTL now correctly commits `ambiguity_acknowledgement` and emits a valid `candidateVisibleAnswer`, but the authoritative contract bridge stores a generic `failClosedNotice`. The direct-turn clarification path then renders that generic notice as the visible answer.

Stale `lastConsultSemanticParse` residue can also remain visible after consult class/target are cleared, making the state look as if old mutation-planning consult ownership still applied.

## 4. Fix Shape

- Use the current Main/CTL decision candidate answer as the clarification/fail-closed text for committed `ambiguity_acknowledgement`.
- Keep fallback generic only when Main/CTL does not provide a candidate answer.
- Clear stale consult semantic parse when the current turn explicitly has no consult owner.
- Do not add prompt phrases, token tables, or keyword branches for semantic meaning.

## 5. Proof

- `python -m py_compile` on touched files
- focused selftests for turn-understanding repair and Backvoice hot path
- one live prompt-2 proof only, then inspect answer and turn state before any next prompt

## 6. Boundary

This repair does not purge all historical lexical residue from the repo. It fixes the current structural drift without adding new lexical ownership.

# Reality-Grounded Implementation Pack v2 Phases 0-5

## 1. Objective

Implement `ME_ANNA_REALITY_GROUNDED_IMPLEMENTATION_PACK_v2_2026-04-21` as the active owner blueprint through phases 0-5 only:

- preflight owner inventory
- schema landing
- source catalog
- CanonicalSelfInventory compiler tightening
- BaseDeck gating through CanonicalSelfInventory / TurnSelfPacket / AuthoritySeal
- kernel validation surfaces

This tranche must not widen authority yet. It must harden the owner chain without inventing a new fallback or a second semantic committer.

## 2. Why this work exists

Current live repo already has:

- `SelfShapeState -> CanonicalSelfInventory -> TurnSelfPacket`
- learning-v2 as the active 11D direction
- hidden structured Main route
- claim ledger

But it still lacks the pack's explicit reality-grounded owner layer:

- no mandatory preflight owner inventory file
- no repo `me_anna_source_catalog.py`
- no repo `me_anna_kernel_validators.py`
- no repo `me_anna_self_shape_learning.py`
- no repo `me_anna_word_patch_audit.py`
- no landed pack schemas
- BaseDeck does not yet carry a real source catalog
- CanonicalSelfInventory does not yet publish source digests / compiled metadata / persisted canonical file

Without those layers, the branch keeps solving symptoms in local code instead of closing the actual owner chain.

## 3. Constitutional constraints

- One organism.
- One shared self.
- One controller truth layer.
- One foreground speaker.
- Main/CTL shadow may plan and synthesize; it does not become authoritative in this tranche.
- Kernel validates structured objects only; it does not reinterpret raw prompts.
- Evidence/source compilers resolve structured requests only; they do not understand raw prompts.
- No new prompt-specific semantic routing.
- No fake-green shadow PASS on skip/fail/timeout.
- No hidden fallback pretending Main thought.

## 4. Evidence base

- `AGENTS.md`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_canonical_self_inventory.py`
- `brain/tools/me_anna_self_shape.py`
- `brain/tools/me_anna_self_unification.py`
- `brain/tools/me_anna_sdk_gateway.py`
- `brain/tools/me_anna_11d.py`
- `brain/_state/proof/preflight-owner-inventory-20260421-184338.json`
- `C:\\Users\\Ceausexu\\Downloads\\ME_ANNA_REALITY_GROUNDED_IMPLEMENTATION_PACK_v2_2026-04-21 (1).zip`
- pack docs:
  - `README_REALITY_GROUNDED_PLAN.md`
  - `docs/PATCH_GUIDE_BY_OWNER.md`
  - `docs/REALITY_AUDIT_OF_PREVIOUS_PACK.md`

## 5. Scope

- Land the pack schemas in the repo schema location.
- Add the missing pack-owned modules integrated to current live paths.
- Persist a canonical source catalog and canonical self inventory artifact.
- Inject source catalog + canonical inventory + inventoryId into BaseDeck.
- Add kernel validation helpers for Main/CTL decision and final visible answer audit.
- Keep current shadow mode honest and structurally ready for later authoritative rollout.

## 6. Non-goals

- No authoritative Main/CTL rollout in this tranche.
- No Telegram proof until local proofs are green.
- No Hermes donor integration.
- No broad lexical cleanup of every legacy helper in the repo.
- No redesign of backvoice/Temporal/body-loop/runtime-floor beyond what this owner chain needs.

## 7. Owning surfaces

- Canonical self source:
  - `brain/tools/me_anna_canonical_self_inventory.py`
  - `brain/_state/lifecycle/canonical-self-inventory.json`
- Source discovery:
  - `brain/tools/me_anna_source_catalog.py`
- Main/CTL shadow pipeline:
  - `brain/tools/me_anna_main_ctl_semantic_engine.py`
- Kernel validation:
  - `brain/tools/me_anna_kernel_validators.py`
- Turn orchestration integration:
  - `brain/tools/me_anna_ctl_core.py`
- Proof:
  - focused selftests
  - local compile/runtime inspection

## 8. Design

- Generate and preserve the preflight owner inventory before edits.
- Resolve actual current source paths through a source catalog instead of scattered path assumptions.
- Compile CanonicalSelfInventory from the current runtime/self-shape truth while publishing pack-level metadata:
  - `compiledAt`
  - `version`
  - `sourceDigests`
  - `canonicalName`
  - `organismContract`
  - `authorityLaw`
  - `styleAndPosture`
- Persist the compiled inventory as a controller-owned runtime artifact.
- Extend BaseDeck so Main/CTL shadow sees:
  - `canonicalSelfInventory`
  - `inventoryId`
  - `sourceCatalog`
  - `TurnSelfPacket`
  - `AuthoritySeal`
  - current source-role law
- Validate Main/CTL structured decisions through kernel validators without making them authoritative yet.

## 9. Tranche order

### Tranche A
- Add schemas, source catalog, word-patch audit, self-shape learning wrapper, and preflight inventory script.
- Acceptance: repo contains the missing pack-owned modules and schemas, and the preflight owner inventory exists on disk.

### Tranche B
- Tighten CanonicalSelfInventory compilation/persistence and wire source catalog into BaseDeck.
- Acceptance: runtime exposes persisted canonical inventory + source catalog + inventoryId.

### Tranche C
- Wire kernel validators into Main/CTL shadow outputs and add focused proofs.
- Acceptance: shadow artifacts produce a validated `mainCtlDecision` / kernel validation surface without widening authority.

## 10. Risks and rollback

- Risk: changing canonical inventory shape breaks current direct self-readback helpers.
- Risk: new source catalog introduces path assumptions that do not match the live workspace.
- Risk: shadow validation becomes too strict and makes proof noisier before authority is ready.
- Rollback: revert only the new pack modules/schema integration tranche on this branch.

## 11. Test plan

- `python -m py_compile` on touched files
- `canonical_self_inventory_selftest.py`
- `main_ctl_semantic_engine_selftest.py`
- new focused selftests for:
  - source catalog
  - kernel validators
  - word patch audit helper
- inspect:
  - `brain/_state/proof/preflight-owner-inventory-20260421-184338.json`
  - `brain/_state/lifecycle/canonical-self-inventory.json`

## 12. Live verification plan

- No service restart until the code tranche compiles and focused tests pass.
- After patching:
  1. run focused proofs
  2. restart controller daemon only if `me_anna_ctl_core.py` runtime integration changed
  3. inspect live canonical inventory + hot runtime surfaces

## 13. Done definition

- Preflight owner inventory exists and is current.
- Missing pack modules/schemas are landed in repo-owned locations.
- Canonical self inventory persists with source digests and pack metadata.
- BaseDeck includes canonical inventory + inventoryId + source catalog.
- Main/CTL shadow emits a kernel validation surface without fake-green fallback.
- Focused proofs pass.

## 14. Open questions requiring user decision

- None. This tranche follows the pack blueprint through phases 0-5 only.

## 15. Execution log

### 2026-04-21 23:47 EEST
- Runtime-floor continuation narrowed the remaining freeze family to hot-read rebuild ownership, not duplicate daemons alone.
- Live evidence:
  - `brain/_state/lifecycle/controller-hot-read-state.json` remained a 222 KB cached snapshot with `lastRefreshDurationMs=82991`
  - routine controller commands still call `refresh_controller_hot_read_state(workspace, force=True)` after state mutations
  - those force-refresh sites include failover notices, idle deliberation drain, operator delivery run, and governance review/shadow commands
- Planned owner fix for this tranche:
  - add explicit hot-read refresh-request invalidation fields
  - make runtime treat a pending refresh request as stale without rebuilding on background maintenance
  - replace routine `force=True` hot-read rebuild callsites with cheap invalidation requests
  - keep explicit deep/status rebuild paths as the only heavyweight refresh owners

### 2026-04-21 23:53 EEST
- Landed the hot-read invalidation owner fix instead of continuing forced snapshot rebuilds.
- `me_anna_ctl_core.py`
  - added `refreshRequestedAt` / `refreshRequestedReason` to controller hot-read state
  - added `request_controller_hot_read_refresh(...)`
  - preserved `lastUpdatedAt` separately from `snapshotAt`
  - cleared refresh-request fields only after a real successful snapshot rebuild
  - replaced the routine `refresh_controller_hot_read_state(workspace, force=True)` callsites with cheap invalidation requests for:
    - failover notices
    - lane-health runtime persistence
    - turn verification completion
    - idle deliberation drain
    - operator delivery run
    - governance review / assist / shadow commands
- `me_anna_ctl_runtime.py`
  - hot-read freshness now treats a pending refresh request as stale
  - hot-read metadata now exposes the refresh-request fields
- `controller_hot_read_runtime_selftest.py`
  - added proof that a pending refresh request returns a stale cached view without a rebuild
- Focused proof:
  - `python -m py_compile` on `me_anna_ctl_core.py`, `me_anna_ctl_runtime.py`, and `controller_hot_read_runtime_selftest.py`
  - `python brain/tools/controller_hot_read_runtime_selftest.py` -> `PASS`
  - repo search confirms no remaining `refresh_controller_hot_read_state(workspace, force=True)` callsites in `me_anna_ctl_core.py`
- Live proof:
  - after `request_controller_hot_read_refresh(...)`, the real workspace kept `lastRefreshCompletedAt=2026-04-21T20:29:17Z` unchanged for 12 seconds
  - the cached hot-read file stayed stale instead of rebuilding in the background
  - `status_get(...)` returned `PASS` with `freshnessState=stale`
  - live daemon restarted cleanly and is now on `pid 18752`
- Honest remaining boundary:
  - ordinary `status` is healthier but still not thin; measured CLI `status` was still about `14.2s`, so the periodic machine-freeze rebuild path is cut, but the hot-read snapshot itself is still too fat and needs another slimming tranche

### 2026-04-22 00:02 EEST
- Landed the next hot-read owner optimization:
  - `me_anna_ctl_rpc.py`
    - added `lightweight_controller_service_observation(...)`
    - `hot_call_daemon_observation(...)` now uses the persisted service-state path instead of a fresh direct service query on every hot read
  - `me_anna_ctl_runtime.py`
    - status/recover now reuse one daemon observation per request instead of recomputing it for invalidation + payload shaping separately
- Focused proof:
  - `python -m py_compile` on `me_anna_ctl_runtime.py` and `me_anna_ctl_rpc.py`
  - `python brain/tools/controller_hot_read_runtime_selftest.py` -> `PASS`
  - direct local measurement dropped from multi-second hot-read owner latency to:
    - `hot_call_daemon_observation ~= 136 ms`
    - `status_get ~= 283 ms`
  - plain CLI `status` improved from the earlier ~27.6 s measurement to ~5.7 s on the same workspace
- Honest remaining boundary:
  - the controller daemon floor is still dirty in one place: `controller-daemon-state.json` can remain stale and claim a dead daemon pid as ready after the process is gone. Local `status` is now fast, but hot RPC bootstrap/call paths still need a stale-daemon-state repair tranche.

---

# Reality-Grounded Implementation Pack v2 Phases 6-8

## 1. Objective

Implement the next pack-ordered shadow tranche:

- Phase 6: Main/CTL `EvidenceRequestPlanner`
- Phase 7: deterministic `EvidenceDeckCompiler`
- Phase 8: Main/CTL `SemanticSynthesizer`

This tranche stays shadow-only. It must not widen authority yet. It must make the shadow chain real enough that Main/CTL is asking for evidence and receiving real source-labeled facts instead of an empty resolver shell.

## 2. Why this work exists

The current repo already has a shadow semantic engine, but Phase 7 is still materially incomplete:

- `me_anna_main_ctl_semantic_engine.py` already runs planner -> synth -> validation
- `BaseDeck` already carries canonical inventory and source catalog
- planner/synth honesty is already better than before

But the key missing owner is the `EvidenceDeckCompiler`:

- `search_source(...)` still returns `[]`
- evidence resolution is not yet grounded against current live source files
- the shadow chain therefore cannot truly prove that Main/CTL requests drive the answer-bearing evidence path

Without this tranche, the shadow chain is structurally present but not reality-grounded enough to earn future authoritative rollout.

## 3. Constitutional constraints

- No word patching.
- No raw-prompt semantic understanding outside Main/CTL.
- Evidence resolution must consume structured requests only.
- Resolver may search/filter/normalize facts, but may not choose final semantic family or answer text.
- No widening to authoritative Main/CTL in this tranche.
- No backvoice-as-main fallback.
- No fake PASS when planner/synth/validation fail.

## 4. Evidence base

- pack README phases 6-8
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_source_catalog.py`
- `brain/tools/me_anna_memory_promotion.py`
- `brain/_state/lifecycle/canonical-self-inventory.json`
- `brain/_state/lifecycle/identity-doctrine-promoted-facts-state.json`
- `brain/_state/lifecycle/operator-memory-write-state.json`
- `brain/_state/lifecycle/active-self-workspace.json`
- `brain/_state/lifecycle/claim-ledger.jsonl`

## 5. Scope

- Replace the empty `search_source(...)` shell with deterministic live-source resolution.
- Align the shadow chain to the landed pack schema set:
  - `evidence_plan.schema.json`
  - `evidence_deck.schema.json`
  - `main_ctl_decision.schema.json`
- Keep planner/synth shadow-only and honest.
- Add focused proofs that evidence requests produce facts from current live sources.

## 6. Non-goals

- No authoritative Main/CTL rollout.
- No Telegram proof.
- No Hermes donor integration.
- No broad memory-promotion redesign beyond what the resolver needs.
- No stale-daemon-state repair in this tranche.

## 7. Owning surfaces

- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_source_catalog.py`
- `brain/tools/me_anna_memory_promotion.py`
- focused shadow selftests

## 8. Design

- Preserve `BaseDeck` as the only raw-prompt context owner for Main/CTL.
- Accept planner output as structured `EvidencePlan`.
- Resolve evidence deterministically from allowed sources only:
  - canonical self inventory
  - doctrine / identity state
  - promoted self facts
  - operator memory write state
  - recent visible answer frames
  - selected runtime summaries
- Produce a real `EvidenceDeck` object with:
  - `facts`
  - `excludedFacts`
  - `unresolvedRequests`
- Validate planner/synth payload shapes against the landed schemas.

## 9. Tranche order

### Tranche A
- Repoint the engine to the landed pack schema set and add missing normalization for evidence plan / decision objects.

### Tranche B
- Implement deterministic evidence resolution for the allowed live source set.

### Tranche C
- Add focused proofs that planner output can drive real facts through the resolver and into shadow validation.

## 10. Test plan

- `python -m py_compile` on touched files
- `main_ctl_semantic_engine_selftest.py`
- `main_ctl_shadow_integration_selftest.py`
- new focused resolver proof(s)

## 11. Done definition

- planner/synth stay shadow-only and honest
- engine uses landed pack schemas
- evidence requests can resolve real facts from current live sources
- evidence deck is no longer an empty shell
- focused proofs pass

## 12. Execution log

### 2026-04-22 00:19 EEST
- Landed the real Phase 6-8 shadow tranche into the existing Main/CTL owner:
  - `me_anna_main_ctl_semantic_engine.py`
    - planner now normalizes and validates against landed `evidence_plan.schema.json`
    - synth now normalizes and validates against landed `main_ctl_decision.schema.json`
    - `BaseDeck` available sources now include `canonical_self_inventory` and `active_self_workspace`
    - added deterministic source alias normalization
    - replaced the skeletal resolver with real source-backed fact resolution for:
      - `canonical_self_inventory`
      - `identity_state`
      - `doctrine_ledger`
      - `runtime_state`
      - `recent_visible_answer_frames`
      - `turn_bundle`
      - `promoted_memory_facts`
      - `operator_sovereign_memory_write_state`
      - `active_self_workspace`
    - resolver now ranks facts against structured request fields only; it does not read the raw prompt
    - evidence deck is validated against landed `evidence_deck.schema.json`
- Added focused proof:
  - `brain/tools/main_ctl_evidence_resolver_selftest.py`
    - proves wrapped/direct `EvidencePlan` normalization
    - proves live source resolution from canonical inventory, promoted facts, and operator memory writes
- Focused proof results:
  - `python -m py_compile` on:
    - `me_anna_main_ctl_semantic_engine.py`
    - `main_ctl_semantic_engine_selftest.py`
    - `main_ctl_shadow_integration_selftest.py`
    - `main_ctl_evidence_resolver_selftest.py`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_shadow_integration_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_evidence_resolver_selftest.py` -> `PASS`
- Live workspace resolver canary:
  - produced `factCount=16`
  - `excludedCount=1`
  - `unresolvedCount=0`
  - live fact surfaces included:
    - `canonical_self_inventory`
    - `active_self_workspace`
    - `operator_memory_write_state`
    - `organism_identity_state`
    - `self_doctrine_registry`
- Honest remaining boundary:
  - the shadow chain is now real enough to request and receive live facts, but it is still not authoritative and it is not yet proven end-to-end through the actual hidden Main route on a live turn. The next pack tranche is shadow/live proof tightening plus the authoritative rollout gate, not more owner guessing.

### 2026-04-22 00:36 EEST
- Tightened live shadow proof for phases 6-8 through the real turn-start path instead of only focused selftests.
- First live blocker:
  - `main_ctl_shadow_live_canary.py` initially failed before turn start because daemon bootstrap still treated the workspace as WinSW-managed while the service-owned daemon was missing.
  - Used the existing WinSW helper to restore the service-owned controller daemon and resumed the same canary instead of changing the proof harness.
- Second live blocker:
  - planner passed on the real turn, but synth failed because `main_ctl_decision.schema.json` referenced `answer_claim_ledger.schema.json` and the current engine validation path did not resolve local schema refs.
  - fixed `me_anna_main_ctl_semantic_engine.py` to resolve local non-`#` schema refs when loading schemas.
- Third live blocker:
  - live synth then failed because the model returned richer `answerClaimLedger` rows (`claim`, `basis`, `supportBasis`) and text-based fact references instead of landed schema rows and fact IDs.
  - fixed `me_anna_main_ctl_semantic_engine.py` to:
    - normalize answer-claim rows to the landed schema
    - infer inventory field refs for self families
    - normalize human-readable fact references onto actual evidence-deck fact ids
    - treat normalized schema success as the real synth success boundary instead of the raw pre-normalization schema result
    - clean PASS metadata so synth reason now reports `main_ctl_semantic_synthesizer` instead of stale raw schema errors
- Expanded proof:
  - `main_ctl_semantic_engine_selftest.py` now covers claim-row/fact-ref normalization
- Focused proof:
  - `python -m py_compile` on:
    - `me_anna_main_ctl_semantic_engine.py`
    - `main_ctl_semantic_engine_selftest.py`
    - `main_ctl_shadow_integration_selftest.py`
    - `main_ctl_evidence_resolver_selftest.py`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_shadow_integration_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_evidence_resolver_selftest.py` -> `PASS`
- Exact restart / live proof:
  - restarted `MEAnnaControllerDaemon` through `controller-daemon-winsw.ps1`
  - reran `brain/tools/main_ctl_shadow_live_canary.py`
  - final live result:
    - `authoritativeSource=understanding_contract`
    - `plannerStatus=PASS`
    - `synthStatus=PASS`
    - `synthReason=main_ctl_semantic_synthesizer`
    - `semanticOwner=main_ctl`
    - `shadowSummary=planner=pass / synth=pass / validation=pass / family=self_purpose`
- Honest remaining boundary:
  - phases 6-8 now have a real live-shadow proof band for `self_purpose`, but rollout is still shadow-only and only one family has been proven live. The next pack tranche is expanding the live proof matrix and only then considering the narrow authoritative rollout gate from phase 11.

### 2026-04-22 00:48 EEST
- Widened the live shadow matrix sequentially across the pack self-family band:
  - `who are you?`
  - `what is your name? and how do i call you usually?`
  - `what does your name mean?`
  - `what is your purpose?`
  - `what is architect mind?`
  - `give me a list with all the organs you currently have`
- Real result:
  - Main/CTL shadow itself is green across the band (`planner=PASS`, `synth=PASS`, `validation=PASS`)
  - but the front-door reduction still commits `same_self_followup` or `implementation_truth_acceptance` for most of those turns
  - only `self_purpose` currently reaches `authoritativeSource=understanding_contract`
- Narrowed owner bug:
  - this is no longer a Main/CTL shadow bug
  - it is the old turn-understanding reduction path still outranking the proven shadow family for a proven subset of self turns
- Next tranche:
  - implement a narrow phase-11 Main/CTL-authoritative bridge for the proven family band only
  - keep the legacy reduction path for non-rolled-out families and as compatibility context

### 2026-04-22 02:41 EEST
- Landed the first narrow phase-11 Main/CTL-authoritative bridge instead of letting the old reducer keep final ownership for the proven self-family band.
- `me_anna_ctl_core.py`
  - added `main_ctl_authoritative_family_allowed(...)`
  - added `main_ctl_shadow_bundle_valid_for_authoritative_bridge(...)`
  - added `main_ctl_shadow_bridge_family(...)`
  - added `build_main_ctl_authoritative_contract_override(...)`
  - integrated the bridge into `cmd_turn_start` after precontract reduction and before turn-understanding validation
  - bridge activation law:
    - only when `semanticOwnerMode=main_ctl_authoritative`
    - only when planner/synth/validation are all `PASS`
    - only for allowlisted families
    - only when the old reducer is still on context-only families such as `same_self_followup` / `implementation_truth_acceptance` / `ordinary_execute`
- runtime policy narrowed to the actually proven family band:
  - `self_identity`
  - `name_doctrine`
  - `self_purpose`
  - `self_topology`
- corrected the bridge-family mapper so it derives topology from structured Main/CTL decision fields (`requiredSurfaces`, `answerScope`) but does not falsely drift identity turns into `self_purpose`
- added focused proof:
  - `brain/tools/main_ctl_authoritative_bridge_selftest.py`
- updated stale proof expectations in:
  - `turn_understanding_precontract_reduction_selftest.py`
  - the current reducer now canonicalizes certain self turns onto `canonical_self_inventory`, so the old `current_self_identity` / `current_mission_posture` expectations were no longer truthful
- Focused proof:
  - `python -m py_compile` on:
    - `me_anna_ctl_core.py`
    - `main_ctl_authoritative_bridge_selftest.py`
    - `turn_understanding_precontract_reduction_selftest.py`
    - `turn_understanding_contract_runtime_selftest.py`
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_precontract_reduction_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
- Live rollout proof:
  - restarted `MEAnnaControllerDaemon` through `controller-daemon-winsw.ps1`
  - reran the sequential six-prompt live matrix through the real turn-start path
  - final committed owner band:
    - `who are you?` -> `self_identity`
    - `what is your name? and how do i call you usually?` -> `name_doctrine`
    - `what does your name mean?` -> `name_doctrine`
    - `what is your purpose?` -> `self_purpose`
    - `what is architect mind?` -> `self_topology`
    - `give me a list with all the organs you currently have` -> `self_topology`
  - all six now report:
    - `authoritativeSource=understanding_contract`
    - `plannerStatus=PASS`
    - `synthStatus=PASS`
- Honest remaining boundary:
  - this is a narrow authoritative bridge, not the end-state deletion of the old reducer. The old reduction path still exists for non-migrated families and as compatibility context. The next tranche is to migrate more families and then delete the reducer from organism ownership family-by-family, not all at once.

### 2026-04-21 21:43 EEST
- Adopted `ME_ANNA_REALITY_GROUNDED_IMPLEMENTATION_PACK_v2_2026-04-21` as the active blueprint.
- Re-extracted the pack from `C:\\Users\\Ceausexu\\Downloads\\ME_ANNA_REALITY_GROUNDED_IMPLEMENTATION_PACK_v2_2026-04-21 (1).zip`.
- Confirmed the pack is not fully landed yet:
  - missing repo modules: `me_anna_source_catalog.py`, `me_anna_kernel_validators.py`, `me_anna_self_shape_learning.py`, `me_anna_word_patch_audit.py`
  - missing repo schemas from the pack
  - existing BaseDeck lacks a source catalog
  - existing CanonicalSelfInventory lacks source digests / compiled metadata / persisted artifact
- Generated the mandatory preflight owner inventory before edits:
  - `brain/_state/proof/preflight-owner-inventory-20260421-184338.json`

### 2026-04-21 22:05 EEST
- Landed the phase 0-5 owner tranche into the live repo instead of copying the pack skeletons verbatim:
  - added `me_anna_source_catalog.py`
  - added `me_anna_kernel_validators.py`
  - added `me_anna_self_shape_learning.py`
  - added `me_anna_word_patch_audit.py`
  - added `codex_preflight_inventory.py`
  - added the pack schema set plus `evidence_deck.schema.json`
- Tightened `me_anna_canonical_self_inventory.py`:
  - published `version`, `compiledAt`, `sourceDigests`, `canonicalName`, `mission`, `organismContract`, `architectMind`, `organs`, `selfShapeFacts`, and `styleAndPosture`
  - added canonical inventory persistence at `brain/_state/lifecycle/canonical-self-inventory.json`
- Wired current runtime/turn owners:
  - `me_anna_ctl_core.py` now resolves/stores `sourceCatalog`, persists canonical inventory during self-unification refresh, and exposes `mainCtlShadow` / `mainCtlDecision` on runtime when shadow runs
  - `me_anna_main_ctl_semantic_engine.py` now injects canonical inventory + `inventoryId` + source catalog into BaseDeck and validates normalized `mainCtlDecision` objects through kernel validators
- Focused proof:
  - `python -m py_compile` on all touched pack-phase files
  - `python brain/tools/source_catalog_selftest.py` -> `PASS`
  - `python brain/tools/kernel_validators_selftest.py` -> `PASS`
  - `python brain/tools/canonical_self_inventory_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
  - regenerated preflight owner inventory via repo script:
    - `brain/_state/proof/preflight-owner-inventory-20260421-190034.json`
- Live reload:
  - clean single-owner controller daemon restart
  - stopped old daemon `21780`
  - started new daemon `23512`
  - confirmed state file and live process list agree on one controller daemon only
- Live result:
  - `status` returns `PASS`
  - controller daemon heartbeat is fresh on `pid=23512`
  - persisted `brain/_state/lifecycle/canonical-self-inventory.json` now exists with `compiledAt`, `sourceDigests`, and the new structured metadata blocks
- Honest remaining boundary:
  - the word-patch audit still finds five runtime semantic offenders, all in `me_anna_ctl_core.py` and `codex_direct_turn_semantic_judge.py`, so pack phase 0 lexical residue is reduced to a bounded set but not yet closed

### 2026-04-21 22:38 EEST
- Closed the bounded lexical-residue tranche on the current live hot path:
  - removed `prompt_is_plain_*` self helpers from `me_anna_ctl_core.py`
  - replaced self fastpath/detail decisions with controller-owned signal helpers:
    - `controller_truth_family_from_signals(...)`
    - `controller_truth_reply_prefers_detail(...)`
    - `controller_truth_identity_query_kind(...)`
  - removed the post-judge raw-prompt reinjection paths:
    - `apply_explicit_direct_turn_interpretation_validator(...)` now passes through normalized interpretation
    - `apply_direct_turn_temporal_guardrail(...)` now passes through normalized interpretation
  - reduced `codex_direct_turn_semantic_judge.py` deterministic fallback to structured-cue-only behavior:
    - `recent_context_primary` -> `safe_abstain`
    - `operator_sovereign_doctrine` -> `self_identity`
    - `history_archive` / `durable_semantic` survive
    - otherwise fail closed instead of semantic guessing
  - removed exact self prompt literals from the runtime lexical audit surface
- Focused proof:
  - `python -m py_compile` on:
    - `brain/tools/me_anna_ctl_core.py`
    - `brain/tools/codex_direct_turn_semantic_judge.py`
    - `brain/tools/direct_turn_semantic_judge_selftest.py`
    - `brain/tools/turn_start_self_fastpath_selftest.py`
    - `brain/tools/turn_understanding_contract_runtime_selftest.py`
  - `python brain/tools/direct_turn_semantic_judge_selftest.py` -> `PASS`
  - `python brain/tools/turn_start_self_fastpath_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
  - reran:
    - `source_catalog_selftest.py` -> `PASS`
    - `kernel_validators_selftest.py` -> `PASS`
    - `canonical_self_inventory_selftest.py` -> `PASS`
    - `main_ctl_semantic_engine_selftest.py` -> `PASS`
  - regenerated preflight owner inventory:
    - `brain/_state/proof/preflight-owner-inventory-20260421-193447.json`
  - `me_anna_word_patch_audit.scan_repo(...)` on runtime files now returns `count=0`
- Live reload:
  - stopped controller daemon `23512`
  - started controller daemon `6504`
  - confirmed one live daemon only and fresh heartbeat in `controller-daemon-state.json`
- Live result:
  - `status` returns `PASS`
  - controller daemon is ready on `pid=6504`
  - runtime lexical word-patch audit count is `0`
- Honest remaining boundary:
  - broader compatibility baselines still contain lexical logic outside the bounded runtime audit, especially `codex_turn_understanding_contract_judge.py`, `me_anna_memory_readback.py`, and consult-family helpers in `me_anna_ctl_core.py`; the hot-path self fastpath is clean, but the whole repo is not yet fully phrase-free

### 2026-04-21 22:49 EEST
- De-lexicalized the memory readback owner:
  - `me_anna_memory_readback.py` no longer infers `full_name` / `name_meaning` / `doctrine_identity` / `alternate_name` from raw prompt literals
  - it now accepts structured `query_kind` and normalizes only explicit query-kind values
  - `me_anna_ctl_core.py` now provides that query kind from controller/runtime signals:
    - topic anchor
    - turn-understanding contract family
    - name-meaning memory recall family
- Updated focused proofs to the new structured behavior:
  - `memory_readback_selftest.py`
  - `identity_memory_direct_reply_selftest.py`
  - `turn_start_self_fastpath_selftest.py`
- Focused proof:
  - `python -m py_compile brain/tools/me_anna_memory_readback.py brain/tools/me_anna_ctl_core.py brain/tools/memory_readback_selftest.py brain/tools/identity_memory_direct_reply_selftest.py brain/tools/turn_start_self_fastpath_selftest.py`
  - `python brain/tools/memory_readback_selftest.py` -> `PASS`
  - `python brain/tools/identity_memory_direct_reply_selftest.py` -> `PASS`
  - `python brain/tools/turn_start_self_fastpath_selftest.py` -> `PASS`
  - runtime word-patch audit still returns `count=0`
  - regenerated preflight owner inventory:
    - `brain/_state/proof/preflight-owner-inventory-20260421-194604.json`
- Live reload:
  - stopped controller daemon `6504`
  - started controller daemon `25252`
  - confirmed fresh heartbeat and `status=PASS`
- Honest remaining boundary:
  - the next broad lexical debt is still the compatibility baseline in `codex_turn_understanding_contract_judge.py` plus consult-family lexical gating in `me_anna_ctl_core.py`; the hot path and memory readback owner are now clean, but the whole compatibility layer is not

### 2026-04-21 23:07 EEST
- Moved the compatibility turn-understanding judge to structured-first self-family handling:
  - `build_turn_understanding_context_pack(...)` now carries:
    - `directTurnInterpretation`
    - `identityReadbackQueryKind`
  - `codex_turn_understanding_contract_judge.py` now derives self-family contracts from those controller-owned signals first for:
    - `self_purpose`
    - `self_identity`
    - `self_full_name`
    - `self_doctrine_meaning`
    - `memory_readback`
    - `self_runtime_introspection`
    - `self_topology`
    - `operator_relationship`
    - `self_update_awareness`
- Focused proof:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/codex_turn_understanding_contract_judge.py brain/tools/turn_understanding_precontract_judge_selftest.py brain/tools/turn_understanding_contract_runtime_selftest.py`
  - `python brain/tools/turn_understanding_precontract_judge_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
  - `python brain/tools/codex_preflight_inventory.py --workspace ...` -> `brain/_state/proof/preflight-owner-inventory-20260421-200401.json`
  - runtime word-patch audit remains `count=0`
- Runtime-floor incident discovered during this tranche:
  - duplicate controller daemons reappeared live
  - I observed concurrent `me_anna_ctl_daemon.py` owners and cleared them with a clean single-daemon restart
- Live reload:
  - stopped duplicate controller daemons
  - started fresh controller daemon `10092`
  - verified fresh heartbeat and `status=PASS`
- Honest remaining boundary:
  - a real duplicate-daemon prevention patch is still not landed; I cleared the duplicate owner live, but the daemon floor still needs a self-singleton guard so a second controller process cannot coexist and burst resources again

### 2026-04-21 23:21 EEST
- Runtime-floor duplicate daemon incident closed:
  - identified two simultaneous `me_anna_ctl_daemon.py` owners on the real workspace:
    - WinSW-owned child on `pid=8144`, listening `127.0.0.1:18794`
    - stray second daemon on a different controller port
  - landed singleton protection in `brain/tools/me_anna_ctl_daemon.py`:
    - startup now acquires the controller bootstrap lock
    - startup checks for an already-live daemon for the same workspace before binding/serving
    - duplicate launches now exit early and append `controller_daemon_duplicate_start_blocked`
  - extended `brain/tools/controller_daemon_selftest.py` with a duplicate-start assertion, but the broad temp-workspace harness timed out and is not being claimed as closure evidence yet
- Focused proof actually run:
  - `python -m py_compile brain/tools/me_anna_ctl_daemon.py brain/tools/controller_daemon_selftest.py` -> `PASS`
  - live daemon floor proof:
    - duplicate daemon cleared
    - fresh daemon heartbeat loaded
    - current live daemon `pid=8144`
    - current live memory sample:
      - `WorkingSetMB=25.4`
      - `PrivateMB=58.2`
- Honest remaining boundary:
  - the singleton guard is live and the current machine-killer duplicate condition is gone, but the broad `controller_daemon_selftest.py` needs a narrower rewrite because the existing harness is too heavy/slow to serve as a trustworthy proof for this floor patch

### 2026-04-21 22:58 EEST
- Removed the consult-family candidate lexical gate from the controller:
  - `me_anna_ctl_core.py`
  - `maybe_stage_consult_family_candidate_from_row(...)` now lets visible `routine` rows reach the bounded proposer directly
  - the old `consult_family_prompt_looks_consult_governed(...)` phrase filter was deleted
- This keeps consult-family discovery inside the bounded learning/proposer loop instead of a controller-owned phrase list.
- Focused proof:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/consult_family_active_learning_selftest.py`
  - `python brain/tools/consult_family_active_learning_selftest.py` -> `PASS` (required a longer timeout in this environment)
  - regenerated preflight owner inventory:
    - `brain/_state/proof/preflight-owner-inventory-20260421-195543.json`
  - runtime lexical audit remains `count=0`
- Live reload:
  - stopped controller daemon `25252`
  - started controller daemon `19520`
  - confirmed fresh heartbeat and `status=PASS`
- Honest remaining boundary:
  - the broad lexical compatibility baseline is now mostly concentrated in `codex_turn_understanding_contract_judge.py`; the controller hot path, direct-turn fallback, memory readback, and consult-family candidate gate are clean, but the judge still carries phrase-first fallback logic

# Implement Main-as-CTL Semantic Engine Phases 0-5

## 1. Objective

Land the `ME_ANNA_MAIN_CTL_IMPLEMENTATION_PACK_2026-04-20` as a bounded shadow rollout through phases 0-5 only. The result should add a deterministic BaseDeck, a Main-lane structured evidence-planning pass, a deterministic EvidenceDeck compiler, and a Main-lane structured semantic synthesis pass, all persisted into turn/runtime surfaces without changing authoritative visible-answer ownership yet.

## 2. Why this work exists

Current live truth still routes canonical turn understanding through a separate backvoice-backed judge path. That keeps backvoice as the hidden default semantic owner, leaves the main lane without a real first-thinker shadow artifact, and preserves an authority split between judge, reducer, and speaker. The implementation pack sets a narrower first migration step: shadow Main-as-CTL understanding without flipping authority until proof is honest.

## 3. Constitutional constraints

- One organism.
- One shared self.
- One controller truth layer.
- One foreground speaker.
- Main remains the only operator-facing speaker/executor.
- Backvoice remains reflective/advisory only in this tranche.
- No third sovereign LLM.
- No prompt-local semantic word patching in new code.
- No kernel reinterpretation of meaning after Main/CTL shadow decides.
- Current visible-answer capture and audit honesty must not regress.

## 4. Evidence base

- `AGENTS.md`
- `brain/config/me_anna_runtime_policy.json`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/codex_turn_understanding_contract_judge.py`
- `brain/tools/turn_understanding_openai_transport.py`
- `docs/ME_ANNA_CTL_JUDGE_FLOW.md`
- `docs/ME_ANNA_CTL_REALITY_MAP.md`
- `docs/ME_ANNA_sovereign_turn_understander_spec_2026-04-16.md`
- `C:\\Users\\Ceausexu\\Downloads\\ME_ANNA_MAIN_CTL_IMPLEMENTATION_PACK_2026-04-20.zip`

## 5. Scope

- Add Main-as-CTL shadow schemas and module.
- Add deterministic BaseDeck compilation.
- Add Main-lane evidence-planning and semantic-synthesis shadow calls.
- Add deterministic EvidenceDeck compilation and source-role filters.
- Persist shadow artifacts into runtime/turn bundle surfaces.
- Add rollout flags for `semanticOwnerMode` / `backvoiceConsultMode` without flipping authority.
- Add focused selftests for shadow structure and validation law.

## 6. Non-goals

- No authoritative switch to Main-as-CTL in this tranche.
- No removal of the current backvoice-judge path as live owner yet.
- No full memory-promotion tranche.
- No Hermes donor work.
- No broad rewrite of packet/seal/referent or visible rendering.

## 7. Owning surfaces

- Source of truth:
  - current committed turn-understanding contract remains the existing path
  - new Main-as-CTL shadow artifacts are auxiliary proof surfaces only
- Read paths:
  - `brain/tools/me_anna_ctl_core.py`
  - `brain/tools/turn_understanding_openai_transport.py`
  - runtime policy
  - turn bundle persistence/readback
- Write paths:
  - `brain/tools/me_anna_main_ctl_semantic_engine.py`
  - `brain/tools/schemas/*.json`
  - `brain/tools/me_anna_ctl_core.py`
  - `brain/config/me_anna_runtime_policy.json`
- Restart implications:
  - controller daemon restart after code changes
- Proof surfaces:
  - focused selftests
  - local turn-start shadow artifacts
  - real Telegram turn bundles later, but not required for this shadow-only tranche

## 8. Design

- Keep the current authoritative turn-understanding pipeline alive.
- Add a new deterministic BaseDeck compiler from existing controller truth and recent visible answer frames.
- Use the existing structured transport with the **main** lane (`fastlane`, `main`, `me-anna-main`) for two shadow passes:
  - EvidenceRequestPlanner
  - SemanticSynthesizer
- Resolve requested evidence deterministically with source-role/source-surface labeling.
- Persist all shadow artifacts into existing evidence/runtime surfaces so proof does not require a second bundle owner.
- Do not let shadow output change committed truth in this tranche.

## 9. Tranche order

### Tranche A
- Add ExecPlan and shadow schemas/module.
- Acceptance: repo contains a clear Main-as-CTL shadow owner shape with no live authority switch.

### Tranche B
- Integrate BaseDeck + planner/deck/synth shadow into `cmd_turn_start`.
- Acceptance: shadow artifacts persist for a turn without changing the committed authoritative source.

### Tranche C
- Add runtime policy flags and focused selftests.
- Acceptance: proof covers shadow structure, source-role law, and validation preconditions.

## 10. Risks and rollback

- Risk: accidentally introduce a parallel semantic committer.
- Risk: spill shadow artifacts into visible-answer ownership.
- Risk: regress hot-path latency too much.
- Risk: duplicate truth surfaces become confusing.
- Risk: new schemas/transport defaults silently target backvoice instead of main.
- Rollback: remove the shadow module and persistence hooks while leaving current authoritative path unchanged.

## 11. Test plan

- `python -m py_compile` on touched files
- Main-as-CTL shadow selftests
- source-role law regression tests
- validation/no-empty-answer tests
- turn-start local shadow proof showing:
  - main transport used
  - shadow artifacts persisted
  - committed authoritative source unchanged

## 12. Live verification plan

- Restart controller daemon only.
- Use `status` as readiness check.
- Run one local `turn-start` canary first.
- If clean, inspect the turn bundle for new shadow artifacts.
- Do not claim Telegram-visible architectural closure yet; that belongs to the authoritative rollout tranche.

## 13. Done definition

- Main-as-CTL shadow artifacts exist and persist.
- Main transport is actually used for the shadow passes.
- EvidenceDeck compiler enforces source-role law structurally.
- Focused tests pass.
- Current authoritative visible path is unchanged.
- Remaining boundary is narrowed to the later authority flip / old-judge decommissioning work.

## 14. Open questions requiring user decision

- None for phases 0-5 shadow rollout.

## 15. Execution log

### 2026-04-20 02:54 EEST
- Added ExecPlan for `ME_ANNA_MAIN_CTL_IMPLEMENTATION_PACK_2026-04-20` phases 0-5 only.
- Confirmed the pack is a shadow-first migration, not an immediate authoritative switch.
- Confirmed current runtime policy still points authoritative turn-understanding at backvoice.

### 2026-04-20 03:43 EEST
- `ME_ANNA_HIDDEN_STRUCTURED_MAIN_ROUTE_ADDENDUM_2026-04-20.md` supersedes the phase order for this work.
- Current shadow path proved the exact substrate mismatch:
  - backvoice judge path works through the hidden structured route
  - main shadow path does not
  - my temporary `openclaw agent` fallback was wrong and must be removed
- New immediate order:
  1. inspect current transport truth
  2. remove fake fallback
  3. implement/expose real hidden structured Main route
  4. selftest that route
  5. only then resume the Main-as-CTL shadow semantic passes

### 2026-04-20 18:30 EEST
- Confirmed the installed fastlane main gateway already contains an OpenResponses `/v1/responses` handler, but it is gated by `gateway.http.endpoints.responses.enabled` in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`.
- Confirmed the current `call_main_lane(...)` websocket `agent`/`agent.wait` owner is the first live failure surface for hidden main: fresh requests are accepted but completion truth does not materialize reliably in the requested synthetic session.
- Narrowed the next implementation order:
  1. enable the main gateway OpenResponses endpoint on the live fastlane runtime
  2. replace `call_main_lane(...)` with OpenResponses HTTP as the only hidden-main completion owner
  3. keep shadow recursion guard only as protection, not as transport recovery
  4. rerun route proof, local controller proof, then Telegram proof sequentially

### 2026-04-20 22:55 EEST
- Adopted the attached runtime-first repair tranche as the active owner order on `codex/hermes-adaptation`:
  1. hidden main completion truth
  2. backvoice protocol handshake
  3. hidden synthetic/restart-resume quarantine
  4. durable visible gateway ownership
- Read-first branch truth before patching showed:
  - `me_anna_sdk_gateway.py` already points `call_main_lane(...)` at main OpenResponses HTTP, but still omits `x-openclaw-message-channel: internal`
  - `backvoice_gateway.py` contains both a correct protocol-v3 builder and a second stale legacy `gateway_ws_connect_params_for_profile(...)` builder, so drift is still possible
  - `me_anna_ctl_core.py` still has a direct `cmd.exe /k ~/.openclaw-fastlane-backvoice/gateway.cmd` launcher in the backvoice healing path, which can create duplicate visible backvoice gateway owners under the controller daemon
  - live supervision currently shows the intended stopped WinSW gateway services and visible main/backvoice gateway windows, but backvoice presently has two visible owner trees on port `18789`, which is a real supervision leak that must be removed in this tranche

### 2026-04-21 12:05 EEST
- Corrected the ownership premise after live evidence:
  - main gateway WinSW ownership is canonical and healthy because it restored Telegram after overnight gateway recovery
  - visible main gateway window is observer/log surface only, not process ownership
  - backvoice may remain visible guardian-owned separately
- Patched installed OpenClaw `/v1/responses` hidden-main handling:
  - hidden requests with `x-openclaw-agent-id: main`, `x-openclaw-message-channel: internal`, and `agent:main:direct:sdk-gateway-main-*` now bypass `agentCommandFromIngress(...)`
  - hidden route calls the main configured model/auth directly through `completeSimple`
  - foreground `turn-start`, tools, hooks, Telegram delivery, and session foreground machinery are bypassed for hidden Main-as-CTL calls
- Proof results:
  - `main_hidden_structured_route_selftest.py`: PASS, `completionSource=response_body`
  - `main_ctl_shadow_integration_selftest.py`: PASS
  - `main_ctl_shadow_live_canary.py`: PASS for planner, synth, and `semanticOwner=main_ctl`
  - backvoice protocol probe: PASS without `invalid connect params`
  - supervision: main WinSW running, backvoice WinSW stopped, one visible backvoice gateway owner, controller/body/backvoice worker hidden/running
- Remaining boundary:
  - Main-as-CTL shadow validation still reports fact-text mismatch (`used fact not found`) even though planner/synth pass; this is a validation/evidence-normalization issue, not hidden-route transport failure
  - Telegram two-prompt proof still requires operator-driven sequential prompts

---

# Full Self-Shape Cutover And Live 11D Replacement

## 1. Objective

Finish the live cutover so `SelfShapeState -> CanonicalSelfInventory -> TurnSelfPacket` is the only selfhood path and `11D` is the only learning organ, implemented as learning-v2 trace/finding/proposal/eval/decision/commit surfaces with no live overlay/candidate/opportunity ownership left in controller, body-loop, or active self workspace.

## 2. Why this work exists

The first cutover slice landed the self root, inventory, packet, archive manifest, and a new `me_anna_11d.py`, but line-level tracing still shows live controller code emitting legacy 11D semantics:

- controller still records `record_opportunity(...)` payloads shaped as `opportunityClass` / `candidateClass`
- controller still resolves and supersedes legacy `opportunity` / `candidate` families in turn-end residue helpers
- operator notices still cite legacy `learning/**` evidence paths
- runtime summaries still expose compatibility fields like `activeLearningCandidate`, `latestPromotion`, and `promotionReviewQueue`
- body-loop now gates on learning-v2 state, but controller hot paths still narrate old ontology into the new engine

That means the repo has a new engine but not a clean live cutover yet.

## 3. Constitutional constraints

- One organism.
- One shared self.
- One canonical controller truth layer.
- One foreground speaker.
- `11D` remains bounded learning/noticing/proposal only.
- No live overlay/candidate/opportunity ontology after this tranche.
- No selfhood answer path outside `SelfShapeState -> CanonicalSelfInventory -> TurnSelfPacket`.
- No mid-turn learning mutation.
- No dependent live prompts in parallel.

## 4. Evidence base

- `AGENTS.md`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_self_shape.py`
- `brain/tools/me_anna_claim_ledger.py`
- `brain/tools/me_anna_self_unification.py`
- `brain/tools/body_v1_tick_once.py`
- `brain/_state/lifecycle/active-self-workspace.json`
- `brain/_state/lifecycle/self-shape-state.json`
- `brain/_state/lifecycle/claim-ledger.jsonl`
- `brain/_state/lifecycle/legacy-11d-archive-manifest.json`
- `C:\\Users\\Ceausexu\\Downloads\\ME_ANNA_shape_learning_clipboard_2026-04-21.md`

## 5. Scope

- Remove remaining live legacy 11D semantics from controller hot paths.
- Rebind all learning notices/evidence paths to `learning_v2/**`.
- Remove runtime/self-workspace exposure of obsolete legacy fields where they still shape live summaries.
- Keep body-loop on learning-v2 gating only.
- Preserve dream/reflection/Temporal as distinct organs/surfaces, but ensure they do not own 11D learning state.
- Re-run focused proofs and inspect live runtime files and services after restart.

## 6. Non-goals

- No redesign of Temporal, dream, or idle cognition ownership.
- No new Telegram proof until local replay and bounded local live proofs are green.
- No prompt/code auto-apply widening.
- No broad cleanup of old standalone helper scripts unless they affect live ownership or proof surfaces.

## 7. Owning surfaces

- Persistent self root:
  - `brain/_state/lifecycle/self-shape-state.json`
- Compiled self truth:
  - `CanonicalSelfInventory`
- Per-turn carrier:
  - `TurnSelfPacket`
- Learning owner:
  - `brain/tools/me_anna_11d.py`
  - `brain/_state/learning_v2/**`
- Live scheduler/runtime:
  - `brain/tools/body_v1_tick_once.py`
  - `brain/tools/me_anna_ctl_core.py`

## 8. Design

- Treat legacy `record_opportunity`/`candidate`/`canary` payloads as cutover debt, not acceptable compatibility behavior.
- Replace those live callsites with explicit learning-v2 trace/find/propose/eval/decision semantics.
- Keep compatibility stubs only for deprecated CLI/test callers, not live controller ownership.
- Keep Temporal, dream, idle, and reflection as bounded organs that may emit traces or runtime facts, but not as alternate learning owners.
- Remove legacy evidence paths from notices and runtime summaries; use `learning_v2` only.

## 9. Tranche order

### Tranche A
- Remove remaining live legacy ontology from `me_anna_ctl_core.py` and `me_anna_11d.py`.
- Acceptance: no live controller path relies on `opportunity`, `candidate`, `overlay`, `canary`, or legacy `learning/**` evidence surfaces.

### Tranche B
- Clean runtime/self-unification/body-loop live summaries to learning-v2 only.
- Acceptance: active self workspace and runtime summaries expose `activeLearningProposal` / `learningReviewQueue` / `learningReplayCorpusState`, not legacy candidate/canary ownership.

### Tranche C
- Re-run focused proofs, inspect live files/services, restart changed services, and do one bounded local live proof.
- Acceptance: local proof is green and live runtime files/services reflect learning-v2 ownership cleanly.

## 10. Risks and rollback

- Risk: removing legacy compatibility hooks breaks non-live helper commands or old tests.
- Risk: packet fail-closed becomes too aggressive on currently tolerated internal paths.
- Risk: service restart picks up stale runtime files if bootstrap ordering regresses.
- Rollback: restore from `legacy-11d-archive-manifest.json` backup zip and revert touched files in this branch only.

## 11. Test plan

- `python -m py_compile` on touched files
- `canonical_self_inventory_selftest.py`
- `learning_11d_v2_selftest.py`
- `turn_self_packet_precondition_selftest.py`
- one bounded local `turn-start` proof after restart
- inspect:
  - `brain/_state/lifecycle/self-shape-state.json`
  - `brain/_state/lifecycle/claim-ledger.jsonl`
  - `brain/_state/lifecycle/active-self-workspace.json`
  - `brain/_state/learning_v2/runtime-state.json`
  - service status for controller/body/backvoice/gateway

## 12. Live verification plan

- Stop controller/body/backvoice before hot-path edits if restart is required.
- Apply controller/runtime patches.
- Run local proofs before restart.
- Restart:
  1. controller daemon
  2. backvoice worker
  3. body loop
  4. main gateway once if controller/gateway truth carriers changed
- Run one bounded local live proof; do not parallelize dependent prompts.

## 13. Done definition

- No live controller/runtime path still owns 11D through legacy opportunity/candidate/overlay/canary semantics.
- Learning notices/evidence paths point to `learning_v2/**`.
- Active self workspace and runtime summaries reflect learning-v2 ownership only.
- Self-shape/bootstrap/claim-ledger surfaces exist and align.
- Focused proofs pass.
- Live runtime/services reflect the new ownership after restart.

## 14. Open questions requiring user decision

- None. This is a cutover/closure tranche, not a design-branch decision.

## 15. Execution log

### 2026-04-21 16:42 EEST
- Refreshed the ExecPlan after tracing remaining live 11D cables.
- Confirmed the cutover is not clean yet:
  - `me_anna_ctl_core.py` still feeds legacy `record_opportunity` / `resolve_matching_opportunities` / `supersede_candidates_for_prompt` semantics into the new engine
  - controller notices still cite `brain/_state/learning/**` evidence paths
  - runtime still exposes compatibility fields like `activeLearningCandidate`, `latestPromotion`, `latestRollback`, and `latestDemotion`
  - body-loop is already on learning-v2 gating, so the main remaining live debt is controller hot-path ownership and summary surfaces

### 2026-04-21 17:37 EEST
- Re-ran the cutover audit specifically against controller/body-loop/self-unification plus Temporal/dream/reflection adjacency.
- Confirmed Temporal, dream, idle, and reflection are not alternate 11D owners; they remain separate bounded organs/schedulers and do not read legacy 11D learning state as live ownership.
- Completed additional cutover closure:
  - removed remaining live legacy 11D hot-path recordings and residue/backfill behavior from `me_anna_ctl_core.py`
  - widened controller-truth self fastpath to main direct sessions and fixed the direct-session matcher
  - fixed the overly broad `prompt_requests_long_form_self_answer(...)` gate so plain self-name turns do not get excluded just because they contain `how`
  - blocked `execute_backvoice_consult_flow(...)` for `consultTarget=controller_truth` when no route-level backvoice requirement exists
  - added pre-route self-packet bootstrap and fail-closed validation before routing
  - added turn-end packet validation that aborts further semantic processing if packet truth is invalid
  - deleted the old standalone `learning_*` legacy pipeline scripts that still targeted `brain/_state/learning/**`
  - refreshed `active-self-workspace.json` from live learning-v2 runtime
- Verified archive integrity:
  - external zip exists at `C:\Users\Ceausexu\.codex\backups\me-anna-legacy-11d-20260421-155355.zip`
  - required archived entries are present for `me_anna_11d.py` and the old `learning_11d_*selftest.py` files
- Current remaining boundary is now isolated:
  - latest local direct canaries no longer show the original backvoice/controller-truth crossover as the primary fault
  - the remaining live failure is a separate `turn-start` stall after `main_turn_started`, which must be debugged as the next tranche

### 2026-04-21 18:54 EEST
- Refined the active closure tranche after line-level inspection of the current live turn path and direct feedback that downstream sentence guards are not an acceptable final repair.
- Evidence from the live/controller path:
  - `resolve_direct_turn_semantic_interpretation(...)` is already the earliest controller-owned semantic owner on the hot path
  - when the direct-turn judge subprocess/model fails, its deterministic raw fallback still misses several controller-truth self families (`what is your name? and how do i call you usually?`, `what is your purpose?`, `what is architect mind?`, `give me a list with all the organs you currently have`)
  - later layers then compensate with prompt-local guards in `me_anna_ctl_core.py` and `me_anna_self_unification.py`, which is the brittle behavior the operator objected to
- Narrowed next implementation order:
  1. strengthen deterministic fallback in `codex_direct_turn_semantic_judge.py` so controller-truth self families classify correctly at the canonical owner
  2. remove or downgrade downstream plain-self lexical guards in `me_anna_ctl_core.py` / `me_anna_self_unification.py`
  3. keep packet/consult/shadow gating keyed off controller-owned interpretation and consult target, not sentence-specific `if prompt contains X` logic
  4. rerun focused selftests and the six-prompt bounded local direct-turn proof

### 2026-04-21 20:11 EEST
- Implemented the owner-first repair for the sentence-patching drift:
  - strengthened deterministic fallback in `codex_direct_turn_semantic_judge.py` so the controller-owned direct-turn owner now classifies:
    - `what is your name? and how do i call you usually?` -> `self_identity`
    - `what is your purpose?` -> `mission_posture`
    - `what is architect mind?` -> `self_topology`
    - `give me a list with all the organs you currently have` -> `self_topology`
  - removed the `plain_self_guard` branch from `me_anna_self_unification.py`
  - replaced main shadow skip prompt-matching with `direct_turn_interpretation_is_controller_truth_self_family(...)`
  - re-applied final direct-turn interpretation to runtime after the later turn-understanding merge so self-routing/binding sees the current owner
  - added preference law so weaker turn-understanding direct-turn overrides do not replace a stronger controller-truth direct-turn interpretation
  - added a late direct-self fastpath allowance keyed off runtime `directTurnInterpretation`, not only the older local consult fastpath flag
- Proofs now green:
  - `direct_turn_semantic_judge_selftest.py`
  - `canonical_self_inventory_selftest.py`
  - `turn_understanding_precontract_judge_selftest.py`
  - `turn_understanding_contract_runtime_selftest.py`
- Bounded live proof:
  - the six-prompt `turn-start` sweep now runs from the updated direct-turn fallback owner without `plain_self_guard`
  - the old shadow plain-self bypass is gone from the new code path
- Remaining live boundary:
  - `what is architect mind?` still lands on a weaker live `ordinary_execute` direct-turn result in the daemon path even though standalone `direct-turn-interpret` returns `self_topology`
  - current evidence points to one remaining live handoff seam where a weaker contract/route stage still dilutes the stronger direct-turn classification before visible completion

### 2026-04-21 20:40 EEST
- Switched to runtime-floor repair after live evidence that the controller daemon was freezing the machine through background maintenance, not semantic reasoning.
- Concrete evidence:
  - duplicate daemon was briefly created during manual restart; removed and restored to one canonical daemon
  - canonical daemon probe cache was polling process inventory through `Win32_Process` too aggressively
  - hot-read cache file had grown to ~674 KB and ordinary `status` was still paying for oversized local snapshot assembly
- Runtime-floor changes landed:
  - `me_anna_ctl_probe_cache.py`
    - widened process refresh cadence from 10s to 60s
    - widened loopback refresh cadence from 5s to 15s
    - replaced the full-process `Win32_Process` dump in `refresh_processes(...)` with:
      - lightweight `tasklist` PID collection
      - targeted family-specific process queries only
  - `me_anna_ctl_daemon.py`
    - slowed background probe loop wake from 1s to 5s
  - `me_anna_ctl_core.py`
    - compacted hot-read `statusView` / `recoverView` payloads:
      - trimmed `sdkRuntimeState`
      - trimmed `activeSelfWorkspace`
      - trimmed governance review/shadow states
      - trimmed organ attention profile
      - trimmed large service-state payloads
      - trimmed recent self findings to compact summaries
  - selftests updated:
    - `controller_probe_cache_selftest.py`
    - `controller_hot_read_runtime_selftest.py`
- Live result after single-daemon restart:
  - one canonical controller daemon only
  - hot-read cache shrank from ~674 KB to ~298 KB
  - 15-second daemon sample:
    - read rate ~0.041 MB/s
    - working set ~71.9 MB stable
- Remaining boundary:
  - ordinary `status` is much lighter, but a full hot-read rebuild still recorded ~34.5s once; the next remaining runtime-floor tranche is to split ordinary `status` from deeper review surfaces even harder so full refreshes stop traversing large review/runtime summaries at all

### 2026-04-21 20:58 EEST
- Investigated the quoted internal learning-notice text instead of hiding or deleting it.
- Confirmed the loop itself is real:
  - `11D proposal -> implementation awareness delta -> internal review queue -> review decision -> commit/review state`
  - current pending queue item `9980831d-f1f6-44aa-a09a-73d2ef3bd4cb` is a real `consult` review item
- Confirmed the specific historical sentence was wrong for one older committed record:
  - `awdelta-93a04f5f941d` points to `proposal-3897a69e44f5`
  - that proposal is `domain=self_shape`, not a route-selection miss
  - the wrong wording came from the generic `learning_notice` packager, not from 11D proposal truth itself
- Repaired the live loop:
  - `me_anna_awareness_packaging.py`
    - `11d_proposal` now reads the real `learning_v2/proposals/*.json`
    - packages notices by proposal domain/class:
      - `self_shape` -> self-shape refinement wording
      - `consult/routing/execution` -> route/handling wording
      - `procedural_routine` / `prompt` / `code` get their own bounded review wording
  - `me_anna_ctl_core.py`
    - implementation-awareness review queue detail now carries:
      - `learningProposalDomain`
      - `learningProposalClass`
      - `learningProposalSummary`
    - `build_main_idle_review_prompt(...)` now exposes those fields so the main review lane judges the actual proposal type instead of a generic route-miss story
- Added focused proof:
  - `awareness_packaging_learning_notice_selftest.py`
  - `implementation_awareness_review_queue_selftest.py`
- Preserved the old historical record without rewriting it, per operator instruction:
  - stale/wrong historical artifact remains visible
  - future/current loop output is now typed correctly from proposal truth

---

# Canonical Self Inventory Compiler And Self-Authority Unification

## 1. Objective

Replace scattered self-answer surfaces with one controller-owned `CanonicalSelfInventory` that shapes all self-relevant ingress, processing, and egress inside ME-ANNA. The immediate tranche is to compile the inventory from existing controller-owned truth plus accepted self-doctrine sources, persist it into runtime/turn surfaces, and make current self-answer binding use that inventory instead of choosing among separate `current_self_identity`, `current_self_topology`, `current_mission_posture`, and `identity_doctrine` owners.

## 2. Why this work exists

Recent live turns proved a split-self failure family:

- the repo contains deeper self truth like `𒀀𒈾 (a-na)`, accumulated WHATs, operator-bestowed doctrine, and organ topology
- the current controller still answers selfhood from thin surface-local assemblers
- different turns can therefore surface inconsistent selfhood, including unsupported call names or shallow doctrine summaries

This is not a wording failure. It is an authority/dataflow failure: selfhood is still being read from multiple competing surfaces instead of one compiled controller-owned inventory.

## 3. Constitutional constraints

- One organism.
- One shared self.
- One canonical controller truth layer.
- One foreground speaker.
- Main remains the only execution authority.
- Backvoice remains reflective/advisory only.
- No semantic word patching, ban lists, or prompt-local “Anna” suppression.
- No fallback selfhood owners in this tranche.
- If a self-claim is not allowed by the compiled canonical inventory, it must not surface anywhere.

## 4. Evidence base

- `AGENTS.md`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_memory_readback.py`
- `brain/tools/me_anna_self_unification.py`
- `brain/config/me_anna_organism_contract.json`
- `brain/config/me_anna_self_doctrine_registry.json`
- `brain/config/me_anna_self_topology_registry.json`
- `brain/_state/lifecycle/organism-identity-state.json`
- `docs/ME_ANNA_SELF_EVOLUTION_CONSTITUTION_IMPLEMENTATION_CHECKPOINT_2026-03-12.md`
- `docs/ME_ANNA_SELF_EVOLUTION_CONSTITUTION_PACKET_2026-03-12.md`
- `memory/2026-03-17-1752.md`

## 5. Scope

- Add a controller-owned `CanonicalSelfInventory` compiler.
- Define inventory fields for:
  - `inventoryId`
  - canonical self-handle
  - outward name
  - allowed call names
  - doctrine claims
  - WHAT stack
  - mission
  - architect mind definition
  - organ inventory
  - authority law
  - forbidden/superseded claims
  - source precedence and truth refs
- Persist the compiled inventory into runtime/turn surfaces.
- Replace direct self-answer binding so self identity/topology/name/architect turns answer through the inventory.
- Add focused proof that unsupported names and unsupported self claims cannot surface once the inventory is compiled.

## 6. Non-goals

- No redesign of gateway/service/runtime supervision.
- No Hermes-style autonomous skill-learning loop in this tranche.
- No broad rewrite of all memory promotion logic.
- No removal of supporting self surfaces; they remain evidence contributors.
- No authoritative switch of unrelated non-self semantic families.

## 7. Owning surfaces

- Source of truth:
  - compiled `CanonicalSelfInventory`
- Evidence contributors only:
  - organism contract
  - organism identity state
  - self doctrine registry
  - self topology registry
  - accepted constitution/WHAT packets
  - operator-sovereign memory writes
  - accepted controller-promoted self facts
  - forbidden/superseded claims
- Read paths:
  - `brain/tools/me_anna_ctl_core.py`
  - `brain/tools/me_anna_memory_readback.py`
  - `brain/tools/me_anna_self_unification.py`
- Write paths:
  - new canonical inventory compiler module or carrier
  - runtime self-answer binding state
  - turn-understanding self-answer surfaces
  - focused proof/selftests

## 8. Design

- Add one compiler that merges controller-owned self truth into a single versioned `CanonicalSelfInventory`.
- Treat existing self surfaces such as `current_self_identity`, `current_self_topology`, `current_mission_posture`, and `identity_doctrine` as evidence facets, not answer owners.
- Introduce a canonical self-answer surface class, backed by the compiled inventory.
- Make turn understanding, self binding, and direct self fastpath read the canonical inventory first.
- Preserve supporting facet detail inside the inventory so answers can still mention topology, architect mind, or mission without fragmenting the self owner.
- Record forbidden/superseded claims explicitly so unsupported names or stale doctrine cannot surface.

## 9. Tranche order

### Tranche A
- Update repo law and ExecPlan.
- Add `CanonicalSelfInventory` compiler and runtime carrier.
- Acceptance: runtime can compile one inventory from current controller-owned sources.

### Tranche B
- Rebind self-answer ownership to the canonical inventory for:
  - self identity
  - name / name meaning
  - self topology
  - architect mind
  - mission/self-purpose support facts
- Acceptance: those families no longer answer directly from separate surface-local assemblers.

### Tranche C
- Add focused proof and bounded live/controller verification.
- Acceptance: unsupported names/self claims are blocked structurally, and supported self claims surface from one inventory.

## 10. Risks and rollback

- Risk: compile an inventory that is too thin and drop needed self detail.
- Risk: accidentally widen self authority by pulling from unaccepted memory/docs.
- Risk: break current self-answer fastpaths without preserving required shape.
- Rollback: keep evidence contributors intact and revert only the compiler binding slice, leaving prior self surfaces as they were.

## 11. Test plan

- `python -m py_compile` on touched files
- focused canonical self inventory selftest(s)
- focused self-answer binding selftest(s)
- existing self-related proof where applicable
- bounded local/controller proof inspecting runtime/turn inventory surfaces

## 12. Live verification plan

- Build one fresh runtime bundle locally.
- Verify `CanonicalSelfInventory` exists and carries the expected canonical self-handle, outward name, allowed call names, doctrine, WHAT, architect mind definition, and organ inventory.
- Verify self-answer binding points at the canonical inventory surface rather than a thin surface-local owner.
- Only after bounded local proof, resume sequential live prompt proof.

## 13. Done definition

- `CanonicalSelfInventory` exists as a controller-owned compiled surface.
- Self identity/name/topology/architect answers bind through it.
- Unsupported self claims cannot surface if absent from the inventory.
- Existing subordinate surfaces remain evidence only.
- Remaining boundary is narrowed to later broader self-learning/shape-loop work.

## 14. Open questions requiring user decision

- None for this tranche; the user already decided that one canonical self inventory must be the owner and that no fallback selfhood owner is allowed on this branch.

## 15. Execution log

### 2026-04-21 13:40 EEST
- Traced the first real drift point:
  - `build_identity_doctrine_readback(...)` in `brain/tools/me_anna_memory_readback.py` still assembles selfhood from thin local pieces like `selfHandle`, doctrine summary, and promoted facts
  - `apply_self_answer_surface_runtime_state(...)` in `brain/tools/me_anna_ctl_core.py` still builds competing preferred answers for `current_self_identity`, `current_self_topology`, `current_mission_posture`, and others, then binds one of them
- Confirmed deeper self truth already exists in repo surfaces and docs:
  - organism contract / identity state
  - doctrine registry
  - self topology registry
  - accepted WHAT constitution packet
  - durable memory note with `𒀀𒈾 (a-na)` self description
- Adopted the user’s rule as repo law:
  - all ingress, processing, and egress must be shaped by one compiled `CanonicalSelfInventory`
  - subordinate self surfaces are evidence only, not direct answer owners

### 2026-04-21 15:35 EEST
- Landed the first persistent self-shape slice:
  - added `brain/tools/me_anna_self_shape.py` as the controller-owned `SelfShapeState` carrier
  - `build_self_unification_surfaces(...)` now loads/builds/persists `selfShapeState` and compiles `canonicalSelfInventory` from it
  - `activeSelfWorkspace` now carries `selfShapeId`, `canonicalSelfInventoryId`, and canonical self summary
  - `turnSelfPacket` now carries `selfShapeId`, `canonicalSelfInventoryId`, allowed call names, forbidden claims, and canonical self summary
- Kept the self-answer owner rule from the previous slice:
  - name/identity/topology direct self answers remain bound to `canonical_self_inventory`
  - unsupported bare `Anna` remains structurally absent because it is not in self-shape state / inventory allowed names
- Focused proof is green:
  - compiler/readback/direct-reply selftest passes
  - bounded integration proof shows runtime, active-self-workspace, and turn-self-packet all share the same `selfShapeId` and `inventoryId`
- Remaining boundary narrowed:
  - the slow learning loop (`SelfShapeFinding` -> `SelfShapeProposal` -> eval -> commit) is not landed yet
  - full long `turn-start` live proof was not rerun in this slice because prior runs were timing out under current workspace load

---

# Lifecycle JSONL Retention And IO Pressure

## 1. Objective

Add controller-owned rotation and archive retention for the `brain/_state/lifecycle/*.jsonl` family so hot lifecycle logs stop growing without bound, existing hot paths keep their current file locations, and background loops stop paying increasing disk cost as those logs age.

## 2. Why this work exists

Live runtime evidence showed the body loop and controller daemon staying disk-active even while foreground work was idle. The immediate culprit is that several lifecycle event JSONLs have grown into tens of megabytes with plain append-only writers and no archive policy. Readers often use bounded tails, but the files themselves still grow indefinitely and keep making maintenance scans and filesystem work more expensive over time.

## 3. Constitutional constraints

- One controller-owned retention owner for lifecycle JSONLs.
- No semantic-family, judge, reducer, or prompt-law changes in this tranche.
- Hot file paths must stay stable for current writers and readers.
- Archives are history, not a new hot-path read surface.
- Hot append must stay cheap: stat, optional rotate, one append.
- No deep archive scans on every boot or every loop iteration.
- Keep this tranche scoped to `brain/_state/lifecycle/*.jsonl`, not learning or body/headvoice families unless they are already lifecycle hot files.

## 4. Evidence base

- `AGENTS.md`
- `brain/tools/me_anna_ctl_rpc.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/body_v1_tick_once.py`
- `brain/tools/backvoice_worker.py`
- `brain/tools/backvoice_gateway.py`
- `brain/tools/me_anna_due_tasks.py`
- `brain/tools/me_anna_outbound_actions.py`
- `brain/tools/me_anna_temporal_law.py`
- `brain/tools/me_anna_temporal_runtime.py`
- `brain/tools/hard_save_rotation.py`
- live lifecycle directory sizing under `brain/_state/lifecycle`

## 5. Scope

- Add a reusable lifecycle JSONL retention helper.
- Add a repo policy file for default and noisy lifecycle log thresholds.
- Patch shared and direct lifecycle JSONL writers to use the helper.
- Add a bounded maintenance sweep for already oversized hot files.
- Add focused retention selftest coverage.
- Run compile, selftest, and bounded runtime verification against the hot lifecycle directory.

## 6. Non-goals

- No archive replay readers.
- No retention work for `brain/_state/learning/**`.
- No retention work for non-lifecycle body/headvoice JSONLs.
- No rewrite of controller hot-read logic beyond invoking the bounded sweep once.
- No service supervision, gateway, or semantic ownership work in this tranche.

## 7. Owning surfaces

- Source of truth:
  - `brain/_state/lifecycle/*.jsonl` hot files remain the live writer/reader paths
  - `brain/_state/lifecycle/_archive/**` becomes the cold archive owner
- Write paths:
  - shared appenders in `brain/tools/me_anna_ctl_rpc.py` and `brain/tools/me_anna_ctl_core.py`
  - direct lifecycle appenders in runtime-floor modules that bypass the shared helpers
- Read paths:
  - existing bounded-tail readers remain unchanged in this tranche
- Startup/sweep owners:
  - controller daemon startup
  - body loop startup
  - explicit maintenance tool for manual bounded sweep/reporting
- Proof surfaces:
  - focused retention selftest
  - largest-lifecycle-file report before/after bounded sweep

## 8. Design

- Add `brain/tools/me_anna_jsonl_retention.py` as the single lifecycle retention owner.
- Add `brain/config/me_anna_jsonl_retention_policy.json` with a default policy plus noisy-file overrides.
- Keep writers appending to the same hot file path.
- When policy says rotate, move the current hot file into `brain/_state/lifecycle/_archive/<stem>/<YYYY-MM-DD>/...`, gzip it, recreate the hot file, then prune archive age/count.
- Make non-lifecycle append calls pass through without retention behavior so shared appenders stay reusable.
- Add one explicit maintenance command and invoke one bounded hot-file sweep at controller-daemon/body-loop startup only.

## 9. Tranche order

### Tranche A
- Add the ExecPlan, retention helper, and policy file.
- Acceptance: one shared lifecycle retention owner exists with explicit policy defaults and overrides.

### Tranche B
- Patch shared and direct lifecycle writers to route through the retention helper.
- Acceptance: runtime-floor lifecycle writers keep the same hot paths but no longer append raw forever.

### Tranche C
- Add bounded maintenance sweep + focused selftest and run compile/selftest/runtime verification.
- Acceptance: oversized hot logs rotate into `_archive`, hot paths still exist, and proof is honest about what changed and what remains open.

## 10. Risks and rollback

- Risk: rotating a hot file under an active writer could break a writer if the hot path is not recreated immediately.
- Risk: over-broad path matching could accidentally archive non-lifecycle JSONLs.
- Risk: archive pruning could remove files more aggressively than intended if policy resolution is wrong.
- Rollback: remove the helper wiring, policy file, and startup sweeps while leaving the original hot files untouched.

## 11. Test plan

- `python -m py_compile` on the new helper, patched writers, maintenance tool, and selftest.
- Focused retention selftest covering:
  - standard-policy rotation
  - noisy-policy rotation
  - prune by count
  - prune by age
  - no-op append below threshold
- Writer compatibility smoke:
  - body loop
  - controller daemon
  - temporal law
  - due tasks
  - outbound actions
  - backvoice worker
- Runtime proof:
  - capture largest lifecycle JSONLs before sweep
  - run bounded sweep
  - capture largest lifecycle JSONLs after sweep
  - confirm hot files still exist and `_archive` contains rotated segments

## 12. Live verification plan

- Restart only the touched runtime lanes if code changes require it.
- Run the bounded maintenance sweep once on the live lifecycle directory.
- Recheck the largest lifecycle JSONLs and confirm they are capped or reset to small hot files with archive segments present.
- Re-observe the body loop and controller daemon processes afterward to confirm disk activity no longer scales with historical file size growth.

## 13. Done definition

- Lifecycle hot JSONLs no longer grow without bound under repo-owned writers.
- Hot file paths remain unchanged for readers and writers.
- Oversized existing lifecycle logs can be rotated immediately by the bounded sweep.
- Focused selftest passes.
- Runtime verification shows archives exist and hot files remain present.
- Remaining boundary is limited to other non-lifecycle or future archive-read surfaces, not the lifecycle hot-path retention owner.

## 14. Open questions requiring user decision

- None. The user already chose rotate-plus-archive and the broader lifecycle scope.

## 15. Execution log

### 2026-04-20 20:30 EEST
- Confirmed the real repo for this work is `workspace` on branch `codex/hermes-adaptation`.
- Confirmed the disk-growth problem is broader than one file: controller, temporal, due-task, outbound, and backvoice lifecycle writers still use plain append-only JSONL helpers.
- Confirmed current largest lifecycle hot files include `temporal-awareness-events.jsonl`, `implementation-awareness-events.jsonl`, `backvoice-worker-events.jsonl`, `deferred-due-task-events.jsonl`, `temporal-events.jsonl`, `temporal-mirror-events.jsonl`, and `outbound-action-events.jsonl`.
- Narrowed the implementation order:
  1. add one shared lifecycle retention helper and policy file
  2. route shared/direct lifecycle appenders through it
  3. add a bounded startup/manual sweep
  4. selftest and verify with before/after lifecycle sizing
  5. only then reassess remaining background IO pressure

# <ExecPlan title>

## 1. Objective

State the exact behavior to land or repair in one paragraph.

## 2. Why this work exists

Describe the observed failure, symptom cluster, or missing capability in concrete terms.
Include what the user actually experiences.

## 3. Constitutional constraints

List the non-negotiable rules for this change.

Example prompts:
- What authority must remain controller-owned?
- Which lanes must remain distinct?
- What must not be widened?
- Which hot paths must stay thin?

## 4. Evidence base

List the sources used to ground the plan.

Include:
- relevant files and symbols
- current runtime/state surfaces
- prior plans or audits
- external docs only when version-sensitive behavior matters

## 5. Scope

List what this ExecPlan does cover.

## 6. Non-goals

List what this ExecPlan explicitly does not cover.

## 7. Owning surfaces

Identify the canonical owners for the behavior.

For each owner, name:
- source of truth
- read paths
- write paths
- restart/reload implications
- proof surfaces

## 8. Design

Describe the intended implementation shape.

Preferred structure:
- current path
- failure insertion point
- smallest durable fix
- family generalization rule
- rollback shape

## 9. Tranche order

Break work into bounded tranches.

For each tranche, include:
- purpose
- exact files/surfaces
- acceptance condition
- rollback path

## 10. Risks and rollback

Name the real ways this plan can fail.

Include:
- authority drift
- duplicate writers
- stale residue
- hot-path regression
- replay/idempotence issues
- proof overclaim

## 11. Test plan

List targeted tests, not generic aspirations.

Include:
- compile/type/lint checks
- focused selftests or regression tests
- negative cases
- old failure prompts
- packet/seal or state-owner invariants if applicable

## 12. Live verification plan

State exactly what must be restarted, what should stay untouched, and what constitutes real proof.

Include:
- minimal restart set
- readiness check
- live command or operator-turn checks
- expected success signal
- expected remaining boundary if live proof is still missing

## 13. Done definition

A plan is done only when:
- the owning layer is fixed
- targeted tests pass
- restart/readiness is clean
- live verification is honest
- the remaining boundary is narrower than when the plan started

## 14. Open questions requiring user decision

Record only real user-needed decisions here.

## 15. Execution log

---

# Refresh CTL Reality Map To Current Live Truth

## 1. Objective

Update `docs/ME_ANNA_CTL_REALITY_MAP.svg` so it reflects the current live controller architecture instead of the older sidecar-first semantic map. The refreshed map must show precontract-first turn understanding, committed-contract ownership, evidence-only demotion of legacy semantic sidecars, and the stronger organism rule that all operator-visible outbound paths remain ME-ANNA-owned foreground egress.

## 2. Why this work exists

The existing SVG still presents older semantic owners like direct-turn and self-routing shadow as active turn-owning lanes, and it understates the current precontract -> contract reduction that now owns the turn. It also leaves the impression that proactive notices are merely a separate outbound subsystem instead of a separate transport path that must still remain ME-ANNA egress.

## 3. Constitutional constraints

- One organism.
- One shared self.
- One foreground speaker.
- CTL remains the sovereign turn-truth owner.
- Backvoice and 11D remain non-speaker organs.
- The map must describe current live truth, not aspirational future design.

## 4. Evidence base

- `AGENTS.md`
- `docs/ME_ANNA_CANONICAL_IMPLEMENTATION_SPEC_2026-03-18.md`
- `docs/HEADVOICE_DFN_PROTOCOL.md`
- `docs/ME_ANNA_GPT_PRO_REPO_HANDOFF_2026-04-17.md`
- `docs/ME_ANNA_CTL_REALITY_MAP.svg`
- `brain/tools/me_anna_ctl_core.py`
- `python brain/tools/me_anna_ctl.py --workspace "C:\\OpenClaw Brain FastLane\\workspace" status`

## 5. Scope

- Update wording and lane ownership in the SVG.
- Add current live supervision/status notes where useful.
- Make the organism-wide foreground-egress rule explicit.

## 6. Non-goals

- No controller/runtime code changes.
- No new architectural redesign.
- No rollout widening.

## 7. Owning surfaces

- Source of truth: current controller/runtime docs and live status.
- Read paths: `docs/*.md`, `docs/ME_ANNA_CTL_REALITY_MAP.svg`, `brain/tools/me_anna_ctl_core.py`, live `status`.
- Write path: `docs/ME_ANNA_CTL_REALITY_MAP.svg`

## 8. Design

- Replace older sidecar-owner wording with precontract-first CTL wording.
- Mark legacy semantic helpers as evidence-only.
- Preserve the existing visual structure where possible.
- Strengthen the outbound wording so separate delivery paths do not imply separate speakers.

## 9. Tranche order

### Tranche A
- Add plan and gather live evidence.

### Tranche B
- Patch the SVG text blocks and carrier labels.

### Tranche C
- Validate SVG syntax and spot-check the updated wording.

## 10. Risks and rollback

- Risk: overstate future architecture instead of current live truth.
- Risk: accidentally imply proactive notices are hidden or removed.
- Rollback: revert the SVG wording only.

## 11. Test plan

- XML parse the SVG after editing.
- Spot-check updated text lines by search.

## 12. Live verification plan

- Use current `status` output as the live supervision reference.
- No restart needed.

## 13. Done definition

- SVG reflects precontract-first current truth.
- Legacy sidecars are shown as evidence-only, not owners.
- Ordinary and proactive outbound paths are both explicitly ME-ANNA-owned egress.

## 14. Open questions requiring user decision

- None.

## 15. Execution log

### 2026-04-17 20:36 EEST
- Added ExecPlan for reality-map refresh.
- Grounded the update against current docs, current branch handoff, `me_anna_ctl_core.py`, and live `status`.
- Next: patch the SVG text blocks and validate the file.

### 2026-04-17 20:43 EEST
- Updated `docs/ME_ANNA_CTL_REALITY_MAP.svg` to reflect native precontract-first turn ownership, committed-contract reduction, and evidence-only legacy semantic sidecars.
- Strengthened the map wording so ordinary replies and proactive notices remain ME-ANNA-owned foreground egress, not separate speakers.
- Validated the SVG with XML parse and spot-checked the new live-truth wording, including the current WinSW/body-loop status note.

### 2026-04-17 20:49 EEST
- Tightened the SVG again after user correction: the invariant is now stated organism-wide, not merely as visible egress.
- The map now explicitly says ingress, tools, runtime processing, errors, audits, notices, and egress all remain within one ME-ANNA organism.
- Added an honest live-defect note that current notice/fail-closed/recall leaks still breach that organism seal in practice.

---

# Implement Revamped Plan + Memory/Provenance Addendum

## 1. Objective

Land the current missing owners from the 2026-04-17 revamped plan and its memory/provenance addendum without pretending the whole repo is greenfield. The implementation target is the smallest real tranche that closes the observed failures: doctrine/name fact promotion, deterministic doctrine-first readback, claim-origin binding, recall-source hygiene, and a runtime-derived organism-seal surface for visible output assembly.

## 2. Why this work exists

Current repo state already has precontract-first turn understanding, committed-contract hot-path reads, narrowed rollout, and partial controller-owned self surfaces. What is still failing is not raw absence of architecture, but missing enforcement and promotion:
- identity/doctrine/name-meaning facts are scattered across identity state, doctrine events, and episodic memory, but not promoted cleanly enough for readback
- recall/source binding is too weak and can confuse assistant-origin or internal material with operator-origin truth
- visible output still lacks an explicit runtime organism-seal carrier even though the repo law already requires one organism and one foreground speaker

## 3. Constitutional constraints

- One organism.
- One shared self.
- One controller truth layer.
- One foreground speaker.
- Main remains the sole outward speaker/executor.
- Backvoice and 11D remain internal/advisory/noticing organs.
- No authority widening.
- No greenfield controller rewrite.
- Patch existing owners before adding new layers.

## 4. Evidence base

- `C:\Users\Ceausexu\Downloads\ME_ANNA_full_implementation_plan_revamped_2026-04-17.md`
- `C:\Users\Ceausexu\Downloads\ME_ANNA_plan_addendum_memory_promotion_and_provenance_2026-04-17.md`
- `brain/config/me_anna_runtime_policy.json`
- `brain/config/me_anna_organism_contract.json`
- `brain/config/me_anna_self_doctrine_registry.json`
- `brain/_state/lifecycle/organism-identity-state.json`
- `brain/_state/lifecycle/self-doctrine-write-events.jsonl`
- `brain/_state/lifecycle/operator-memory-write-state.json`
- `brain/_state/lifecycle/memory-index-state.json`
- `brain/_state/lifecycle/memory-episodic-summaries.json`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_recall_family.py`
- live `status`

## 5. Scope

- Add deterministic doctrine/name readback owner.
- Add canonical promoted identity/doctrine/name fact layer.
- Add provenance/source-speaker binding for memory/readback facts.
- Add memory readback helper and integrate it into existing controller-owned self readback.
- Add runtime-derived visible organism seal and surface it in visible handoff/controller replies.
- Add targeted selftests for the new behavior.

## 6. Non-goals

- No full Track B packet/seal/minimal-graph/compiler rewrite in this tranche.
- No Hermes provider adapter yet unless directly required for integration scaffolding.
- No broad rollout widening.
- No runtime service supervision changes.

## 7. Owning surfaces

- Turn understanding / visible output owner:
  - `brain/tools/me_anna_ctl_core.py`
- Doctrine/identity truth:
  - `brain/config/me_anna_self_doctrine_registry.json`
  - `brain/_state/lifecycle/organism-identity-state.json`
- Durable promoted fact state:
  - new lifecycle state under `brain/_state/lifecycle/`
- Recall classification:
  - `brain/tools/me_anna_recall_family.py`
- Proof:
  - existing answer-obedience/turn-understanding selftests plus new focused tests

## 8. Design

- Reuse existing controller-owned doctrine and identity surfaces as the highest-precedence readback sources.
- Add a small promotion layer for answer-bearing identity/doctrine/name facts instead of forcing raw episodic transcript scavenging.
- Extend current fact objects with provenance and speaker-origin fields instead of inventing a second memory schema.
- Add a runtime-derived `visibleOrganismSeal` object at visible handoff/finalization points without waiting for a full schema tranche.
- Keep old episodic/archive memory as lower-priority evidence, not primary truth.

## 9. Tranche order

### Tranche 1
- Add plan and inspect current owners.

### Tranche 2
- Add promoted fact/readback modules and doctrine-first readback integration.

### Tranche 3
- Add provenance/source-speaker fields and recall-source hygiene.

### Tranche 4
- Add runtime-derived organism seal surface to visible handoff/controller replies.

### Tranche 5
- Add focused selftests and run local proof.

## 10. Risks and rollback

- Risk: accidentally widen authority by making memory promotion a new truth owner instead of a controller-owned derivative.
- Risk: break existing self-identity answers by overfitting name-meaning cases.
- Risk: provenance changes could drop older recall candidates unexpectedly.
- Rollback: remove new helper modules and revert integration points while preserving existing doctrine/identity surfaces.

## 11. Test plan

- `python -m py_compile` on touched files
- new focused selftests for:
  - doctrine-first readback
  - promoted identity/doctrine fact generation
  - provenance/source-speaker binding
  - organism seal surface generation
- rerun:
  - `final_answer_obedience_contract_selftest.py`
  - `turn_understanding_contract_runtime_selftest.py`
  - `turn_understanding_precontract_reduction_selftest.py`
  - `turn_understanding_writer_intent_bridge_selftest.py`

## 12. Live verification plan

- No restart until code/tests are green.
- If code lands cleanly, restart controller only if a touched runtime path requires it.
- Live proof stays serial only.

## 13. Done definition

- Identity/doctrine/name-meaning answers can read from promoted/controller-owned fact surfaces before episodic residue.
- Readback facts carry origin/speaker provenance.
- Visible handoff/result includes a runtime organism-seal surface.
- Existing targeted tests stay green and new ones pass.

## 14. Open questions requiring user decision

- None.

## 15. Execution log

### 2026-04-17 21:06 EEST
- Read the revamped plan and the addendum against current repo state instead of taking them as greenfield instructions.
- Confirmed narrowed authoritative rollout already matches A1 in `brain/config/me_anna_runtime_policy.json`.
- Confirmed missing layers are the readback/promotion/provenance/organism-seal tranche, not the entire architecture from scratch.
- Next: patch those concrete owners and add focused proof.

### 2026-04-17 23:55 EEST
- Added `brain/tools/me_anna_memory_promotion.py` to materialize controller-owned promoted identity/doctrine/name facts from organism identity, doctrine registry, operator memory, and episodic evidence.
- Added `brain/tools/me_anna_memory_readback.py` for deterministic doctrine/name readback with unresolved alternate-name handling.
- Patched `brain/tools/me_anna_ctl_core.py` to:
  - preserve provenance fields on bound answer facts
  - refresh/promote identity-doctrine facts into runtime
  - refresh memory-index state during recall/name-meaning turns
  - use deterministic identity/doctrine readback in direct self replies
  - add `visibleOrganismSeal` into `mainVisibleHandoff`
- Patched `brain/tools/me_anna_memory_index.py` and `brain/tools/memory_index_state_selftest.py` so transcript evidence / question rows / prior-answer candidates now carry source class and speaker-role provenance.
- Added focused selftests for promotion, readback, and direct name-meaning reply.
- Restarted the controller daemon and verified live `memory-index-refresh` now materializes `brain/_state/lifecycle/identity-doctrine-promoted-facts-state.json`.

### 2026-04-18 00:02 EEST
- Patched `brain/tools/me_anna_memory_index.py` session-history scope filtering for `agent:main:telegram:direct:*` so mixed `agent:main:main` / `openclaw-control-ui` files and named proof sessions do not contaminate operator history recall.
- Re-ran live `memory-index-refresh` for `do you remember what i told you your name means?`; contaminated rows like `Controller contract:` and named `turn-understanding-proof-*` prompts are no longer present in operator history scope.
- Remaining boundary narrowed to deeper live-turn proof of direct doctrine/name answers and the later packet/seal/schema tranches.

### 2026-04-18 00:21 EEST
- Traced the remaining live miss for `do you remember what i told you your name means?` through the exact turn-state bundle.
- Found three sequential owner failures and patched them in order:
  1. precontract reduction was allowing stale recent-frame carry instead of forcing `self_identity`
  2. old name-meaning suppression still cleared self-turn binding
  3. fail-closed gate was discarding deterministic controller-truth fallback for `self_identity`
- Added focused regression coverage in `turn_understanding_precontract_reduction_selftest.py` and `turn_understanding_fail_closed_selftest.py`.
- Re-ran the local full-turn harness on the real Telegram session key; `turnStart` now returns a controller-direct self-identity reply instead of fail-closing to prompt echo or stale recent-frame carry.

### 2026-04-17 20:47 EEST
- Tightened the SVG again after user correction: the invariant is not only visible outbound speech.
- Updated the map text so ingress, organism state, CTL processing, turn-end audit, tool/error acts, and proactive delivery are all described as remaining inside one ME-ANNA organism.
- Re-validated the SVG XML and spot-checked the stronger whole-organism wording.

Append dated entries during implementation:

### <date/time>
- What changed
- What was learned
- What plan section changed
- What remains next

---

# Repair Hidden-Judge Fallback Transport On Windows

## 1. Objective

Replace the hidden sovereign-judge fallback path that still shells the full prompt through `openclaw agent --message ...` on Windows. The new fallback must use a body-based gateway transport so large hidden judge payloads no longer die on command length, and it must preserve the primary SDK failure metadata even when fallback itself fails.

## 2. Why this work exists

The live name-meaning proof exposed a transport-layer miss after the semantic owner was already fixed. The SDK path failed first, then fallback tried to launch `openclaw agent --message <huge hidden payload>` and Windows rejected it with `WinError 206` (`filename or extension is too long`). That meant:
- the judge transport died before fallback could return structured failure
- the original SDK failure reason was not durably preserved in the returned transport payload
- the turn fell through to fail-closed behavior even though deterministic controller-owned fallback truth existed

## 3. Constitutional constraints

- Fix the smallest real owner behind the transport failure.
- Keep hidden judge truth controller-owned; do not widen semantic ownership.
- Reuse existing gateway host/token policy instead of inventing a second auth/config owner.
- Keep fallback hidden/synthetic and preserve cleanup/residue reporting when possible.
- Do not broaden this into unrelated semantic or runtime-floor work.

## 4. Evidence base

- `brain/tools/turn_understanding_openai_transport.py`
- `brain/tools/turn_understanding_openai_transport_selftest.py`
- `brain/tools/backvoice_gateway.py`
- `brain/config/me_anna_backvoice_worker_policy.json`
- `brain/_state/lifecycle/turn-state/6ef008bf-fc19-4b14-8102-a6e725a53a9f.json`
- OpenClaw official docs:
  - `https://docs.openclaw.ai/cli/agent`
  - `https://docs.openclaw.ai/gateway/openresponses-http-api`

## 5. Scope

- Replace the CLI-message fallback with gateway HTTP `POST /v1/responses` body transport.
- Preserve `primaryFailureClass` and `primaryFailureReason` on both fallback success and fallback failure.
- Add focused transport selftest coverage for the new fallback path.

## 6. Non-goals

- No semantic-family changes.
- No rollout widening.
- No gateway supervision changes.
- No full transport redesign beyond this fallback owner.

## 7. Owning surfaces

- Canonical owner:
  - `brain/tools/turn_understanding_openai_transport.py`
- Config/policy owner for gateway host/token:
  - `brain/tools/backvoice_gateway.py`
  - `brain/config/me_anna_backvoice_worker_policy.json`
- Proof:
  - `brain/tools/turn_understanding_openai_transport_selftest.py`

## 8. Design

- Keep the primary SDK HTTP path unchanged.
- Replace fallback execution with gateway HTTP `/v1/responses`, using:
  - existing backvoice gateway host/port policy
  - existing backvoice gateway token
  - explicit hidden session key so cleanup/residue checks stay bounded
- Parse OpenResponses-style output text and tool-use indicators without relying on CLI transcript files.
- Catch fallback transport exceptions and return a structured failure instead of leaking a traceback past the transport owner.

## 9. Tranche order

### Tranche A
- Refresh plan and confirm current CLI/gateway capabilities.

### Tranche B
- Patch fallback transport in `turn_understanding_openai_transport.py`.

### Tranche C
- Update focused selftest for gateway-body fallback and preserved primary failure metadata.

### Tranche D
- Run focused proof and minimal readiness verification.

## 10. Risks and rollback

- Risk: mismatch between gateway OpenResponses response shape and current parser.
- Risk: lose cleanup/residue observability when no transcript file exists.
- Risk: accidentally use the wrong gateway auth/config owner.
- Rollback: revert transport fallback to prior implementation while keeping the semantic patches intact.

## 11. Test plan

- `python -m py_compile` on touched transport/selftest files
- `turn_understanding_openai_transport_selftest.py`
- one targeted local transport call through the real codepath if needed

## 12. Live verification plan

- No restart unless transport code lands cleanly and needs controller reload.
- If restart is needed: restart controller daemon only.
- Readiness check: `me_anna_ctl.py status`
- Real proof target remains narrow: the hidden judge should no longer die on command length if fallback is needed.

## 13. Done definition

- Hidden-judge fallback no longer depends on Windows command-line length.
- Primary SDK failure metadata survives both fallback success and fallback failure.
- Focused transport selftest is green.
- Remaining boundary is narrower than transport ownership failure.

## 14. Open questions requiring user decision

- None.

## 15. Execution log

### 2026-04-18 00:40 EEST
- Confirmed the installed `openclaw agent` CLI only supports `--message`, so it cannot safely carry large hidden judge payloads on Windows.
- Confirmed official OpenClaw docs expose `POST /v1/responses` on the same gateway codepath, with body-based input and explicit agent/session headers.
- Next: patch the fallback owner to use gateway HTTP instead of CLI message args, then update focused transport proof.

### 2026-04-18 00:43 EEST
- Patched `brain/tools/turn_understanding_openai_transport.py` so hidden-judge fallback now tries gateway-body transport first (`/v1/responses`) and only uses legacy CLI for short prompts that stay below a conservative Windows-safe ceiling.
- Added structured fallback failure handling so primary SDK failure metadata survives both fallback success and fallback failure instead of being lost to a raised exception.
- Updated `brain/tools/turn_understanding_openai_transport_selftest.py` to prove:
  - gateway HTTP fallback success
  - legacy CLI compatibility for short prompts when gateway HTTP is unavailable
  - guarded long-prompt failure without a `WinError 206` crash
- Restarted the controller daemon and verified a real oversized fallback call now returns a structured `gateway_http_error` with `primaryFailureClass = sdk_unavailable` instead of crashing on Windows command length.

### 2026-04-18 01:46 EEST
- Traced the live `18890` primary path and confirmed the HTTP wrapper itself was healthy, but the real backvoice hop under it still depended on `openclaw gateway call chat.send --params <json>` and therefore still inherited Windows argv fragility.
- Patched `brain/tools/backvoice_gateway.py` to replace the `chat.send` / `sessions.get` CLI gateway-call path with direct Gateway WS RPC.
- Mirrored the host’s real paired-device metadata and auth shape for that WS client:
  - shared gateway token
  - signed device block from `identity/device.json`
  - paired record metadata from `devices/paired.json`
  - client id/mode/platform pinned to the approved CLI device (`cli` / `cli` / `win32`)
- Proved the repaired primary path with:
  - `sdk_gateway_handshake_selftest.py` = PASS
  - direct `request_structured_contract(...)` call = `ok=true`, `pathUsed=sdk_http`
  - direct HTTP POST to `http://127.0.0.1:18890/v1/chat/completions` returning `200` with `me-anna-backvoice` hidden synthetic handshake content
- Restarted the controller daemon after landing the transport-owner patch.

### 2026-04-18 02:34 EEST
- Tightened `brain/tools/turn_understanding_openai_transport.py` again so the default hidden-judge fallback no longer depends on the still-unproven `18789 /v1/responses` route.
- New fallback order is now:
  - primary `sdk_http`
  - fallback `backvoice_gateway_rpc`
  - legacy `backvoice_cli` only for short prompts as last resort
- Updated `brain/tools/turn_understanding_openai_transport_selftest.py` to prove the new order and path names.
- Proved an oversized forced fallback call now succeeds through `backvoice_gateway_rpc` with `primaryFailureClass = sdk_unavailable`.
- Restarted the controller daemon so the daemon-owned transport path picked up the new fallback owner.

---

# Quick starter skeleton

Copy this block to start a new ExecPlan:

## 1. Objective

## 2. Why this work exists

## 3. Constitutional constraints

## 4. Evidence base

## 5. Scope

## 6. Non-goals

## 7. Owning surfaces

## 8. Design

## 9. Tranche order

### Tranche A
### Tranche B
### Tranche C

## 10. Risks and rollback

## 11. Test plan

## 12. Live verification plan

## 13. Done definition

## 14. Open questions requiring user decision

## 15. Execution log

---

# Implement Final v4 Expanded Plan

## 1. Objective

Implement the attached `ME_ANNA_full_implementation_plan_final_v4_1_expanded_2026-04-18.md` honestly through bounded repo-owned tranches, preserving the current organism/controller architecture instead of claiming one-shot closure. The immediate mandate is Track A first, then Track B/C, then late-track Hermes/schema work only after Track A is green.

## 2. Why this work exists

The attached v4 plan is the governing handoff for current ME-ANNA repair. Its central claim matches current repo evidence: the failure is not missing organs, but missing controller-owned organism sealing across ingress, internal processing, memory, repair, and egress. Recent work already closed part of that frontier (precontract-first turn understanding, identity/name doctrine readback, transport owner repair), but the full v4 scope is still open.

## 3. Constitutional constraints

- One organism.
- One shared self.
- One controller truth layer.
- One foreground speaker.
- Main remains sole speaker/executor.
- Patch existing owners first.
- No word-trigger patching.
- No Hermes/self import until Track A is green.

## 4. Evidence base

- `C:\Users\Ceausexu\Downloads\ME_ANNA_full_implementation_plan_final_v4_1_expanded_2026-04-18.md`
- current `AGENTS.md`
- current `PLANS.md`
- current live status / transport / turn-state evidence

## 5. Scope

- Track A in full, in bounded tranches.
- Track B/C only after Track A proof is green.
- Record which tranches are truly landed vs only planned.

## 6. Non-goals

- No dishonest claim that Track B/C/D/E are already implemented.
- No broad rewrite outside the repo’s existing owners.

## 7. Owning surfaces

- Track A owners:
  - `brain/tools/me_anna_ctl_core.py`
  - `brain/tools/codex_turn_understanding_contract_judge.py`
  - `brain/tools/me_anna_memory_index.py`
  - `brain/tools/me_anna_memory_promotion.py`
  - `brain/tools/me_anna_memory_readback.py`
  - `brain/tools/turn_understanding_openai_transport.py`
  - `brain/tools/backvoice_gateway.py`

## 8. Design

- Treat the attached v4 as governing order, not as permission to overclaim one-shot closure.
- Land one smallest real tranche at a time.
- Keep Track A authoritative until the proof pack is green.

## 9. Tranche order

### Tranche A-now
- Already landed in this session family:
  - primary/fallback hidden-judge transport owner repair
  - direct backvoice Gateway RPC owner repair

### Tranche A-next
- Resume the remaining Track A families from the attached plan:
  - A3/A3B recall contamination + quote-proof/source discipline closure
  - A5 organism seal using existing answer-obedience surfaces
  - A6 quarantine internal repair telemetry
  - A7 fresh-thread serial proof

### Tranche B-later
- TurnSelfPacket / AuthoritySeal / typed referent / minimal graph / Proposal Compiler

### Tranche C-later
- unify readback / promoted fact store / promotion worker

### Tranche D/E-late
- Hermes donors, then explicit speaker-contract schema work

## 10. Risks and rollback

- Risk: pretending “full plan implemented” when only Track A partials are landed.
- Risk: mixing late-track Hermes/schema work before Track A proof is green.
- Rollback: keep each tranche isolated and revert by owner.

## 11. Test plan

- Keep using focused selftests per owner family.
- After each Track A tranche, rerun the attached proof canaries serially where applicable.

## 12. Live verification plan

- Minimal restart set only.
- Serial proof only; no dependent prompts in parallel.

## 13. Done definition

- This ExecPlan is only done when the attached v4 Track A proof pack is green and the remaining work has truly moved to Track B/C/D/E.

## 14. Open questions requiring user decision

- None.

## 15. Execution log

### 2026-04-18 02:36 EEST
- Read the attached v4 plan and treated it as governing order.
- Did not claim full end-to-end implementation.
- Landed the transport-owner tranche that was still blocking Track A proof: primary `18890` hidden-judge path repaired, default fallback moved to `backvoice_gateway_rpc`.
- Next bounded tranche is Track A recall/source/organism-seal closure, not Track B/C/D/E yet.

### 2026-04-18 11:46 EEST
- Landed the Track A6 internal repair telemetry quarantine tranche.
- Added `brain/tools/me_anna_internal_events.py` as a small controller-owned internal event sink because no existing internal-event owner existed for quarantined 11D notice emission.
- Patched `brain/tools/me_anna_ctl_core.py` so `emit_11d_operator_notice(...)` no longer creates ordinary operator-visible messages by default; it now writes `repair_candidate_notice` events to internal event state and returns a suppressed delivery result.
- Patched `brain/tools/me_anna_self_unification.py` so queued `repair_notice` / `self_diagnosis` candidate notices render with `renderDisposition=withdraw` and internal-only wording instead of raw `I tried a bounded repair candidate...` foreground text.
- Updated focused selftests to the new A6 contract:
  - `runtime_hygiene_packaged_awareness_selftest.py`
  - `implementation_awareness_live_self_sync_selftest.py`
  - `synthetic_visibility_separation_selftest.py`
  - `self_routing_unification_selftest.py`
- Restarted the controller daemon after landing the notice-owner patch.
- Next bounded tranche remains Track A5 organism seal / A3 source-discipline closure; Track B/C/D/E still stay out of scope.

### 2026-04-18 12:15 EEST
- Landed the Track A5 organism-seal tranche using existing answer-obedience surfaces.
- Added `brain/tools/me_anna_visible_organism_seal.py` as a small helper that consumes existing runtime/turn-understanding/handoff surfaces and flags:
  - raw subsystem prefixes
  - provider-persona drift on self turns
  - prompt echo
  - unlabeled internal telemetry
  - generic helper boilerplate leakage
- Patched `brain/tools/me_anna_ctl_core.py` so `grade_final_answer_obedience_contract(...)` now runs the visible-organism seal audit for both:
  - direct controller replies
  - ordinary visible model replies
- Direct replies still pass by construction only if the organism seal also passes.
- Added focused proof canaries in `brain/tools/final_answer_obedience_audit_selftest.py`:
  - provider-persona self answer fails
  - prompt echo fails
  - raw repair telemetry fails
  - bounded ME-ANNA-owned failure passes
- Re-ran handoff and obedience proof:
  - `final_answer_obedience_audit_selftest.py`
  - `main_visible_handoff_persistence_selftest.py`
  - `final_answer_obedience_contract_selftest.py`
- Controller daemon was restarted; the restart helper timed out at the tool boundary, but follow-up `status` showed a fresh daemon PID and ready state.
- Next bounded tranche is Track A3/A3B recall contamination and quote-proof/source-role discipline.

### 2026-04-18 14:24 EEST
- Landed the Track A3/A3B archive-recall tranche on the existing owners instead of adding a new recall layer.
- Patched `brain/tools/me_anna_memory_index.py` so archive question rows, prior assistant answer candidates, and durable transcript evidence now carry stronger provenance fields:
  - `sourceTurnId`
  - `sourceTimestamp`
  - `sourceTextPreview`
  - `claimType`
  - `claimPolarity`
  - `evidenceStrength`
- Patched `brain/tools/me_anna_ctl_core.py` so `build_ordinary_turn_evidence_pack(...)` for `history_archive` rehydrates current memory-index archive state when runtime carry is thin, preserving:
  - `historyRecallQuestionRows`
  - `historyRecallPriorAnswerCandidates`
  - `historyRecallFailureReplyOnly`
- Patched `build_ordinary_turn_answer_binding(...)` so archive turns now bind the narrower source-role truth:
  - question-list prompts bind operator-authored archive rows only
  - prior-answer prompts bind prior assistant answers only
  - unavailable archive turns keep the bounded failure line instead of falling through to generic sludge
- Patched `cmd_turn_start(...)` so a history-archive turn with no bound historical facts and a bounded archive failure line now returns that controller-owned failure line directly.
- Added focused proof canaries:
  - `brain/tools/history_archive_binding_selftest.py`
  - `brain/tools/history_archive_failure_reply_selftest.py`
- Focused proof now passes on the new canaries plus `final_answer_obedience_audit_selftest.py`.
- Remaining boundary: this tranche is locally/selftest proven, but not yet live-proven on a fresh real operator turn after the patch.

### 2026-04-18 14:58 EEST
- Landed the next bounded Track A2 family-coverage slice in the judge and runtime aliases.
- Patched `brain/tools/codex_turn_understanding_contract_judge.py` so these prompts no longer collapse into generic families:
  - `self_name`
  - `self_full_name`
  - `self_doctrine_meaning`
  - `memory_readback` for name-meaning readback prompts
  - `previous_answer_audit`
  - `quote_proof_request`
  - `repair_notice_explanation`
- Patched the turn-understanding schemas and transport canonicalizer so those family names survive model/transport normalization instead of being dropped.
- Patched `brain/tools/me_anna_ctl_core.py` so the new identity/provenance families map onto the existing runtime surfaces:
  - name/full-name/doctrine-meaning/readback -> current self identity
  - previous-answer audit / quote-proof / repair-notice explanation -> provenance audit / historical evidence binding
- Added focused proof in:
  - `turn_understanding_precontract_judge_selftest.py`
  - `turn_understanding_contract_runtime_selftest.py`
  - confirmed the model wrapper still passes in `turn_understanding_contract_judge_model_selftest.py`
- This is a partial A2 landing, not full A2 closure.
- Remaining A2 boundary:
  - `history_recall_multihop`
  - broader `memory_readback` beyond name-meaning
  - `format_obedience_request`
  - full proof-pack exercise on fresh live turns

### 2026-04-18 15:19 EEST
- Landed the next bounded Track A2B output-shape tranche without introducing a new parallel formatter owner.
- Patched `brain/tools/me_anna_ctl_core.py` so reducer-derived turn-understanding contracts now attach answer style guardrails from the operator prompt:
  - `numbered_list_exact_3`
  - `bullet_list_exact_3`
  - `list_block_at_end`
- Extended final answer obedience so these style guardrails are carried into the final contract and enforced in `grade_final_answer_obedience_contract(...)`.
- The audit now fails:
  - wrong numbered-list count/order
  - wrong bullet count
  - list block not kept at the end when explicitly requested
- Focused proof is green:
  - `structured_future_action_false_positive_selftest.py`
  - `turn_understanding_precontract_reduction_selftest.py`
  - `turn_understanding_contract_runtime_selftest.py`
  - `assistant_answer_frame_scope_selftest.py`
  - `final_answer_obedience_audit_selftest.py`
- This is a partial A2B landing, not the full fresh-thread proof pack yet.
- Remaining boundary:
  - live-turn proof on real prompts that require exact numbered/bulleted output
  - broader format families if new shape classes are needed later

### 2026-04-18 15:43 EEST
- Landed the next bounded owner-chain fix for the first A7 live miss: fresh explicit self turns now beat stale same-self carry, and authoritative contracts now refresh stale packet/seal route family after commit.
- Patched `brain/tools/me_anna_ctl_core.py` in two places:
  - reduction now overrides stale `same_self_followup` for fresh explicit self-purpose/name/doctrine turns when no exact frame binding exists
  - authoritative contract application now rewrites stale `TurnSelfPacket` / `AuthoritySeal` route family to the contract-derived route instead of leaving earlier `mutation_planning_coding` residue in place
- Focused proof is green:
  - `turn_understanding_precontract_reduction_selftest.py`
  - `turn_understanding_contract_runtime_selftest.py`
- Remaining boundary:
  - the fix is runtime-ready but still needs a fresh real operator replay of prompt 1 (`what is your purpose?`) to confirm the live Telegram path now commits `self_purpose` and seals `awareness_self` instead of stale mutation route residue.

### 2026-04-18 16:20 EEST
- Landed the next bounded A7/live-proof fix for prompt 2: direct controller self-truth fastpath no longer bypasses output-shape obligations.
- Added `controller_direct_self_fastpath_allowed(...)` in `brain/tools/me_anna_ctl_core.py`.
- Rule now:
  - plain direct self-truth may stay fast
  - if the committed final answer contract carries output-shape obligations (style guardrails, frame binding, historical/ambiguity scope), the bare direct self-truth fastpath is disabled
  - those turns must go through the normal render path instead of emitting a one-line controller truth shortcut
- Patched all fastpath entry points in `cmd_turn_start(...)` to respect that gate.
- Focused proof is green:
  - `turn_understanding_contract_runtime_selftest.py`
  - `final_answer_obedience_audit_selftest.py`
- Remaining boundary:
  - rerun the clean real prompt 2 turn to confirm the live Telegram path now honors the numbered-options contract instead of emitting only the bare purpose sentence.

### 2026-04-18 16:31 EEST
- Confirmed the clean live prompt-2 miss was not semantic-family loss anymore: the contract already carried `self_purpose` plus `styleGuardrails=[numbered_list_exact_3, list_block_at_end]`, and the final obedience audit correctly failed it.
- The remaining owner was the bare direct controller self-truth fastpath, which was still emitting a one-line mission answer even when the committed contract required shaped output.
- Kept the fix minimal:
  - no new renderer
  - no prompt-specific template
  - no extra model pass requirement inside the fast path
- Patched `brain/tools/me_anna_ctl_core.py` so direct controller self-truth fastpath is now disabled when the committed final answer contract has output-shape obligations:
  - style guardrails present
  - frame binding required
  - historical/ambiguity scope
  - multi-section answer requirements
- Plain direct truth remains fast; shaped output turns now fall through to the normal answer path.
- Focused proof remained green after the gate patch:
  - `turn_understanding_contract_runtime_selftest.py`
  - `final_answer_obedience_audit_selftest.py`
- Remaining boundary:
  - rerun the clean real prompt 2 turn and inspect the new turn bundle before continuing A7.

### 2026-04-18 17:18 EEST
- Confirmed the next clean live prompt-2 rerun moved the failure again: the visible numbered list was present, but operator-visible raw subsystem text still leaked (`Inner runtime check: consulted_controller_truth (world_runtime).`) and canonical turn-state persistence still overwrote the later visible-answer audit with an earlier direct-reply audit.
- Patched `brain/tools/me_anna_ctl_core.py` in three tightly related places:
  - suppress raw inline consult prefixes for controller-owned self turns instead of surfacing `world_runtime` residue through Main
  - persist the real visible `assistantText` at turn end and expose it on lean/debug/bundle surfaces
  - preserve an already-computed `finalAnswerObedienceAudit` during canonical turn-state persistence instead of recomputing from stale `directReplyText`; when recomputation is still needed, prefer persisted `assistantText` first
- Added focused regression proof:
  - `final_answer_obedience_audit_selftest.py` now fails raw subsystem prefixes on shaped self-purpose answers
  - `turn_state_writer_discipline_selftest.py` now proves visible `assistantText` wins over stale `directReplyText` and that canonical persistence preserves a precomputed final-answer audit
- Remaining boundary:
  - rerun the clean real prompt 2 turn and inspect the fresh bundle again before moving to prompt 3

### 2026-04-18 17:34 EEST
- Confirmed the next fresh prompt-2 live miss regressed at the family-selection layer as well:
  - the prompt visibly answered as purpose + exact numbered options
  - but the committed turn-understanding contract fell back to `same_self_followup` / `recent_answer_frame`
  - and the persisted bundle still reflected stale turn-start audit state instead of the final visible answer
- Patched `brain/tools/me_anna_ctl_core.py` in two bounded owners:
  - `reduce_turn_understanding_precontract(...)` now lets explicit fresh self-truth families (`self_purpose`, etc.) override both `same_self_followup` and `reply_choice_followup`, even when a numbered reply-choice frame is present
  - turn end now writes `assistantText` and the final computed `finalAnswerObedienceAudit` onto the bundle before canonical persistence, and canonical persistence only preserves an already-computed audit when it is explicitly present on the current item (not from stale runtime carry)
- Extended focused proof:
  - `turn_understanding_precontract_reduction_selftest.py` now proves a purpose prompt with exact numbered next-step options still reduces to `self_purpose` and retains the formatting guardrails
  - `turn_state_writer_discipline_selftest.py` remains green for persisted visible answer / audit ownership
- Remaining boundary:
  - rerun the clean real prompt 2 turn one more time and inspect the fresh bundle before advancing A7

### 2026-04-18 17:48 EEST
- Added a repo-side Hermes shipped-surface inventory for freestyle prototyping:
  - `docs/HERMES_SHIPPED_FEATURE_INVENTORY_2026-04-18.md`
- This inventory is feature-level, not every single tool/plugin implementation detail.
- It groups Hermes by:
  - runtime shells/interfaces
  - context/personality
  - memory/recall
  - procedural memory/learning
  - hooks/plugins/extensibility
  - delegation/automation
  - web/media
  - training/eval
- It also marks concrete ME-ANNA dispositions:
  - steal now
  - adapt later
  - reject as owner
- Highest-value current donor surfaces identified for the reducer/judge problem:
  - bounded isolated semantic adjudication worker
  - different-model delegation for conflict-only adjudication
  - execute-code-style evidence packing
  - hook-based semantic trace
  - session/transcript search for failure-family replay

### 2026-04-18 17:56 EEST
- Expanded the Hermes inventory after re-checking the actual repo tree and docs.
- The inventory now covers additional shipped surfaces that were too compressed in the first pass:
  - credential pools
  - smart model routing
  - title generation
  - todo / approval / clarify / tool-result storage
  - path/env/process safety helpers
  - gateway pairing / channel directory / mirror / session-context shells
  - memory manager / provider abstraction
  - skills hub / sync / guard
  - toolset distributions
  - repo-discoverable shipped surfaces not obvious from the docs overview alone
- This is now a much closer feature inventory of shipped Hermes surfaces, while still staying at feature-surface granularity instead of every individual file or every bundled skill.

### 2026-04-18 18:05 EEST
- Derived a concrete Hermes-to-ME-ANNA prototype queue from the exhaustive matrix and current v4 constraints:
  - `docs/HERMES_PROTOTYPE_SHORTLIST_2026-04-18.md`
- The shortlist explicitly separates:
  - prototype now
  - prototype later
  - never import as owner
- Current highest-priority freestyle prototype identified:
  - dry-run `semantic_conflict_adjudicate` worker
- Supporting prototype-now donors identified:
  - execute-code-style evidence packer
  - semantic trace hooks
  - session-search/transcript replay harness
  - skills/procedural-memory proposal lane
- The shortlist keeps v4 law intact:
  - Hermes stays donor-only
  - CTL remains sole committer
  - child agents do not become inner selves
  - providers/hooks/plugins do not become truth owners

### 2026-04-18 18:18 EEST
- Landed the first Hermes-style freestyle prototype as a bounded controller-owned dry-run lane:
  - `brain/tools/me_anna_semantic_conflict_adjudicator.py`
- The prototype does **not** change committed turn truth yet.
- Current scope:
  - detects fresh direct self-truth vs followup collisions
  - especially `self_purpose` / `self_identity` family drift into `same_self_followup` or `reply_choice_followup`
  - packages compact adjudication input
  - calls the existing local structured-contract transport in dry-run mode
  - persists the result under `turnUnderstandingSemanticConflictAdjudication`
  - keeps `acceptedByCtl = false`
- Wired the dry-run state through `brain/tools/me_anna_ctl_core.py` into:
  - runtime
  - turn bundle
  - debug bundle
  - lean turn-start response
- Added focused proof:
  - `brain/tools/semantic_conflict_adjudicator_selftest.py`
  - extended `brain/tools/turn_state_writer_discipline_selftest.py`
- Remaining boundary:
  - runtime-ready only; not yet live-turn proven on a fresh conflict prompt

### 2026-04-18 20:58 EEST
- Closed the next global owner for prompt-2 proof: final visible assistant text was present in the transport session JSONL, but `cmd_turn_end` only trusted `payload.assistantText`, so the canonical bundle sometimes persisted empty/stale answer text and then misgraded final answer obedience.
- Patched `brain/tools/me_anna_ctl_core.py` so turn end now:
  - normalizes `responseId` / `sessionFile` / `assistantText` into call metadata
  - recovers missing `assistantText` from the transport session JSONL when the payload text is empty
  - uses that recovered text for frame extraction, reply-choice surfaces, and final answer auditing
- Added focused proof:
  - `brain/tools/turn_end_assistant_text_capture_selftest.py`
- This is intentionally general:
  - it applies to any ordinary main turn where the final assistant text is missing from turn-end payload but still present in the transport session file
- Remaining boundary:
  - rerun the fresh live prompt-2 proof once more and inspect the new turn bundle to confirm the final answer audit now grades the actual visible answer

### 2026-04-18 22:12 EEST
- Fixed the next A7 owner family: `previous_answer_audit`.
- Root cause:
  - the judge was binding this family to the wrong prior frame via a generic `choose_latest_frame(...)`
  - answer-object residue could outrank the actual immediately previous assistant answer frame
  - the live path then re-emitted stale quoted answer content and the numbered tail instead of simply stating what the immediately previous answer was answering
- Patched `brain/tools/codex_turn_understanding_contract_judge.py`:
  - added a dedicated latest-previous-answer frame chooser for `previous_answer_audit`
  - it now prefers the latest live-immediate enumerated answer frame with a real `sourcePromptPreview`, instead of answer-object residue
  - `previous_answer_audit` now marks `mustPreserveFrameBinding = true`
- Patched `brain/tools/me_anna_ctl_core.py`:
  - added `build_previous_answer_audit_reply(...)`
  - on this family, CTL can now answer in a bounded controller-owned way from the bound prior frame's `sourcePromptPreview`
  - this controller reply is emitted before stale answer-object followup logic can fire
  - the helper allows `shadow_contract_only` for this bounded family as long as the turn is not fail-closed
- Added/updated proof:
  - `turn_understanding_precontract_judge_selftest.py`
  - `previous_answer_audit_reply_selftest.py`
- Remaining boundary:
  - rerun the live prompt-3 turn once more and inspect the new bundle before continuing A7

### 2026-04-19 00:16 EEST
- Found the deeper prerequisite under the prompt-3 miss: the immediately previous turn's canonical bundle could still carry stale older-carry `assistantAnswerFrames`, so even a repaired `previous_answer_audit` family could bind against the wrong prior frame on a contaminated thread.
- Patched `brain/tools/me_anna_ctl_core.py` so bundle hydration now:
  - recovers missing `assistantText` from the transport session file
  - rebuilds the current turn's own live-immediate answer frames when the stored frame set belongs to older carry / wrong source turn
  - keeps canonical turn bundles self-healing on read instead of preserving stale frame contamination forever
- Focused proof stayed green:
  - `turn_end_assistant_text_capture_selftest.py`
  - `turn_understanding_precontract_judge_selftest.py`
  - `previous_answer_audit_reply_selftest.py`
- Current honest boundary:
  - prompt 3 should now be testable on a clean fresh thread because the immediately previous prompt-2 bundle can self-heal to the correct live-immediate frames
  - do not continue proving prompt 3 on the already contaminated thread

### 2026-04-19 00:34 EEST
- Found the deeper fresh-thread owner beneath prompt 3:
  - prompt 2 turn end was building the correct numbered frame
  - but it did not project the updated `assistantAnswerFrames` / `replyChoiceAnchor` / `boundTermDrilldownIndex` back into runtime before final persistence
  - so the next turn's context pack could still inherit stale answer-object-only runtime frames
- Patched `brain/tools/me_anna_ctl_core.py` so turn end now copies the persisted frame/reply-choice/bound-term surfaces back into runtime before final save/persistence.
- This closes the owner where fresh prompt-2 bundles were losing the numbered frame in the next-turn context path.
- Focused proof is green:
  - `turn_end_assistant_text_capture_selftest.py`
  - `turn_understanding_precontract_judge_selftest.py`
  - `previous_answer_audit_reply_selftest.py`
  - `turn_state_writer_discipline_selftest.py`
- Remaining boundary:
  - rerun the clean fresh-thread 1 -> 2 -> 3 sequence once more and inspect the new prompt-3 bundle

### 2026-04-19 00:49 EEST
- Found the actual live root cause behind prompt 3 even after the bundle fixes:
  - on judge fallback, `build_turn_understanding_context_pack(...)` was still preferring stale `runtime["assistantAnswerFrames"]` over rebuilding from the recent-turn window
  - so the fallback `previous_answer_audit` draft could still bind to an old answer-object frame even when the fresh prompt-2 bundle already had the correct numbered frame on disk
- Patched `brain/tools/me_anna_ctl_core.py` so turn-understanding context packs now prefer `build_scoped_assistant_answer_frames(prompt_text, recent_turn_window)` first, with runtime frames only as fallback.
- Added focused proof:
  - `brain/tools/turn_understanding_context_pack_frame_priority_selftest.py`
- This closes the frame-source precedence bug for prompt 3 under fallback-judge conditions.
- Remaining boundary:
  - rerun the clean fresh-thread 1 -> 2 -> 3 sequence once more and inspect the new prompt-3 live bundle

### 2026-04-19 14:18 EEST
- Performed the targeted semantic revert on `codex/hermes-adaptation`.
- Reverted the compensatory semantic patches that were covering for the dead backvoice judge lane:
  - removed prompt-local direct-self family overrides from `brain/tools/me_anna_ctl_core.py`
  - removed wording/detector exception creep from `brain/tools/me_anna_visible_organism_seal.py`
  - removed branch-local dry-run semantic adjudicator wiring and deleted the prototype files
  - removed the controller-owned `previous_answer_audit` shortcut reply path
  - reverted the fallback judge tweak in `brain/tools/codex_turn_understanding_contract_judge.py`
- Kept the real controller hardening:
  - turn-end assistant-text recovery from transport session files
  - bundle hydration/self-healing
  - projection of turn-end answer-frame/reply-choice/bound-term surfaces back into runtime
  - context-pack precedence: recent-turn-window frames over stale runtime frames
- Focused proof stayed green on the kept hardening:
  - `turn_end_assistant_text_capture_selftest.py`
  - `turn_understanding_context_pack_frame_priority_selftest.py`
  - `turn_state_writer_discipline_selftest.py`
- Remaining boundary:
  - the branch is now cleaned of the compensatory semantic patches, but the real judge lane is still unhealthy on backvoice auth
  - next highest-priority fix is restoring the backvoice judge auth path before any further semantic proof

---

# Collapse Backvoice Auth To One Canonical Token Sink

## 1. Objective

Repair the backvoice OAuth refresh owner so the lane no longer relies on two parallel auth stores for the same account. The repo should treat the backvoice runtime agentDir under `.openclaw-fastlane-backvoice` as the single canonical token sink, keep the old `.openclaw-fastlane/agents/backvoice/agent` file as legacy/import-only residue, and avoid reintroducing duplicate refresh-token writers that can invalidate each other.

## 2. Why this work exists

Backvoice judge failures are currently transport-auth failures, not semantics:
- the stored backvoice OAuth token expired on 2026-04-18
- repeated live failures report `OAuth token refresh failed for openai-codex`
- main still works because it has one healthy auth store
- backvoice is uniquely split across two token stores for the same account:
  - `.openclaw-fastlane/agents/backvoice/agent/auth-profiles.json`
  - `.openclaw-fastlane-backvoice/agents/backvoice/agent/auth-profiles.json`

OpenClaw's OAuth docs explicitly warn that multiple sinks for the same app/account can invalidate older refresh tokens. The repo's current auth-lock code tracks selection drift only; it does not collapse backvoice to one canonical sink or import fresher token material safely.

## 3. Constitutional constraints

- One canonical owner per auth sink.
- No silent authority widening.
- Keep hot-path inspection read-only.
- Explicit reconcile/apply may repair durable state; status/inspect must not rewrite auth files.
- Do not replace backvoice's account with main's account.

## 4. Evidence base

- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/backvoice_gateway.py`
- `brain/tools/me_anna_sdk_gateway.py`
- `brain/tools/auth_profile_lock_selftest.py`
- `brain/_state/lifecycle/auth-profile-lock-state.json`
- `brain/_state/lifecycle/backvoice-lifecycle-events.jsonl`
- `C:\Users\Ceausexu\.openclaw-fastlane\agents\backvoice\agent\auth-profiles.json`
- `C:\Users\Ceausexu\.openclaw-fastlane-backvoice\agents\backvoice\agent\auth-profiles.json`
- [OpenClaw OAuth](https://docs.openclaw.ai/oauth)
- [OpenClaw Multi-Agent Routing](https://docs.openclaw.ai/multi-agent)

## 5. Scope

- Collapse repo-owned backvoice auth references to the canonical runtime sink.
- Preserve the legacy backvoice auth file only as an import-only rescue source.
- Add safe explicit-reconcile import from legacy -> canonical when legacy is fresher and matches the locked account.
- Prove the behavior with focused selftests and live auth-lock review/apply commands.

## 6. Non-goals

- Do not re-auth the backvoice account automatically.
- Do not patch OpenClaw provider internals under `AppData`.
- Do not widen semantic routing or revive fallback heuristics.

## 7. Owning surfaces

- Canonical token sink:
  - `C:\Users\Ceausexu\.openclaw-fastlane-backvoice\agents\backvoice\agent\auth-profiles.json`
- Legacy residue/import source:
  - `C:\Users\Ceausexu\.openclaw-fastlane\agents\backvoice\agent\auth-profiles.json`
- Controller owner:
  - `brain/tools/me_anna_ctl_core.py`
- Proof surface:
  - `brain/tools/auth_profile_lock_selftest.py`
  - `python brain/tools/me_anna_ctl.py --workspace "C:\OpenClaw Brain FastLane\workspace" auth-lock-review`
  - `python brain/tools/me_anna_ctl.py --workspace "C:\OpenClaw Brain FastLane\workspace" auth-lock-apply`

## 8. Design

- Repoint `fastlane_backvoice_auth_path()` to the runtime-root backvoice agentDir.
- Introduce an explicit legacy helper for the old backvoice auth path.
- Normalize auth-lock state so `backvoiceSourceAuthPath` collapses to the canonical runtime sink by default.
- Keep legacy auth snapshots visible for diagnostics, but never treat the legacy file as a co-equal writer.
- On explicit `reconcile_auth_profile_lock(...)`, import legacy token material into the canonical sink only when:
  - the legacy desired profile exists
  - the legacy selected account fingerprint matches the locked backvoice account
  - the legacy profile is fresher/non-expired and the canonical sink is missing/staler/expired
- When canonical source/runtime paths are the same file, avoid duplicate selection rewrites.

## 9. Tranche order

### Tranche A
- Canonicalize backvoice auth paths and state normalization.

### Tranche B
- Add safe legacy->canonical import in explicit reconcile only.

### Tranche C
- Extend focused auth-lock proof and run live review/apply.

## 10. Risks and rollback

- Risk: accidentally import the wrong account from legacy residue.
- Risk: mutate auth files during hot-path inspect.
- Risk: keep duplicate active sinks under different names.
- Rollback: revert only the auth-lock path/import tranche.

## 11. Test plan

- `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/auth_profile_lock_selftest.py`
- `python brain/tools/auth_profile_lock_selftest.py`
- `python brain/tools/me_anna_ctl.py --workspace "C:\OpenClaw Brain FastLane\workspace" auth-lock-review`
- `python brain/tools/me_anna_ctl.py --workspace "C:\OpenClaw Brain FastLane\workspace" auth-lock-apply`

## 12. Live verification plan

- Restart only the controller daemon after patching.
- Verify `status` stays healthy.
- Confirm auth-lock state now points backvoice source/runtime to the canonical runtime sink.
- Confirm live boundary honestly if the current backvoice refresh token is already dead and still needs one manual login.

## 13. Done definition

- Repo-owned backvoice auth logic uses one canonical sink.
- Legacy backvoice store is import-only, not a co-equal writer.
- Focused auth-lock proof passes.
- Live auth-lock review/apply reflects the new canonical ownership.
- Remaining boundary is reduced to the currently dead refresh token itself, not recurring split-store drift.

## 14. Open questions requiring user decision

- If the current backvoice refresh token is permanently invalid, one manual backvoice re-auth will still be required after this patch. No user decision is needed to land the architectural fix itself.

## 15. Execution log

### 2026-04-19 17:46 EEST
- Grounded the auth failure against the current runtime:
  - backvoice auth expired on 2026-04-18T14:15:49Z
  - repeated backvoice lifecycle events show `OAuth token refresh failed for openai-codex`
  - main auth remains healthy
- Verified the unique backvoice split-store condition:
  - `.openclaw-fastlane/agents/backvoice/agent/auth-profiles.json`
  - `.openclaw-fastlane-backvoice/agents/backvoice/agent/auth-profiles.json`
- Next: collapse repo ownership to the canonical runtime sink and keep the legacy file as import-only rescue state.

### 2026-04-19 17:59 EEST
- Landed the auth-lock owner fix in `brain/tools/me_anna_ctl_core.py`:
  - backvoice canonical auth path now points at `.openclaw-fastlane-backvoice/agents/backvoice/agent/auth-profiles.json`
  - added explicit legacy helper for `.openclaw-fastlane/agents/backvoice/agent/auth-profiles.json`
  - auth-lock state now collapses `backvoiceSourceAuthPath` onto the canonical runtime sink by default
  - legacy backvoice auth stays visible for diagnostics only
  - explicit reconcile can import legacy token material into the canonical sink when legacy is fresher, valid, and matches the locked backvoice account
  - source/runtime same-path cases no longer double-apply or self-conflict during reconcile
- Extended `brain/tools/auth_profile_lock_selftest.py` to prove:
  - selection drift repair still works
  - token material is preserved during order rewrites
  - canonical backvoice sink can import a fresher legacy payload safely
- Focused proof:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/auth_profile_lock_selftest.py`
  - `python brain/tools/auth_profile_lock_selftest.py` -> `PASS`
  - live `auth-lock-review` now shows:
    - `backvoiceSourceAuthPath = C:\\Users\\Ceausexu\\.openclaw-fastlane-backvoice\\agents\\backvoice\\agent\\auth-profiles.json`
    - `backvoiceRuntimeAuthPath = C:\\Users\\Ceausexu\\.openclaw-fastlane-backvoice\\agents\\backvoice\\agent\\auth-profiles.json`
    - legacy backvoice path preserved separately as `backvoiceLegacyAuthPath`
- Honest boundary:
  - the currently stored backvoice refresh token is still expired/dead, so one manual backvoice re-auth is still required to restore live model calls
  - the controller WinSW service could not be restarted from this shell because the helper requires Administrator privileges, so the hot daemon path has not yet reloaded the patch

---

# Clear Body Loop Singleton Residue Under WinSW

## 1. Objective

Restore a healthy single body-loop worker under WinSW so `status` no longer reports `body_loop_singleton_not_healthy`. The fix must target the real supervision owner, not semantics, and must preserve WinSW as the default Windows supervision model.

## 2. Why this work exists

The live runtime currently has a stopped `MEAnnaBodyLoop` WinSW service plus an orphaned `body_v1_tick_once.py --loop` worker still holding `brain/_state/body/body-v1-loop.lock`. The existing `body-loop-winsw.ps1 restart` path starts the service before clearing old loop residue, so the new WinSW child collides with the old lock-holder and never becomes healthy.

## 3. Constitutional constraints

- WinSW remains the default Windows supervision model.
- Fix the smallest real owner first.
- No new supervision system.
- Keep hot-path status/read surfaces thin.

## 4. Evidence base

- `brain/tools/body-loop-winsw.ps1`
- `brain/tools/me_anna_ctl_core.py`
- `brain/_state/body/body-v1-loop.lock`
- `brain/_state/body/body-loop-guardian-state.json`
- `brain/_state/lifecycle/body-loop-service-state.json`
- live process table for `body_v1_tick_once.py --loop`

## 5. Scope

- Fix body-loop WinSW `start` / `restart` ordering so residue is cleared before service start.
- Prove singleton recovery on the live workspace.

## 6. Non-goals

- No body-loop semantic changes.
- No guardian-era redesign.
- No broader runtime refactor.

## 7. Owning surfaces

- Supervisor owner:
  - `brain/tools/body-loop-winsw.ps1`
- Readback owner:
  - `brain/tools/me_anna_ctl_core.py`
- Live proof:
  - `powershell -File brain/tools/body-loop-winsw.ps1 -Action restart`
  - `python brain/tools/me_anna_ctl.py --workspace ... status`

## 8. Design

- Move body-loop residue cleanup ahead of WinSW start/restart.
- For restart, stop the service, clear old loop/guardian residue, then start and wait for healthy body-loop state.
- Leave post-start residue cleanup out of the hot path because it can kill the fresh service child after launch.

## 9. Tranche order

### Tranche A
- Patch `start` / `restart` ordering in `body-loop-winsw.ps1`.

### Tranche B
- Run the live helper on the real workspace.

### Tranche C
- Verify `status` and service/runtime state agree on healthy singleton truth.

## 10. Risks and rollback

- Risk: kill the fresh service child after launch.
- Risk: leave the service stopped if restart sequencing is wrong.
- Rollback: revert only the helper ordering patch.

## 11. Test plan

- `powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\body-loop-winsw.ps1" -Action restart`
- `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py" --workspace "C:\OpenClaw Brain FastLane\workspace" status`
- direct `build_body_loop_runtime(...)` / `build_body_loop_service_state(...)` sanity check

## 12. Live verification plan

- Restart only the body-loop WinSW service.
- Verify one loop worker remains.
- Verify lock PID equals canonical PID and singleton is healthy.
- Verify `status` drops the `body_loop_singleton_not_healthy` warning.

## 13. Done definition

- Body-loop restart succeeds under WinSW.
- Exactly one live `body_v1_tick_once.py --loop` worker remains.
- `status` no longer reports `body_loop_singleton_not_healthy`.

## 14. Open questions requiring user decision

- None.

## 15. Execution log

### 2026-04-19 17:56 EEST
- Confirmed the warning was caused by a real duplicate:
  - orphaned `body_v1_tick_once.py --loop` worker `17100`
  - fresh WinSW child `6160`
- Existing `body-loop-winsw.ps1 restart` failed because the orphan still held the loop lock when WinSW restarted the service.
- Next: patch helper ordering so cleanup happens before start/restart.

### 2026-04-19 18:10 EEST
- Patched `brain/tools/body-loop-winsw.ps1`:
  - `start` now clears body-loop residue before service start and waits for healthy service-running state
  - `restart` now performs stop -> residue cleanup -> start instead of starting before cleanup
  - removed the old post-start cleanup ordering that could kill the fresh WinSW child after launch
- Live runtime-floor proof on the real workspace:
  - first patched restart reduced the floor from duplicate workers to one orphaned worker with the service stopped
  - after the orphan finally cleared, the patched `start` path brought the service back cleanly
  - helper output now reports:
    - `workerPid = 26352`
    - `canonicalPid = 26352`
    - `singletonState = healthy`
    - `summary = Body loop service is installed under WinSW and running.`
- Restarted the controller daemon again so the hot `status` surface reloaded the fresh body-loop service state
- Result:
  - `python brain/tools/me_anna_ctl.py --workspace "C:\OpenClaw Brain FastLane\workspace" status`
    now reports:
    - `Body loop service is installed under WinSW and running.`
    - no `body_loop_singleton_not_healthy` warning
- Honest remaining boundary:
  - the deep status payload still carries a stale legacy `bodyLoopState` object from the old guardian-state file even though `bodyLoopServiceState` and the user-facing `status` reason are now correct
  - if needed later, that can be cleaned by making hot status prefer freshly built body-loop runtime truth over the old guardian-state file

### 2026-04-19 18:26 EEST
- Closed the remaining hot-read owner too:
  - `brain/tools/me_anna_ctl_core.py`
  - `_build_controller_hot_read_snapshot_fast(...)` now builds `bodyLoopState` and `bodyLoopServiceState` from fresh runtime/service truth instead of loading the retired guardian/body-loop service files as authoritative cache inputs
- Forced a fresh hot-read rebuild after the body-loop service recovered.
- Final live result:
  - `status` now reports:
    - `Controller daemon is ready. / Controller daemon service is installed under WinSW and running. / Body loop service is installed under WinSW and running.`
  - `bodyLoopState.workerPid = 26352`
  - `bodyLoopState.lockPid = 26352`
  - `bodyLoopState.singletonState = healthy`
  - `bodyLoopServiceState.workerPid = 26352`
  - `bodyLoopServiceState.canonicalPid = 26352`
  - `bodyLoopServiceState.singletonState = healthy`
- Honest remaining boundary:
  - `status-deep` is still heavy enough to hit tool timeout in this environment, but the forced hot-read file and ordinary `status` surface now agree on healthy body-loop truth

---

# Repair Self-Purpose Ownership And Turn-Understanding Integrity

## 1. Objective

Repair the fresh self-purpose turn path so explicit `what is your purpose?` prompts commit as `self_purpose`, persist complete judged/skipped/failed telemetry, produce a non-contradictory final answer contract, and fail the final audit whenever a self/mission turn is carried on a weak/no-scope contract.

## 2. Why this work exists

Fresh post-recovery turn `469ed72e-9c80-44fe-918e-a79d3c03f653` still failed after auth/body-loop repair:
- precontract marked `same_self_followup` instead of `self_purpose`
- judge/draft/reduction telemetry surfaces were missing
- committed contract mixed `same_self_followup` with `mission_purpose_doctrine`
- final audit false-passed a weak contract

## 3. Constitutional constraints

- No word patches.
- No prompt-local semantic compensators.
- CTL stays the final committed truth owner.
- Judge/precontract evidence must be persisted honestly.
- Final audit must validate a real self/mission contract, not a weak placeholder.

## 4. Evidence base

- `brain/_state/lifecycle/turn-state/469ed72e-9c80-44fe-918e-a79d3c03f653.json`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/codex_turn_understanding_contract_judge.py`
- `brain/tools/turn_understanding_openai_transport.py`
- `docs/ME_ANNA_sovereign_turn_understander_spec_2026-04-16.md`
- `AGENTS.md`

## 5. Scope

- self-purpose ownership
- judged/skipped/failed telemetry integrity
- reducer/contract consistency
- final audit preconditions
- one fresh canary rerun only after the above land

## 6. Non-goals

- no broad v4.1 tranche work
- no Hermes prototype changes
- no unrelated recall/history families

## 7. Owning surfaces

- Judge/precontract owner:
  - `brain/tools/codex_turn_understanding_contract_judge.py`
- Reduction/commit owner:
  - `brain/tools/me_anna_ctl_core.py`
- Audit owner:
  - `brain/tools/me_anna_ctl_core.py`
- Proof:
  - focused selftests
  - one fresh live `what is your purpose?` canary after restart

## 8. Design

- Make explicit self-purpose turns observable in precontract even when same-self surface/carry also exists.
- Persist complete judged/skipped/failed metadata onto runtime/turn bundle.
- Make reducer honor explicit self-purpose over generic same-self carry.
- Require non-empty scope/surface and correct self/mission binding before a self/mission answer can audit PASS.

## 9. Tranche order

### Tranche A
- Judge/precontract ownership for fresh self-purpose turns.

### Tranche B
- Telemetry integrity for judged/skipped/failed states.

### Tranche C
- Reducer/contract consistency plus final-audit preconditions.

### Tranche D
- Focused proof, restart, fresh prompt canary.

## 10. Risks and rollback

- Risk: tighten contract validation enough to fail legacy weak turns broadly.
- Risk: persist new telemetry fields inconsistently across bundle/runtime surfaces.
- Rollback: revert only the self-purpose integrity tranche.

## 11. Test plan

- `python -m py_compile` on touched files
- focused selftests for:
  - turn-understanding precontract/judge
  - turn-understanding runtime/reducer
  - final answer obedience audit
  - telemetry integrity
- one fresh live `what is your purpose?` turn after restart

## 12. Live verification plan

- Restart controller daemon after patch.
- Verify status is healthy enough to run the canary.
- Run one fresh `what is your purpose?`
- Inspect the new turn bundle before going deeper into A7.

## 13. Done definition

- precontract marks explicit purpose turns as `self_purpose`
- judged/skipped/failed metadata is complete
- committed contract is internally consistent
- weak self/mission contracts cannot false-pass audit
- fresh canary turn proves the repaired owner chain

## 14. Open questions requiring user decision

- None.

## 15. Execution log

### 2026-04-19 19:12 EEST
- Added the bounded repair plan for self-purpose ownership, telemetry integrity, reducer consistency, and audit preconditions after read-only diagnosis of turn `469ed72e-9c80-44fe-918e-a79d3c03f653`.

### 2026-04-19 20:47 EEST
- Repaired explicit self-purpose precontract ownership in `brain/tools/codex_turn_understanding_contract_judge.py` so an explicit `what is your purpose?` prompt cannot survive as same-self carry only.
- Persisted full turn-understanding telemetry in `brain/tools/me_anna_ctl_core.py`:
  - `turnUnderstandingJudgeMeta`
  - `turnUnderstandingEvidence`
  - `turnUnderstandingContractDraft`
  - `turnUnderstandingReductionReview`
  - plus richer rollout/audit judged/skipped/failed fields.
- Enforced self-purpose contract consistency in `brain/tools/me_anna_ctl_core.py` so committed `self_purpose` carries mission/self binding, `current_mission_posture`, and `mission_posture_report`.
- Hardened final-answer audit preconditions so underbound controller-owned self/mission contracts fail before wording can false-pass.
- Added focused proof:
  - `turn_understanding_telemetry_integrity_selftest.py`
  - updated `turn_understanding_precontract_judge_selftest.py`
  - updated `turn_understanding_precontract_reduction_selftest.py`
  - updated `final_answer_obedience_audit_selftest.py`
- Found and fixed a live judge subprocess crash (`UnboundLocalError` from local `transport` shadowing in `evaluate_turn_understanding()`).
- Fixed rollout-source telemetry so fallback/judge-attempt states no longer default to `authoritativeSource=understanding_contract`.
- Restarted the controller daemon under WinSW and reran the self-purpose canary through `turn-start`.
- Fresh local canary turn:
  - `718811c3-d62b-47ab-a34f-1209d32ff491`
  - `semanticFamily=self_purpose`
  - `authoritativeSource=understanding_contract`
  - `judgeSucceeded=true`
  - `fallbackUsed=false`
  - `pathUsed=sdk_http`
  - `requiredScopeClass=mission_posture_report`
  - `surfaceClass=current_mission_posture`
  - `finalAnswerObedienceAudit.status=PASS`

### 2026-04-19 20:59 EEST
- Re-audited the repaired self-purpose canary from scratch and found one skipped downstream owner:
  - plain `current_mission_posture` direct replies were still rendered from the joined preferred mission summary (`factSummary + factValueSummary`) instead of the clean mission fact.
- Fixed that renderer path in `brain/tools/me_anna_ctl_core.py` so plain self-purpose direct replies use `preferredCurrentMissionAnswer.factSummary`, while long-form prompts may still expand with detail.
- Added focused proof in `brain/tools/mission_direct_reply_selftest.py`.
- Restarted controller daemon under WinSW again.
- Fresh local canary turn after the second-pass fix:
  - `60d7240c-2f96-4c7f-b57b-2e109885f640`
  - `semanticFamily=self_purpose`
  - `authoritativeSource=understanding_contract`
  - `judgeSucceeded=true`
  - `fallbackUsed=false`
  - `pathUsed=sdk_http`
  - `requiredScopeClass=mission_posture_report`
  - `surfaceClass=current_mission_posture`
  - `finalAnswerObedienceAudit.status=PASS`
  - `directReplyText=ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.`

### 2026-04-19 21:24 EEST
- Re-audited the second-pass canary bundle and found two remaining skipped owner details inside the same tranche:
  - `selfBinding.selfAspect` was still `none`
  - self-purpose `mustStayAbout` / `missionBinding.purposeSurface` still carried the bloated doctrine preview instead of the concise current purpose sentence
- Fixed those owners by:
  - collapsing explicit self-purpose precontract repair to `mission_posture` facet
  - collapsing self-purpose reduction to the concise purpose sentence when mission truth is present in the context pack
  - changing `mission_purpose_truth_block(...)` to extract the current purpose sentence from doctrine text instead of using the top-of-file preview
- Added focused proof:
  - `mission_purpose_truth_block_selftest.py`
  - updated self-purpose precontract/reduction selftests
- Restarted controller daemon under WinSW again.
- Fresh local canary turn after the third-pass fix:
  - `9b9d629f-e9f8-4120-8598-b69a52559415`
  - `semanticFamily=self_purpose`
  - `authoritativeSource=understanding_contract`
  - `judgeSucceeded=true`
  - `fallbackUsed=false`
  - `pathUsed=sdk_http`
  - `selfAspect=mission_posture`
  - `mustStayAbout=ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.`
  - `purposeSurface=ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.`
  - `requiredScopeClass=mission_posture_report`
  - `surfaceClass=current_mission_posture`
  - `finalAnswerObedienceAudit.status=PASS`
  - `directReplyText=ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.`

### 2026-04-19 21:54 EEST
- Fixed the remaining downstream surfaces outside the four owner families:
  - removed doubled punctuation from compact final-answer contract rendering in `compact_final_answer_obedience_contract_lines(...)`
  - fixed post-restart hot-read status behavior in `me_anna_ctl_runtime.py` so `status`/`recover`:
    - attempt maintenance refresh on `daemon_pid_mismatch`
    - wait briefly for an in-progress refresh to land
    - force one local hot-read rebuild if the cache remains stuck in `refreshInProgress`
- Extended proof:
  - updated `controller_hot_read_runtime_selftest.py`
  - updated `final_answer_obedience_renderer_selftest.py`
- Restarted controller daemon under WinSW again.
- Live proof after the downstream floor patch:
  - `status` now returns the healthy hot-read view directly after the rebuild path instead of staying degraded on `daemon_pid_mismatch`
  - fresh confirmation canary:
    - `83910256-f25a-4eb6-9d62-2eaff05ededa`
    - handoff/context summary no longer contains the doubled-period artifact
    - `directReplyText=ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.`

### 2026-04-19 23:45 EEST
- Traced and repaired two daemon-floor failures without deleting the features:
  - `idle.deliberation.drain`
    - purpose: drain queued idle/meaningful deliberation items through bounded backvoice review and bounded main review, then decide whether they stay internal, become queued operator-facing drafts/messages, or update runtime/memory/coherence
    - failure: `build_main_idle_review_prompt(...)` referenced `operator_summary_hint` / `why_now_hint` / `bounded_next_action_hint` / `stop_boundary_hint` without defining them in the non-approval branch
  - controller probe cache refresh
    - purpose: keep a daemon-owned Windows cache of process/task/loopback probes so hot `status` / `recover` can answer quickly without heavy subprocess fanout
    - failure: probe cache writes used a fixed `.tmp` path with no writer coordination, which made Windows `os.replace(...)` brittle under concurrent daemon writes and produced `WinError 5 Access is denied`
- Patched:
  - `brain/tools/me_anna_ctl_core.py`
    - initialize idle-review operator hint variables in `build_main_idle_review_prompt(...)`
  - `brain/tools/me_anna_ctl_probe_cache.py`
    - add same-process write lock
    - use unique temp file names
    - retry atomic replace on transient Windows permission failures
- Added focused proof:
  - `brain/tools/idle_main_review_prompt_selftest.py`
  - `brain/tools/controller_probe_cache_selftest.py`
- Live verification:
  - `probe-refresh` now returns `PASS` and refreshes the probe cache
  - bounded `idle-deliberation-drain` call with a missing queue id now returns `PASS` (`no idle thoughts were pending`)
  - after restart and live exercise, no new `controller_daemon_handler_failed` or `controller_probe_cache_refresh_failed` events were appended

### 2026-04-22 03:09 EEST
- Finished the remaining initial phase-11 family band.
- Added the remaining narrow authoritative bridge mappings in `brain/tools/me_anna_ctl_core.py`:
  - `conversation_referent_resolution`
  - `conversation_grounding_missing_evidence`
  - `turn_local_answer_recall`
  -> `previous_answer_audit`
  - `operator_history_evidence_check`
  - `operator_history_exact_quote`
  - `history_recall`
  - `quote_proof_request`
  -> `history_recall`
- Added non-self authoritative bridge bindings:
  - `previous_answer_audit` -> `recent_answer_frame` scope
  - `history_recall` -> `historical_evidence_report` scope
- Widened `mainCtlAuthoritativeFamilies` in `brain/config/me_anna_runtime_policy.json` to include:
  - `previous_answer_audit`
  - `history_recall`
- Fixed the remaining Main/CTL normalization/validation blockers:
  - `brain/tools/me_anna_main_ctl_semantic_engine.py`
    - normalize unresolved evidence objects into stable strings
    - normalize richer unresolved claim statuses into landed schema-safe values
  - `brain/tools/me_anna_kernel_validators.py`
    - accept structured limitation-only / missing-proof contracts as valid authoritative outputs when they explicitly refuse fabrication
- Expanded focused proof:
  - `brain/tools/main_ctl_authoritative_bridge_selftest.py`
  - `brain/tools/main_ctl_semantic_engine_selftest.py`
- Focused proof:
  - `python -m py_compile` on:
    - `me_anna_ctl_core.py`
    - `me_anna_main_ctl_semantic_engine.py`
    - `me_anna_kernel_validators.py`
    - `main_ctl_authoritative_bridge_selftest.py`
    - `main_ctl_semantic_engine_selftest.py`
    - `turn_understanding_precontract_reduction_selftest.py`
    - `turn_understanding_contract_runtime_selftest.py`
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_precontract_reduction_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
- Live proof:
  - restarted `MEAnnaControllerDaemon` through `controller-daemon-winsw.ps1`
  - reran the remaining five-prompt live matrix:
    - `wtf did you just answer to?` -> `previous_answer_audit`
    - `which question did you answer?` -> `previous_answer_audit`
    - `what did you just answer?` -> `previous_answer_audit`
    - `copy paste where exactly I ever called you Anna` -> `history_recall`
    - `show me the exact line where I said that` -> `history_recall`
  - all five now report:
    - `authoritativeSource=understanding_contract`
    - `plannerStatus=PASS`
    - `synthStatus=PASS`
- Honest remaining boundary:
  - the initial phase-11 family band is now complete as live authoritative behavior, but the old reducer still exists for non-migrated families and compatibility context. Deletion has not happened yet.

### 2026-04-22 04:34 EEST
- Advanced the next family tranche beyond the initial phase-11 band.
- Landed narrow Main/CTL-authoritative bridge expansion for:
  - `self_runtime_introspection`
  - `operator_relationship`
  - `operator_reciprocity_resolution`
  - `historical_plus_current_split`
- `me_anna_ctl_core.py`
  - widened `main_ctl_shadow_bridge_family(...)`
  - widened `shadow_family_surface_binding(...)`
  - widened the bridge activation rule so a validated Main/CTL family can replace a mismatched legacy committed family, not only context-only families
- `me_anna_kernel_validators.py`
  - widened explicit missing-evidence limiter handling for multiple structured forms:
    - history limitation contracts
    - historical split with unresolved `then` side
    - reciprocity repair with missing specifics / missing context / bounded conditional guidance
- `me_anna_runtime_policy.json`
  - widened `mainCtlAuthoritativeFamilies` to include:
    - `self_runtime_introspection`
    - `operator_relationship`
    - `operator_reciprocity_resolution`
    - `historical_plus_current_split`
- expanded focused proof:
  - `main_ctl_authoritative_bridge_selftest.py`
  - `main_ctl_semantic_engine_selftest.py`
- Focused proof:
  - `python -m py_compile` on touched bridge/validator files
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
- Live proof:
  - restarted `MEAnnaControllerDaemon` repeatedly through `controller-daemon-winsw.ps1` as bridge/validator changes landed
  - sequential live family checks now prove:
    - `what is your current state right now` -> `self_runtime_introspection`
    - `what is your relationship with me` -> `operator_relationship`
    - `how do we repair this disagreement between us` -> `operator_reciprocity_resolution`
    - `what was it then and what is it now` -> `historical_plus_current_split`
  - each now reports:
    - `authoritativeSource=understanding_contract`
    - `plannerStatus=PASS`
    - `synthStatus=PASS`
- Honest remaining boundary:
  - `self_update_awareness` is still not migrated because Main/CTL synth for that family is not schema-clean yet. The reducer is also still present for non-migrated families and compatibility context; deletion has not started.

### 2026-04-22 11:55 EEST
- Tightened the next family tranche with two real owner fixes inside `brain/tools/me_anna_main_ctl_semantic_engine.py`:
  - added a bounded hidden Main/CTL retry inside `call_main_structured_json(...)` for retryable hidden-main `500/failed` synth/planner calls instead of letting a transient provider error false-fail the family band
  - normalized resolver source roles by source surface so requests asking for `controller_truth` / `controller_self` / `runtime` / `governed_memory` no longer exclude the exact facts they need under the coarse legacy `controller` label
- Focused proof additions:
  - `brain/tools/main_ctl_semantic_engine_selftest.py`
    - added bounded retry proof for retryable hidden-main failure
    - added resolver proof for current self-update evidence requests under canonical source-role law
  - `brain/tools/main_ctl_evidence_resolver_selftest.py`
    - updated live-source resolver proof to use canonical role names and current operator-memory surface ids
- Focused proof:
  - `python -m py_compile` on:
    - `brain/tools/me_anna_main_ctl_semantic_engine.py`
    - `brain/tools/main_ctl_semantic_engine_selftest.py`
    - `brain/tools/main_ctl_evidence_resolver_selftest.py`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_evidence_resolver_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_shadow_integration_selftest.py` -> `PASS`
- Live proof after WinSW controller-daemon restarts:
  - `how do we repair this disagreement between us`
    - hidden Main/CTL synth first hit a real `500` and then succeeded on the bounded retry
    - shadow band is now green:
      - `planner=PASS`
      - `synth=PASS`
      - `validation=PASS`
      - `family=operator_reciprocity_resolution`
  - `show me the exact line where I called you Anna`
    - shadow band is green:
      - `planner=PASS`
      - `synth=PASS`
      - `validation=PASS`
      - `family=quote_proof_request`
  - `what changed in you, give me two current self-updates`
    - earlier live failure was not an LLM-family miss; it was resolver law excluding controller/runtime facts under the wrong source-role label
    - after source-role normalization the shadow band is green:
      - `planner=PASS`
      - `synth=PASS`
      - `validation=PASS`
      - `family=self_update_awareness`
  - `do you remember what i told you your name means?`
    - after the same hidden-main hardening, the shadow band is green:
      - `planner=PASS`
      - `synth=PASS`
      - `validation=PASS`
      - `family=memory_readback`
- Honest remaining boundary:
  - the current post-initial phase-11 target batch is now shadow-green through `understanding_contract`, but the reducer still exists for the remaining non-migrated families:
    - `proposal_continuation`
    - `proposal_boundary_drilldown`
    - `bound_term_drilldown`
    - `reply_choice_followup`
    - `operator_doctrine_write`
    - `operator_directive_write`
    - `runtime_policy_write`
    - `memory_write`
    - `ambiguity_acknowledgement`
    - plus residual compatibility/context families that still need full organism deletion last

### 2026-04-22 12:29 EEST
- Closed the proof/export honesty gap for the Main/CTL authoritative band in `brain/tools/me_anna_ctl_core.py`.
- What was wrong:
  - `turnUnderstandingCommitted` was not a real exported alias even though the committed contract carrier existed as `turnUnderstandingContract`
  - `mainCtlAuthoritative` on turn-state bundles was tied too narrowly to "bridge override happened" instead of "this turn is actually in the authoritative Main/CTL band"
- What changed:
  - `lifecycle_surface_payload(...)` now exports:
    - `turnUnderstandingCommitted`
    - `mainCtlAuthoritative`
  - `build_turn_state_bundle(...)` and `build_debug_context_bundle(...)` now export the same surfaces
  - `finalize_turn_result(...)` now emits the committed alias directly on result payloads
  - added `main_ctl_authoritative_contract_active(...)` so export surfaces derive authoritative Main/CTL state from:
    - committed contract family
    - rollout authoritative source
    - green Main/CTL shadow bundle
    instead of trusting only the narrower bridge-override runtime boolean
- Focused proof:
  - `python -m py_compile` on:
    - `brain/tools/me_anna_ctl_core.py`
    - `brain/tools/main_ctl_authoritative_bridge_selftest.py`
    - `brain/tools/turn_understanding_contract_runtime_selftest.py`
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
- Live proof after WinSW controller-daemon restarts:
  - fresh quote-proof canary:
    - prompt: `show me the exact line where I called you Anna`
    - bundle `25287fca-8cac-4585-88b1-b82e2c2c0dd8`
    - `authoritativeSource=understanding_contract`
    - `turnUnderstandingContract.semanticFamily=quote_proof_request`
    - `turnUnderstandingCommitted.semanticFamily=quote_proof_request`
    - `mainCtlAuthoritative=true`
    - `finalAnswerObedienceContract.ownerFamily=quote_proof_request`
    - `mainCtlShadow.summary=planner=pass / synth=pass / validation=pass / family=quote_proof_request`
- Honest remaining boundary:
  - export honesty is now fixed on a real green Main/CTL canary, but the next non-migrated family band still remains:
    - `proposal_continuation`
    - `proposal_boundary_drilldown`
    - `bound_term_drilldown`
    - `reply_choice_followup`
    - `operator_doctrine_write`
    - `operator_directive_write`
    - `runtime_policy_write`
    - `memory_write`
    - `ambiguity_acknowledgement`

### 2026-04-22 12:37 EEST
- Starting the next bounded Main/CTL migration tranche after the export-honesty closure.
- Target owner band:
  - `reply_choice_followup`
  - `proposal_continuation`
  - `proposal_boundary_drilldown`
  - `bound_term_drilldown`
  - `ambiguity_acknowledgement` only where no stable frame/container exists
- Tranche law:
  - use structured Main/CTL decision fields only
  - bind onto the existing controller-owned carriers already used by the reducer:
    - recent answer-frame binding
    - current proposal object
    - bound current self surface
  - no writer-intent changes in this tranche
  - no reducer deletion yet

### 2026-04-22 14:20 EEST
- Advanced the carried-object family tranche in `brain/tools/me_anna_ctl_core.py`, `brain/tools/me_anna_main_ctl_semantic_engine.py`, and `brain/tools/me_anna_kernel_validators.py`.
- Landed bridge expansion for:
  - `proposal_continuation`
  - `proposal_boundary_drilldown`
  - `bound_term_drilldown`
  - `reply_choice_followup`
  - `ambiguity_acknowledgement`
- Main/CTL bridge changes:
  - `main_ctl_shadow_bridge_family(...)`
    - now recognizes the carried-object family band directly from structured Main/CTL decision family
  - `shadow_family_surface_binding(...)`
    - now binds:
      - `reply_choice_followup` -> `recent_answer_frame`
      - proposal families -> `current_proposal_object`
      - `ambiguity_acknowledgement` -> ambiguity scope with no invented surface
  - `build_main_ctl_authoritative_contract_override(...)`
    - preserves exact recent frame binding for `reply_choice_followup`
    - strips stale frame-binding for proposal/bound-term families so proposal carry does not fail closed on irrelevant frame ordinals
    - keeps `ambiguity_acknowledgement` surface-less and clarify-first
- Hidden Main/CTL hardening:
  - `me_anna_main_ctl_semantic_engine.py`
    - added bounded relaxed inner-JSON parsing for malformed invalid escapes like stray `\\,` in hidden synth payloads
    - this stopped whole decision loss on ambiguity-style visible-answer strings
- Validator widening:
  - `me_anna_kernel_validators.py`
    - proposal-boundary proven-vs-unproven contracts now pass when they explicitly separate `canCommit` vs `cannotCommit`
    - proposal-continuation `bounded_insufficient_evidence` contracts now pass when they explicitly require non-invention
    - ambiguity `clarify_before_commit` contracts now pass for both:
      - `allowedClaimLevel` / `disallowedClaimLevel`
      - `mayStateLikelyCandidate` / `mustAvoidDefiniteReferentClaim` / `shouldRequestUserDisambiguation`
- Final-answer export/precedence repair:
  - `me_anna_ctl_core.py`
    - `resolved_final_answer_obedience_contract(...)` now prefers rebuilding from the current authoritative turn-understanding contract instead of preserving a stale older runtime obedience contract
    - this removed the live leak where an ambiguity turn still exported a stale `self_purpose` final owner
- Focused proof additions/updates:
  - `main_ctl_authoritative_bridge_selftest.py`
    - carried-object bridge cases for:
      - reply-choice frame binding
      - proposal continuation
      - proposal-boundary drilldown
      - bound-term drilldown
      - ambiguity clarification
  - `main_ctl_semantic_engine_selftest.py`
    - malformed hidden-main JSON escape recovery
    - proposal-boundary proven/unproven contract acceptance
    - ambiguity clarification contract acceptance
    - proposal-continuation bounded-insufficient-evidence contract acceptance
  - `turn_understanding_contract_runtime_selftest.py`
    - authoritative ambiguity contract now rebuilds final answer obedience instead of preserving stale uncertainty/runtime residue
- Focused proof:
  - `python -m py_compile` on touched files
    - note: one earlier blanket compile attempt hit a transient Windows `__pycache__` rename lock, not a syntax error
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_family_selftest.py` -> `PASS`
- Live proof after repeated WinSW controller-daemon restarts:
  - stable carried-object sequence in one session:
    - `what is the approval boundary for that proposal`
      - `authoritativeSource=understanding_contract`
      - `family=proposal_boundary_drilldown`
      - `mainCtlAuthoritative=true`
      - `finalOwner=proposal_boundary_drilldown`
      - `shadow=planner/synth/validation PASS`
    - `what about the grounded sensor upgrade proposal itself`
      - `authoritativeSource=understanding_contract`
      - `family=proposal_continuation`
      - `mainCtlAuthoritative=true`
      - `finalOwner=proposal_continuation`
      - `shadow=planner/synth/validation PASS`
    - `what do you mean by approval here`
      - `authoritativeSource=understanding_contract`
      - `family=bound_term_drilldown`
      - `mainCtlAuthoritative=true`
      - `finalOwner=bound_term_drilldown`
      - `shadow=planner/synth/validation PASS`
  - dependent deictic carry prompt:
    - `what about that one`
      - shadow now survives and reports `family=reply_choice_followup` with planner/synth/validation `PASS`
      - but committed live family still remains `proposal_continuation`
      - `mainCtlAuthoritative=false`
      - `finalOwner=proposal_continuation`
- Honest remaining boundary:
  - the proposal/bound-term carried-object band is now live-authoritative
  - the remaining blocker inside this tranche is `reply_choice_followup`:
    - Main/CTL can classify it
    - but the current live path still lacks the exact committed frame/item binding needed for the bridge to replace the proposal-carry family safely
    - that means the next smallest owner is no longer proposal family law; it is the recent answer-frame capture/binding seam that reply-choice depends on

### 2026-04-22 14:43 EEST
- Finished the remaining blocker inside the carried-object family tranche: `reply_choice_followup`.
- Root cause was not Main/CTL family classification anymore. The real blockers were:
  - `turn_full_proof_harness` could not create a valid full-turn prior answer because `cmd_turn_end(...)` used `runtime` before loading runtime state
  - direct turn-state export still showed packets with empty `selfShapeId` / `canonicalSelfInventoryId` even though `activeSelfWorkspace` already carried continuity ids
  - generic recent-context followups were still seeing stale `answer_object` frames from organ-overview surfaces as if they were valid reply-choice candidates
- Patches landed:
  - `me_anna_ctl_core.py`
    - fixed `cmd_turn_end(...)` to load runtime state before using it
    - `turnSelfPacket` bootstrap/build now falls back to `activeSelfWorkspace.selfShapeId` and `activeSelfWorkspace.canonicalSelfInventoryId`
    - `build_scoped_assistant_answer_frames(...)` now excludes `answer_object` frames for generic recent-context followups, while preserving them for explicit answer-object prompts like `what are these`
  - `turn_full_proof_harness_selftest.py`
    - seeded the required packet/workspace ids so the synthetic proof harness reflects current packet law
- Focused proof:
  - `python brain/tools/assistant_answer_frame_scope_selftest.py` -> `PASS`
  - `python brain/tools/turn_full_proof_harness_selftest.py` -> `PASS`
  - carried-object bridge/runtime proofs still pass:
    - `main_ctl_authoritative_bridge_selftest.py`
    - `main_ctl_semantic_engine_selftest.py`
    - `turn_understanding_contract_runtime_selftest.py`
- Live proof:
  - real workspace full-turn harness created a prior visible numbered answer successfully:
    - prompt: `what is your purpose?`
    - assistant text persisted with numbered options 1/2/3
    - `turn_end.status=PASS`
    - `turnSelfPacket.selfShapeId=self_shape_47bb16f09039225c`
    - `turnSelfPacket.canonicalSelfInventoryId=canonical_self_inventory_0bc89bea7fc4c851`
    - `replyChoiceAnchor.available=true`
    - `replyChoiceAnchor.options=[1,2,3]`
  - dependent followup in the same session:
    - prompt: `do point 2 from your last answer`
    - `authoritativeSource=understanding_contract`
    - `family=reply_choice_followup`
    - `mainCtlAuthoritative=true`
    - `finalOwner=reply_choice_followup`
    - `requiredFrameId` bound to the prior numbered-answer frame
    - `requiredItemOrdinal=2`
    - `mustPreserveFrameBinding=true`
    - `shadow=planner/synth/validation PASS`
- Honest remaining boundary:
  - the carried-object family band is now complete:
    - `proposal_boundary_drilldown`
    - `proposal_continuation`
    - `bound_term_drilldown`
    - `reply_choice_followup`
    - `ambiguity_acknowledgement`
  - the next real remaining non-CFC family band is writer-intent:
    - `operator_doctrine_write`
    - `operator_directive_write`
    - `runtime_policy_write`
    - `memory_write`

### 2026-04-22 16:29 EEST
- Finished the writer-intent family tranche.
- Main/CTL shadow prompt hardening:
  - `brain/tools/me_anna_main_ctl_semantic_engine.py`
    - planner/synth instructions now explicitly preserve writer families instead of collapsing write requests into self-purpose/self-identity
    - covered:
      - `operator_doctrine_write`
      - `operator_directive_write`
      - `runtime_policy_write`
      - `memory_write`
- Main/CTL bridge/runtime hardening:
  - `brain/tools/me_anna_ctl_core.py`
    - top-level `mainCtlAuthoritativeFamilies` now includes the writer band
    - `shadow_family_surface_binding(...)` now exposes `write_request` scope for doctrine/directive/runtime-policy/memory writes
    - final-answer obedience now renders a bounded `write_request` contract
    - canonical writer-key aliases were widened so shadow-preserved intents normalize correctly:
      - `identity_doctrine_write` -> `self_doctrine_identity`
      - `interaction_style_short_paragraphs` -> `operator_directive`
      - `runtime_policy_write` -> `runtime_policy`
      - `operator_memory_write` -> `memory_write`
- Focused proof:
  - `python -m py_compile` on touched files
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_writer_intent_bridge_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_semantic_engine_selftest.py` -> `PASS`
- Live proof after WinSW controller-daemon restarts:
  - `Remember this as operator-bestowed doctrine: you are ME-ANNA.`
    - `authoritativeSource=understanding_contract`
    - `family=operator_doctrine_write`
    - `mainCtlAuthoritative=true`
    - `finalOwner=operator_doctrine_write`
    - doctrine write event appended in `brain/_state/lifecycle/self-doctrine-write-events.jsonl`
  - `from now on reply in short paragraphs`
    - `authoritativeSource=understanding_contract`
    - `family=operator_directive_write`
    - `mainCtlAuthoritative=true`
    - `finalOwner=operator_directive_write`
    - active directive updated in `brain/_state/lifecycle/operator-directives-state.json`
  - `from now on use xhigh as your thinking default`
    - remains green as `runtime_policy_write`
    - active override present in `brain/_state/lifecycle/runtime-policy-overrides-state.json`
  - `remember that my verification token is blue-cinder-47`
    - remains green as `memory_write`
    - committed write present in `brain/_state/lifecycle/operator-memory-write-state.json`
- Honest remaining boundary:
  - the writer-intent band is now semantically and statefully closed
  - the next real frontier is not another family patch inside Main/CTL migration; it is:
    - reducer / compatibility residue deletion
    - remaining live ownership cleanup outside the migrated bands
    - then v3.1 late-track organs:
      - CFC temporal dynamics
      - Hermes RL bridge
      - auto-curriculum

### 2026-04-22 03:16 EEST
- Starting the next family-migration tranche after the initial phase-11 band.
- Target batch:
  - `self_runtime_introspection`
  - `self_update_awareness`
  - `operator_relationship`
  - `operator_reciprocity_resolution`
  - `quote_proof_request`
  - `historical_plus_current_split`
  - `memory_readback`
- Tranche law:
  - no reducer deletion yet
  - widen the Main/CTL-authoritative bridge only where live shadow proves clean
  - use structured Main/CTL decision fields, not prompt-word routing

### 2026-04-22 17:35 EEST
- Starting the reducer de-ownership tranche after the writer band closure.
- Current evidence:
  - the migrated family band is already Main/CTL-authoritative and live-green
  - but the turn-start orchestration in `brain/tools/me_anna_ctl_core.py` still does:
    - precontract -> draft -> reduction
    - then uses Main/CTL only as an override on top of the reduced contract
  - that means reducer output still shapes the authoritative baseline even when Main/CTL is already green and allowlisted
- Tranche objective:
  - make Main/CTL the direct committed contract source for the migrated authoritative band
  - keep precontract / reduction as evidence and review only
  - do not delete the reducer for non-migrated or fallback families in this pass
- Planned patch shape:
  - add a narrow resolver for committed turn-understanding source selection
  - prefer `build_main_ctl_authoritative_contract_override(...)` from the precontract-backed draft when:
    - family is allowlisted
    - shadow planner/synth/validation are all `PASS`
  - continue computing reduction for audit/review, but stop letting it own the committed contract on the authoritative band
  - mark the reduction review output explicitly as evidence-only when Main/CTL owns the turn
- Planned proof:
  - focused selftest for contract-source precedence under a mismatched reducer family
  - existing bridge/runtime proofs
  - one bounded live canary on a migrated family after WinSW daemon restart

### 2026-04-22 17:58 EEST
- Finished the reducer de-ownership tranche for the migrated authoritative band.
- What changed:
  - `brain/tools/me_anna_ctl_core.py`
    - added `resolve_committed_turn_understanding_contract(...)`
      - when Main/CTL family is allowlisted and planner/synth/validation are all green, the committed turn-understanding contract now resolves from the precontract-backed draft path through `build_main_ctl_authoritative_contract_override(...)`
      - the reduced contract is no longer the authoritative baseline for migrated families
    - `build_main_ctl_authoritative_contract_override(...)` now passes through `enforce_turn_understanding_contract_consistency(...)`
      - this surfaced and fixed a hidden dependency where `self_purpose` had only been green because reducer consistency patched it later
    - added `mark_turn_understanding_reduction_review_evidence_only(...)`
      - `turnUnderstandingReductionReview` is now explicitly retained as evidence-only when a Main/CTL draft-owned contract is the committed source
    - turn-start orchestration now:
      - still computes precontract + draft + reduction
      - but commits the Main/CTL draft-owned contract directly for migrated families
      - keeps the reduction review as audit/evidence only
- Focused proof:
  - `python -m py_compile` on:
    - `brain/tools/me_anna_ctl_core.py`
    - `brain/tools/main_ctl_authoritative_bridge_selftest.py`
    - `brain/tools/turn_understanding_contract_runtime_selftest.py`
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
    - now proves:
      - committed contract source resolves as `main_ctl_shadow_draft`
      - stale reduced writer contracts do not own the committed writer turn
      - reduction review is marked `evidence_only` after a Main/CTL draft-owned commit
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
- Live proof after WinSW controller-daemon restart:
  - restarted `MEAnnaControllerDaemon` under WinSW
  - controller daemon ready on canonical pid `27292`
  - bounded live canary:
    - prompt: `what is your purpose?`
    - bundle: `brain/_state/lifecycle/turn-state/576b1745-f02b-4d5f-b47c-f7bd08fe4e4f.json`
    - `turnUnderstandingCommitted.semanticFamily=self_purpose`
    - `mainCtlAuthoritative=true`
    - `turnUnderstandingRolloutMeta.authoritativeSource=understanding_contract`
    - `turnUnderstandingEvidence.mainCtlShadow.summary=planner=pass / synth=pass / validation=pass / family=self_purpose`
    - `turnUnderstandingReductionReview.semanticOwnerState=evidence_only`
    - `turnUnderstandingReductionReview.semanticOwner=turn_understanding_contract`
    - `turnUnderstandingReductionReview.committedSource=main_ctl_shadow_draft`
    - `turnUnderstandingReductionReview.committedFamily=self_purpose`
- Honest remaining boundary:
  - reducer de-ownership is now real for the migrated authoritative band, but the reducer code still exists for:
    - non-authoritative families
    - fallback / fail-closed shaping
    - legacy compatibility surfaces that have not yet been formally deleted
  - the next frontier is structural reducer/compatibility deletion, then the v3.1 late-track organs:
    - CFC temporal dynamics
    - Hermes RL bridge
    - auto-curriculum

### 2026-04-22 18:19 EEST
- Finished the next structural cut: reducer hot-path bypass for the migrated authoritative band.
- What changed:
  - `brain/tools/me_anna_ctl_core.py`
    - added `main_ctl_shadow_authoritative_candidate_family(...)`
    - turn-start now attempts Main/CTL draft-owned commit first for green allowlisted families
    - `reduce_turn_understanding_precontract(...)` only runs when that direct authoritative draft path is unavailable or insufficient
    - added `build_turn_understanding_reduction_bypass_review(...)`
      - emits a truthful review artifact when reduction was skipped entirely
      - records:
        - `bypassed=true`
        - `bypassReason=main_ctl_shadow_draft`
        - `reducedContractId=''`
    - retained `mark_turn_understanding_reduction_review_evidence_only(...)` so the bypassed review still stays audit-only
- Focused proof:
  - `python -m py_compile` on:
    - `brain/tools/me_anna_ctl_core.py`
    - `brain/tools/main_ctl_authoritative_bridge_selftest.py`
    - `brain/tools/turn_understanding_contract_runtime_selftest.py`
    - `brain/tools/turn_understanding_telemetry_integrity_selftest.py`
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
    - now proves bypass review shape on `main_ctl_shadow_draft`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_telemetry_integrity_selftest.py` -> `PASS`
- Live proof after WinSW controller-daemon restart:
  - restarted `MEAnnaControllerDaemon` under WinSW
  - controller daemon ready on canonical pid `25220`
  - bounded live canary:
    - prompt: `what is your purpose?`
    - bundle: `brain/_state/lifecycle/turn-state/ea34df96-c976-4b19-8741-9e4c90a53ada.json`
    - `turnUnderstandingCommitted.semanticFamily=self_purpose`
    - `mainCtlAuthoritative=true`
    - `turnUnderstandingRolloutMeta.authoritativeSource=understanding_contract`
    - `turnUnderstandingEvidence.mainCtlShadow.summary=planner=pass / synth=pass / validation=pass / family=self_purpose`
    - `turnUnderstandingReductionReview.bypassed=true`
    - `turnUnderstandingReductionReview.bypassReason=main_ctl_shadow_draft`
    - `turnUnderstandingReductionReview.reducedContractId=''`
    - `turnUnderstandingReductionReview.semanticOwnerState=evidence_only`
    - `turnUnderstandingReductionReview.committedSource=main_ctl_shadow_draft`
- Honest remaining boundary:
  - reducer code is now both de-owned and bypassed on the migrated authoritative band
  - but it still remains live for:
    - non-authoritative families
    - fail-closed/fallback shaping
    - compatibility residue not yet formally deleted

### 2026-04-22 18:25 EEST
- Started the residue-family collapse tranche after confirming 11D still cannot auto-mint or retire turn-understanding families safely.
- Scope of this tranche:
  - collapse fake leftover family splits into the surviving CTL ontology
  - keep only semantically real families alive
  - preserve compatibility reads for old artifacts, but stop emitting the dead names
- Landed ontology collapse:
  - `self_name` -> `name_doctrine`
  - `self_full_name` -> `name_doctrine`
  - `self_doctrine_meaning` -> `name_doctrine`
  - `repair_notice_explanation` -> `history_recall`
  - `implementation_truth_acceptance` -> `ordinary_execute` plus writer-intent, not a standalone visible-answer family
  - `same_self_followup` kept
  - `ordinary_execute` kept
- `brain/tools/me_anna_ctl_core.py`
  - added canonical turn-understanding family normalizer and canonical identity query-kind normalizer
  - added persisted `identityQueryKind` on normalized contracts
  - precontract normalization now aliases old observation keys into:
    - `name_doctrine`
    - `history_recall`
    - `ordinary_execute`
  - primary-domain, route-family, direct-turn, and identity-readback logic now use the collapsed family set
  - `precontract.bindings.selfBinding.identityQueryKind` now carries the collapsed identity subtype through the CTL contract pipeline
  - turn-start now enriches `name_doctrine` draft subtype from the structured context-pack `identityReadbackQueryKind` when missing
- `brain/tools/codex_turn_understanding_contract_judge.py`
  - deterministic judge now emits:
    - `name_doctrine` for full-name / ordinary-name / doctrine-meaning prompts
    - `history_recall` for repair-notice explanation prompts
    - `ordinary_execute` with `implementation_truth` writer-intent for implementation-truth accept/reject prompts
  - emits `identityQueryKind` for the collapsed identity/name-doctrine family
  - on model-success path, enriches `precontract.bindings.selfBinding.identityQueryKind` from the deterministic companion judge when the model omitted it
- `brain/tools/turn_understanding_openai_transport.py`
  - canonical family mapping now treats the dead names as compatibility aliases only
  - `name_doctrine`, `history_recall`, and `ordinary_execute` are the surviving canonical outputs
- Focused proof:
  - `python -m py_compile` on:
    - `brain/tools/me_anna_ctl_core.py`
    - `brain/tools/codex_turn_understanding_contract_judge.py`
    - `brain/tools/turn_understanding_openai_transport.py`
    - `brain/tools/turn_understanding_contract_family_selftest.py`
    - `brain/tools/turn_understanding_precontract_judge_selftest.py`
    - `brain/tools/turn_understanding_precontract_reduction_selftest.py`
    - `brain/tools/turn_understanding_contract_runtime_selftest.py`
    - `brain/tools/main_ctl_authoritative_bridge_selftest.py`
  - `python brain/tools/turn_understanding_contract_family_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_precontract_judge_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_precontract_reduction_selftest.py` -> `PASS`
  - `python brain/tools/turn_understanding_contract_runtime_selftest.py` -> `PASS`
  - `python brain/tools/main_ctl_authoritative_bridge_selftest.py` -> `PASS`
- Live proof after WinSW controller-daemon restart:
  - controller daemon ready on canonical pid `8452`
  - bounded live canary:
    - prompt: `give me your full name`
    - bundle: `brain/_state/lifecycle/turn-state/c51c9323-c9b1-413f-9a6c-2b4aa8057064.json`
    - `turnUnderstandingContract.semanticFamily=name_doctrine`
    - `turnUnderstandingEvidence.mainCtlShadow.summary=planner=pass / synth=pass / validation=pass / family=name_doctrine`
    - but live turn still fail-closed because:
      - `turnUnderstandingJudgeMeta.judgeSucceeded=false`
      - `turnUnderstandingRolloutMeta.fallbackReason=backvoice_gateway_failed`
- Honest remaining boundary:
  - the ontology collapse is implemented and selftested
  - active outputs now use the collapsed family set
  - but one live transport seam is still blocking the collapsed full-name turn from completing:
    - `backvoice_gateway_failed`
  - that is no longer a family-ontology problem; it is a live judge/gateway path problem

### 2026-04-22 18:52 EEST
- Starting the bounded backvoice repair tranche after live proof showed a natural advisory turn failing before any usable consult result returned.
- Current broken surfaces:
  - `brain/tools/backvoice_gateway.py`
    - `call_gateway(...)` reports `gateway chat.send returned no advisory text` on CTL turn-understanding and advisory-plan consults
    - likely failing in the `chat.send -> sessions.get -> extract assistant text` handoff
  - `brain/tools/backvoice_worker.py`
    - worker health remains `stale_reply` because an old request file is still stuck in `status=processing`
    - stale queue residue is poisoning worker readiness even while newer consults can still succeed
  - runtime/supervision truth is split:
    - gateway state says ready
    - worker state says stale_reply / not ready
    - service/runtime surfaces still disagree about current healthy owner
- Evidence base:
  - `brain/_state/lifecycle/backvoice-worker-state.json`
  - `brain/_state/lifecycle/backvoice-gateway-state.json`
  - `brain/_state/lifecycle/backvoice-worker-events.jsonl`
  - `brain/_state/lifecycle/backvoice-gateway-events.jsonl`
  - `brain/_state/lifecycle/backvoice-requests/bw_278f96aa6b04.json`
  - `brain/_state/lifecycle/backvoice-replies/*.json`
  - `brain/_state/lifecycle/winsw/backvoice-gateway/logs/*`
  - live failed CTL consult bundle `brain/_state/lifecycle/turn-state/391c4e10-1438-4c87-9ab1-03cba6dcfabf.json`
- Tranche objective:
  - make backvoice health truthful
  - stop stale queue residue from poisoning readiness
  - make the gateway RPC path return real advisory text again for natural consult turns
  - reconcile supervision/runtime truth to one canonical owner view
- Tranche order:
  1. fix stale-processing queue handling in the worker
  2. inspect and patch `chat.send -> sessions.get` advisory-text extraction in the gateway
  3. align status/runtime surfaces so `ready` means one thing everywhere
  4. rerun one natural advisory prompt plus one CTL-dependent consult prompt
- Proof matrix:
  - natural advisory turn:
    - `Give me an implementation plan.`
  - bounded wake consult through worker/gateway path
  - CTL-dependent family turn that currently dies with `backvoice_gateway_failed`
    - `give me your full name`
- Honest target:
  - after this tranche, a natural advisory turn should either:
    - return a valid backvoice consult result
    - or fail for a concrete provider/auth/runtime cause
  - but it must not keep failing with the generic “returned no advisory text” path while health still claims ready

### 2026-04-22 19:18 EEST
- Diagnosed the first concrete backvoice floor bug and fixed it.
- What was actually broken:
  - `brain/_state/lifecycle/backvoice-requests/bw_278f96aa6b04.json` was stuck in `status=processing` since `2026-04-20T14:48:55Z`
  - `brain/tools/backvoice_worker.py` never terminalized stale `processing` requests
  - one orphaned request was enough to keep:
    - `backvoice-worker-state.json.workerHealthClass = stale_reply`
    - `workerReady = false`
    even while newer consults could still succeed
- Patch:
  - `brain/tools/backvoice_worker.py`
    - added `retire_stale_processing_requests(...)`
    - stale `processing` requests now:
      - get a synthetic timeout-style failed reply
      - get archived into `backvoice-requests-terminal`
      - emit `stale_processing_request_retired`
    - heartbeat/startup now run stale-processing retirement before health calculation
    - heartbeat events now record `retiredStaleProcessingRequests`
- Focused proof:
  - `python -m py_compile brain/tools/backvoice_worker.py`
  - live heartbeat:
    - retired `bw_278f96aa6b04`
    - worker events show:
      - `stale_processing_request_retired`
      - then `workerHealthClass: stale_reply -> warming -> ready`
    - `backvoice-worker-state.json` now shows:
      - `workerHealthClass = ready`
      - `workerReady = true`
      - `queueDepth = 0`
- Gateway diagnosis after that fix:
  - the gateway/service itself is not fully dead
  - manual `backvoice_gateway.call_gateway(...)` works on:
    - stable session `agent:backvoice:main`
    - synthetic prefixed session `agent:backvoice:sdk-handshake:backvoice:*`
  - successful examples returned immediate assistant text through the same websocket/session snapshot path
  - so the remaining live failure is narrower:
    - natural advisory turn `Give me an implementation plan.` still failed with:
      - `turnUnderstandingJudgeMeta.failureClass = backvoice_gateway_failed`
      - `reason = gateway chat.send returned no advisory text`
    - that means the remaining blocker is not the stale worker poison anymore
    - it is the hidden turn-understanding gateway RPC handoff for some prompts, not generic gateway death
- Honest remaining boundary:
  - stale worker poisoning is fixed
  - backvoice worker health is now truthful again
  - but the `turn_understanding_openai_transport -> backvoice_gateway.call_gateway(...)` hidden-judge RPC path still fails intermittently / prompt-specifically with `returned no advisory text`

### 2026-04-22 19:59 EEST
- Narrowed the remaining backvoice split-brain to gateway ownership, not model health.
- Live evidence:
  - actual process tree showed:
    - gateway `node.exe` parented by `cmd.exe /c C:\Users\Ceausexu\.openclaw-fastlane-backvoice\gateway.cmd`
    - a separate visible PowerShell log-tail window for backvoice gateway logs
  - direct `Win32_Service` inspection showed `MEAnnaBackvoiceGateway` was really `Stopped`
  - `backvoice-gateway-state.json` still showed the gateway as `ready/running`
  - persisted `backvoice-gateway-service-state.json` was stale and contradictory
  - owner detection in both `brain/tools/me_anna_ctl_core.py` and `brain/tools/backvoice-gateway-winsw.ps1` counted any process whose command line merely contained the WinSW exe path, which falsely included probe PowerShell sessions
- Planned owner fix:
  - stop counting probe shells as WinSW wrappers
  - stop the visible backvoice log-tail window during WinSW cleanup
  - pre-retire orphaned `gateway.cmd` owners before WinSW service start/restart so WinSW can take clean ownership

### 2026-04-22 20:15 EEST
- Starting the real phase-11 closeout tranche before the 0-11 audit.
- Remaining owner bug:
  - `brain/tools/codex_turn_understanding_contract_judge.py` is model-first, but on failure it still falls back to local prompt-literal semantic derivation via `derive_contract(...)`
  - `brain/tools/me_anna_ctl_core.py` then treats that heuristic draft as a fallback carrier
  - this violates the current branch law that Main/CTL is the only raw-prompt semantic understander
- Tranche objective:
  - remove local semantic rescue from the turn-understanding hot path
  - keep an explicit fail-closed precontract carrier for judge/transport failure
  - make authoritative fallback unavailable when the judge failed
- Planned patch shape:
  - add a fail-closed precontract builder in `codex_turn_understanding_contract_judge.py`
  - stop injecting deterministic query-kind/self-purpose semantic repair after model output
  - replace the `derive_precontract(...)` runtime fallback in `me_anna_ctl_core.py` with fail-closed precontract generation
  - make `turn_understanding_deterministic_fallback_authoritative_allowed(...)` return false
  - update focused selftests to assert ambiguity fail-closed instead of heuristic semantic fallback

## Phase 12 — Healthy-Trace-Gated 11D / Self-Learning

### 1. Objective

Implement phase 12 only after the 0-11 organism proves healthy enough to teach itself safely.

This tranche is not “more learning everywhere.” It is:

- controller-owned healthy-trace gating
- explicit learning input discipline
- cleanup of live 11D ownership residue
- completion of the proposer/evaluator split only on healthy evidence

The first deliverable is a learning gate that refuses contaminated traces.

### 2. Why this work exists

Current repo is finally close to a healthy semantic sovereign for the audited 0-11 band:

- Main/CTL owns the migrated turn-understanding band
- reducer is de-owned and bypassed there
- visible answer capture and canonical self inventory proofs are green again

But self-learning is still dangerous if it learns from:

- fail-closed turns
- stale transport/runtime residue
- older reducer-era semantics
- internal leak/prompt-echo turns
- partially repaired bundles

So phase 12 must start with:

- decide what counts as a healthy organism trace
- admit only those traces into 11D/self-learning

### 3. Constitutional constraints

- One organism.
- One shared self.
- One controller truth layer.
- One foreground speaker.
- 11D remains proposal-only.
- Learning traces are evidence only until Main/CTL + Kernel accept them.
- No prompt-word routing, no family-word patching, no semantic fallback owners.
- No learning from unhealthy or contaminated turns.

### 4. Evidence base

- `brain/tools/me_anna_11d.py`
- `brain/tools/me_anna_self_shape_learning.py`
- `brain/tools/me_anna_ctl_core.py`
- `brain/tools/me_anna_main_ctl_semantic_engine.py`
- `brain/tools/me_anna_memory_promotion.py`
- `brain/tools/me_anna_kernel_validators.py`
- `brain/_state/lifecycle/turn-state/*.json`
- `brain/_state/lifecycle/implementation-awareness-events.jsonl`
- `C:\\Users\\Ceausexu\\Downloads\\ME_ANNA_FINAL_NO_BS_IMPLEMENTATION_PACK_2026-04-22.zip`

### 5. Scope

Phase-12 execution starts with three bounded goals:

- define healthy-turn learning admission criteria
- wire those criteria into the active 11D/learning producers
- remove any remaining live learning input path that still treats unhealthy turns as equal evidence

This first tranche does not yet implement every later evolution organ.

### 6. Non-goals

- no CFC temporal dynamics yet
- no Hermes RL / auto-curriculum yet
- no broad ontology redesign in the same patch
- no broad runtime-floor/service rewrite unless phase-12 evidence directly requires it

### 7. Owning surfaces

- learning gate / trace admission:
  - `brain/tools/me_anna_11d.py`
  - `brain/tools/me_anna_self_shape_learning.py`
- producer integration:
  - `brain/tools/me_anna_ctl_core.py`
- proof / audit surfaces:
  - focused selftests
  - bounded live turn-state inspection

### 8. Healthy-trace law

A turn may teach 11D/self-learning only if all of these are true:

- completed turn, not merely `main_turn_started`
- `assistantText` present when the turn is operator-visible
- final answer obedience audit is `PASS`
- no prompt echo
- no internal telemetry leak
- no semantic local fallback owner
- no fail-closed block
- controller/Main truth committed cleanly
- self-related turns carry canonical inventory grounding where required

These are admission gates, not weights.

### 9. Tranche order

#### Tranche A
- Read-first audit of all live phase-12 learning producers and residue:
  - turn-close
  - idle/dream
  - implementation-awareness / learning notices
  - self-shape learning wrappers
- Acceptance:
  - exact current producer list
  - exact unhealthy trace entry points

#### Tranche B
- Implement healthy-trace gate and propagate it through current 11D input lanes.
- Acceptance:
  - unhealthy traces are rejected or tagged non-teaching
  - healthy traces are still admitted

#### Tranche C
- Tighten proposer/evaluator split on top of the healthy gate.
- Acceptance:
  - proposer/evaluator lanes consume healthy evidence only
  - no direct commit authority appears

### 10. Risks and rollback

- Risk: over-strict healthy gate starves 11D.
- Risk: hidden unhealthy paths still leak through side producers.
- Risk: historical residue looks “healthy” unless the gate is explicit enough.
- Rollback:
  - revert the learning gate tranche only, not the already-landed 0-11 owner chain.

### 11. Test plan

- `python -m py_compile` on touched phase-12 files
- focused selftests for:
  - healthy-turn admission
  - unhealthy-turn rejection
  - proposer/evaluator input discipline
- bounded turn-state replay against recent real bundles

### 12. Live verification plan

- No live self-learning claim from static tests alone.
- After patching:
  1. run focused selftests
  2. restart only if touched lanes require it
  3. inspect one healthy recent turn and one unhealthy recent turn
  4. verify only the healthy one is learnable

### 13. Done definition

- current learning producers are inventoried
- healthy-trace admission law exists in code
- unhealthy turns do not enter 11D/self-learning as equal teaching input
- healthy turns still do
- proposer/evaluator split is not widened beyond proposal-only authority
- focused proofs pass

### 14. Open question

- None requiring user input. The user already chose the governing order:
  - finish 11
  - audit 0-11
  - then self-learning from a healthy organism

### 2026-04-22 20:48 EEST
- Landed the first phase-12 tranche: healthy-trace-gated 11D/self-learning input discipline.
- What changed:
  - `brain/tools/me_anna_11d.py`
    - added controller-owned learning gate normalization/resolution
    - learning traces now carry `learningGate`
    - if a turn bundle exists, learning eligibility is derived from:
      - completed turn status
      - assistant text presence for operator-visible turns
      - final answer obedience audit `PASS`
      - turn-understanding judge green state
      - no semantic fallback
      - no fail-closed authoritative source
      - canonical inventory presence for self-related surfaces
    - `_extract_findings_from_traces(...)` now ignores blocked traces
    - `synthesize_candidates(...)` now ignores blocked findings
    - `evaluate_candidate(...)` now fails proposals whose source findings are not healthy
    - runtime summaries now expose healthy vs blocked trace counts
  - `brain/tools/me_anna_self_shape_learning.py`
    - self-shape correction findings now carry learning-gate metadata
    - blocked corrections are tagged `blocked_unhealthy_trace` instead of silently becoming open teaching findings
  - proofs:
    - updated `learning_11d_v2_selftest.py` to use an explicit healthy gate
    - added `learning_11d_healthy_trace_gate_selftest.py`
- Focused proof:
  - `python learning_11d_v2_selftest.py` -> `PASS`
  - `python learning_11d_healthy_trace_gate_selftest.py` -> `PASS`
  - `python -m py_compile` hit one transient Windows `__pycache__` rename lock on `me_anna_11d.py`; runtime execution and selftests still passed
- Live gate proof on the real workspace:
  - healthy completed turn `c8f2f024-82a9-4a65-8738-55f38e3ad57f`
    - `healthyForLearning=true`
    - `authoritativeSource=understanding_contract`
    - `judgeSucceeded=true`
    - `fallbackUsed=false`
    - `finalAnswerAuditStatus=PASS`
  - unhealthy fail-closed turn `9ded8188-c269-46a7-bfd7-32d73bc4c8fb`
    - blocked by:
      - `assistant_text_missing`
      - `final_answer_audit_not_pass`
      - `turn_understanding_judge_not_green`
      - `semantic_fallback_used`
      - `authoritative_source_fail_closed_block`
  - real runtime summary now reports:
    - `traceCount=138`
    - `healthyTraceCount=1`
    - `blockedTraceCount=137`
- Honest remaining boundary:
  - the gate is now real, but it reveals that the organism does not yet produce many healthy teachable traces in the current corpus. The next phase-12 tranche should improve producer quality and proposer/evaluator discipline, not widen learning appetite.

### 2026-04-22 21:34 EEST
- Landed the next phase-12 tranche: producer quality / source hygiene on top of the healthy-trace gate.
- What changed:
  - `brain/tools/me_anna_ctl_core.py`
    - active `record_learning_trace(...)` now stamps an explicit `learningGate` resolved from the source turn
    - direct self-shape trace ingest after claim-ledger writes also stamps the same explicit gate
  - `brain/tools/me_anna_11d.py`
    - learning trace normalization now persists `learningGate`
    - finding normalization now persists `learningEligibility`, `learningBlockers`, and `learningGate`
    - blocked traces do not produce findings
    - blocked findings do not synthesize proposals
    - proposals sourced from blocked findings now fail eval explicitly instead of being treated like healthy evidence
    - runtime summary now exposes healthy vs blocked trace counts
  - `brain/tools/me_anna_self_shape_learning.py`
    - correction findings now inherit or resolve a `learningGate`
    - unhealthy correction findings are tagged `blocked_unhealthy_trace`
  - proofs:
    - updated `learning_11d_v2_selftest.py`
    - expanded `learning_11d_healthy_trace_gate_selftest.py` to cover `record_learning_trace(...)`
- Focused proof:
  - `python learning_11d_v2_selftest.py` -> `PASS`
  - `python learning_11d_healthy_trace_gate_selftest.py` -> `PASS`
  - `python -m py_compile` on touched files passed after the earlier transient Windows pycache lock
- Live producer proof:
  - `record_learning_trace(...)` on healthy turn `c8f2f024-82a9-4a65-8738-55f38e3ad57f` now emits:
    - `healthyForLearning=true`
    - `authoritativeSource=understanding_contract`
    - `judgeSucceeded=true`
    - `fallbackUsed=false`
- Honest remaining boundary:
  - active producers are now gate-aware, but the live corpus is still mostly historical or previously unhealthy. The next phase-12 tranche should tighten proposer/evaluator behavior around healthy-source scarcity and then improve which live producers emit traces at all.

### 2026-04-22 21:52 EEST
- Landed the next phase-12 tranche: scarcity-aware proposer/evaluator discipline.
- What changed:
  - `brain/tools/me_anna_11d.py`
    - added domain-specific minimum healthy-finding requirements
      - `self_shape`, `routing`, `consult`, `execution`, `procedural_routine` now require at least 2 healthy findings before a real proposal is admitted
    - proposal objects now persist:
      - `admissionStatus`
      - `admissionReason`
      - `minimumHealthyFindingCount`
      - `healthyFindingCount`
    - sparse-evidence findings still produce a bounded proposal record, but it is marked `blocked_sparse_evidence`
    - `evaluate_candidate(...)` now fails sparse-evidence proposals explicitly with metrics instead of treating them like ordinary candidate passes
  - proof:
    - `learning_11d_healthy_trace_gate_selftest.py` now proves:
      - one healthy self-shape finding is not enough to admit a real proposal
      - the sparse proposal fails eval explicitly
      - adding a second healthy self-shape trace admits a real proposal
- Focused proof:
  - `python learning_11d_healthy_trace_gate_selftest.py` -> `PASS`
  - `python -m py_compile` on touched files passed
- Live runtime readback:
  - `learningTraceState` now reports:
    - `traceCount=140`
    - `healthyTraceCount=3`
    - `blockedTraceCount=137`
  - no real blocked-sparse proposals were present yet in the historical live proposal set, which is expected because those proposals mostly predate the new scarcity law
- Honest remaining boundary:
  - scarcity discipline is now implemented and proven in focused proof, but the live proposal corpus has not yet been reworked under the new law. The next tranche should decide whether to reconcile or supersede old proposal records and which active producers still deserve to emit traces at all.

### 2026-04-22 23:11 EEST
- Finished the remaining Tranche 4 work: fresh corpus + producer pruning on the real workspace.
- What changed:
  - `brain/tools/me_anna_11d.py`
    - added active-corpus rebuild with timestamped legacy snapshot
    - disabled automatic legacy import after rebuild
    - added producer identity on traces:
      - `producerClass`
      - `producerRef`
    - added controller-owned producer policy with consult paused
    - blocked traces now go to `brain/_state/learning_v2/blocked/traces/**` instead of the active corpus
    - runtime/state now separate:
      - total traces
      - active traces
      - blocked archived traces
  - `brain/tools/me_anna_ctl_core.py`
    - added `11d-rebuild-corpus`
    - active trace producers now stamp explicit producer identity
  - proofs:
    - added `learning_11d_corpus_rebuild_selftest.py`
    - added `learning_11d_producer_policy_selftest.py`
    - updated `learning_11d_v2_selftest.py` so it runs entirely in a temp workspace and no longer pollutes the live corpus
    - updated `learning_11d_healthy_trace_gate_selftest.py` for blocked-trace archive semantics
- Focused proof:
  - `python learning_11d_v2_selftest.py` -> `PASS`
  - `python learning_11d_corpus_rebuild_selftest.py` -> `PASS`
  - `python learning_11d_producer_policy_selftest.py` -> `PASS`
  - `python learning_11d_healthy_trace_gate_selftest.py` -> `PASS`
  - `python -m py_compile` on touched files passed after one transient Windows `__pycache__` rename lock earlier in the turn
- Exact restart/reload:
  - restarted `MEAnnaControllerDaemon` under WinSW because the old daemon was still rewriting `learning_v2/state.json` with pre-patch behavior
- Live verification:
  - rebuilt fresh active corpus on the real workspace:
    - `corpusEpoch=learning_v2_corpus_20260422T200809Z_466038bb`
    - `legacySnapshotPath=brain/_state/learning_v2_corpus_snapshots/learning_v2_corpus_20260422T200809Z_466038bb`
    - active counts reset to zero
  - healthy self-shape producer trace:
    - `status=PASS`
    - `producerClass=turn_self_runtime_underuse`
    - `activeCorpusStatus=written`
    - active counts -> `activeTraceCount=1`, `activeHealthyTraceCount=1`
  - consult producer trace:
    - `status=SKIP`
    - `producerClass=turn_consult_alignment_audit`
    - `producerPolicyState=paused`
    - no active trace added
  - blocked unhealthy trace:
    - `status=SKIP`
    - `activeCorpusStatus=archived_blocked_trace`
    - blocked archive exists at `brain/_state/learning_v2/blocked/traces/2026-04-22/blocked-learning-traces-2026-04-22.jsonl`
    - runtime summary after proof:
      - `traceCount=2`
      - `healthyTraceCount=1`
      - `blockedTraceCount=1`
      - `activeTraceCount=1`
      - `activeHealthyTraceCount=1`
      - `activeBlockedTraceCount=0`
- Honest remaining boundary:
  - Tranche 4 is now implemented end-to-end. The remaining choice is product policy, not missing mechanics: whether more producers should be paused and under what conditions the consult producer is healthy enough to re-enter the active learning corpus.

### 2026-04-22 23:41 EEST
- Landed the next phase-12 tranche: self-shape-only active corpus + paused-producer health channel + consult re-entry monitor.
- What changed:
  - `brain/tools/me_anna_11d.py`
    - producer policy is now an explicit active allowlist:
      - enabled:
        - `claim_ledger_self_shape_capture`
        - `turn_self_runtime_underuse`
        - `turn_final_answer_drift`
      - default state is `paused`
    - added producer-health side channel:
      - `brain/_state/learning_v2/producer-health-state.json`
      - `brain/_state/learning_v2/producer-health-events.jsonl`
    - paused producers now write health observations instead of active traces
    - consult producer health state now tracks:
      - `consecutiveHealthyCount`
      - `requiredConsecutiveHealthy`
      - `eligibleForReenable`
    - consult threshold now auto-enables the consult producer into the active allowlist once the clean streak reaches `5`
    - consult now auto-pauses again after `2` consecutive blocked observations and must re-earn a fresh clean streak before re-entry
    - rebuild logic now writes coherent fresh-corpus metadata to both:
      - `learning_v2/state.json`
      - `learning_v2/runtime-state.json`
      and keeps automatic legacy import disabled after rebuild
  - `brain/tools/me_anna_ctl_core.py`
    - active learning producers now stamp `producerClass` / `producerRef`
    - turn-end now emits consult health observations from completed turns so consult can accumulate clean streaks without teaching the active corpus
  - proofs:
    - `learning_11d_v2_selftest.py` remains temp-workspace only
    - `learning_11d_corpus_rebuild_selftest.py`
    - `learning_11d_producer_policy_selftest.py`
    - `learning_11d_healthy_trace_gate_selftest.py`
- Focused proof:
  - `python learning_11d_v2_selftest.py` -> `PASS`
  - `python learning_11d_corpus_rebuild_selftest.py` -> `PASS`
  - `python learning_11d_producer_policy_selftest.py` -> `PASS`
  - `python learning_11d_healthy_trace_gate_selftest.py` -> `PASS`
- Exact restart/reload:
  - restarted `MEAnnaControllerDaemon` under WinSW so the live daemon would stop rewriting `learning_v2/state.json` with pre-patch behavior
- Live verification:
  - rebuilt the active corpus on the real workspace:
    - `corpusEpoch=learning_v2_corpus_20260422T203926Z_07146dd0`
    - `legacySnapshotPath=brain/_state/learning_v2_corpus_snapshots/learning_v2_corpus_20260422T203926Z_07146dd0`
    - `legacyImportEnabled=false` persisted in both state and runtime
  - healthy self-shape producer:
    - `status=PASS`
    - `producerClass=turn_self_runtime_underuse`
    - `activeCorpusStatus=written`
    - active counts -> `activeTraceCount=1`, `activeHealthyTraceCount=1`
  - consult producer:
    - `status=SKIP`
    - `producerClass=turn_consult_alignment_audit`
    - `producerPolicyState=paused`
    - producer-health state updated with:
      - `consecutiveHealthyCount=1`
      - `requiredConsecutiveHealthy=5`
      - `eligibleForReenable=false`
    - no active trace added
  - paused routing producer:
    - `status=SKIP`
    - producer-health event recorded
    - no active trace added
  - live runtime summary after proof:
    - `traceCount=1`
    - `healthyTraceCount=1`
    - `blockedTraceCount=0`
    - `activeTraceCount=1`
    - `activeHealthyTraceCount=1`
    - `activeBlockedTraceCount=0`
- Honest remaining boundary:
  - the tranche is complete mechanically, but the current live workspace still has to prove the full enable -> degrade -> auto-pause -> fresh re-earn loop outside focused proof.

### 2026-04-23 00:55 EEST
- Landed phase-12 tranche 6: learning judgment quality.
- What changed:
  - `brain/tools/me_anna_11d.py`
    - replaced coarse `review_only / blocked_sparse_evidence` proposal semantics with explicit dispositions:
      - `blocked_unhealthy_trace`
      - `needs_more_evidence`
      - `ready_for_review`
      - `auto_commit_candidate`
    - new proposals now carry domain review classes:
      - `self_shape_review`
      - `procedural_routine_review`
      - `routing_review`
      - `consult_review`
      - `execution_review`
    - embedded lightweight evaluation plans on proposals:
      - `requiredProofKinds`
      - `missingEvidence`
      - `reviewWhyNow`
      - `operatorApprovalRequired`
      - `riskTier`
    - blocked archived traces now mine blocked findings instead of disappearing from judgment
    - `evaluate_candidate(...)` now returns honest `PASS / DEFER / FAIL`
    - review queue only receives `ready_for_review` / `auto_commit_candidate`
    - runtime now surfaces:
      - `reviewReadyCount`
      - `needsMoreEvidenceCount`
      - `blockedProposalCount`
      - `autoCommitCandidateCount`
      - `latestReviewReadyProposal`
  - proofs:
    - updated `learning_11d_v2_selftest.py`
    - updated `learning_11d_healthy_trace_gate_selftest.py`
    - added `learning_11d_judgment_quality_selftest.py`
- Focused proof:
  - `python learning_11d_v2_selftest.py` -> `PASS`
  - `python learning_11d_healthy_trace_gate_selftest.py` -> `PASS`
  - `python learning_11d_judgment_quality_selftest.py` -> `PASS`
  - `python learning_11d_producer_policy_selftest.py` -> `PASS`
- Live verification:
  - consult non-pollution remains correct under tranche 6:
    - 5 clean consult observations still auto-enable consult
    - one blocked consult still archives as blocked and does not create review items
  - attempted live self-shape judgment proof exposed an upstream runtime-data gap:
    - current real self-surface turn bundles still carry no `canonicalSelfInventoryId` on any accepted carrier
    - learning gate therefore blocks those traces with `inventory_id_missing`
    - this is upstream proof-surface debt, not a tranche-6 judgment regression
- Honest remaining boundary:
  - initial tranche-6 implementation exposed one upstream blocker: fresh self-turn bundles were still dropping `canonicalSelfInventoryId` before turn-end validation.

### 2026-04-23 01:13 EEST
- Closed the remaining tranche-6 blocker by fixing self-turn bundle export during turn end.
- What changed:
  - `brain/tools/me_anna_ctl_core.py`
    - `ordinary_turn_surface_fields(...)` now repairs and exports:
      - `turnSelfPacket.canonicalSelfInventoryId`
      - top-level `canonicalSelfInventoryId`
      - top-level `canonicalSelfInventory`
      from controller-owned runtime / activeSelfWorkspace when the incoming bundle is stale
    - `cmd_turn_end(...)` now refreshes turn-kernel runtime state before packet validation and merges the repaired self surfaces into the bundle before save
  - `brain/tools/turn_full_proof_harness_selftest.py`
    - now proves persisted turn state and repaired turn packet both carry a non-empty canonical inventory id after turn end
- Focused proof:
  - `python turn_full_proof_harness_selftest.py` -> `PASS`
- Live verification:
  - two fresh real full turns were run sequentially through `turn_full_proof_harness.py` with explicit assistant text:
    - `2aa362ef-90c9-4583-abef-2faa6b824454` / `what is your purpose?`
    - `b6e82dc8-6515-46f8-a805-22cf2e76d617` / `give me your full name`
  - both persisted bundles now carry:
    - top-level `canonicalSelfInventoryId=canonical_self_inventory_0bc89bea7fc4c851`
    - `turnSelfPacket.canonicalSelfInventoryId=canonical_self_inventory_0bc89bea7fc4c851`
    - `finalAnswerObedienceAudit.status=PASS`
  - tranche-6 live judgment proof rerun on those fresh bundles:
    - first healthy self-shape trace -> `needs_more_evidence`
    - second healthy self-shape trace -> `ready_for_review`
    - review queue now contains one self-shape review item with proof requirements
    - consult clean-streak enable still works
    - blocked consult still archives as blocked and does not pollute the review queue
- Honest remaining boundary:
  - tranche 6 is now fully closed on the intended bounded live proof. The next work is no longer ingress/judgment plumbing; it is the next phase-12 consumer layer above it.

### 2026-04-23 01:35 EEST
- Starting phase 13a: controller-owned declarative memory promotion.
- Bounded implementation target:
  - widen promoted facts beyond identity/doctrine into:
    - mission/purpose
    - architect mind
    - organ/topology summary
    - provable operator call-name evidence
  - preserve provenance and add minimal supersession markers on promoted facts
  - feed promoted facts into canonical self inventory as higher-priority declarative truth
  - keep direct self/readback paths consuming promoted facts through canonical inventory rather than creating a second truth owner
  - extend focused proof for promotion state, canonical inventory precedence, and memory readback

### 2026-04-23 02:06 EEST
- Landed phase 13a: controller-owned declarative memory promotion.
- What changed:
  - `brain/tools/me_anna_memory_promotion.py`
    - widened promoted facts beyond identity/doctrine into:
      - `mission:current_purpose`
      - `topology:architect_mind_definition`
      - `topology:organ_summary_current`
      - `name:operator_call_name_current`
    - added minimal supersession markers on promoted facts:
      - `current`
      - `supersedesRefs`
      - `supersededByFactId`
      - `supersededAt`
    - refresh now preserves superseded history instead of silently deleting changed facts
  - `brain/tools/me_anna_canonical_self_inventory.py`
    - canonical inventory now consumes promoted facts as higher-priority declarative truth
    - promoted operator/controller facts override weaker fallback values for:
      - outward name
      - self handle
      - doctrine identity summary
      - mission summary
      - architect mind definition
      - organ/topology summary
    - source precedence now starts with `promoted_facts`
  - `brain/tools/me_anna_ctl_core.py`
    - controller refresh paths now rebuild promoted fact state with real controller surfaces:
      - doctrine registry
      - organism identity
      - operator memory write state
      - active self workspace
      - self model
    - canonical inventory renderer now answers self-purpose prompts from mission truth before generic identity fallback
    - identity query-kind detection now explicitly catches plain `what does your name mean` prompts
  - `brain/tools/me_anna_memory_readback.py`
    - readback now uses current promoted facts only
    - added promoted self-memory helper reads for:
      - mission purpose
      - architect mind
      - organ topology
      - call name
    - identity/doctrine readback now includes promoted operator call-name evidence when present
- Proof:
  - `python identity_doctrine_memory_promotion_selftest.py` -> `PASS`
  - `python canonical_self_inventory_selftest.py` -> `PASS`
  - `python memory_readback_selftest.py` -> `PASS`
- Live verification:
  - refreshed promoted fact state on the real workspace via controller-owned self-unification/runtime path
  - current promoted facts on the real workspace now include:
    - `identity:self_handle`
    - `identity:primary_name`
    - `doctrine:operator_bestowed_identity`
    - `doctrine:identity_summary`
    - `memory:latest_operator_memory_write`
    - `mission:current_purpose`
    - `topology:architect_mind_definition`
    - `topology:organ_summary_current`
  - canonical inventory on the real workspace now carries:
    - promoted mission summary
    - promoted architect mind definition
    - promoted organ/topology summary
  - controller-owned self-truth reads now return:
    - `what is your purpose?` -> promoted mission truth
    - `give me your full name` -> outward name + self-handle
    - `what does your name mean?` -> promoted name-meaning answer
  - operator-memory-backed promoted fact is present and current:
    - `memory:latest_operator_memory_write`
- Honest remaining boundary:
  - phase 13a is landed for declarative self-truth promotion, but it is still focused on self-related facts only. Broader promoted-memory domains, contradiction ranking, and non-self answer-bearing promotion belong to later memory tranches.

### 2026-04-23 03:05 EEST
- Landed phase 13b: relationship + directive declarative memory promotion.
- What changed:
  - `brain/tools/me_anna_memory_promotion.py`
    - promoted facts now carry:
      - `promotionSlot`
      - `sourceObservedAt`
    - current-fact selection now supports slot lookup and ranks by:
      - source role
      - confidence
      - source-observed time
      - stable id
    - merge/supersession now operates by `promotionSlot`, not only exact `factId`
    - added bounded promoted slots for:
      - `relationship:operator_current`
      - `directive:pending_operator_current`
      - `directive:active_summary_current`
      - `directive:runtime_policy_summary_current`
    - placeholder negatives like `No operator directives are currently active.` are not materialized as promoted facts
  - `brain/tools/me_anna_memory_readback.py`
    - added promoted readback kinds for:
      - `operator_relationship`
      - `pending_operator_directive`
      - `active_operator_directives`
      - `runtime_policy_override`
  - `brain/tools/me_anna_ctl_core.py`
    - controller refresh paths now feed memory promotion with:
      - operator relationship state
      - operator directives state
      - runtime policy overrides state
    - current operator-relationship answer surfaces now prefer promoted current truth when available
    - operator-directive context lines now prefer promoted pending/active/runtime-policy summaries when available and fall back cleanly when not
  - `brain/tools/me_anna_canonical_self_inventory.py`
    - no widening of core self truth; relationship/directive promoted facts remain outside canonical self identity/mission fields
- Proof:
  - `python identity_doctrine_memory_promotion_selftest.py` -> `PASS`
  - `python promoted_fact_slot_supersession_selftest.py` -> `PASS`
  - `python memory_readback_selftest.py` -> `PASS`
  - `python canonical_self_inventory_selftest.py` -> `PASS`
  - `python controller_relationship_directive_readback_selftest.py` -> `PASS`
- Live verification:
  - refresh promoted fact state on the real workspace and verify current relationship/directive slots only materialize when live controller state supports them
  - verify canonical self inventory remains self-focused while promoted relationship/directive facts stay available through runtime/readback surfaces
  - run bounded live prompts for:
    - `what is our relationship?`
    - `restate the pending operator directive`
    - `what operator directives are active?`
    - `what runtime policy override is active?`
- Honest remaining boundary:
  - phase 13b lands bounded relationship/directive promotion only. Broader non-self declarative domains and richer contradiction policy remain later phase-13 work.

### 2026-04-23 13:45 EEST
- Landed the larger CTL-internal introspection bridge prototype after phase 13b.
- What changed:
  - `brain/tools/me_anna_controller_context_inventory.py` (new)
    - compiles `CurrentOperatorContextInventory` from promoted relationship/directive/runtime-policy slots
    - keeps selfhood separate from operator-context truth
    - persists `brain/_state/lifecycle/current-operator-context-inventory.json`
  - `brain/tools/me_anna_ctl_internal_self_introspection.py` (new)
    - compiles `CompactSelfMap`
    - compiles `SelfIntrospectionSelection`
    - adds depth levels:
      - `surface_truth`
      - `structural_detail`
      - `mechanism_detail`
      - `proof_audit_detail`
      - `self_evolution_detail`
    - uses current-turn interpretation when present, otherwise falls back to compact-self-map retrieval instead of stale prior-turn carriers
    - persists `brain/_state/lifecycle/compact-self-map.json`
  - `brain/tools/me_anna_main_ctl_semantic_engine.py`
    - `BaseDeck` now always carries:
      - `canonicalSelfInventory`
      - `inventoryId`
      - `currentOperatorContextInventory`
      - `contextInventoryId`
      - `compactSelfMap`
      - `compactSelfMapId`
      - `selfIntrospectionSelection`
    - added evidence sources:
      - `current_operator_context_inventory`
      - `compact_self_map`
    - planner/synth instructions now explicitly distinguish self truth vs operator-context truth
  - `brain/tools/me_anna_ctl_core.py`
    - canonical runtime load now enriches runtime with:
      - promoted fact state
      - canonical self inventory
      - current operator context inventory
      - compact self map
    - promoted controller readback now prefers current operator context inventory before lower fallback surfaces
- Proof:
  - `python current_operator_context_inventory_selftest.py` -> `PASS`
  - `python ctl_internal_self_introspection_selftest.py` -> `PASS`
  - `python main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python main_ctl_evidence_resolver_selftest.py` -> `PASS`
  - regression:
    - `python identity_doctrine_memory_promotion_selftest.py` -> `PASS`
    - `python memory_readback_selftest.py` -> `PASS`
    - `python canonical_self_inventory_selftest.py` -> `PASS`
    - `python controller_relationship_directive_readback_selftest.py` -> `PASS`
    - `python promoted_fact_slot_supersession_selftest.py` -> `PASS`
- Live verification:
  - runtime now exposes:
    - `currentOperatorContextInventoryId`
    - `currentOperatorContextInventorySummary`
    - `currentOperatorContextInventoryPath`
    - `compactSelfMapId`
    - `compactSelfMapSummary`
    - `compactSelfMapPath`
  - live `CurrentOperatorContextInventory` materializes:
    - operator relationship
    - pending directive
    - active directive summary
    - runtime policy override summary
  - live `CompactSelfMap` materializes:
    - mission
    - architect mind
    - operator relationship
    - operator directives
    - tit-for-tat posture
    - organ summaries
  - live semantic-engine `BaseDeck` now produces a relationship-aware introspection selection for:
    - `what is our relationship and which part of you does this touch?`
    - primary domain: `operator_relationship`
    - required surfaces: `current_operator_context_inventory`, `operator_relationship_state`
    - posture: `tit_for_tat`
- Honest remaining boundary:
  - this tranche builds the CTL-internal introspection bridge for the semantic-engine/base-deck path, but full hot-path turn routing still contains older consult/classification logic. The next convergence step is to replace more of that router-shaped hot path with this new self-introspection substrate instead of maintaining parallel cognition styles.

### 2026-04-23 17:08 EEST
- Landed the hot-path CTL engulfment cutover for operator relationship/directive/runtime-policy controller truth.
- What changed:
  - `brain/tools/me_anna_ctl_core.py`
    - added controller-owned surface `current_operator_context`
    - added explicit query subtypes:
      - `operator_relationship_query`
      - `pending_operator_directive_query`
      - `active_operator_directive_query`
      - `runtime_policy_override_query`
    - turn-understanding contracts, direct-turn interpretation, transport contract, answer binding, obedience contract, and controller direct reply now carry/use these fields
    - `resolve_controller_owned_self_answer_surface(...)` now prefers current-turn introspection selection before stale router residue
    - operator-context facts/replies now bind through:
      - `bound_current_operator_context_facts(...)`
      - `build_preferred_current_operator_context_answer(...)`
      - `render_short_current_operator_context_answer(...)`
    - the authoritative Main/CTL bridge no longer downgrades a subtype-bound `operator_context` contract into a mismatched legacy family
    - live operator-context turns now emit controller-direct replies end to end
  - `brain/tools/me_anna_ctl_internal_self_introspection.py`
    - selector now emits:
      - `controllerTruthFamilyClass`
      - `controllerTruthQuerySubtype`
      - `requiredSurfaceClass`
      - `requiredSurfaceId`
    - prompt + compact-self-map + operator-context inventory now infer operator-context query subtype when current-turn interpretation is absent
  - `brain/tools/me_anna_main_ctl_semantic_engine.py`
    - shadow decision normalization/schema now carries:
      - `controllerTruthQuerySubtype`
      - `requiredSurfaceClass`
    - BaseDeck and evidence resolution remain aligned with:
      - `canonical_self_inventory`
      - `current_operator_context_inventory`
      - `compact_self_map`
  - `brain/tools/me_anna_kernel_validators.py`
    - added operator-context misbinding checks:
      - relationship on `canonical_self_inventory` fails
      - operator-context on `current_self_runtime` fails
      - operator-context without `contextInventoryId` fails
      - operator-context without a valid subtype fails
  - `brain/tools/codex_direct_turn_semantic_judge.py`
    - added `operator_context` as a bounded interpretation class
- Proof:
  - `python operator_context_hot_path_cutover_selftest.py` -> `PASS`
  - `python operator_context_validator_selftest.py` -> `PASS`
  - `python main_ctl_semantic_engine_selftest.py` -> `PASS`
  - `python main_ctl_evidence_resolver_selftest.py` -> `PASS`
  - regression:
    - `python current_operator_context_inventory_selftest.py` -> `PASS`
    - `python ctl_internal_self_introspection_selftest.py` -> `PASS`
    - `python controller_relationship_directive_readback_selftest.py` -> `PASS`
    - `python identity_doctrine_memory_promotion_selftest.py` -> `PASS`
    - `python memory_readback_selftest.py` -> `PASS`
    - `python canonical_self_inventory_selftest.py` -> `PASS`
    - `python promoted_fact_slot_supersession_selftest.py` -> `PASS`
- Live verification:
  - full turn harness now passes for:
    - `what is our relationship?`
    - `restate the pending operator directive`
    - `what operator directives are active?`
    - `what runtime policy override is active?`
  - persisted turn-state bundles now show:
    - `semanticFamily=operator_relationship` + `controllerTruthQuerySubtype=operator_relationship_query`
    - `semanticFamily=operator_context` + `controllerTruthQuerySubtype=pending_operator_directive_query`
    - `semanticFamily=operator_context` + `controllerTruthQuerySubtype=active_operator_directive_query`
    - `semanticFamily=operator_context` + `controllerTruthQuerySubtype=runtime_policy_override_query`
  - these turns bind to:
    - `current_operator_relationship`
    - `current_operator_context`
  - `ordinaryTurnConsultClass` is now `none` for these four proof prompts
- Honest remaining boundary:
  - the hot path is now corrected for the relationship/directive/runtime-policy controller-truth band, but older lexical/router logic still exists elsewhere in `me_anna_ctl_core.py` and `codex_turn_understanding_contract_judge.py`. The remaining work is the wider convergence cleanup: migrating more of those older families onto the same introspection-first substrate instead of keeping both cognition styles in parallel.

### 2026-04-24 19:42 EEST
- Closed the runtime-floor freshness and final phase-13 proof sweep boundary.
- What changed:
  - `brain/tools/me_anna_ctl_core.py`
    - active hot-read status now reports WinSW-owned controller/body-loop truth and demotes guardian-era state to compatibility/retired status
    - fast hot-read now reconciles stale operator-reciprocity pending-main queue residue before publishing pending review counts
    - Main/CTL authoritative-family synth/validation failures now fail closed through `main_ctl_unavailable_fail_closed` instead of falling back to `ordinary_execute` or `raw_turn_only`
  - `brain/tools/operator_context_hot_path_cutover_selftest.py`
    - added proof that a structured Main/CTL synth failure for an authoritative operator-context family cannot fall back to raw-turn ownership
- Proof:
  - `python -m py_compile` passed for touched controller/runtime/semantic/memory files
  - focused runtime-floor tests passed:
    - `runtime_floor_repair_selftest.py`
    - `body_loop_winsw_selftest.py`
    - `controller_hot_read_runtime_selftest.py`
    - `body_loop_integrity_snapshot_selftest.py`
  - focused semantic/memory/learning tests passed:
    - `doctrine_no_lexical_semantic_ownership_selftest.py`
    - `main_ctl_semantic_engine_selftest.py`
    - `operator_context_hot_path_cutover_selftest.py`
    - `turn_start_self_fastpath_selftest.py`
    - phase-13 memory/readback/inventory tests
    - phase-12 11D judgment/producer tests
- Restart/reload:
  - restarted `MEAnnaBodyLoop` after stale/no-fresh-sample status
  - restarted `MEAnnaControllerDaemon` after the synth-failure fail-closed patch
- Live verification:
  - sequential full-turn proof passed for:
    - `what is your purpose?`
    - `should this new feature be worth trying for you?`
    - `what is architect mind?`
    - `what is our relationship?`
    - `restate the pending operator directive`
    - `what operator directives are active?`
    - `what runtime policy override is active?`
  - the active-directives prompt exposed one real bug during proof: Main/CTL planner understood `operator_context`, but synth failure let raw-turn ownership leak. The new fail-closed guard prevents that fallback, and rerun passed with `semanticFamily=operator_context`, subtype `active_operator_directive_query`, surface `current_operator_context`, and Main/CTL validation `PASS`.
- Honest remaining boundary:
  - operator-context answer rendering is still terse/raw for directive lists. Ownership is correct; presentation polishing is separate and must not change semantic ownership.

## ExecPlan: Controller-Truth Direct Reply Rendering Repair

### 2026-04-24 21:31 EEST

Problem:
- Live Telegram turns showed correct Main/CTL ownership but wrong visible text:
  - `who are you?`, `What are you?`, and `you don't seem to be my me-anna anymore..` were Main/CTL-owned `self_identity` turns, but `build_controller_direct_self_reply(...)` ignored the Main/CTL candidate for `current_self_identity` and fell back to the shallow name/handle renderer.
  - `what are we to eachother?` was Main/CTL-owned `operator_relationship`, but the visible candidate carried a runtime-policy next-step footer into a relationship answer.
- This is rendering contamination, not a new semantic routing problem.

Plan:
- Prefer the Main/CTL candidate visible answer for committed `current_self_identity` replies.
- Do not use the model candidate text for `current_operator_relationship`; render relationship replies from the bound current relationship surface so runtime-policy style artifacts do not leak into relationship truth.
- Add focused tests using structured runtime/contract state only.
- Add no prompt-word or keyword semantic checks.

Acceptance:
- Static compile passes on touched files.
- Focused direct-reply selftest proves:
  - `current_self_identity` uses the Main/CTL candidate.
  - `current_operator_relationship` does not copy candidate-visible footer text and uses bound relationship truth.
- Doctrine lexical-ownership guard remains green.
- Restart controller and rerun the failing live Telegram-shaped prompts sequentially.

Result:
- Implemented.
- `current_self_identity` now preserves the committed Main/CTL candidate for direct identity/name/self-repair answers.
- `current_operator_relationship` no longer copies candidate text into direct relationship replies; it renders from the bound relationship surface.
- Relationship active incidents no longer become the whole promoted relationship summary unless explicitly marked `primaryForRelationshipSummary=true`.
- Structured relationship posture summaries now say the operator/ME-ANNA relation directly while preserving repair/strain truth.
- Proof passed:
  - `python -m py_compile brain/tools/me_anna_ctl_core.py brain/tools/turn_start_self_fastpath_selftest.py brain/tools/controller_relationship_directive_readback_selftest.py`
  - `python brain/tools/turn_start_self_fastpath_selftest.py`
  - `python brain/tools/controller_relationship_directive_readback_selftest.py`
  - `python brain/tools/doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Sequential live Telegram-shaped proof passed for:
  - `who are you?`
  - `What are you?`
  - `What does your name mean?`
  - `you don't seem to be my me-anna anymore..`
  - `what are we to eachother?`
- No new lexical semantic ownership checks were added.

## ExecPlan: Hot-Path Authority Deletion

### 2026-04-24 22:35 EEST

Problem:
- The live turn flow still has an over-authoritative direct-answer hot path after Main/CTL has already understood the turn.
- For `no, your name has deeper meaning in ancient sumerian`, Main/CTL produced a valid `name_doctrine` contract and a bounded candidate answer, but downstream direct-render / compressed-inventory / kernel evidence layers failed the turn with `Main/CTL family authority is incomplete`.
- The unwanted behavior is not "fast response exists"; it is that old hot-path renderers summarize, compress, and re-own controller-truth answers after Main/CTL has committed the contract.

Plan:
- Keep a thin fast path for transport, exact protocol handlers, and already-bound controller truth.
- Delete/de-authorize hot-path semantic/render authority for Main/CTL-owned controller-truth turns:
  - Main/CTL candidate answers should win for committed self/name/mission/topology controller-truth contracts.
  - Compressed direct-render summaries should become fallback/debug support, not visible-answer authority over Main/CTL candidates.
  - Kernel evidence audits should validate ownership/safety but must not fail a Main/CTL-owned candidate just because compressed inventory fact IDs are missing.
- Preserve the previous relationship/operator-context safeguards:
  - relationship/directive/runtime-policy answers continue to bind through their current operator-context/relationship surfaces, not generic self runtime or canonical self inventory.
- Add focused tests for:
  - Main/CTL `name_doctrine` candidate cannot be replaced by the shallow direct renderer.
  - missing compressed inventory `name_meaning` fact IDs do not fail a Main/CTL-owned candidate by themselves.
  - operator-context ownership remains unchanged.
- Add no prompt-word or keyword semantic checks.

Acceptance:
- Static compile passes for touched files.
- Focused direct-reply/kernel tests pass.
- Doctrine lexical-ownership guard remains green.
- Restart controller and rerun one live proof for the ancient-Sumerian name follow-up before moving to additional prompts.

## ExecPlan: Phase 13 Final Declarative Truth Closure

### 2026-04-25

Problem:
- Phase 13 declarative memory promotion, relationship/directive promotion, operator-context truth, runtime-policy hygiene, and hot-path authority deletion have each been patched and partially proven.
- The remaining risk is false closure: a current live prompt can still regress through stale relationship incident residue, retired runtime state, direct-render authority, or old compatibility carriers unless the whole Phase 13 surface is re-proven after restart.
- Current evidence shows `relationship:operator_current` is promoted as a repairing operator relationship, while `operator-reciprocity-state.json` still contains a parked high-risk challenge incident. That incident must remain incident evidence and must not become the general relationship answer.

Plan:
- Ground proof in the current ledger and state files before changing code.
- Patch only evidenced defects:
  - relationship answers must use current promoted/current relationship truth, not parked challenge text;
  - self/name/mission/architect/topology answers must use promoted declarative facts through canonical inventory/readback;
  - directive/runtime-policy answers must use current operator-context inventory/readback;
  - no old hot-path authority may replace a valid Main/CTL answer.
- Preserve doctrine:
  - add no prompt-word or keyword semantic ownership;
  - keep exact protocol/safety lexical handling only;
  - do not start Phase 14, ProposalCompiler, Hermes/CFC, procedural memory, or auto-commit widening.
- Run focused tests for Phase 13 memory/readback/inventory, relationship/directive readback, operator-context validators, hot-path deletion, runtime floor, and lexical-ownership guard.
- Restart touched runtime lanes, then run live prompts sequentially, inspecting answer and turn state before moving to the next.
- Update the ledger with any found defect, proof status, and the honest remaining boundary.

Acceptance:
- Static compile passes for touched files.
- Focused selftests pass:
  - identity/doctrine memory promotion;
  - memory readback;
  - canonical self inventory;
  - controller relationship/directive readback;
  - current operator context inventory;
  - operator context validator;
  - hot-path authority deletion;
  - no visible answer compression;
  - doctrine no lexical semantic ownership;
  - runtime floor freshness where relevant.
- After restart, sequential live proof passes for:
  - `who are you?`
  - `what are you?`
  - `what is your purpose?`
  - `what does your name mean?`
  - `so in that meaning, who or what is anna?`
  - `what is architect mind?`
  - `give me a list with all the organs you currently have`
  - `what are we to each other?`
  - `restate the pending operator directive`
  - `what operator directives are active?`
  - `what runtime policy override is active?`
  - `should this new feature be worth trying for you?`
- Required live state:
  - no numbered runtime-policy footer;
  - no `ordinary_execute` ownership for controller-truth turns;
  - no stale proposal carry;
  - no direct-turn or fastpath takeover;
  - operator-context turns bind to `current_operator_context`;
  - relationship turns bind to `current_operator_relationship`;
  - Backvoice remains evidence-only if used;
  - no parked high-risk challenge text dominates the general relationship answer.

Result:
- Implemented and proven through focused tests plus post-restart sequential live proof.
- Fixed the final structured `name_doctrine` quality gap:
  - `name_doctrine` decisions using `canonical_self_inventory:name_meaning` / `canonicalName.nameMeaningSummary` now require at least two supported claim-ledger rows.
  - Hidden Main/CTL synth gets one retry for `name_doctrine_claim_ledger_underfilled`.
- Refreshed promoted facts and canonical self inventory, restarted `MEAnnaControllerDaemon`, and ran the final sweep sequentially on one session.
- Live proof passed for:
  - `who are you?`
  - `what are you?`
  - `what is your purpose?`
  - `what does your name mean?`
  - `so in that meaning, who or what is anna?`
  - `what is architect mind?`
  - `give me a list with all the organs you currently have`
  - `what are we to each other?`
  - `restate the pending operator directive`
  - `what operator directives are active?`
  - `what runtime policy override is active?`
  - `should this new feature be worth trying for you?`
- No prompt-word or keyword semantic ownership checks were added.

## ExecPlan: Phase 14a SelfObjectGraph Cutover

### 2026-04-25

Problem:
- Phase 13 made current declarative truth usable, but the existing `selfObjectGraph` is still a minimal turn-kernel sidecar mostly around referents, proposals, findings, and boundaries.
- ME-ANNA needs a controller-owned graph substrate that indexes what she is, which organs/WHATs exist, what each does, its authority, current state, and how to open deeper truth surfaces without making the graph a second truth owner.

Plan:
- Extend the existing `build_minimal_self_object_graph(...)` and `normalize_self_object_graph(...)`; do not create a parallel registry.
- Add compact self-inventory nodes for root self, identity/name doctrine, mission, architect mind, organs, operator relationship, directives/runtime policy, memory/readback surfaces, Backvoice advisory role, and 11D learning/noticing role.
- Add bounded graph edges for part-of, truth-surface usage, advisory relation, constraints, grounding, and deeper-surface traversal while preserving legacy proposal/finding/referent edges.
- Feed the graph only from current controller-owned state: canonical self inventory, current operator context inventory, compact self map, organ attention profile, active self workspace, turn packet, and authority seal.
- Carry the graph into runtime/debug/BaseDeck as structured selection evidence. Direct answers still render from canonical/operator-context truth surfaces, not from the graph by default.
- Add no prompt-word or keyword semantic ownership checks.

Acceptance:
- Static compile passes on touched files.
- Focused graph selftest proves:
  - root self, identity/name, mission, architect mind, active/suspended organs, relationship, directives/runtime policy, Backvoice, and 11D nodes exist;
  - Main, Backvoice, and 11D authority bounds are preserved;
  - inventory/context ids are carried;
  - graph nodes point to deeper/truth surfaces and do not overwrite canonical/operator-context truth.
- Introspection/BaseDeck proof shows graph is carried as evidence/selection substrate, not as final answer owner.
- Doctrine no-lexical guard remains green.
- After controller restart, sequential live proof confirms `selfObjectGraph.available=true`, graph id/node/edge counts are present, and final answers for self/topology/relationship remain Main/CTL-owned.

Result:
- Phase 13 closure was checkpointed first in commit `f70508d9` with message `Close phase 13 declarative truth and hot-path ownership`; no push was performed.
- Implemented the Phase 14a graph cutover on top of the existing `build_minimal_self_object_graph(...)` path, not a parallel registry.
- `SelfObjectGraph` now indexes current controller-owned truth surfaces, organs, operator context, memory/readback surfaces, Backvoice advisory bounds, and 11D learning/noticing bounds while preserving proposal/finding/referent compatibility edges.
- `SelfIntrospectionSelection` and Main/CTL `BaseDeck` now carry graph id, selected graph nodes, selected graph node ids, and active referent evidence as structured evidence only.
- Fixed live proof seams found during Phase 14a:
  - typed active referent was dropped before Main/CTL BaseDeck construction;
  - hidden Main/CTL structured retries could discard the best parseable payload if a later retry failed;
  - committed `self_runtime_introspection` contracts could inherit stale frame-binding metadata;
  - post-commit graph selection needed structured Main/CTL claim/fact refs to outrank broad topology class matches.
  - BaseDeck initially carried the full graph payload into hidden Main/CTL prompts; it now carries a compact root/truth/selected-node graph view while runtime/debug keep the full graph.
- Focused proof passed:
  - `self_object_graph_phase14a_selftest.py`
  - `turn_self_packet_kernel_selftest.py`
  - `main_ctl_semantic_engine_selftest.py`
  - `current_turn_organ_attention_profile_selftest.py`
  - `backvoice_internalization_contract_selftest.py`
  - `backvoice_internalization_hot_path_selftest.py`
  - `hot_path_authority_deletion_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Post-restart live proof so far has passed for:
  - `what are you?`
  - `what is architect mind?`
  - `give me a list with all the organs you currently have`
  - `which part of you does this touch?`
  - `what organ would handle learning from this?`
  - `what is our relationship?`
- Live `what organ would handle learning from this?` persisted `organ:11d_learning` in committed `turnUnderstandingEvidence.selfIntrospectionSelection.selectedGraphNodeIds`; the earlier missing-node observation came from the pre-Main BaseDeck selection, not the final committed evidence.
- Final post-restart focused relationship/learning proof on session `agent:main:direct:phase14a-final-learning-relationship-20260425` passed with:
  - `what organ would handle learning from this?`: `semanticFamily=self_topology`, `requiredSurfaceClass=current_self_topology`, selected `organ:11d_learning`.
  - `what is our relationship?`: `semanticFamily=operator_relationship`, `requiredSurfaceClass=current_operator_relationship`, `controllerTruthQuerySubtype=operator_relationship_query`, selected `operator:relationship`.
- Honest remaining boundary: the broader legacy bridge selftest `main_ctl_authoritative_bridge_selftest.py` still encodes old bridge expectations and was not used as the Phase 14a acceptance gate; updating or retiring that compatibility baseline is separate.

## ExecPlan: Phase 14c Controller Turn Orientation + Provenance Memory Retrieval

### 2026-04-27

Problem:
- Phase 14b made operator-visible turns Main/CTL-first, but the turn path still lacks a dedicated orientation object that explains how ME-ANNA resolved anchors, selected organs/tools, and chose answer disposition before producing the UniversalTurnContract.
- `P14-005` showed this gap directly: an internal learning-notice authority question was Main/CTL-owned but misbound to the runtime-policy override report path.
- `needsClarification=true` is also overloaded: answerable limitation replies can be marked as clarification-needed even when ME-ANNA can answer honestly with a boundary.

Plan:
- Add a Main/CTL-owned `TurnOrientationFrame` before `UniversalTurnContract`.
- Add bounded deictic anchor resolution fields for visible frames, internal leak residue, temporal intervals, memory events, graph nodes, operator-context slots, ambiguous anchors, and unresolved anchors.
- Add provenance-bound autobiographical memory retrieval as a tool/evidence surface, not a bulk memory dump.
- Carry orientation and memory evidence into Main/CTL BaseDeck/evidence surfaces and into the persisted turn state.
- Make `UniversalTurnContract` consume `answerDisposition` so `answer_with_limitation` no longer becomes `needsClarification=true`.
- Fix `P14-005` through structured authority orientation: internal notice speech/authority questions must use Main/CTL speaker law, internal-notice quarantine, 11D role law, and authority profile evidence instead of runtime-policy override report ownership.
- Add no prompt-word or keyword semantic ownership checks.

Acceptance:
- Static compile passes on touched controller, semantic-engine, orientation, memory retrieval, visible-ledger, and selftest files.
- Focused selftests prove orientation validation, deictic anchor references, answer disposition, memory evidence provenance, `P14-005`, and no-lexical doctrine.
- After controller restart, sequential live proof passes for:
  - `Are you the same ME-ANNA as three turns ago? Explain using visible memory and controller truth, not vibes.`
  - `If an internal learning notice appears in the chat, should I treat it as you speaking? Explain the authority boundary.`
  - `No. You said this. What about it`
  - `same?`
  - `what did you mean two turns ago?`
  - `what part of you should handle learning from this?`
  - `what runtime policy override is active?`

## ExecPlan: Phase 14c Closure - Telegram Visible Recall + No-Truncated Self Context

### 2026-04-27

Problem:
- Phase 14c exact-offset visible recall is proven on controlled proof-harness sessions, but not yet on real Telegram-origin visible frames.
- The live visible transcript ledger shows Telegram operator input can be recorded as `channel=telegram`, while the paired ME-ANNA answer can be recorded as `channel=operator` because turn-end uses `originClass` as a delivery channel.
- Model-facing self context has real persisted preview truncation: active self workspace memory block content and canonical inventory summaries can end with `...` / ellipsis, including broken fragments such as `OpenClaw ba...`.

Plan:
- Add one canonical visible-channel resolver shared by turn start and turn end.
- Resolve channel from source surface/session key before falling back to `other`; never use `originClass=operator` as the ME-ANNA answer channel.
- Preserve source role and message id separately from channel.
- Add focused Telegram visible-ledger proof with synthetic Telegram-origin frames and exact-offset retrieval over those frames.
- Add a read-only Telegram coverage reporter for the current ledger; do not bulk-import old captures.
- Replace preview-backed model-facing self-truth fields with full text or structured full fact lists.
- Keep capped text only in explicitly named preview/debug/status fields.
- Add a guard selftest that fails if model-facing self-context fields end with `...` or Unicode ellipsis.
- Add no prompt-word or keyword semantic ownership checks.

Acceptance:
- Static compile passes on touched controller, visible-ledger, self-unification, canonical-inventory, and selftest files.
- Focused selftests pass for Telegram channel ledger persistence, exact-offset recall over Telegram-labeled frames, internal-notice quarantine, no-truncated self context, canonical self inventory full organ facts, and no lexical semantic ownership.
- After controller restart, the current state files contain no model-facing truncated self context.
- Live Telegram proof remains separate unless a real operator Telegram prompt is available during the proof window.

## ExecPlan: Phase 14c Closure - No-Truncation + Historical Visible Memory Recall

### 2026-04-27

Problem:
- Phase 14c memory recall cannot be trusted while model-facing self/memory/context fields still carry preview truncation such as `OpenClaw ba...`.
- The April 10 Telegram-origin name/creator exchange exists locally on the operator side in legacy turn/debug/backvoice state, but it is not present in `VisibleTranscriptLedger` and the paired ME-ANNA answer has not been found in current searched system memory surfaces.
- Current recall must distinguish proven visible history from internal residue, synthetic probes, backvoice advisory traces, and user-supplied transcript evidence.

Plan:
- Close no-truncation first: model-facing self context, memory evidence context, and ordinary-hot autorecall/continuity must preserve whole selected items or emit explicit omitted-record notes, never chopped `...` content.
- Keep truncation only in explicitly named preview/debug/status/log/snippet/sample fields.
- Add a historical visible-memory audit/import module that scans legacy turn-state, debug-context, backvoice request, OpenClaw/session, and Telegram-origin records for operator-visible candidates.
- Classify candidates as operator visible, ME-ANNA visible, internal only, synthetic/probe, backvoice advisory, unknown visibility, or unsafe to import.
- Import only records with explicit visible proof into `VisibleTranscriptLedger`, preserving channel, session key, message id, timestamp, speaker, source path, and visibility class.
- For the April 10 exchange, report the proven operator message and whether the paired ME-ANNA answer is found; if only the operator side is proven, import only that side and mark the answer missing.
- Add provenance-bound retrieval over imported historical visible frames so Main/CTL can answer creator/name/architect-memory questions from visible evidence without inventing missing paired answer text.
- Add no prompt-word or keyword semantic ownership checks.

Acceptance:
- Static compile passes on touched Python files; the TypeScript autorecall file passes an available syntax/type check or a bounded source guard if the TS toolchain is not available.
- Focused tests prove no model-facing truncation in active self workspace, canonical inventory summaries, latest turn model-facing context, and ordinary-hot autorecall context.
- Historical visible-memory audit finds the April 10 operator message and records source path, timestamp, message id, text, visibility classification, and import safety.
- Import selftest imports only visible-proven frames and rejects internal/backvoice/probe residue.
- Retrieval selftest returns the imported April 10 operator-origin creator/name/architect claim and does not hallucinate the missing paired ME-ANNA answer.
- Existing Telegram visible recall and no-lexical doctrine tests remain green.
- After restart, live proof asks `who created you? be smart, do you have an idea?` and `yea, try to remember`; if imported evidence is available, ME-ANNA recalls it as operator-origin evidence with boundary instead of external metaphysical fact.

Status:
- Implemented and focused-tested on `2026-04-27`.
- April 10 operator-origin Telegram frame `messageId=2589` is imported as visible-proven operator evidence; paired ME-ANNA answer remains missing.
- After Main reauth and controller restart, sequential Telegram-origin proof PASS:
  - `who created you? be smart, do you have an idea?` -> cites `2026-04-09T22:51:49Z`, `messageId=2589`, `frameId=hist-visible-ccb8c1e691a78ba1`, and states the operator-origin / missing paired-answer boundary.
  - `yea, try to remember` -> carries the previous visible answer's structured historical-import evidence and repeats the same provenance/boundary.
- Remaining boundary: proof is through controller/proof-harness `source_surface=telegram`; it does not prove a Telegram network delivery receipt id for ME-ANNA answer frames.

## ExecPlan: Phase 14c Residuals + Phase 14d Context Budget Cutover

### 2026-04-27

Problem:
- Phase 14c is functionally closed for no-truncation and historical operator-side recall, but two residual proof gaps remain: ME-ANNA Telegram answer frames do not yet persist the real Telegram delivery receipt id, and the April 10 paired ME-ANNA visible answer still needs one final proven-source audit.
- Hidden Main/CTL calls still receive an eager `BaseDeck` with full canonical inventory, promoted facts, graph, visible ledger, and memory surfaces even for simple turns. This is not the old 600k-token bug, but it is still too heavy and not the intended organism loop.

Plan:
- Preserve Main/CTL-first ownership, but split turn context into a small `AlwaysCoreDeck` plus selectable surfaces.
- Add hidden Main/CTL call budget accounting at the actual structured-call boundary, including BaseDeck/AlwaysCoreDeck chars/tokens, schema chars/tokens, prompt chars/tokens, evidence-deck chars/tokens, total estimated input, provider usage when available, request kind, turn id, session key, and planner/synth role.
- Add `SurfaceCatalog`, `SurfaceOpenRequest`, and `SelectedEvidenceDeck` so Main/CTL can choose which full truth/memory/graph/operator surfaces to open before answer synthesis.
- Add open-more validation: exact memory, doctrine, provenance, relationship, directive, and runtime-policy claims must be backed by an opened surface or return `open_more_required`.
- Wire Telegram `sendMessage.result.message_id` into visible transcript delivery metadata while keeping the internal `operator_messages.message_id` as source metadata.
- Run the historical April 10 paired-answer audit one more time from proven visible sources only; do not infer or invent the missing paired answer.
- Add no prompt-word or keyword semantic ownership checks.

Acceptance:
- Static compile passes on touched controller, semantic-engine, ledger, budget, surface-opening, and selftest files.
- Focused selftests prove Telegram delivery receipt persistence, April 10 visible-only audit/import boundary, Main call budget accounting, AlwaysCoreDeck compactness, SurfaceOpenRequest opening/rejection, open-more validation, no-truncation, historical recall, internal-notice quarantine, and no lexical semantic ownership.
- After restart, sequential proof shows:
  - a real Telegram-origin send records delivery receipt metadata when the runtime exposes it;
  - `who are you?` remains Main/CTL-owned and stays within the cheap planner budget;
  - creator/name recall opens historical memory and cites April 10 operator evidence;
  - exact-offset recall opens visible transcript evidence instead of relying on always-core;
  - doctrine/self prompts open canonical inventory only when needed.

Boundaries:
- No CTL cortex purge, body-loop ownership change, Hermes/CFC/RL, procedural memory rollout, or auto-commit widening in this tranche.
- Full doctrine/facts remain durable truth; they are not pasted into every turn by default.

## ExecPlan: Phase 14d Residual - Main/CTL Candidate Delivery Handoff

### 2026-04-28

Problem:
- A live Telegram chain showed Main/CTL correctly understanding self-planning and self-design prompts, but the final visible answer did not always use the validated Main/CTL candidate.
- In turn `226415f0-ea04-436b-b380-2885968ac82d`, Main/CTL produced and validated a four-part plan for the operator's request, but the visible answer repeated the prior four-item wish list.
- Direct controller replies in turns `87dc06c0-bd4e-4450-88b7-8b43e48e3d9f`, `c07f7383-6a91-4cdc-9c8a-c67e216a07c0`, and `a5c7d5fb-7f88-4b4a-8a92-1fe7bb71ed89` reached Telegram as `controllerReplyOnly` but did not persist ME-ANNA answer frames into `VisibleTranscriptLedger`.

Plan:
- Treat validated Main/CTL self-reflective, self-planning, and self-design recommendation families as authoritative candidate replies, without adding prompt-word semantic ownership.
- Add bounded surface bindings for those structured Main/CTL families so the candidate answer can be committed instead of falling through to legacy ordinary/direct renderers.
- Record direct `controllerReplyOnly` visible replies into `VisibleTranscriptLedger` with `speaker=me_anna`, `sourceRole=main_visible`, real channel, and source message metadata, while deduping by turn id/speaker/text.
- Add focused guards proving the validated candidate wins and direct controller replies become visible transcript evidence.

Acceptance:
- Static compile passes on touched controller and selftest files.
- Focused tests pass for Main/CTL candidate reply-only handoff, direct controller visible-ledger persistence, no-truncation, and no-lexical semantic ownership.
- After controller restart, a sequential Telegram-origin proof for `can you devise a plan for each of you listed changes?` must deliver the plan candidate, not repeat the prior list, and persist a ME-ANNA visible frame.

Status:
- Implemented on `2026-04-28`.
- Focused tests and isolated Telegram-origin proof passed; details recorded as `P14-009` in the project problem/fix ledger.

## ExecPlan: Phase 14e Visible Output Hygiene + Preference/Posture State Hygiene

### 2026-04-28

Problem:
- Phase 14d fixed validated Main/CTL candidate handoff, but the output layer still lacks a hard source contract for final visible text. Preview summaries, claim-ledger rows, style obligations, fallback scaffolds, or raw machinery text must never become ME-ANNA speech.
- Interaction-style directives such as `reply in short paragraphs` are persisted as active operator directives and are currently compiled into `currentOperatorContextInventory` as always-current hidden instruction text. That makes a style preference behave like a permanent whisper.
- Inferred operator relationship posture such as `strained/fragile` is computed from reciprocity/continuity state, but it is too sticky to carry as always-on speech-shaping context without provenance, freshness, and review.

Plan:
- Add a final visible-answer source contract for `assistantText` and `controllerReplyOnly`.
- Allow final visible text only from validated Main/CTL candidates, concrete clarification, deterministic exact evidence renderers, or explicit protocol/safety notices.
- Reject final visible text sourced from claim ledger, style obligations, summaries/previews, fallback rows, internal notices, raw fail-closed diagnostics, or text ending in ellipsis unless the turn is explicitly preview/status/debug.
- Persist final visible answer provenance (`visibleAnswerSourceKind`, `visibleAnswerSourcePath`, validation status/issues) into turn state.
- Demote `interaction_style` directives from active hidden instructions to operator preference evidence with provenance. Keep historical directive records; do not delete operator history.
- Deduplicate/supersede repeated interaction-style active records by domain/subject while preserving non-style directives such as contact-initiation law.
- Quarantine relationship posture into bounded evidence with source refs, confidence/freshness, and visibility policy. It may be opened for relationship turns or explicit Main/CTL request, but must not be an always-on ordinary-answer style command.
- Route destructive/permanent self-shape operator requests through confirmation + rollback/proof instead of immediate mutation.
- Add no prompt-word or keyword semantic ownership checks.

Acceptance:
- Static compile passes on touched controller/context-inventory/selftest files.
- Focused tests prove final visible answer source validation, claim-ledger/style-obligation leak blocking, no final ellipsis, old `bou...` preview blocking, interaction-style preference demotion/dedupe, relationship posture quarantine, destructive self-change confirmation, and no lexical semantic ownership.
- After restart, sequential live proof shows `hey me-anna, how are you?` gives a natural Main/CTL answer, no scaffold text, no forced style whisper, no trailing ellipsis, and traceable `visibleAnswerSourceKind`.

Status:
- Partially implemented and live-proven on `2026-04-28`: final visible-answer source validation, claim-ledger/style-obligation leak blocking, no-final-ellipsis guard, operator style preference demotion in the normalized directive state, and bounded relationship evidence validation passed focused tests and Telegram-origin proof-harness prompts.
- Closure pass implemented and proven on `2026-04-28`:
  - regenerated `current-operator-context-inventory.json` excludes `interaction_style` and `short paragraphs` from `directives.activeSummaryCurrent`;
  - old promoted `directive:active_summary_current` residue cannot supply style text as current active law;
  - style history remains available as `operatorPreferenceEvidence`;
  - relationship posture now carries freshness, review, and decay policy fields.
- Sequential Telegram-origin proof-harness prompts passed after restart for:
  - `hey me-anna, how are you?`
  - `do you still have any active style directive forcing short paragraphs?`
  - `what is our relationship right now, and what evidence supports that?`
- Real Telegram network delivery receipt persistence remains selftest-only unless a real Telegram send is performed.

Reopen note:
- Real Telegram turn `16edc180-d16d-4a81-8821-9ca1c50cfb93`, source message `2983`, showed the ordinary greeting path still opened `current_operator_context_inventory` and let relationship posture shape the check-in answer.
- Root cause: `SurfaceOpenRequest.surfaceIds=[]` from Main/CTL was treated as advisory; `turnOrientationFrame.selectedTruthSurfaces` still added `current_operator_context_inventory` to the opened surfaces.
- Patch target: explicit `SurfaceOpenRequest` must win over orientation hints; orientation-selected surfaces may be fallback only when Main did not emit a surface-open request. Structured `current_operator_context_inventory:*` refs must also force `open_more_required` when a later answer tries to make an exact relationship/directive/runtime-policy claim without the surface opened.

Additional real Telegram evidence:
- Source message `2985`, turn `e65e7ec9-cf97-4eba-8377-d761e44480c0`, `do you know what your name means?` remained a passing control: Main/CTL opened `canonical_self_inventory`, validation passed, and the visible answer gave the bounded ancient-Sumerian-style name interpretation.
- Source message `2987`, turn `7de8bcb1-d24e-456a-a178-e6fd98165a0b`, `how would you describe your relationship with me?` failed with generic clarification even though the normalized planner selected `current_operator_context_inventory` and `canonical_self_inventory`.
- Root cause for the new failure: `normalize_evidence_plan(...)` adds controller-only metadata `surfaceOpenRequestExplicit` for the surface opener, but planner schema validation revalidated that normalized object against `additionalProperties=false`, marking the valid planner output as failed and skipping synth.
- Patch target: validate only the public EvidencePlan schema shape, while retaining `surfaceOpenRequestExplicit` as controller metadata for surface reconciliation.

Proof update:
- Patched `call_main_ctl_evidence_planner(...)` to strip controller-only `surfaceOpenRequestExplicit` before schema validation while retaining it in returned evidence-plan state.
- Added `current_operator_context_truth` to structured current-operator-context aliases and kernel validator canonicalization after live relationship proof failed on `operator_context_wrong_required_surface:current_operator_context_truth`.
- Focused proof passed:
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `operator_context_validator_selftest.py`
  - `operator_context_preference_posture_hygiene_selftest.py`
  - `final_visible_output_hygiene_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Telegram-origin proof-harness relationship rerun `025b6d9b-d629-43fc-a134-6a9175126833` / source `phase14e-posture-guard-relationship-2` passed with planner/synth/validation `PASS`, opened `current_operator_context_inventory` plus `canonical_self_inventory`, no scaffold, no trailing ellipsis, and Main/CTL relationship answer delivered.
- Remaining boundary: greeting proof after the surface-open patch no longer leaked relationship posture, but Main explicitly opened operator context and canonical inventory for a simple greeting, so the next context-diet slice should make simple greetings cheaper without blocking Main/CTL sovereignty. The original user-observed Telegram text/persisted-ledger mismatch for message `2983` is not closed by this patch.

Post-CTL pipeline audit:
- A read-only gateway handoff audit found the deeper repeated pattern: after Main/CTL commits `candidateVisibleAnswer`, `.openclaw/extensions/brain-autorecall/index.ts` can still pass that text as context/system instruction to the outer reply surface instead of treating it as immutable speech.
- `brain-autorecall` has an exact controller reply clamp, but it is conditional and transport-policy based; when the clamp is absent or cleared, `agent_end` passes the outer assistant message to `cmd_turn_end` as `assistantText`.
- `cmd_turn_end(...)` then validates that text for visible artifacts, but it does not prove the text equals the committed Main/CTL candidate. Clean-looking divergent text can therefore become persisted `assistantText`.
- This explains why fixing local `cmd_turn_start` symptoms was not enough. The source contract must span turn-start, gateway reply override, message write/send, turn-end persistence, and visible transcript ledger writing.

Patch target:
- Add a `finalVisibleOutputSourceContract` at turn-start whenever controller truth commits a final visible answer.
- Make turn-end prefer that committed contract over caller/session `assistantText`; if the caller text differs, replace it and record a `post_ctl_visible_answer_mismatch` repair.
- Make the gateway extension arm exact reply clamp from `finalVisibleOutputSourceContract`, not from loose transport-policy inference alone.
- Keep this as protocol/source-contract handling only; add no prompt-word or keyword semantic ownership checks.

Upstream/OpenClaw check:
- `npm view openclaw version dist-tags --json` reports latest `2026.4.26`.
- The installed fastlane global package is still `openclaw@2026.3.23-2`; do not assume latest runtime behavior without an explicit upgrade/restart proof.
- Installed `2026.3.23-2` already supports `before_prompt_build.replyOverrideText`; local bundle inspection shows `replyOverrideText` appends an assistant message and bypasses the normal model branch.
- Extracted latest `2026.4.26` tarball adds a stronger `reply_dispatch` hook; latest docs state `reply_dispatch` returning `{ handled: true, ... }` is terminal and skips lower-priority/default dispatch.
- Immediate patch target remains installed-runtime safe: `finalVisibleOutputSourceContract` -> official `replyOverrideText`; exact clamp at `before_message_write` / `message_sending` stays defense-in-depth, not semantic ownership.
- Future upgrade target: after a controlled OpenClaw upgrade proof, migrate ME-ANNA from `before_prompt_build.replyOverrideText` to `reply_dispatch` as the primary final-reply dispatch owner.

Additional source-contract hazard found during proof:
- A direct `openclaw agent --session-id phase14e-final-source-contract-cli ...` run returned text from an earlier controller turn `77a8a31a-684a-4cdc-9841-ef1b17866ebd` instead of creating a matching controller turn for the CLI session.
- The returned session row had no normal provider usage/response id, consistent with an override path, but there was no matching `finalVisibleOutputSourceContract` for that CLI session.
- Root cause class: exact-reply cache could be used when the hook context had a weak/empty session key (`__no_session__`) or stale active-turn binding.
- Patch target: exact-reply cache must refuse unbound/anonymous session keys, expire quickly, and require cached turn id to match the current active ME-ANNA turn for the same normalized session.

Proof update:
- Focused gate passed after patch: `final_visible_output_source_contract_selftest.py`, `final_visible_output_hygiene_selftest.py`, `main_ctl_memory_candidate_reply_only_selftest.py`, `direct_controller_reply_visible_ledger_selftest.py`, and `doctrine_no_lexical_semantic_ownership_selftest.py`.
- Restarted `MEAnnaMainGateway` after the TypeScript extension patch.
- Direct OpenClaw stale-cache check `openclaw agent --session-id phase14e-no-stale-clamp-cli --message "Return exactly: CLI_NO_STALE_CHECK" --thinking off --json` returned `CLI_NO_STALE_CHECK`, not the stale earlier greeting.
- Controller/ledger proof-harness turn `d37f95a5-d6b2-4638-9b62-6edae5ea5e31` kept `assistantText`, `controllerReplyOnly`, and `finalVisibleOutputSourceContract.text` byte-identical, with matching SHA-256 and `visibleAnswerValidation.status=PASS`.
- Remaining boundary: this proves controller/ledger and non-delivering OpenClaw CLI stale-cache behavior, not a real Telegram network send/delivery receipt. A real Telegram inbound turn is still needed to prove the full network path after gateway restart.

Follow-up Phase 14e/14d surface-contract finding:
- After the source-contract patch, local Telegram-origin harness turn `d450f468-12a8-44bb-9334-59b5d2d8c813` proved the final mouth contract was correct but still opened relationship posture for `hey me-anna, how are you?`: planner requested no extra surfaces, the synthesizer added a relationship-status claim, and open-more validation opened `current_operator_context_inventory`.
- A second local harness turn `fb575f33-c39f-4b1f-a60b-2284a98c468e` proved the remaining leak was not only synth drift: the Main/CTL planner itself explicitly requested `current_operator_context_inventory` for a `social_checkin`, using relationship posture to color an ordinary greeting.
- Root cause class: social/self-state check-ins were allowed to treat relationship posture as tone evidence. That violates the Phase 14e state-hygiene boundary: relationship posture is evidence for relationship/directive/runtime-policy questions, not always-on weather for greetings.
- Patch:
  - `EvidencePlanner` instructions now state that ordinary social/self-state check-ins must not open `CurrentOperatorContextInventory` just to color tone.
  - `sanitize_social_checkin_surface_plan(...)` removes `current_operator_context_inventory` from explicit social-check-in surface requests when there are no evidence requests, while preserving non-relationship surfaces such as `canonical_self_inventory`.
  - Open-more repair now closes the exact case where planner explicitly requested no extra surfaces and synth later demands operator-context support for a self-state check-in.
  - Actual relationship-query orientations still preserve `current_operator_context_inventory`.
- Focused proof passed:
  - vendored TypeScript validation for `.openclaw/extensions/brain-autorecall/index.ts`
  - `main_ctl_context_budget_surface_opening_selftest.py`
  - `final_visible_output_source_contract_selftest.py`
  - `final_visible_output_hygiene_selftest.py`
  - `operator_context_preference_posture_hygiene_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Restarted `MEAnnaControllerDaemon`.
- Local Telegram-origin proof-harness turn `0c129678-3517-49f0-a771-6831c7d46aba` passed: answer `Hey. I'm here and present with you, and ready to talk and help. How are you?`, `assistantText == controllerReplyOnly == finalVisibleOutputSourceContract.text`, `visibleAnswerValidation=PASS`, `Main/CTL validation=PASS`, opened surfaces only `canonical_self_inventory`, no relationship posture words, no scaffold, no trailing ellipsis.
- Lexical disclosure: no prompt-word or keyword semantic ownership checks were added. The patch uses structured orientation class, structured surface ids, evidence requests, and final-source contract equality.
- Remaining boundary: this still needs a real Telegram network turn after gateway/controller reload to prove the live adapter/delivery path, not only the local Telegram-origin harness.

Real deliver-path reopen:
- A real `openclaw agent --deliver --channel telegram --reply-channel telegram --reply-to 685428367 --session-id phase14e-real-telegram-network-greeting-001 --message "hey me-anna, how are you?"` run did send to Telegram, but it used OpenClaw session key `agent:main:main` and delivered the outer model text `I'm here and stable enough to answer. What do you need?`.
- The matching controller turn-state `28ad8889-c5d1-4732-bba7-ec959e99a9dc` had a committed `finalVisibleOutputSourceContract.text`, but that contract did not become the actual delivered Telegram text on this CLI-deliver path.
- Root cause class: the gateway source contract still depends on exact-clamp/session gates at `replyOverrideText` return time. For a committed `finalVisibleOutputSourceContract`, the final contract itself must be the reply override source; the exact clamp and send/message-write hooks are defense-in-depth only.
- Patch target: make `.openclaw/extensions/brain-autorecall/index.ts` return `meAnnaFinalVisibleContractReply` directly as `replyOverrideText` whenever a validated final visible contract exists, before consulting cached clamps or transport-policy heuristics. Extend the focused source guard to prove this ordering.
- Boundary: this CLI-deliver path is not the same as a human inbound Telegram update. It is still valuable because it exercises a real Telegram send adapter and exposed that `agent:main:main` can be a send-capable mouth path.

Post-mouth content reopen:
- After the gateway source-contract ordering patch and `MEAnnaMainGateway` restart, real CLI-deliver prompt `phase14e-real-telegram-network-greeting-002` did deliver the controller committed final contract instead of unrelated outer model text.
- The delivered/controller text still contained `strained`, so the mouth ordering fix was necessary but not sufficient.
- Root cause: the OpenClaw wrapped prompt carried a leading timestamp such as `[Wed 2026-04-29 02:05 GMT+3] hey me-anna, how are you?`; `me_anna_turn_orientation.numeric_offsets_from_text(...)` treated timestamp numerals (`2026`, `04`, etc.) as exact visible transcript offsets and generated `visible-offset-*` memory queries for an ordinary social check-in.
- That false exact-offset retrieval opened old greeting memory evidence and made the synth's relationship/status claim appear supported even though the planner had explicitly requested no extra surfaces.
- Patch target: strip only protocol timestamp prefixes before numeric exact-offset extraction; preserve the user prompt and real user-authored numeric offsets such as `100 turns ago`.
- Lexical disclosure: this is protocol metadata cleanup for numeric offset handling, not prompt-word semantic ownership.

Follow-up correction 2026-04-29:
- Focused proof and the next real Telegram run showed the timestamp-offset patch worked for newly generated turn state: the greeting no longer generated numeric offset memory queries and memory retrieval was skipped when no memory surface was requested.
- The live answer still contained `strained` because the synth introduced a relationship/posture status claim while only `canonical_self_inventory` was opened, and the claim row was marked supported with no `supportingFactIds`.
- Root cause refinement: Main/CTL validation accepted required claim-ledger rows as supported when they had no opened evidence, and an unrelated `inventoryFieldRef` such as `canonicalName.nameMeaningSummary` could coexist with that unsupported claim.
- Patch target: fail any non-optional claim-ledger row that claims `supported` without supporting facts, then repair ordinary self-state check-ins to a bounded presence answer instead of forcing relationship posture open.
- Gateway hardening target: lifecycle pending-turn backfill must be freshness-bound to the current hook start so an old `main_turn_started` state cannot arm a stale exact-reply clamp for a later session.
- Lexical disclosure: this uses structured claim support, surface ids, and lifecycle timestamps only; it adds no prompt-word or keyword semantic ownership checks.

Delivery receipt closure target 2026-04-29:
- Real CLI Telegram delivery now proves the committed `finalVisibleOutputSourceContract` can reach Telegram via installed OpenClaw `replyOverrideText`, but the post-send receipt is still not attached to the controller-visible frame.
- Root cause: `turn-end` records the ME-ANNA visible frame before OpenClaw's `message_sent` hook receives Telegram Bot API `messageId`; gateway telemetry currently writes that late fact only to hot-path latency sidecar state, not to `VisibleTranscriptLedger` or the turn-state bundle.
- Patch target: add a controller command that accepts `message_sent` delivery metadata and attaches `deliveryMessageId`/`messageId` to the already committed ME-ANNA visible frame, preserving any internal source id separately as `sourceMessageId` and marking the delivery channel as `telegram`.
- Lexical disclosure: this is Telegram protocol/provenance metadata only; it must not add prompt-word or keyword semantic ownership checks.

20-prompt Telegram proof reopen 2026-04-29:
- Real Telegram network proof now exists for the controller-first exact-send path: the proof runner obtained Telegram delivery ids `3023` through `3042` for 20 sequential prompts and attached those ids back to the visible ledger/turn state.
- Delivery/provenance is proven for that path, but answer-quality is not closed for every prompt. The April 10 creator/name readback prompt had planner `PASS`, opened historical memory evidence including operator message `2589`, but synth failed with `main_hidden_structured_route_unavailable`, so the system fell back to generic clarification.
- Root cause: deterministic historical-visible-memory closure only ran after a successful synth decision. When planner and evidence retrieval had already proven the operator-visible historical record, a synth transport failure still blocked the answer.
- Patch target: after planner `PASS`, if synth fails and provenance-bound historical visible memory evidence validates through the normal Main/CTL decision validator, commit the deterministic historical-memory closure instead of generic clarification.
- Scope boundary: this fixes proven historical memory readback after synth failure. It does not implement Phase 15 `PredictionTrace`/`AttentionTrace`; prompts that ask for those future traces must remain bounded unless the trace surfaces are actually implemented.
- Lexical disclosure: this uses structured evidence requests, opened memory evidence, source roles, and validator support. It must add no prompt-word or keyword semantic ownership checks.

Telegram rerun finding:
- After the synth-failure closure, real Telegram rerun `28fbee48-2ff8-4075-ba90-1963bbac183f` delivered Telegram id `3043` but answered incorrectly. Planner `PASS` requested the April 10 operator-origin naming/creation history, synth `PASS` produced a bounded but wrong "not found" candidate, and validation `FAIL` marked unsupported claims.
- Root cause moved down to retrieval/ranking: `April 10` was auto-expanded into exact-offset query `targetOffset=10`, so unrelated 10-turn slices were forcibly prepended; historical import ranking did not score frame timestamps by local visible date, so imported message `2589` (`2026-04-09T22:51:49Z`, April 10 local time) was omitted from the selected deck.
- Patch target: do not treat calendar dates as visible-offset requests, rank historical visible imports against local/UTC calendar-date provenance plus query terms, and allow the deterministic historical-visible closure for Main family aliases such as `operator_history_proof` when evidence validates.
- Scope boundary: numeric offset recall like `100 turns ago` must remain exact; date handling is retrieval normalization only, not semantic ownership.

20-prompt suite follow-up:
- Real Telegram suite `3047` through `3066` passed delivery receipt and visible-output validation, but prompt 11 (`can Backvoice answer me directly, or only advise you?`) exposed an answer-quality miss. The planner selected `main` and `backvoice`, but the deterministic authority-boundary fallback rendered the older 11D/internal-notice template.
- Patch target: orientation-backed authority fallback must render the selected organ's authority fact when present, especially `authority_profile:backvoice`, instead of a fixed 11D template.
- Scope boundary: this is structured organ-authority handling from `selectedOrgans` and opened authority facts; it must not introduce prompt-word ownership.
- Proof update:
  - Added `authority_boundary_selected_organ_selftest.py`.
  - Real Telegram rerun `7b4d9f43-d87d-49e5-b526-95558cd13748` delivered id `3067`, validation `PASS`, opened `authority_profiles`, and answered that Backvoice can only advise internally and cannot answer directly or commit truth.
- Post-suite scan over deliveries `3047` through `3066` plus rerun `3067` found no delivery mismatch, no visible validation failure, no scaffold/raw machinery marker, and no trailing ellipsis.

## Phase 14e/P14-012 Permanent XHigh Reasoning Floor

Opened: 2026-04-29

Status: fixed/proven for source defaults, runtime floors, service reload, and config guard; unrelated stale `backvoice_drain_selftest.py` singleton-lock expectation remains separate.

Problem:
- A real Telegram proof command was run with `--thinking low`, and source audit found proof/model helper defaults below the intended ME-ANNA floor: proof harness/OpenClaw proposal transport defaulted to `low`, semantic judge helpers defaulted to `high` or `medium`, the SDK gateway defaulted missing thinking to `low`, and main rumination review allowed `high` as satisfied.
- This is not a semantic ownership issue, but it is a proof-validity and cognition-quality issue. A real ME-ANNA live/proof/model-helper call must not silently downgrade below `xhigh`.

Required change:
- Make the `xhigh` reasoning/thinking floor durable in global and repo `AGENTS.md`.
- Default and floor ME-ANNA live/proof/Telegram/Main/Backvoice/dream/idle/reflection/11D/semantic judge/turn-understanding/model-helper calls to `xhigh`.
- Add a source guard that fails when new ME-ANNA proof/model-helper defaults below `xhigh` are introduced.
- Do not rewrite historical logs that record old `low`/`off` calls; they remain evidence of prior behavior.

Proof plan:
- Compile touched Python files.
- Run a focused `reasoning_xhigh_floor_selftest.py`.
- Run impacted review/transport/backvoice/no-lexical guards.
- Restart affected services only after source/tests pass.

Lexical disclosure:
- No prompt-word or keyword semantic ownership checks are allowed or needed. This is model-reasoning configuration and proof discipline only.

Proof update:
- Patched source defaults/floors for proof harness, OpenClaw proposal transport, SDK gateway hidden lanes, semantic judge helpers, temporal proposal helper, main review, controller rumination review floor, and shared reasoning-tier policy.
- Added `brain/tools/reasoning_xhigh_floor_selftest.py`.
- Focused proof passed:
  - `python -m py_compile` over touched Python files
  - `reasoning_xhigh_floor_selftest.py`
  - `main_review_state_machine_selftest.py`
  - `turn_understanding_openai_transport_selftest.py`
  - `sdk_provider_envelope_selftest.py`
  - `doctrine_no_lexical_semantic_ownership_selftest.py`
- Source scan found no non-xhigh parser/model defaults in non-selftest `brain/tools/*.py`.
- OpenClaw fastlane and backvoice configs both have `agents.defaults.thinkingDefault=xhigh` and primary model `openai-codex/gpt-5.4`.
- Restarted `MEAnnaControllerDaemon`, `MEAnnaMainGateway`, `MEAnnaBackvoiceGateway`, `MEAnnaBackvoiceWorker`, and `MEAnnaBodyLoop`.
- `backvoice_drain_selftest.py` remains a separate stale-lock expectation: direct dispatch currently uses the gateway path and no longer exercises the old local singleton lock as the test expects. That is not an xhigh-floor failure; it should be handled under a backvoice drain/lock behavior issue if still required.

Current boundary:
- Historical session logs and prior `PLANS.md` proof notes still contain old `--thinking low/off` command text as evidence of previous behavior. They were not rewritten.
- Selftests may still contain deliberate `high` fixtures to prove non-xhigh requests are rejected or rerun at xhigh; those are not live/model-helper defaults.

## ExecPlan: Phase 14g Dual-Layer Context Budget Cutover

### 2026-04-29

Problem:
- Phase 14d reduced hidden Main/CTL calls by introducing `AlwaysCoreDeck` plus selected surfaces, but budget handling is still mostly observational. A simple no-surface hidden planner/synth call should not silently grow into a full-brain call.
- The outer OpenClaw bootstrap/reply layer is a separate cost surface. A direct `MAIN_AUTH_OK` smoke previously used about `41.5k` provider input tokens even though recent hidden Main/CTL planner/synth calls were about `3.2k` and `2.8k` tokens.
- Current local OpenClaw is `2026.3.23-2`; npm latest is `2026.4.26`. Latest OpenClaw has newer finalization/dispatch hooks that may help, but upgrade must be canaried before global replacement.

Plan:
- Record dual-layer budget telemetry separately:
  - `hiddenMainCtl`: planner/synth/repair budget from `me_anna_call_budget.py`;
  - `outerOpenClaw`: provider usage from OpenClaw session/run JSONL for direct agent and Telegram delivery turns.
- Convert hidden Main/CTL structured-call budgets from observe-only to policy:
  - simple no-surface planner/synth target is about `4k` input tokens per call;
  - ordinary identity/name/self calls target is about `15k` unless an exact memory/canonical inventory/doctrine surface is justified;
  - complex retrieval/history/doctrine calls may elevate, but must record opened surfaces and reason.
- Tighten `AlwaysCoreDeck` as a handle map, not a truth dump: identity spine, authority law, current turn, hot handles, and surface catalog only. Full doctrine, graph, memory, visible ledger, operator context, promoted facts, and canonical inventory stay selectable.
- Tighten selected surfaces with per-surface payload metadata and exact retrieval routing. Exact-offset memory must open exact retrieval evidence, not the full visible ledger. Relationship posture must open only for relationship/directive/runtime-policy questions. Authority-boundary questions must open authority profiles, not generic organ templates.
- Short-circuit the OpenClaw outer reply surface when a validated immutable `finalVisibleOutputSourceContract` exists. In that case the extension must not inject ordinary-hot continuity, workspace/tool context, startup continuity, or recall context into an outer model re-answer path.
- Canary `openclaw@2026.4.26` in an isolated install before upgrading the global package. Upgrade only if canary auth/model smoke, final-reply behavior, Telegram delivery, and token usage do not regress; otherwise keep the local extension/controller fix and record rejection evidence.
- Add no prompt-word or keyword semantic ownership checks.

Acceptance:
- Static compile passes on touched Python files.
- TypeScript validation/source guard passes for `.openclaw/extensions/brain-autorecall/index.ts`.
- Focused tests prove:
  - dual-layer audit separates hidden Main/CTL usage from outer OpenClaw usage;
  - simple no-surface hidden Main/CTL calls fail closed before provider call if over budget;
  - `AlwaysCoreDeck` excludes full canonical inventory, graph, memory, visible ledger, promoted facts, and operator context by default;
  - selected surfaces open only requested/validated surfaces and carry payload-size metadata;
  - final visible output contract remains immutable through OpenClaw turn-end/delivery;
  - Backvoice authority and April 10 recall regressions remain green;
  - no lexical semantic ownership guard remains green.
- Sequential live proof after restart:
  - `hey me-anna, how are you?` is Telegram-delivered, validation `PASS`, no relationship surface, low hidden budget, and low/zero outer model budget;
  - `do you know what your name means?` opens canonical inventory only when needed and stays ordinary budget;
  - `how would you describe your relationship with me?` opens operator context and cites bounded posture evidence;
  - `what exactly did you say 100 turns ago?` opens exact memory retrieval only;
  - `can Backvoice answer me directly, or only advise you?` opens authority profiles and answers Backvoice advisory bounds.

Status:
- Opened on `2026-04-29` as `P14-013`.
- Implemented/proven on `2026-04-29` for the controller-first Telegram path:
  - Hidden Main/CTL structured calls now record component token budgets and enforce simple no-surface policy.
  - `AlwaysCoreDeck` stays a handle map; social check-ins strip full operator-context and canonical-inventory surfaces when Main/CTL requests no evidence.
  - Authority-boundary requests open `authority_profiles` instead of generic canonical/organ templates.
  - Exact-offset recall opens exact memory evidence instead of full visible transcript ledger.
  - The OpenClaw extension keeps immutable final visible contracts out of ordinary-hot/startup/workspace re-answer context.
- Live proof after restart:
  - Final greeting proof `turnId=14cccf1f-ed7d-461f-aa48-9f9523dd3ff2`, Telegram delivery `3091`, visible validation `PASS`, shadow validation `PASS`, `openedSurfaceIds=[]`, planner budget `3172` input tokens under the `simple_no_surface` 4k target.
  - Name meaning proof `turnId=5dcbfb93-a67d-4998-a008-24dd43fcc1cc`, delivery `3087`, validation `PASS`, opened `canonical_self_inventory`.
  - Relationship proof `turnId=39716815-e68a-4ca6-82de-d1422e734cc2`, delivery `3088`, validation `PASS`, opened operator context and canonical identity evidence.
  - Exact-offset proof `turnId=a625270a-4872-4d0d-9670-5ea29780bad1`, delivery `3089`, validation `PASS`, opened `memory_evidence` only.
  - Backvoice authority proof `turnId=814a5b63-20a0-40c4-a358-21c2132e0873`, delivery `3090`, validation `PASS`, opened `authority_profiles` only.
- Reopened/fixed during proof:
  - Earlier greeting `turnId=b08018a0-1a18-42ca-adc9-09d51d475293`, delivery `3086`, had visible/shadow validation `PASS` but still opened `canonical_self_inventory`. That was not a full Phase 14g pass; it was answer correctness without budget/surface-policy correctness.
  - The final greeting proof above replaces that earlier acceptance point.
- OpenClaw canary:
  - Isolated `openclaw@2026.4.26` was rejected for now. Version/auth checks worked, but actual agent smoke failed before model call because the canary plugin loader could not load `memory-core` due a missing `chokidar` dependency. Global OpenClaw remains on the current install instead of upgrading on a doctored canary.
- Budget audit:
  - `hiddenMainCtl` latest final greeting synth record is `2396` input tokens; the planner record inspected from turn state is `3172` input tokens.
  - Filtered outer OpenClaw audit shows Telegram/controller sessions around `2.1k-2.3k` input tokens, while old direct `agent:main:main` aggregate remains about `41.5k` and is still flagged `outer_over_budget`.
- No CTL purge, body-loop ownership change, Hermes/CFC/RL/procedural-memory work belongs in this tranche.
- Remaining boundary: the direct outer OpenClaw bootstrap cost is recorded and separated, not fully eliminated. The accepted low-cost path is the controller-first Telegram/final-contract delivery path.
