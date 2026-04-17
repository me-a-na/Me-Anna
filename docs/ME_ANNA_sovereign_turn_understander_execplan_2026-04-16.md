# ExecPlan - Sovereign Turn Understander (Revised)
Date: 2026-04-16
Status: Finalized after second critique pass

## Goal

Replace the current federated semantic intake on operator-visible turns with one controller-owned TurnUnderstandingContract path that can graduate from shadow to authoritative ownership without day-1 hard failure.

## Design authority

This plan is justified by:
- current controller law
- current repo owner surfaces
- current ME-ANNA failure families

Outside references may support implementation choices, but they do not carry the design.

## Boundaries

Do:
- add one top-level structured judge
- add one deterministic context pack builder
- add one deterministic reducer and validator
- let both the draft and the reducer/validator request targeted evidence
- use assistantAnswerFrames[] as the canonical recent-answer-frame input
- split frame binding into origin scope and frame kind
- make exact frame and item obedience first-class in answerSeed too
- derive packet from the contract in authoritative mode
- explicitly demote legacy competing owners to derived or evidence-only roles
- add rollout controls: shadow, authoritative, later optional fail_closed
- use the repo-native hidden judge transport:
  - primary: local SDK Chat Completions via the backvoice lane
  - fallback: local `openclaw agent` CLI via the backvoice profile

Do not:
- rewrite transport or gateway beyond the hidden-judge transport swap
- redesign public CLI or API
- widen authority
- build a broad omnigraph
- move truth ownership out of CTL
- add a late redo-all-semantics mega-judge
- invent a second answer-frame system

Transport note:
- the active implementation transport is not direct OpenAI `/v1/responses`
- it is a repo-native local chat-compat path that keeps OAuth inside the running OpenClaw / ME-ANNA lanes

## Rollout controls

### Global runtime mode
- shadow
- authoritative
- fail_closed (later only)

### Family allowlist
Use an allowlist for authoritative mode.
Recommended order:
1. self-purpose and self-identity
2. reply-choice and answer-frame follow-ups
3. proposal continuation and proposal boundary drilldown
4. self-update follow-ups
5. doctrine / directive / runtime-policy / memory writes
6. history recall

This is a recommended rollout order, not a schema requirement.

## Patch order

### Phase 0 - Encoding and naming normalization
Do first:
- save all new markdown and schema artifacts as UTF-8
- normalize punctuation to plain ASCII where possible
- use assistantAnswerFrames[] as the existing canonical surface name
- remove any wording that implies a second answer-frame system

Acceptance:
- files load cleanly as UTF-8
- no mojibake characters in the revised docs
- no duplicate answer-frame naming in the plan or spec

### Phase 1 - New internal contract surfaces
Add:
- TurnUnderstandingContextPack
- TurnUnderstandingDraft
- TurnUnderstandingContract
- TurnUnderstandingRolloutMeta
- turnUnderstandingEvidenceBundleSummary
- turnUnderstandingContractHash

Acceptance:
- py_compile clean
- contract selftests compile and pass
- there is exactly one semantic contract shape
- no existing turn path behavior changes yet

### Phase 2 - Context pack builder
Implement:
- build_turn_understanding_context_pack(...)

Must include:
- raw and normalized prompt
- bounded recent turns
- assistantAnswerFrames[] from the existing controller-owned surface
- deterministic frame annotations that preserve origin scope and frame kind without inventing a second frame system
- doctrine, mission, authority, and self-fact blocks
- active self workspace summary
- active referent and topic anchor summaries
- mainVisibleHandoff summary
- current proposal, frontier, boundary, and consult summaries
- cheap deterministic pre-signals only as hints

Acceptance:
- selftest proves the pack stays bounded
- no giant debug or runtime dump enters the pack
- doctrine, mission, and self-fact blocks are always present
- assistantAnswerFrames[] is the only recent-answer-frame source

### Phase 3 - Structured judge
Add:
- codex_turn_understanding_contract_judge.py
- strict structured output schema based on TurnUnderstandingContract draft shape

Rules:
- one whole-turn understanding pass first
- no blanket helper fanout before the first draft
- must emit:
  - domain
  - family
  - acts
  - broad scope
  - chosenFrameId
  - chosenFrameOriginScope
  - chosenFrameKind
  - chosenItemOrdinal
  - chosenReferent
  - self / mission / doctrine binding
  - consult plan
  - writer intents
  - answer seed
  - evidence requests

Acceptance:
- focused selftests:
  - self identity
  - self purpose
  - numbered follow-up
  - bullet follow-up
  - proposal continuation
  - doctrine write
  - directive write
  - runtime policy write
  - memory write
  - history recall

### Phase 4 - Reducer, validator, and evidence orchestrator
Implement:
- reduce_turn_understanding_contract(...)
- validate_turn_understanding_contract(...)
- collect_turn_understanding_evidence(...)

Enforce:
- no authority widening
- mission and purpose binding beat generic fallback
- explicit direct target beats stale carry
- chosen frame origin scope, frame kind, frame id, and item binding beat loose phrase echoes
- quote and hypothetical text do not become doctrine
- packet-wins eligibility is set when controller truth already suffices
- reducer and validator may request evidence when the draft is underdetermined

Required evidence rule:
- union draft-requested and reducer-requested evidence
- collect only targeted evidence
- allow at most one bounded second judge pass after evidence if the family, frame, or referent materially changes

Acceptance:
- precedence selftests:
  - point 3 / third point follow-up uses chosenFrameOriginScope, chosenFrameKind, chosenFrameId, and chosenItemOrdinal, not generic scope only
  - proposal beats stale self-update phrase
  - explicit 11D shift clears proposal carry
  - consult unavailable + current fact -> answer_from_controller_truth
  - reducer-requested reply-choice evidence resolves an underdetermined draft
  - reducer-requested proposal evidence resolves an underdetermined draft

### Phase 5 - Shadow rollout
Implement:
- shadow-mode persistence under shadow and audit
- rollout metadata persistence
- legacy comparison audit

Rules:
- build and validate the same schema-valid TurnUnderstandingContract shape
- persist one canonical contract object plus rollout metadata with rolloutMode = shadow
- do not let it drive packet, seal, or visible answer yet
- missing contract is audit-only in shadow mode

Acceptance:
- operator-visible turns persist one canonical contract plus rollout meta
- legacy path still owns semantics
- missing contract does not fail the turn
- audits compare:
  - contract(mode=shadow) vs legacy family owner
  - contract(mode=shadow) frame binding vs legacy reply-choice/bound-term behavior
  - contract(mode=shadow) answer seed vs visible answer

### Phase 6 - Derive packet from contract
In authoritative mode only, rewire packet compilation so these fields derive from the committed contract:
- route family
- consult class and target
- chosen frame and item binding
- chosen referent
- authority profile slice
- selected self facts
- selected proposal frontier slice
- selected implementation truths
- selected boundaries and commitments
- mission and purpose slice

Acceptance:
- packet hash changes when the contract changes
- packet fields are no longer recomputed from raw prompt downstream
- packet remains unchanged in shadow mode

### Phase 7 - Make competing carriers derived or evidence-only
The following surfaces must stop owning semantics on operator-visible turns:
- frontDoorRoutingDecision
- directTurnInterpretation
- replyChoiceSelection
- proposalContinuationResolution
- boundTermDrilldownMatch

Rules:
- each becomes one of:
  - evidence provider
  - derived summary from the committed contract
  - narrowing helper within an already chosen owner
  - audit surface
- none may relabel the turn after contract commit
- keep deterministic reducers, writer selection, writer commit, runtime-policy merge, due-task routing, packet compile, seal commit, namespace split, and handoff persistence

Acceptance:
- contract drives downstream owner decisions in authoritative mode
- helper outputs cannot relabel the turn after commit
- turn-state/debug makes it obvious which surfaces are authoritative, derived, shadow, or audit

### Phase 8 - Authoritative rollout
Implement:
- authoritative mode for allowlisted families
- authoritative fallback audit for missing or invalid contract
- optional family allowlist controls

Rules:
- on allowlisted families, contract drives packet and answer shaping
- missing or invalid contract does not hard fail on day 1
- instead:
  - record authoritative fallback audit
  - record fallback reason
  - run legacy path for that turn
  - keep risky write paths behind existing safety gates

Acceptance:
- allowlisted families answer from contract-owned surfaces
- missing contract emits fallback audit, not a hard crash
- shadow-only families keep legacy semantics
- write-owning families stay shadow until family proof is green

### Phase 9 - Answer seed to final answer obedience
Derive:
- TurnAnswerObedienceContract from the committed understanding plus final bound surface

Must include:
- required subject
- required surface
- required scope
- requiredFrameId
- requiredFrameOriginScope
- requiredFrameKind
- requiredItemOrdinal
- mustPreserveFrameBinding
- forbidden drift classes
- explicit shift rule
- required sections
- fail-closed notice

Rule:
- answerSeed frame obedience must either mirror the committed chosen-frame fields or carry a validator-approved explicitShiftRule

Acceptance:
- self-purpose no longer degrades to generic assistant boilerplate
- point 3 / third point stays on the chosen item
- proposal-owned turn forbids generic blocker or planning drift
- self-update-owned turn forbids proposal or planning leak
- history-owned turn forbids world-runtime leakage

### Phase 10 - Audit verifier
Add bounded verifier:
- compare visible answer against the answer-obedience contract
- audit-only first

Persist:
- finalAnswerObedienceAudit
- rollout meta
- turn-state and debug summary
- optional 11D opportunity signal

Acceptance:
- pass/fail cases for:
  - proposal obedience
  - self-update obedience
  - self-runtime obedience
  - self-purpose obedience
  - history obedience
  - ambiguity fail-closed obedience

### Phase 11 - Optional fail_closed
Only after stable proof in shadow and authoritative modes.

Rules:
- enable only for allowlisted families that have passed live proof
- missing or invalid contract becomes honest fail-closed response or blocked write
- never enable globally as the first landing mode

Acceptance:
- fail_closed is explicit, family-scoped, and reversible
- no accidental global hard gate

## Live proof order

1. what is your purpose?
2. numbered follow-up (2 and 3 please or point 3)
3. proposal boundary drilldown
4. proposal mixed re-entry
5. explicit shift to 11D
6. self-update chain
7. doctrine write + restart
8. runtime policy write + restart
9. memory write + readback
10. history recall

Inspect after each turn:
- TurnUnderstandingContract
- rollout meta
- chosenFrameOriginScope / chosenFrameKind / chosenFrameId / chosenItemOrdinal when relevant
- chosenReferent
- turnSelfPacket
- authoritySeal
- selfAnswerSurfaceClass
- mainVisibleHandoff
- visible reply

## Honest done definition

This tranche is done only when:

- shadow mode produces stable schema-valid TurnUnderstandingContract objects on operator-visible turns
- reducer-requested evidence works and is proven
- assistantAnswerFrames[] is the canonical recent-answer-frame input
- frame origin scope, frame kind, and item binding are first-class and survive to visible answer
- answerSeed preserves exact frame/item obedience when required
- there is exactly one semantic contract shape plus rollout metadata
- packet derives from the contract in authoritative mode
- frontDoorRoutingDecision, directTurnInterpretation, replyChoiceSelection, proposalContinuationResolution, and boundTermDrilldownMatch are no longer competing semantic owners
- degraded fallback uses controller truth on the committed surface, not generic priors
- visible answer obedience is at least audit-proven on the live path
- fail_closed remains off unless explicitly earned later
