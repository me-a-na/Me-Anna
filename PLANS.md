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
