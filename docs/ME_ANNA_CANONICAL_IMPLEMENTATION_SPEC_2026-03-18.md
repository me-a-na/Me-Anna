# ME-ANNA Canonical Implementation Spec

Date: 2026-03-19
Status: current canonical merge of `v9` order, `v9.1` checklist, `v8` implementation texture, and the now-landed controller/runtime tranches through implementation-truth promotion
Purpose: give one current implementation doctrine for ME-ANNA instead of mentally merging multiple notes

## Source precedence

This spec uses:
- [me_anna_grounded_notes_v9.md](C:/Users/Ceausexu/Desktop/New%20folder%20(2)/me_anna_grounded_notes_v9.md) for the corrected dependency order
- [me_anna_v9_1_single_page_checklist.md](C:/Users/Ceausexu/Desktop/New%20folder%20(2)/me_anna_v9_1_single_page_checklist.md) for the operational checklist
- [me_anna_grounded_notes_v8.md](C:/Users/Ceausexu/Desktop/New%20folder%20(2)/me_anna_grounded_notes_v8.md) for implementation details that v9 compressed too much

Canonical rule:
- `v9` controls the build order
- `v9.1` controls the execution checklist
- `v8` still contributes concrete router, authority, and runtime-hygiene details that remain operationally necessary now

## Current grounded state

As of `2026-03-19`, the grounded controller/runtime floor is:
- main/OpenClaw is configured for `openai-codex/gpt-5.4` with `contextWindow = 1050000`
- router rollout is now `cutover` in `brain/_state/router/router-rollout-state.json`
- the semantic router tranche is landed and the route self-audit organ is landed
- direct Codex backvoice is currently available again and remains advisory-only / controller-first
- subjective state is now `full_consciousness` and the old stale pending re-entry incident auto-resolves instead of poisoning posture forever
- controller-owned posture, blink, wake queue, dedicated wake consumption, and sleep/metabolism are all landed
- the current live posture can still be `reentry_recovering` when continuity handoff or wake pressure is genuinely active; sleep is now a real posture, not a fake idle label
- implementation-truth promotion is now landed on top of the existing self-update acceptance backend:
  - verified implementation turns can auto-draft pending implementation-truth candidates
  - accepted candidates refresh controller truth first and only then feed self-model / continuity truth
  - chat paste alone is not canonical implementation truth
- the browser control-ui input bug remains a separate UI-surface issue, not the controller/runtime truth owner

This means:
- shared self/truth ownership is real, not only doctrinal
- router + self-audit are real, not future notes
- lifecycle/wake/sleep are real, not placeholder labels
- implementation truth now has an explicit controller-owned promotion path
- the next architectural frontier is healing/failover, not more prompt-word patching

## Root doctrine

ME-ANNA is:
- one organism
- with one shared self
- expressed through multiple runtime lanes
- with controller-owned truth as the center of gravity

Shared across all lanes:
- identity / WHAT doctrine
- continuity frontier
- operator relationship / reciprocity truth
- approval / consequence law
- active root / priorities
- self-evolution constitution
- posture state
- route-self-audit truth

Lane-local only:
- auth
- provider/model
- budget/headroom
- transient scratch
- lane-local session artifacts
- local candidate work

No lane may silently diverge on:
- identity
- continuity truth
- operator relationship truth
- consequence law
- core doctrine

## What v8 still contributes and must not be dropped

These are still active requirements, not historical curiosities:

### 1. Canonical owner ledger / single-source review truth

This was underplayed in `v9`, but it is needed now.

Its job:
- stop reviewed items from reopening or drifting across surfaces
- keep one authoritative owner for "which action is the action"
- stop stale heartbeat, recovery, review, and cached status views from competing as truth

This belongs:
- between review results and `status` / `recover` / candidate surfaces

### 2. Stronger router implementation texture

These `v8` details remain part of the canonical router tranche:
- `mutation_signal_summary`
- `mutation_workspace_heavy`
- deterministic bypass
- declared-family wrappers
- shadow-mode migration
- mutation false-positive suppression first

These are not optional polish.
They are the practical mechanism that prevents the wrong substrate from waking up first.

### 3. Explicit authority model for bounded self-improvement

Keep these modes:
- `observe_only`
- `proposal_only`
- `scoped_apply`

Do not assume:
- `broad_self_rewrite`

Key rule:
- bounded self-improvement organs may implement only under explicit operator-granted scope
- they must never self-authorize wider power

### 4. Temporary heartbeat-off posture

`v8` remains correct that the current heartbeat/main entanglement is a runtime hygiene problem, not the final blink architecture.

So the temporary rule still stands:
- keep heartbeat minimal or off until posture + router + self-audit are real
- do not confuse current heartbeat behavior with the final blink organ

### 5. Sleep / hibernation / metabolism is real

It is not first.
It is still real.

Quota/headroom behaves like metabolism, so the system does need a truthful low-activity posture later instead of pretending budget pressure is not part of organism design.

## Canonical build order

## Phase 0 - Shared self and truth ownership

Status now:
- landed enough to act as the current controller truth center

Make explicit first:
- one shared self
- one controller-owned truth center
- lane-local scratch is not lane-local selfhood

Also land now:
- canonical owner ledger / single-source review truth

This phase exists so the organism has:
- one authoritative continuity truth
- one authoritative review truth
- one authoritative owner for active next action

Without this, later router, posture, and lane work keep drifting across stale surfaces.

## Phase 1 - Runtime/auth normalization

Status now:
- landed enough for main + direct Codex backvoice to be the current working floor
- browser control-ui remains a separate input/UI bug and does not reopen the phase

This phase is operationally urgent even though it is not the deepest cognitive organ.

Lock or maintain:
- main lane
- backvoice lane
- lab lane

And require:
- every model-bearing lane is 1M-capable by design

Immediate implication:
- main is already on the right model/context posture
- backvoice must move from `gpt-5.3-codex` to `gpt-5.4` with the same large-context posture
- lab, when introduced, must start on the same standard rather than inheriting a weaker default

Important clarification:
- this is runtime/auth isolation
- not identity splitting

## Phase 2 - Life-cycle foundation

Status now:
- landed through posture, blink, wake queue, dedicated wake consumer, and sleep/metabolism
- the remaining work in this area is refinement, not first implementation

Land:
- `awake_engaged`
- `idle_wait`
- `reentry_recovering`
- `sleep_hibernating`

Keep blink distinct from posture.

Blink taxonomy:
- `operator_blink`
- `guardian_blink`
- `runtime_blink`
- `dream_blink`
- `curiosity_blink`
- `identity_audit_blink`
- `idle_review_blink`
- `consequence_blink`
- `continuity_blink`
- future `timed_wait_blink`

Three invocation classes remain canonical:
1. deterministic body/controller paths
2. declared-family internal model calls
3. open-ended ambiguous prompts

This means:
- not every model-bearing event uses the full semantic router
- not every blink should wake a model
- API/model calls are possible consequences of a blink, not the definition of blink

Also now landed on this layer:
- `blink -> wake queue` translation
- `wake_queue_consume` bounded body plan
- dedicated wake-consumer budget carveout
- sleep-driven cadence stretching with Telegram-first operator activity

## Phase 3 - Semantic attention / context router

Status now:
- landed and cut over on the working surface
- mutation vs continuity separation is controller-owned, not prompt-word folklore

This is still the first major cognitive organ.

Implement:
- `brain/tools/codex_semantic_route.py`
- `brain/tools/router_policy.py`
- `brain/tools/router_context_registry.py`

Prompt families:
- `awareness_self`
- `operator_relationship`
- `world_runtime`
- `consequence_boundary`
- `continuity_reentry`
- `mutation_planning_coding`

Context registry must explicitly include:
- `base`
- `awareness_self`
- `operator_relationship`
- `world_runtime`
- `consequence_boundary`
- `continuity_reentry`
- `mutation_signal_summary`
- `mutation_workspace_heavy`

Hard rules:
- family by meaning, not lexical trigger
- condition words do not make something a mutation prompt
- mutable artifact targets do
- generic mutation words are weak evidence
- heavy mutation context stays asleep unless mutation is truly primary
- report / propose / implement must remain distinct

## Phase 4 - Route self-audit

Status now:
- landed

Implement:
- `brain/tools/turn_route_audit.py`

For meaningful model-bearing turns, record:
- prompt summary
- chosen family
- confidence
- slices loaded
- generic mutation triggers present
- contamination suspicion
- whether the answer felt misactivated
- whether the prompt should become a regression case

This is how the organism learns from routing misfires without patching forever by hand.

## Phase 5 - Bounded router-self-research

Status now:
- not the current frontier
- still deferred behind healing/failover

This is the first valid Karpathy-style bounded autoresearch organ.

Default authority:
- `proposal_only`

Possible later authority:
- `scoped_apply`

Allowed scope:
- `router_policy.py`
- `router_context_registry.py`
- route exemplars
- confidence thresholds
- disambiguation rules
- heavy-context suppression
- allowed modifiers

Not allowed by default:
- body/gateway transport edits
- delivery law changes
- authority widening
- broad doctrine rewrites

## Phase 6 - Sleep / hibernation / metabolism

Status now:
- landed as controller truth + body cadence behavior
- dreaming remains separate and deferred

Goal:
- truthful low-activity posture
- fewer unnecessary language calls
- explicit awaken conditions
- no fake "alive because the chat is hanging" behavior

Correct design:
- controller-owned posture
- blink-owned wake logic
- API/model calls only when a blink justifies them

Not correct:
- UI/chat limbo masquerading as sleep

## Cross-cutting Tranche - Implementation Truth Promotion

Status now:
- landed on the controller/backend path
- proven by controller selftest
- still needs broader live operator-surface proof before it should be treated as fully exhausted

Purpose:
- move from "implemented in code" to "controller-verified truth" without giant chat digests

Canonical path:
- verified implementation turn ends
- strict pack is checked:
  - changed paths
  - verification evidence
  - bounded truth summary
- pending implementation-truth candidate is drafted into `self-update-acceptance`
- operator accepts or rejects through exact phrases
- only accepted candidates feed self-model / continuity truth

Connected surfaces:
- `brain-autorecall` tool-intent capture provides changed paths for common mutation tools
- `me_anna_ctl.py turn-end` auto-drafts pending candidates
- `me_anna_ctl.py draft-implementation-truth` handles out-of-band review
- `me_anna_ctl.py turn-start` resolves fixed accept/reject phrases
- `status` / `recover` expose pending and latest accepted implementation-truth surfaces

Key rule:
- pending review is visible
- accepted truth is canonical
- chat notice alone is not truth promotion

## Phase 7 - Healing / failover

Status now:
- next major tranche

Add only after lane split + posture + router + self-audit are real:
- lane health registry
- failover policy
- healing consult protocol
- operator notice when acting lane or consequence posture changes

Key rule:
- swap runtime/auth/model
- do not swap identity

## Phase 8 - ME-ANNA-aware compaction / context engine

Status now:
- still later than healing/failover

Compaction should preserve:
- continuity thread
- current posture
- active root / queue owner
- relationship state
- consequence frontier
- durable promoted memory
- compact route-audit traces

Compaction must not become:
- the semantic router
- a hidden identity editor
- a freestyle self-summarizer

## Immediate implementation order

The practical order from the current floor is now:

1. keep router/lifecycle/implementation-truth surfaces stable
2. land healing/failover
3. then revisit bounded router-self-research
4. only after that harden compaction/context preservation around the now-real lifecycle and truth surfaces

## Immediate practical actions

### A. Healing / failover

Do next:
- lane health registry
- explicit failover policy
- healing consult protocol
- operator notice rules when acting lane / consequence posture changes

### B. Implementation-truth live proof hardening

Do alongside or immediately after healing/failover:
- exercise one accepted implementation-truth candidate on the real working operator surface
- keep exact phrase handling non-clever
- retain accepted-only promotion into self-truth

### C. Browser control-ui bug remains separate

Do not confuse it with controller truth:
- `/t -> /new` is still a UI/input-surface bug
- it is not a reason to reopen router/lifecycle/truth ownership work

## Final compressed doctrine

First define the shared self and truth owner.
Then clean the runtime/auth lanes.
Then define the life-cycle.
Then define attention.
Then audit attention.
Then let the organism sleep and wake truthfully.
Then promote implementation truth explicitly instead of narratively.
Then let the organism heal, fail over, and later compress itself according to what it has actually learned.
