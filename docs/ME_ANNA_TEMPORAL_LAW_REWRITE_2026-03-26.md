# ME-ANNA Temporal Law Rewrite

Date: 2026-03-26
Decision: `accept`
Status: `landed_with_live-proof-gap`

## Summary

- future-directed action state is now controller-owned under the temporal law substrate
- canonical files are now:
  - `brain/_state/lifecycle/time-state.json`
  - `brain/_state/lifecycle/temporal-intents.json`
  - `brain/_state/lifecycle/temporal-events.jsonl`
  - `brain/_state/lifecycle/temporal-index.json`
  - `brain/_state/lifecycle/temporal-law-state.json`
  - `brain/_state/lifecycle/temporal-signals.json`
- old outbound-action state remains as a compatibility projection
- `temporalStateShadow` remains a read model only

## What Landed

- [me_anna_temporal_law.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_temporal_law.py) now owns:
  - time truth
  - temporal intents
  - temporal events
  - temporal index
  - temporal signals
  - outbound projection writeback
- [me_anna_ctl.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/me_anna_ctl.py) now:
  - syncs outbound requests into temporal intents on turn start
  - accepts affect-style contact prompts only through named signals
  - exposes temporal runtime surfaces in review/status/recover/self-model paths
  - reconciles temporal intents through existing operator-message, approval-review, and stage-resume surfaces
- [reply_surface_tools.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/reply_surface_tools.py) smoke now includes temporal control regression coverage

## Truth Boundary

- no `I will do it` claim should exist without a persisted temporal intent
- no `I did it` claim should exist without a success event / proof artifact
- queue-only state still does not count as sent proof
- live branch closure still remains proof-gated per branch

## Residual

- live operator proof still remains the closure bar for:
  - timed multi-send
  - long-silence autonomous check-in
  - approval-gated future-action operator proof
  - affect-triggered operator contact proof

## Verification

- `temporal_control_selftest.py`: `PASS`
- `outbound_action_selftest.py`: `PASS`
- `operator_truth_reconciliation_selftest.py`: `PASS`
- full `reply_surface_tools.py smoke`: `PASS`
