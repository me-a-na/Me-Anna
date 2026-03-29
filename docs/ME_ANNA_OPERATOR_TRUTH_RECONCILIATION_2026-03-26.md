# ME-ANNA Operator Truth Reconciliation (2026-03-26)

> Update (later on 2026-03-26): Temporal law is now the canonical owner for future-directed action state. Read the initiative branches below through `temporal-intents.json` and `temporal-events.jsonl` first; `outbound-action-state.json` remains the compatibility projection that operator surfaces still expose.

## Purpose

This note is the canonical truth owner for three operator-facing capability areas:

- operator reciprocity / embodied initiative
- outbound autonomous contact / check-ins
- ordinary-turn inner consultation

It supersedes any broader blanket claim that these areas are fully `implemented_and_proven` unless the branch matrix below says so explicitly.

## 2026-03-28 Runtime Addendum

- The active Temporal runtime is now the PostgreSQL-backed self-hosted stack on `127.0.0.1:9233`, not the earlier CLI dev-server path.
- Bounded Temporal lanes are now live for:
  - controller-owned reconcile scheduling
  - controller-owned delivery scheduling
- Controller remains canonical truth owner for:
  - legality
  - queued vs sent vs expired truth
  - proof-bearing delivery truth
- Fresh delayed-anchor timed single-send prompts are now proven on the operator-facing path, including:
  - `send me 1 message after 4 minutes from this one`
  - `send me 1 message after 5 minutes from this one`
- Fresh proof-bearing examples now include:
  - `oa-7cd7dde145be`
  - `oa-8052a068c7c0`
  - `oa-ecbf77605b9e`

## Core Rule

The following do **not** count as autonomous delivery proof:

- queue ownership
- `queued_for_review`
- `pending_backvoice`
- `queued_operator_message`
- parser success
- scheduler ownership

The following do **not** count as fully proven consult closure by themselves:

- a consult-required route classification
- a visible banner alone
- a fresh backvoice artifact chain without controller-owned visible reply provenance alignment

## What Still Holds

- canonical reciprocity state/events are real
- operator-message path reuse is real
- suppression / dedupe / wait-clearing lifecycle is real
- outbound-action state/proof artifacts are real
- temporal-intent state/events/index are now real and controller-owned
- ordinary-turn consult policy and worker request/reply artifacts are real

## What Is Downgraded

- "Operator reciprocity and embodied initiative" is no longer treated as one broad `implemented_and_proven` block
- queue-stage timing artifacts no longer own future-action truth after temporal law cutover
- "ordinary-turn inner consultation" is no longer treated as broadly proven across all consult classes from the earlier shadow closeout alone
- queue-stage long-silence and check-in state no longer counts as good-enough autonomous follow-through proof

## Current Branch Matrix

### Operator Initiative

- `reciprocity_queue_lifecycle`
  - claim state: `implemented_and_proven`
  - why: the controller event log proves the lifecycle surface itself (`question_opened`, `challenge_opened`, `followup_queued`, `checkin_queued`, `message_sent`, `message_deduped`, `message_suppressed`, `wait_cleared`)
  - evidence:
    - `brain/_state/lifecycle/operator-reciprocity-events.jsonl`

- `outbound_single_send`
  - claim state: `implemented_and_proven`
  - why: fresh explicit timed single-send proof now exists on the live operator-facing path, including delayed-anchor phrasing
  - evidence:
    - `brain/_state/lifecycle/outbound-action-state.json`
    - `brain/_state/lifecycle/outbound-action-proofs/`
    - fresh examples:
      - `oa-7cd7dde145be`
      - `oa-8052a068c7c0`
      - `oa-ecbf77605b9e`

- `outbound_multi_send`
  - claim state: `contradicted`
  - why: the recent two-send timed request still produced only queue/expiry truth, not two real sends in-window
  - evidence:
    - `brain/_state/lifecycle/outbound-action-state.json`
    - `brain/_state/lifecycle/outbound-action-proofs/`

- `long_silence_autonomous_checkin`
  - claim state: `contradicted`
  - why: long-silence check-in truth still resolves to queued/expired/unsent residue rather than a fresh autonomous send proof
  - evidence:
    - `brain/_state/lifecycle/outbound-action-state.json`
    - `brain/_state/lifecycle/operator-reciprocity-events.jsonl`

- `queued_only_state`
  - claim state: `implemented_and_proven`
  - why: the controller now truthfully distinguishes queued operator-message state from sent state
  - evidence:
    - `brain/_state/lifecycle/outbound-action-state.json`
    - `brain/_state/lifecycle/outbound-action-proofs/`

### Ordinary-Turn Inner Consultation

- `self_identity`
  - claim state: `implemented_but_unproven`
  - why: fresh backvoice request/reply artifacts exist, but the current controller floor does not persist a separate visible reply provenance proof artifact for the same turn
  - evidence:
    - `brain/_state/lifecycle/backvoice-worker-events.jsonl`
    - `brain/_state/lifecycle/backvoice-requests/`
    - `brain/_state/lifecycle/backvoice-replies/`

- `relationship_policy`
  - claim state: `implemented_but_unproven`
  - why: fresh relationship-policy consult artifacts exist, but the same visible provenance proof gap remains
  - evidence:
    - `brain/_state/lifecycle/backvoice-worker-events.jsonl`
    - `brain/_state/lifecycle/backvoice-requests/`
    - `brain/_state/lifecycle/backvoice-replies/`

- `meaning_mission`
  - claim state: `partial`
  - why: consult policy exists, but no fresh branch-specific proof chain is currently recorded for this class
  - evidence:
    - `brain/_state/lifecycle/backvoice-worker-events.jsonl`

- `uncertainty_reflection`
  - claim state: `partial`
  - why: consult policy exists, but no fresh branch-specific proof chain is currently recorded for this class
  - evidence:
    - `brain/_state/lifecycle/backvoice-worker-events.jsonl`

- `degraded_direct_truthfulness`
  - claim state: `implemented_but_unproven`
  - why: the degraded-direct path exists in code, but the controller still lacks a persisted visible proof that a given degraded reply matched missing consult proof truthfully on that turn
  - evidence:
    - `brain/_state/lifecycle/consult-class-shadow-audits.jsonl`
    - `brain/_state/lifecycle/backvoice-worker-events.jsonl`

## Acceptance Criteria to Re-Promote

The following fresh live proofs are required before a branch may be raised back to `implemented_and_proven`:

1. explicit timed single-send:
   - `message me within the next 2 minutes`
   - must end as `sent`, not `queued_operator_message`

2. explicit timed multi-send:
   - `contact me twice within the next 10 minutes`
   - must end with two real sends in-window

3. long-silence autonomous check-in:
   - must move from eligible to real send without `pending_backvoice` or queue-only residue

4. ordinary-turn consult `self_identity`:
   - fresh consult artifact chain + matching visible consult provenance

5. ordinary-turn consult `relationship_policy`:
   - same proof requirement

6. degraded-direct consult:
   - the visible reply must explicitly degrade without falsely implying fresh consult success

## Policy for Future Claims

- broad subsystem claims are not allowed to outrun branch proof
- 11D may improve behavior, but it does not by itself close the canonical claim state for these branches
- historical docs remain historical; this note controls present truth when they conflict
- fresh single-send success does not promote multi-send or long-silence branches automatically
