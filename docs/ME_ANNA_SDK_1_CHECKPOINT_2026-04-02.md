# ME-ANNA SDK-1 Checkpoint
Date: 2026-04-02

## Historical Note

This file is now a historical SDK-1 checkpoint, not the current SDK status.

Current SDK/post-checkpoint rollup lives in:
- `docs/ME_ANNA_IMPLEMENTATION_DIARY_2026-04-02.md`
- `docs/ME_ANNA_PROGRESS_SYNTHESIS_2026-04-02.md`

Current reality is beyond SDK-1:
- SDK-2A backvoice consult shadow routing is landed
- SDK-2B live shadow proof is landed
- SDK-2C narrow self-identity cutover is landed and live
- SDK-2D uncertainty-family widening is landed and live
- SDK-2E meaning-family widening is landed and live
- SDK-2F operator-relationship widening is landed and live

## Status
SDK-1 is materially closed on the normal SDK branch.

What is landed:
- SDK runtime registry and adapter are active.
- LiteLLM fit was evaluated first and rejected for the current auth/runtime shape.
- The SDK gateway branch selected is `custom`.
- Loopback-only hidden synthetic handshakes are proven for:
  - `me-anna-main`
  - `me-anna-backvoice`

## Why LiteLLM Was Rejected
LiteLLM was rejected for the current ME-ANNA runtime because the live lane shape is:
- distinct lane auth/account fingerprints for `main` vs `backvoice`
- OpenClaw OAuth-backed transport against `chatgpt.com/backend-api`
- not stable per-lane API-key-style upstream config

This does not mean LiteLLM can never support any OAuth.
It means it was not a fit for this tranche and this runtime contract.

## What SDK-1 Proved
- `gatewayFitState` is persisted in SDK runtime state.
- `gatewayHandshakeState` is persisted in SDK runtime state.
- hidden synthetic handshake traffic does not need live cutover
- backvoice handshake can ride the existing gateway path
- main handshake can ride the current runtime through a bounded wrapper path

## Important Boundary
The `main` handshake is still a hidden synthetic transport probe through the live main runtime.
It is not yet a fully separate cognitive sandbox.

That is acceptable for SDK-1.
It is not a reason to reopen controller truth or widen gateway authority.

## Next Recommended Sequence
1. Keep mainline SDK work bounded and controller-first.
2. Use the separate claw branch for CCX-0 donor extraction only.
3. Bring back only proven harness/runtime-shell patterns from claw-code.
4. Do not pivot live wrapper/runtime code onto claw-code mid-tranche.
