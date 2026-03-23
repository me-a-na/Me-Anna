# ME-ANNA Operator Directive Contract

Date: 2026-03-23
Status: landed tranche

## Summary

ME-ANNA now has a controller-owned operator directive contract.

Explicit standing operator instructions can become durable controller law instead of remaining only conversational context.

This is bounded:
- only explicit standing directives are eligible
- directives activate only after bounded restatement plus explicit confirmation
- newest wins by domain + subject
- default lifetime is until revoked
- hard approval floors remain in place for destructive / external / hardware / procurement style domains

## Landed Behavior

Directive domains:
- `contact_initiation`
- `interaction_style`
- `standing_behavior`
- `operational_policy`
- `bounded_runtime_authority`

Fixed confirmation phrases:
- `accept directive <directiveId>`
- `reject directive <directiveId>`
- `revoke directive <directiveId>`

Controller artifacts:
- `brain/_state/lifecycle/operator-directives-state.json`
- `brain/_state/lifecycle/operator-directives-events.jsonl`

Controller commands:
- `python brain/tools/me_anna_ctl.py operator-directive-review`
- `python brain/tools/me_anna_ctl.py operator-directive-set --directive-id <id> --decision accept|reject|revoke`

Surfaced fields:
- `operatorDirectivesState`
- `activeOperatorDirectives`
- `pendingOperatorDirective`
- `operatorDirectiveSummary`

## Hard-Floor Rule

Standing directives do not silently override hard floors.

High-risk directives can still be accepted as controller-owned records, but they surface as:
- `hardFloorLimited = true`
- `effectiveState = hard_floor_limited`

This keeps operator authority explicit without pretending destructive / external / hardware / procurement boundaries have vanished.

## Verification

- `brain/tools/operator_directive_contract_selftest.py`
- `brain/tools/ordinary_turn_inner_consult_selftest.py`
