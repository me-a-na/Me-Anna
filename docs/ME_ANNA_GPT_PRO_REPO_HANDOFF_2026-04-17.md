# ME-ANNA GPT Pro Repo Handoff

Date: 2026-04-17
Branch: `codex/me-anna-clean`

## Summary

This branch contains the current sovereign turn-understander migration, including the precontract-first tranche and the follow-up closure work around proposal continuation and doctrine-writer precedence.

The important architectural shift already landed is:

- model-backed `TurnUnderstandingPrecontract` as the semantic observation layer
- controller-owned reduction into one canonical `TurnUnderstandingContract`
- committed-contract hot-path reads instead of broad lexical ownership
- evidence-only stamping for legacy semantic sidecars after contract commit

## What Landed

### Sovereign turn-understander

- hidden judge moved off direct Responses API into the local SDK chat-completions / backvoice fallback path
- fail-closed contract ownership remains controller-owned
- top-level family coverage is substantially wider than before
- current rollout remains intentionally narrowed while proof continues

### Precontract-first semantics

- `TurnUnderstandingPrecontract` exists and is persisted in runtime and turn state
- native judge output now targets precontract directly
- controller reduction now carries:
  - `secondarySemanticTags`
  - `bindingAxes`
  - `reductionReason`
  - `precontractRef`

### Contract-first hot-path consumption

- prompt/handoff/obedience surfaces now prefer committed contract truth
- old semantic carriers are marked `evidence_only` instead of owning the turn
- session contamination around recent answer frames was reduced materially

### Family closure already proved

- `self_purpose`
- `reply_choice_followup` with retained `same_self_followup`
- quoted older-answer explicit rebind
- `proposal_continuation` on controller-owned proposal frontier context
- `operator_doctrine_write` with real writer bridge execution

## Current Proof Status

### Implemented

- native precontract transport/judge flow
- committed-contract hot-path reads
- proposal continuation lift from proposal frontier context
- doctrine writer precedence over implementation-truth phrasing

### Selftested

- precontract transport parsing
- precontract judge wrapper
- precontract reduction precedence
- contract runtime bindings
- writer-intent bridge
- final answer obedience
- front-door orchestration regression band

### Runtime-ready

- controller daemon restarted under WinSW after the current tranche
- current branch is live enough for targeted turn-start proof

### Live-turn proven

- `what is your purpose?`
- numbered/bulleted reply-choice followup via persisted frame
- quoted explicit rebind
- doctrine write on the real controller path

## Remaining Failures

These are the main open issues still visible on the current branch:

1. `operator_directive_write` vs `runtime_policy_write`
- standing style/behavior instructions are still not always reducing to the correct narrow write family

2. Missing `memory_readback` family
- the current schema has `memory_write` and `history_recall`, but no real `memory_readback`
- stored-fact readback is therefore still forced into broader families

3. History recall still collapses too broadly
- some recall questions still reduce to `same_self_followup` instead of a narrower retrieval family

4. 11D route-overlay candidates are surfacing visibly
- internal repair candidates like `route_misclassification on reply_surface` are visible to the operator
- these are candidate/canary notices, not canonical truth

## Current Branch Assumptions

- precontract-first semantics remain the intended direction
- deterministic reduction, not lexical phrase tables, should choose narrow winners
- committed-contract hot-path reads should continue replacing authoritative-only reads where semantically necessary
- rollout stays narrowed until remaining live proof closes
- Hermes donor work is sequenced later; current frontier remains sovereign understanding / controller truth closure

## Recommended Next Tranche

1. add a real `memory_readback` family and bind it to committed memory state
2. close directive-vs-runtime-policy family selection from structured writer target/domain
3. close `history_recall` promotion from actual recall evidence before `same_self_followup` can win
4. keep 11D candidate surfacing visible if desired, but treat it explicitly as candidate/canary state, not completed repair truth
