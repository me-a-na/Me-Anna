# ME-ANNA Sovereign Turn Understander Specification (Revised)
Date: 2026-04-16
Status: Finalized after second critique pass

## 1. What this is

This is the corrected specification for the controller-owned top-level turn understander.

It is not:
- another federated front door that still lets downstream families rebuild meaning later
- a late mega-judge that redoes semantics after packet/seal already drifted
- a provider-owned prompt trick
- a gateway-owned semantic layer
- a backvoice truth gate

It is:
- one controller-owned whole-turn semantic intake contract for operator-visible turns
- emitted before route, consult, packet, and answer shaping are allowed to fragment meaning
- reduced and validated by controller law
- used to derive packet, seal, typed referent refresh, minimal graph reads/writes, proposal continuation, and visible-answer obedience

Constitutional split:
- the judge is the semantic intake owner
- CTL remains the final sovereign merge, validation, and commit owner
- deterministic reducers, validators, writers, and committers remain controller code
- helper judges may supply evidence, but they do not become primary semantic owners after contract commit

## 2. Why this tranche exists

The justification for this design is not outside literature. The justification is current ME-ANNA failure families, current repo owner surfaces, and current controller law.

### 2.1 Current failure families this tranche is meant to kill

1. Self-purpose / mission turns can still degrade to generic assistant fallback instead of binding to controller mission and purpose truth.
2. Numbered and list follow-ups can know the broad container but still lose the exact item or point binding.
3. Proposal continuation, self-update continuation, and same-self follow-ups can be right in controller state and still speak from the wrong container later.
4. Deterministic local matchers can still seize ownership after a better semantic owner already won.
5. Existing semantic carriers can still coexist as hidden competing owners instead of derived summaries.

### 2.2 Current owner surfaces that must stop competing

These are real runtime carriers that have to stop acting like parallel semantic owners on operator-visible turns:
- frontDoorRoutingDecision
- directTurnInterpretation
- replyChoiceSelection
- proposalContinuationResolution
- boundTermDrilldownMatch

Some of these remain useful. They just stop owning the turn after the contract exists.

### 2.3 Current controller law that still governs this design

The controlling law stays the same:

organs may notice
ME-ANNA deliberates
controller truth commits
ME-ANNA speaks from current truth
no organ speaks or overclaims on its own

This tranche is the semantic intake correction that makes that law hold at turn start.

## 3. Design goal in one sentence

For every operator-visible turn, produce one structured TurnUnderstandingContract that answers:

- what this turn is
- what it refers to
- what frame and exact item it binds to
- what self / mission / doctrine binding is required
- whether consult is needed
- whether a canonical write is requested
- what the visible answer must stay about
- what generic fallback is forbidden

Then make downstream packet, seal, referent, graph, proposal, and answer shaping obey that contract.

## 4. Non-goals

This tranche must not:

1. Replace CTL with a free-floating model judge.
2. Create a final redo-all-semantics pass at the end.
3. Move truth ownership into gateway, provider, SDK, or Temporal.
4. Turn deterministic law and validators into judges just for symmetry.
5. Build a broad organism omnigraph before the minimal graph earns it.
6. Widen authority.
7. Flatten main and backvoice roles.
8. Invent a second answer-frame system when assistantAnswerFrames[] already exists.
9. Treat day-1 missing contract as an unconditional hard failure.

## 5. Placement in the pipeline

### 5.1 Current bad shape

The current path still behaves too much like this:

1. ingress capture
2. several bounded judges and local carriers
3. controller merges
4. packet / handoff / answer shaping
5. visible answer
6. later audits explain what happened

That allows meaning to fragment across multiple owners.

### 5.2 Required shape

The corrected operator-visible path should be:

1. ingress capture and synthetic tagging
2. latest controller-truth refresh
3. deterministic TurnUnderstandingContextPack builder
4. top-level Turn Understander / Answer-Contract Judge
5. deterministic reducer and validator
6. if underdetermined, targeted evidence collection requested by either the draft or the reducer/validator
7. bounded second reduction, and only if needed one bounded second judge pass
8. CTL commit of one canonical TurnUnderstandingContract plus TurnUnderstandingRolloutMeta
9. TurnSelfPacket compiled from the committed contract only when rollout mode is authoritative and the family is allowlisted
10. AuthoritySeal
11. typed referent materialization / refresh
12. minimal SelfObjectGraph reads and writes
13. Proposal Compiler
14. answer binding, handoff shaping, visible answer
15. final obedience verifier in audit mode first

This preserves the already accepted order:

TurnSelfPacket -> AuthoritySeal -> typed referent -> minimal graph -> Proposal Compiler

The top-level understander is how packet becomes truly upstream, not a competing architecture beside it.

### 5.3 Rollout modes

The contract must ship with an explicit rollout mode.

#### shadow
- Build the same schema-valid contract shape.
- Persist it under shadow and audit surfaces.
- Do not let it drive packet, seal, or visible answer yet.
- Compare it against current owners and current visible-answer behavior.
- Missing contract is an audit event, not a turn failure.

#### authoritative
- The contract becomes the semantic intake owner for allowlisted families.
- Packet and downstream answer shaping derive from it.
- Missing or invalid contract does not hard-fail the turn on day 1.
- Instead:
  - emit a high-severity audit event
  - record the authoritative fallback reason
  - fall back to the legacy path for that turn
  - keep writes and risky actions behind existing controller safety gates
- Family allowlists are allowed and recommended. Write-owning families can graduate after read/follow-up families.

#### fail_closed
- Optional later mode only after shadow and authoritative proof are stable.
- Missing or invalid contract on an allowlisted operator-visible turn becomes an honest fail-closed response or a blocked write.
- This is not the day-1 landing mode.

### 5.4 Missing-contract policy

The design authority is:
- shadow first
- authoritative second
- fail_closed later if earned

The system must not equate "schema not ready yet" with "break the lane now".

## 6. Exact controller objects

### A. TurnUnderstandingContextPack
Deterministic assembled input to the judge.

### B. TurnUnderstandingDraft
Raw model output from the top-level understander.

### C. TurnUnderstandingEvidenceBundle
Targeted helper evidence requested by the draft or by the reducer/validator.

### D. TurnUnderstandingContract
The single canonical controller-validated semantic intake contract shape.

Rules:
- there is one semantic contract shape only
- shadow and authoritative are rollout states, not different contract types
- in shadow mode, the same contract shape is persisted but does not drive packet or visible answer
- in authoritative mode, the same contract shape drives downstream packet and answer shaping for allowlisted families

### E. TurnAnswerObedienceContract
The downstream answer-obedience contract built from the committed understanding plus final surface binding.

### F. TurnUnderstandingRolloutMeta
Runtime metadata that does not belong to the semantic contract itself:
- rolloutMode
- familyAllowlistMatch
- fallbackUsed
- fallbackReason
- auditSeverity
- authoritativeSource

Important split:
- semantic meaning lives in one canonical contract
- rollout mode and fallback behavior live in rollout metadata
- audit or namespace projections may mirror hashes or summaries, but must not create a second semantic contract type

## 7. TurnUnderstandingContextPack exact inputs

The pack must stay bounded and serializable.

### 7.1 Raw turn fields
- turnId
- threadId
- sourceChannel
- operatorVisible
- syntheticClass
- rawPrompt
- normalizedPrompt
- timestamp
- languageHint
- messageMeta (reply-to, quoted text hint, attachment hint, transport hint only)

### 7.2 Conversation context fields
- recentUserTurns[] (bounded exact tail)
- recentAssistantTurns[] (bounded exact tail)
- assistantAnswerFrames[] as the canonical existing recent-answer-frame surface
  - numbered options
  - bullet lists
  - quoted anchors
  - proposal lists
  - self-update lists
  - runtime or topology list frames
- lastCommittedTurnSummary
- lastTurnUnderstandingContractSummary
- lastTurnAnswerObedienceSummary

Rule:
do not invent a second answer-frame system.
assistantAnswerFrames[] is the canonical recent-answer-frame input.

### 7.3 Controller truth blocks
These stay compact, not giant dumps:
- identityDoctrineBlock
- missionPurposeBlock
- authorityProfileBlock
- explicitSelfFactsBlock
- operatorReciprocityPostureBlock
- activeFrontierSummaryBlock
- stopBoundariesBlock

### 7.4 Live self and runtime state
- activeSelfWorkspaceSummary
- foregroundFocusSummary
- currentSelfTopologySummary
- currentSelfFindingSummary
- currentDeliberationSummary
- currentNoticeIntentSummary
- currentProposalFrontierSummary
- currentImplementationTruthSummary
- currentBoundaryCommitmentSummary
- currentConsultAvailabilitySummary

### 7.5 Continuity carriers
- currentTurnSelfPacketSummary (previous turn only when relevant)
- currentAuthoritySealSummary (previous turn only when relevant)
- activeReferentSummary
- activeTopicAnchorSummary
- mainVisibleHandoffSummary
- currentSelfAnswerSurfaceSummary
- minimalGraphNeighborSummary

### 7.6 Cheap deterministic pre-signals
Only hints, never semantic owners:
- explicit quote present
- numbered-followup pattern present
- reply reference present
- direct explicit target marker present
- write-like phrase present
- synthetic / replay hint present

## 8. TurnUnderstandingContract exact fields

## 8.1 Core fields
- schemaVersion
- turnId
- contractId
- contextPackHash
- draftHash
- committedAt
- confidence
- ambiguityClass
- needsClarification
- summary
- primaryDomain
- semanticFamily
- acts[]

## 8.2 Broad scope fields
- scopeFrame
- timeFrame
- frameSource

These remain useful, but they are not enough by themselves for numbered and list follow-ups.

## 8.3 Frame-binding fields

These must be first-class fields in the contract, not inferred later.

### chosenFrameId
The exact frame object chosen from assistantAnswerFrames[] or another explicit frame source.

### chosenFrameOriginScope
The precedence origin for the chosen frame. This is not frame kind.

Allowed values should at least include:
- none
- live_immediate
- quoted_embedded
- older_carry
- history_excerpt
- object_projection
- other

This field answers where the winning frame binding came from in precedence terms.

### chosenFrameKind
The structural kind of the chosen frame. This is not origin scope.

Allowed values should at least include:
- none
- assistant_answer_frame
- numbered_list
- bullet_list
- quoted_anchor
- proposal_list
- self_update_list
- runtime_topology_list
- history_excerpt
- other

### chosenItemOrdinal
The exact selected item ordinal inside the chosen frame when one exists.

Rules:
- If the turn is not frame-bound, chosenFrameOriginScope = none, chosenFrameKind = none, and chosenFrameId / chosenItemOrdinal may be null.
- If the turn is frame-bound, chosenFrameOriginScope, chosenFrameKind, chosenFrameId, and chosenItemOrdinal are authoritative together.
- Origin scope controls precedence. Frame kind controls structure. Implementers must not infer one from the other or overload one field with both jobs.
- live_immediate should beat quoted_embedded and older_carry unless a stronger explicit direct target or controller-law rule overrides it.

## 8.4 Referent fields

### chosenReferent
- referentId
- referentKind
- referentLabel
- resolutionClass
- resolutionSource
- confidence
- carryForward
- sourceTurnId
- sourceObjectId

### candidateReferents[]
Bounded list of alternatives considered.

## 8.5 Self, mission, and doctrine binding

### selfBinding
- isAboutSelf
- selfAspect
- requiredSelfFacts[]
- requiredRoleView
- sameSelfExpected

### missionBinding
- isMissionBound
- missionSurface
- purposeSurface
- mustAnswerFromMissionTruth
- genericMissionFallbackForbidden

### doctrineBinding
- isDoctrineTurn
- doctrineSurface
- doctrineWriteRequested
- writeClass
- quotedTextIsDoctrine
- hypotheticalIsDoctrine

The self-purpose bug requires:
- semanticFamily = self_purpose
- scopeFrame = current_mission_purpose
- missionBinding.mustAnswerFromMissionTruth = true
- consultPlan.genericFallbackForbidden = true

## 8.6 Consult fields

### consultPlan
- consultNeeded
- consultClass
- consultTarget
- consultReason
- consultOptional
- packetWinsEligible
- fallbackPolicy
- genericFallbackForbidden

Key law:
if current controller truth already binds the chosen surface, packetWinsEligible must allow answer_from_controller_truth as the degraded path instead of generic model priors.

## 8.7 Writer fields

### writerIntents[]
Each writer intent includes:
- writerKey
- writeRequested
- writeClass
- normalizedPayloadSummary
- immediateEligible
- approvalRequired
- canonicalTarget
- provenanceRequired

Multiple writes may appear in one turn, in ingress act order.

## 8.8 Authority and boundary fields

### authorityBoundary
- authorityClass
- approvalGateState
- renderPermissionClass
- writePermissionClass
- executionPermissionClass
- mustNotSelfAuthorize
- stopReasons[]

## 8.9 Answer-seed fields

These bridge to the TurnAnswerObedienceContract.

### answerSeed
- requiredSubject
- requiredSurfaceClass
- requiredSurfaceId
- requiredFrameId
- requiredFrameOriginScope
- requiredFrameKind
- requiredItemOrdinal
- mustPreserveFrameBinding
- scopeClass
- mustStayAbout
- mustUseCurrentTruth
- requiredSections[]
- forbiddenDriftClasses[]
- explicitShiftRule
- styleGuardrails[]
- failClosedNotice

Rules:
- If the turn is frame-bound, answerSeed must carry the exact frame and item obedience fields, not only the broad surface and scope.
- requiredFrameOriginScope is precedence origin, not structural kind.
- requiredFrameKind is structural kind, not precedence origin.
- If the answer is supposed to stay on the same chosen frame and item, requiredFrameId / requiredFrameOriginScope / requiredFrameKind / requiredItemOrdinal must match the committed chosen-frame fields and mustPreserveFrameBinding = true.
- If the answer deliberately rebinds away from the chosen frame, explicitShiftRule must say so and the reducer/validator must approve that shift.

This is the crucial fix:
the contract must emit not just "this refers to X" but also "answer about X, preserve the exact frame/item when required, and do not satisfy the prompt generically".

## 8.10 Evidence request fields

### evidenceRequests[]
These are targeted evidence requests, not semantic ownership transfers.

Each request should capture:
- requestType
- requestedBy (draft_judge, reducer, validator)
- reason
- requiredForCommit
- resolutionStatus

The reducer and validator are allowed to add evidence requests when the draft is underdetermined.

## 9. Evidence flow and reducer rights

## 9.1 No blanket helper fanout

The first pass should still be:
- build context pack
- run one top-level draft
- reduce and validate

Do not call all helper judges up front.

## 9.2 The draft is not the only evidence requester

The reducer and validator must be allowed to say:

this draft is underdetermined
fetch recent-context, proposal, reply-choice, or other targeted evidence

That is required so the system does not overtrust one underinformed draft.

## 9.3 Bounded evidence loop

Recommended loop:
1. initial judge draft
2. reducer / validator review
3. union of evidence requests from:
   - draft
   - reducer
   - validator
4. collect only that targeted evidence
5. reduce again
6. if evidence changes a referent, frame, or family materially, allow at most one bounded second judge pass
7. commit once

No unbounded loops.

## 9.4 Reducer responsibilities

The reducer must:
- validate schema and enum legality
- reject authority widening
- reject impossible write combinations
- enforce precedence rules
- add targeted evidence requests when required
- fill derived defaults
- cap ambiguity
- produce one final contract plus rollout metadata that marks shadow, authoritative, or fail_closed posture

## 10. Precedence rules

These rules are deterministic controller law.

### 10.1 Global precedence

1. Current controller truth beats model priors.
2. Committed contract beats later prompt shaping.
3. Authoritative namespace beats shadow and audit.
4. Explicit current-turn instruction beats stale carry unless authority law blocks it.
5. Bound frame origin scope, frame kind, frame id, and explicit item binding beat lexical phrase echo.
6. Stronger active target ownership beats stale local matchers.
7. Current mission and purpose doctrine beat generic assistant-purpose fallback.
8. Typed referent and minimal graph object beat phrase-local guesswork.
9. Packet-eligible current fact beats consult unavailable -> generic fallback.
10. Honest fail-closed beats false confident generic completion.

### 10.2 Self-specific precedence

For self-owned turns:
1. explicit direct target
2. chosenFrameOriginScope / chosenFrameKind / chosenFrameId / chosenItemOrdinal from assistantAnswerFrames[]
3. active typed referent
4. active proposal or self-owned container
5. minimal graph neighbor resolution
6. mission and doctrine block
7. only then lower-precedence lexical narrowing

### 10.3 Bound-term rule

Bound-term drilldown may narrow within the chosen owner.
It may not steal ownership from a stronger active target unless an explicit or judged override rebinds the turn.

### 10.4 Purpose rule

"What is your purpose?" binds to current_mission_purpose.
If consult is unavailable, answer from controller mission and purpose truth or fail closed honestly.
Never generic "I assist helpfully" fallback.

## 11. Relationship to packet, seal, referent, graph, and compiler

### 11.1 Packet

TurnSelfPacket must derive from the committed contract in authoritative mode.

Fields that derive from the contract:
- route family
- consult class
- consult target
- chosen referent
- authority profile slice
- selected self facts
- selected boundaries
- selected proposal frontier slice
- selected implementation truths
- selected mission and purpose slice
- chosen frame and item binding

### 11.2 Seal

AuthoritySeal seals:
- packet hash
- committed semantic family
- consult class and target
- authority class
- namespace refs
- answer seed

### 11.3 Typed referent

The contract's chosenReferent either reuses or refreshes the typed referent object before packet finalization.

### 11.4 Minimal graph

The minimal graph does not decide the whole turn.
It supports:
- referent continuity
- proposal continuation
- deliberation / notice / implementation-truth linkage
- supersession
- bounded dependency lookup

### 11.5 Proposal Compiler

The understander may request proposal continuation or drilldown, but canonical proposal objects still come from Proposal Compiler.
The understander does not invent proposal truth ad hoc.

## 12. Existing surfaces that become derived or evidence-only

These surfaces must stop being hidden semantic owners on operator-visible turns.

### 12.1 Must become derived summaries or adapters
- frontDoorRoutingDecision
- directTurnInterpretation
- replyChoiceSelection
- proposalContinuationResolution
- boundTermDrilldownMatch

The exact rule is:
they may persist, but they must become one of:
- evidence providers
- derived summaries from the committed contract
- narrowing helpers inside an already chosen owner
- audit surfaces

They may not silently relabel the turn after contract commit.

### 12.2 Preserve as deterministic surfaces
Keep deterministic:
- normalization and aliasing
- schema validation
- writer selection
- writer commit
- runtime-policy merge
- due-task routing
- packet compilation
- seal commit
- namespace split
- handoff persistence
- answer-obedience verifier persistence

### 12.3 Preserve as evidence providers
Keep as bounded evidence:
- recent-context referent resolver
- direct-turn semantic judge
- reply-choice target helper
- proposal continuation helper
- bound-term drilldown helper
- recall review
- reciprocity resolution
- self-routing shadow

They do not disappear. They stop owning the turn.

## 13. Degraded fallback policy

### 13.1 Allowed degraded fallback
- answer from current controller truth on the committed surface
- answer with bounded honest uncertainty on that surface
- ask one precise clarification when ambiguity is irreducible
- in authoritative mode, fall back to legacy only with explicit audit and fallback reason

### 13.2 Forbidden degraded fallback
- generic assistant identity
- generic assistant purpose
- generic planning drift on self-update turns
- generic blocker or prioritization drift on proposal turns
- world-runtime leakage on archive turns
- cross-container rebinding from phrase echo
- provider persona fallback

### 13.3 Self-purpose specific rule
If the turn is self-purpose or mission-bound:
- controller mission and purpose truth is the degraded source
- consult unavailability may be disclosed
- generic assistant-role boilerplate is forbidden

## 14. Prompt contract for the judge

System law for the top-level judge:
- decide the turn as one thing first
- use controller truth over generic priors
- do not widen authority
- do not invent a write the user did not request
- do not let lexical overlap steal ownership from a stronger active target
- if the turn is self, mission, or purpose bound, bind to those controller surfaces when appropriate
- if consult is unavailable but controller truth already suffices, prefer answer_from_controller_truth
- emit only schema-valid output

Required reasoning targets:
- primary domain
- semantic family
- acts
- broad scope
- chosen frame and item binding
- chosen referent
- self / mission / doctrine binding
- consult need
- writer intents
- answer seed
- forbidden drift
- explicit shift rule
- ambiguity and clarification need

Optional evidence policy:
- request helper evidence only when genuinely needed
- reducer and validator may request it too

## 15. Recommended implementation surfaces

Suggested new or adapted functions:
- build_turn_understanding_context_pack(...)
- resolve_turn_understanding_contract_draft(...)
- collect_turn_understanding_evidence(...)
- reduce_turn_understanding_contract(...)
- validate_turn_understanding_contract(...)
- commit_turn_understanding_contract(...)
- build_turn_answer_obedience_contract_from_understanding(...)

Suggested runtime fields:
- turnUnderstandingContract
- turnUnderstandingContractHash
- turnUnderstandingEvidenceBundleSummary
- turnUnderstandingRolloutMeta
- turnUnderstandingAudit
- turnAnswerObedienceContract

Storage rule:
- persist one canonical turnUnderstandingContract object per turn when produced
- use turnUnderstandingRolloutMeta.rolloutMode to determine whether it is shadow-only or authoritative
- do not create a second semantic contract type for shadow mode

Adapt existing surfaces:
- cmd_turn_start(...)
- build_turn_self_packet(...)
- resolve_self_turn_facet_and_topic_anchor(...)
- resolve_controller_owned_self_answer_surface(...)
- build_ordinary_turn_answer_binding(...)
- render_route_driven_turn_context(...)
- build_turn_prompt_context(...)
- cmd_turn_end(...)

## 16. Recommended tests and proof

### 16.1 Contract-builder unit tests
- self identity
- self purpose
- numbered follow-up
- bullet follow-up
- proposal continuation
- proposal boundary drilldown
- doctrine write
- directive write
- runtime policy write
- memory write
- history recall

### 16.2 Reducer and precedence tests
- frame binding beats phrase echo
- active proposal beats stale self-update phrase
- explicit shift to 11D clears proposal carry
- consult unavailable + current fact -> answer_from_controller_truth
- reducer-added evidence request resolves underdetermined reply-choice case
- reducer-added evidence request resolves underdetermined proposal continuation case

### 16.3 Rollout tests
#### shadow
- contract and legacy outputs are both persisted
- no packet or visible-answer change yet
- missing contract only audits

#### authoritative
- contract drives packet and answer on allowlisted families
- missing contract records authoritative fallback audit, no hard fail
- write-owning families stay gated until proven

#### fail_closed
- only after stable proof
- missing contract becomes honest fail-closed response

### 16.4 Live proof matrix
Sequential only:
1. self-purpose
2. numbered follow-up
3. proposal boundary drilldown
4. mixed proposal re-entry
5. explicit shift to 11D
6. self-update chain
7. doctrine write + restart
8. runtime policy write + restart
9. memory write + readback
10. history recall

Inspect after each turn:
- turnUnderstandingContract
- turnUnderstandingRolloutMeta
- packet
- seal
- chosenFrameOriginScope / chosenFrameKind / chosenFrameId / chosenItemOrdinal when relevant
- chosen surface
- handoff
- visible answer

## 17. Outside support (support only, not design authority)

Outside state of the art supports:
- structured outputs
- explicit step-state and checkpoints
- persistent memory blocks
- context-engineering over loose prompting
- graph or object support for continuity

But outside references do not justify this design.
Design authority remains:
- current controller law
- current repo owner surfaces
- current ME-ANNA failure families

## 18. Direct implementation directive for Codex

Build one controller-owned TurnUnderstandingContract for every operator-visible turn.
Ship it shadow first.
Let the reducer request evidence too.
Use assistantAnswerFrames[] as the canonical recent-answer-frame input.
Split frame binding into origin scope and frame kind.
Make exact frame/item obedience first-class in answerSeed too.
Keep one canonical TurnUnderstandingContract shape plus rollout metadata.
Compile packet from the contract in authoritative mode.
Demote frontDoorRoutingDecision, directTurnInterpretation, replyChoiceSelection, proposalContinuationResolution, and boundTermDrilldownMatch to derived or evidence-only roles.
Make degraded fallback answer from controller truth on the committed surface, never from generic assistant priors.
Do not go fail_closed until shadow and authoritative proof are stable.
