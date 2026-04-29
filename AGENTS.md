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
- Keep truth, permission, temporal legality, sent/failed/expired state, provenance, and approval law outside SDK/gateway/model/Temporal ownership.
- Prefer one canonical owner per semantic field. Do not introduce competing writers for the same turn-truth surface.
- Keep hot paths thin. Heavy debug truth belongs in status/recover/debug/query surfaces, not ordinary turn flow.
- Synthetic/test/probe traffic must be tagged and quarantined so it cannot pollute visible turn truth.
- When sources conflict, prefer current controller/runtime truth over stale summaries and residue.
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
- Do not add lexical or prompt-text ownership for semantic meaning.
- Do not let phrases, token tables, or keyword branches decide semantic family, truth owner, proposal carry, consult ownership, or bound surface ownership.
- If a clean implementation would require phrase heuristics for semantic meaning or ownership, stop and report the blocker instead of adding them.
- Exact lexical handling is allowed only for protocol/safety commands, numbered choices, quoted-span binding, and typo normalization.
- Any new phrase or keyword checks that influence semantic ownership are a failure.
- Every implementation report must disclose whether any new lexical checks were added and exactly where.
- For ME-ANNA phase work, maintain a durable problem/fix ledger. When an issue is found, fixed, proven, reopened, or deliberately deferred, update `docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md` or its successor with the problem, owning layer/root cause, fix, proof status, and remaining boundary.
- Do not rely on transcript memory alone for previously found failures; ground continuation against the ledger before resuming a phase proof.

## ExecPlans

When work spans more than one bounded behavior family, more than one canonical owner, or more than one restart/proof loop, create or update an ExecPlan in `PLANS.md` before editing.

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
8. one honest remaining boundary

## Repo discipline

- Do not stage or commit `private-state/full-save/**` or `brain/scratch/**` unless explicitly asked.
- Generated/runtime artifacts are not automatic commit targets.
- If a recurring correction becomes durable repo law, update the nearest `AGENTS.md` so the fix persists.
