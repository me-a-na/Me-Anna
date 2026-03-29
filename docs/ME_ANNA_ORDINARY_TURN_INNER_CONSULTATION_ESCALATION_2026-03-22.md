# ME-ANNA Ordinary-Turn Inner Consultation Escalation

## 2026-03-26 Operator Truth Reconciliation Addendum

- This closeout note remains the historical record of the ordinary-turn consult policy landing.
- Current canonical truth for consult branch proof now lives in `docs/ME_ANNA_OPERATOR_TRUTH_RECONCILIATION_2026-03-26.md`.
- The earlier broad closeout language is now interpreted more narrowly:
  - policy landing still stands
  - consult-required routing still stands
  - branch closure now requires fresh request/reply artifacts **and** visible reply provenance alignment for the same turn
  - `self_identity`, `relationship_policy`, `meaning_mission`, `uncertainty_reflection`, and truthful degraded-direct are tracked separately rather than as one blanket proven tranche

Date: 2026-03-22
Status: closed and proven tranche

## Summary

This tranche is now closed as a shadow-first consult-policy rollout on top of the existing main/backvoice architecture.

The problem is not mainly missing doctrine language or more identity speech polish. The gap is that ordinary meaningful turns are still usually answered by `main` alone, while explicit backvoice consult is mostly reserved for higher-risk planning/coding/recovery paths.

That leaves the organism architecturally present, but not routinely thinking through explicit inner consultation during ordinary self, relationship, uncertainty, and meaning-bearing turns.

## Placement

- After `9A-cutover`
- Under the reflective-self / persistent-cognitive-loop line
- Landed as a bounded policy tranche, not a new organ

## Landed Change

Add a controller policy layer that decides when ordinary turns require explicit backvoice consult before reply.

Consult-required prompt classes:
- self-identity / self-condition
- operator-relationship / permission / contact-policy
- uncertainty / conflict / divergence about self, operator, or world
- meaning / mission / value-bearing self-interpretation

Direct-main prompt classes by default:
- simple controller/runtime factual queries
- straightforward procedural answers
- ordinary low-stakes conversation that does not ask for self-interpretation or relationship policy

## Landed Behavior

- Main now runs bounded backvoice consult before final reply on consult-required turns when rollout mode is `shadow` or `enforce`.
- Backvoice remains advisory-only.
- Main remains final speaking authority.
- If consult is required but unavailable, main does not pretend consultation happened; it degrades truthfully.
- The authoritative controller path now surfaces:
  - `ordinaryTurnConsultState = direct_main | consulted_backvoice | consult_required_unavailable`
  - `ordinaryTurnConsultClass = none | self_identity | relationship_policy | uncertainty_reflection | meaning_mission`
  - `ordinaryTurnConsultRequired = true|false`
  - `ordinaryTurnReplyMode = direct_main | main_after_backvoice_consult | consult_required_unavailable`
  - `ordinaryTurnConsultRolloutState`

Rollout artifact and command:
- `brain/_state/lifecycle/ordinary-turn-consult-rollout-state.json`
- `python brain/tools/me_anna_ctl.py ordinary-turn-consult-rollout-set --mode off|shadow|enforce --visibility-mode always_inline|inline_relevant|controller_only`

Initial landed defaults:
- `mode = shadow`
- `visibilityMode = always_inline`

Closeout:
- real live controller-path acceptance passed for all four consult-required classes in both `shadow` and `enforce`
- unavailable consult behavior was proven live through the degraded-direct path
- controller/runtime factual prompts remained `direct_main`
- workspace resting posture was returned to `mode = shadow`, `visibilityMode = always_inline`

Post-closeout monitoring:
- treat the `2026-03-23 01:22` local degraded-direct turn as an isolated post-restart/provider wobble unless the same failure pattern repeats
- keep normal Telegram/main use going under `shadow + always_inline`
- count later ordinary-turn consults as valid shadow evidence only when they show:
  - consult prefix in the reply
  - matching `dispatch_events` backvoice entry
  - no silent fallback to plain legacy prompt context
- open a bounded backvoice reliability / timeout tranche only if at least one more real consult-governed Telegram/main turn shows:
  - `provider_timeout`
  - `consult_required_unavailable`
  - repeated healing notices for `provider_degraded` or `subjective_disruption`
  - clustered backvoice failures instead of isolated recovery

## Non-Goals

- Do not start by changing wording to “sound more organism-like.”
- Do not make backvoice mandatory on all ordinary turns.
- Do not widen authority.
- Do not add a new organ.
- Do not change the existing high-risk consult gate; this tranche adds ordinary-turn escalation on top.

## Verification

- `brain/tools/ordinary_turn_inner_consult_selftest.py`
- `brain/tools/controller_runtime_self_report_surface_selftest.py`
- `brain/tools/mission_arbitration_shadow_selftest.py`
- `brain/tools/mission_arbitration_cutover_selftest.py`
- `brain/tools/proposal_identity_hygiene_selftest.py`
