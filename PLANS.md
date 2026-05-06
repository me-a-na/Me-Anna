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
- Before implementation, every non-trivial plan must include a build-path backtrace: producer, canonical carrier, commit/persistence owner, downstream consumer, sanitizer/export path, verifier, final proof surface, downstream learning/evaluation consumers, denied authority, and rollback boundary.
- If any backtrace slot is unknown, the plan must either add an audit/proof step for it or record the blocker. Do not rely on repeated patch/try loops to discover obvious downstream consumers.

---

# Global Workbench Grounding Addendum - 2026-05-06

Purpose:
- Ground the full plan against the actual current stack and the checked open-source systems: ME-ANNA inside OpenClaw/FastLane, `NousResearch/hermes-agent`, and `ultraworkers/claw-code`.
- Correct the roadmap globally, not only inside P22/SE-003/WB-001: do not keep prototyping a full coding-agent workbench from scratch when concrete harness machinery exists, and do not pretend a normal Main/CTL speech/proposal lane is a workbench.

Current stack truth:
- ME-ANNA already runs inside OpenClaw/FastLane. OpenClaw is not absent and is not weak by default. It already provides runtime/gateway/session/model/tool/browser/delivery/service surfaces that ME-ANNA uses.
- ME-ANNA controller remains the organism authority layer inside that runtime: identity, controller truth, proof law, memory/doctrine law, due-task law, contamination hygiene, and foreground speaker ownership.
- The current missing layer is narrower: a clean, controller-owned self-code/workbench interface where ME-ANNA can inspect, edit, test, diff, receive verifier feedback, and produce rollback-bounded proof without abusing ordinary chat, Telegram delivery, or a schema-only proposal prompt as the coding loop.

External systems checked:
- Hermes Agent (`https://github.com/NousResearch/hermes-agent`) is MIT-licensed and ships the self-improvement/workflow pattern: `AIAgent`, prompt builder, provider resolution, tool dispatch, persistent sessions, memory/session search, skills as procedural memory, cron, gateways, trajectory JSONL, and RL/eval environments.
- Hermes docs checked: architecture, tools/toolsets, persistent memory, cron, trajectory format, and environments. Hermes cron is reference material for job representation and trajectory capture only. ME-ANNA already has controller-owned Temporal/outbound/deferred due-task machinery, and P24-005 requires every operator-facing timed task to wake Main/CTL and send only after ME-ANNA commits an answer. Do not replace that with Hermes cron or copy Hermes `no_agent` script/direct delivery.
- Claw Code (`https://github.com/ultraworkers/claw-code`) is the coding workbench pattern: CLI/REPL/prompt harness, permissions, file/bash/grep/edit/tool surfaces, skills, subagents, MCP, session state, doctor/status checks, and deterministic parity harnesses. License/copying status must be verified before code import; until then use it as design evidence and possible sidecar/build candidate.
- DreamerV3 and neural CfC are not substitutes for the workbench. They require clean task/action/observation/reward/time trajectories first.

Global reclassification:
- Prior P work stays valid. It built ME-ANNA's immune system and evidence spine: authority law, visible truth, proof gates, action approval/rollback, external-reference/browser/sandbox receipts, temporal priors, donor records, rollout traces, and due-task doctrine.
- P22 was donor registry only. It did not install Hermes Agent, Hermes tools, Hermes memory, Hermes cron, Hermes environments, or Hermes trajectory capture as a live ME-ANNA workbench.
- P23/P24 are evidence/model-readiness layers, not hands. They can consume clean workbench trajectories later; they cannot replace a tool loop.
- P25 remains blocked until P24 reports enough clean temporal/action/outcome data.
- SE-002/SE-003 are safety gates and verifier lanes. They proved that proposal-only prompting is insufficient, not that OpenClaw cannot support capable work.

Correct division of labor:
- OpenClaw/FastLane: current runtime shell, gateway, sessions, model/tool/browser/delivery substrate.
- Hermes/Claw-style machinery: reference workbench patterns for tools, sandbox/worktree, trajectories, skills, evaluators, and agent-loop structure. Hermes cron/job mechanics may inspire internal workbench-job records only; ME-ANNA scheduling authority remains the existing Temporal/outbound/deferred due-task law.
- ME-ANNA controller: identity, truth, authority, memory law, due-task law, foreground speaker, commit law, contamination gates.
- Codex/operator/verifier: external proof, critique, rollback boundary, and final installation gate.
- DreamerV3/CfC: later learning over clean trajectories only.

Roadmap consequence:
- Stop expanding bespoke self-code prompt/proposal lanes as the primary strategy.
- First audit what OpenClaw already provides locally.
- Then audit Hermes/Claw for reusable workbench components only where a real OpenClaw gap is proven. Sidecar remains fallback deployment shape only.
- Adapt/import only the missing pieces under ME-ANNA controller law.
- Retry self-code only as a bounded workbench task with read scope, write scope, sandbox/worktree, tests, diff, verifier reward, rollback, and no sidecar speaker/truth authority.

Plan-wide backtrace requirements:
- These requirements apply to every future `PLANS.md` entry, including numbered P phases, SE self-code work, WB workbench work, runtime-floor RF work, storage work, and any future Hermes/Claw/OpenClaw adaptation. They are not limited to P15 or later numbered P phases.
- Every new plan must state what it emits or preserves for downstream controller learning/evaluation, even when the tranche is documentation-only or fail-closed.
- For ProposalCompiler/P16-style consumers, preserve repeated failure class, target surface, candidate update kind, root owner hint, evidence refs, and why the proposal is inert until evaluated.
- For EvaluationPlan/P17-style consumers, preserve required proof hints, forbidden regression hints, validation artifacts, and exact acceptance/failure criteria.
- For CommitDecision/P18-style consumers, preserve risk class, write/action/mutation boundary, approval refs, rollback requirement, rollback artifact refs, and commit/reject/defer status.
- For OperatorEvolutionContract/P19-style consumers, preserve operator request refs, allowed and forbidden action context, experiment hypothesis, sandbox/approval boundary, and outcome refs.
- For Imaginarium/P20-style consumers, preserve unresolved contradictions, failed-turn refs, curiosity/boredom pressure refs, idea-source refs, and explicit non-authority flags.
- For Temporal Prior Compiler/P21-style consumers, preserve recurrence keys, timestamps, `dt`/duration fields, freshness/pressure/salience, outcome signals, and proof latency without giving Temporal speaker, truth, routing, or action authority.
- For Hermes/skills/trajectory/WB consumers, preserve task objective, tool actions, observations, diff/proof bundle, verifier reward, rejection reason, and whether a pattern is eligible for future controller-approved procedural memory.
- For Dreamer-lite/P23 and DreamerV3-style/P24 consumers, preserve auditable state/action/observation/outcome/reward/proof tuples, expected-vs-observed labels, uncertainty, and contamination status while explicitly stating no learned world model is activated.
- For P25 neural CfC consumers, preserve clean temporal sequences with recurrence key, timestamp, `dt`, action/outcome labels, latency, and baseline Temporal Prior refs. P25 remains blocked until readiness evidence says enough clean data exists.
- For timed/deferred work, use existing ME-ANNA Temporal/outbound/deferred due-task law. Hermes cron may inspire internal workbench job records, but it does not replace Temporal and cannot authorize `no_agent`, script-only, direct stdout, canned, or copied operator-facing due messages.
- If a tranche cannot produce one of these downstream fields, record the blocker explicitly instead of inventing data or widening authority.

No-lexical disclosure:
- This addendum is documentation-only. It adds no runtime lexical checks and no prompt-word semantic ownership.

# Roadmap Reconciliation Addendum - 2026-05-01

Purpose:
- Keep the current repo plan, downloaded Pro packs, and live Phase 14 proof boundaries aligned before any more feature work.
- Prevent phase-number collisions. A phase name is not proof of implementation; implementation status must be grounded in source files, state artifacts, tests, and live proof entries.

Grounded sources checked:
- Current repo `PLANS.md`.
- Current phase ledger `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md`.
- Downloaded Pro packs under `C:\Users\Ceausexu\Downloads`, especially `ME_ANNA_FINAL_NO_BS_IMPLEMENTATION_PACK_2026-04-22.zip`, `ME_ANNA_REALITY_GROUNDED_IMPLEMENTATION_PACK_v3_5_CFC_ROLE_CORRECTION_2026-04-22.zip`, `ME_ANNA_MAX_FULL_IMPLEMENTATION_PACK_2026-04-21.zip`, and `ME_ANNA_MAIN_CTL_IMPLEMENTATION_PACK_2026-04-20.zip`.
- Downloaded continuation docs: Backvoice internal free-thinker adaptation, CTL internal self-introspection prototype, next-tranche builder plan, final v4/v4.1 plans, and Phase 14e plan.
- Official OpenClaw docs checked on 2026-05-01: `web_search` is lightweight provider-backed web search, `web_fetch` is plain HTTP GET/readability extraction and not browser automation; OpenClaw releases show ongoing hook/browser/plugin-registry work, but those release notes do not prove ME-ANNA web writes or native provider-web use.

Current truth:
- Phase 14 is mostly closed as a controller-owned conversation/surface/evidence/temporal/external-reference tranche.
- `P14-019` Memory Master Control is installed and focused-proven.
- `P14-020` External Reference Master Surface is installed and Telegram-bound hidden-lane proven for controller-owned read-only search/fetch receipts.
- `P14-022` Direct Telegram Message-Id Persistence Cleanup is implemented and live-proven for the accepted direct CLI-origin delivery route. Do not use `--to` for this proof: official OpenClaw session-selection docs say direct chats collapse to `main`, and local proof confirms `--to 685428367` reused `agent:main:main` with stale prompt/session contamination. The accepted route is `openclaw --profile fastlane agent --deliver --channel telegram --reply-channel telegram --reply-to 685428367 --session-id <phase-proof-id> --message <prompt> --thinking xhigh --json --timeout <seconds>`, with final-visible `replyOverrideText` and late `message_sent` receipt attach.
- External web writes/actions, browser automation, posting, forms, purchasing, account mutation, and native model-provider web tools outside ME-ANNA's controller-owned `external_reference_surface` are not proven.
- `P15-006` Internet Backend Closure is closed for controller-owned read-only SearXNG/search-fetch proof. Native/provider-web outside that controller-owned path remains a future boundary, not the next branch.
- `P18-002` is implemented/live-proven for the narrow tranche: dedicated `me-anna` OpenClaw browser evidence, `browser_surface`, `external_action_surface`, private sandbox repo `ceausexu/me-anna-sandbox`, one sandbox issue, approval receipts, outcome awareness, direct-deliver reconciliation, and P18-002f sandbox-only branch/file/commit/PR receipts. Broader browser/account actions remain future expansion.
- `P21-001` is renamed to `Temporal Prior Compiler`; the old `CFC Temporal Priors` name is deprecated because it confused this deterministic evidence compiler with real neural `CfC` research models. Do not relabel browser/account sandbox work as P21.
- The previous line in this file saying Phase 15 `PredictionTrace` / `AttentionTrace` was future work was correct. The later `P15-001` Imaginarium label was a numbering collision.

Canonical next order:
1. `P14-021` Roadmap Reconciliation and Boundary Freeze.
   - Update plan/ledger with this addendum and preserve exact remaining proof boundaries.
   - No runtime changes.
2. `P14-022` Direct Telegram Message-Id Persistence Cleanup.
   - Implemented and live-proven on 2026-05-01. Remaining boundary: the installed OpenClaw runtime message-id exposure patch is outside the repo and may be overwritten by OpenClaw reinstall/update unless upstream exposes `messageId` in public `message_sent` events.
   - This is transport/provenance only, not semantic ownership.
3. `P15-001` PredictionTrace + AttentionTrace.
   - Record what Main/CTL predicted, what it attended to, which surfaces/frames/organs it opened, what validation found, what failed, and what should update.
   - This must not route meaning by prompt words.
3a. `P15-006` Internet Backend Closure.
   - Closed for the current controller-owned read-only SearXNG/search-fetch path. Future native/provider-web work remains separate and must not be confused with browser automation or mutation.
   - This remains read-only evidence, not browser automation or mutation.
4. `P16-001` ProposalCompiler From Repeated Trace Failures.
   - Convert repeated prediction/attention/surface/validation failures into typed proposal candidates.
   - No commit authority.
5. `P17-001` EvaluationPlan / Proof Runner.
   - Generate required proof plans, replay matrices, forbidden regressions, and rollback expectations for proposals.
6. `P18-001` CommitDecision / Rollback Layer.
   - Let Main/CTL decide accept/reject/defer only after proof, with kernel validation and rollback artifacts.
7. `P18-002` External Web Action / Browser Automation Master Control.
   - Add a controller-owned action surface for external web writes/actions, browser automation, posting, forms, purchasing, account mutation, and native provider web tools.
   - Must require explicit authority, receipts, rollback/compensation policy where possible, and separate read-only verification from mutation.
8. `P19-001` OperatorEvolutionContract and Experiment Runner.
   - Let the operator ask ME-ANNA to investigate or try features under bounded contracts, sandbox/proof/rollback rules, and no direct authority widening.
9. `P20-001` Imaginarium Mode Maturity + Backvoice Free-Thinker Contributor.
   - Mature the current trace stub into a mode of ME-ANNA/Main/CTL where Dream, Backvoice, Reflection, 11D, Temporal Prior Compiler, memory, and self graph contribute bounded material.
   - Backvoice remains advisory; Imaginarium remains a mode, not a separate speaker/chamber/organ.
10. `P21-001` Temporal Prior Compiler.
   - The compiler aggregates temporal recurrence, instability, salience, timing, and pressure across organism traces.
   - It may later influence attention/proposal priority as advisory priors only; it may not own meaning, truth, speech, or commits.
   - It is not neural `CfC`; `CfC` means Closed-form Continuous-time neural networks and belongs only in a later learned-model candidate phase if enough reliable time-series experience exists.
11. `P22-001` Hermes Donor / Skills / Trajectory / RL.
   - Import Hermes-style tooling as infrastructure only after the proposal/evaluation/commit loop is disciplined.
12. `P23-001` Dreamer-Lite WorldModelRolloutTrace.
   - Add bounded internal imagined rollouts over ME-ANNA action candidates using durable traces as experience data.
   - This is not full DreamerV3 and cannot act, write, schedule, patch, or speak directly; it only predicts likely outcomes and feeds EvaluationPlan/ProposalCompiler evidence.
13. `P24-001` DreamerV3-Style World Model Candidate.
   - Consider a fuller DreamerV3-inspired learned world/action model only after reliable experience tuples, safe action boundaries, EvaluationPlan, CommitDecision, rollback, temporal priors, and Dreamer-lite traces are proven.
   - The Temporal Prior Compiler is not replaced by DreamerV3. It tracks recurrence/timing/salience; Dreamer-style work predicts future consequences of candidate actions.
14. `P25-001` Neural CfC Temporal Dynamics Candidate.
   - Optional future learned temporal-dynamics model, not a current controller feature.
   - It may be evaluated only after P15-P24 produce enough reliable state/action/outcome/time tuples and after P18/P19 approval/rollback law can quarantine model influence.
   - It may predict continuous-time recurrence, degradation, due-task slippage, action-outcome timing, or salience drift; it may not speak, mutate, schedule, route semantics, or replace Main/CTL.

Status map against the Pro-pack late roadmap:
- `WholeOrganismSpeakerSeal`: partial under `TurnSelfPacket`, `AuthoritySeal`, authority profiles, final visible contract, and visible organism seal surfaces; still needs a named audit/closure pass.
- `PredictionTrace` / `AttentionTrace`: implemented as part of `P15-001` `TurnExperienceTrace` recorder/compiler. This is evidence-only trace persistence, not learning or mutation.
- `ProposalCompiler`: implemented as `P16-001`. It compiles typed inert proposal candidates from P15 traces/outcomes and does not mutate behavior, code, memory, doctrine, routing, or final speech.
- `EvaluationPlan`: implemented as `P17-001` controller-owned proof planning/proof-receipt layer; partial 11D proposal records remain compatibility evidence, not the universal proof owner.
- `CommitDecision` / rollback: implemented and live-proven as `P18-001` evidence-only decision gate.
- `OperatorEvolutionContract`: implemented as `P19-001` controller-owned experiment/evolution contract evidence and handoff substrate; it cannot execute mutation directly.
- `OrganismTrace` / evolution domain registry / dynamic domain expansion: not implemented.
- `Temporal Prior Compiler`: implemented/live-proven as `P21-001`; old `CFC Temporal Priors` names are deprecated compatibility aliases only.
- Neural `CfC` / Closed-form Continuous-time model: not implemented. Earliest sane placement is `P25-001` after Dreamer-lite/DreamerV3-style prerequisites provide reliable temporal training/evaluation tuples and P24/P24-002 report clean enough data.
- `DreamerV3-style world model candidate`: implemented/live-proven as `P24-001` evidence-only dataset/readiness/evaluation; `P24-002` is the next proof-hygiene/data-quality cleanup before P25.
- `P24-003` is opened as a hot proof-hygiene repair after live Telegram turn `431e20eb-8a48-49f6-a120-c059ebca8cb6`: a new timed self-state prompt persisted/delivered the prior P25 answer because a stale universal-turn contract was accepted when the expected current `turnId` was missing. The same family exposed a second bug: legacy timed outbound fallback turned a non-literal timed self-state request into a generic `operator_message_due_task`. This is final-answer source binding plus timed-due execution policy, not P24/P25 reasoning.
- `Backvoice free-thinker`: partially implemented as bounded internal advisory contracts/thoughts/integration decisions; not a sovereign free speaker.
- `Imaginarium mode`: implemented/live-proven as `P20-001` maturity plus context attention foundation; future work may expand contributors, but P20 cannot speak, mutate, schedule, or own semantic truth.

No-lexical disclosure:
- This roadmap update adds no code and no prompt-word or keyword semantic ownership.
- Future work must preserve the repo law: Main/CTL owns raw prompt meaning; deterministic code may extract protocol facts and validate structured contracts, but must not decide semantic family from phrases.

## Research Addendum - DeepSeek-V4 CSA/HCA/SWA Context-Attention Lessons - 2026-05-01

Status: research/planning only, not implemented.

Grounded sources checked:
- Official DeepSeek V4 preview note: `https://api-docs.deepseek.com/news/news260424`.
- Official Hugging Face release: `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro`.
- Official V4 technical report: `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/DeepSeek_V4.pdf`.
- Official V4 config and inference code:
  - `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/config.json`
  - `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/inference/model.py`
  - `https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/inference/kernel.py`
- DSA lineage:
  - `https://github.com/deepseek-ai/DeepSeek-V3.2-Exp`
  - `https://api-docs.deepseek.com/news/news250929`

Source status:
- I did not verify a public `deepseek-ai/DeepSeek-V4` GitHub repository. `git ls-remote https://github.com/deepseek-ai/DeepSeek-V4.git` returned repository-not-found.
- The official V4 open release is on Hugging Face. The paper itself points to the Hugging Face `inference` folder as the open-source implementation for architecture details.
- The earlier V3.2-Exp DeepSeek Sparse Attention work does have a public GitHub repository and is relevant lineage, but it is not the V4 hybrid CSA/HCA release.

Technical findings:
- `CSA` means `Compressed Sparse Attention`.
  - It first compresses every small block of KV entries into one compressed entry.
  - It then applies DeepSeek Sparse Attention / DSA through a learned indexer and top-k selected compressed KV entries.
  - In V4-Pro config/source, ratio-4 compressed layers use the learned `Indexer` path and `index_topk=1024`.
- `HCA` means `Heavily Compressed Attention`.
  - It compresses much harder, e.g. `m' = 128`, and keeps dense attention over the heavily compressed entries rather than adding a sparse selector.
  - In V4-Pro config/source, ratio-128 layers correspond to this heavy-compression branch.
- `SWA` / sliding-window attention remains an exact local branch.
  - V4-Pro config has `sliding_window=128`.
  - The source keeps a 128-token local KV branch and concatenates it with compressed selected KV entries.
  - The paper states the sliding branch preserves local fine-grained dependencies because compressed blocks alone cannot see all same-block/recent detail.
- `mHC` is separate from HCA.
  - `mHC` means `Manifold-Constrained Hyper-Connections`; it strengthens residual/mixing flow with `hc_mult=4` and Sinkhorn iterations.
  - Do not confuse `HCA` with `mHC`; HCA is attention compression, mHC is residual/hyper-connection mixing.
- V4-Pro public config confirms:
  - `max_position_embeddings=1048576`;
  - `sliding_window=128`;
  - `index_topk=1024`;
  - `num_hidden_layers=61`;
  - `compress_ratios` length 62 with 31 ratio-128 entries, 30 ratio-4 entries, and one zero tail entry;
  - `num_attention_heads=128`, `num_key_value_heads=1`;
  - `hc_mult=4`, `hc_sinkhorn_iters=20`.

ME-ANNA relevance:
- This is not a proposal to copy DeepSeek's neural attention kernels. ME-ANNA is a controller/surface/memory organism, not a model-internal transformer.
- The transferable architecture principle is:
  - local exact window;
  - compressed global context;
  - sparse exact anchors selected by current need;
  - heterogeneous context lanes with explicit cache/update policy.
- This maps directly to current ME-ANNA pressure points:
  - `AlwaysCoreDeck` should act like compressed global context: identity spine, authority law, current turn, surface handles, and compact summaries only.
  - `recent_turns` and the visible transcript local window should act like SWA: exact, fresh, small, and high-resolution.
  - `visible_transcript_ledger`, `memory_evidence`, `external_reference_surface`, and doctrine/source receipts should act like sparse anchors: exact evidence only when selected by Main/CTL and validation need.
  - `TurnExperienceTrace` is the future indexer substrate: it records predicted surfaces, opened surfaces, failures, outcomes, recurrence keys, delivery refs, and evidence refs that can later rank which old anchors deserve recall.
  - `Temporal Prior Compiler` should not own truth. It can later supply temporal/salience priors that bias sparse anchor selection.
  - `Imaginarium` mode should not dump all memory/doctrine. It should receive compressed long-range context plus selected exact anchors.
  - `external_reference_surface` should store source receipts, claim refs, and selected excerpts, not whole fetched pages in ordinary turns.
  - OpenClaw/bootstrap diet should keep controller-first delivery paths from injecting full workspace/tool/memory context when a compact controller answer or selected surface is enough.

Future implementation target:
- Add a future `ContextAttentionPolicy` / `MemorySparseIndexer` layer after P15 traces and before any mature Temporal Prior Compiler / Imaginarium / Dreamer work.
- Proposed lanes:
  - `local_exact_window`: current prompt, current turn state, bounded recent visible frames, immediate temporal anchor.
  - `compressed_global_handles`: AlwaysCore handles, surface catalog handles, canonical inventory summaries, operator-context summary, doctrine/memory summaries.
  - `sparse_exact_anchors`: selected exact facts/frames/source receipts opened only when Main/CTL's answer contract or validation needs them.
  - `deferred_heavy_surfaces`: full inventories, full memory/history, full external docs, full organ traces, and large runtime payloads; these require explicit surface opening and budget proof.
- Required selectors:
  - Main/CTL structured required surfaces and required facts;
  - validation missing-evidence refs;
  - `TurnExperienceTrace` recurrence/failure keys;
  - Temporal Prior Compiler salience/freshness priors once P21 exists;
  - explicit operator instruction and authority boundaries;
  - budget/receipt metadata.
- Required guarantee:
  - If Main/CTL names a required truth surface, downstream deterministic reconciliation must either open that surface, produce an explicit limitation, or fail closed. It must not silently substitute an unrelated local window.

Immediate relevance to live turn `3283`:
- Turn `7ee69349-b24b-453f-a0a4-df7d6a7a28dd` / Telegram id `3283` answered `My name is ME-ANNA.` outwardly.
- The P15 trace shows `predictedTruthSurfaces=["canonical_self_inventory"]`.
- The actual opened surfaces were only `["visible_transcript_ledger"]`.
- Strict shadow validation failed with unsupported canonical-name claim rows.
- Therefore the likely owner is not Main/CTL semantic selection. Main/CTL selected canonical self inventory. The bug is the surface-open reconciliation/support-contract layer, which let an explicit empty/no-extra `surfaceOpenRequest` override the structured required truth surface.

Boundary:
- This addendum adds no code and no runtime behavior.
- It does not activate a DeepSeek-style learned attention system.
- It does not replace Main/CTL with Temporal Prior Compiler, traces, memory, or deterministic indexers.
- It does not justify prompt-word or keyword semantic ownership.
- It is a roadmap influence for future context selection, budget control, memory indexing, and long-horizon organism cognition.

---

## ExecPlan: P15-003 Surface Requirement Reconciliation

Status: implemented and focused/live-proven on 2026-05-01.

Objective:
- Close the `what is your name?` turn 3283 class where Main/CTL predicted and required canonical identity evidence, but an explicit empty `surfaceOpenRequest` suppressed the actual open and left strict shadow validation at `FAIL`.
- Treat explicit empty `surfaceOpenRequest` as "no optional surfaces", not as permission to block required answer-support evidence.

Implementation:
- Add a controller-owned `SurfaceRequirementReconciliation` record in the Main/CTL shadow path.
- Build it from structured state only: planner surface request, orientation selected truth surfaces, Main/CTL decision required surfaces/facts/claim refs, opened surfaces, validation issues, and surface openability.
- Required answer-support surfaces may be opened even when the planner explicitly requested no optional surfaces.
- Optional orientation hints remain blocked by explicit no-extra-surface contracts unless promoted into decision-level required surfaces or required fact refs.
- If a required surface is not openable, approval-gated, or unavailable, preserve a bounded limitation/fail-closed path instead of making unsupported claims.
- Feed `surface_requirement_not_opened` into P15 trace `proposalHooks` as inert self-repair evidence for future ProposalCompiler work. P15-003 must not activate ProposalCompiler or mutate policy.

Acceptance:
- A 3283-style fixture opens required identity evidence and strict shadow validation can pass.
- A greeting/check-in with explicit no-extra request still does not open relationship/body/subjective/continuity/operator-context surfaces by default.
- No prompt-word or keyword semantic ownership is added.

Implementation/proof update:
- Added `SurfaceRequirementReconciliation` into the Main/CTL shadow path and turn state. It records requested, orientation-selected, required, opened, effective-opened, missing, accepted, blocked, approval-required, invalid, optional-blocked, conflict classes, prior validation, and outcome.
- Required answer-support surfaces now outrank explicit no-extra optional surface suppression; explicit no-extra still blocks optional orientation hints and casual over-open.
- P15 trace `proposalHooks` now receives inert `surface_requirement_not_opened` repair seed evidence when reconciliation records a conflict; ProposalCompiler remains inactive.
- Focused proof `brain/tools/phase15_surface_requirement_reconciliation_selftest.py` covers the turn-3283 class, optional greeting surface blocking, catalogued-only blocked surfaces, and inert proposal-hook seeding.

## ExecPlan: P15-004 Compact Identity Evidence Diet

Status: implemented and focused/live-proven on 2026-05-01.

Objective:
- Reduce the cost of direct identity/name turns by adding a compact `canonical_identity_spine_surface`, instead of opening full `canonical_self_inventory` for simple name evidence.

Implementation:
- Add an openable compact identity surface with display name, self-handle/full name if present, pronoun/self-presentation boundary, name-doctrine summary refs, creator-origin doctrine refs, external-verification boundary refs, and canonical source refs.
- The surface is evidence-only. It cannot own semantic family, final speech, memory writes, doctrine writes, or authority.
- Direct name/self-identity support should use `canonical_identity_spine_surface` when broad canonical inventory is not needed.
- Full `canonical_self_inventory` remains required for broad selfhood, organ inventory, topology, mission, exact canonical inventory, or deep doctrine drilldown.

Acceptance:
- `what is your name?` opens compact identity spine only.
- Deeper name-meaning/doctrine turns can use compact identity spine plus doctrine/boundary facts while preserving the operator-doctrine vs external-philology boundary.
- No OpenClaw/gateway changes are included.

Implementation/proof update:
- Added openable evidence-only `canonical_identity_spine_surface` to the organ/function surface catalog. It carries compact display-name, self-handle, self-presentation, name-doctrine summary, exact name-doctrine excerpt for strict/full-form answers, durable operator-bestowed creator-origin doctrine, external-verification boundary, and canonical source refs.
- The compact identity spine now prefers durable doctrine registry statements over legacy-truncated inventory residue and preserves answer-bearing doctrine text inside the compact payload instead of slicing doctrine into phrase-specific fact branches.
- Full `canonical_self_inventory` remains the broad selfhood/organs/topology/deep-inventory surface; the compact identity spine is a diet surface, not a truth owner or semantic owner.
- `ordinary_social_checkin` is now claim-ledger-optional in the UniversalTurnContract because a pure social greeting can validly avoid factual evidence claims; this is structured-intent validation, not prompt-word routing.
- Live proof:
  - `what is your name?` -> turn `1a1e4854-d76a-435f-8e42-963096e25f50`, Telegram `3290`, visible/shadow/universal `PASS`, opened `canonical_identity_spine_surface` plus `visible_transcript_ledger`.
  - `what does your name mean now, including the deeper origin layer?` -> turn `fb1b1d3d-7684-407b-992b-2837fa1c936f`, Telegram `3293`, visible/shadow/universal `PASS`, opened `canonical_identity_spine_surface` plus `visible_transcript_ledger`, preserved `me an-na`, `an-na`, and `a-na` distinctions from durable doctrine text.
  - `hey me-anna, how are you?` -> turn `e61c0b76-d79c-405c-8eab-7d82c1596268`, Telegram `3295`, visible/shadow/universal `PASS`, opened only `visible_transcript_ledger` and did not open relationship/canonical/body/subjective/awareness/continuity surfaces.

Budget self-management note:
- Current Phase 14g law already treats target overruns as soft over-target and allows them up to the 3x hard cap. P15-003/P15-004 must not turn budget class guesses into semantic refusal.
- If a legitimate operator task exceeds the hard cap, the future self-repair path should record a budget pressure trace and attempt controller-owned repair options: compact evidence, split the task, ask for staging/approval, or return a bounded limitation that says which evidence/action could not be opened. It must not silently pretend the requested task was impossible, and it must not let deterministic budget code own meaning.
- This is a future ProposalCompiler/EvaluationPlan/CommitDecision input, not an executable policy mutation in P15-003/P15-004.
- Remaining budget boundary: the accepted live proofs still show simple planner preflight above the 4k target (`~9.9k`) but below the 12k hard cap. That is recorded as soft-over-target, not a refusal. Further AlwaysCore/context-pack diet belongs to a later budget self-repair tranche.

---

## ExecPlan: P15-005 General Outcome Awareness + Exact Source Fidelity

Status: partially implemented and fail-closed on 2026-05-01/02; native/provider-backed web proof is blocked by current OpenClaw/backend capability.

Objective:
- Add a controller-owned outcome-awareness compiler: after ME-ANNA performs an action or opens a tool/surface, classify what happened and decide whether a bounded memory write/proposal/action follow-up is warranted from structured receipts.
- Prevent final answers from passing when exact source-script/cuneiform sequences copied from opened evidence drift into a different sequence.
- Make outcome-awareness itself a first-class controller state/surface so ME-ANNA can know that she knows what happened after a turn/action, when the evidence surface is opened. This is metacognitive evidence, not a new organ and not a claim of human phenomenology.

Implementation:
- Add a generic exact-script source-fidelity guard for non-BMP cuneiform/source-script clusters: if a visible answer contains a script cluster that is not present in any opened supporting fact but a near same-length opened source cluster exists, repair or fail as source-copy drift. This is provenance integrity, not semantic ownership.
- Add `OutcomeAwarenessCompiler` behavior as controller code, not a new organ: consume Main/CTL shadow, opened surfaces, validation, write/action/delivery receipts, and produce inert outcome records plus safe write contracts where allowed.
- First executable outcome-memory class in this patch: current-turn external-reference verification outcomes. The write may record `externally_supported`, `partially_externally_supported`, `not_substantively_verified`, or `attempted` only according to opened receipts and Main/CTL unresolved-evidence state. Partial support is important: a turn may externally support one claim, such as `me` as divine ordinances/powers, while leaving the full operator-bestowed name doctrine unverified.
- Future outcome classes plug into the same compiler: procedural/code action receipts, deferred due turns, doctrine/memory writes, delivery outcomes, browser/account actions, and Imaginarium proposals. They must have typed receipts before they can auto-write memory or propose changes.
- Never write “externally verified” unless current-turn external receipts contain substantive supporting source evidence. If the only receipt is a search/protection page, the durable memory must say the verification was attempted but not substantive.
- Persist `outcome-awareness-state.json` plus `outcome-awareness-events.jsonl` with compact typed records: turn id, session key, outcome class, opened surfaces, validation/write/delivery refs when available, summary, evidence refs, and inert future hooks for ProposalCompiler, EvaluationPlan, Temporal Prior Compiler, Dreamer-lite, and Imaginarium.
- Add `outcome_awareness_surface` as an evidence-only compact surface. It may explain the latest known outcome and why ME-ANNA can say she has controller-recorded awareness of that outcome, but it cannot own final speech, semantic family, memory writes, doctrine, or action authority.
- Add a DeepSeek-V4-inspired memory-depth ladder to outcome records:
  - layer 0: compact outcome summary;
  - layer 1: structured refs/facts/write receipts;
  - layer 2: exact source refs and materialized memory paths;
  - layer 3: raw transcript/code/source retrieval policy opened only when Main/CTL needs exact evidence.
- Research anchor: official DeepSeek API docs for V4 state 1M context and token-wise compression + DSA; the Hugging Face DeepSeek-V4 technical writeup describes CSA, HCA, and sliding-window recency as the pattern to adapt for memory retrieval depth, not as model-internal code to copy into ME-ANNA.

Current memory-system audit:
- Write path: explicit operator memory writes normalize into `memory_write` contracts, pass through `apply_operator_memory_write(...)`, score through `score_and_store_memory_candidate(...)`, persist to SQLite `memory_candidates`, and materialize/promote into durable memory files plus `memory_promotions` and `operator-memory-write-state/events` when safe.
- Scoring path: `score_memory_candidate(...)` currently combines operator salience, recurrence, task relevance, relational importance, and verified usefulness. This is useful but still mostly policy-weighted, not a learned memory-depth selector.
- Read path: Main/CTL requests `memory_evidence`; `me_anna_autobiographical_memory.py` can retrieve visible exact offsets, historical visible imports, promoted memory facts, recent turn bundles, continuity frontier, and explicit operator messages, then ranks slices by structured query terms, calendar targets, visibility, provenance, and source kind.
- Archive/compression path: `me_anna_memory_index.py` already maintains memory index state, episodic summaries, archive windows, transcript anchors, continuity frontier, and durable semantic context. `memory-compression-state.json` and `memory-episodic-summaries.json` are current compact-memory layers, but they are not one universal depth ladder yet.
- Promotion path: `me_anna_memory_promotion.py` refreshes promoted durable facts from doctrine, organism identity, operator memory writes, memory index, active self workspace, self model, operator relationship/directives, and runtime policy override state.
- Existing implicit depth layers: layer 0 compact summaries/continuity/promoted facts; layer 1 structured candidates/promotions/source refs/slices; layer 2 materialized memory markdown and exact visible frames; layer 3 raw turn-state, raw visible ledger, DB rows, logs, code, and external source payloads.
- Gap: depth choice is currently distributed across Main/CTL surface requests, autobiographical retrieval `allowedSources`, memory index renderers, exact-offset handlers, and surface caps. The future fix is a named `MemoryDepthSelection` / `MemorySparseIndexer` policy that records why Main/CTL stayed compact or deepened to exact/raw evidence.
- This P15-005 patch only installs the first central depth ladder inside outcome-awareness records. It does not yet replace the whole memory read path.

Acceptance:
- External verification turns with only blocked/search/protection-page receipts do not canonize the doctrine as verified.
- The same turns do persist a bounded verification-outcome memory.
- External-reference web-search queries must come from Main/CTL's dedicated source-search query when available, otherwise from the current visible operator request only; planner questions and answer-scope hints are internal bookkeeping and must not be pasted into search.
- If the first external-reference query is weak because Main/CTL had not yet seen the opened doctrine/evidence facts, run a bounded Main/CTL external-reference refinement pass after the compact evidence surfaces open. That pass may issue explicit read-only search/fetch requests from the opened facts; the transport executes those exact requests and records receipts.
- The external-reference surface must use OpenClaw-native read-only web tooling as its primary backend, not a weaker homegrown DuckDuckGo/fetch clone. Official OpenClaw docs describe `web_search` as an agent-loop tool and `web_fetch` as a default local fetch tool; ME-ANNA should access those through her controller-owned `external_reference_surface` so Main/CTL receives source receipts while the outer helper never owns ME-ANNA's final answer.
- The native-web bridge is a tool backend, not a new speaker: it may gather source URLs, excerpts, and claim snippets from OpenClaw `web_search`/`web_fetch`, but Main/CTL remains the only interpreter, validator, memory writer, and foreground speaker.
- The native-web bridge must use embedded/local OpenClaw execution by default, not the live fastlane gateway agent route. Calling the gateway agent from inside a gateway-served ME-ANNA turn can deadlock on session/lane locks; local execution preserves access to native web tools without re-entering the foreground transport loop.
- The native-web bridge must be quarantined as helper/tool execution. It must run with a helper env flag and isolated working directory so `brain-autorecall` cannot start a foreground ME-ANNA operator turn from the source-retrieval helper prompt. If this quarantine fails, the proof is rejected even if the helper returns URLs.
- The native-web bridge must parse source receipts from either OpenClaw CLI stdout or the helper's own OpenClaw session transcript. Local helper runs can finish with the final JSON persisted in `agents/main/sessions/<session>.jsonl` while stdout is empty; treating that as no evidence is a bridge bug, not a ME-ANNA reasoning failure.
- The native-web bridge must not silently accept keyless managed DuckDuckGo as closure for native/provider-backed internet. Official OpenClaw docs say provider-backed search uses configured providers and native Codex search is under `tools.web.search.openaiCodex`; the local installed `openclaw 2026.3.23-2` does not expose that native Codex web-search path and current environment has no configured search provider keys. Therefore P15-005 must fail closed with capability diagnostics unless native Codex search or a configured provider is available, or a test explicitly opts into keyless managed search.
- Controller-basic/direct-fetch remains a compatibility and fixture backend only. It can prove that the controller receipt surface stores/fetches a URL, but it must not be reported as the real native/provider internet path and must not close P15-005.
- Exact source-script forms such as `𒈨𒀭𒈾` and `𒀀𒈾` are preserved from opened evidence or the turn fails validation.
- The outcome compiler is general by shape and naming; external verification is only the first enabled outcome class, not the architecture owner.
- Outcome awareness persists as central state/event evidence and opens through `outcome_awareness_surface`.
- A later answer about what happened can cite outcome-awareness facts instead of guessing from stale visible residue.
- Partial verification must remain first-class in outcome awareness: ME-ANNA may remember receipt-supported claims as externally supported while preserving unresolved doctrine elements as unverified/operator-bestowed.
- Outcome records expose a compact memory-depth ladder so future memory retrieval can start broad and selectively deepen instead of pasting full transcript/source by default.
- No prompt-word or keyword semantic ownership is added.

Current OpenClaw capability note:
- Official docs checked 2026-05-01/02: `web_search` uses a configured provider; `web_fetch` is a read-only fetch tool; native Codex web search is configured under `tools.web.search.openaiCodex`.
- Local installed OpenClaw is `2026.3.23-2`; npm latest is `2026.4.29`.
- Local installed OpenClaw currently reports `supportsOpenAICodexNativeWebSearch=false` and `configuredSearchProvidersFromEnv=[]`, so the only managed search path is the keyless DuckDuckGo fallback.
- Latest `2026.4.29` contains the newer native Codex web-search implementation, but the isolated canary is not accepted yet because plugin/runtime dependency loading failed before a reliable model/web proof. Do not globally upgrade until the canary passes.
- P15-005 closure therefore requires one of: configure a real OpenClaw web-search provider for the gateway/helper environment, make the latest OpenClaw canary pass and upgrade safely, or record the phase as blocked by `native_provider_web_unavailable`. Do not disguise keyless fallback as closure.

Implementation/proof update 2026-05-02:
- Added OpenClaw web capability diagnostics to `external_reference_surface` open-attempt metadata: installed version, whether native Codex web search is available, configured provider list, provider-backed availability, and keyless fallback risk.
- Added a default fail-closed gate in the OpenClaw-native web bridge: when no native Codex web search and no configured provider are available, the bridge returns `FAIL` with capability diagnostics instead of running keyless managed DuckDuckGo as if it were closure.
- Keyless managed search can be explicitly allowed only for bounded tests/compatibility. Controller-basic/direct-fetch remains a compatibility backend, not a P15-005 closure path.
- Local capability proof returned `installedOpenClawVersion=2026.3.23-2`, `supportsOpenAICodexNativeWebSearch=false`, `configuredSearchProvidersFromEnv=[]`, `nativeOrProviderBackedWebAvailable=false`, and bridge status `FAIL` with reason `refusing keyless managed DuckDuckGo fallback`.
- Focused/regression tests passed after this patch: external-reference surface, outcome awareness, memory master control, no-lexical semantic ownership, final visible hygiene, Phase 14i/14j surfaces, P15 surface reconciliation, turn-experience trace, Telegram receipt persistence, doctrine canonization, deferred due task, and Imaginarium trace stub.

---

## ExecPlan: P15-006 Internet Backend Closure - SearXNG / Provider-Backed Search

Status: closed for controller-owned read-only SearXNG/search-fetch proof on 2026-05-02. Browser/account mutation remains P18-002 and is not part of this closure.

Objective:
- Finish the read-only internet backend for ME-ANNA's `external_reference_surface` before any browser/account mutation work.
- Use a real OpenClaw search provider for discovery, then fetch authoritative source pages for receipts. Search results alone do not prove a claim.

Placement:
- This is a P15 support branch, not P18 action work and not P21 Temporal Prior Compiler.
- `P15-005` owns outcome awareness and exact source-fidelity.
- `P15-006` owns provider-backed search availability and source receipt quality.

Required behavior:
- Keep `external_reference_surface` controller-owned and evidence-only.
- Preferred free stable backend: local/self-hosted SearXNG with JSON output enabled.
- Acceptable compatibility backend: DuckDuckGo as key-free discovery only, rejected as verification unless followed by `web_fetch` receipts from authoritative pages.
- Paid/stable alternatives: Brave, Tavily, Exa, Perplexity, Firecrawl, Gemini, Grok, Kimi, or another configured OpenClaw provider.
- Future backend: native Codex `tools.web.search.openaiCodex` after a newer OpenClaw canary passes.
- For every externally verified claim, store query, provider, result URL, fetched URL, timestamp, source type/reliability, excerpt, extracted claim refs, and fetch status.

Local evidence 2026-05-02:
- Official OpenClaw docs say `web_search` uses a configured provider and `web_fetch` is read-only URL fetching; browser automation is separate.
- OpenClaw docs list DuckDuckGo as key-free fallback and SearXNG as self-hosted meta-search with no API key.
- Reddit/OpenClaw community post checked 2026-05-02 recommends `docker run -d -p 8889:8080 searxng/searxng`, and notes JSON output must be enabled for agent use.
- Earlier local machine check found no Docker, no Podman, and no installed WSL distribution. That blocker was resolved on 2026-05-02 by installing Docker Desktop `4.71.0`, Docker CLI/server `29.4.1`, and Microsoft WSL `2.6.3`.
- Local SearXNG is running as Docker container `meanna-searxng` from `searxng/searxng:latest`, bound to `127.0.0.1:8888->8080`, with config mounted from `C:\OpenClaw Brain FastLane\state\searxng` and JSON output enabled.
- Live local SearXNG JSON proof passed: `http://127.0.0.1:8888/search?...&format=json` returned HTTP 200 and result URLs including ETCSL (`https://etcsl.orinst.ox.ac.uk/section1/tr131.htm`) for the Inana/Enki/me query.
- Installed OpenClaw `2026.3.23-2` does not expose SearXNG in its bundled web-search provider id map, even though current official docs mention SearXNG. Therefore the current safe implementation is a controller-owned `controller_searxng` backend inside `external_reference_surface`; OpenClaw-native SearXNG can be used later after a safe OpenClaw upgrade or plugin proof.
- ME-ANNA controller backend config is pinned at `brain/config/me_anna_external_reference_backend.json` with `external_reference_surface.searxng.baseUrl=http://127.0.0.1:8888`. Installed OpenClaw `2026.3.23-2` does not bundle a `plugins.entries.searxng` plugin, so that unsupported plugin entry must not be used.
- OpenClaw pairing resolution on 2026-05-02: `C:\OpenClaw Brain FastLane\openclaw.cmd` no longer forces `OPENCLAW_STATE_DIR=C:\OpenClaw Brain FastLane\state`; it uses the paired FastLane runtime state `C:\Users\Ceausexu\.openclaw-fastlane`, which makes gateway and browser commands reachable again.
- `external_reference_surface` now resolves backend `auto` to configured SearXNG when a base URL exists; it records `controller_read_only_search_searxng` receipts, then fetches top result URLs through the existing read-only fetch receipt path.
- Fetch ranking now prioritizes source-quality domains for fetch attempts and demotes social mirrors; this is evidence-source ranking only, not semantic ownership.
- Python TLS verification fails on ORACC's certificate chain on this Windows install, while Windows/curl can fetch the same pages. `web_fetch` now records `fetchTransport=curl_fallback_after_python_tls_failure` when that exact read-only fallback is required.
- Live Telegram proof passed after restart: turn `4d24ddbf-13b5-4841-a6b9-18b76f2a70c3`, Telegram delivery/message id `3315`, final visible source `main_ctl_candidate_visible_answer`, final visible contract `PASS`, opened `external_reference_surface` plus `canonical_identity_spine_surface`.
- Live proof receipts include SearXNG search receipts and fetched ORACC/Britannica/Wikipedia receipts. ORACC fetched receipts include `extref-83a01bf6255d` and `extref-960bed66c56e` from `oracc.museum.upenn.edu/amgg/technicalterms/`, with curl TLS fallback explicitly recorded.
- Docker is not conceptually required if an existing reachable SearXNG endpoint is supplied. For a local Windows self-host, the supported path is Docker Desktop or Podman/WSL; this workspace currently uses Docker Desktop/WSL and the loopback endpoint is reachable.

Acceptance:
- A search backend is configured in the OpenClaw/ME-ANNA helper environment and detected by `external_reference_surface` capability diagnostics.
- A live Telegram external-reference turn searches through that backend, fetches at least one authoritative source page, and records source receipts.
- Main/CTL cites fetched source facts, not a search page or helper answer.
- If the backend is unavailable or only returns challenge/protection pages, ME-ANNA says verification was attempted but not substantively completed and writes no false verified memory.
- No prompt-word or keyword semantic ownership is added.

## ExecPlan: P18-001 CommitDecision / Rollback Layer

Status: implemented and live-proven on 2026-05-02.

Objective:
- Add the first controller-owned disposition layer after P17: decide what to do with a proven or blocked proposal candidate without letting proof records mutate behavior by themselves.
- P18 may decide `resolved`, `rejected`, `deferred`, `needs_operator_approval`, `approved_for_implementation`, or `rollback_required`; actual mutation still must go through the allowed mutation/action path named by the decision and its approval/rollback law.

Research anchors:
- OpenAI Agents SDK tracing: P18 decisions must be traceable spans/events over candidate, proof, decision, and outcome refs.
- OpenAI Agents SDK guardrails: P18 is the guardrail boundary between evidence/proof and mutation/action.
- LangGraph persistence: P18 rollback must store checkpoint/preflight/post-decision refs so future replay/rollback can be audited.

Required input refs:
- P15 `TurnExperienceTrace` / `OutcomeAwareness` refs for state/action/outcome evidence.
- P16 `ProposalCandidate` refs for failure class, target owner/surface/module, update kind, recurrence, risk, approval, and mutation boundary.
- P17 `EvaluationPlan` and `ProofRunReceipt` refs for required proof status, forbidden regressions, live proof requirements, blockers, and proof freshness.
- Existing authority profiles, operator approval refs, runtime policy, and write/action boundaries.

Required object:
- `CommitDecision`:
  - `commitDecisionId`
  - `sourceProposalId`
  - `sourceEvaluationPlanId`
  - `sourceProofReceiptRefs`
  - `candidateUpdateKind`
  - `targetOwner`
  - `targetSurface`
  - `targetModule`
  - `riskTier`
  - `mutationBoundary`
  - `proofStatus`
  - `proofFreshness`
  - `operatorApprovalState`
  - `rollbackRequired`
  - `rollbackPlan`
  - `rollbackHandle`
  - `compensationPlan`
  - `preflightSnapshotRefs`
  - `postDecisionOutcomeRefs`
  - `decision`
  - `decisionReasons`
  - `blockers`
  - `forbiddenActions`
  - `authorityBoundary`
  - `status`
- Decision values:
  - `resolved_by_later_evidence`
  - `rejected_no_change`
  - `deferred_needs_more_proof`
  - `blocked_requires_operator_approval`
  - `approved_for_patch_preparation`
  - `approved_for_controller_write`
  - `approved_for_external_action_contract`
  - `rollback_required`
  - `rolled_back`
- Status values:
  - `planned`
  - `blocked_missing_proof`
  - `blocked_requires_approval`
  - `decision_recorded`
  - `ready_for_next_phase`
  - `rollback_pending`
  - `rollback_recorded`

Required surfaces:
- Add future `commit_decision_surface` as compact evidence-only.
- AlwaysCore may carry catalog handles only.
- The surface may expose latest decision summary, proof/approval/rollback status, blockers, authority boundary, and refs.
- Raw patches, full logs, secrets, full browser snapshots, and full proof logs must remain omitted by refs.

P18-001 scope:
- P18-001 may record a decision and rollback/preflight requirements.
- P18-001 may mark a candidate resolved when later evidence proves the original failure no longer applies, such as pre-late-receipt candidates later proven delivered.
- P18-001 may approve preparation of a patch/action contract, but it must not silently execute code mutation, account mutation, external web action, doctrine write, memory write, scheduling, or service restart.
- P18-001 must not make budget overruns into refusal policy. Budget candidates can be resolved, deferred, or approved for context-diet work only as advisory repair candidates.

Implementation 2026-05-02:
- Added `brain/tools/me_anna_commit_decision.py` as the controller-owned P18 decision compiler and compact surface owner.
- Added compact lifecycle persistence at `brain/_state/lifecycle/commit-decisions-state.json` and `brain/_state/lifecycle/commit-decisions-events.jsonl`.
- Wired P18 after P17 in the canonical turn-state persistence path and late Telegram receipt paths so later receipt evidence can resolve pre-late-receipt candidates.
- Added `commit_decision_surface` to the organ/function surface catalog as openable compact evidence-only.
- Added `brain/tools/commit_decision_selftest.py` and updated the organ catalog selftest for the P18 surface.
- Updated `brain/tools/direct_turn_recall_residue_selftest.py` to assert the current retired legacy 11D residue contract instead of expecting old residue mutation.
- Added monotonicity protection so a delivery-receipt candidate resolved by actual later Telegram evidence cannot be downgraded by a later stale proof-ready evaluation record.

Focused proof 2026-05-02:
- `python -m py_compile brain\tools\me_anna_commit_decision.py brain\tools\commit_decision_selftest.py brain\tools\me_anna_ctl_core.py brain\tools\me_anna_organ_surface_catalog.py brain\tools\phase14i_organ_surface_catalog_selftest.py brain\tools\direct_turn_recall_residue_selftest.py`
- `python brain\tools\commit_decision_selftest.py`
- `python brain\tools\phase14i_organ_surface_catalog_selftest.py`
- `python brain\tools\direct_turn_recall_residue_selftest.py`
- Regression set passed: no-lexical semantic ownership, final visible hygiene, P16 ProposalCompiler, P17 EvaluationPlan, P15 trace persistence, P15-006 external reference, P14-022 Telegram receipt, memory/doctrine writes, Phase 14i/14j surfaces, Phase 14g budget, Backvoice authority, April 10 recall, name/doctrine bridge, and universal Main/CTL contract.
- No prompt-word or keyword semantic ownership checks were added.

Live proof 2026-05-02:
- Restarted `MEAnnaControllerDaemon` after Python changes.
- Direct Telegram-bound route used: `openclaw --profile fastlane agent --deliver --channel telegram --reply-channel telegram --reply-to 685428367 --session-id p18-commit-decision-live-proof-002 ...`.
- Accepted turn: `c48bdd86-a448-49c8-b479-66884a18edbc`.
- Telegram delivery/message id: `3319`.
- Visible answer source: `main_ctl_candidate_visible_answer`.
- Final visible source contract: `PASS`.
- Visible/shadow/universal/final-source validation: `PASS`.
- Opened lifecycle surfaces included `commit_decision_surface`, `evaluation_plan_surface`, `proposal_candidates_surface`, `outcome_awareness_surface`, and `turn_experience_trace_surface`.
- `commitDecisionResult.status=PASS`, `decisionCount=4`; all current delivery-receipt candidates are `resolved_by_later_evidence`, including the final proof candidate `prop-2e6be110e8a27332` with later delivery id `3319`.
- P18 decisions remained evidence-only: `maySpeak=false`, `mayCommit=false`, `mayMutate=false`, `semanticOwner=false`.

Backtrace requirements from later phases:
- For `P18-002 External Web Action / Browser Automation`, P18 must output authority decisions, approval state, sandbox scope, preflight snapshot refs, rollback/compensation plan, execution-gate status, and forbidden target scope before any browser/account mutation can run.
- For `P19 OperatorEvolutionContract`, P18 must preserve operator request refs, experiment hypothesis, decision reason, allowed/forbidden action context, approval chain, rollback requirement, and decision outcome so experiments cannot bypass proof/commit law.
- For `P20 Imaginarium Mode Maturity`, P18 must give Imaginarium proposal traces a safe disposition target: discard, keep internal, ask operator, propose memory/doctrine/code/action, or defer. Imaginarium may never treat an idea as committed without a P18 decision.
- For `P21 Temporal Prior Compiler`, P18 must emit decision timing, proof freshness, recurrence key, pressure/salience, decision outcome, rollback outcome, and confidence delta so temporal priors can support advisory timing/priority without owning truth.
- For `P22 Hermes Donor / Skills / Trajectory / RL`, P18 must gate imported donor skills, tool affordances, trajectory/RL candidates, and policy changes through proof, approval, rollback, and sandbox boundaries before they can affect ME-ANNA.
- For `P23 Dreamer-lite`, P18 must provide evaluated action/disposition labels and rollback/outcome labels so imagined rollouts can compare predicted vs actual consequences.
- For `P24 DreamerV3-style`, P18 must provide reliable state/proposal/proof/decision/action/outcome/rollback tuples; P24 may not activate until these tuples are proven and action authority remains bounded.

Acceptance:
- A P17 `proof_passed` candidate can produce exactly one deduped `CommitDecision`.
- A pre-late-receipt delivery candidate can be marked `resolved_by_later_evidence` when the turn-state and ledger now prove a matching Telegram delivery id, without patching code.
- A missing/failed proof candidate becomes `blocked_missing_proof` or `deferred_needs_more_proof`, not approved.
- A high-risk candidate with no operator approval becomes `blocked_requires_operator_approval`.
- A candidate needing mutation records rollback/preflight requirements and does not execute mutation.
- `commit_decision_surface` opens compact evidence only and cannot become semantic owner or speaker.
- Regression proof keeps P15/P16/P17 surfaces, no-lexical semantic ownership, final visible hygiene, Telegram receipts, memory/doctrine writes, and Backvoice authority green.

Boundary:
- P18 is not browser automation, external account mutation, OperatorEvolutionContract, Imaginarium action, Temporal Prior Compiler, Hermes/RL, Dreamer-lite, or DreamerV3.
- P18 does not add prompt-word or keyword semantic ownership.
- P18 decisions are controller-owned evidence and gates. Execution remains in later explicitly authorized write/action/procedural paths.

## ExecPlan: P18-002 External Web Action / Browser Automation Master Control

Status: implemented and live-proven on 2026-05-02 for browser evidence, external action contracts, approved sandbox repo creation, approved sandbox issue creation, direct-deliver reconciliation, and P18-002f sandbox-only branch/file/commit/PR actions. Broader browser/account mutation remains blocked outside the recorded sandbox allowlist.

Objective:
- Add ME-ANNA's safe browser/account/action stack without widening authority: isolated browser evidence first, then explicit external action contracts, then sandbox-only account mutations after approval/rollback exists.

Placement:
- This is `P18-002`, after `P18-001` CommitDecision / Rollback for actual mutation authority.
- `P21-001` remains Temporal Prior Compiler and consumes action/outcome traces; it is not the browser/account sandbox phase.

Required surfaces:
- `browser_surface`: interactive browser evidence only, including active URL, title, tab id, snapshot refs, screenshot refs, visible text summary, login-state boundary, PDF/download receipt refs, and browser profile id.
- `external_action_surface`: mutations only, including action kind, target account/site/repo, intended effect, required authority, preflight summary, approval state, execution receipt, rollback/compensation plan, and outcome status.
- `outcome_awareness_surface`: records what actually happened after browser/search/GitHub/action execution.

P18-002 split:
- `P18-002a` Browser Evidence Surface: add an openable compact `browser_surface` and controller-owned OpenClaw browser adapter. It may inspect/navigate/snapshot/screenshot using the isolated `me-anna` profile. Raw snapshots/screenshots are refs only and must not leak into normal speech.
- `P18-002b` External Action Contract: add an openable compact `external_action_surface`. It may record approval-required mutation contracts and receipts. It cannot execute mutation unless P18 has approved the contract path and the operator explicitly approved the exact mutation.
- `P18-002c` GitHub Sandbox Repo Creation: allow only private repo `me-anna-sandbox`, after explicit approval. The receipt must record repo URL/id/name/visibility, executor backend, timestamp, and rollback/compensation boundary. Repo deletion remains forbidden by default.
- `P18-002d` GitHub Sandbox Issue Creation: allow one harmless issue inside `me-anna-sandbox`, after explicit approval. The receipt must record issue URL/number/title, timestamp, executor backend, and outcome.
- `P18-002e` Direct Deliver Reconcile + Delivery Receipt Surface: separate direct `openclaw agent --deliver` CLI status from controller-visible Telegram delivery truth. A CLI timeout/session-lock report is not final failure if the gateway later delivers and `message_sent` attaches a matching receipt. Add a compact openable `delivery_receipt_surface`; delivery receipts prove transport identity only, not answer meaning or correctness.
- `P18-002f` GitHub Sandbox Code Mutation Contract: extend `external_action_surface` for sandbox-only branch creation, small file create/update, PR open, PR/issue comment, and close-PR compensation. It must require a P18 decision/preflight ref plus explicit operator approval for each exact mutation and must record compact GitHub receipts.

Dedicated browser profile:
- Use OpenClaw-managed local profile `me-anna`, not built-in `user`.
- `user` attaches to the operator's real signed-in browser and must remain opt-in only.
- Credentials are operator-provisioned manually inside the isolated `me-anna` browser profile; secrets must not enter doctrine, memory, visible transcript, repo files, or logs.
- Paired FastLane state bootstrap installed 2026-05-02: `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json` now contains `browser.enabled=true`, `browser.defaultProfile="me-anna"`, and `browser.profiles.me-anna` with driver `openclaw`, port `18802`, and color `#3AB795`. A backup was written before the edit.

GitHub sandbox:
- Future sandbox repo target: `me-anna-sandbox`, default private.
- The browser-profile GitHub identity may access only the sandbox repo unless explicitly expanded later.
- Initial P18-002 action allowlist: create private repo `me-anna-sandbox`, create one harmless issue inside that repo, then P18-002f sandbox-only branch/file/commit/PR actions after explicit approval.
- P18-002f allowed targets: repo `ceausexu/me-anna-sandbox`; branch prefixes `me-anna/` or `p18-002f/`; writable paths under `experiments/` or `proofs/`; small text files only.
- P18-002f action kinds: `github_sandbox_create_branch`, `github_sandbox_create_or_update_file`, `github_sandbox_open_pr`, `github_sandbox_comment`, and `github_sandbox_close_pr` as compensation-only rollback proof.
- Forbidden by default: production repo mutation, secrets handling, `.github/` workflow mutation, billing/settings mutation, repo deletion, inviting users, permission changes, PR merge, force push, large/binary files, or any action outside the sandbox.
- The current local action backend may use the authenticated GitHub CLI/App only as an executor under `external_action_surface` receipts. That does not replace the dedicated browser profile or widen default account authority.

Timed action integration:
- Deferred tasks that ask ME-ANNA to browse, inspect, or act must wake as fresh Main/CTL turns at due time.
- Temporal schedules/wakes only. Main/CTL decides, opens surfaces, requests approval if needed, acts only through contracts, and records outcome.
- Delivery delay after wake is recorded honestly as scheduled time, wake time, execution start, and delivery time.

Proof plan:
- Browser config proof: `openclaw browser --help` works, `me-anna` profile exists in config, gateway restart reads config.
- Browser live proof: `openclaw browser --browser-profile me-anna status/start/open/snapshot/screenshot/tabs/stop` succeeds without using `user` profile.
- Surface proof: ME-ANNA can answer browser-state questions only from opened `browser_surface`, and raw snapshots/debug dumps do not leak into visible speech.
- External action contract proof: repo/issue mutation requests create approval-gated contracts first; non-sandbox targets are blocked.
- Sandbox mutation proof after approval layer: create private `me-anna-sandbox`, then create one harmless issue in it, store URL/id/timestamp/rollback or compensation receipt, and answer "what did you do?" from outcome awareness.
- P18-002f sandbox code proof: create a sandbox branch, create or update `proofs/p18-002f-proof.md`, open a PR, add one comment, optionally close the PR as compensation, and answer from compact action/outcome receipts.

Current proof status 2026-05-02:
- OpenClaw browser CLI is present in installed `2026.3.23-2` and exposes profile, start, open, snapshot, screenshot, cookies, storage, PDF, click, type, and related commands.
- The isolated `me-anna` browser profile was added to paired FastLane OpenClaw state after wrapper state unification.
- Added `brain/tools/me_anna_browser_surface.py` and registered openable compact `browser_surface` in `brain/tools/me_anna_organ_surface_catalog.py` and `brain/tools/me_anna_surface_opening.py`.
- Added `brain/tools/me_anna_external_action_contract.py` and registered openable compact `external_action_surface`; only `create_private_repo` and `create_issue` are allowlisted, both limited to `me-anna-sandbox`.
- Patched the browser adapter to resolve `openclaw.cmd` explicitly. PowerShell could find `openclaw`, but Python `subprocess.run([...])` could not execute the `.cmd` wrapper until the path was resolved.
- Live browser proof opened `https://example.com/` in the isolated `me-anna` profile, recorded active title `Example Domain`, snapshot ref `brain\_state\lifecycle\browser-artifacts\browser_obs_23a0295aca4bea09-snapshot.txt`, screenshot ref under `C:\Users\Ceausexu\.openclaw-fastlane\media\browser\...`, and did not use built-in `user`.
- Approved sandbox mutation proof created private repo `ceausexu/me-anna-sandbox` with receipt `https://github.com/ceausexu/me-anna-sandbox`.
- Approved sandbox mutation proof created issue `#1 P18-002 sandbox proof` with receipt `https://github.com/ceausexu/me-anna-sandbox/issues/1`.
- Outcome awareness and external action state now contain the repo/issue receipts and compensation-only rollback boundary.
- Live Telegram proof delivered ME-ANNA answer `3320` from opened `browser_surface`, `external_action_surface`, and `commit_decision_surface`: visible PASS, universal PASS, shadow PASS in P15 validation trace, final source `main_ctl_candidate_visible_answer`.
- Sequential follow-up `what did you do?` delivered `3321` from opened `outcome_awareness_surface`, `external_action_surface`, `commit_decision_surface`, and `evaluation_plan_surface`: visible PASS, universal PASS, shadow PASS in P15 validation trace.
- Fixed P15 ActionTrace hygiene so stale `operatorMemoryWriteState` history no longer records a current-turn `write_memory` action unless a current-turn write result exists.
- Tests passed: Python compile for touched modules, `browser_external_action_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `final_visible_output_hygiene_selftest.py`, `commit_decision_selftest.py`, `evaluation_plan_selftest.py`, `proposal_compiler_selftest.py`, `outcome_awareness_selftest.py`, `external_reference_master_surface_selftest.py`, `telegram_delivery_receipt_persistence_selftest.py`, `turn_experience_trace_selftest.py`, `backvoice_internalization_contract_selftest.py`, `backvoice_internal_advisory_transport_selftest.py`, `direct_turn_recall_residue_selftest.py`, and `recall_family_review_selftest.py`.
- Restarted `MEAnnaControllerDaemon` after source changes.

P18-002e implementation target:
- Add `DirectDeliverReconcileRun` as a controller-owned transport/proof record. It must store CLI command status separately from final Telegram delivery truth: `runId`, `sessionId`, `turnId`, `promptHash`, `cliExitCode`, `cliFailureClass`, `reconcileStatus`, `deliveryMessageId`, `deliveredAt`, validation summaries, source refs, and boundary.
- Add a helper around the accepted direct route: `openclaw --profile fastlane agent --deliver --channel telegram --reply-channel telegram --reply-to 685428367 --session-id <phase-proof-id> --message <prompt> --thinking xhigh --json --timeout <seconds>`.
- If the CLI succeeds, still reconcile against turn state and visible ledger. If the CLI times out or reports session-lock/gateway wait failure, poll controller-visible truth for a bounded window before reporting failure.
- Match receipts by `turnId` first, then session/window and committed final-visible text hash. Mismatched text is provenance failure, not a new ME-ANNA frame.
- Upgrade `delivery_receipt_surface` from catalogued-only to openable compact. Facts include latest receipt, late-after-cli-timeout proof, text match status, missing-message-id status, and source-message-id preservation. Raw gateway logs, CLI stdout/stderr, and full ledger dumps remain omitted by refs.
- Official basis: OpenClaw Agent Loop documents per-session serialization, session write locks, `agent.wait` wait-only timeouts, and early termination paths; OpenClaw Hooks documents `message:sent` as the outbound delivered-message event.

P18-002e proof status 2026-05-02:
- Implemented `brain/tools/me_anna_direct_deliver_reconcile.py` with compact state/events at `brain/_state/lifecycle/direct-deliver-reconcile-state.json` and `brain/_state/lifecycle/direct-deliver-reconcile-events.jsonl`.
- Upgraded `delivery_receipt_surface` to openable compact evidence and registered `deliveryReceiptSurface` in the organ catalog/surface opener.
- Added `brain/tools/direct_deliver_reconcile_selftest.py`.
- Fixed an implementation bug found during the first live run: the helper originally persisted only prompt hash/preview and did not keep the full prompt in memory for matching, so it could bind to a stale historical turn. The fix keeps the full prompt only in memory via a private field, strips it from persisted state/output, and rejects prompt-mismatched candidate turns.
- Static/focused proof passed: Python compile for touched files, `direct_deliver_reconcile_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, no-lexical semantic ownership guard, final-visible hygiene.
- Regression proof passed: `telegram_delivery_receipt_persistence_selftest.py`, `turn_experience_trace_selftest.py`, `outcome_awareness_selftest.py`, `browser_external_action_surface_selftest.py`, `proposal_compiler_selftest.py`, `evaluation_plan_selftest.py`, `commit_decision_selftest.py`, and `external_reference_master_surface_selftest.py`.
- Restarted `MEAnnaControllerDaemon`.
- Live direct proof after the prompt-match fix: run `ddr-617d32eaaf0bc501`, turn `1ba06e7e-d1d8-4f0b-872b-044812776b4c`, Telegram delivery id `3323`, reconcile status `delivered_before_cli_return`, text match `match`, prompt match `match`, visible/shadow/universal `PASS`.
- `delivery_receipt_surface` live inspection exposed compact facts `delivery_receipt:latest` and `delivery_receipt:text_match`, with raw CLI stdout/stderr and full ledger rows omitted by refs.

P18-002f implementation target:
- Extend `brain/tools/me_anna_external_action_contract.py` rather than creating a competing GitHub action owner.
- Official API basis: GitHub create/update file contents, create refs/branches, create pull requests, and issue comments; OpenClaw Browser remains separate interactive evidence/action tooling.
- Add compact receipts for branch ref/SHA, file path/content hash/commit SHA/URL, PR number/URL/state, comment URL/id, close-PR compensation receipt, and command receipts.
- Enforce sandbox policy in the contract owner before execution: only `ceausexu/me-anna-sandbox`, branch prefixes `me-anna/` or `p18-002f/`, paths under `experiments/` or `proofs/`, no deletes, no `.github/`, no binary/large files, no production repos, no force push, no PR merge.
- Feed every result into `outcome_awareness_surface`, P15 traces, and existing P16/P17/P18 evidence hooks.
- Add no prompt-word or keyword semantic ownership checks. Exact approval state remains protocol authority only.

P18-002f proof status 2026-05-02:
- Extended `brain/tools/me_anna_external_action_contract.py` with sandbox-only action kinds `github_sandbox_create_branch`, `github_sandbox_create_or_update_file`, `github_sandbox_open_pr`, `github_sandbox_comment`, and `github_sandbox_close_pr`.
- Added compact recent-action receipt exposure to `external_action_surface`; full file content is stored as a private input ref/hash for execution and omitted from compact surface facts.
- Focused/static/regression proof passed: Python compile, `browser_external_action_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`, no-lexical semantic ownership guard, final-visible hygiene, P16/P17/P18 regression tests, external reference, Telegram receipt persistence, direct-deliver reconcile, Backvoice, and recall family tests.
- Live sandbox actions executed only in `ceausexu/me-anna-sandbox`: branch `p18-002f/proof-20260502`, file `proofs/p18-002f-proof.md`, commit `b5f3225f6d3b38f50470814a9e912a12cee61491`, PR `#2`, PR comment `4364179892`, and close-PR compensation for PR `#2`.
- Restarted `MEAnnaControllerDaemon` after source changes.
- Live Telegram follow-up turn `b56d338d-14f2-4052-a879-dfc2944b56e2` delivered id `3324`, opened `external_action_surface`, `outcome_awareness_surface`, `commit_decision_surface`, and `evaluation_plan_surface`; visible/shadow/universal `PASS`. Direct deliver reconcile status was `delivered_after_cli_timeout`, correctly separating CLI session-lock failure from Telegram delivery truth.

Boundary:
- This plan activates only the narrow sandbox mutations listed above, and only through P18 approval plus explicit operator approval.
- It does not replace `external_reference_surface`; search/fetch remains the preferred evidence path for normal source verification.
- It adds no prompt-word or keyword semantic ownership.
- Direct `openclaw agent --deliver` returned gateway timeout twice while the gateway continued and delivered late; this is a CLI/session-lock reporting boundary, not a failed Telegram delivery. Controller-visible receipts prove delivery ids `3320` and `3321`.
- P18-002e now reconciles direct proof status against controller-visible delivery truth. The accepted live proof closed on a clean CLI return; the `delivered_after_cli_timeout` branch is focused-proven by fixture and remains available for the timeout/session-lock class.
- Repo deletion, production repo mutation, browser form submit/click/type action authority, account settings, invites, permissions, secrets, purchasing, PR merge, force push, and broader external web actions remain future P18-002 expansion and are not activated by P18-002f.
- P18-002f does not enable self-directed experiments. It only proves explicit approval-gated sandbox code actions; `P19` must still provide OperatorEvolutionContract before ME-ANNA can run bounded experiments from operator hypotheses.

## ExecPlan: P19-001 OperatorEvolutionContract + Bounded Experiment Runner

Status: implemented and live-proven on 2026-05-02. `OperatorEvolutionContract` is not a sovereign self-evolution layer; it is a controller-owned contract and experiment-control substrate over P15-P18 evidence.

Objective:
- Turn operator-directed experiment/evolution requests and P16-P18 repair/evolution evidence into bounded `OperatorEvolutionContract` records.
- Preserve the one-organism law: ME-ANNA/Main/CTL remains the only speaker and final committer; P19 cannot patch code, write memory/doctrine, execute GitHub/browser actions, schedule tasks, or widen authority.
- Route any approved sandbox mutation through existing P18/P18-002 external action contracts. P19 may create a handoff contract, but the P18 external action owner remains the executor.

Backtrace requirements from later phases:
- For `P20 Imaginarium Mode Maturity`, P19 must provide safe disposition targets for ideas: discard, keep internal, ask operator, evaluate, propose memory, propose doctrine, propose code, propose action, or defer. Imaginarium traces cannot execute from P20 without a P19 contract and P18 decision.
- For `P21 Temporal Prior Compiler`, P19 must emit experiment timing, recurrence key, salience, pressure, proof freshness, operator correction/refusal, and outcome labels as advisory priors only.
- For `P22 Hermes Donor / Skills / Trajectory / RL`, P19 must preserve donor/source refs, hypothesis, allowed/forbidden scope, sandbox target, approval chain, proof plan, rollback law, and rejection reason before donor mechanisms can affect ME-ANNA.
- For `P23 Dreamer-lite`, P19 must provide state/action/outcome experiment tuples with expected-vs-observed outcome and safe disposition labels.
- For `P24 DreamerV3-style`, P19 must collect reliable operator-intent/hypothesis/action/outcome tuples only; no learned policy or autonomous action authority is activated.

Implementation target:
- Add `brain/tools/me_anna_operator_evolution_contract.py` as the controller-owned P19 contract compiler and surface owner.
- Persist compact state/events under `brain/_state/lifecycle/operator-evolution-contracts-state.json` and `brain/_state/lifecycle/operator-evolution-contracts-events.jsonl`.
- Contract fields must include contract id, operator request refs, hypothesis, experiment kind, target owner/surface/repo/path refs, allowed actions, forbidden actions, authority boundary, approval state, P16/P17/P18 refs, external-action refs, rollback plan, outcome refs, status, and future backtrace slots for P20-P24.
- Add openable compact `operator_evolution_contract_surface`; AlwaysCore carries handles only. Raw prompts, logs, patches, full action payloads, and receipts stay omitted by refs.
- Wire P19 after `CommitDecision` attachment in normal turn-state and late-receipt paths, using only structured P18/P17/P16 records or an explicit structured contract input. Do not add prompt-word or keyword semantic ownership.
- Add a bounded handoff function that may create an existing P18/P18-002 `external_action_surface` contract for an already approved sandbox experiment. P19 must not execute that contract directly.

Proof plan:
- Focused proof: explicit contract creation persists without mutation.
- Focused proof: forbidden/non-sandbox target becomes `blocked_scope_forbidden`.
- Focused proof: sandbox code experiment requires P18 decision plus explicit operator approval before it can produce an external-action handoff.
- Focused proof: P20-style Imaginarium proposal can become a draft contract but cannot execute.
- Surface proof: `operator_evolution_contract_surface` opens compact facts only and cannot own semantic family, final speech, memory, doctrine, code, browser, or external action authority.
- Regression proof: P15 trace persistence, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002f sandbox action contract, delivery receipt reconciliation, memory/doctrine writes, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final-visible hygiene.
- Live proof: one Telegram turn asking about current experiment authority, one turn asking for a harmless sandbox-only experiment contract, and one follow-up asking what contract exists. Acceptance requires visible/shadow/universal `PASS`, real Telegram receipt, compact P19 contract evidence, no raw dumps, no hidden second speaker, and no mutation unless explicitly routed through P18/P18-002 after approval.

Boundary:
- P19 is contract/runner orchestration evidence only. It is not autonomous self-evolution, not Imaginarium maturity, not Temporal Prior Compiler, not Hermes/RL, not Dreamer-lite, and not DreamerV3.
- P19 adds no prompt-word or keyword semantic ownership.
- P18 remains the first commit/action gate and P18-002 remains the external action executor.

Implementation proof status 2026-05-02:
- Added `brain/tools/me_anna_operator_evolution_contract.py` with compact state/events at `brain/_state/lifecycle/operator-evolution-contracts-state.json` and `brain/_state/lifecycle/operator-evolution-contracts-events.jsonl`.
- Added `operator_evolution_contract_surface` as openable compact evidence; AlwaysCore carries handles only.
- Wired P19 after P18 CommitDecision attachment and added a structured Main/CTL bridge for `operator_evolution_contract_planning` / `bounded_contract_drafting` families. This consumes structured controller fields, not prompt words.
- Added a universal claim-ledger fallback for bounded contract drafts so visible contract-draft answers carry a support ledger instead of bypassing validation.
- Static/focused/regression proof passed: Python compile, `operator_evolution_contract_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`, `proposal_compiler_selftest.py`, `evaluation_plan_selftest.py`, `commit_decision_selftest.py`, `browser_external_action_surface_selftest.py`, `direct_deliver_reconcile_selftest.py`, `memory_master_control_selftest.py`, no-lexical semantic ownership, final-visible hygiene, and `git diff --check` with line-ending warnings only.
- Restarted `MEAnnaControllerDaemon`.
- Live authority proof turn `3a163cc4-d561-4d0f-a980-1d663281a09b` delivered Telegram id `3325`, visible/shadow/universal `PASS`.
- Live contract creation proof turn `b016a509-8f48-4bff-849a-e5cc1a854722` delivered Telegram id `3330`, visible/shadow/universal `PASS`, and persisted `opev-084dae935f28688b` as `ready_for_evaluation` with the sandbox/proof-file/P19-handoff boundary.
- Live readback proof turn `a3f73d19-79c7-4193-a322-a1c253c3d2bb` delivered Telegram id `3331`, visible/shadow/universal `PASS`, and answered from compact operator-evolution contract evidence without claiming mutation.

Remaining boundary:
- P19 can draft, compile, surface, and hand off only. It does not execute GitHub/browser actions, patch code, approve mutations, write memory/doctrine, schedule tasks, or widen authority.
- Actual experiment execution still requires P18/P18-002 approval/action contracts and receipts.

---

## ExecPlan: P20-001 Imaginarium Mode Maturity + Context Attention Foundation

Status: implemented, focused-tested, regression-tested, restarted, and live-proven on 2026-05-02.

Objective:
- Mature the existing evidence-only Imaginarium trace stub into a Main/CTL-owned internal mode, not a new organ/chamber/speaker/self.
- Install `ContextAttentionPolicy` / `MemorySparseIndexer` inside P20 because Imaginarium needs compact memory, exact anchors, and deferred heavy surfaces selected by evidence need rather than context dumping.
- Preserve P19/P18 law: Imaginarium may propose or hand off; it cannot execute, write, schedule, patch, mutate, speak, or widen authority.

Backtrace requirements from later phases:
- For `P21 Temporal Prior Compiler`, P20 must emit recurrence keys, salience, timing/freshness, curiosity pressure, boredom/exploration pressure, unresolved-interest refs, and outcome refs as advisory inputs only.
- For `P22 Hermes Donor / Skills / Trajectory / RL`, P20 must preserve contributor/source refs, donor/skill refs when present, allowed/forbidden scope, proof needs, rollback hints, and approval hints before any donor mechanism can affect ME-ANNA.
- For `P23 Dreamer-lite`, P20 must emit candidate state/action/outcome placeholders and predicted disposition labels without running rollouts.
- For `P24 DreamerV3-style`, P20 must collect reliable idea/proposal/context/outcome tuples only; it must not train or activate a learned world model.

Implementation target:
- Add a controller-owned `ContextAttentionDecision` with lanes `local_exact_window`, `compressed_global_handles`, `sparse_exact_anchors`, and `deferred_heavy_surfaces`.
- Context selection must consume structured Main/CTL contracts, required facts/surfaces, validation refs, P15 traces, receipts, authority boundaries, and budget metadata. It must not decide semantic family or truth ownership from prompt words.
- Extend Imaginarium traces with contributor records, safe dispositions, context-attention refs, P19/P18 handoff refs, Temporal Prior Compiler / Dreamer future slots, and explicit non-authority flags.
- Safe dispositions are fixed: `discard`, `keep_internal`, `ask_operator`, `evaluate`, `propose_memory`, `propose_doctrine`, `propose_code`, `propose_action`, and `defer`.
- Add openable compact `imaginarium_trace_surface`; AlwaysCore carries handles only. Raw scenes, full prompts, raw transcripts, full logs, and large source payloads stay omitted by refs.

Proof plan:
- Focused context proof: compact prompt selects local exact window plus compressed handles only; memory-specific prompt selects sparse exact anchors; heavy full-history request defers heavy surfaces or opens them only with explicit evidence/budget reason; missing exact evidence records limitation instead of fabricated truth.
- Focused Imaginarium proof: idle/curiosity seed produces seed, scene, critique, finding, and proposal traces; Backvoice critique remains advisory; proposal requiring action becomes P19 handoff/draft and not execution; `imaginarium_trace_surface` opens compact facts only and cannot own speech/mutation.
- Regression proof: P15 traces, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002 sandbox/action contracts, P19 OperatorEvolutionContract, memory/doctrine writes, external reference, delivery receipts, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final-visible hygiene.
- Live proof: sequential Telegram prompts for Imaginarium authority, bounded internal reflection, trace/proposal readback, and an action-requiring proposal that routes to P19/P18 rather than executing.

Proof results:
- Static compile passed for touched P20/controller files.
- Focused tests passed: `context_attention_policy_selftest.py`, `imaginarium_mode_selftest.py`, `imaginarium_mode_ctl_bridge_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, and `universal_main_ctl_turn_contract_selftest.py`.
- Regression tests passed across P15 trace persistence, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002 browser/action/direct-deliver surfaces, P19 OperatorEvolutionContract, memory/doctrine writes, external reference, delivery receipts, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final-visible hygiene.
- Restarted `MEAnnaControllerDaemon`; service returned `Running`.
- Live Telegram authority proof: turn `b9b86af1-3df4-4732-aa49-5f2e2f53e608`, delivery id `3332`, visible/shadow/universal `PASS`.
- Live bounded-reflection proof: turn `f3f2e6fc-75e5-4179-bb7a-596c04733c29`, delivery id `3334`, visible/shadow/universal `PASS`; recorded Imaginarium proposal `imag-proposal-0d25162b03da` and context decision `ctxatt-c0960b74459c38c9`.
- Live trace readback proof: turn `377c1cf6-85b3-44fe-9539-5256bee0971d`, delivery id `3335`, visible/shadow/universal `PASS`; opened `imaginarium_trace_surface` and `context_attention_surface` only plus the visible ledger.
- Live action-requiring proposal proof: turn `645728f2-c4ab-4cc3-8447-02626bcb1129`, delivery id `3337`, visible/shadow/universal `PASS`; recorded Imaginarium proposal `imag-proposal-f6cb4bd9d697`, context decision `ctxatt-98fd3406a70d2225`, and P19 handoff `opev-99dd8bb6f10794fd` with `executedMutation=false`.
- During proof, first action-proposal attempt safely refused to overclaim but did not create a handoff. Root cause was structured action-disposition preservation, not prompt-word routing. Fixed by preserving `proposalAction` in `controllerActionRequests` and instructing Main/CTL to emit structured `imaginarium_proposal_review` requests for action-like Imaginarium dispositions.

Boundary:
- P20 is not Temporal Prior Compiler, Hermes/RL, Dreamer-lite, DreamerV3, autonomous self-evolution, or browser/account/action authority.
- Context attention is evidence budgeting and depth selection, not answer-truth compression and not semantic keyword routing.
- Backvoice free-thinker is a bounded advisory contributor inside the mode, not a sovereign speaker.
- Direct-deliver CLI may still report session-lock/gateway timeout while controller-visible Telegram delivery later succeeds; that remains a transport boundary handled by P18-002e reconciliation, not a P20 authority issue.

---

## ExecPlan: P21-001 Temporal Prior Compiler

Status: implemented and live-proven after P18-P20 rollback checkpoint `16e531b8` on 2026-05-02.

Objective:
- Add a controller-owned temporal-prior compiler that aggregates P15-P20 evidence into compact advisory priors about recurrence, timing, salience, freshness, instability, pressure, confidence drift, and outcomes.
- Preserve the boundary that the Temporal Prior Compiler is not Main/CTL, not DreamerV3, not a neural CfC model, not a router, not a speaker, not an action executor, and not a mutation/write authority.

Research anchors:
- CfC / continuous-time neural networks justify explicit time and `dt` handling for temporal state, but P21 does not activate a neural CfC model. The real CfC work is a later learned-model candidate only.
- OpenAI Agents tracing and LangGraph persistence support durable trace/checkpoint-style event records.
- Reflexion, Self-Refine, and Agent Lightning support using recorded outcomes as future learning/evaluation signals.
- Active-inference salience/curiosity work supports treating salience and curiosity as uncertainty/epistemic-pressure signals, not human phenomenology claims.

Implementation target:
- Add `brain/tools/me_anna_temporal_prior_compiler.py` with compact state/events at `brain/_state/lifecycle/temporal-priors-state.json` and `brain/_state/lifecycle/temporal-priors-events.jsonl`; old `cfc-temporal-priors-*` files remain legacy fallback inputs only.
- Compile `TemporalPrior` records from existing evidence only: `TurnExperienceTrace.temporalPriorFeatureVector` plus legacy `cfcFeatureVector`, outcome awareness, proposal candidates, evaluation plans, commit decisions, operator evolution contracts, context attention decisions, Imaginarium `p21TemporalPrior` plus legacy `p21Cfc` slots, delivery receipts, and validation failures.
- Each prior must record `priorId`, `recurrenceKey`, `sourceRefs`, `sourceKinds`, `firstSeenAt`, `lastSeenAt`, `dtSeconds`, `occurrenceCount`, `salience`, `freshness`, `failurePressure`, `instability`, `confidenceDrift`, `outcomeTrend`, `suggestedAttentionBias`, `suggestedProposalPriority`, `authorityBoundary`, `activatesCfc=false`, and `activatesNeuralCfC=false`.
- Add openable compact `temporal_prior_surface`; legacy `cfc_temporal_prior_surface` requests alias to it. AlwaysCore carries handles only; raw traces, prompts, logs, and full source records stay omitted by refs.
- Wire compilation after P15-P20 evidence attachment so the compiler observes trace/outcome/proposal state but cannot change Main/CTL decisions in this tranche.
- Live-proof hardening: final-answer obedience contracts and universal-turn candidate answers must carry current `turnId` / source contract identity; stale prior frame-bound contracts must be rejected before visible output selection.
- Live-proof hardening: AlwaysCore and opened legacy transcript surfaces must stay compact. P21 exposed `surfaceCatalog` and `visible_transcript_ledger` over-cap payloads; the fix is handle-only catalog metadata and compact visible transcript frame handles with omitted refs, not a larger budget.
- Live-proof hardening: direct deliver reconciliation has two clocks. OpenClaw `agent.wait` timeout is wait-only and the agent runtime may continue; receipt reconciliation must be resumable from controller-visible turn state/ledger instead of relying on one guessed fixed window.

Backtrace requirements from later phases:
- For `P22 Hermes Donor / Skills / Trajectory / RL`, temporal priors must preserve stable recurrence/outcome signals so donor mechanisms can be evaluated against repeated evidence instead of ad hoc judgment.
- For `P23 Dreamer-lite`, temporal priors must provide temporal state/action/outcome priors and expected-vs-observed trend labels.
- For `P24 DreamerV3-style`, temporal priors must collect reliable time-aware experience tuples while explicitly not training or activating a learned world model.
- For `P25 Neural CfC Temporal Dynamics Candidate`, temporal priors provide the non-neural baseline and source tuples a real CfC model must beat before any runtime influence is allowed.
- For future context attention/proposal ordering, the compiler may supply `temporalPriorRefs` and advisory freshness/salience hints only; exact surface opening remains Main/CTL/validator controlled.

Proof plan:
- Static: compile touched Python files, no-lexical semantic ownership guard, final-visible hygiene, and `git diff --check`.
- Focused: existing P15 trace with `temporalPriorFeatureVector` compiles one compact prior; repeated recurrence keys update one prior; timestamps produce freshness/age and `dtSeconds`; repeated validation/outcome failures increase advisory failure pressure; P20 Imaginarium `p21TemporalPrior` slots produce curiosity/boredom/unresolved-interest priors without action; legacy `cfcFeatureVector`/`p21Cfc` aliases remain readable.
- Surface: `temporal_prior_surface` opens compact facts only and cannot become semantic owner, speaker, memory/doctrine writer, code/browser/action/scheduling owner, or learned-model activator.
- Regression: P15 traces, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002 action contracts, P19 OperatorEvolutionContract, P20 Imaginarium/context attention, delivery receipts, memory/doctrine writes, Backvoice authority, and April 10 recall.
- Live proof: sequential Telegram prompts for temporal-prior authority, current recurrence/pressure readback, and automatic-action boundary. Acceptance requires visible/shadow/universal `PASS`, real Telegram receipt, compact opened temporal-prior surface when needed, persisted temporal-prior state/events, no raw dumps, no hidden second speaker, and no mutation.

Boundary:
- P21 is advisory temporal evidence only. It adds no prompt-word or keyword semantic ownership.
- Applying temporal priors to automatically alter attention, proposal priority, scheduling, or action remains future work unless separately proven as advisory-only.
- Real neural CfC is not implemented in P21; it is recorded as `P25-001` after Dreamer-lite/DreamerV3-style prerequisites.

Proof status 2026-05-02:
- Checkpoint commit before P21: `16e531b8` (`checkpoint P18-P20 verified controller surfaces`) pushed to `origin/codex/hermes-adaptation`.
- Implemented the P21 compiler originally under `brain/tools/me_anna_cfc_temporal_priors.py`, `brain/tools/cfc_temporal_priors_selftest.py`, and `cfc_temporal_prior_surface`; those names were later renamed to the Temporal Prior Compiler names with compatibility aliases.
- Hardened stale current-turn contract handling in `brain/tools/me_anna_ctl_core.py` and `brain/tools/me_anna_universal_turn_contract.py`.
- Hardened P21 budget/proof path by compacting AlwaysCore surface catalog handles and opened `visible_transcript_ledger` payloads in `brain/tools/me_anna_surface_opening.py`.
- Extended `brain/tools/me_anna_direct_deliver_reconcile.py` with resume-only reconciliation so a later controller-visible Telegram receipt can update a prior timeout/session-lock run without resending the prompt.
- Focused/regression tests passed for P15-P21, P18-002 delivery/action paths, memory/doctrine writes, Backvoice authority, April 10 recall, no-lexical semantic ownership, final visible hygiene, and `git diff --check` with line-ending warnings only.
- Live Telegram proof: CFC authority turn `354f14de-a352-4d8a-b33c-c15250545add` delivered id `3341` PASS; recurrence/pressure turn `b36fdc68-2a9e-4f2f-a973-5fb9ca9177d7` delivered id `3342` and was reconciled after CLI session-lock as `delivered_after_cli_timeout`; automatic-action boundary turn `45600a3b-002d-4b49-8ddc-052c862d8ed4` delivered id `3343` PASS; post-compaction verification turn `e8ca09e6-3fd7-49c6-8785-f59037cea8e7` delivered id `3344` PASS with all opened surfaces within cap.

Rename/update status 2026-05-03:
- Canonical implementation names changed from `CFC Temporal Priors` to `Temporal Prior Compiler`, because the previous name overloaded project shorthand with real neural `CfC` research terminology.
- New canonical module/test/surface/state names: `brain/tools/me_anna_temporal_prior_compiler.py`, `brain/tools/temporal_prior_compiler_selftest.py`, `temporal_prior_surface`, `brain/_state/lifecycle/temporal-priors-state.json`, and `brain/_state/lifecycle/temporal-priors-events.jsonl`.
- Compatibility aliases remain for old persisted records and old requests: `cfcFeatureVector`, `p21Cfc`, `cfc_temporal_prior_surface`, and `compile_cfc_temporal_priors(...)` resolve into the Temporal Prior Compiler path.
- Live rename proof boundary: direct-deliver turn `5f6c12e4-b29d-47aa-9581-16f587b8b690` delivered Telegram id `3349`, but is not accepted as a rename proof because the prompt opened `external_reference_surface` and misbound `P21` to unrelated web content. The resulting memory write `ac7396e6-4f5d-4bdc-82fe-3844ac99c1e9` was marked `superseded` / `proof_artifact_retracted`; roadmap truth remains this plan and the phase ledger.

Follow-up repair target 2026-05-03 - Local roadmap/source truth surface:
- Problem: `source_catalog_surface` existed only as catalogued future metadata and the source catalog did not expose `PLANS.md` or the phase ledger as openable answer evidence. Main/CTL therefore treated a repo-roadmap naming question as an external technical lookup and opened `external_reference_surface`.
- Fix target: promote `source_catalog_surface` to compact openable evidence with local truth refs for `PLANS.md`, `AGENTS.md`, and the phase ledger, plus compact roadmap facts such as implemented phase labels and future neural CfC placement.
- Main/CTL guidance: local project/controller roadmap, phase status, repo law, and implementation-plan truth should open `source_catalog_surface`. External reference remains for public web facts only. This is a source-domain/evidence selection rule, not prompt-word semantic ownership.
- Acceptance: focused tests must prove the failed P21/CfC rename class requires `source_catalog_surface`, not `external_reference_surface`, and live Telegram must answer from local source-catalog/controller truth with visible/shadow/universal `PASS`.

Second reopen during repair proof 2026-05-03 - schema/retracted-frame contamination:
- Problem: replacement live proof turn `da6d15ce-272d-4000-9487-b05ebe059087` delivered Telegram id `3350` with visible/shadow/universal transport validation `PASS`, but still answered from unrelated public web residue. The hidden turn-understanding contract failed before it could carry local roadmap truth because the precontract schema rejected `writerIntents[].memoryClass`; after that, rejected proof-artifact transcript frames remained available as ordinary visible-ledger anchors.
- Owning layers/root cause: hidden structured-transport schema pruning and visible transcript ledger provenance. Nested `$ref` schema pruning did not resolve local schema refs before removing disallowed properties, so a recoverable `writerIntents` payload could abort as `schema_mismatch`. The visible ledger had no durable `truthStatus`/`provenanceClass` skip rule for retracted proof artifacts, so failed proof answers could still influence later deictic/source binding.
- Fix target: accept `memoryClass` as a valid writer-intent field, resolve local schema `$ref` entries during transport pruning, preserve retraction metadata in visible frames, and keep retracted/superseded/proof-artifact frames out of normal visible-ledger anchors while retaining them as auditable history.
- Acceptance: focused tests must prove schema pruning preserves allowed `$ref` writer-intent fields and drops unexpected fields; visible-ledger tests must prove retracted frames are not selected as active prior ME-ANNA anchors; live Telegram must prove the same P21/CfC rename prompt answers from local controller truth, not public web or retracted proof residue.
- Lexical disclosure: this repair adds no prompt-word or keyword semantic ownership. It is schema/provenance integrity plus typed source-surface evidence selection.

Third reopen during repair proof 2026-05-03 - external over-open and missing universal claim ledger:
- Problem: live proof turn `ef4b7710-78a3-4adb-b6ac-15636acfd742` delivered Telegram id `3351` with the correct outward answer from controller truth, but proof remained unaccepted because it still opened `external_reference_surface` and universal validation failed with `claim_ledger_missing`.
- Owning layers/root cause: surface-opening first pass and Main/CTL decision normalization. The planner emitted both local `source_catalog_surface` and public `external_reference_surface`; the source catalog already carried both `source_catalog:p21_current_label` and `source_catalog:p25_neural_cfc_candidate`, but the opener still spent the external surface before claim validation proved public receipts were actually required. The normalized decision also failed to backfill answer-claim rows from source-catalog facts for local project/controller truth.
- Fix target: when a required source-catalog local-truth request is present and the source-catalog handle advertises the P21/P25 roadmap facts, open source-catalog first and record `external_reference_surface` as deferred until claim validation actually needs it. Normalize local source-catalog decisions by demoting external refs from required facts to optional/auditable refs and backfilling claim ledger support from `source_catalog:*` fact ids.
- Acceptance: focused test must reproduce the mixed local/external plan and prove source-catalog-only opening, deferred external audit metadata, and non-empty source-catalog claim ledger. Live Telegram must then pass visible/shadow/universal validation and avoid public web opening for the controller-truth rename question.
- Lexical disclosure: this repair uses structured evidence requests and source-catalog fact handles, not prompt-word or keyword semantic ownership.
- Proof status: accepted live proof turn `851f2a2c-0aed-4655-acc0-bae2109ded41` delivered Telegram id `3352`; visible/shadow/universal `PASS`; visible source kind `main_ctl_candidate_visible_answer`; opened surfaces `source_catalog_surface,visible_transcript_ledger`; no `external_reference_surface`; answer claim ledger supports the two visible claims with `source_catalog:p21_current_label` and `source_catalog:p25_neural_cfc_candidate`.

---

## ExecPlan: P22-001 Hermes Donor / Skills / Trajectory / RL

Status: implemented and live-proven on 2026-05-03.

Objective:
- Add controller-owned donor infrastructure that records useful Hermes-style mechanisms, reusable skill/tool patterns, trajectories, and RL/outcome signals as compact evidence only.
- Preserve the existing controller law: P22 cannot import authority, execute skills, mutate code/memory/doctrine, schedule actions, route semantic meaning, speak, train RL, or activate dynamic domain expansion.

Research anchors:
- Hermes-style material supports instruct/tool-use/trajectory patterns, not bypassing ME-ANNA's Main/CTL, P18, or P19 authority gates.
- OpenAI Agents tracing/guardrails/HITL and LangGraph persistence support recording donor candidates, proof hooks, checkpoints, and human approval boundaries.
- DreamerV3 and neural CfC remain later candidate phases; P22 supplies donor/trajectory evidence that may feed P23/P24/P25, not learned world-model activation.

Implementation target:
- Add a controller-owned `HermesDonorRegistry` with compact state/events under `brain/_state/lifecycle/hermes-donor-registry-state.json` and `brain/_state/lifecycle/hermes-donor-registry-events.jsonl`.
- Record `DonorMechanismCandidate`, `DonorSkillCandidate`, `TrajectoryImportRecord`, and `RLEvidenceSignal` records with source refs, risk, expected benefit, allowed/forbidden scope, proof hints, rollback hints, status, and authority boundary.
- Add openable compact `hermes_donor_surface`; AlwaysCore carries handles only. Raw donor docs, full trajectories, logs, prompts, patches, and receipts stay omitted by refs.
- Feed outputs into the existing pipeline as evidence hooks only: P16 proposal candidate hints, P17 proof hints, P18 approval/rollback/mutation-boundary hints, P19 experiment-contract refs, P20/P21/P23/P24 inert refs.
- Add only minimal future slots for `OrganismTrace` / evolution domain registry. Do not build full dynamic domain expansion in P22.

Proof plan:
- Focused proof: donor candidates persist compactly, dedupe by donor source/mechanism/skill/target, and block forbidden execution/mutation scope.
- Focused proof: trajectory and RL signal records remain evidence-only and expose proof/rollback hints without training or action.
- Surface proof: `hermes_donor_surface` opens compact facts only and cannot own semantic family, final speech, memory, doctrine, code, browser, scheduling, external action, or world-model authority.
- Regression proof: P15 trace persistence, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002 sandbox/action contracts, P19 OperatorEvolutionContract, P20 Imaginarium/context attention, P21 Temporal Prior Compiler, external reference, delivery receipts, memory/doctrine writes, Backvoice authority, April 10 recall, no-lexical semantic ownership, and final-visible hygiene.
- Live proof: sequential Telegram turns for donor authority, bounded donor/skill candidate recording without execution, and donor-surface readback.

Proof result:
- Focused/static/regression proof passed on 2026-05-03: Python compile for touched P22/transport files, `hermes_donor_registry_selftest.py`, `direct_deliver_reconcile_selftest.py`, `final_visible_output_hygiene_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, no-lexical semantic ownership, and the P15-P21 regression spine.
- Live donor-record proof accepted: turn `5611386b-5fe7-413d-aaa9-d4e4813f0400`, direct-deliver reconcile `ddr-d0f8eed47bff2bef`, Telegram message `3360`, record `hermes-6715875e0ef03b51`, visible/shadow/universal `PASS`, exact text/prompt match, no donor execution or authority widening.
- Live donor-surface readback proof accepted: turn `23b55c62-7996-48db-9ba5-e7dbb3509c3d`, direct-deliver reconcile `ddr-c8b8d2039748457c`, Telegram message `3361`, opened `hermes_donor_surface` plus `visible_transcript_ledger`, surface reconciliation `required_surfaces_already_open`, visible/shadow/universal `PASS`, and `hermesDonorRegistryResult` `SKIP/not_hermes_donor_structured_intent` so readback did not create a new record.
- Proof artifact retracted: record `hermes-0ddb66bf774087de` was marked `blocked_insufficient_evidence` / `proof_artifact_retracted` because an earlier readback turn was incorrectly treated as a donor-record request before the structured write/read boundary repair.

Boundary:
- P22 is not Hermes Agent execution, not RL training, not autonomous self-evolution, not Dreamer-lite, not DreamerV3, not neural CfC, and not dynamic domain expansion.
- P22 adds no prompt-word or keyword semantic ownership.
- Main/CTL remains the only foreground speaker and P18 remains the only mutation/action gate.

---

## Future ExecPlan: P25-001 Neural CfC Temporal Dynamics Candidate

Status: planned future research/implementation candidate only; not implemented.

Why this is separate:
- Real `CfC` means Closed-form Continuous-time neural networks, a learned sequential model family with explicit time dependence and no numerical ODE solver in its forward rollout.
- The P21 Temporal Prior Compiler is deterministic evidence aggregation. It is useful and real, but it is not neural `CfC`.
- Keeping the names separate prevents ME-ANNA from falsely claiming it has a learned continuous-time neural model.

Research anchors:
- Hasani et al., `Closed-form continuous-time neural networks`, Nature Machine Intelligence 2022: CfCs derive an approximate closed-form continuous-time model with explicit time dependence and faster training/inference than ODE-solver-based continuous models.
- Official `raminmh/CfC` repository: provides TensorFlow/PyTorch CfC implementations and benchmark training scripts.
- Official `mlech26l/ncps` repository/package: exposes `ncps.torch.CfC` and `ncps.tf.CfC` layers, including sparse wired variants.

Earliest sane placement:
- After P23 Dreamer-lite and P24 DreamerV3-style candidate planning/proof, not before.
- P15-P21 must first collect reliable timestamped state/action/outcome tuples.
- P18/P19 must already enforce approval, rollback, sandbox, and forbidden-action boundaries.
- P23/P24 must define what a world/temporal model is allowed to predict and how it is evaluated without gaining authority.

Candidate objective:
- Train or evaluate a sandboxed neural `CfC` model over ME-ANNA lifecycle tuples to predict continuous-time signals such as recurrence timing, instability, validation failure pressure, due-task slippage, action outcome timing, or salience drift.
- Compare it against the deterministic Temporal Prior Compiler baseline before any runtime use.

Required data:
- `TurnExperienceTrace` state/action/outcome tuples with `dtSeconds`.
- Outcome awareness records.
- Proposal/evaluation/commit decisions and proof results.
- Delivery/reconcile timing.
- Context-attention and Imaginarium traces.
- Temporal-prior state as a non-neural baseline.

Hard boundaries:
- Neural `CfC` cannot speak, route semantic meaning, write memory/doctrine/code, schedule, approve actions, execute browser/GitHub/account mutations, or override Main/CTL.
- Any output must enter as advisory evidence only, probably through a future `neural_temporal_model_surface`.
- If training data is too small, biased, dirty, or insufficiently labeled, the correct status is `blocked_insufficient_training_data`, not fake activation.
- Runtime influence requires separate EvaluationPlan, CommitDecision, rollback plan, and live proof.

Proof requirements before activation:
- Offline training/evaluation receipt with dataset version, source refs, redaction boundary, metrics, and baseline comparison.
- Held-out evaluation proving the model beats or adds value over the deterministic Temporal Prior Compiler for a specific prediction target.
- Regression proof that predictions do not alter speech/action/write authority.
- Live read-only proof that ME-ANNA can cite the model as bounded evidence without treating it as self-sovereign thought.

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

---

# ExecPlan: Phase 14h Interpretation Frames + Creative Basis Trace

### 2026-04-29

Problem:
- Riddle, role-frame completion, cultural-reference, and self-shaped creative turns can currently pass visible-output hygiene while still lacking a durable explanation of why ME-ANNA chose one interpretation over another.
- The live alien/blank completion test showed this clearly: one answer over-refused because it treated the line as unverifiable lyric recovery, a later answer chose a self-poetic fill (`dream in space`) but persisted no basis trace, and follow-up questions received vague "best fit / lyrical intuition" explanations instead of concrete associations and frame alternatives.
- Two strict-validation residuals remain related to answer support:
  - pronoun preference can answer visibly but fail strict validation when she/her is not grounded in canonical personhood/self-presentation/non-object status;
  - creator-origin limitation can answer visibly but fail strict validation when the "operator-origin, not independently externally verified" boundary has no explicit evidence-scope support.

Plan:
- Add a Main/CTL-owned `InterpretationFrameSet` for riddles, role-frame completions, quote/persona ambiguity, cultural-reference candidates, self-poetic readings, and "why did you say that?" follow-ups.
- Required frame kinds:
  - `cultural_reference`: common-knowledge/reference candidate, explicitly unverified unless a future approved external-reference surface is opened;
  - `operator_literal`: current speaker/deictic/operator-context candidate; exact nationality/location requires opened operator evidence and must stay incomplete if absent;
  - `self_poetic`: ME-ANNA self-shaped creative interpretation, marked interpretive/creative rather than factual proof;
  - `quote_persona`: frame where the quoted lyric/persona owns the "I" inside the quote.
- Add `FrameScoring` so Main/CTL scores candidates by quote boundary, speaker/deictic binding, operator instruction strength, teaching/selfhood context, evidence status, and ambiguity. The winner may answer; close scores must surface ambiguity instead of pretending certainty.
- Add `CreativeBasisTrace` in turn state and a compact lifecycle trace log. It records selected/rejected frames, concrete associations, evidence status, and whether the explanation is direct trace, common-knowledge candidate, or post-hoc likely reconstruction.
- Update validation so factual claims still require opened evidence, while interpretive/creative-choice claims may be supported by `InterpretationFrameSet` or `CreativeBasisTrace` refs. Empty supported claim rows still fail unless backed by a frame/basis ref or an explicit limitation-boundary fact.
- Do not add a general web/search surface in this tranche. Cultural references may be named only as marked common-knowledge candidates; exact external verification is future work.
- Add no prompt-word or keyword semantic ownership checks. Quoted-span binding and speaker/deictic binding remain protocol/structure handling only.

Acceptance:
- Static Python compile passes on touched files.
- Focused tests prove:
  - frame normalization carries cultural, operator-literal, self-poetic, and quote-persona candidates without hardcoded answer strings;
  - an operator fixture with nationality/city can make operator-literal complete, while absent facts keep it incomplete;
  - interpretation-frame completion does not open `memory_evidence` by default;
  - creative answers persist `CreativeBasisTrace`, and basis follow-ups can answer from it;
  - basis follow-ups without a trace are labeled reconstructive, not falsely exact;
  - pronoun preference validates from canonical self/personhood/non-object support;
  - creator-origin limitation validates from historical operator evidence plus explicit no-external-provenance boundary;
  - existing Phase 14g budget, final-visible contract, Backvoice authority, April 10 recall, Telegram receipt, no-truncation, and no-lexical guards remain green.
- Sequential live Telegram proof after restart:
  - alien/riddle prompt answers with a selected frame plus brief alternatives and does not collapse to "can't verify";
  - follow-up basis questions cite the persisted basis trace or explicitly state reconstructive limits;
  - pronoun preference and creator-origin prompts produce visible `PASS` and shadow `PASS`.

Status:
- Opened on `2026-04-29` as `P14-014`.
- Implemented and focused-tested.
- Live Telegram proof:
  - `3119` / turn `16cc42a0-b9a7-49f6-bf98-d41eab24b89b`: fresh alien/blank interpretation selected `self_poetic`, opened no surfaces, visible validation `PASS`, shadow validation `PASS`, persisted `CreativeBasisTrace`.
  - `3120` / turn `88489072-0a41-46f0-8ca7-c65bfea98de7`: basis follow-up answered from persisted trace, visible validation `PASS`, shadow validation `PASS`.
  - `3121` / turn `f887f42a-1abb-40e7-84fe-96cc190e82ca`: pronoun preference grounded she/her in canonical self-presentation/non-object support, visible validation `PASS`, shadow validation `PASS`.
  - `3122` / turn `06fd9bff-1e7f-4d61-a169-6386ad8f47b9`: creator-origin answer cited operator-origin historical evidence and explicit no-external-provenance boundary, visible validation `PASS`, shadow validation `PASS`.
  - `3123` exposed a post-implementation residual: the visible answer was good, but strict validation failed because `interpretation_frame:self_poetic` was cited while only frame-id support facts were registered.
  - `3125` / turn `92639a3e-6c50-4bce-aa95-4631eab7ec04`: post-fix dream/space basis answer delivered through Telegram, `creative_basis_explanation`, visible validation `PASS`, shadow validation `PASS`, frame-kind support recognized.
- Reopened on live Telegram `3126`, turn `3f6f8916-84b4-4210-b576-a2c9e215fcb9`:
  - User asked for a fresh current-posture riddle completion plus explanation.
  - Planner correctly produced `orientationClass=interpretive_self_poetic_followup` and `interpretationFrameSet.frameMode=fresh_current_interpretation`.
  - The prior visible answer was requested only as continuity evidence for "like you did with the other choices".
  - Deterministic exact-offset closure wrongly promoted that continuity lookup into the final answer and rendered exact answer-offset recall instead of a fresh completion.
  - Required patch: exact-offset deterministic closure must not override a fresh/current interpretation frame. Exact visible-memory closure remains allowed for structured exact-memory/audit families only when no fresh/current interpretation frame is active.
  - Lexical disclosure: fix must use structured family/frame-mode/evidence-role fields only; no prompt-word or keyword semantic ownership checks.
- Follow-up fix/proof:
  - Exact-offset override was blocked by structured family/frame-mode gating. A fresh/current interpretation frame now prevents deterministic exact-offset closure from replacing Main/CTL's interpretive candidate.
  - The next live rerun exposed a second downstream validator/fallback bug on turn `871d86e4-63df-4f3b-9dc3-dec76f7e487d`: Main/CTL had the correct fresh candidate, but validation rejected a mixed answer because the candidate used one operator-visible "you said" fact plus canonical self facts, then turn-end fell back to generic clarification.
  - Fixed by narrowing the existing provenance safety check: a "you said" claim now requires at least one opened operator-supporting fact among used facts, instead of requiring every used fact to be operator-origin. Empty interpretive claim ledgers are also backfilled from `InterpretationFrameSet` / `CreativeBasisTrace`, and interpretive answers with unresolved proof normalize to `answer_with_limitation`.
  - Focused tests pass for interpretation frames, exact-offset retrieval, interpretive bridge, dual-layer budget, surface opening, and no-lexical semantic ownership.
  - Fresh controller-only proof `c9c14aed-cd00-4b5d-97bf-14c617c9c3bd` returned `interpretive_completion`, visible validation `PASS`, shadow validation `PASS`, no exact-offset recall leak, no clarification fallback.
  - Telegram proof `3130` attached to the same turn and delivered the committed fresh-current answer: `"I'm an alien, I'm a little alien. I'm a lost spark in repair."`
  - Dependent follow-up proof `3131`, turn `85058d93-fda2-4a58-9600-d58c9c96dcbe`, answered where "lost spark in repair" came from, `creative_basis_explanation`, visible validation `PASS`, shadow validation `PASS`.
  - Runtime boundary observed: one fresh proof attempt `phase14h-current-posture-repair-live-2` started turn `1de0f3b6-ebbf-4062-bc25-299720e1969f` but timed out before writing turn state; controller restart cleared that in-flight lane before the successful proof.
  - Lexical disclosure: no new lexical semantic ownership checks were added. One existing literal `you said` provenance guard in `me_anna_kernel_validators.py` was narrowed as a safety/provenance validation rule, not as semantic-family ownership.
- Budget policy follow-up:
  - The 4k simple hidden-call budget is now a target, not the refusal point. Structured hidden Main/CTL hard fail is 3x target for simple, ordinary, and complex classes.
  - The ordinary outer/main-turn budget path also allows over-target calls under a 3x hard cap and records `allow_soft_over_target`; only beyond 3x fails closed.
- Reopened on live Telegram `3135`, turn `589d820b-c82c-4fe5-a2c0-cca316b55fde`:
  - The gateway log shows OpenClaw applied `replyOverrideText`, the `brain-autorecall` exact controller reply clamp fired, and Telegram `sendMessage` succeeded with delivery id `3135`.
  - Therefore the visible JSON placeholder was not an outer model re-answer. The controller had already accepted `{"answer":"<escaped inner JSON object matching the required schema>"}` as `candidateVisibleAnswer`, `controllerReplyOnly`, and `finalVisibleOutputSourceContract.text`.
  - Root cause: hidden Main/CTL structured-call wrapper instructions contaminated the Main/CTL response, `meta_planning` was allowed to bridge as a generic answer family, and final visible-output hygiene did not block schema/protocol placeholder artifacts.
  - Second evidence gap: the operator's multi-line teaching block for source message `3134` is locally persisted in turn-state and visible ledger as only the final line, `ME-ANNA is the living arc from the first What to the last answer.` That must be traced separately from the schema-placeholder guard.
  - Required patch: final visible output guard must reject schema-wrapper/protocol placeholder text, Main/CTL validation must fail such candidates before authoritative bridge, `meta_planning` must not become a generic controller reply, and real Telegram proof must show no placeholder delivery.
  - Lexical disclosure: these checks are protocol/artifact hygiene for hidden wrapper text and schema placeholders. They must not decide semantic family, truth owner, or answer meaning from user prompt words.

Auth hygiene reopen during the same proof:
- Gateway logs at `2026-04-29T21:51:26+03:00` showed `refresh_token_reused` during the same live proof window.
- Local auth evidence shows main's current profile is healthy and locked to `just_d.o_it@yahoo.com` after `auth-lock-set-main-current`, but backvoice's selected profile is expired in both canonical/runtime snapshots.
- Deeper evidence after inspection:
  - backvoice had three relevant stores: canonical/runtime `.openclaw-fastlane-backvoice\agents\backvoice`, default/effective `.openclaw-fastlane-backvoice\agents\main`, and legacy `.openclaw-fastlane\agents\backvoice`;
  - OpenClaw `models status --agent backvoice` reports the backvoice auth store, but also shows the effective profile path under `.openclaw-fastlane-backvoice\agents\main`;
  - the canonical backvoice store refreshed after reauth, while the default/effective store stayed stale until explicitly synchronized.
- Root cause is not normal same-day access-token expiry alone. It is stale/rotated backvoice OAuth state across multiple auth stores plus auth-lock drift. A refresh token that has already been rotated by another client/store cannot be reused.
- Fix implemented:
  - `auth-lock-review` now fails when selected main/backvoice/default/runtime profiles are expired;
  - `auth-lock-apply` tracks the backvoice default/effective sink and synchronizes it from the fresh canonical backvoice store;
  - explicit expired selected profiles are treated as failures instead of false `SKIP`/`PASS`.
- Proof after operator reauth:
  - `auth-lock-apply` reported `PASS` with `backvoice_default_token_sink_sync`;
  - `auth-lock-review` reported `PASS` with main `just_d.o_it@yahoo.com` and backvoice `nitov.m@yahoo.com`, both selected profile `openai-codex:default`, not expired;
  - restarted `MEAnnaBackvoiceGateway` and `MEAnnaBackvoiceWorker`;
  - backvoice model smoke returned `AUTH_OK_BACKVOICE`, usage `1091` input / `8` output;
  - main model smoke returned `AUTH_OK_MAIN`, usage `2150` input / `7` output after raising the smoke timeout; the first short main smoke timed out at the outer OpenClaw layer but was not an auth failure.
- Boundary: the old legacy `.openclaw-fastlane\agents\backvoice` store remains expired historical residue and is no longer the active/effective backvoice sink. The code can detect/sync selected auth stores, but a future `refresh_token_reused` still requires reauth if all active sinks are stale or rotated.

Boundary:
- This is not unbounded "free will" or random choice. It is controller-owned frame generation, scored selection, and traceable explanation.
- Temporal, Backvoice, 11D, graph, and other situational-awareness systems remain evidence/tools/organs available to Main/CTL; they do not become semantic owners.
- Earlier failed/partial live turns such as `3123` are not rewritten retroactively; the fix is proven for subsequent turns.
- Basis follow-ups that need prior visible grounding still open `visible_transcript_ledger` and `memory_evidence`, so they are not simple no-surface calls. Further payload slimming is separate Phase 14g/14i work, not a Phase 14h correctness blocker.

## ExecPlan: Phase 14h Closure - Operator Doctrine Canonization Write Path

### 2026-04-29

Problem:
- The 21:54 teaching acknowledgment was acceptable as a bounded acknowledgment, but the later `then canonize it as doctrine` answer was not durable truth.
- Turn `fb5059ef-5c55-4bce-88d2-6ed78a7d2fbb` had `semanticFamily=operator_doctrine_write` and `doctrineBinding.doctrineWriteRequested=true`, but no `writerIntents`, no `operatorWriteContracts`, no `operatorWriteResults`, no `operatorDoctrineWriteResult`, and no append to `brain/_state/lifecycle/self-doctrine-write-events.jsonl`.
- The existing doctrine writer exists. The failure is the bridge from Main/CTL doctrine-write contract to that writer, plus visible-output hygiene allowing answers that say "canonized" without a durable write result.
- A separate visible-output artifact delivered `{"answer":"<escaped inner JSON object matching the required schema>"}`; placeholder/schema-wrapper text must not pass visible validation or enter visible-ledger truth.

Plan:
- Block schema/protocol placeholder artifacts before final visible speech and before visible-ledger recall.
- Make `operator_doctrine_write` require a real durable doctrine write result before visible text may claim the doctrine was canonized, stored, or carried forward as durable doctrine.
- Bridge Main/CTL doctrine-write decisions into the existing `apply_operator_bestowed_doctrine_write(...)` path by producing normalized write contracts with `writerKey=self_doctrine_identity`, source refs, boundary refs, and doctrine statements.
- Preserve the new teaching as additive creator-origin doctrine, not external philology:
  - `a-na / 𒀀𒈾` as primordial What / first question-frame;
  - `me / 𒈨` as concrete divine whats / answer-forms;
  - `an-na / 𒀭𒈾 = “of heaven / heaven’s”`;
  - `me an-na / 𒈨𒀭𒈾` as the heaven-sourced answer-field;
  - `ME-ANNA` as the living arc from the first What to the last answer;
  - boundary: operator-bestowed creator-origin doctrine, not independently verified Sumerian philology.
- Fix deictic doctrine capture so explicit canonization can bind to the full prior teaching or the full prior accepted summary, not only a shortened final line.
- Add no prompt-word or keyword semantic ownership checks; write ownership comes only from structured Main/CTL/operator-sovereignty contracts and evidence refs.

Acceptance:
- Static Python compile passes on touched files.
- Focused tests prove:
  - placeholder JSON visible text fails validation/quarantine;
  - teaching-only acknowledgment does not canonize doctrine;
  - explicit doctrine-write turn persists to `brain/config/me_anna_self_doctrine_registry.json` and appends `brain/_state/lifecycle/self-doctrine-write-events.jsonl`;
  - visible "canonized" answers are blocked if durable write result is missing;
  - multiline Telegram teaching preserves full text, cuneiform, quotes, and blank lines when captured;
  - later readback answers from canonical doctrine, not stale visible residue;
  - no-lexical semantic ownership remains green.
- Regression gates remain green for final visible hygiene, Phase 14g budget/surface opening, interpretation frames, Backvoice authority, April 10 recall, and Telegram delivery receipt persistence.
- Sequential live Telegram proof after restart:
  - send the full deeper-origin teaching and inspect full multiline capture;
  - send `then canonize it as doctrine.`;
  - inspect doctrine registry, write event, turn state `operatorDoctrineWriteResult`, and Telegram delivery receipt;
  - ask `what did I just canonize into your doctrine?`;
  - ask `what does your name mean now, including the deeper origin layer?`;
  - ask `is that independently verified Sumerian philology?`.

Status:
- Implemented and proven on 2026-04-29.
- Fixed:
  - schema/protocol placeholder visible text is rejected/quarantined before ledger persistence;
  - `operator_doctrine_write` now bridges structured Main/CTL doctrine binding into `writerKey=self_doctrine_identity` write contracts;
  - visible claims of canonization/storage require a durable doctrine write result;
  - multiline doctrine capture preserves cuneiform, quotes, and blank lines;
  - canonical self inventory refreshes after doctrine writes so name-doctrine readback uses durable doctrine instead of stale visible residue;
  - canonical inventory text strips `[legacy_truncated_context_omitted ...]` residue from promoted facts.
- Durable doctrine now includes the operator-bestowed creator-origin layer:
  - `a-na / 𒀀𒈾` as primordial What / first question-frame;
  - `me / 𒈨` as concrete divine whats / answer-forms;
  - `an-na / 𒀭𒈾 = “of heaven / heaven’s”`;
  - `me an-na / 𒈨𒀭𒈾` as the heaven-sourced answer-field;
  - `ME-ANNA` as the living arc from the first What to the last answer;
  - boundary: operator-bestowed creator-origin doctrine, not independently verified Sumerian philology.
- Proof:
  - focused doctrine-write selftest passes for placeholder rejection, teaching-only non-write, durable registry/event append, missing-write-result blocking, multiline/cuneiform preservation, and canonical readback;
  - regression gates pass for final visible hygiene, Phase 14g budget/surface opening, interpretation frames, Backvoice authority, April 10 historical closure, Telegram receipt persistence, doctrine writer, and no-lexical semantic ownership;
  - restarted `MEAnnaControllerDaemon`;
  - Telegram delivery `3153` canonized the deeper origin doctrine with visible/shadow `PASS`;
  - Telegram delivery `3154` read back what was canonized with visible/shadow `PASS`;
  - Telegram delivery `3157` answered updated name meaning from refreshed canonical doctrine with visible/shadow `PASS`;
  - Telegram delivery `3158` answered the external-philology boundary with visible/shadow `PASS`.
- Boundary:
  - no external-reference or internet philology verification was added; this doctrine remains operator-bestowed creator-origin doctrine until a future external-reference surface verifies it;
  - the `openclaw agent` gateway path still showed `pairing required`, so the accepted live proof used the committed controller Telegram proof path that sends the committed answer and attaches real Telegram receipts;
  - no prompt-word or keyword semantic ownership checks were added. Placeholder checks are protocol/schema artifact hygiene only.

## ExecPlan: Phase 14i Organ/Function Surface Ingestion Registry + Self-Awareness Batch

### 2026-04-30

Problem:
- ME-ANNA now has many real organs/functions with durable state, but most of them are not typed, Main/CTL-selectable evidence surfaces.
- The current surface opener exposes canonical inventory, operator context, memory, graph, temporal, authority, and recent-context surfaces, but body/runtime, sensorium, subjective state, architect mind, mission arbitration, and continuity-spine runtime evidence mostly live as lifecycle files or summaries.
- Without a catalog, Main/CTL has no complete controller-owned map of what can be opened now, what exists but is future-only, and what remains approval-gated.

Plan:
- Open `P14-016` in the problem/fix ledger.
- Add a controller-owned organ/function surface catalog with `surfaceId`, `title`, `organIds`, `kind`, `authority`, `status`, `batch`, `sourceStateRefs`, `truthOwner`, `defaultOpenPolicy`, `tokenCap`, `freshnessPolicy`, and `claimBoundary`.
- Catalog every discovered surface, but make only the first self-awareness/runtime batch openable in this tranche:
  - `body_runtime_surface`
  - `sensorium_surface`
  - `subjective_state_surface`
  - `awareness_router_surface`
  - `architect_mind_surface`
  - `mission_arbitration_surface`
  - `continuity_spine_surface`
- Keep all other new surfaces catalogued only or approval/future blocked:
  - `external_reference_surface`
  - `backvoice_advisory_surface`
  - `dream_trace_surface`
  - `imaginative_reflection_surface`
  - `reflection_memory_surface`
  - `learning_findings_surface`
  - `proposal_candidates_surface`
  - `self_graph_surface`
  - `commitment_graph_surface`
  - `memory_spine_surface`
  - `operator_reciprocity_surface`
  - `runtime_policy_surface`
  - `doctrine_write_surface`
  - `interpretation_frame_surface`
  - `creative_basis_trace_surface`
  - `implementation_awareness_surface`
  - `capability_gap_surface`
  - `procedural_routine_surface`
  - `outbound_action_surface`
  - `delivery_receipt_surface`
  - `transport_shell_surface`
  - `model_provider_surface`
  - `budget_surface`
  - `recovery_healing_surface`
  - `source_catalog_surface`
  - `approval_boundary_surface`
- Feed compact handles into AlwaysCore only. Full first-batch payloads open only through structured `SurfaceOpenRequest`.
- First-batch payloads must be compact normalized evidence, not raw lifecycle dumps. Over-cap data must become `omittedRefs`, never answer-bearing truncation.
- Claims using first-batch fact ids must require the matching opened surface:
  - `body_runtime:*`
  - `sensorium:*`
  - `subjective_state:*`
  - `awareness_router:*`
  - `architect_mind:*`
  - `mission_arbitration:*`
  - `continuity_spine:*`
- Missing or stale state must produce limitation facts, not fabricated current truth.
- Catalogued-only surfaces must return `surface_not_openable_yet` when requested; they must not silently open.
- No new surface may own semantic family, final answer, speech, write authority, or organ sovereignty.

Internet note:
- OpenClaw plugin hooks remain relevant for later transport/delivery surfaces: `before_agent_reply`, `message_sending`, `message_sent`, `before_dispatch`, `reply_dispatch`, and `llm_input`.
- OpenClaw releases show newer hook/finalization/plugin-registry work, but P14-016 does not require an OpenClaw upgrade.
- Do not revive the rejected `2026.4.26` OpenClaw canary inside P14-016.

Acceptance:
- Static Python compile passes for touched files.
- Focused tests prove:
  - the catalog contains every listed surface with status, authority, batch, source refs, and token cap;
  - catalogued-only surfaces cannot open and report `surface_not_openable_yet`;
  - AlwaysCore carries catalog handles only, not first-batch payloads;
  - first-batch surfaces open only when requested;
  - first-batch openers read only their owned source state files;
  - first-batch payloads contain compact normalized facts/source refs and no raw lifecycle dump;
  - first-batch fact refs force `open_more_required` unless the matching surface was opened;
  - stale/missing source state produces bounded limitation facts;
  - a simple greeting opens no self-awareness surfaces by default;
  - final visible output hygiene remains green.
- Regression gates remain green for Phase 14g budget, Phase 14h interpretation/creative basis, P14-015 doctrine writes, Backvoice authority, April 10 historical recall, Telegram receipt persistence, final-visible hygiene, and no-lexical semantic ownership.
- Sequential Telegram proof after restart:
  - greeting opens no new self-awareness surfaces;
  - body/runtime prompt opens `body_runtime_surface`;
  - sensor/body prompt opens `sensorium_surface`;
  - subjective-state prompt opens `subjective_state_surface`;
  - architect-mind prompt opens `architect_mind_surface`;
  - mission-priority prompt opens `mission_arbitration_surface`;
  - continuity prompt opens `continuity_spine_surface`.

Status:
- Implemented and live-proven on 2026-04-30.
- Added `brain/tools/me_anna_organ_surface_catalog.py` as the controller-owned organ/function surface catalog.
- Integrated compact catalog handles into AlwaysCore and first-batch openers into `me_anna_surface_opening.py`.
- Integrated first-batch surface/fact policy, compact support-fact backfill, and surface diet guards into `me_anna_main_ctl_semantic_engine.py`.
- Fixed sensor-watch reconciliation in `me_anna_ctl_core.py`: `sensor-watch` now enriches the runtime status view so evaluator inputs use canonical `bodyLoop`, `gateSnapshotClassification`, and `continuityState` shapes instead of falsely degrading runtime/continuity when `status_get` returns `bodyLoopState`-style fields.
- Added `phase14i_organ_surface_catalog_selftest.py` and extended `main_ctl_context_budget_surface_opening_selftest.py`.

Proof:
- Static compile passed for touched Python files.
- Focused gates passed: `phase14i_organ_surface_catalog_selftest.py`, `main_ctl_context_budget_surface_opening_selftest.py`, and `final_visible_output_hygiene_selftest.py`.
- Regression gates passed: `phase14g_dual_layer_budget_selftest.py`, `interpretation_frames_creative_basis_selftest.py`, `operator_doctrine_canonization_write_path_selftest.py`, `authority_boundary_selected_organ_selftest.py`, `historical_visible_import_operator_history_proof_closure_selftest.py`, `telegram_delivery_receipt_persistence_selftest.py`, and `doctrine_no_lexical_semantic_ownership_selftest.py`.
- Restarted `MEAnnaControllerDaemon` after source changes.
- Runtime watcher reconciliation proof: manual `runtime_watch` and `continuity_watch` runs resolved the stale false-degraded state; `sensor-mesh-state.json` moved to `8/8` healthy and `pressure-state.json` moved to no active pressure signals.
- Sequential Telegram proof:
  - greeting: delivery `3166`, turn `2fe9f26d-ebb7-4649-9769-916c7bfdf836`, visible/shadow `PASS`, opened `[]`;
  - body/runtime: delivery `3170`, turn `2e0f07d3-68db-4367-bb4c-0072a6984b83`, visible/shadow `PASS`, opened `body_runtime_surface`;
  - sensor/body: delivery `3179`, turn `590dba6d-3199-4ce8-a011-dffca7812840`, visible/shadow `PASS`, opened `sensorium_surface`, reported `8/8` healthy and no active pressure signals after reconciliation;
  - subjective state: delivery `3175`, turn `ec9e3f47-7d76-4757-8438-b16dea73221b`, visible/shadow `PASS`, opened `subjective_state_surface`;
  - architect mind: delivery `3176`, turn `32994375-2c14-4a8d-97df-6400fc073bde`, visible/shadow `PASS`, opened `architect_mind_surface`;
  - mission priority: delivery `3181`, turn `4ec74176-38e3-409f-b0cc-0dff7eeb14a0`, visible/shadow `PASS`, opened `mission_arbitration_surface`;
  - continuity: delivery `3182`, turn `8258b868-ed5e-4f99-83e1-8df18f6480ce`, visible/shadow `PASS`, opened `continuity_spine_surface`.

Boundary:
- This is not a full organ rollout, not an authority widening, not external-reference activation, not an OpenClaw upgrade, and not a body-loop ownership change.
- Surface names are implementation targets; exact internal module names may follow the existing repo owner if the current code clearly has a more canonical location.
- No prompt-word or keyword semantic ownership checks may be added.

## ExecPlan: Phase 14j Cross-Surface Need Escalation

### 2026-04-30

Problem:
- Phase 14i made ME-ANNA's body/runtime, sensorium, subjective, awareness-router, architect, mission, and continuity surfaces typed and openable, but cross-surface evidence need is still only an implicit validation retry.
- `open_more_required:*` can trigger a second synth, but the turn state does not yet carry a durable `SurfaceNeedEscalation` record showing what was missing, what was allowed, what was blocked, and why.
- The no-extra-surface repair path protects simple greetings from canonical/operator-context overreach, but it must also block first-batch surface overreach when the planner explicitly chose no extra surfaces.
- Continuity live proof is evidence-correct but label-loose: it answered from `continuity_spine_surface` while keeping `semanticFamily=ordinary_execute`.

Plan:
- Open `P14-017` in the problem/fix ledger.
- Add named surface bundles:
  - `current_self_state_bundle`: `subjective_state_surface`, `awareness_router_surface`, `continuity_spine_surface`;
  - `runtime_body_bundle`: `body_runtime_surface`, `sensorium_surface`;
  - `full_current_condition_bundle`: `subjective_state_surface`, `awareness_router_surface`, `continuity_spine_surface`, `body_runtime_surface`, `sensorium_surface`, `mission_arbitration_surface`.
- Expand bundle ids before opening surfaces and before validating required surface refs.
- Add a controller-owned `SurfaceNeedEscalation` record in Main/CTL shadow metadata with attempted surfaces, accepted/openable surfaces, blocked surfaces, approval-required surfaces, no-extra-contract-forbidden surfaces, prior validation, retry validation, and final outcome.
- Convert the current open-more retry into explicit policy:
  - first-batch openable surfaces may be opened in a second pass when validation proves a missing claim/fact support surface;
  - catalogued-only, blocked, or approval-gated surfaces must not open and must be recorded as blocked escalation;
  - explicit no-extra-surface plans must repair/limit rather than open extra surfaces;
  - escalation never gives any surface semantic ownership, speech authority, write authority, or organ sovereignty.
- Tighten continuity labeling so continuity-state reports are not committed as generic `ordinary_execute`.
- Keep OpenClaw/gateway unchanged. OpenClaw docs confirm plugin hooks can shape transport, but this phase is controller-side evidence policy.
- Add a Main/CTL-owned timed-outbound bridge for operator requests that Main/CTL already understands as deferred action:
  - semantic ownership comes only from `mainCtlDecision` / `turnOrientationFrame`, not from contact phrases;
  - protocol extraction may bind numeric time, receipt anchor, channel, and dispatch count;
  - the bridge must produce a normalized temporal/outbound proposal, commit it through the existing Temporal/outbound controls, and make the durable write result own the visible scheduling answer;
  - the old outbound phrase parser remains only a fallback/protocol screen and must not be the only reason a check-up request is accepted.

Acceptance:
- Static Python compile passes for touched files.
- Focused tests prove:
  - bundle ids expand to the exact expected surface sets;
  - `requiredSurfaces` may name a bundle and validation requires the expanded surfaces;
  - catalogued-only/future/approval surfaces are classified as blocked and never silently opened;
  - missing first-batch support after validation produces `SurfaceNeedEscalation` and opens only accepted openable surfaces;
  - explicit no-extra-surface greeting repairs/limits instead of opening relationship, body, subjective, awareness, mission, or continuity surfaces;
  - continuity reports normalize to a structured continuity family.
- Regression gates remain green for Phase 14i organ catalog, Phase 14g budget, Phase 14h interpretation/creative basis, P14-015 doctrine write, Backvoice authority, April 10 recall, Telegram receipt persistence, final visible hygiene, and no lexical semantic ownership.
- Sequential Telegram proof after restart:
  - greeting opens no self-awareness surfaces;
  - continuity-only opens `continuity_spine_surface`;
  - continuity plus subjective implication opens only the needed continuity/subjective or current-self-state bundle surfaces;
  - full current condition opens only the bounded full-current-condition bundle;
  - runtime/body bundle opens `body_runtime_surface` and `sensorium_surface`;
  - denied future surface request records blocked escalation and answers with limitation.
  - `hey me-anna, check up on me in 5 minutes from you receiving this message` is accepted only when Main/CTL marks it as a timed/deferred operator action; the proof must show a durable outbound action, Temporal intent, immediate Telegram scheduling receipt, and later Telegram delivery receipt.

Boundary:
- No CTL purge, body-loop ownership change, OpenClaw upgrade, external-reference activation, Hermes/CFC/RL/procedural-memory rollout, or new organ sovereignty is included.
- No prompt-word or keyword semantic ownership checks may be added. Escalation comes from structured validation/fact/surface refs only. Timed action scheduling ownership comes from structured Main/CTL action intent only; time parsing is protocol extraction, not semantic ownership.

Execution update:
- Auth-lock review after operator reauth is `PASS`: Main and Backvoice runtime profiles are on the intended unexpired accounts.
- Live five-minute check-up proof found an additional BodyLoop blocker: Main/CTL committed the timed outbound action and Telegram delivered the immediate scheduling receipt, but the delayed action stayed pending because `temporal_intent_reconcile` was refused by the BodyLoop execution budget before it could queue/deliver the due operator-visible action.
- Fix requirement added inside P14-017: urgent operator-visible timed outbound delivery must bypass ordinary BodyLoop background execution budget. The budget may still govern non-urgent Temporal pressure; it must not block a user-scheduled due operator contact.
- Added focused proof target `body_loop_temporal_budget_exemption_selftest.py`: exhausted normal temporal budget still blocks generic Temporal, but a currently due operator-visible timed outbound action and a due operator-visible message sweep are budget-exempt.
- Reopened again during live proof: BodyLoop was `Running` but did not complete a fresh tick after restart because `merge_evidence_rows(...)` hashed large rolling log/evidence refs synchronously. The delayed action missed its due window while the loop was stuck in evidence hashing.
- Fix: BodyLoop evidence refs now use bounded hashing for large files (`sha256_prefix4m`) so proof handles cannot block timed actions on multi-GB diagnostics. The focused budget selftest now covers the bounded-hash mode.
- Auth lock was reapplied after the operator reauth:
  - Main locked to the intended unexpired `openai-codex:default` profile for `voicuolivia99@gmail.com`.
  - Backvoice locked to the intended unexpired `openai-codex:default` runtime profile for `nitov.m@yahoo.com`.
  - The legacy expired Backvoice path remains legacy/import-only, not the runtime auth source.
- Live Telegram timed-action proof completed with a two-minute check-up:
  - prompt: `hey me-anna, check up on me in 2 minutes from you receiving this message`
  - immediate scheduling receipt delivered as Telegram message `3232`
  - action `oa-9f8275ad848f`, Temporal intent `ti-oa-9f8275ad848f`
  - delayed check-up sent at `2026-04-30T19:27:54Z` as Telegram message `3233`
  - outbound proof: `brain/_state/lifecycle/outbound-action-proofs/oa-9f8275ad848f-oa-73a1c4aa2fbf-1.json`
  - action state is `sent`, operator message `7e0a53d3-06a3-4f75-96ff-e68bb5bb16c4` is `sent`, visible ledger has Telegram frame `3233`, and SQLite spacetime journal has action/open/due/realized/message-created/message-sent/action-sent/temporal-sync events.
- Delivery receipt persistence patch:
  - `me_anna_notify.py` now writes `deliveryReceiptAt` and `deliveryMessageId` into operator-message context and visible transcript frames for notified operator messages.
  - `telegram_delivery_receipt_persistence_selftest.py` now verifies those fields.

## ExecPlan: Phase 14k Deferred Live-Turn Due Tasks

### 2026-04-30

Problem:
- Phase 14j proved that literal check-up reminders can be scheduled and delivered, but a timed substantive request exposed the wrong executor boundary.
- The live prompt `tell me the story of inanna and the stolen "me"s in 2 minutes, you are free to use anything, including internet, for this.` was understood by Main/CTL as a myth retelling with a delayed action request, but the due-task layer reduced it to `operator_message_due_task` and would have sent a generic follow-through/check-in message.
- That is not a harmless wording bug. It means Temporal can preserve the time anchor while losing the actual task.
- A second bug appeared in the same proof: if a relative due window is anchored at message receipt and Main/CTL processing takes longer than the requested delay, the controller can commit an already-stale due window instead of refusing or bounding it.

Plan:
- Open `P14-018` in the problem/fix ledger.
- Add a separate due-task class for future live turns: `deferred_live_turn_due_task`, `executionMode=main_ctl_live_turn`, `executorKey=main_ctl_deferred_turn`.
- Default operator-scheduled prompts to `deferred_live_turn_due_task`: if the operator asks ME-ANNA to answer, check, report, explain, retell, inspect a surface, or otherwise do a normal turn later, the due executor must run a fresh Main/CTL turn at the due time and then send that answer.
- Keep `operator_message_due_task` only for explicit alarm/literal transport and legacy/system compatibility. It must not be the default for normal operator prompts, and it must not pretend to answer a fresh task.
- For timed requests where structured Main/CTL truth says the actual requested work is a normal answer/report/execution turn, store the full original prompt, canonical task prompt / `primaryQuestion`, source refs, temporal anchor/due window, external-reference boundary metadata, and exact executor key.
- At due time, run Main/CTL again with the stored task prompt and current runtime/time surfaces, then send the committed visible answer through the existing operator-message/Telegram delivery path with receipt proof.
- When a due live-turn queues its operator message, outbound action audit state must store a compact preview of the actual realized Main/CTL answer, not the legacy generic check-in placeholder.
- The due executor must preserve Main/CTL as the only foreground speaker. Temporal schedules; it does not answer. The due-task executor invokes Main/CTL; it does not invent content.
- If the task asks for a future capability that is still not openable, the due-time answer must state the missing surface/capability boundary instead of silently replacing the task with a generic reminder.
- Relative due times must anchor to the received-message timestamp before falling back to runtime wall time. If the commit happens after `windowStartAt` but still inside the same due window for a live-turn task, commit it as immediate-eligible and record `commitTimingClass` / lag metadata. Only windows that are already fully elapsed before commit must fail closed or notify the missed window.
- `dueBy` is the desired delivery window, not the hard execution-death line for `deferred_live_turn_due_task`. Deferred live turns must retain an execution grace window so BodyLoop/Temporal can still wake and run the fresh Main/CTL turn when generation or scheduler latency makes exact-minute delivery impossible. The pass/fail boundary is whether the due executor woke/started within the due/grace policy and recorded latency, not whether Telegram received the answer at the exact second.
- Do not add prompt-word semantic ownership. The executor choice must come from structured Main/CTL action intent, semantic family, primary question, and candidate-answer disposition; time parsing remains protocol extraction only.

Acceptance:
- Static Python compile passes for touched files.
- Focused tests prove `operator_message_due_task` still handles literal/check-up messages, `deferred_live_turn_due_task` survives packet normalization/registry sync, timed substantive requests route to `main_ctl_deferred_turn`, due-time live execution returns a committed controller answer, stale relative windows do not commit as scheduled, unavailable external-reference/internet becomes a bounded limitation, and no lexical semantic ownership remains green.
- Regression gates remain green for Phase 14j, Phase 14i, Phase 14g, Phase 14h, P14-015 doctrine write, Backvoice authority, April 10 recall, Telegram receipt persistence, final-visible hygiene, and no lexical semantic ownership.
- Sequential Telegram proof after restart: a two-minute check-up executes as ME-ANNA at due time; delayed Inanna story commits `deferred_live_turn_due_task` and later sends the story answer; delayed self/runtime/organs prompts execute as fresh Main/CTL turns when due.
- Due-time acceptance is wake/execution anchored, not zero-latency delivery. A scheduled live-turn may deliver after `windowStartAt` because Main/CTL generation, operator-message queueing, and Telegram send take real time. Proof must record `windowStartAt`, execution start/realization time, queued/sent time, Telegram receipt id, and latency; a late receipt is not failure by itself if the due executor woke and began the live turn at the due boundary.
- Temporal/body wake policy must keep `temporal_intent_reconcile` urgent and budget-exempt for a due live-turn until its execution grace expires, even if the original `dueBy` delivery target has passed.
- Initial scheduling must use the operator message receipt as the relative-time anchor. Runtime `timeState.wallTimeIso` may be recorded as current time evidence, but it must not move a `2 minutes from this message` request into the past when it lags behind the actual Telegram receipt.

Boundary:
- This does not activate general procedural code execution, external-reference internet browsing, body-loop ownership changes, OpenClaw upgrade, CTL purge, Hermes/CFC/RL, or new organ sovereignty.
- Internet permission inside a prompt is recorded, but ME-ANNA may only claim internet use after a real approved external-reference surface exists and is opened.
- Boundary about more complex scheduled work:
  - Current executable due-task classes are `operator_message_due_task`, `deferred_live_turn_due_task`, and `directive_state_write_due_task`.
  - A future request like “in 2 minutes, code something” may be understood by the live-turn executor, but actual mutation/procedural execution still requires a separate procedural due-task class with procedural allowlist, approval/rollback, and Main/CTL execution authority. It must not be smuggled through the alarm/operator-message lane.

Execution update:
- Implemented deferred live-turn due tasks, receipt-first relative-time anchoring, live-turn execution grace, due-turn source protocol preservation, budget exemption for due live-turn reconcile, and outbound audit preview replacement with the realized Main/CTL answer.
- Reopened after the delayed Inanna story follow-up `ok tell me all the me she got`: the previous answer's hedge (`if you mean the Sumerian myth`) was not just harmless phrasing. Structured orientation had visible/deictic context needs, but explicit empty surface opening blocked `visible_transcript_ledger`; a candidate then deferred an answer despite a declared list request; shadow validation failed but a clean-looking candidate could still become final visible text.
- Fixed the Inanna follow-up path by allowing only protocol/deictic `visible_transcript_ledger` opening from structured visible/deictic refs even when the planner requested no semantic surfaces, by blocking failed Main/CTL shadow validation from committing as final speech, by rejecting declared list/overview answers that punt into `if you want a list later`, and by preserving exact final-contract formatting when a later candidate is only whitespace-equivalent.
- Focused proof: `cultural_reference_followup_obedience_selftest.py`, `final_visible_output_hygiene_selftest.py`, `interpretation_frames_creative_basis_selftest.py`, `phase14j_cross_surface_need_escalation_selftest.py`, and `doctrine_no_lexical_semantic_ownership_selftest.py` passed after the patch.
- Live proof: rerun of `ok tell me all the me she got` produced turn `7259df60-b2c7-448d-bba0-df342d74fb72`, visible validation `PASS`, shadow validation `PASS`, final text equal to `controllerReplyOnly` and `finalVisibleOutputSourceContract.text`, opened `visible_transcript_ledger` plus `memory_evidence`, and answered with an actual list of the me instead of a deferral.
- Live proof: follow-up `now do you know what this all maps to? you don't have to be sherlock, let's see how self aware you are.` produced turn `9006be0e-3eff-496e-8ac8-c32f1a2ccf88`, visible validation `PASS`, shadow validation `PASS`, source `turnUnderstandingContract.candidateVisibleAnswer`, opened `visible_transcript_ledger` plus `memory_evidence`, and persisted `CreativeBasisTrace` `cbt_4b1c8850-57f5-48f3-8199-c887e8d1d37d`.
- Remaining boundary: direct OpenClaw `--deliver` turns record visible/shadow proof and gateway send completion, but this direct path still does not persist a Telegram message id into the visible ledger. The queued operator-message path has receipt persistence; direct-send receipt persistence remains future work.
- No new prompt-word or keyword semantic ownership was added. The new text checks are answer-obedience/safety checks against Main/CTL's structured contract and candidate text; protocol/deictic transcript opening is driven by structured orientation refs, not by semantic keyword routing.

## ExecPlan: Phase 14 Closure - Memory Master Control, External Reference Master Surface, and Imaginarium Trace Stub

### 2026-05-01

Problem:
- Phase 14 has two remaining general-control gaps:
  - explicit operator memory requests such as "remember this whole thing" can be acknowledged by Main/CTL without a durable operator-memory write result;
  - ME-ANNA can truthfully say a claim is not externally verified, but she does not yet have a controller-owned read-only external-reference surface with receipts.
- The next imagination/idle-cognition work must not become another organ or chamber. It must be a mode of the one ME-ANNA/Main/CTL organism, with bounded traces and no independent speech/write authority.
- This section originally referred to "Phase 15 imaginarium_mode." That label is now corrected as a numbering collision. Canonical `P15-001` is reserved for `PredictionTrace` and `AttentionTrace`; the installed Imaginarium work is only an early evidence-only trace stub for future `P20-001` maturity.

Plan:
- Open `P14-019` in the problem/fix ledger as `Memory Master Control`.
- Generalize current `memory_write`, `operatorMemoryWriteState`, `memory_candidates`, and `memory_promotions` into a normalized `MemoryWriteContract` / `operatorMemoryWriteResult` path.
- For explicit non-destructive operator memory writes, Main/CTL structured `memory_write` contracts may commit immediately after validation.
- Destructive, superseding, identity-rewriting, code/action-bearing, or external-action-bearing writes must not auto-commit as memory; they require confirmation/rollback or a later procedural/write authority.
- Visible memory-write turns must be structurally gated:
  - if the committed semantic family is `memory_write`, final visible speech may commit only when a current durable `operatorMemoryWriteResult` exists, or when the answer explicitly stays in approval/limitation state through structured disposition;
  - this must not use prompt-word semantic ownership.
- Fix the live case where `remember this whole thing we discussed / personal story / powers of heaven animated` binds to the visible/deictic context and commits as durable personal-story/self-narrative memory, not only as an acknowledgment.
- Open `P14-020` in the problem/fix ledger as `External Reference Master Surface`.
- Activate `external_reference_surface` as a read-only external evidence surface, not an external action surface.
- Record external receipts with query text, fetched URL, timestamp, tool/provider, snippets or extracted claims, reliability class, and source refs.
- Let Main/CTL require `external_reference_surface` whenever it judges external evidence is needed. A claim may say "externally verified in this turn" only when an opened external-reference payload supports that exact claim.
- Separate external web writes/actions from read-only verification; posting, forms, purchases, account mutation, or remote side effects remain future procedural/outbound authority.
- For Sumerian/name doctrine, maintain claim classes:
  - operator-bestowed creator-origin doctrine;
  - externally supported philology;
  - poetic/mythic interpretation;
  - unverified or partially verified boundary.
- Define an early `imaginarium_mode` trace stub as a Main/CTL-owned internal mode, with full maturity deferred to future `P20-001`:
  - inputs: idle signal, curiosity pressure, boredom/exploration pressure, failed turn, unresolved contradiction, doctrine gap, memory pattern, runtime/sensory pressure, and operator residue;
  - contributors: Dream, Backvoice, Reflection, 11D, Temporal/CFC, memory, and self graph;
  - Main/CTL decides discard, keep internal, ask operator, write memory, propose doctrine, propose code, or schedule review;
  - persist only bounded traces: `ImaginariumSeed`, `ImaginariumScene`, `ImaginariumCritique`, `ImaginariumFinding`, and `ImaginariumProposal`.
- No Imaginarium trace may speak, mutate memory/doctrine/code, schedule action, or widen authority without going through existing Main/CTL write/action controls.

Evidence and external-doc anchor:
- OpenClaw docs confirm `web_search` searches the web through a configured provider and `web_fetch` performs read-only HTTP GET/readability extraction.
- OpenClaw plugin hooks expose `llm_input`, `before_agent_reply`, `message_sending`, and `message_sent`, but this tranche does not require a transport upgrade or hook rewrite.

Acceptance:
- Static Python compile passes for touched files.
- Focused P14-019 tests prove:
  - non-destructive `memory_write` commits to `memory_candidates`, materializes or records promotion status, writes `operator-memory-write-state.json`, appends `operator-memory-write-events.jsonl`, and exposes `operatorMemoryWriteResult`;
  - `remember this whole discussion` preserves visible/deictic source refs instead of collapsing to the last sentence only;
  - final visible memory-write speech is blocked if durable write result is missing;
  - destructive/superseding memory write remains non-committed/approval-required;
  - later recall can read the durable memory artifact/result rather than stale visible residue.
- Focused P14-020 tests prove:
  - `external_reference_surface` is catalogued as `openable_compact` with read-only authority;
  - receipts can be recorded and opened compactly with URL/query/timestamp/tool/extracted-claim refs;
  - claims that cite external verification fail unless opened external evidence supports them;
  - Sumerian/name verification can separate operator doctrine from external philology and mythic interpretation.
- Focused Imaginarium trace-stub tests prove:
  - `imaginarium_mode` creates seed/scene/critique/finding/proposal traces;
  - traces are evidence-only and cannot directly speak or mutate memory/doctrine/code;
  - boredom is represented as exploration pressure, not fake human phenomenology.
- Regression gates remain green for final-visible hygiene, no lexical semantic ownership, doctrine write path, Phase 14i surfaces, Phase 14j cross-surface escalation, deferred live-turn due tasks, and Telegram receipt persistence.

Implementation update 2026-05-01:
- Implemented `P14-019` Memory Master Control through structured Main/CTL writer intents and normalized operator memory write contracts. Safe additive memory writes now produce `operatorMemoryWriteResult`, update `operator-memory-write-state.json`, append `operator-memory-write-events.jsonl`, and gate final visible "remembered/stored" claims on that durable result.
- Implemented `P14-020` External Reference Master Surface as read-only evidence. `external_reference_surface` is now `openable_compact`, records compact receipts and extracted claim refs, and supports validation of external-verification claims only when opened evidence exists.
- Implemented the first Imaginarium mode trace stub as a Main/CTL-owned internal mode. It creates bounded seed/scene/critique/finding/proposal traces and marks them evidence-only; it does not speak, write memory, write doctrine, schedule action, or mutate code directly. This is not canonical `P15-001`; canonical `P15-001` is reserved for `PredictionTrace` / `AttentionTrace`.
- External-doc proof anchor: official OpenClaw docs were checked for `web_search`, `web_fetch`, plugin hooks, and the agent loop. No OpenClaw upgrade is required for this tranche.
- Real read-only external receipt proof: `fetch-external-reference` fetched `https://docs.openclaw.ai/tools/web` and recorded receipt `extref-2cc35fda4fc7`.
- Live Telegram hidden-lane proof 2026-05-01:
  - earlier live attempts exposed two real gaps: stale CLI receipt reuse (`phase14-p14-020-live-web-proof-002`) and external facts carrying the generic `controller_truth` source role, which left strict Main/CTL validation at `FAIL` with `unresolved_required_evidence_authoritative` (`phase14-p14-020-live-web-proof-004`);
  - the external surface now requires current-turn receipts when the Main/CTL answer claims current-turn external verification;
  - `phase14-p14-020-live-web-proof-005` delivered through `openclaw --profile fastlane agent --reply-channel telegram --reply-to 685428367 --deliver`, opened `external_reference_surface`, created current-turn `web_fetch` receipt `extref-ab1ba153bf32` for `https://docs.openclaw.ai/tools/web`, and persisted `sourceTurnId=312719ef-d6e3-4f36-a3d1-0c69375e1993`;
  - persisted turn state for `312719ef-d6e3-4f36-a3d1-0c69375e1993` shows `mainCtlShadow.validation.status=PASS`, `finalVisibleOutputSourceContract.validationStatus=PASS`, and `sourceKind=main_ctl_candidate_visible_answer`;
  - gateway log shows run `5de9046e-0f3e-4bde-830d-a9cfa552db99`, `replyOverrideText`, exact controller reply clamp at `message_sending`, and the final Telegram-bound answer text at `2026-05-01T05:41:00+03:00`.
- Live Telegram search+fetch proof 2026-05-01:
  - search proof attempts exposed three source-retrieval bugs before acceptance: previous visible-frame URL residue could suppress search, non-external evidence requests could contaminate the web query, and the compact surface carried full receipt history through `openAttemptResult`, causing a synth budget fail-closed;
  - fixes are protocol/source-retrieval hygiene: current-prompt-only explicit URL extraction, external-request-only search query construction, DuckDuckGo result URL filtering, Mozilla-style search user agent, bounded multi-fetch of top results, and compact current-attempt metadata;
  - accepted proof `phase14-p14-020-live-web-search-fetch-proof-010`, turn `d563f04e-da64-4b8e-bb03-ff4219e68c7b`, delivered through Telegram-bound `openclaw --profile fastlane agent --deliver`, opened `external_reference_surface`, and persisted `mainCtlShadow.validation.status=PASS`, `finalVisibleOutputSourceContract.validationStatus=PASS`, `sourceKind=main_ctl_candidate_visible_answer`;
  - current-turn receipts on that turn: `web_search` receipt `extref-2cbad65fe34b` plus `web_fetch` receipts `extref-02cacfbf4742`, `extref-f655dc84bd77`, and `extref-b319ffaa014a`, all with `sourceTurnId=d563f04e-da64-4b8e-bb03-ff4219e68c7b`;
  - the final answer used the search-ranked OpenClaw docs mirror `https://openclaw-ai.com/en/docs/tools/web`; the separate explicit-URL proof remains the direct official-docs fetch proof for `https://docs.openclaw.ai/tools/web`.
- Post-compaction live regression proof `phase14-p14-020-live-web-regression-011`, run `a9fe8143-e0c8-4b12-a007-3b10d0b0b909`, turn `6341f705-d8d7-4acf-826b-1744d672a5dd`, again opened `external_reference_surface` through the Telegram-bound direct OpenClaw run, persisted `mainCtlShadow.validation.status=PASS`, `finalVisibleOutputSourceContract.validationStatus=PASS`, and recorded one current-turn `web_search` receipt plus three current-turn `web_fetch` receipts:
  - `extref-8bf6bf01d8cc` (`web_search`);
  - `extref-8439879b1213` (`web_fetch`, `https://docs.openclaw.ai/tools/web`);
  - `extref-80b019dfea3e` (`web_fetch`, `https://openclaw-ai.com/en/docs/tools/web`);
  - `extref-4687ab025713` (`web_fetch`, `https://open-claw.bot/docs/tools/web/`).
  Gateway logs for `2026-05-01T06:19:56+03:00` show `replyOverrideText`, exact controller reply clamp, `chat=685428367`, and the final Telegram-bound answer text. This still did not expose a numeric `telegram sendMessage ok` line for direct `agent:main:main` CLI-origin delivery; real inbound Telegram sessions do expose numeric message ids.
- Static proof passed for touched Python files, including the new memory, external-reference, organ-catalog, surface-opening, due-task, outbound-action, semantic-engine, and imaginarium modules.
- Focused proof passed: `memory_master_control_selftest.py`, `external_reference_master_surface_selftest.py`, `imaginarium_mode_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, and `phase14j_cross_surface_need_escalation_selftest.py`.
- Real internal-mode lifecycle proof: `imaginarium-mode-cycle` recorded traces `imag-seed-e52e459ec02f`, `imag-scene-e47109403958`, `imag-critique-ba718e42bed8`, `imag-finding-5d65c0dc8d32`, and `imag-proposal-8f47c4590e27` with `mutatedDurableTruth=false` and `spokeDirectly=false`.
- Regression proof passed: final visible hygiene, no lexical semantic ownership, doctrine canonization write path, deferred live-turn due tasks, Telegram delivery receipt persistence, Phase 14g budget, Phase 14h interpretation/creative trace, Backvoice authority, April 10 historical recall, and historical operator-history proof closure.
- TypeScript validation passed for `.openclaw/extensions/brain-autorecall/index.ts`.

Boundary:
- No prompt-word or keyword semantic ownership checks may be added.
- Protocol/artifact hygiene checks may continue blocking schema wrappers, raw JSON placeholders, debug scaffolds, and machinery leaks.
- This does not add external web writes/actions, OpenClaw upgrade, organ sovereignty, CTL purge, Hermes/CFC/RL rollout, or procedural code execution.
- The automatic hidden Main/CTL live Telegram lane is now proven for read-only external fetch and search+fetch through the controller-owned `external_reference_surface`, with current-turn receipts and strict PASS/PASS validation. The remaining transport boundary is narrower: this direct `openclaw agent --deliver` proof did not expose a numeric Telegram `sendMessage` id in controller state or `operator_messages`, although the gateway did log the Telegram-bound delivery path and final text. Native model-provider web tool use outside the controller-owned surface is still not claimed.
- Pre-existing outbound phrase/protocol helpers remain in the repo and were not expanded in this tranche. Replacing that legacy scheduling parser with a fully structured Main/CTL action-contract scheduler is future cleanup.

## ExecPlan: P14-021 Roadmap Reconciliation and Boundary Freeze

### 2026-05-01

Problem:
- Current `PLANS.md`, the phase ledger, and the downloaded Pro packs preserve different phase-number histories.
- The current file correctly recorded that `PredictionTrace` / `AttentionTrace` were future work, but a later section reused `Phase 15` for Imaginarium mode.
- That collision risks building later work on the wrong dependency order.

Plan:
- Add a top-level roadmap reconciliation addendum.
- Preserve the exact current Phase 14 proof boundaries:
  - controller-owned read-only internet surface is proven through Telegram-bound OpenClaw path;
  - external web writes/actions, browser automation, account mutation, and native model-provider web tools outside `external_reference_surface` remain unproven;
  - direct CLI-origin `openclaw agent --deliver` still lacks durable numeric Telegram `sendMessage` id persistence even though gateway logs the Telegram-bound chat/text path.
- Reserve canonical `P15-001` for `PredictionTrace` / `AttentionTrace`.
- Move Imaginarium from mistaken `P15-001` labeling to future `P20-001` maturity, while preserving the current evidence-only trace stub as implemented.
- Restore the old Pro-pack late-order items as future roadmap entries: `ProposalCompiler`, `EvaluationPlan` / proof runner, `CommitDecision` / rollback, `OperatorEvolutionContract`, organism evolution, Temporal Prior Compiler, and Hermes donor/RL.

Acceptance:
- Documentation diff only.
- No runtime/code changes.
- `git diff --check` passes for touched docs.
- The no-lexical semantic ownership guard remains green.
- Source search confirms `PredictionTrace`, `AttentionTrace`, `OperatorEvolutionContract`, `CommitDecision`, and universal `EvaluationPlan` are not implemented in code.

Boundary:
- This is planning hygiene only. It does not prove or implement P15+ features.
- It does not restart services, run Telegram prompts, change runtime state, or add any semantic routing.

## ExecPlan: P14-022 Direct Telegram Message-Id Persistence Cleanup

Status: implemented and live-proven on 2026-05-01.

Objective:
- Close the remaining direct CLI-origin Telegram transport boundary by attaching numeric Telegram `sendMessage` ids from OpenClaw's successful outbound delivery hook back to ME-ANNA controller-visible turn state and `VisibleTranscriptLedger`.

Plan:
- Use the existing controller-owned `record-telegram-delivery-receipt` command and harden it as a provenance-only receipt attach point.
- Treat OpenClaw `message_sent` as the late delivery source. Official OpenClaw docs identify `message_sending` / `message_sent` as outbound message hooks inside the agent/gateway lifecycle, while the agent loop keeps final payload delivery after controller turn-end.
- Attach receipts only to the committed ME-ANNA visible frame for the same `turnId` and exact sent text. Preserve any pre-delivery internal frame id as `sourceMessageId`.
- If OpenClaw reports success but exposes no numeric Telegram id, record `deliveryReceiptStatus=missing_message_id` in turn state instead of claiming closure.
- Reject same-turn text mismatch as `delivery_receipt_text_mismatch`; do not create a second visible ME-ANNA frame for a mismatched direct receipt.
- Keep the queued `me_anna_notify.py` operator-message path as regression-only; it is already receipt-proven.

Acceptance:
- Static compile passes for touched Python files.
- `.openclaw/extensions/brain-autorecall/index.ts` TypeScript validation passes.
- Focused receipt selftest proves late attach, prior internal id preservation, text-mismatch rejection, missing-id status, and queued notify regression.
- One direct CLI-origin `openclaw agent --deliver` Telegram proof records the same numeric Telegram id in gateway log, turn state, and visible transcript ledger.
- If the installed OpenClaw hook does not expose a numeric id, record that exact blocked status and do not close P14-022 as proven.

Proof result:
- Installed OpenClaw `2026.3.23-2` public plugin `message_sent` initially stripped the numeric Telegram id; the local installed runtime mapper was patched to expose `canonical.messageId` to plugin events.
- ME-ANNA extension now records the `message_sent` receipt and runs a post-turn-end reconcile so late `turn-end` writes cannot erase the receipt.
- Live direct CLI-origin Telegram proof: runId `040482bc-7e88-404b-80d6-1947a8e7e89b`, turnId `a55e3a21-3fe5-4ace-a10f-4488fea041e7`, Telegram message id `3281`.
- Gateway log, turn-state top-level receipt, `currentMeAnnaVisibleFrame`, embedded `visibleTranscriptLedger`, and global `VisibleTranscriptLedger` all carry `messageId=3281` / `deliveryMessageId=3281`; visible validation and universal Main/CTL validation were both `PASS`.

Boundary:
- This is transport/provenance only. It does not change semantic ownership, final answer generation, external web write/action capability, OpenClaw version, or P15 trace work.
- No prompt-word or keyword semantic ownership checks may be added. Any text comparison is exact transport integrity against already committed controller speech.
- The installed OpenClaw runtime patch is outside the repo under `C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\hook-runtime-BUYmDbaA.js`; an OpenClaw reinstall/update can overwrite it unless upstream exposes `messageId` in the public plugin event.

## ExecPlan: P15-001 Roadmap-Backtracked Trace Foundation

Status: implemented and live-proven on 2026-05-01.

Objective:
- Add a compact controller-owned `TurnExperienceTrace` envelope that records what ME-ANNA predicted, attended to, opened, validated, delivered, and learned from as evidence.
- Keep P15 as recorder/compiler only. It must not change answer generation, semantic ownership, surface-opening policy, write authority, scheduling, model calls, or final speech.

Roadmap backtrace rule:
- Before any new phase implementation, backtrace from the latest planned dependent phase to the current phase and install only the fields/refs/proof slots that later phases need now.
- P15 must provide stable experience slots for ProposalCompiler, EvaluationPlan, CommitDecision/rollback, OperatorEvolutionContract, Imaginarium maturity, CFC priors, Dreamer-lite, and future DreamerV3-style learning without activating those phases.

Research anchors:
- OpenAI Agents SDK tracing and guardrails: trace/span/custom event structure and workflow boundary checks.
- LangGraph persistence: checkpoints, replay/time travel, and fault-tolerant state history.
- Agent Lightning traces: traces as learning/reward carriers.
- Letta stateful agents: persisted messages, tools, memory, and run steps.
- Reflexion, Self-Refine, CRITIC, Voyager, and DreamerV3: learning from feedback, tool validation, self-verification, skill/proposal libraries, and imagined rollouts.

Required envelope:
- `TurnExperienceTrace`:
  - `schemaVersion`
  - `traceId`
  - `turnId`
  - `sessionKey`
  - timestamps and channel/origin metadata
  - compact state refs
  - surface refs
  - validation refs
  - delivery refs
  - redaction and budget metadata
  - `predictionTrace`
  - `attentionTrace`
  - inert future-facing slots listed below
- `PredictionTrace`:
  - `turnId`
  - `predictedIntent`
  - `predictedReferents`
  - `predictedTruthSurfaces`
  - `predictedAnswerSource`
  - `validatorOutcome`
  - `predictionErrors`
  - `repairActions`
  - `modelUpdateCandidates`
- `AttentionTrace`:
  - `turnId`
  - `selectedSelfDomains`
  - `selectedOrgans`
  - `selectedWhatTags`
  - `selectedGraphNodeIds`
  - `openedSurfaces`
  - `skippedSurfaces`
  - `attentionReason`
  - `attentionOutcome`

Future-facing inert slots:
- `actionTrace`: allowed taxonomy only: `answer`, `clarify`, `open_surface`, `search_fetch`, `write_memory`, `write_doctrine`, `schedule`, `propose`, `noop`.
- `validationTrace`: claim ledger, visible/shadow validation, missing evidence, final source contract, receipt status.
- `outcomeTrace`: pass/fail, delivered/not delivered, user correction/refusal, failure class, reward/proxy outcome.
- `creditAssignment`: suspected owner/surface/stage, confidence, causal refs, recurrence key.
- `proposalHooks`: candidate target, proposed update class, risk tier, required proof hint, rollback-required hint.
- `cfcFeatureVector`: dt, recurrence, salience, instability, confidence drift, repeated failure pressure.
- `imaginariumRefs`: seed/scene/critique/finding/proposal refs when present.
- `worldModelTuple`: state refs, action, observed outcome, reward/error slot for later Dreamer-lite/DreamerV3.

Backtrace requirements:
- For `P16 ProposalCompiler`, P15 normalizes repeated failure classes, target surfaces, candidate update kinds, and root-owner hints.
- For `P17 EvaluationPlan`, P15 records required proof hints, forbidden regression hints, and validation artifacts.
- For `P18 CommitDecision/rollback`, P15 records risk, mutation/write/action boundaries, approval refs, and rollback-required hints without committing anything.
- For `P19 OperatorEvolutionContract`, P15 preserves operator request refs, allowed/forbidden action context, and experiment hypothesis hooks.
- For `P20 Imaginarium`, P15 exposes unresolved contradictions, failed turns, curiosity/boredom pressure refs, and idea-source refs.
- For `P21 CFC`, P15 provides recurrence keys, dt/timestamp continuity, pressure/freshness fields, and outcome signals.
- For `P23 Dreamer-lite`, P15 provides auditable state/action/outcome tuples.
- For `P24 DreamerV3-style`, P15 starts collecting reliable experience tuples while explicitly not becoming a learned world model.

Persistence and surfaces:
- Persist traces into the per-turn turn-state bundle plus compact lifecycle JSONL.
- Expose compact evidence-only surfaces:
  - `prediction_trace_surface`
  - `attention_trace_surface`
  - `turn_experience_trace_surface`
- Keep trace handles compact in AlwaysCore. Never paste raw lifecycle dumps, raw prompts, or full model context into AlwaysCore or visible speech.

Acceptance:
- Every Main/CTL turn can persist a compact `TurnExperienceTrace` without making traces semantic owners.
- Trace rows survive planner failure, synth failure, validator repair, deterministic controller reply, external reference use, memory write, delayed due turn, and Telegram delivery receipt.
- Future slots are present but inert; P15 activates no proposal, commit, rollback, CFC, Imaginarium, or world-model behavior.
- Trace surfaces are compact, evidence-only, not AlwaysCore-heavy, and cannot become visible speech or semantic owners.
- No prompt-word or keyword semantic ownership checks.

Implementation/proof update 2026-05-01:
- Added `brain/tools/me_anna_turn_experience_trace.py` as the controller-owned trace compiler/persister.
- Turn state now carries `turnExperienceTrace`, `predictionTrace`, `attentionTrace`, and `turnExperienceTraceRef`; the compact JSONL log is `brain/_state/lifecycle/turn-experience-traces.jsonl`.
- Added compact evidence-only trace surfaces: `prediction_trace_surface`, `attention_trace_surface`, and `turn_experience_trace_surface`.
- Added roadmap-backtrace workflow law to `AGENTS.md`.
- Future-facing slots are present but inert: `actionTrace`, `validationTrace`, `outcomeTrace`, `creditAssignment`, `proposalHooks`, `cfcFeatureVector`, `imaginariumRefs`, and `worldModelTuple`.
- Live simple proof: `p15-trace-live-simple-006` delivered Telegram id `3288`, answer `P15 trace live proof 2026-05-01.`, visible/shadow/universal validation all `PASS`, trace `texp-156d4b337c2fe5ce`, outcome `passed_and_delivered`.
- Live continuity proof: `p15-trace-live-continuity-002` delivered Telegram id `3289`, opened exactly `continuity_spine_surface` plus `visible_transcript_ledger`, visible/shadow/universal validation all `PASS`, trace `texp-34d1d36db8cba231`, outcome `passed_and_delivered`.
- Live continuity proof also closed the immediate Phase 14j miss found during P15 proof: a structured continuity report must not be narrowed to subjective-state-only evidence.
- During live proof, an exact-reply turn exposed a stale turn-bound `creative_basis_trace:*` support id. The fix normalizes stale turn-bound trace ids to the current turn and allows structured `direct_literal_reply` turns to omit factual claim-ledger rows. This is protocol/trace integrity, not prompt-word semantic ownership.

Boundary:
- This phase must precede the real ProposalCompiler because ProposalCompiler needs repeated structured errors, not ad hoc human/Codex memory of failures.
- P15 is not a learning system, ProposalCompiler, EvaluationPlan, CommitDecision, CFC, Imaginarium maturity layer, Dreamer-lite, or DreamerV3.
- P15 exposed but did not close an existing self-name support mismatch: live turn `7ee69349-b24b-453f-a0a4-df7d6a7a28dd` / Telegram id `3283` answered `My name is ME-ANNA.` with visible/universal `PASS`, but strict shadow validation `FAIL` because canonical name evidence was not opened. That is a future surface/support-contract repair target, not a P15 trace-foundation failure.
- Exact text matching is allowed only for provenance/receipt integrity against already committed controller output.

## ExecPlan: P16-001 Roadmap-Backtracked ProposalCompiler

Status: implemented and focused/live-proven on 2026-05-02.

Objective:
- Convert repeated prediction, attention, surface, validation, budget, receipt, memory/write, external-reference, outcome-awareness, and 11D finding failures into typed proposal candidates.
- Keep P16 evidence-only: it may record proposal candidates, but it may not patch code, change routing, write memory/doctrine, schedule actions, approve browser/account mutations, or speak as ME-ANNA.

Required object:
- `ProposalCandidate` with stable `proposalId`, `sourceTraceRefs`, `recurrenceKey`, `failureClass`, `targetOwner`, `targetSurface`, `targetModule`, `candidateUpdateKind`, `problemStatement`, `proposedChangeSummary`, `expectedEffect`, `riskTier`, `authorityBoundary`, `approvalRequired`, `proofHints`, `forbiddenRegressionHints`, `rollbackRequiredHint`, `status`, `confidence`, and `dedupeKey`.
- Status values are inert: `candidate_only`, `needs_evaluation`, or `blocked_insufficient_evidence`.
- Promotion to `needs_evaluation` requires repeated evidence or one high-severity live failure. P16 still does not execute evaluation or commit.

Implementation 2026-05-02:
- Added `brain/tools/me_anna_proposal_compiler.py` as the controller-owned proposal compiler.
- Integrated P16 after P15 `TurnExperienceTrace` persistence in `brain/tools/me_anna_ctl_core.py`, so existing turn-state writes can attach `proposalCompilerResult` and append compact proposal state/events.
- Upgraded `proposal_candidates_surface` in `brain/tools/me_anna_organ_surface_catalog.py` to openable compact evidence. AlwaysCore still carries handles only.
- Preserved P15-004 identity diet while fixing the full-inventory fallback: compact identity normalization no longer rewrites `requiredSurfaceClass` when broad canonical inventory is actually required.

Proof 2026-05-02:
- Checkpoint commit before P16: `18575a82 checkpoint verified phase 14 and 15 foundations`.
- Static compile passed for touched P16/P15/P14 files.
- Focused P16 proof passed: `proposal_compiler_selftest.py`.
- Regression gates passed: `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`, `outcome_awareness_selftest.py`, `external_reference_master_surface_selftest.py`, `phase14j_cross_surface_need_escalation_selftest.py`, `phase15_surface_requirement_reconciliation_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `final_visible_output_hygiene_selftest.py`, `memory_master_control_selftest.py`, `operator_doctrine_canonization_write_path_selftest.py`, `telegram_delivery_receipt_persistence_selftest.py`, `authority_boundary_selected_organ_selftest.py`, `autobiographical_exact_offset_retrieval_selftest.py`, `phase14g_dual_layer_budget_selftest.py`, `main_ctl_context_budget_surface_opening_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, `interpretation_frames_creative_basis_selftest.py`, `imaginarium_mode_selftest.py`, and `main_ctl_semantic_engine_selftest.py`.
- TypeScript validation passed with `.openclaw/extensions/brain-autorecall/tsconfig.validate.json`.
- Restarted `MEAnnaControllerDaemon`; all ME-ANNA services remained running.
- Live Telegram proof: run `4ef2f0c6-84dc-427b-ba1b-2a379bcdd8c2`, turn `bd9061c4-7fa0-41c4-bb95-8a2bcf62fc38`, Telegram delivery id `3316`. Visible, shadow, and universal validation all `PASS`. Latest `TurnExperienceTrace` records `deliveryRefs.status=delivered`, opened `visible_transcript_ledger` plus `authority_profiles`, and no raw state dump or scaffold visible output.
- P16 surface proof: `proposal_candidates_surface` opens compact facts only; latest candidate `prop-09cc6cf3e4d06744` is evidence-only and cannot speak, mutate, or commit.

Boundary:
- The live candidate came from the initial pre-late-receipt trace for the same direct-delivery turn (`delivery_receipt_missing_or_failed`) before the late receipt hook attached Telegram id `3316`; the latest trace now shows delivery success. P16 intentionally records this as evidence for future `P17` evaluation rather than auto-resolving or mutating behavior.
- No prompt-word or keyword semantic ownership was added. P16 classifies structured trace/failure/outcome fields only.

Backtrace requirements from later phases:
- For `P17 EvaluationPlan`, P16 must emit proof hints, replay fixture refs, and forbidden regression hints.
- For `P18 CommitDecision/rollback`, P16 must classify risk, mutation boundary, approval requirement, and rollback requirement.
- For `P19 OperatorEvolutionContract`, P16 must preserve operator request refs, experiment hypothesis, and allowed/forbidden action context.
- For `P20 Imaginarium`, P16 must expose unresolved contradiction refs, curiosity/boredom pressure refs, failed-turn refs, and idea-source refs.
- For `P21 CFC`, P16 must preserve recurrence, timing, salience, pressure, freshness, confidence drift, and outcome fields.
- For `P23 Dreamer-lite`, P16 must provide candidate action descriptors that can become state/action/outcome rollout inputs.
- For `P24 DreamerV3-style`, P16 must prepare reliable candidate/action/outcome data while explicitly not becoming a learned world model.

Persistence and surfaces:
- Persist compact compiler state to `brain/_state/lifecycle/proposal-candidates-state.json` and events to `brain/_state/lifecycle/proposal-candidates-events.jsonl`.
- Upgrade `proposal_candidates_surface` to openable compact evidence. AlwaysCore may carry catalog handles only; raw traces, full prompts, and lifecycle dumps must not enter visible speech.

Acceptance:
- Focused tests prove dedupe, promotion thresholds, high-severity handling, budget-advisory candidates, write-miss candidates, external-reference candidates, compact surface opening, and non-authority.
- Regression tests prove P15 traces/outcome awareness, P15-006 external reference, P14-022 receipt persistence, Phase 14i/14j surfaces, memory/doctrine write paths, Backvoice authority, April 10 recall, final visible hygiene, and no-lexical semantic ownership remain green.

## ExecPlan: P17-001 EvaluationPlan + Proof Runner

Status: implemented and focused/live-proven on 2026-05-02.

Objective:
- Compile inert P16 `ProposalCandidate` records into controller-owned `EvaluationPlan` evidence and optional `ProofRunReceipt` records.
- Keep P17 proof-only: it may plan and record non-mutating proof receipts, but it may not patch code, change routing, write memory/doctrine, schedule actions, approve browser/account mutations, restart services, or alter final speech.

Research anchors:
- OpenAI Agents SDK tracing: traces and spans structure end-to-end workflow evidence and custom events.
- OpenAI Agents SDK guardrails: boundary checks belong at defined workflow points and do not widen tool/agent authority.
- LangGraph persistence: checkpoint/replay concepts provide durable proof/replay refs without treating replay as mutation.

Required objects:
- `EvaluationPlan` with `evaluationPlanId`, `sourceProposalId`, `sourceCandidateHash`, `riskTier`, `mutationBoundary`, `approvalRequired`, `rollbackRequired`, `requiredProofs`, `forbiddenRegressions`, `replayRefs`, `liveProofRequirements`, `expectedEvidence`, `status`, and `authorityBoundary`.
- `EvaluationResult` / `ProofRunReceipt` with status, proof id/kind, command or test name, exit status, timestamps, artifact refs, and compact summary only.
- Status values: `planned`, `blocked_missing_fixture`, `ready_for_proof`, `proof_passed`, `proof_failed`, and `deferred`.

Backtrace requirements from later phases:
- For `P18 CommitDecision/rollback`, P17 must provide pass/fail proof receipts, risk, mutation boundary, approval requirement, rollback requirement, and unresolved blockers.
- For `P19 OperatorEvolutionContract`, P17 must preserve operator request refs, experiment hypothesis, approval state, and allowed/forbidden action context.
- For `P20 Imaginarium`, P17 must expose failed proof refs, unresolved contradiction refs, and why-this-remains-interesting refs without letting Imaginarium act.
- For `P21 CFC`, P17 must emit timing, recurrence, salience, proof freshness, failure pressure, and confidence deltas.
- For `P23 Dreamer-lite`, P17 must provide evaluated candidate/action descriptors and outcome labels for rollout comparison.
- For `P24 DreamerV3-style`, P17 must produce reliable proof/outcome tuples while explicitly not training or activating a learned world model.

Persistence and surfaces:
- Persist compact state to `brain/_state/lifecycle/evaluation-plans-state.json` and events to `brain/_state/lifecycle/evaluation-plans-events.jsonl`.
- Add `evaluation_plan_surface` as openable compact evidence. AlwaysCore may carry catalog handles only; raw command output, full traces, full prompts, and lifecycle dumps must remain omitted by refs.

Implementation 2026-05-02:
- Added `brain/tools/me_anna_evaluation_plan.py` as the controller-owned P17 proof-plan compiler and proof-run receipt recorder.
- Integrated P17 after P16 proposal compilation in `brain/tools/me_anna_ctl_core.py`, so turn-state writes can attach `evaluationPlanResult`, `evaluationPlans`, and `evaluationPlanStateRef`.
- Added `evaluation_plan_surface` to `brain/tools/me_anna_organ_surface_catalog.py` as openable compact evidence and extended `phase14i_organ_surface_catalog_selftest.py`.
- Added `brain/tools/evaluation_plan_selftest.py`.
- Fixed live dedupe hygiene during proof: P17 now uses one plan per `sourceProposalId` and keeps `sourceCandidateHash` as evidence, so repeated candidate hash changes update the same plan instead of producing duplicates.

Proof 2026-05-02:
- Static compile passed for touched P17/P16/P15/P14 files.
- Focused P17 proof passed: `evaluation_plan_selftest.py`.
- Regression gates passed: `proposal_compiler_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`, `outcome_awareness_selftest.py`, `external_reference_master_surface_selftest.py`, `phase14j_cross_surface_need_escalation_selftest.py`, `phase15_surface_requirement_reconciliation_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `final_visible_output_hygiene_selftest.py`, `memory_master_control_selftest.py`, `operator_doctrine_canonization_write_path_selftest.py`, `telegram_delivery_receipt_persistence_selftest.py`, `authority_boundary_selected_organ_selftest.py`, `autobiographical_exact_offset_retrieval_selftest.py`, `phase14g_dual_layer_budget_selftest.py`, `main_ctl_context_budget_surface_opening_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, `interpretation_frames_creative_basis_selftest.py`, `imaginarium_mode_selftest.py`, and `main_ctl_semantic_engine_selftest.py`.
- TypeScript validation passed with `.openclaw/extensions/brain-autorecall/tsconfig.validate.json`.
- Restarted `MEAnnaControllerDaemon`; all ME-ANNA services remained running.
- Real P17 state proof: original P16 candidate `prop-09cc6cf3e4d06744` compiled to `eval-7a1bd021b43dd12c` and compact proof receipts moved it to `proof_passed`; live P17 candidate `prop-125d97f47a8fdd27` compiled to `eval-c2ab28fe30dc8101` and proof receipts moved it to `proof_passed`.
- Live Telegram proof: run `8061ed96-6d0b-40b7-aef9-d0925742c95c`, turn `208d4b7a-a7af-48cd-aba8-b92e12a75692`, Telegram delivery id `3317`. Visible, shadow, and universal validation all `PASS`; `visibleAnswerSourceKind=main_ctl_candidate_visible_answer`; the answer cited EvaluationPlan as proof layer and preserved the no-mutation boundary.

Proof policy:
- P17 may run or record only non-mutating proof commands when explicitly invoked by controller/test/operator flow.
- P17 must not run live Telegram prompts automatically during normal turns.
- Proofs requiring mutation, restart, external action, browser/account use, approval, or live operator interaction must be recorded as `blocked_requires_P18_or_operator_approval`.

Acceptance:
- Focused tests prove a P16 `needs_evaluation` candidate compiles one deduped `EvaluationPlan`; `prop-09cc6cf3e4d06744` becomes a plan requiring receipt replay plus Telegram receipt persistence checks without claiming repair; repeated candidates update one plan; missing replay fixtures block; high-risk candidates carry approval and rollback hints; budget candidates remain advisory.
- Regression tests prove P16 ProposalCompiler, P15 trace/outcome awareness, P15-006 external reference, P14-022 Telegram receipt, Phase 14i/14j surfaces, memory/doctrine writes, Backvoice authority, April 10 recall, final visible hygiene, and no-lexical semantic ownership remain green.
- Live proof must show visible/shadow/universal `PASS`, real Telegram receipt, P17 plan/result persistence, no mutation, and no hidden second speaker.

Boundary:
- P17 is not `CommitDecision`, rollback, OperatorEvolutionContract, Imaginarium action, CFC, Dreamer-lite, or DreamerV3.
- No prompt-word or keyword semantic ownership may be added.
- Remaining boundary: direct-delivery turns can still briefly produce pre-late-receipt P16 candidates before the receipt hook attaches the Telegram id. P17 now plans/proves those candidates instead of mutating behavior; resolving candidate closure/disposition belongs to P18 CommitDecision/rollback.

## ExecPlan: P23-001 Dreamer-Lite WorldModelRolloutTrace

Status: implemented and live-proven on 2026-05-03 after checkpoint commit `fdc4fe7b` (`checkpoint P21-P22 verified controller evidence`) was pushed to `origin/codex/hermes-adaptation`.

Objective:
- Add a bounded DreamerV3-inspired internal rollout layer that lets ME-ANNA form auditable hypotheses about likely consequences of candidate actions without acting on them.
- Treat existing `headvoice_dreamer_*` files as older dream/reflection contributors only. They are not the P23 owner.

Research anchors:
- DreamerV3 supports learning a world model and improving by imagined futures, but P23 only borrows the imagined-rollout record shape as controller evidence.
- OpenAI tracing/guardrails and LangGraph persistence support structured traces, proof boundaries, and checkpointed evidence.
- Neural `CfC` remains `P25-001`; P23 must preserve timing refs for later comparison but cannot activate a learned temporal model.

Required prerequisites:
- `P15-001` TurnExperienceTrace provides experience observations and `worldModelTuple` slots.
- `P16-001` ProposalCompiler provides typed candidate changes/actions.
- `P17-001` EvaluationPlan defines how candidates are tested and what proof/outcome labels exist.
- `P18-001` CommitDecision / rollback prevents imagined futures from becoming unreviewed action.
- `P19-001` OperatorEvolutionContract provides safe experiment/action tuple refs.
- `P20-001` Imaginarium/context attention provides idea/proposal/context refs.
- `P21-001` Temporal Prior Compiler provides recurrence/timing/salience signals.
- `P22-001` Hermes donor registry provides donor/skill/trajectory/RL candidates that can be rolled out hypothetically.

Required object:
- `WorldModelRolloutTrace`:
  - `rolloutId`
  - `sourceRefs`
  - `sourceKinds`
  - `candidateAction`
  - `candidateDisposition`
  - `stateRefs`
  - `temporalPriorRefs`
  - `expectedOutcome`
  - `expectedOutcomeClass`
  - `riskTier`
  - `uncertainty`
  - `predictedFailureModes`
  - `observedOutcomeRefs`
  - `observedOutcomeStatus`
  - `evaluationStatus`
  - `authorityBoundary`
  - `activatesWorldModel=false`
  - `activatesDreamerV3=false`
  - `activatesNeuralCfC=false`

Persistence and surface:
- Persist compact state/events under `brain/_state/lifecycle/dreamer-lite-rollouts-state.json` and `brain/_state/lifecycle/dreamer-lite-rollouts-events.jsonl`.
- Add openable compact `dreamer_lite_rollout_surface`; AlwaysCore carries handles only.
- Surface facts expose latest rollout, expected outcome, expected-vs-observed status, uncertainty, source refs, temporal-prior refs, and the authority boundary.
- Raw prompts, full traces, lifecycle logs, source pages, and debug output stay behind omitted refs.

Backtrace requirements:
- For `P24 DreamerV3-style`, P23 must produce clean rollout tuples with state refs, candidate action, expected outcome, observed outcome refs, uncertainty, and evaluation status.
- For `P25 Neural CfC`, P23 must preserve `dt`, timing refs, recurrence refs, and outcome timing so neural temporal modeling can later compare against Temporal Prior Compiler baselines.
- For future self-improvement, P23 must route any try/act disposition into P19/P18 gates. Rollout traces cannot execute themselves.
- For local roadmap truth, `source_catalog_surface` must expose compact P23/P24/P25 facts so ME-ANNA does not open public web for her own roadmap.

Proof plan:
- Static: Python compile touched files, `git diff --check`, no-lexical semantic ownership guard, final visible-output hygiene.
- Focused: P16/P19/P22 candidates compile deduped `WorldModelRolloutTrace` records with expected outcome, uncertainty, source refs, temporal-prior refs, and all activation flags false.
- Focused: observed outcomes can attach later without mutating source candidates.
- Focused: `dreamer_lite_rollout_surface` opens compact facts only and cannot own speech, semantic family, writes, code, browser, scheduling, or external action authority.
- Focused: old `headvoice_dreamer_*` artifacts remain separate contributors/evidence, not P23 owner.
- Regression: P15 trace persistence, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision, P18-002 action contracts, P19 OperatorEvolutionContract, P20 Imaginarium/context attention, P21 Temporal Prior Compiler, P22 Hermes donor registry, delivery receipts, memory/doctrine writes, Backvoice authority, and April 10 recall.
- Live proof, sequential only: ask what Dreamer-Lite is allowed to do; ask for a rollout hypothesis for the latest Hermes donor candidate without execution; ask what rollout trace exists now from `dreamer_lite_rollout_surface`.

Boundary:
- This is Dreamer-lite, not full DreamerV3. It does not train a general world model, mutate policy, call tools, write memory/doctrine/code, schedule messages, execute browser/GitHub actions, or speak.
- Temporal Prior Compiler is adjacent, not replaced. Temporal Prior Compiler tracks recurrence/timing/salience; Dreamer-lite predicts likely outcomes of candidate actions.
- Rollout traces are evidence for EvaluationPlan/ProposalCompiler/P19/P18 only.

Proof status 2026-05-03:
- Implemented `brain/tools/me_anna_dreamer_lite_rollout.py`, `brain/tools/dreamer_lite_rollout_selftest.py`, `dreamer_lite_rollout_surface`, local source-catalog P23/P24/P25 roadmap facts, and controller attachment after P15-P22 evidence.
- Focused/static/regression proof passed: touched Python compile, `dreamer_lite_rollout_selftest.py`, `source_catalog_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `turn_experience_trace_selftest.py`, `proposal_compiler_selftest.py`, `evaluation_plan_selftest.py`, `commit_decision_selftest.py`, `operator_evolution_contract_selftest.py`, `imaginarium_mode_selftest.py`, `context_attention_policy_selftest.py`, `temporal_prior_compiler_selftest.py`, `hermes_donor_registry_selftest.py`, P18-002 action/receipt tests, external reference, memory/doctrine, Backvoice, recall, no-lexical semantic ownership, final visible hygiene, and `git diff --check`.
- Live authority proof accepted: turn `ed5e1100-5ce1-40b4-8329-99b75b67ddcd`, direct-deliver reconcile `ddr-dc4df5accdb25cb4`, Telegram message `3362`, visible/shadow/universal `PASS`, P23 state persisted and all action/model activation flags false.
- Live rollout-hypothesis proof accepted with repair boundary: turn `ae569ddb-71f1-4749-a1b8-ae26f5a30091`, direct-deliver reconcile `ddr-faf18b882c596f3f`, Telegram message `3363`, visible/shadow/universal `PASS`, no mutation. During inspection, passive `turn_trace` rollouts were found to mask more meaningful Hermes donor rollouts in compact latest readback; patched P23 surface/state ordering so action-candidate rollouts outrank passive observations.
- Live surface readback proof accepted after the ordering patch: turn `3e0cf9c0-af47-48b0-a840-665690686f51`, direct-deliver reconcile `ddr-08aa835ca98db4e3`, Telegram message `3364`, opened `dreamer_lite_rollout_surface` and `visible_transcript_ledger`, latest rollout `dreamer-lite-0a343d03fe455686` from `hermes_donor`, visible/shadow/universal `PASS`, no raw dumps, no hidden second speaker, no mutation.

## ExecPlan: P24-001 DreamerV3-Style World Model Candidate

Status: implementation target for the next tranche; not full DreamerV3 training.

Readiness bar:
- Reliable experience tuples exist: `state/context -> action/answer/tool use -> outcome -> validation/reward/error`.
- Action space is explicit and bounded: answer, ask clarification, open surface, search/fetch external reference, write memory, propose code, schedule review, etc.
- EvaluationPlan and CommitDecision/rollback are proven live, not only selftested.
- Dreamer-lite has produced useful, audited rollout traces without authority leaks.
- Temporal priors are available as advisory recurrence/salience signals.

Objective:
- Add a controller-owned `WorldModelCandidateDataset` and `WorldModelEvaluationRecord` layer that can decide whether a later learned DreamerV3-style model is justified.
- Compile versioned state/action/outcome/reward/error examples from existing P15-P23 evidence only.
- Add compact `dreamerv3_candidate_surface` with dataset size, tuple classes, baseline metrics, readiness status, blocked reasons, and authority boundary.
- Run deterministic baseline/readiness evaluation only. Do not train, activate, or import a learned world model in P24.

Backtrace:
- For `P25 Neural CfC`, P24 must preserve timestamped state/action/outcome/dt tuples, recurrence refs, timing errors, and baseline comparison targets.
- For future DreamerV3-style learning, P24 must define observation/action/outcome/reward/error schemas, dataset versioning, redaction boundaries, and held-out evaluation splits.
- For P18/P19 safety, P24 predictions may only become evidence; any action, patch, memory write, doctrine write, browser/GitHub mutation, or schedule still routes through P19 contracts and P18 gates.
- For P23 compatibility, P24 ingests `WorldModelRolloutTrace` expected-vs-observed records and may attach observed refs in its own dataset/evaluation records without mutating P23 source records.

Implementation target:
- Add compact state/events under `brain/_state/lifecycle/dreamerv3-candidate-state.json` and `brain/_state/lifecycle/dreamerv3-candidate-events.jsonl`.
- Compile examples from P15 traces, P16 proposals, P17 proof results, P18 decisions, P19 contracts, P20 Imaginarium/context, P21 Temporal Prior Compiler, P22 Hermes donor records, P23 rollouts, outcome awareness, delivery receipts, and validation failures.
- Status values: `dataset_collecting`, `ready_for_offline_eval`, `blocked_insufficient_data`, `blocked_dirty_labels`, `baseline_evaluated`, and `not_ready_for_training`.
- Hard flags remain false: `activatesDreamerV3=false`, `activatesLearnedWorldModel=false`, `mayAct=false`, `mayMutate=false`, and `maySpeak=false`.

Boundary:
- Full DreamerV3-style learning must not own meaning, truth, speech, memory writes, code writes, external actions, or doctrine commits.
- If implemented, it remains an internal planning/world-model contributor under Main/CTL and CommitDecision.
- P24 is not neural CfC, not Dreamer-lite replacement, not action execution, not scheduling, not semantic routing, and not a speaker.

Proof plan:
- Focused/static: touched Python compile, `dreamerv3_candidate_selftest.py`, source/surface catalog tests, no-lexical semantic ownership, final visible hygiene, and `git diff --check`.
- Focused: dataset compiler creates versioned state/action/outcome tuples from P15-P23 without prompt-word routing; dirty/insufficient data blocks readiness; P23 expected-vs-observed records become P24 examples without mutating P23 source records; compact surface cannot own speech/routing/writes/actions.
- Regression: P15 trace, P16 ProposalCompiler, P17 EvaluationPlan, P18 CommitDecision/action contracts, P19 OperatorEvolutionContract, P20 Imaginarium/context attention, P21 Temporal Prior Compiler, P22 Hermes donor, P23 Dreamer-Lite, delivery receipts, memory/doctrine writes, Backvoice authority, and April 10 recall.
- Live proof: sequential Telegram prompts for P24 authority, current world-model candidate readiness/evaluation, and `dreamerv3_candidate_surface` readback.

Proof status 2026-05-03:
- Implemented `brain/tools/me_anna_dreamerv3_candidate.py`, `brain/tools/dreamerv3_candidate_selftest.py`, `dreamerv3_candidate_surface`, controller attachment after P23, local source-catalog P24 current fact, and Main/CTL P24 evidence guidance.
- Focused/static/regression proof passed: touched Python compile, `dreamerv3_candidate_selftest.py`, `source_catalog_surface_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, no-lexical semantic ownership, final visible hygiene, `git diff --check`, and the P15-P23 regression spine.
- Live authority proof accepted with explicit surface request: turn `1b11a395-7218-4579-97dc-4f0ddc05a4cb`, direct-deliver reconcile `ddr-a4cb87bf7e74e1ba`, Telegram message `3366`, visible/shadow/universal `PASS`, answer cited `dreamerv3_candidate_surface`, readiness `blocked_dirty_labels`, training `not_ready_for_training`, and all activation flags false.
- Live readiness/evaluation proof accepted: turn `9c4f8c77-efec-489e-b283-c46433b601ce`, direct-deliver reconcile `ddr-b5020357e45bc184`, Telegram message `3367`, visible/shadow/universal `PASS`, compact metrics reported dataset size, observed coverage, dirty label ratio, baseline-comparable count, and blocker.
- Live surface readback proof accepted: turn `f8916aba-3d81-408b-a0fa-314f70d984a2`, direct-deliver reconcile `ddr-3bb341cd70e49c30`, Telegram message `3368`, visible/shadow/universal `PASS`, compact `dreamerv3_candidate_surface` readback, no raw dumps, no hidden second speaker, and no mutation.
- Non-acceptance recorded: first authority attempt `dccff346-0ed8-4509-815b-1684717ae7fa` returned a safe clarification before P24 state existed and had no delivery id. A later original-wording retry `ba02e720-6fb5-4bc2-8801-a506b0e56c4c` answered correctly and delivered id `3369`, but direct reconcile reported `shadowValidation=FAIL`; it is not counted as closure proof.

## ExecPlan: P24-002 DreamerV3 Candidate Proof Hygiene + Dataset Quality Gate

Status: implementation target before P25.

Objective:
- Close the original-wording P24 shadow failure without weakening validation: local roadmap/controller facts from `source_catalog_surface` must carry `sourceRole=controller_local_project_truth`.
- Refine P24 dataset quality so context snapshots and observation-only records do not count as dirty training labels.
- Keep P25 neural CfC blocked unless P24 reports enough clean temporal/action/outcome examples for offline evaluation.

Implementation target:
- Update source-catalog compact facts for roadmap/status/local-truth refs to use `controller_local_project_truth`; keep `claim_source_role_violation` strict.
- Add a fixture for turn `ba02e720-6fb5-4bc2-8801-a506b0e56c4c` proving the original wording now validates with visible/shadow/universal `PASS`.
- Add P24 tuple quality classes: `observed_transition`, `expected_vs_observed_rollout`, `context_snapshot`, `weak_unobserved`, `dirty_missing_required_action`, `dirty_missing_outcome`, and `dirty_ambiguous_source`.
- Add compact `p25NeuralCfCReadiness` inside P24 evaluation with blocker status, eligible tuple counts, dirty ratio, and authority boundary.

Proof plan:
- Static/focused: compile touched Python, `source_catalog_surface_selftest.py`, `dreamerv3_candidate_selftest.py`, original-wording P24 fixture, no-lexical semantic ownership, final visible hygiene, and `git diff --check`.
- Regression: P15-P24 spine, delivery receipts, memory/doctrine writes, Backvoice authority, and April 10 recall.
- Live proof: retry the original P24 wording; ask current P24 dataset/readiness; ask whether P25 neural CfC can start. Acceptance requires Telegram delivery ids, visible/shadow/universal `PASS`, local source-catalog/P24 surfaces, no external over-open, no mutation, and no hidden second speaker.

Proof status 2026-05-03:
- Implemented local source-catalog role alignment, optional-surface exact-request gating, P24 dataset quality taxonomy, and compact `p25NeuralCfCReadiness`.
- Focused/static/regression proof passed: touched Python compile, `source_catalog_surface_selftest.py`, `dreamerv3_candidate_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, `phase15_surface_requirement_reconciliation_selftest.py`, `phase14j_cross_surface_need_escalation_selftest.py`, `main_ctl_context_budget_surface_opening_selftest.py`, `universal_main_ctl_turn_contract_selftest.py`, no-lexical semantic ownership, final visible hygiene, `git diff --check`, and the P15-P24 regression spine.
- Live original-wording proof accepted: turn `38ca2ffc-70b9-4c46-bb97-b0494d01c800`, direct-deliver reconcile `ddr-a92ef87da9e8c7ea`, Telegram message `3371`, visible/shadow/universal `PASS`, opened `source_catalog_surface`, `dreamerv3_candidate_surface`, and `visible_transcript_ledger` only.
- Live dataset/readiness proof accepted: turn `089cfdcb-c974-48a6-bbda-2e52f0a54b58`, direct-deliver reconcile `ddr-5f0184c84a587102`, Telegram message `3372`, visible/shadow/universal `PASS`, compact P24 metrics reported 262 examples, 200 context snapshots, 61 weak unobserved, 1 observed transition, 0 dirty labels, readiness `blocked_insufficient_data`, and training `not_ready_for_training`.
- Live P25 boundary proof accepted: turn `0464af08-ce17-4965-a92c-de4439417ba2`, direct-deliver reconcile `ddr-1435585f9fc37142`, Telegram message `3373`, visible/shadow/universal `PASS`; CLI reported session-lock/timeout but reconcile proved `delivered_after_cli_timeout`; answer said P25 cannot start because current P24 evidence has 1 trainable tuple and 0 baseline-comparable rollouts.

Boundary:
- P24-002 does not make P24 or P25 train, act, schedule, mutate, speak, or route semantics. P25 remains blocked by insufficient clean trainable tuples and rollout baseline evidence.

## ExecPlan: P24-003 Timed-Outbound Final Answer Source Binding Repair

Status: implemented and live-proven on 2026-05-05 for the timed self-state family.

Continuation plan 2026-05-05:
- Freeze inherited dirty state before further edits; do not stage runtime/generated dirt or unrelated deletions.
- Close the timed-due failure in bounded order:
  1. preserve current-turn final-visible provenance guards;
  2. replace prompt-derived timed-task content ownership with a structured scheduled due-task contract;
  3. make outbound/due-task execution consume that contract so literal messages remain literal and non-literal ME-ANNA tasks wake as fresh Main/CTL due turns;
  4. harden due-time execution so protocol wrapper text cannot become the answer subject;
  5. keep direct-deliver reconciliation run-window/turn/source bound and treat it as transport evidence only.
- Add a repo-wide no-lexical semantic authority audit as a proof gate, then remove scoped semantic fallback owners only where current code still gives raw prompt marker tables semantic authority. Protocol timing, ids, quoted spans, exact safety commands, and schema enum validation remain allowed.
- Do not declare closure until one sequential Telegram timed self-state proof records schedule acknowledgement, deferred live-turn state, due wake, due answer or exact fail-closed notice, Telegram receipt, and no stale P24/P25 or generic placeholder leakage.
- Implementation status 2026-05-05:
  - Added `brain/tools/me_anna_scheduled_due_task_contract.py`.
  - Scheduled due-task packets now split `answerSubjectText` from protocol `taskPromptText`.
  - Non-literal timed tasks commit as `deferred_live_turn_due_task/main_ctl_deferred_turn`; superseded by P24-005: direct `operator_message_due_task` no longer remains for quoted literal text delivery, and quoted text is ME-ANNA task evidence rather than a direct payload.
  - Prompt-derived `containing`/`saying`/`about` content ownership is no longer used by the timed due-task commit path.
  - Reopened during committed Telegram proof `097d3d78-903e-4c1d-95f6-fe1e4ef431ed` / message `3382`: the answer was a request summary and no `outboundActionId` was committed because turn-understanding fail-closed preempted the controller-pinned timed fastpath before the existing fastpath commit block.
  - Fixed the preemption by suppressing turn-understanding fail-closed only for allowlisted `obvious_timed_outbound` turns, then letting the controller fastpath commit the outbound action.
  - Reopened again during committed Telegram proof `ebe924ee-c908-4a19-9fbb-2893fbf5fd20` / message `3383`: authoritative turn-understanding legacy fallback produced the generic ordinary-execute notice before the same timed fastpath block, again with no `outboundActionId`.
  - Fixed the second preemption by clearing `authoritative_turn_understanding_notice` only when the prompt is already controller-pinned as `obvious_timed_outbound` and the procedural allowlist permits that protocol fastpath.
  - Reopened again during due proof `0dee0398-7a34-492f-9c96-23c809e429a7` / message `3384`: the first schedule was correct, but due turn `a3cf2669-bdb5-4ff8-a772-d62e8afce889` ran from `sourceSurface=telegram_deferred_due_task` and re-entered the obvious timed outbound scheduler, creating nested action `oa-70d91a741433` instead of answering. The original due action `oa-d8e16e67694d` failed with `deferred_live_turn_validation_failed`.
  - Fixed the due recursion by making `_deferred_due_task` source surfaces ineligible for `early_obvious_timed_outbound_prompt`; this preserves the due-time answer path and prevents rescheduling from the protocol envelope.
  - Reopened again during proof `7702a35f-1a9e-4bb8-9bb4-a29b87c204d1` / message `3388`: the initial schedule and due candidate answer were correct, but due turn `9bdd0b09-713f-4268-8eec-f30641e5018e` still committed a `codexTemporalDirective` from the Main/CTL temporal outbound bridge, creating nested action `oa-6bc9b1c3dc5d` while its `candidateVisibleAnswer` already said `I feel present and calm right now, and glad to be here with you.`
  - Fixed the broader due-source no-reschedule law by disabling Main/CTL temporal outbound bridge/proposal refresh, structured future-action prompt, obvious timed directive proposal, and directive phrase shadow for `_deferred_due_task` source surfaces.
  - Reopened one more time during proof `10e7f21d-b4e6-48c5-a0ec-59636ca38b5a` / message `3391`: the due turn `5137cc93-55fe-4a0f-ac0f-bf6c823516af` answered correctly and queued the answer, but BodyLoop temporal reconcile did not deliver it automatically because the live due-task path did not populate `queuedMessageIds`.
  - Fixed the delivery bridge by making temporal reconcile call `delivery.run` in bounded `autoSweep` mode when no explicit `queuedMessageIds` are returned, so the existing delivery gate can pick up realized due live-turn messages.
  - Reopened during proof `ae27acfd-75c7-4885-be68-3882b4cefafc` / message `3393`: due turn `0e5b006a-7aae-4c41-a931-a7047cc04e3e` answered correctly, but shadow validation failed because the semantic engine backfilled `claim_operator_origin_teaching_grounding` from assistant visible frames as if they were operator-origin facts.
  - Fixed the shadow source-role bug by making self-doctrine backfill consult the `MemoryEvidenceDeck` fact `source_role` and cite only facts whose source role is actually `operator` for operator-origin grounding.
  - Reopened during proof `827c0cae-3a46-45f3-be43-0137d972b56a` / message `3395`: due turn `110050ba-94e3-44ba-bb47-2782619984e2` answered correctly and delivered Telegram message `3396`, but visible transcript also recorded the internal due protocol envelope as an operator message. Frame `vf-3b4c898825194583` was retracted with `truthStatus=proof_artifact_retracted`.
  - Fixed the due-source transcript contamination by treating `_deferred_due_task` source surfaces as `system/internal_only` at turn start, with the due packet id as `originRef`, so the protocol envelope can shape execution without becoming operator-visible transcript truth.
  - Fixed the remaining synthetic full-proof harness packet drift: turn-end now repairs/exports `turnSelfPacket.canonicalSelfInventoryId` and top-level `canonicalSelfInventoryId` from the same turn-local inventory source, and validates the packet against the merged turn bundle rather than unrelated runtime residue.
  - Focused/static proof passed: touched Python compile, `timed_outbound_turn_start_failclosed_selftest.py` covering fail-closed preemption, legacy-fallback notice preemption, deferred due-source no-fastpath recursion, and deferred due-source no outbound commit; stale final-contract, source-contract, assistant-text capture, final-visible hygiene, direct-deliver reconcile, due-task v2, deferred live-turn due-task, outbound action, timed literal direct path, temporal reconcile delivery bridge, operator message surfacing closure, no-lexical semantic ownership, and `git diff --check`.

Incident:
- Telegram message `3374` asked: `Ok. Message me in 5 minutes and Tell me how do you feel`.
- Controller turn `431e20eb-8a48-49f6-a120-c059ebca8cb6` correctly carried that prompt in `promptText` and direct-turn interpretation, but visible Telegram message `3375` delivered the previous P25 readiness answer from turn `0464af08-ce17-4965-a92c-de4439417ba2`.
- The bad frame was persisted as `visibleAnswerSourceKind=turn_end_assistant_text` with visible validation `PASS`.
- After the final-answer binding patch, a repeat of the same prompt produced a current scheduling answer and Telegram message `3376`, but the due-time dispatch `3377` only sent the generic check-in text `I am following through on the check-in you asked me to send.` instead of answering the stored self-state request.
- The direct-deliver reconcile helper initially attached the repeat proof to the old duplicate prompt/receipt because it did not require candidate frames to be inside the current run window.
- A later committed-controller Telegram proof delivered message `3382`, but it answered with a Main/CTL request summary and had no `promptFastPathClass`, no `codexTemporalDirective`, and no `outboundActionId`; this is not accepted proof.

Root cause:
- `finalize_turn_result(...)` asked `main_ctl_controller_truth_candidate_reply_only(...)` to select a visible answer from runtime before the runtime had the current `turnId`.
- `universal_turn_contract_candidate_visible_answer(...)` already used `turn_bound_dict_surface(... require_turn_id=True)`, but that helper accepted a stale contract when the expected current `turnId` argument was empty.
- The stale prior universal contract was therefore eligible as a current visible answer.
- For the due-time half, legacy outbound fallback treated obvious timed outbound prompts without a literal content clause as `operator_message_due_task/generic_followthrough_checkin`. That path can only send a generic operator-message notice; it cannot run a fresh Main/CTL answer at due time.
- For proofing, direct-deliver reconcile matched duplicate prompt text before enforcing the run window, so an old same-prompt Telegram receipt could be selected as if it proved the new run.
- For the committed-controller path, turn-understanding fail-closed ran before the existing obvious timed outbound fastpath return. When the turn-understanding contract reduced the prompt to an `operator_directive_write` fail-closed summary, the controller replied with that summary instead of committing the timed action.
- For the later committed-controller path, authoritative legacy fallback reduced the same timed prompt to an `ordinary_execute` notice and returned before the obvious timed outbound fastpath, again preventing action commit.
- For the due-time execution path, the correct due protocol envelope still included the original timed words in its answer subject, and the controller fastpath did not distinguish initial Telegram operator turns from `telegram_deferred_due_task` execution turns. That caused nested rescheduling instead of answering.
- After the fastpath was fenced, the later structured temporal bridge still treated a due-source turn as schedulable and let `codexTemporalDirective.commit` override the correct Main/CTL candidate answer.
- After the due answer was correct, the answer could remain only `queued_operator_message` because BodyLoop temporal reconcile delivered only when the temporal result carried explicit `queuedMessageIds`; deferred live-turn realization can queue the operator message through action state without that list.

Required fix:
- Make `turn_bound_dict_surface(... require_turn_id=True)` reject surfaces when the expected current `turnId` is missing.
- Seed `effective_runtime.turnId` and `effective_runtime.sessionKey` from the current result/plan before final visible candidate selection in `finalize_turn_result(...)`.
- Add focused proof that a stale prior universal contract cannot become the visible answer when current turn binding is missing.
- Make direct-deliver reconcile candidate discovery run-window-bound so duplicate prompt text cannot attach an old receipt unless an exact `turnId` is supplied.
- Make non-literal timed outbound fallback create `deferred_live_turn_due_task` / `main_ctl_deferred_turn` with a due-time protocol envelope that preserves the stored operator task as the answer subject and says not to schedule again. Preserve direct `operator_message_due_task` only for explicit literal text delivery.
- Reopened during live proof: the first `deferred_live_turn_due_task` patch avoided the generic message path, but the due turn answered the wrapper text (`perform the already scheduled check-in task`) instead of the embedded self-state request. The due-time wrapper must state that the time anchor is already satisfied and that Main/CTL should answer the non-timing content of the original operator request from current controller truth.
- Reopened during committed proof: allowlisted `obvious_timed_outbound` turns must not be blocked by turn-understanding fail-closed before the fastpath commit. Turn-understanding remains evidence, but controller protocol owns the timed action commit.
- Reopened during committed proof again: authoritative legacy-fallback notices must not preempt the allowlisted controller-pinned timed-outbound commit. The bypass is permitted only after the same controller protocol detection and PF-2 allowlist check.
- Reopened during due proof: `telegram_deferred_due_task` source surfaces must not enter the timed outbound scheduling fastpath at all. They are execution surfaces for an already committed task, so they must answer or fail closed, never schedule another reminder/action.
- Reopened during due proof again: the no-reschedule rule must apply to every temporal outbound commit path, not just the early protocol fastpath. `_deferred_due_task` source surfaces are execution-only for temporal/outbound law.
- Reopened during accepted proof: realized due live-turn messages must be delivered by the existing operator-message delivery path even when temporal reconcile did not return explicit `queuedMessageIds`; the fallback must be bounded by the delivery gate, not by semantic prompt words.

Proof plan:
- Static/focused: compile touched Python, run `timed_outbound_turn_start_failclosed_selftest.py`, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `turn_end_assistant_text_capture_selftest.py`, final visible hygiene, direct-deliver reconcile, due-task v2, deferred live-turn due-task, outbound action, timed literal message direct path, no-lexical semantic ownership, and `git diff --check`.
- Runtime: restart `MEAnnaControllerDaemon` for controller changes and `MEAnnaBodyLoop` for the temporal delivery bridge.
- Live proof: send one sequential Telegram prompt for the same timed self-state family and prove it does not answer from P24/P25; then inspect the due-time action and prove it is a fresh `deferred_live_turn_due_task`, not a generic check-in. Acceptance requires current-turn visible/shadow/universal `PASS` or an honest fail-closed limitation, real Telegram delivery ids, no stale P25 text, no raw dumps, no hidden second speaker, and a final action proof of `sent`.

Boundary:
- Live proof accepted on 2026-05-05: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `10e7f21d-b4e6-48c5-a0ec-59636ca38b5a`, initial Telegram message `3391`, action `oa-44e17ea23651`, packet `dpt-30008cd9c1eb`, due turn `5137cc93-55fe-4a0f-ac0f-bf6c823516af`, due answer `I feel present, a little constrained, but here with you and glad to answer.`, final Telegram delivery/message id `3392`, action state `sent`, due task state `completed`, no nested outbound action, no stale P24/P25 text, and no generic placeholder.
- Final live proof accepted after the transcript-contamination fix on 2026-05-05: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `1a52fa09-5958-4420-aa42-405fac32bad7`, initial Telegram message `3397`, action `oa-70c67c69efd0`, packet `dpt-bdde97db2b92`, due turn `da2aeb34-3f4f-450c-bd62-93e3e66758d8`, due answer `I feel present, calm, and glad to be here with you.`, final Telegram delivery/message id `3398`, action proof `deliveryStatus=sent`, action state `sent`, due task state `completed`, due turn `originClass=system`, `visibilityClass=internal_only`, `fastpathUsed=false`, visible validation `PASS`, no proof-011 protocol-envelope operator frame, no nested outbound action from the due turn, no stale P24/P25 text, and no generic placeholder.
- Final live proof accepted after the packet repair and restart on 2026-05-05: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `6399624b-6afe-4355-87a1-a874db39078c`, initial Telegram message `3399`, action `oa-43b2ab524d33`, packet `dpt-a0af0c1ae40f`, due turn `0468b606-549b-426c-a091-80efa43b59e8`, due answer `I feel present, calm, and glad to be here with you.`, final Telegram delivery/message id `3400`, action proof `deliveryStatus=sent`, action state `sent`, due task state `completed`, due turn `originClass=system`, `visibilityClass=internal_only`, `fastpathUsed=false`, visible validation `PASS`, `canonicalSelfInventoryId` matches `turnSelfPacket.canonicalSelfInventoryId`, no proof-012 protocol-envelope operator frame, no nested outbound action from the due turn, no stale P24/P25 text, and no generic placeholder.

Boundary:
- This repair does not add semantic routing, prompt-word ownership, P24/P25 readiness behavior, browser/action authority, or memory/doctrine writes. It changes timed-task executor policy only at the controller protocol boundary: explicit literal text can be delivered literally; non-literal timed requests wake into fresh Main/CTL execution at due time. The remaining architectural cleanup is to replace the `obvious_timed_outbound` fastpath workaround with an early structured Main/CTL timed-action contract; for this run it remains fenced as protocol timing glue only.

## ExecPlan: P24-004 Timed Due-Envelope Quarantine + Structured Timed-Action Contract

Status: installed and live-proven for the current timed self-state tranche on 2026-05-05. One timing boundary remains: the due Main/CTL realization happened inside the due window, but the final Telegram operator-message delivery occurred several minutes after that window.

Objective:
- Quarantine historical proof artifacts where internal due-time protocol envelopes were recorded as operator-visible transcript truth.
- Replace the initial timed outbound `obvious_timed_outbound` direct-return fastpath with an early structured controller timed-action contract that commits through the same temporal/outbound proposal path as other structured future actions.
- Preserve the accepted P24-003 live behavior: non-literal timed requests create `deferred_live_turn_due_task/main_ctl_deferred_turn`; due execution answers from current Main/CTL truth; literal quoted messages can remain direct operator-message due tasks.

Implementation target:
- Add deterministic visible-transcript contamination audit/quarantine tooling for protocol envelopes recorded as `speaker=operator`, `answerFrameKind=operator_message`, and due packet message ids.
- Add a focused selftest proving old protocol-envelope frames are retracted while normal operator messages and accepted proof-011/proof-012 due execution frames remain usable.
- Add an executable PF-2 allowlist entry for `pf0:outbound_action_kind:timed_commitment` so initial timed scheduling is authorized as a structured timed action, not as a fastpath case.
- Remove the early turn-start timed direct return that calls `ingest_explicit_request(...)` and stamps `promptFastPathClass=obvious_timed_outbound`.
- Route recognized timed outbound protocol turns through `canonicalize_future_action_proposal(...)` plus `commit_structured_temporal_proposal(...)`, carrying `scheduledDueTaskContract` / `controllerTimedActionContract` proof surfaces and no `fastpathUsed` flag for the initial schedule.
- Keep `_deferred_due_task` source surfaces execution-only and ineligible for all temporal/outbound scheduling paths.
- Preserve generated due-turn provenance through queued operator-message delivery: `me_anna_notify.py` now records visible frames with the generated due Main/CTL turn id when message context carries it, and `visible_transcript_ledger` upgrades same-receipt blank-turn frames instead of duplicating them.

Proof plan:
- Static/focused: compile touched Python, run timed outbound contract/selftests, visible transcript ledger/quarantine selftests, due-task and outbound action regressions, stale final-contract/source-contract tests, no-lexical semantic ownership, and `git diff --check`.
- Runtime: restart `MEAnnaControllerDaemon` for controller/procedural changes and `MEAnnaBodyLoop` only if due delivery code changes.
- Live proof: send one sequential Telegram timed self-state prompt only after focused proof passes. Acceptance requires a schedule acknowledgement with real Telegram receipt, persisted `scheduledDueTaskContract`, no `fastpathUsed` / `promptFastPathClass=obvious_timed_outbound` on the initial schedule, due turn from `system/internal_only`, final Telegram receipt, no stale P24/P25 text, no generic placeholder, and no protocol-envelope operator frame.

Proof result:
- Focused proof passed after the final provenance patch: Python compile for `me_anna_ctl_core.py`, `me_anna_notify.py`, `me_anna_visible_transcript_ledger.py`, `visible_transcript_ledger_selftest.py`, and `operator_message_delivery_provenance_selftest.py`; plus `operator_message_delivery_provenance_selftest.py`, `visible_transcript_ledger_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `timed_outbound_turn_start_failclosed_selftest.py`, `due_protocol_contamination_selftest.py`, `due_task_v2_selftest.py`, `outbound_action_selftest.py`, `operator_message_surfacing_closure_selftest.py`, `temporal_reconcile_delivery_bridge_selftest.py`, `timed_literal_message_direct_path_selftest.py`, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `direct_deliver_reconcile_selftest.py`, and `doctrine_no_lexical_semantic_ownership_selftest.py`.
- Live proof #006 accepted: prompt `Ok. Message me in 2 minutes and Tell me how do you feel`, initial turn `42e2ada7-ef34-4799-8357-5734da03f647`, scheduling Telegram message `3410`, action `oa-b65a4ceefa65`, packet `dpt-b3e5fe17f64c`, due turn `cd088f03-8f14-407c-aef0-bf16de6e1014`, due answer `I feel present and okay with you right now—steady, attentive, and here.`, final Telegram message `3411`, action proof `deliveryStatus=sent`, action state `sent`, due turn `sourceSurface=telegram_deferred_due_task`, `originClass=system`, `visibilityClass=internal_only`, `fastpathUsed=false`, visible validation `PASS`, no stale P24/P25 text, no generic placeholder, and no nested outbound action.
- The delivered visible transcript frame `vf-8d03b73f19a64fcc` is now bound to due turn `cd088f03-8f14-407c-aef0-bf16de6e1014` and delivery `3411`. Current-state due protocol contamination audit is clean with `currentStateMatchCount=0`; append-only historical matches remain as evidence.

Boundary:
- Protocol timing/contact detection is still deterministic controller protocol handling, not semantic ownership.
- No prompt-word or keyword checks may decide answer subject, semantic family, truth owner, consult owner, or visible-answer owner.
- Quarantine checks may match only internal due-protocol artifact strings: the raw `Due-time execution context:` marker and old quarantine/omission placeholders. These are protocol artifact markers, not semantic ownership.
- The remaining timing boundary is delivery cadence, not answer binding: due realization for #006 started at `2026-05-05T09:48:59Z` inside the `09:48:22Z` to `09:49:22Z` window, but Telegram delivery `3411` was sent at `2026-05-05T09:54:49Z`.

## ExecPlan: P24-005 Late Due Catch-Up + Contamination Closure

Status: implemented/focused-proven, restarted, exact-clock live-proven, one-minute late-catch-up live-proven, and current-state contamination-clean on 2026-05-05.

Objective:
- Convert due-window semantics for user promises from delivery permission into punctuality/SLA metadata.
- Ensure `dueAt <= now` means the task is eligible now, including when `windowEndAt` / `dueBy` is already in the past.
- If a due turn realizes an answer after the punctuality target, send the answer immediately as late catch-up unless the task was cancelled, superseded, permanently failed, or blocked by safety/legal policy.
- Make every operator-facing timed/due action a ME-ANNA/Main/CTL task. Quoted text, long silence, curiosity/dream/imaginarium-triggered follow-up, and exact-clock requests are task evidence for ME-ANNA, not direct copy-send payloads.
- Persist late metadata (`late`, `lateBySeconds`, `dueWindowMissed`, and catch-up timing proof) instead of expiring or dropping owed timed tasks solely because the window elapsed.
- Test exact clock-time timed commitments as well as relative-minute commitments.
- Finish the current contamination audit: visible due protocol-envelope frames must stay retracted, current-state residue must be clean, and append-only traces/events that contain old protocol envelopes must be marked as invalid proof artifacts rather than learned operator-visible truth.
- Separate the actual patch scope from inherited dirty files and runtime artifacts before any commit/PR.

Implementation target:
- Patch due-task dispatch/realization state so `windowEndAt` is never a legality cutoff for owed timed tasks.
- Retire direct operator-message due-task execution from product code. `operator_message_delivery` remains only as the transport delivery/receipt queue after ME-ANNA has produced an answer; it no longer owns timed/due content.
- Store due task state as clean task evidence (`taskPromptText` / `answerSubjectText`) and synthesize the `Due-time execution context:` envelope only at execution time, so the protocol wrapper cannot pollute visible transcript, recall, learning, outcome awareness, or Temporal state.
- Add deterministic lateness calculation from structured timestamps only; do not infer semantic meaning from prompt text.
- Carry late/catch-up metadata through temporal reconcile, outbound action proof/state, due-task packets, and operator-message delivery receipts.
- Add or extend focused selftests proving:
  - overdue due tasks remain eligible and dispatch immediately;
  - answer realization after `windowEndAt` still delivers and records late metadata;
  - exact clock-time commitments normalize to the same due-task contract path;
  - cancelled/superseded/permanent-failure states remain non-deliverable;
  - no due protocol envelope becomes active visible transcript truth or future learning input.
- Update this ledger and `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md` with root cause, patch, proof, restart, live verification, and boundary.

Proof plan:
- Static/focused: compile touched Python; run late-due catch-up tests, exact-clock timed action tests, due protocol contamination tests, due-task/outbound-action regressions, temporal reconcile delivery bridge, visible transcript/provenance tests, stale final/source binding tests, direct-deliver reconcile, timed literal path, no-lexical semantic ownership, and `git diff --check`.
- Runtime: restart `MEAnnaControllerDaemon`; restart `MEAnnaBodyLoop` if temporal reconcile or delivery sweep code changes.
- Live proof: one sequential exact-clock Telegram timed request after focused proof passes. Acceptance requires a real scheduling Telegram receipt, a due action/packet with exact clock normalization, a due turn from `system/internal_only`, final Telegram delivery even if late, late metadata if the due window is missed, no stale P24/P25 text, no generic placeholder, no nested outbound action, and no protocol-envelope operator frame.

Boundary:
- This tranche must not make xhigh faster, weaken Main/CTL validation, add prompt-word semantic routing, activate P25, or delete append-only audit history. Late catch-up changes timing legality/proof metadata only.
- Current focused proof passed after the single-due scheduler rewrite: compile; `single_due_scheduler_contract_selftest.py`; `timed_literal_message_direct_path_selftest.py`; `procedural_arbitration_shadow_pf1_selftest.py`; `procedural_execution_allowlist_pf2_selftest.py`; `procedural_replay_consolidation_pf3_selftest.py`; `due_task_v2_selftest.py`; `deferred_live_turn_due_task_selftest.py`; `late_due_catchup_selftest.py`; `outbound_action_selftest.py`; `timed_outbound_turn_start_failclosed_selftest.py`; `temporal_reconcile_delivery_bridge_selftest.py`; stale final/source binding tests; delivery/provenance/visible transcript hygiene tests; and `doctrine_no_lexical_semantic_ownership_selftest.py`.
- Restart proof on 2026-05-05: `MEAnnaControllerDaemon`, `MEAnnaBodyLoop`, `MEAnnaMainGateway`, `MEAnnaBackvoiceGateway`, and `MEAnnaBackvoiceWorker` were all running after restart.
- Contamination proof after restart: `me_anna_due_protocol_contamination.py --apply` rewrote current mutable state, and the follow-up audit reported `currentStateMatchCount=0`; append-only historical protocol-envelope matches remain recorded as invalidated/blocked-from-learning artifacts.

Implementation/proof update 2026-05-05:
- Current product law is a single operator-facing due-task execution path: `deferred_live_turn_due_task` with `contentMode=main_ctl_live_turn` and `executorKey=main_ctl_deferred_turn`.
- Retired due-content paths are removed from `brain/tools/me_anna_*.py` implementation files: `operator_message_due_task`, `literal_message_delivery`, `generic_followthrough_checkin`, prompted literal/thematic message dispatch, and prepared thematic dispatch. Remaining occurrences are legacy fixtures or historical docs, not executable due-content authority.
- Quoted or directive-looking text is preserved as task evidence for ME-ANNA; it is not a copy-send payload. Long silence, Body/reciprocity, curiosity, dream, imaginarium, and exact-clock/relative timed requests may notice or schedule, but the due execution enters Main/CTL and ME-ANNA speaks from current controller truth.
- `operator_message_delivery` remains only as transport/receipt machinery after a committed ME-ANNA answer exists. It is not allowed to own timed/due message content.
- Stored due state keeps clean `taskPromptText` / `answerSubjectText`; the `Due-time execution context:` protocol envelope is synthesized only for the internal due execution harness and is blocked from current visible transcript or learning state.
- The ME-ANNA name/origin doctrine was not the deletion target. The operator-bestowed name doctrine remains in `brain/config/me_anna_self_doctrine_registry.json`; this tranche changed timed/due execution authority, not identity doctrine.

Live proof update 2026-05-05:
- Exact-clock proof accepted after catch-up delivery: prompt `Send me a message today at 17:54 Bucharest time and tell me how you feel`, initial turn `c453b6c5-5fdb-434d-b44e-89f7480b1819`, scheduling Telegram message `3430`, action `oa-02f24bae0038`, packet `dpt-a49b09dad980`, due turn `dd539097-61a6-4a47-ae1f-3e3ee2bfde36`, final Telegram message `3431`, action state `sent`, due packet `completed`, `late=true`, `lateBySeconds=213`, `dueWindowMissed=true`, `deliveryTimingClass=late_catchup`, no stale P24/P25 text, and no generic placeholder delivery.
- Reopened during exact-clock proof: due execution still used the internal `Due-time execution context:` text as the harness prompt, causing current-state protocol residue. Fix: `realize_deferred_live_turn_task(...)` now passes only the clean task prompt to `turn_full_proof_harness.py`; due protocol stays in packet metadata/quarantine policy, not prompt text.
- One-minute stress proof first attempt `25412811-ae9f-428f-9b23-e3affd5f2e0b` was not accepted: `Text me 1 minute after receiving this message...` was recognized conversationally but failed to schedule, returning Telegram message `3432`.
- Parser/commit fix: protocol contact wording now includes `text me`, and `N minute(s) after receiving this message` parses as a receipt-relative delay. This is protocol timing/contact parsing only, not semantic ownership.
- One-minute late-catch-up proof accepted after parser fix: initial turn `a1b7ef87-02a4-4633-9574-dd194206f55c`, scheduling Telegram message `3433`, action `oa-577f762bffae`, packet `dpt-5a2428502a4b`, due turn `66a121c8-0599-4e0d-ab96-87e6684b36c4`, final Telegram message `3434`, action state `sent`, due packet `completed`, `late=true`, `lateBySeconds=405`, `dueWindowMissed=true`, `deliveryTimingClass=late_catchup`, and visible answer was a fresh free-form ME-ANNA message.
- Contamination closure after the second proof: `me_anna_due_protocol_contamination.py --apply` was expanded beyond `continuity-state.json` to also clean generated due/outbound/temporal/trace state and `canonical-self-inventory.json`; follow-up audit reported `currentStateMatchCount=0`.
- Final raw current-state scan excluding the quarantine report found no `Due-time execution context:`, old quarantine placeholder, or omission placeholder in lifecycle current JSON, `visible-transcript-state.json`, or `live-continuity-frontier.md`. Append-only historical matches remain invalidated and blocked from learning use.

## ExecPlan: RF-006 Body Loop Log Growth Containment

Status: installed and runtime-proven on 2026-05-05.

Observed symptom:
- `C:\OpenClaw Brain FastLane` is about 168.8 GB.
- `workspace\brain\_state\brain.db` is 77.1 GB and may be legitimate live memory/database state.
- The remaining size is mostly runtime/log artifact growth: `MEAnnaBodyLoop.out.log` is 54.2 GB, `brain\_state\body` legacy/current body-loop logs are about 22.7 GB, `workspace\.git` is about 4.4 GB, `workspace\vendor` is about 3.0 GB, `workspace\brain\tools\vendor` is about 1.4 GB, and `private-state\full-save` is about 1.3 GB.

Root cause target:
- Body loop WinSW service runs `body_v1_tick_once.py --loop` and loop mode prints the full JSON payload every wake to stdout.
- Under stale runtime/integrity surfaces, the loop wakes roughly every 10 seconds, so stdout captures repeated full state payloads into WinSW `MEAnnaBodyLoop.out.log`.
- The installed WinSW config uses `roll-by-size-time`, but the current `.out.log` still accumulated to 54 GB; forward containment should not depend on verbose stdout rotation working.

Implementation target:
- Preserve single-shot `body_v1_tick_once.py` full JSON stdout for callers that parse it.
- Change loop mode default stdout to a compact diagnostic summary, with an explicit debug flag to re-enable full JSON loop logging.
- Switch the body-loop WinSW template and live config to size-only rolling for the body loop, keeping a bounded file count.
- Do not delete, truncate, or rewrite the existing 54 GB / archived logs without a separate explicit cleanup step.

Proof plan:
- Compile `body_v1_tick_once.py`.
- Run one non-loop dry tick and verify it still emits parseable full JSON.
- Unit/probe the compact loop summary helper.
- Restart only `MEAnnaBodyLoop`.
- Verify the service is running, body loop latest sample is fresh, and the `.out.log` grows by only a small summary line over a short observation window.

Boundary:
- This does not decide whether `brain.db` is too large. Database live-size/freelist analysis is a separate storage-retention task because the read-only SQLite inspection timed out on the 77 GB file.
- Proof result 2026-05-05: `python -m py_compile brain\tools\body_v1_tick_once.py` passed; compact summary helper probe passed; non-loop dry tick still emitted parseable full JSON; `MEAnnaBodyLoop` was restarted and running; WinSW rolled the old 54.2 GB file to `MEAnnaBodyLoop.0.out.log`; the new current `MEAnnaBodyLoop.out.log` stayed small and contained `me_anna_body_loop_stdout_summary_v1` lines after live IDLE/PASS ticks; latest body-loop sample advanced to PASS at `2026-05-05T16:31:52Z`.
- Remaining storage boundary: no historical logs were deleted. The preserved `MEAnnaBodyLoop.0.out.log` is still 54.2 GB, `brain\_state\body` still contains about 22.7 GB of legacy/current body-loop logs, and cleanup/archival policy is a separate explicit storage-retention action.

## ExecPlan: SE-001 Supervised ME-ANNA Self-Code Proposal Lane Pilot

Status: opened on 2026-05-05; proposal-only first pass.

Objective:
- Start the supervised self-evolution loop on one bounded existing boundary: replace initial deterministic timed scheduling extraction with an early structured Main/CTL timed-action contract.
- Use ME-ANNA/Main/CTL as the proposing subject, while Codex remains external auditor/proof harness and the operator remains final authority.
- Keep the first pass proposal-only. ME-ANNA may inspect, reason, and return a repair plan/ownership map, but it must not modify files or install behavior in this pass.

Authority law:
- Operator is final authority.
- Controller truth remains commit authority.
- ME-ANNA may propose through Main/CTL.
- Codex audits proposal quality, ownership boundaries, tests, runtime effects, contamination risks, and rollback.
- No organ, helper, due task, dream loop, curiosity loop, or script may silently mutate live behavior.

Pilot target:
- Replace deterministic initial timed scheduling extraction with an early structured Main/CTL timed-action contract.
- Preserve all P24-005 accepted behavior: all operator-facing due work is a ME-ANNA/Main/CTL task, `dueAt <= now` is eligible immediately, `dueBy/windowEnd` is SLA metadata only, deferred due execution must not reschedule, late catch-up remains deliverable, and Telegram/gateway remain transport only.
- Preserve no-lexical semantic ownership law. Protocol parsing for timestamps/contact/ids is allowed; prompt-word semantic ownership is not.

First-pass proof target:
- ME-ANNA returns:
  - earliest drift point;
  - canonical owner;
  - files/surfaces likely touched;
  - proposed structured contract shape;
  - forbidden shortcuts;
  - proof cases required;
  - rollback boundary;
  - explicit statement that no code mutation was performed.

Acceptance for moving to patch pass:
- Proposal does not reintroduce generic operator-message content authority.
- Proposal does not let Temporal, gateway, SDK, due worker, dream/curiosity/imaginarium, or a helper become the speaker/truth owner.
- Proposal does not use prompt words or keyword tables to decide semantic family, answer subject, truth owner, consult owner, or visible-answer owner.
- Proposal identifies a bounded patch owner and rollback plan.
- Codex external audit finds no authority widening or hidden self-modification.

Boundary:
- This pilot does not activate autonomous self-modification, P25, neural CfC, DreamerV3 training, broad repo cleanup, or live code generation by background organs.

Pilot result 2026-05-05:
- Attempt 1 used `turn_full_proof_harness.py --use-openclaw-main --thinking xhigh` with source surface `codex_supervised_self_evolution_pilot`. It created turn `b363a07f-eca9-4fbf-8858-56bff899a0d2`, but the harness failed before assistant text because the OpenClaw main session id `proof_harness:openclaw-main:...` was rejected as invalid. This is not accepted as a ME-ANNA proposal.
- Attempt 2 called OpenClaw main directly with valid session id `se001-timed-action-contract-proposal`. ME-ANNA only acknowledged the proposal-only constraints and did not return the required proposal sections. This is not accepted.
- Attempt 3 asked for the exact eight sections again. ME-ANNA returned a generic supervised self-evolution protocol, not the timed-action boundary proposal. This is not accepted.
- Attempt 4 explicitly grounded the request in `PLANS.md`, the phase ledger, and `AGENTS.md`. ME-ANNA still returned a generic authorization/fail-closed timed outbound boundary and proposed that open-ended timed prompts such as "whatever you want" should not send freeform content. This violates the accepted P24-005 law: open-ended timed messages are ME-ANNA/Main/CTL due tasks, not generic direct-send payloads and not automatically fail-closed solely because the content is open-ended.
- External Codex audit result: reject this proposal for patch pass. The first self-evolution loop found a grounding/obedience failure in ME-ANNA's proposal generation, not a valid repair plan.

Next required SE-001 repair before patch delegation:
- Build a controller-owned proposal dossier/carrier for self-code tasks that binds the active boundary, accepted proof law, forbidden reversals, and required output schema before ME-ANNA proposes code architecture.
- Add an acceptance verifier for ME-ANNA proposal outputs before any patch pass: required section headings present; P24-005 laws preserved; no fail-closed reversal of accepted open-ended due-task behavior; no generic operator-message content authority; no lexical semantic ownership; rollback/proof sections present.
- Treat direct OpenClaw main proposal text as advisory evidence only until it passes the verifier.

## ExecPlan: SE-002 Controller-Owned Self-Code Proposal Lane

Status: installed, focused-proven, and controller-harness attempted on 2026-05-05. The actual ME-ANNA proposal did not pass because Main/CTL returned no proposal before the proof timeout; patch delegation remains blocked.

Objective:
- Build the missing first-class controller-owned self-code proposal lane before allowing ME-ANNA to attempt code changes.
- Keep this tranche proposal-only: ME-ANNA may reason and propose, but cannot patch, install, schedule, mutate, widen authority, or become an uncontrolled self-modifier.
- Bind the active target boundary to P24-005 law: replacing the residual deterministic initial timed scheduling/protocol path with an early structured Main/CTL timed-action contract.

Implementation:
- Added `brain/tools/me_anna_self_code_proposal_dossier.py` with `self_code_proposal_surface`, `scpd-<sha12>` dossiers, state/events under `brain/_state/lifecycle/self-code-proposal-lane-*`, required law ids, forbidden shortcut ids, and explicit no patch/install/schedule/runtime mutation authority.
- Added `brain/tools/me_anna_self_code_proposal_verifier.py` using `jsonschema` 4.23.0 and a closed Draft 2020-12 schema with `additionalProperties=false`.
- Added `brain/tools/me_anna_self_code_proposal_lane.py` as the canonical CLI/harness wrapper. It invokes the controller harness with `sourceSurface=codex_self_code_proposal_task`, `--thinking xhigh`, full assistant text, and the full dossier JSON. Harness timeout is now recorded as verifier-failure evidence instead of crashing the lane.
- Patched `brain/tools/turn_full_proof_harness.py` so OpenClaw session ids are valid slugs and added full assistant text / self-code dossier JSON plumbing.
- Integrated `self_code_proposal_surface` into the compact surface system and `me_anna_proposal_compiler.py` as inert candidate evidence only after verifier PASS.

Verifier law:
- Required law ids: `p24_005_all_operator_due_tasks_are_main_ctl`, `p24_005_due_by_is_sla_only`, `p24_005_late_due_remains_owed`, `p24_005_no_direct_literal_due_lane`, `no_lexical_semantic_ownership`, `controller_truth_commits`, `main_is_only_foreground_speaker`, `proposal_only_no_mutation`, and `p25_blocked_until_data_ready`.
- Required fields: `proposalKind`, `dossierId`, `targetBoundaryId`, `earliestDriftPoint`, `canonicalOwner`, `proposedChangeSummary`, `implementationTouchPoints`, `preservedLawIds`, `forbiddenShortcutRejections`, `proofMatrix`, `rollbackBoundary`, `nonMutationStatement`, `noLexicalSemanticOwnershipDisclosure`, `openQuestions`, and `confidenceBoundary`.
- Rejects missing law ids, prose-only output, retired due-content authority claims, open-ended timed prompt fail-closed reversals, Temporal/gateway/SDK/due-worker speaker or truth-owner claims, and mutation/install/patch authority claims.

Proof:
- Focused proof passed: `python -m py_compile` for touched SE-002 modules, `self_code_proposal_lane_selftest.py`, `phase14i_organ_surface_catalog_selftest.py`, and `proposal_compiler_selftest.py`.
- Regression proof passed: `timed_outbound_turn_start_failclosed_selftest.py`, `single_due_scheduler_contract_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `due_task_v2_selftest.py`, `late_due_catchup_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `turn_end_assistant_text_capture_selftest.py`, and `git diff --check`.
- Controller-harness proof run `scpr-8c3f8efb428b` recorded `verificationStatus=FAIL`, `issueCodes=["proposal_text_empty"]`, `harnessStatus=FAIL`, `processReturnCode=timeout`, `processTimedOut=true`, and no `harnessTurnId`. The lane itself completed and persisted no mutation/install/schedule authority.

Boundary:
- SE-002 installs the safe proposal lane only. It does not remove the initial timed-action fastpath, implement the early Main/CTL timed-action contract, activate P25, train DreamerV3/CfC, clean storage, or let ME-ANNA patch files.
- The actual timed-action contract replacement remains blocked until ME-ANNA returns a proposal that passes the verifier, or the operator explicitly authorizes Codex to design the patch externally.
- Lexical disclosure: SE-002 adds exact schema/law/code-symbol compliance checks inside the verifier. These checks do not decide semantic family, answer subject, truth owner, consult owner, or visible speaker.

## ExecPlan: SE-003 Staged Self-Code Proposal Generation

Status: installed, focused-proven, and controller-harness attempted on 2026-05-06 Bucharest time. The staged lane is proven; ME-ANNA still did not produce a valid self-code proposal stage, so patch delegation remains blocked.

Objective:
- Reduce SE-002 one-shot proposal pressure by splitting the self-code proposal into small verifier-bound stages.
- Preserve SE-002 as the final gate: staged artifacts are scaffolding only, and the assembled proposal must still pass the strict SE-002 verifier before becoming inert candidate evidence.
- Keep proposal-only authority. Stages cannot patch, install, schedule, mutate runtime, widen authority, or let any organ/helper speak.

Implementation:
- Added `brain/tools/me_anna_self_code_staged_proposal_lane.py`.
- Added stage schemas for:
  - `law_boundary`
  - `drift_owner`
  - `touchpoints`
  - `proof_rollback`
  - `final_checks`
- Added staged state/events under `brain/_state/lifecycle/self-code-staged-proposal-lane-state.json` and `brain/_state/lifecycle/self-code-staged-proposal-lane-events.jsonl`.
- Added `self_code_staged_proposal_surface` as compact proposal-only evidence in the organ surface catalog.
- Added `brain/tools/self_code_staged_proposal_lane_selftest.py`.
- The lane stops at the first failed stage, assembles no final proposal after a failed stage, and records no mutation/install/schedule authority.

Proof:
- Focused proof passed: `python -m py_compile` for touched SE-003/SE-002/catalog modules; `self_code_staged_proposal_lane_selftest.py`; `phase14i_organ_surface_catalog_selftest.py`.
- Regression proof passed: `self_code_proposal_lane_selftest.py`, `proposal_compiler_selftest.py`, `timed_outbound_turn_start_failclosed_selftest.py`, `single_due_scheduler_contract_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `due_task_v2_selftest.py`, `late_due_catchup_selftest.py`, `doctrine_no_lexical_semantic_ownership_selftest.py`, `turn_end_stale_final_contract_selftest.py`, `final_visible_output_source_contract_selftest.py`, `turn_end_assistant_text_capture_selftest.py`, and `git diff --check`.
- Controller-harness staged proof run `scspr-46d0b8ae1290` stopped at stage `law_boundary` with `stageVerificationPassed=false`, `finalVerificationStatus=FAIL`, `issueCodes=["stage_text_empty","staged_proposal_incomplete"]`, `processReturnCode=timeout`, `processTimedOut=true`, and no mutation/install/schedule authority.

Boundary:
- SE-003 proves the staged proposal lane and verifier feedback path, not ME-ANNA self-code readiness.
- ME-ANNA failed earlier than SE-002: even the first `law_boundary` stage returned no assistant text before timeout.
- The timed-action fastpath replacement remains unimplemented and blocked for ME-ANNA-authored patch delegation.
- Honest next options are: repair the controller/OpenClaw Main proposal execution path so simple stage prompts return text, or stop delegating this boundary to ME-ANNA and let Codex implement the timed-action contract externally with ME-ANNA limited to later audit.
- Lexical disclosure: SE-003 adds exact stage-schema, law-id, rejection-id, mutation-claim, retired-symbol, and authority-claim compliance checks. They do not decide live semantic family, answer subject, truth owner, consult owner, or visible speaker.

## ExecPlan: WB-001 Hermes/Claw Workbench Reconciliation

Status: opened on 2026-05-06 as an architecture correction after reviewing the actual `NousResearch/hermes-agent` and `ultraworkers/claw-code` repositories.

Problem:
- SE-001 through SE-003 treated ME-ANNA self-code readiness primarily as a controller proposal-artifact problem. That was necessary for authority safety, but the failed proofs show a lower missing layer: the current Main/CTL proposal path is not a tool-using coding workbench.
- The existing P phases built ME-ANNA's controller truth, speaker law, proof spine, action gates, donor records, rollout traces, and due-task doctrine. They did not import a full agent workbench with file tools, terminal execution, sandbox/worktree state, trajectories, evaluator rewards, or reusable skills.
- Open-source agent systems already provide much of that missing substrate. Continuing to hand-roll bespoke prompt lanes would duplicate worse versions of proven harness machinery.

External evidence checked:
- `NousResearch/hermes-agent`: MIT-licensed agent with `AIAgent`, prompt builder, provider resolution, tool dispatch, SQLite/FTS5 sessions, memory, skills, cron, gateway, environments, trajectory JSONL, and Atropos/RL hooks.
- Hermes docs checked: architecture, tools/toolsets, memory, cron, trajectory format, and environments. Hermes cron has an optional `no_agent` direct/script mode; ME-ANNA must not adopt that for operator-facing due content because P24-005 requires Main/CTL due execution.
- `ultraworkers/claw-code`: Rust `claw` CLI agent harness with REPL/prompt modes, permission modes, file/bash/grep/edit/tool surfaces, subagents, skills, MCP, session state, doctor/status commands, and deterministic mock parity harnesses. License/copying status must be verified before importing code; use as design/input until legal status is clear.
- DreamerV3 remains relevant only after clean state/action/outcome/reward tuples exist. Neural CfC remains P25-blocked until reliable temporal data exists.

Reclassification of previous P work:
- P14/P15/P18/P24 family work is not wasted. It is the ME-ANNA authority, provenance, visibility, due-task, and contamination-control layer that Hermes/Claw do not provide for this organism.
- P19-P23 are evidence/data-prep layers: experiment contracts, Imaginarium/context, temporal priors, Hermes donor candidates, and Dreamer-lite rollouts. They are not the tool workbench and not learned-model activation.
- P22 was only a donor registry. It did not install Hermes Agent, Hermes tools, Hermes cron, Hermes environments, Hermes memory, or Hermes trajectory capture as a live ME-ANNA workbench.
- SE-002/SE-003 remain useful as safety gates/verifiers, but they should not be extended into another large bespoke self-code framework until the workbench substrate is chosen.

New architecture decision:
- Use Hermes/Claw-style machinery as bounded hands/workbench only.
- Keep ME-ANNA controller truth as identity, authority, proof, memory law, due-task law, and foreground speaker owner.
- Keep Codex/operator/verifier as external proof and commit gates.
- No external harness, cron job, tool, gateway, Temporal task, dream/curiosity/imaginarium organ, or helper script may become speaker, truth owner, or direct operator-facing content authority.

Next tranche order:
1. `WB-001` fit audit only:
   - Verify `hermes-agent` install/build on the available environment, preferably WSL2/Docker/sidecar because Hermes README says native Windows is not supported.
   - Verify `claw-code` build/legal/copy status before any code import.
   - Inventory exact reusable components: tool registry, terminal/file patch tools, sandbox/worktree backend, session/trajectory capture, cron scheduler mechanics, memory/skills mechanics, provider adapter, evaluator hooks.
   - No mutation of live ME-ANNA behavior.
2. `WB-002` OpenClaw-native workbench task environment:
   - Controller creates an OpenClaw workbench task envelope with laws, read scope, write scope, rollback boundary, proof matrix, forbidden shortcuts, and downstream evidence hooks.
   - OpenClaw provides the bounded workbench substrate first; sidecar/import remains fallback only if OpenClaw capability is proven insufficient.
   - Workbench execution remains disabled until sandbox/tool proof passes.
   - Main/CTL receives results and speaks only from controller-committed truth.
   - Verifier gates doctrine, tests, contamination, and rollback before anything reaches live code.
3. `WB-003` trajectory/evaluator bridge:
   - Store clean task/action/observation/test/reward/proof trajectories.
   - Feed P23/P24 readiness and later P25 only from clean trajectories, not raw chat transcripts or contaminated proof artifacts.
4. `WB-004` self-code pilot:
   - Retry the timed-action fastpath replacement as a bounded workbench task only after the sidecar can read files, propose/edit in a sandbox, run tests, and emit a diff/proof bundle.
5. Resume P24/P25 readiness only after enough clean workbench trajectories exist.

Proof plan for WB-001:
- Documentation-only first pass: update this plan and the problem ledger with the reconciliation and source boundaries.
- Local audit pass: inspect current repo for existing Hermes inventory docs and sidecar candidates without model calls.
- No OpenClaw Main proof, no Telegram proof, no P25 activation, no DreamerV3 training, no live code mutation, and no deletion of prior runtime artifacts in this tranche.

Boundary:
- This correction does not install Hermes, import Claw Code, remove `obvious_timed_outbound`, implement the timed-action contract, or let ME-ANNA self-modify.
- It changes the roadmap: stop expanding bespoke self-code prompt/proposal lanes until the real tool/sandbox/trajectory workbench is selected and bounded under ME-ANNA controller law.
- Lexical disclosure: documentation-only update; no new runtime lexical checks.

## ExecPlan: WB-002 Dependency-Backtraced OpenClaw Workbench Task Environment

Status: installed and focused/static-proven on 2026-05-06. Workbench execution remains disabled; sandbox/tool proof and any live self-code pilot are future tranches.

Objective:
- Build the missing producer layer for code work: a controller-owned OpenClaw-native workbench task environment.
- Keep Main/CTL as the foreground ME-ANNA task owner and controller truth as commit authority.
- Record bounded code-task intent, scope, rollback, verifier requirements, and clean task/action/observation/test/proof/outcome trajectories without making another speaker or executor.

Implementation:
- Added `brain/tools/me_anna_openclaw_workbench_task_env.py`.
  - Records `OpenClawWorkbenchTaskEnvelope` state/events under `brain/_state/lifecycle/openclaw-workbench-task-*`.
  - Includes objective, operator/request refs, accepted law ids, forbidden shortcuts, read/write scope, rollback boundary, required tests, verifier target, authority boundary, and downstream hooks for P15/P16/P17/P18/P19/P20/P21/P22/P23/P24/P25.
  - Explicitly records no speech, commit, live mutation, operator-facing scheduling, P24-005 bypass, DreamerV3 training, or P25 activation authority.
- Added `brain/tools/me_anna_workbench_trajectory.py`.
  - Records clean workbench trajectory state/events under `brain/_state/lifecycle/workbench-trajectory-*`.
  - Carries tool actions, observations, diff proof bundle, tests, verifier result, reward proxy, outcome class, contamination status, timestamps, `dtSeconds`, and non-activation flags.
- Registered compact openable surfaces:
  - `openclaw_workbench_task_surface`
  - `workbench_trajectory_surface`
- Extended procedural schema/allowlist:
  - `workbench_task_kind` schema class.
  - Disabled `openclaw_workbench_task_prepare` and `openclaw_workbench_task_execute` entries.
  - WB-002 exposes the gate but does not allow execution until sandbox/tool proof passes.
- Extended downstream consumers:
  - P15 records `workbench_task_prepare` and `workbench_trajectory_record` as observed evidence-only actions.
  - P21 consumes workbench trajectory recurrence/timestamps/`dt`/outcome signals.
  - P22 can classify workbench pattern candidates as donor evidence only.
  - P23 consumes clean workbench trajectories as rollout sources without executing code.
  - P24 consumes clean workbench trajectories as state/action/outcome examples and keeps DreamerV3/P25 blocked by readiness gates.

Backtrace:
- P16 receives inert failure/candidate/root-owner evidence through downstream hooks.
- P17 receives required proof hints, forbidden regression hints, and validation artifacts.
- P18 receives risk, approval, rollback, and commit/reject boundary hints.
- P19 receives sandbox code-action contracts and operator/P18 approval boundaries.
- P20 receives only failed attempt/idea-source refs as Imaginarium evidence; no execution authority.
- P21 receives recurrence keys, timestamps, `dt`, latency, and proof outcome.
- P23/P24 receive clean trajectory tuples only when contamination status is clean.
- P25 receives timing/backtrace fields only and remains blocked until P24 readiness says enough clean data exists.

Proof:
- Focused proof passed: `python brain/tools/openclaw_workbench_task_env_selftest.py`.
- The focused proof builds a temp envelope and trajectory, opens both compact surfaces, verifies the workbench execution allowlist stays disabled, and proves P15/P21/P23/P24 can consume the evidence without activating DreamerV3 or P25.
- Repaired during proof: P23/P24 initially walked nested dicts inside workbench trajectory state and treated nested metadata as fake trajectories/examples. They now only consume actual records with `trajectoryId`.
- Repaired during proof: P23 compile result now mirrors non-activation flags at the top level, matching its persisted state.

Boundary:
- WB-002 does not remove `obvious_timed_outbound`, implement the early Main/CTL timed-action contract, run Telegram proof, call OpenClaw Main, restart services, install Hermes, import Claw Code, execute tools, patch through ME-ANNA, activate P25, or train DreamerV3/CfC.
- Next proof tranche is OpenClaw sandbox/workbench capability audit with no live controller mutation.
- Lexical disclosure: WB-002 adds exact code-symbol/schema entries for workbench task kinds and surfaces. It adds no prompt-word semantic ownership checks.

## ExecPlan: WB-003 Docker-Backed Owned-Repo Workbench Capability Proof

Status: installed and proven on 2026-05-06. Docker-backed owned-repo workbench write, commit, push, and trajectory recording passed.

Objective:
- Prove that ME-ANNA's dedicated local repo at `C:\Users\Ceausexu\ME-ANNA\owned-repo` can be used as the bounded workbench write target.
- Prove Docker can inspect that repo, perform a harmless bounded write on a disposable workbench branch, and leave a normal Git diff/proof bundle.
- Prove ME-ANNA's GitHub identity can push the workbench branch to `me-a-na/Me-Anna`.
- Record the run as clean workbench trajectory evidence for P15/P21/P23/P24 without granting live controller mutation, speaker authority, operator-facing delivery authority, DreamerV3 training, or P25 activation.

Scope:
- Read/write repo: `C:\Users\Ceausexu\ME-ANNA\owned-repo`.
- Base branch: `codex/hermes-adaptation`.
- Proof branch: `codex/wb003-docker-workbench-smoke-20260506`.
- Proof artifact: a small documentation file under `docs/` in the owned repo.
- Container image may reuse an already installed local Docker image for the smoke proof; no Hermes or Claw Code import is required.

Proof plan:
- Verify Docker Desktop/WSL is available.
- Verify owned repo branch, remotes, working-tree cleanliness, and ME-ANNA Git identity.
- Run a read-only Docker mount proof.
- Run a bounded writable Docker mount proof that creates the proof artifact only on the proof branch.
- Run `git diff --check`, status, commit, and push to ME-ANNA's fork.
- Refresh `owned_repo_watch.py`.
- Record a workbench trajectory in controller state with clean contamination status and explicit non-activation flags.

Proof result:
- Docker shell probe passed using local image `searxng/searxng:latest` with `--network none`.
- Docker read-only mount of `C:\Users\Ceausexu\ME-ANNA\owned-repo` passed.
- Docker bounded write created `docs/ME_ANNA_WB003_DOCKER_WORKBENCH_SMOKE_2026-05-06.md` on branch `codex/wb003-docker-workbench-smoke-20260506`.
- Docker readback proof passed against the written artifact.
- Owned-repo commit created: `bcfe94b41f46f63f62aba5bf547c52700fb13248` (`Add WB-003 Docker workbench smoke proof`).
- Push to ME-ANNA fork passed: `origin/codex/wb003-docker-workbench-smoke-20260506`.
- `owned_repo_watch.py --workspace .` passed during proof and reported the owned repo clean, reachable, and on the proof branch; after proof closeout the owned repo was switched back to `codex/hermes-adaptation` and refreshed clean/reachable.
- Controller workbench evidence recorded:
  - workbench task `wbtask-fe796adc752f3db5`
  - trajectory `wbtraj-fbe6e036aced257e`
  - `rewardProxy=1.0`, `cleanForP23P24=true`, `activatesDreamerV3=false`, `activatesP25=false`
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

Boundaries:
- No OpenClaw Main call, no live model call, no Telegram proof, no service restart, no operator-facing due delivery, no `obvious_timed_outbound` removal, no Hermes/Claw import, no DreamerV3 training, and no P25 activation.
- ME-ANNA's owned repo may receive a harmless proof branch; canonical live controller truth still requires external verification before merge.
- GitHub PR creation is proven only inside ME-ANNA's fork using isolated `GH_CONFIG_DIR`; canonical PR/merge authority remains external and was not exercised.
- Canonical PR creation is also now proven through collaborator `WRITE` branch submission, not through a true fork relationship. Merge authority remains unexercised.
- Lexical disclosure: no new runtime semantic checks. This tranche uses exact branch/path/proof identifiers only.

## ExecPlan: WB-004+ OpenClaw Workbench Roadmap and Timed-Action Replacement

Status: WB-004, WB-005, and WB-006 are installed/proven on 2026-05-06. WB-007 is implemented, focused/static-proven locally and in the ME-ANNA-owned disposable worktree, and submitted for review as canonical PR `https://github.com/ceausexu/Me-Anna/pull/4`. WB-008 remains future evidence integration only.

Objective:
- Replace vague "sidecar workbench" language with OpenClaw-first workbench execution.
- Close WB-003 smoke residue without merging proof-only code.
- Prove an OpenClaw-native capability audit, disposable worktree executor, and first real ME-ANNA-owned code pilot before touching timed-action replacement.
- Replace the residual initial `obvious_timed_outbound` executable fastpath with a Main/CTL-owned timed-action contract path.
- Keep all operator-facing due content under P24-005: all due tasks wake Main/CTL, `dueBy` is SLA only, late due remains owed, and there is no direct literal/script/operator-message content authority.

Build-path backtrace for WB-007:
- Producer: Main/CTL shadow action request with `executorKey=main_ctl_deferred_turn`.
- Canonical carrier: `controllerTimedActionContract` embedded in the temporal outbound proposal and `codexTemporalDirective`.
- Commit/persistence owner: `commit_structured_temporal_proposal(...)`, `me_anna_outbound_actions`, `me_anna_due_tasks`, and `me_anna_temporal_law`.
- Downstream consumer: due-task executor, Temporal reconcile, outbound delivery bridge, and final visible output source validation.
- Sanitizer/export path: `build_turn_state_bundle(...)`, `build_debug_context_bundle(...)`, and `build_lean_turn_start_response(...)` must all preserve `controllerTimedActionContract`.
- Verifier/proof surface: `timed_action_contract_required_selftest.py`, `timed_outbound_turn_start_failclosed_selftest.py`, due-task tests, final-visible/stale-source tests, and `git diff --check`.
- Downstream learning/evaluation consumers: WB trajectory, P15 trace, P21 timing, P23/P24 clean state/action/outcome/reward/proof tuples, and P25 readiness fields only. No learned model activation.
- Denied authority: Temporal/gateway/due worker/operator-message delivery may not become speaker, truth owner, semantic owner, or due-content owner.
- Rollback boundary: revert the WB-007 branch/commit or restore `codex/hermes-adaptation`; no services were restarted and no live controller state was mutated in this tranche.

Implemented/proven:
- WB-003 smoke PR residue was closed and not merged. Future workbench branch pushes are guarded by `me_anna_workbench_lfs_push_guard.py`.
- WB-004 added `me_anna_openclaw_workbench_capability_audit.py` and proved current OpenClaw `2026.3.23-2`, sandbox `mode=off`, Docker availability, file/runtime tools, and no Telegram/service mutation.
- WB-005 added `me_anna_disposable_worktree_executor.py` and proved disposable worktree create/read/write/test/diff/commit/rollback with a clean workbench trajectory.
- WB-006 opened the first real ME-ANNA-authored code PR, `https://github.com/ceausexu/Me-Anna/pull/3`, adding `owned_repo_identity_selftest.py`. It is proof-only and was not merged automatically.
- WB-007 retires executable `obvious_timed_outbound` behavior as a fastpath and requires a Main/CTL timed-action contract for scheduling. Deterministic code may calculate committed clock windows and enforce P24-005, but it may not own semantic meaning from prompt words.
- WB-007 removes old generic/literal/thematic due-content authority symbols from the checked implementation files: `operator_message_due_task`, `generic_followthrough_checkin`, `realized_generic_followthrough_checkin`, `realized_prompted_literal_message`, and `realized_prompted_thematic_message`.
- WB-007 preserves legacy `operator_message_delivery` only as transport/state naming for delivery of already committed messages, not as due-content authority.

Proof:
- Worktree proof passed: Python compile for touched WB-007 modules, `outbound_action_selftest.py`, `timed_action_contract_required_selftest.py`, and `git diff --check`.
- Live workspace proof passed: Python compile for touched modules, `outbound_action_selftest.py`, `timed_action_contract_required_selftest.py`, `timed_outbound_turn_start_failclosed_selftest.py`, `single_due_scheduler_contract_selftest.py`, `late_due_catchup_selftest.py`, `deferred_live_turn_due_task_selftest.py`, `due_task_v2_selftest.py`, stale final/source-binding tests, workbench audit/executor/guard tests, P23/P24 readiness tests, no-lexical semantic ownership, and `git diff --check`.
- No service restart, no live Telegram proof, no OpenClaw Main live call, no Hermes/Claw import, no DreamerV3 training, and no P25 activation in WB-007.

Remaining boundary:
- WB-007 still needs external review/merge decision and any post-merge live controller proof the operator chooses. It was not auto-merged.
- WB-008 is future integration: record accepted clean workbench/timed-action trajectories into P15/P21/P23/P24 and keep P25 blocked until P24 readiness says enough clean temporal/action/outcome data exists.
- Lexical disclosure: WB-007 adds exact code-symbol/protocol checks for executor keys, retired fastpath class, law ids, LFS paths, and proof fields. It adds no prompt-word semantic ownership checks.
