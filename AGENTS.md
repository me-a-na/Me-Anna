# AGENTS.md
# ME-ANNA repo contract for Codex

## Mission

Build and harden ME-ANNA as one controller-owned organism.
Improve the real system without redesigning it from scratch.

## Constitutional law

- One organism.
- One shared self.
- One canonical controller truth layer.
- One foreground speaker.

Operational rule:

> organs may notice  
> ME-ANNA must deliberate  
> controller truth must commit  
> ME-ANNA must speak from current truth  
> no organ may speak or overclaim on its own

Role law:

- main = speaker / executor
- backvoice = reflective / advisory
- 11D = learning / noticing / proposal organ
- Temporal = orchestration substrate, not self
- SDK / gateway = transport / session shell, not self

Shared self-awareness does not widen authority.

## Durable engineering rules

- Preserve the current working boundary when one already exists.
- Fix the smallest real layer that explains the failure.
- Before implementation, run a full-stack backtrace for the behavior family: producer, canonical carrier, commit/persistence owner, downstream consumer, sanitizer/export path, verifier, final proof surface, downstream learning/evaluation consumers, authority denied, and rollback boundary.
- If any backtrace slot is unknown or missing, treat that as a blocker or explicit plan item before patching. Do not discover obvious downstream consumers by repeated patch/try loops.
- Every new carrier field or authority change must be proven at the producer, carrier, commit/persistence, final exported proof surface, and at least one regression consumer. A green internal producer test is not closure if the final sanitizer/export path drops the evidence.
- Keep truth, permission, temporal legality, sent/failed/expired state, provenance, and approval law outside SDK/gateway/model/Temporal ownership.
- Prefer one canonical owner per semantic field. Do not introduce competing writers for the same turn-truth surface.
- Keep hot paths thin. Heavy debug truth belongs in status/recover/debug/query surfaces, not ordinary turn flow.
- Synthetic/test/probe traffic must be tagged and quarantined so it cannot pollute visible turn truth.
- When sources conflict, prefer current controller/runtime truth over stale summaries and residue.
- Final-answer obedience contracts and universal-turn candidate answers must be current-turn anchored. A prior frame-bound contract with no matching current `turnId` / source contract id is stale evidence and must not choose or constrain the new visible answer.
- Turn-bound final-visible candidate surfaces require a known expected current `turnId`; if the expected turn id is missing, reject the surface instead of accepting a prior universal/final-answer contract.
- Timed outbound execution law after P24-005/WB-007: all operator-facing future tasks must wake as `deferred_live_turn_due_task` / `main_ctl_deferred_turn` so ME-ANNA answers at due time from current controller truth. Quoted or literal-looking text is task evidence for ME-ANNA, not direct copy-send due content. The due-time wrapper is protocol context only; the stored original request remains the answer subject and timing words must not trigger a second schedule.
- Direct-deliver reconcile proofs must be run-window-bound. Duplicate prompt text from an older turn is not proof for a current run unless the exact `turnId` was explicitly supplied and the delivered text/receipt still matches.
- Bounded live operator-surface testing is allowed when it is genuinely needed to prove a real user-visible behavior family.
  - Prefer internal/controller/synthetic checks first.
  - Use live tests at tranche boundaries or when the failure cannot be honestly proved any other way.
  - Keep live tests minimal, targeted, and evidence-bearing.
- For self-runtime answers, current bindable packet / controller truth wins; advisory lanes may enrich but must not gate facts the controller already owns.
- All ingress, processing, and egress inside ME-ANNA must be shaped by one compiled `CanonicalSelfInventory` before synthesis or commit.
- Selfhood may not be answered directly from lane-local or surface-local fragments such as `current_self_identity`, `current_self_topology`, `current_mission_posture`, quoted artifact forensics, recent followup carry, or raw episodic memory.
- Those subordinate self-related surfaces are evidence only. They may enrich or justify a compiled inventory, but they may not act as independent selfhood owners.
- If a self-claim, call-name, doctrine statement, organ fact, or architect-mind claim is not allowed by the current `CanonicalSelfInventory`, it must not surface in visible answers, hidden deliberation, or internal commits.
- For selfhood work, prefer controller-owned carriers over prompt-local heuristics:
  1. packet / seal
  2. typed referent
  3. minimal graph
  4. compiled proposal
  5. only then broader expansion if it still earns its keep
- For canonical selfhood authority specifically, prefer this order:
  1. CanonicalSelfInventory
  2. packet / seal
  3. typed referent
  4. minimal graph
  5. compiled proposal
  6. only then broader expansion if it still earns its keep
- Treat old semantic self-family logic as fallback / audit only once packet-owned turn truth exists; do not let it silently rewrite protected self-turn semantics.
- Future self-relevant organs/features must ship on day 0 with:
  - explicit self facts
  - role bounds
  - authority profile
  - active self workspace visibility
  - proof coverage
- On Windows in this repo, WinSW is the default service supervision model. Treat guardian-era code as fallback, residue, or rollback surface unless current evidence proves live ownership.
- ME-ANNA/OpenClaw live, proof, Telegram, Main, Backvoice, dream/idle/reflection, 11D, semantic judge, turn-understanding, and model-helper paths must default and floor model reasoning/thinking to `xhigh`. Do not use `--thinking low`, `--thinking off`, `--reasoning-effort high`, or weaker tiers for real ME-ANNA proof/live work unless the user explicitly requests a downgrade/protocol test, and disclose that exception.
- External-reference proof must distinguish controller surface ownership from backend capability. Controller-basic/direct-fetch and keyless managed DuckDuckGo are compatibility paths; they may prove receipt storage/fetch plumbing, but they do not close native/provider-backed internet access. For closure, use configured OpenClaw web providers or native Codex web search, and record capability diagnostics when unavailable.
- Browser/account work belongs under `P18-002`, not `P21`; `P21` is reserved for the Temporal Prior Compiler. Use an isolated OpenClaw browser profile for ME-ANNA by default, never the built-in `user` profile unless the operator explicitly authorizes real signed-in browser access for that action.
- Search, fetch, browser interaction, and account mutation are separate surfaces. `external_reference_surface` gathers read-only source receipts; `browser_surface` gathers interactive page evidence; `external_action_surface` governs mutations with approval, receipts, and rollback/compensation.
- P18-002 browser/action work is split into evidence first and mutation second: `browser_surface` may inspect/navigate/snapshot with the `me-anna` profile; `external_action_surface` may record mutation contracts; actual external/account mutation requires a P18 decision plus explicit operator approval for the exact action.
- Current P18-002 sandbox allowlist is intentionally narrow: create private GitHub repo `me-anna-sandbox`, create one harmless issue inside that repo, and P18-002f sandbox-only code actions after explicit approval. P18-002f may only create sandbox branches, create/update small files under `experiments/` or `proofs/`, open/comment/close sandbox PRs, and record receipts/compensation. Repo deletion, production repo mutation, secrets, `.github/` workflow mutation, billing/settings, invitations, permission changes, PR merge, force push, large/binary files, and non-sandbox actions remain forbidden unless a later approval/rollback tranche explicitly expands scope.
- P19 OperatorEvolutionContract is the only next-phase owner for experiment/evolution contracts. It may compile bounded contracts from structured P16/P17/P18 records and hand off approved work to P18/P18-002 action contracts, but it must not execute mutation directly, own final speech, write memory/doctrine, schedule tasks, or add prompt-word semantic ownership.
- P20 Imaginarium maturity must remain a Main/CTL-owned mode of the one organism, not a new organ, chamber, self, or speaker. Dream, Backvoice, Reflection, 11D, Temporal Prior Compiler, memory, self graph, external-reference receipts, and browser/action outcomes may contribute bounded material only as evidence.
- P20 ContextAttentionPolicy / MemorySparseIndexer is context-depth selection and evidence budgeting only. It may choose local exact window, compressed global handles, sparse exact anchors, or deferred heavy surfaces from structured Main/CTL contracts, required facts/surfaces, validation refs, traces, receipts, and authority boundaries; it must not route semantic meaning from prompt words.
- P20 Imaginarium proposals that need memory, doctrine, code, browser, GitHub, external web mutation, scheduling, or any other action must route to P19 OperatorEvolutionContract and then P18/P18-002 gates. Imaginarium, Backvoice, Dream, Reflection, 11D, the Temporal Prior Compiler, and context attention cannot execute or commit directly.
- P21 Temporal Prior Compiler is controller-owned advisory evidence only. It may aggregate recurrence, timing, salience, freshness, instability, pressure, confidence drift, and outcome trends from P15-P20 records; it may not route semantic meaning, own final speech, mutate memory/doctrine/code, schedule, execute actions, or activate a learned world model.
- Do not call P21 a neural `CfC`. Real `CfC` means Closed-form Continuous-time neural networks and is only a future learned-model candidate after enough reliable temporal tuples, offline evaluation, approval/rollback law, and sandboxed proof exist.
- P22 Hermes donor / skills / trajectory / RL is controller-owned donor evidence only. It may record donor mechanism candidates, skill/tool pattern candidates, trajectory import records, and RL/outcome signals with source/proof/rollback refs; it may not execute donor skills, vendor donor code, train RL, alter prompts, patch controller behavior, route semantic meaning, speak, schedule, mutate memory/doctrine/code, or widen browser/GitHub/external action authority.
- P23 Dreamer-Lite WorldModelRolloutTrace is controller-owned rollout evidence only. It may compile expected-vs-observed hypotheses from P15-P22 traces, proposals, proofs, decisions, contracts, Imaginarium/context, temporal priors, and Hermes donor records; it may not execute actions, schedule, write memory/doctrine/code, use browser/GitHub, route semantic meaning, speak, train a learned world model, activate DreamerV3, or activate neural CfC. Existing `headvoice_dreamer_*` files are older dream/reflection lanes and must not be treated as the P23 owner.
- P24 DreamerV3-Style World Model Candidate is controller-owned dataset/readiness/evaluation evidence only. It may compile versioned state/action/outcome/reward/error tuples and deterministic baseline metrics from P15-P23 evidence; it may not train or activate DreamerV3, activate a learned world model, execute actions, schedule, write memory/doctrine/code, use browser/GitHub, route semantic meaning, speak, or override Main/CTL. If data is insufficient or labels are dirty, record the blocker instead of claiming readiness.
- P24-002 proof hygiene must keep local roadmap/source-catalog claim validation strict. Local project/controller roadmap facts must carry `controller_local_project_truth`; do not silence `claim_source_role_violation`. P24 dataset quality must distinguish context snapshots from trainable transitions so context evidence does not become dirty training data.
- Local project/controller roadmap claims, phase labels, repo-law claims, and implementation-source status must open `source_catalog_surface` as local controller truth. Do not use public web/external-reference evidence to answer ME-ANNA's own roadmap/status unless the operator explicitly asks for external/public verification of that roadmap.
- For P18-002 CLI-backed browser proof on the current installed OpenClaw, use `openclaw --profile fastlane browser --json --browser-profile me-anna <command>` when machine-readable output is needed. Local proof shows `--json` must be placed after `browser` and before the concrete browser command such as `status`; `status --json` fails.
- SearXNG is a search provider, not browser automation and not account mutation. It may close read-only search only when paired with fetched authoritative source receipts; a search results page alone is not external verification.
- For SearXNG specifically, Docker/Podman is not conceptually required if a reachable SearXNG endpoint is provided, but the supported local self-host path on this Windows machine is containerized SearXNG with JSON output enabled. If Docker/Podman/WSL are absent, record that as an environment blocker instead of silently falling back to weak DuckDuckGo verification.
- Before rediscovering SearXNG setup, check `brain/config/me_anna_external_reference_backend.json`, `C:\OpenClaw Brain FastLane\state\searxng\settings.yml`, and the `meanna-searxng` Docker container. The intended local endpoint is `http://127.0.0.1:8888`.
- OpenClaw FastLane gateway/browser/Telegram proof must use the paired FastLane state at `C:\Users\Ceausexu\.openclaw-fastlane`. Do not reintroduce `OPENCLAW_STATE_DIR=C:\OpenClaw Brain FastLane\state` in `C:\OpenClaw Brain FastLane\openclaw.cmd`; that alternate state is unpaired and causes `pairing required`.
- Do not add lexical or prompt-text ownership for semantic meaning.
- Do not let phrases, token tables, or keyword branches decide semantic family, truth owner, proposal carry, consult ownership, or bound surface ownership.
- If a clean implementation would require phrase heuristics for semantic meaning or ownership, stop and report the blocker instead of adding them.
- Exact lexical handling is allowed only for protocol/safety commands, numbered choices, quoted-span binding, and typo normalization.
- Any new phrase or keyword checks that influence semantic ownership are a failure.
- Every implementation report must disclose whether any new lexical checks were added and exactly where.
- For ME-ANNA phase work, maintain a durable problem/fix ledger. When an issue is found, fixed, proven, reopened, or deliberately deferred, update `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md` or its successor with the problem, owning layer/root cause, fix, proof status, and remaining boundary.
- Do not rely on transcript memory alone for previously found failures; ground continuation against the ledger before resuming a phase proof.

## Telegram proof routing law

- Do not rediscover the direct Telegram proof route from scratch each phase. Ground it in this rule and the ledger.
- OpenClaw `--to <direct chat>` collapses direct chats to the main session key; it is not the ME-ANNA Telegram-direct proof route and must not be used to prove `agent:main:telegram:direct:<chat>`.
- The accepted direct CLI-origin Telegram delivery proof shape is:
  - `openclaw --profile fastlane agent --deliver --channel telegram --reply-channel telegram --reply-to 685428367 --session-id <phase-proof-id> --message <prompt> --thinking xhigh --json --timeout <seconds>`
- That route may use OpenClaw session key `agent:main:main`; it is accepted only for transport/delivery proof when the committed ME-ANNA `finalVisibleOutputSourceContract` is returned as `replyOverrideText`, the exact-send clamp is defense-in-depth only, and the `message_sent` receipt is attached back to controller state.
- Direct `openclaw agent --deliver` CLI timeout/session-lock output is not final delivery truth. For P18-002e and later proof work, reconcile against controller-visible turn state and `VisibleTranscriptLedger` first; if a matching Telegram `deliveryMessageId` arrives late, record `delivered_after_cli_timeout` instead of false failure.
- Do not guess one universal reconcile window for all future Telegram proof jobs. Treat agent execution timeout and post-CLI receipt reconciliation as separate clocks; for late receipts, use resume-only reconciliation against controller-visible state rather than resending the prompt.
- For human inbound Telegram proof or controller-first sequential proof suites, use the existing controller/Telegram proof path recorded in the ledger; do not substitute `--to`.
- Native OpenClaw helper calls used inside ME-ANNA surfaces, such as read-only external-reference retrieval, must be tagged/quarantined as helper/tool calls so they cannot create visible ME-ANNA operator turns.

## ExecPlans

When work spans more than one bounded behavior family, more than one canonical owner, or more than one restart/proof loop, create or update an ExecPlan in `PLANS.md` before editing.

Before any new phase implementation, perform a roadmap backtrace from the latest planned dependent phase back to the current phase. Install only the fields, refs, proof hooks, and rollback slots that later phases will need now; do not activate future behavior early.

Before any code implementation, perform a build-path backtrace for the exact behavior family. The ExecPlan or implementation notes must name the producer, canonical carrier, commit/persistence owner, downstream consumer, sanitizer/export path, verifier, final proof surface, downstream learning/evaluation consumers, denied authority, and rollback boundary. If one is absent, patch that layer deliberately or record the blocker before continuing.

## Working style

- Work in the real workspace repo, not outer wrapper repos.
- One bounded behavior family per patch unless the active ExecPlan explicitly says otherwise.
- No broad rewrites.
- No speculative refactors.
- No hidden authority shifts.
- Generalize a proved family fix when the same owner/surface repeats, but do not sprawl into unrelated rewrites.

## Done means

Every implementation report must include:

1. what was actually broken
2. what changed
3. exact files changed
4. what was deliberately not changed
5. tests run
6. exact restart/reload actions
7. live verification results
8. if there are honest remaining boundaries


## Repo discipline

- Do not stage or commit `private-state/full-save/**` or `brain/scratch/**` unless explicitly asked.
- Generated/runtime artifacts are not automatic commit targets.
- If a recurring correction becomes durable repo law, update the nearest `AGENTS.md` so the fix persists.
