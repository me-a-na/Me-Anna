# Hermes Prototype Shortlist - 2026-04-18

## Purpose

Turn the exhaustive Hermes shipped-surface matrix into a concrete ME-ANNA prototype queue:

- prototype now
- prototype later
- never import as owner

This is a **freestyle prototype shortlist**, not a claim that all of this should land in production right now.

## Inputs

Derived from:

- [HERMES_EXHAUSTIVE_SURFACE_MATRIX_2026-04-18.md](C:/OpenClaw%20Brain%20FastLane/workspace/docs/HERMES_EXHAUSTIVE_SURFACE_MATRIX_2026-04-18.md)
- [ME_ANNA_full_implementation_plan_final_v4_1_expanded_2026-04-18.md](C:/Users/Ceausexu/Downloads/ME_ANNA_full_implementation_plan_final_v4_1_expanded_2026-04-18.md)

Important v4 constraints retained:

- Hermes is donor-only, not ME-ANNA's self
- Track A remains the current production frontier
- any Hermes-style prototype must stay controller-owned
- no donor surface may become semantic truth owner by itself

## Selection rule

Something is `prototype now` if all of these are true:

- it directly helps current semantic / memory / organism-boundary failures
- it can run in bounded dry-run or evidence mode
- it does not require making Hermes an authority owner
- it can be added without broadening production policy first

Something is `prototype later` if it is valuable, but should wait until:

- Track A proof is green
- or packet/seal/referent/minimal graph work is further along

Something is `never import as owner` if it would split ME-ANNA's organism or truth ownership.

## Prototype now

### 1. Dry-run semantic conflict adjudicator

Goal:

- replace patch-forever prompt helpers with one bounded conflict resolver for cases like:
  - `self_purpose` vs `same_self_followup`
  - `self_identity` vs stale frame carry
  - `history_recall` vs reply-choice carry

Hermes donor surfaces:

- `tools/delegate_tool.py`
- delegation docs/patterns
- separate-model delegation config
- restricted child toolsets

ME-ANNA prototype shape:

- CTL detects genuine semantic conflict
- packages compact evidence
- runs one isolated adjudicator worker in dry-run mode
- worker returns strict JSON only:
  - `primaryFamily`
  - `secondaryTags`
  - `requiredSurfaceClass`
  - `requiredScopeClass`
  - `mustPreserveFrameBinding`
  - `reason`
- CTL logs the disagreement
- CTL does **not** yet let the worker commit truth automatically

Why now:

- this is the closest Hermes donor to the current reducer mess
- it gives a real alternative to proliferating prompt-local helpers

Tag:

- `prototype now`

### 2. Evidence packer / hidden intermediate processor

Goal:

- stop flooding semantic resolution with raw runtime state
- create a compact adjudication/evidence pack from current turn state

Hermes donor surfaces:

- `tools/code_execution_tool.py`
- hidden intermediate results via RPC

ME-ANNA prototype shape:

- a small controller-owned packer gathers:
  - prompt
  - precontract observations
  - candidate frame bindings
  - active self surface
  - recent answer frames
  - current packet/seal snapshot
- returns a compact structured payload for adjudication/replay/audit

Why now:

- useful whether or not the adjudicator is enabled
- also helps proof/replay

Tag:

- `prototype now`

### 3. Semantic trace hooks

Goal:

- make semantic escalation and decision drift inspectable

Hermes donor surfaces:

- gateway hooks
- plugin hooks
- `pre_llm_call`
- `post_llm_call`
- `pre_tool_call`
- `post_tool_call`

ME-ANNA prototype shape:

- log when semantic conflict escalation happens
- log what candidates were in conflict
- log adjudicator input summary
- log adjudicator output
- log CTL accept/reject reason

Why now:

- low-risk
- high debugging value
- reduces future "what actually happened?" ambiguity

Tag:

- `prototype now`

### 4. Session-search and transcript replay harness

Goal:

- replay failure families from real history instead of arguing from isolated anecdotes

Hermes donor surfaces:

- `tools/session_search_tool.py`
- session DB + JSONL transcript model

ME-ANNA prototype shape:

- searchable failure-family replay index
- retrieve past turns by:
  - family
  - prompt motif
  - misroute class
- feed those into proof/adjudication comparison

Why now:

- directly supports current proof closure
- directly supports future adjudicator evaluation

Tag:

- `prototype now`

### 5. Procedural-memory proposal lane for semantic fixes

Goal:

- turn repeated semantic fix patterns into reusable controller-owned repair procedures

Hermes donor surfaces:

- `tools/skills_tool.py`
- `tools/skill_manager_tool.py`
- skills hub/sync/guard

ME-ANNA prototype shape:

- do **not** make skills truth owners
- do use skills / procedural memory as:
  - repair recipes
  - proof recipes
  - conflict triage recipes

Why now:

- useful for controller-side debugging workflows
- lower risk than memory/provider import

Tag:

- `prototype now`

## Prototype later

### 1. Auxiliary memory provider adapter

Donor surfaces:

- memory provider plugins
- memory manager/provider abstraction

Why later:

- valuable for deep recall evidence
- too risky before current front-door and answer ownership are stable

Tag:

- `prototype later`

### 2. Skills as broader procedural-memory substrate

Donor surfaces:

- full Hermes skills ecosystem
- skill creation / improvement loop

Why later:

- useful after current semantic routing stops thrashing

Tag:

- `prototype later`

### 3. Cron adaptation

Donor surfaces:

- cron scheduler
- delivery wrappers

Why later:

- useful for scheduled self-work
- dangerous if imported before semantic/organism boundary is green

Tag:

- `prototype later`

### 4. Delegation adaptation beyond adjudication

Donor surfaces:

- isolated subagents
- separate-model delegation

Why later:

- useful for research, review, bounded worker tasks
- should follow proof that CTL-owned truth remains singular

Tag:

- `prototype later`

### 5. Context compression / prompt caching

Donor surfaces:

- context compression
- prompt caching
- lineage after compression

Why later:

- important for scale
- not the current root cause

Tag:

- `prototype later`

### 6. Benchmarks / batch / trajectory tooling

Donor surfaces:

- batch runner
- trajectory format
- environment / benchmark framework

Why later:

- useful after current behavior families are stable enough to benchmark

Tag:

- `prototype later`

## Never import as owner

### 1. SOUL / Hermes-native personality as doctrine owner

Reason:

- violates ME-ANNA controller-owned organism law

Tag:

- `never import as owner`

### 2. Fresh-session cron as cognition

Reason:

- breaks continuity and packet truth

Tag:

- `never import as owner`

### 3. Isolated child agents as inner selves

Reason:

- creates pseudo-persons inside the organism

Tag:

- `never import as owner`

### 4. External memory providers as truth owners

Reason:

- evidence source only, never final semantic owner

Tag:

- `never import as owner`

### 5. Plugin/hook/provider output directly committing visible answer truth

Reason:

- breaks singular CTL-owned commit law

Tag:

- `never import as owner`

## Exact first prototype candidate

If only one Hermes-style prototype should start first, it should be:

### `semantic_conflict_adjudicate` dry-run worker

Why this first:

- it attacks the current pain directly
- it is the cleanest alternative to endless prompt-local reducer hacks
- it can be run in dry-run mode without changing production truth ownership

Minimum prototype contract:

- input:
  - prompt
  - current precontract observations
  - frame candidates
  - active self surface
  - current packet/seal summary
  - recent answer frames
- output:
  - `primaryFamily`
  - `secondaryTags`
  - `requiredSurfaceClass`
  - `requiredScopeClass`
  - `mustPreserveFrameBinding`
  - `reason`
  - `confidence`
- execution law:
  - isolated worker
  - no memory writes
  - no outbound messaging
  - no nested delegation
  - no direct commit rights
- commit law:
  - CTL may compare its own reduction against the adjudicator
  - CTL remains sole committer

Success criterion:

- reduce need for helper patches like `prompt_is_plain_self_purpose_turn(...)`
- produce better conflict explanations than current ad hoc overrides
- never become a second truth owner

## Honest boundary

This shortlist is concrete and actionable, but it is still a design/prototyping queue, not an implementation proof. The current production frontier remains Track A proof closure, and any Hermes-style prototype should stay bounded, dry-run, and controller-owned until the live front-door path is actually green.
